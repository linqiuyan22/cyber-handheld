"""Universal high-speed Android/MuMu device layer (game-agnostic).

Backend priority:
  1. MaaFramework (`maafw` AdbController w/ EmulatorExtras / MuMu NemuIpc)
  2. Direct MuMu `external_renderer_ipc.dll` (`NemuIpc`) via ctypes
  3. Standard ADB fallback (`exec-out screencap -p` + `shell input`)
"""
from __future__ import annotations

import ctypes
import io
import pathlib
import subprocess
import time
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

from core.config import AppConfig, auto_find_mumu_dlls, load_config


class _DirectNemuIpc:
    """Thin ctypes wrapper around MuMu's external_renderer_ipc.dll."""

    def __init__(self, mumu_root: str, instance_index: int = 0):
        self.mumu_root = mumu_root
        self.instance_index = instance_index
        self._lib: Any = None
        self._cid: int = 0
        self._w: int = 0
        self._h: int = 0
        self._buf: Any = None
        self._buf_size: int = 0

    def connect(self) -> bool:
        for dll_path in auto_find_mumu_dlls(self.mumu_root):
            if not pathlib.Path(dll_path).exists():
                continue
            try:
                lib = ctypes.WinDLL(dll_path)
                lib.nemu_connect.argtypes = [ctypes.c_wchar_p, ctypes.c_int]
                lib.nemu_connect.restype = ctypes.c_int
                lib.nemu_disconnect.argtypes = [ctypes.c_int]
                lib.nemu_capture_display.argtypes = [
                    ctypes.c_int,
                    ctypes.c_uint,
                    ctypes.c_int,
                    ctypes.POINTER(ctypes.c_int),
                    ctypes.POINTER(ctypes.c_int),
                    ctypes.c_void_p,
                ]
                lib.nemu_capture_display.restype = ctypes.c_int
                for fn_name, argtypes in (
                    ("nemu_input_event_touch_down", [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int]),
                    ("nemu_input_event_touch_up", [ctypes.c_int, ctypes.c_int]),
                ):
                    if hasattr(lib, fn_name):
                        fn = getattr(lib, fn_name)
                        fn.argtypes = argtypes
                        fn.restype = ctypes.c_int
                cid = lib.nemu_connect(self.mumu_root, self.instance_index)
                if cid > 0:
                    w = ctypes.c_int(0)
                    h = ctypes.c_int(0)
                    rc = lib.nemu_capture_display(cid, 0, 0, ctypes.byref(w), ctypes.byref(h), None)
                    if rc == 0 and w.value > 0 and h.value > 0:
                        self._lib = lib
                        self._cid = cid
                        self._w = w.value
                        self._h = h.value
                        self._buf_size = w.value * h.value * 4
                        self._buf = (ctypes.c_ubyte * self._buf_size)()
                        return True
                    lib.nemu_disconnect(cid)
            except Exception:
                continue
        return False

    def screencap(self) -> np.ndarray:
        if not self._lib or self._cid <= 0:
            raise RuntimeError("NemuIpc not connected")
        w = ctypes.c_int(self._w)
        h = ctypes.c_int(self._h)
        rc = self._lib.nemu_capture_display(
            self._cid, 0, self._buf_size, ctypes.byref(w), ctypes.byref(h), self._buf
        )
        if rc != 0:
            raise RuntimeError(f"nemu_capture_display failed rc={rc}")
        rgba = np.frombuffer(self._buf, dtype=np.uint8).reshape((h.value, w.value, 4))
        return cv2.cvtColor(np.flipud(rgba), cv2.COLOR_RGBA2BGR)

    def tap(self, x: int, y: int) -> bool:
        if not self._lib or self._cid <= 0:
            return False
        if not (hasattr(self._lib, "nemu_input_event_touch_down") and hasattr(self._lib, "nemu_input_event_touch_up")):
            return False
        r1 = self._lib.nemu_input_event_touch_down(self._cid, 0, int(x), int(y))
        time.sleep(0.04)
        r2 = self._lib.nemu_input_event_touch_up(self._cid, 0)
        return r1 == 0 and r2 == 0

    def swipe(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        duration_ms: int = 250,
        start_hold_ms: int = 0,
        end_hold_ms: int = 60,
    ) -> bool:
        if not self._lib or self._cid <= 0:
            return False
        if not (hasattr(self._lib, "nemu_input_event_touch_down") and hasattr(self._lib, "nemu_input_event_touch_up")):
            return False
        if self._lib.nemu_input_event_touch_down(self._cid, 0, int(x1), int(y1)) != 0:
            return False
        if start_hold_ms > 0:
            time.sleep(start_hold_ms / 1000.0)
        steps = max(4, int(duration_ms / 18))
        dt = max(0.01, (duration_ms / 1000.0) / steps)
        for i in range(1, steps + 1):
            t = i / steps
            cx = int(x1 + (x2 - x1) * t)
            cy = int(y1 + (y2 - y1) * t)
            if self._lib.nemu_input_event_touch_down(self._cid, 0, cx, cy) != 0:
                return False
            time.sleep(dt)
        if end_hold_ms > 0:
            time.sleep(end_hold_ms / 1000.0)
        return self._lib.nemu_input_event_touch_up(self._cid, 0) == 0

    def close(self) -> None:
        if self._lib and self._cid > 0:
            try:
                self._lib.nemu_disconnect(self._cid)
            except Exception:
                pass
            self._cid = 0


class UniversalDevice:
    """Single device API usable by ANY game or Android app on MuMu / ADB."""

    def __init__(self, cfg: Optional[AppConfig] = None, prefer_backend: Optional[str] = None) -> None:
        self.cfg = cfg or load_config()
        self.adb_path = self.cfg.adb_path
        self.serial = self.cfg.serial
        self.mumu_root = self.cfg.mumu_root
        self.instance_index = self.cfg.instance_index
        self.prefer_backend = prefer_backend or self.cfg.prefer_backend
        self.backend = "none"
        self._maafw_ctrl: Any = None
        self._nemu: Optional[_DirectNemuIpc] = None
        self._size: Optional[Tuple[int, int]] = None

    def connect(self) -> str:
        if self.prefer_backend in ("auto", "maafw") and self._try_connect_maafw():
            self.backend = "maafw"
            return self.backend
        if self.prefer_backend in ("auto", "nemu_ipc") and self.mumu_root:
            ipc = _DirectNemuIpc(self.mumu_root, self.instance_index)
            if ipc.connect():
                self._nemu = ipc
                self.backend = "nemu_ipc"
                return self.backend
        self.backend = "adb"
        return self.backend

    def _try_connect_maafw(self) -> bool:
        try:
            from maa.controller import AdbController
            from maa.define import MaaAdbScreencapMethodEnum
            from maa.toolkit import Toolkit
        except Exception:
            return False

        try:
            devices = Toolkit.find_adb_devices()
            target = next((d for d in devices if d.address == self.serial), devices[0] if devices else None)
            if target is not None:
                self.adb_path = target.adb_path
                self.serial = target.address
                ctrl = AdbController(
                    adb_path=target.adb_path,
                    address=target.address,
                    screencap_methods=getattr(MaaAdbScreencapMethodEnum, "EmulatorExtras", MaaAdbScreencapMethodEnum.Default),
                    config=target.config,
                )
            elif self.mumu_root:
                extras = {"extras": {"mumu": {"enable": True, "path": self.mumu_root, "index": self.instance_index}}}
                ctrl = AdbController(
                    adb_path=self.adb_path,
                    address=self.serial,
                    screencap_methods=getattr(MaaAdbScreencapMethodEnum, "EmulatorExtras", MaaAdbScreencapMethodEnum.Default),
                    config=extras,
                )
            else:
                return False
            job = ctrl.post_connection().wait()
            if job.succeeded:
                test_img = ctrl.post_screencap().wait().get()
                if test_img is not None and test_img.size > 0:
                    self._maafw_ctrl = ctrl
                    return True
        except Exception:
            return False
        return False

    def screencap(self, save_path: Optional[pathlib.Path] = None) -> np.ndarray:
        if self.backend == "none":
            self.connect()
        if self.backend == "maafw" and self._maafw_ctrl is not None:
            img = self._maafw_ctrl.post_screencap().wait().get()
            if img is None:
                raise RuntimeError("maafw post_screencap returned None")
            arr = np.asarray(img, dtype=np.uint8)
        elif self.backend == "nemu_ipc" and self._nemu is not None:
            arr = self._nemu.screencap()
        else:
            arr = self._adb_screencap()
        self._size = (arr.shape[1], arr.shape[0])
        if save_path is not None:
            save_path.parent.mkdir(parents=True, exist_ok=True)
            ok, buf = cv2.imencode(".png", arr)
            if ok:
                save_path.write_bytes(buf.tobytes())
        return arr

    def _adb_screencap(self) -> np.ndarray:
        proc = subprocess.run(
            [self.adb_path, "-s", self.serial, "exec-out", "screencap", "-p"],
            capture_output=True,
            timeout=15,
            check=True,
        )
        pil_img = Image.open(io.BytesIO(proc.stdout)).convert("RGB")
        return cv2.cvtColor(np.asarray(pil_img, dtype=np.uint8), cv2.COLOR_RGB2BGR)

    def tap(self, x: int, y: int) -> None:
        if self.backend == "none":
            self.connect()
        if self.backend == "maafw" and self._maafw_ctrl is not None:
            self._maafw_ctrl.post_click(int(x), int(y)).wait()
            return
        if self.backend == "nemu_ipc" and self._nemu is not None and self._nemu.tap(x, y):
            return
        subprocess.run(
            [self.adb_path, "-s", self.serial, "shell", "input", "tap", str(int(x)), str(int(y))],
            capture_output=True,
            timeout=10,
            check=True,
        )

    def swipe(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        duration_ms: int = 250,
        start_hold_ms: int = 0,
        end_hold_ms: int = 60,
    ) -> None:
        if self.backend == "none":
            self.connect()
        if self.backend == "maafw" and self._maafw_ctrl is not None:
            self._maafw_ctrl.post_swipe(int(x1), int(y1), int(x2), int(y2), int(duration_ms)).wait()
            return
        if self.backend == "nemu_ipc" and self._nemu is not None and self._nemu.swipe(
            x1, y1, x2, y2, duration_ms, start_hold_ms=start_hold_ms, end_hold_ms=end_hold_ms
        ):
            return
        subprocess.run(
            [
                self.adb_path, "-s", self.serial, "shell", "input", "swipe",
                str(int(x1)), str(int(y1)), str(int(x2)), str(int(y2)), str(int(duration_ms)),
            ],
            capture_output=True,
            timeout=10,
            check=True,
        )

    def benchmark_all(self, n: int = 15) -> Dict[str, Any]:
        """Benchmark ADB, maafw, and direct NemuIpc screencap latency side by side."""
        def _stats(vals: List[float]) -> Dict[str, float]:
            return {
                "n": len(vals),
                "min_ms": round(min(vals), 2),
                "avg_ms": round(sum(vals) / len(vals), 2),
                "max_ms": round(max(vals), 2),
            }

        out: Dict[str, Any] = {}
        # 1. ADB baseline
        adb_vals: List[float] = []
        for _ in range(min(5, n)):
            t0 = time.perf_counter()
            self._adb_screencap()
            adb_vals.append((time.perf_counter() - t0) * 1000)
        out["adb"] = _stats(adb_vals)

        # 2. MaaFramework
        if self._try_connect_maafw():
            _ = self._maafw_ctrl.post_screencap().wait().get()
            mf_vals: List[float] = []
            for _ in range(n):
                t0 = time.perf_counter()
                _ = self._maafw_ctrl.post_screencap().wait().get()
                mf_vals.append((time.perf_counter() - t0) * 1000)
            out["maafw"] = _stats(mf_vals)
            self.backend = "maafw"

        # 3. Direct NemuIpc
        if self.mumu_root:
            ipc = _DirectNemuIpc(self.mumu_root, self.instance_index)
            if ipc.connect():
                try:
                    _ = ipc.screencap()
                    ni_vals: List[float] = []
                    for _ in range(n):
                        t0 = time.perf_counter()
                        _ = ipc.screencap()
                        ni_vals.append((time.perf_counter() - t0) * 1000)
                    out["nemu_ipc"] = _stats(ni_vals)
                finally:
                    ipc.close()
        return out

    def close(self) -> None:
        if self._nemu is not None:
            self._nemu.close()
            self._nemu = None
