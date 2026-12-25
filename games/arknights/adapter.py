"""Arknights plugin for cyber-handheld (PRTS.wiki + red-line + optional MAA executor)."""
from __future__ import annotations

import json
import pathlib
import re
import sys
import threading
import time
from typing import Any, Dict, List, Optional

import numpy as np

from core.perception import LocalVision
from core.safety import SafetyGuard
from games.arknights.compiler import (
    compile_playbook_to_copilot,
    fetch_or_load_level_json,
    sanitize_copilot_opers,
    validate_copilot_tiles,
)
from games.arknights.redline import sample_flowing_red_path
from games.base import GameAdapter


def _has_practice_banner(img_bgr: np.ndarray) -> float:
    h, w = img_bgr.shape[:2]
    crop = img_bgr[int(h * 45 / 900) : int(h * 90 / 900), int(w * 560 / 1600) : int(w * 1040 / 1600)].astype(np.int16)
    b, g, r = crop[:, :, 0], crop[:, :, 1], crop[:, :, 2]
    return float(((r > 70) & (r - g > 30) & (r - b > 30)).mean())


def _is_battle_active(img_bgr: np.ndarray, vision: Optional[LocalVision] = None) -> bool:
    h, w = img_bgr.shape[:2]
    if _has_practice_banner(img_bgr) > 0.25:
        pbox = img_bgr[int(h * 25 / 900) : int(h * 110 / 900), int(w * 1470 / 1600) : int(w * 1565 / 1600)]
        if float(((pbox[:, :, 0] > 210) & (pbox[:, :, 1] > 210) & (pbox[:, :, 2] > 210)).mean()) > 0.08:
            return True
    if vision is not None:
        roi = (int(w * 0.22), 0, w, int(h * 0.13))
        for item in vision.ocr_boxes(img_bgr, roi=roi):
            txt = item["text"].strip().upper().replace(" ", "")
            cx = item["center"][0]
            if cx > w * 0.72 and txt in ("1X", "2X", "1×", "2×", "IX"):
                return True
            if cx < w * 0.65:
                m = re.fullmatch(r"(\d+)/(\d+)", txt)
                if m and 0 < int(m.group(2)) <= 200:
                    return True
    return False


class ArknightsAdapter(GameAdapter):
    game_id = "arknights"

    def observe_state(self) -> Dict[str, Any]:
        img = self.device.screencap()
        boxes = self.vision.ocr_boxes(img)
        return {
            "game": self.game_id,
            "backend": self.device.backend,
            "size": [img.shape[1], img.shape[0]],
            "texts": [b["text"] for b in boxes[:35]],
            "elements": boxes[:25],
        }

    def fetch_guide(self, query: str) -> Dict[str, Any]:
        return self.guides.fetch_stage_guide(self.game_id, query)

    def fetch_operator(self, name: str) -> Dict[str, Any]:
        return self.guides.fetch_operator(self.game_id, name)

    def _has_top_right_skip(self, img_bgr: np.ndarray) -> Optional[Dict[str, Any]]:
        h, w = img_bgr.shape[:2]
        return self.vision.find_text(img_bgr, ["SKIP", "跳过"], roi=(int(w * 0.78), 0, w, int(h * 0.18)), min_score=0.55)

    def _dismiss_story_skip(self, img_bgr: np.ndarray) -> bool:
        h, w = img_bgr.shape[:2]
        hit = self._has_top_right_skip(img_bgr)
        if not hit:
            return False
        if _is_battle_active(img_bgr, vision=self.vision):
            # In-battle speech bubble covers || with 跳过▸: tap bubble text directly to avoid modal.
            self.device.tap(int(w * 0.38), int(h * 0.18))
            time.sleep(0.6)
            return True
        self.device.tap(*hit["center"])
        time.sleep(0.9)
        dlg = self.device.screencap()
        conf = self.vision.find_text(
            dlg, ["确认", "确定", "YES", "OK"], roi=(int(w * 0.48), int(h * 0.58), int(w * 0.85), int(h * 0.82)), min_score=0.55
        )
        if conf:
            self.device.tap(*conf["center"])
        else:
            self.device.tap(int(w * 0.67), int(h * 0.69))
            time.sleep(0.7)
            if self._has_top_right_skip(self.device.screencap()):
                self.device.tap(int(w * 0.75), int(h * 0.69))
        time.sleep(1.0)
        return True

    def _ensure_overlay(self, overlay_dir: pathlib.Path) -> pathlib.Path:
        tasks_file = overlay_dir / "resource" / "tasks" / "tasks.json"
        tasks_file.parent.mkdir(parents=True, exist_ok=True)
        overlay = {
            "BattleStartPre": {"algorithm": "JustReturn", "action": "Stop"},
            "BattleStartAll": {"algorithm": "JustReturn", "action": "Stop"},
            "SkipForbiddenOperConfirm": {"algorithm": "JustReturn", "action": "Stop"},
            "Copilot@ClickCornerUntilStartButton": {"algorithm": "JustReturn", "action": "Stop"},
        }
        tasks_file.write_text(json.dumps(overlay, ensure_ascii=False, indent=2), encoding="utf-8")
        return overlay_dir

    def _has_stage_panel_start(self, img_bgr: np.ndarray, practice: bool) -> Optional[Dict[str, Any]]:
        h, w = img_bgr.shape[:2]
        kws = ["演习"] if practice else ["开始行动"]
        return self.vision.find_text(img_bgr, kws, roi=(int(w * 0.58), int(h * 0.80), w, h), min_score=0.55)

    def _has_prep_start_button(self, img_bgr: np.ndarray) -> bool:
        h, w = img_bgr.shape[:2]
        if self._has_stage_panel_start(img_bgr, False) or self._has_stage_panel_start(img_bgr, True):
            return False
        roi = (int(w * 0.78), int(h * 0.50), int(w * 0.94), int(h * 0.84))
        return self.vision.find_text(img_bgr, ["开始", "行动", "START", "OPERATION"], roi=roi, min_score=0.50) is not None

    def _build_copilot_from_memory(self, stage_id: str) -> Dict[str, Any]:
        saved = self.memory.get_stage_playbook(stage_id)
        if not saved:
            raise RuntimeError(f"No saved playbook in memory for stage {stage_id}")
        if saved.get("copilot"):
            return sanitize_copilot_opers(saved["copilot"])
        if saved.get("playbook"):
            return compile_playbook_to_copilot(saved["playbook"], stage_name=stage_id, level_json=fetch_or_load_level_json(stage_id))
        raise RuntimeError(f"Memory entry for {stage_id} has neither copilot nor playbook")

    def _run_maa_copilot(self, copilot_path: pathlib.Path, out_dir: pathlib.Path, timeout_sec: float = 200.0) -> Dict[str, Any]:
        maa_dir_str = self.device.cfg.maa_dir
        if not maa_dir_str:
            raise RuntimeError("Set arknights.maa_dir in config.yaml (or CYBER_HANDHELD_MAA_DIR env var) to use MAA battle executor.")
        maa_dir = pathlib.Path(maa_dir_str)
        py_path = str(maa_dir / "Python")
        if py_path not in sys.path:
            sys.path.insert(0, py_path)
        from asst.asst import Asst
        from asst.utils import InstanceOptionType, Message

        overlay_dir = self._ensure_overlay(out_dir / "maa_overlay")
        user_dir = out_dir / "maa_user"
        user_dir.mkdir(parents=True, exist_ok=True)
        if not Asst.load(path=maa_dir, incremental_path=overlay_dir, user_dir=user_dir):
            raise RuntimeError(f"Asst.load failed for {maa_dir}")

        events: List[Dict[str, Any]] = []
        deploys: List[str] = []
        fastest_screencap: Dict[str, Any] = {}
        lock = threading.Lock()

        @Asst.CallBackType
        def cb(msg, details, arg):
            try:
                m_name = Message(msg).name
            except Exception:
                m_name = f"Msg({msg})"
            try:
                d = json.loads(details.decode("utf-8")) if details else {}
            except Exception:
                d = {}
            with lock:
                events.append({"t": round(time.time(), 3), "msg": m_name, "details": d})
                if m_name == "SubTaskExtraInfo":
                    inner = d.get("details") or {}
                    if inner.get("action") == "Deploy":
                        deploys.append(str(inner.get("target") or inner.get("doc") or ""))
                elif m_name == "ConnectionInfo" and d.get("what") == "FastestWayToScreencap":
                    fastest_screencap.update(d.get("details") or {})

        # Key for MaaCore v6.x: MUST be "MuMuEmulator12" to activate MumuExtras (~12 ms).
        if self.device.mumu_root:
            try:
                Asst.set_connection_extras(
                    "MuMuEmulator12",
                    {"enable": True, "path": self.device.mumu_root, "index": self.device.instance_index},
                )
            except Exception:
                pass

        asst = Asst(callback=cb)
        asst.set_instance_option(InstanceOptionType.touch_type, "maatouch")
        asst.set_instance_option(InstanceOptionType.deployment_with_pause, "1")
        if not asst.connect(self.device.adb_path, self.device.serial, "MuMuEmulator12"):
            if not asst.connect(self.device.adb_path, self.device.serial, "General"):
                raise RuntimeError(f"MAA connect failed for {self.device.serial}")

        t0 = time.time()
        asst.append_task("Copilot", {"filename": str(copilot_path.resolve()), "formation": False})
        if not asst.start():
            raise RuntimeError("MAA asst.start() returned False")

        prev_frame: Optional[np.ndarray] = None
        last_motion_t = t0
        while asst.running() and (time.time() - t0) < timeout_sec:
            frame = self.device.screencap()
            if prev_frame is not None and self.vision.frame_diff_mad(prev_frame, frame) > 1.5:
                last_motion_t = time.time()
            elif (time.time() - last_motion_t) > 3.5 and self._has_top_right_skip(frame) is not None:
                hf, wf = frame.shape[:2]
                self.device.tap(int(wf * 0.38), int(hf * 0.18))
                last_motion_t = time.time()
            prev_frame = frame
            time.sleep(0.45)

        if asst.running():
            asst.stop()
        return {
            "elapsed_sec": round(time.time() - t0, 2),
            "deploys": deploys,
            "deploy_count": len(deploys),
            "fastest_screencap": fastest_screencap,
            "errors": [e for e in events if "Error" in e["msg"]],
            "completed": any(e["msg"] == "TaskChainCompleted" for e in events),
        }

    def run_stage(self, stage_id: str, out_dir: pathlib.Path, practice: bool = True, **kwargs: Any) -> Dict[str, Any]:
        out_dir.mkdir(parents=True, exist_ok=True)
        stage_id = stage_id.strip().upper()
        guide = self.fetch_guide(stage_id)
        copilot = self._build_copilot_from_memory(stage_id)
        saved = self.memory.get_stage_playbook(stage_id) or {}
        lvl_json = fetch_or_load_level_json(stage_id)
        if lvl_json is not None and not saved.get("skip_tile_validate"):
            validate_copilot_tiles(copilot, lvl_json)

        copilot_path = out_dir / f"copilot_{stage_id.replace('-', '').lower()}.json"
        copilot_path.write_text(json.dumps(copilot, ensure_ascii=False, indent=2), encoding="utf-8")

        before = self.device.screencap(out_dir / "01_before.png")
        h, w = before.shape[:2]
        for _ in range(3):
            if self.vision.find_text(before, ["任务失败", "行动结束", "点击画面以继续"], min_score=0.60):
                self.device.tap(int(w * 0.50), int(h * 0.50))
                time.sleep(1.8)
                before = self.device.screencap(out_dir / "01_before.png")
            else:
                break

        btn_hit = self._has_stage_panel_start(before, practice=practice)
        if btn_hit is None and not self._has_prep_start_button(before):
            node = self.vision.find_text(before, [stage_id], roi=(0, int(h * 0.16), w, int(h * 0.78)), min_score=0.60)
            if not node:
                raise RuntimeError(f"Could not find stage node '{stage_id}' on map.")
            self.device.tap(*node["center"])
            time.sleep(1.3)
            before = self.device.screencap(out_dir / "01b_stage_panel.png")
            btn_hit = self._has_stage_panel_start(before, practice=practice)

        if practice:
            already_blue, _ = SafetyGuard.check_practice_start_safe(before, self.vision)
            if not already_blue:
                self.device.tap(*(btn_hit["center"] if btn_hit else (int(w * 1162 / 1600), int(h * 825 / 900))))
                time.sleep(1.8)
            prep = self.device.screencap(out_dir / "02_prep.png")
            is_blue, rgb_info = SafetyGuard.check_practice_start_safe(prep, self.vision)
            if not is_blue:
                raise RuntimeError(f"ABORT: Start button is NOT verified blue Practice PLAN ({rgb_info})")
            self.device.tap(int(w * 1375 / 1600), int(h * 650 / 900))
        else:
            if not self._has_prep_start_button(before):
                self.device.tap(*(btn_hit["center"] if btn_hit else (int(w * 1440 / 1600), int(h * 825 / 900))))
                time.sleep(2.0)
            prep = self.device.screencap(out_dir / "02_prep.png")
            if self._dismiss_story_skip(prep):
                time.sleep(1.5)
                prep = self.device.screencap(out_dir / "02b_after_story.png")
            if self._has_prep_start_button(prep):
                self.device.tap(int(w * 1375 / 1600), int(h * 650 / 900))

        t_enter = time.time()
        active = False
        while (time.time() - t_enter) < 40.0:
            time.sleep(0.6)
            frame = self.device.screencap()
            in_b = _is_battle_active(frame, vision=self.vision)
            sk = self._has_top_right_skip(frame)
            if in_b and sk is not None:
                self.device.tap(int(w * 0.38), int(h * 0.18))
                continue
            if in_b and sk is None:
                if self.vision.find_text(frame, ["PAUSE", "暂停中"], roi=(int(w * 0.35), int(h * 0.35), int(w * 0.65), int(h * 0.60)), min_score=0.60):
                    self.device.tap(int(w * 0.95), int(h * 0.07))
                    time.sleep(0.6)
                self.device.screencap(out_dir / "03_battle_start.png")
                active = True
                break
            if sk is not None:
                self._dismiss_story_skip(frame)
                continue
            if self._has_prep_start_button(frame):
                self.device.tap(int(w * 1375 / 1600), int(h * 650 / 900))
        if not active:
            raise RuntimeError("Battle HUD did not appear within 40s.")

        redline = sample_flowing_red_path(self.device, samples=3, interval=0.15)
        maa_res = self._run_maa_copilot(copilot_path, out_dir, timeout_sec=200.0)
        tw = time.time()
        while (time.time() - tw) < 90.0 and _is_battle_active(self.device.screencap(), vision=self.vision):
            time.sleep(1.5)
        time.sleep(2.0)
        self.device.screencap(out_dir / "05_result.png")
        report = {
            "game": self.game_id,
            "stage": stage_id,
            "practice": practice,
            "device_backend": self.device.backend,
            "guide_found": bool(guide.get("found")),
            "guide_url": guide.get("url"),
            "redline_hint": redline,
            "maa": maa_res,
        }
        (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return report
