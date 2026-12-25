"""Persistent local daemon (zero cold-start MuMu IPC + warm GPU OCR + AI self-play HTTP API)."""
from __future__ import annotations

import base64
import json
import pathlib
import re
import subprocess
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict

import cv2

from core.config import load_config
from core.device import UniversalDevice
from core.guides import GuideManager
from core.memory import GameMemory
from core.perception import LocalVision
from core.safety import SafetyGuard
from core.som import annotate_som
from core.watcher import run_watch_rules
from games.arknights.adapter import ArknightsAdapter
from games.arknights.compiler import (
    compile_playbook_to_copilot,
    fetch_or_load_level_json,
    sanitize_copilot_opers,
    validate_copilot_tiles,
)
from games.arknights.planner import auto_plan_stage, build_stage_tactical_briefing
from games.arknights.tile_overlay import draw_arknights_tiles_overlay

APP_ALIASES: Dict[str, str] = {
    "bilibili": "tv.danmaku.bili",
    "bili": "tv.danmaku.bili",
    "arknights": "com.hypergryph.arknights",
    "settings": "com.android.settings",
    "chrome": "com.android.chrome",
}
KEYEVENT_MAP: Dict[str, str] = {
    "back": "4",
    "home": "3",
    "enter": "66",
    "vol_up": "24",
    "vol_down": "25",
    "esc": "111",
    "escape": "111",
}
_SAFE_PKG_RE = re.compile(r"^[A-Za-z0-9_.]+$")


def _draw_coord_grid_bgr(img, orig_w: int, orig_h: int):
    """Draw true-device-pixel coordinate grid + bottom card X ruler onto a BGR preview image."""
    out = img.copy()
    ph, pw = out.shape[:2]
    sx = pw / float(orig_w or pw)
    sy = ph / float(orig_h or ph)
    for x in range(100, orig_w, 200):
        px = int(round(x * sx))
        for y in range(0, ph, 10):
            cv2.line(out, (px, y), (px, min(ph - 1, y + 4)), (150, 235, 255), 1)
    for x in range(200, orig_w, 200):
        px = int(round(x * sx))
        cv2.line(out, (px, 0), (px, ph - 1), (120, 230, 255), 1)
        cv2.rectangle(out, (max(0, px - 18), 1), (min(pw - 1, px + 18), 15), (0, 0, 0), -1)
        cv2.putText(out, str(x), (max(1, px - 15), 12), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (125, 238, 255), 1, cv2.LINE_AA)
    for y in range(150, orig_h, 150):
        py = int(round(y * sy))
        cv2.line(out, (0, py), (pw - 1, py), (255, 228, 120), 1)
        cv2.rectangle(out, (1, max(0, py - 7)), (34, min(ph - 1, py + 7)), (0, 0, 0), -1)
        cv2.putText(out, str(y), (3, min(ph - 2, py + 4)), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (255, 238, 140), 1, cv2.LINE_AA)
    ry = int(round(orig_h * 0.79 * sy))
    cv2.line(out, (0, ry), (pw - 1, ry), (90, 215, 255), 1)
    for x in range(100, orig_w, 100):
        px = int(round(x * sx))
        cv2.line(out, (px, ry - 4), (px, ry + 4), (90, 215, 255), 1)
        cv2.rectangle(out, (max(0, px - 17), max(0, ry - 18)), (min(pw - 1, px + 17), max(1, ry - 5)), (0, 0, 0), -1)
        col = (110, 235, 255) if x % 200 == 0 else (240, 240, 240)
        cv2.putText(out, str(x), (max(1, px - 15), max(10, ry - 7)), cv2.FONT_HERSHEY_SIMPLEX, 0.34, col, 1, cv2.LINE_AA)
    return out


def serve_daemon(host: str = "127.0.0.1", port: int = 18765, prefer_backend: str = "auto") -> None:
    cfg = load_config()
    device = UniversalDevice(cfg=cfg, prefer_backend=prefer_backend)
    vision = LocalVision()
    guides = GuideManager()
    lock = threading.Lock()
    t_start = time.time()

    backend = device.connect()
    frame0 = device.screencap()
    ocr_backend = vision.warmup(frame0)
    print(f"[DAEMON] Ready on http://{host}:{port} | device={backend} ({frame0.shape[1]}x{frame0.shape[0]}) | ocr={ocr_backend}", flush=True)

    class Handler(BaseHTTPRequestHandler):
        def _send_json(self, code: int, payload: Dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def _read_body(self) -> Dict[str, Any]:
            n = int(self.headers.get("Content-Length") or "0")
            if n <= 0:
                return {}
            return json.loads(self.rfile.read(n).decode("utf-8"))

        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            if parsed.path == "/health":
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "backend": device.backend,
                        "ocr_backend": vision.ocr_backend,
                        "uptime_sec": round(time.time() - t_start, 2),
                    },
                )
                return
            if parsed.path == "/peek":
                grid_enabled = (qs.get("grid") or ["1"])[0].strip().lower() not in ("0", "false", "no")
                width = max(320, min(int((qs.get("width") or ["800" if grid_enabled else "640"])[0]), 1280))
                quality = max(35, min(int((qs.get("quality") or ["68" if grid_enabled else "55"])[0]), 90))
                with lock:
                    t_all = time.perf_counter()
                    img = device.screencap()
                    cap_ms = (time.perf_counter() - t_all) * 1000
                h, w = img.shape[:2]
                if w > width:
                    nh = max(1, int(h * width / w))
                    small = cv2.resize(img, (width, nh), interpolation=cv2.INTER_AREA)
                else:
                    small = img
                if grid_enabled:
                    small = _draw_coord_grid_bgr(small, w, h)
                ok_enc, buf = cv2.imencode(".jpg", small, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
                if not ok_enc:
                    self._send_json(500, {"ok": False, "error": "jpeg_encode_failed"})
                    return
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "skip_ocr": True,
                        "grid": grid_enabled,
                        "backend": device.backend,
                        "size": [w, h],
                        "preview_size": [small.shape[1], small.shape[0]],
                        "cap_ms": round(cap_ms, 2),
                        "total_ms": round((time.perf_counter() - t_all) * 1000, 2),
                        "preview_b64": base64.b64encode(buf.tobytes()).decode("ascii"),
                    },
                )
                return
            if parsed.path == "/inspect":
                roi_param = (qs.get("roi") or [""])[0].strip()
                with lock:
                    t0 = time.perf_counter()
                    img = device.screencap()
                    cap_ms = (time.perf_counter() - t0) * 1000
                    roi = None
                    if roi_param:
                        parts = [int(float(x)) for x in roi_param.split(",")]
                        if len(parts) == 4:
                            roi = (parts[0], parts[1], parts[2], parts[3])
                    t1 = time.perf_counter()
                    boxes = vision.ocr_boxes(img, roi=roi)
                    ocr_ms = (time.perf_counter() - t1) * 1000
                self._send_json(
                    200,
                    {
                        "ok": True,
                        "backend": device.backend,
                        "ocr_backend": vision.ocr_backend,
                        "size": [img.shape[1], img.shape[0]],
                        "cap_ms": round(cap_ms, 2),
                        "ocr_ms": round(ocr_ms, 2),
                        "elements": boxes[:35],
                    },
                )
                return
            if parsed.path == "/screen":
                mode = (qs.get("mode") or ["som"])[0].strip().lower()
                stage = (qs.get("stage") or [""])[0].strip().upper()
                width = max(480, min(int((qs.get("width") or ["800"])[0]), 1280))
                quality = max(40, min(int((qs.get("quality") or ["72"])[0]), 90))
                with lock:
                    t_all = time.perf_counter()
                    img = device.screencap()
                    cap_ms = (time.perf_counter() - t_all) * 1000
                h, w = img.shape[:2]
                if mode == "arknights_tiles":
                    if not stage:
                        self._send_json(400, {"ok": False, "error": "mode=arknights_tiles requires stage param"})
                        return
                    out_bgr, info = draw_arknights_tiles_overlay(img, stage, maa_dir=cfg.maa_dir, preview_width=width)
                    ok_enc, buf = cv2.imencode(".jpg", out_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
                    self._send_json(
                        200,
                        {
                            "ok": bool(info.get("ok")) and ok_enc,
                            "mode": mode,
                            "stage_id": stage,
                            "size": [w, h],
                            "cap_ms": round(cap_ms, 2),
                            "melee_tiles": info.get("melee_tiles") or [],
                            "ranged_tiles": info.get("ranged_tiles") or [],
                            "error": info.get("error", ""),
                            "preview_b64": base64.b64encode(buf.tobytes()).decode("ascii") if ok_enc else "",
                        },
                    )
                    return
                if mode == "grid":
                    nh = max(1, int(round(h * width / float(w)))) if w > width else h
                    small = cv2.resize(img, (width, nh), interpolation=cv2.INTER_AREA) if w > width else img
                    small = _draw_coord_grid_bgr(small, w, h)
                    ok_enc, buf = cv2.imencode(".jpg", small, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
                    self._send_json(
                        200,
                        {
                            "ok": bool(ok_enc),
                            "mode": mode,
                            "size": [w, h],
                            "cap_ms": round(cap_ms, 2),
                            "ocr_ms": 0,
                            "preview_b64": base64.b64encode(buf.tobytes()).decode("ascii") if ok_enc else "",
                        },
                    )
                    return
                with lock:
                    t_ocr = time.perf_counter()
                    out_bgr, elements = annotate_som(img, vision, preview_width=width)
                    ocr_ms = (time.perf_counter() - t_ocr) * 1000
                ok_enc, buf = cv2.imencode(".jpg", out_bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
                self._send_json(
                    200,
                    {
                        "ok": bool(ok_enc),
                        "mode": "som",
                        "size": [w, h],
                        "cap_ms": round(cap_ms, 2),
                        "ocr_ms": round(ocr_ms, 2),
                        "count": len(elements),
                        "elements": elements,
                        "preview_b64": base64.b64encode(buf.tobytes()).decode("ascii") if ok_enc else "",
                    },
                )
                return
            if parsed.path == "/guide":
                game = (qs.get("game") or ["arknights"])[0].lower()
                query = (qs.get("query") or [""])[0].strip()
                if not query:
                    self._send_json(400, {"ok": False, "error": "missing query param"})
                    return
                res = guides.fetch_stage_guide(game, query)
                if game == "arknights":
                    notes_raw = (GameMemory("arknights").load().get("reviews") or {}).get(query.upper()) or []
                    note_texts = [str(n.get("note") or "") for n in notes_raw[-5:] if n.get("note")]
                    briefing = build_stage_tactical_briefing(query, guide=res, memory_notes=note_texts)
                    self._send_json(200, {"ok": True, "game": game, **briefing})
                    return
                self._send_json(200, {"ok": True, **res})
                return
            if parsed.path == "/memory":
                game = (qs.get("game") or ["arknights"])[0].lower()
                self._send_json(200, {"ok": True, "memory": GameMemory(game).load()})
                return
            if parsed.path == "/plan":
                game = (qs.get("game") or ["arknights"])[0].lower()
                stage = (qs.get("stage") or ["0-6"])[0].upper()
                if game != "arknights":
                    self._send_json(400, {"ok": False, "error": f"Auto-planner currently supports arknights, got {game}"})
                    return
                try:
                    t0 = time.perf_counter()
                    guide = guides.fetch_stage_guide("arknights", stage)
                    plan = auto_plan_stage(stage, guide=guide)
                    plan["plan_ms"] = round((time.perf_counter() - t0) * 1000, 1)
                    self._send_json(200, {"ok": True, **plan})
                except Exception as exc:
                    self._send_json(500, {"ok": False, "error": str(exc)})
                return
            self._send_json(404, {"ok": False, "error": "not_found"})

        def do_POST(self) -> None:
            parsed = urllib.parse.urlparse(self.path)
            body = self._read_body()
            if parsed.path == "/tap":
                with lock:
                    t0 = time.perf_counter()
                    device.tap(int(body["x"]), int(body["y"]))
                    ms = (time.perf_counter() - t0) * 1000
                self._send_json(200, {"ok": True, "tap_ms": round(ms, 2)})
                return
            if parsed.path == "/swipe":
                with lock:
                    t0 = time.perf_counter()
                    device.swipe(
                        int(body["x1"]),
                        int(body["y1"]),
                        int(body["x2"]),
                        int(body["y2"]),
                        int(body.get("duration_ms", 250)),
                    )
                    ms = (time.perf_counter() - t0) * 1000
                self._send_json(200, {"ok": True, "swipe_ms": round(ms, 2)})
                return
            if parsed.path == "/open_app":
                raw_pkg = str(body.get("package") or "").strip()
                pkg = APP_ALIASES.get(raw_pkg.lower(), raw_pkg)
                if not pkg or not _SAFE_PKG_RE.match(pkg):
                    self._send_json(400, {"ok": False, "error": f"invalid package or alias: {raw_pkg}"})
                    return
                with lock:
                    r = subprocess.run(
                        [device.adb_path, "-s", device.serial, "shell", "monkey", "-p", pkg, "-c", "android.intent.category.LAUNCHER", "1"],
                        capture_output=True,
                        text=True,
                        timeout=12,
                    )
                self._send_json(200, {"ok": r.returncode == 0, "package": pkg})
                return
            if parsed.path == "/keyevent":
                raw_key = str(body.get("key") or "").strip().lower()
                code = KEYEVENT_MAP.get(raw_key, raw_key)
                if not code.isdigit():
                    self._send_json(400, {"ok": False, "error": f"unsupported key: {raw_key}"})
                    return
                with lock:
                    r = subprocess.run(
                        [device.adb_path, "-s", device.serial, "shell", "input", "keyevent", code],
                        capture_output=True,
                        text=True,
                        timeout=10,
                    )
                self._send_json(200, {"ok": r.returncode == 0, "key": raw_key, "code": code})
                return
            if parsed.path == "/batch":
                steps = body.get("steps") or []
                if not isinstance(steps, list) or not steps:
                    self._send_json(400, {"ok": False, "error": "batch requires non-empty steps list"})
                    return
                results = []
                has_deploy = False
                t_all = time.perf_counter()
                with lock:
                    for st in steps[:25]:
                        if not isinstance(st, dict):
                            continue
                        sa = str(st.get("action") or st.get("type") or "").strip().lower()
                        if sa == "tap":
                            device.tap(int(st["x"]), int(st["y"]))
                            results.append({"action": "tap", "ok": True})
                        elif sa == "swipe":
                            device.swipe(
                                int(st.get("x1", st.get("x", 0))),
                                int(st.get("y1", st.get("y", 0))),
                                int(st["x2"]),
                                int(st["y2"]),
                                int(st.get("duration_ms", 250)),
                            )
                            results.append({"action": "swipe", "ok": True})
                        elif sa == "deploy":
                            has_deploy = True
                            fw, fh = (device._size or (1600, 900))
                            px_pause = int(st.get("pause_x", round(fw * 0.955)))
                            py_pause = int(st.get("pause_y", round(fh * 0.065)))
                            if st.get("pause_first"):
                                device.tap(px_pause, py_pause)
                                time.sleep(0.18)
                            cx, cy = int(st.get("card_x", st.get("x", 0))), int(st.get("card_y", st.get("y", 0))) or int(round(fh * 0.90))
                            tx, ty = int(st.get("tile_x", st.get("x2", 0))), int(st.get("tile_y", st.get("y2", 0)))
                            d = str(st.get("direction") or "left").lower()
                            dist = int(st.get("dir_dist", 200))
                            ddx, ddy = {"left": (-dist, 0), "right": (dist, 0), "up": (0, -dist), "down": (0, dist)}.get(d, (-dist, 0))
                            device.swipe(cx, cy, tx, ty, int(st.get("drag_ms", 280)), start_hold_ms=130, end_hold_ms=90)
                            time.sleep(0.18)
                            device.swipe(tx, ty, tx + ddx, ty + ddy, int(st.get("dir_ms", 200)), start_hold_ms=30, end_hold_ms=60)
                            if st.get("unpause_sec"):
                                time.sleep(0.14)
                                device.tap(px_pause, py_pause)
                                time.sleep(max(0.0, min(float(st["unpause_sec"]), 15.0)))
                                device.tap(px_pause, py_pause)
                            elif st.get("unpause_after"):
                                time.sleep(0.14)
                                device.tap(px_pause, py_pause)
                            results.append({"action": "deploy", "ok": True, "direction": d})
                        elif sa in ("sleep", "wait"):
                            sec = max(0.0, min(float(st.get("sec", float(st.get("ms", 100)) / 1000.0)), 15.0))
                            time.sleep(sec)
                            results.append({"action": "sleep", "ok": True, "sec": sec})
                        else:
                            results.append({"action": sa, "ok": False, "error": "unsupported_step"})
                    raw_rp = body.get("return_preview")
                    want_preview = has_deploy if raw_rp is None else bool(raw_rp)
                    grid_enabled = True if body.get("grid") is None else bool(body.get("grid"))
                    preview_payload: Dict[str, Any] = {}
                    if want_preview:
                        time.sleep(0.22)
                        snap = device.screencap()
                        sh, sw = snap.shape[:2]
                        sm = cv2.resize(snap, (800, max(1, int(sh * 800 / sw))), interpolation=cv2.INTER_AREA) if sw > 800 else snap
                        if grid_enabled:
                            sm = _draw_coord_grid_bgr(sm, sw, sh)
                        ok_enc, buf = cv2.imencode(".jpg", sm, [int(cv2.IMWRITE_JPEG_QUALITY), 68])
                        if ok_enc:
                            preview_payload = {
                                "size": [sw, sh],
                                "grid": grid_enabled,
                                "preview_size": [sm.shape[1], sm.shape[0]],
                                "preview_b64": base64.b64encode(buf.tobytes()).decode("ascii"),
                            }
                self._send_json(200, {"ok": True, "results": results, "elapsed_ms": round((time.perf_counter() - t_all) * 1000, 1), **preview_payload})
                return
            if parsed.path == "/watch_and_act":
                rules = body.get("rules") or []
                if not isinstance(rules, list):
                    self._send_json(400, {"ok": False, "error": "rules must be a list"})
                    return
                with lock:
                    res = run_watch_rules(
                        device,
                        vision,
                        rules=rules,
                        stop_when=body.get("stop_when") if isinstance(body.get("stop_when"), dict) else None,
                        max_duration_sec=float(body.get("max_duration_sec", 35.0)),
                        poll_interval_ms=int(body.get("poll_interval_ms", 250)),
                        safety=SafetyGuard(),
                    )
                last_bgr = res.pop("last_frame_bgr", None)
                if last_bgr is not None:
                    lh, lw = last_bgr.shape[:2]
                    sm = cv2.resize(last_bgr, (640, max(1, int(round(lh * 640 / float(lw))))), interpolation=cv2.INTER_AREA) if lw > 640 else last_bgr
                    ok_enc, buf = cv2.imencode(".jpg", sm, [int(cv2.IMWRITE_JPEG_QUALITY), 60])
                    if ok_enc:
                        res["preview_b64"] = base64.b64encode(buf.tobytes()).decode("ascii")
                        res["preview_size"] = [sm.shape[1], sm.shape[0]]
                self._send_json(200, res)
                return
            if parsed.path == "/playbook/validate":
                stage_id = str(body.get("stage_id") or "").strip().upper()
                if not stage_id:
                    self._send_json(400, {"ok": False, "error": "missing stage_id"})
                    return
                try:
                    lvl_json = fetch_or_load_level_json(stage_id)
                    if body.get("copilot"):
                        cp = sanitize_copilot_opers(body["copilot"])
                    elif body.get("playbook"):
                        cp = compile_playbook_to_copilot(body["playbook"], stage_name=stage_id, level_json=lvl_json)
                    else:
                        self._send_json(400, {"ok": False, "error": "provide playbook or copilot"})
                        return
                    tiles = validate_copilot_tiles(cp, lvl_json)
                    self._send_json(200, {"ok": True, "valid": True, "validated_tiles": tiles, "copilot": cp})
                except Exception as exc:
                    self._send_json(400, {"ok": False, "valid": False, "error": str(exc)})
                return
            if parsed.path == "/memory/review":
                game = str(body.get("game") or "arknights").lower()
                stage_id = str(body.get("stage_id") or "").strip().upper()
                note = str(body.get("note") or "").strip()
                if not stage_id or not note:
                    self._send_json(400, {"ok": False, "error": "stage_id and note are required"})
                    return
                GameMemory(game).append_review_note(stage_id, note)
                self._send_json(200, {"ok": True, "saved": True})
                return
            if parsed.path == "/run":
                game = str(body.get("game") or "arknights").lower()
                stage_id = str(body.get("stage") or "").strip().upper()
                if game != "arknights" or not stage_id:
                    self._send_json(400, {"ok": False, "error": "Currently /run supports game=arknights with non-empty stage"})
                    return
                mode = str(body.get("mode") or "practice").lower()
                practice = mode != "formal"
                out_dir = pathlib.Path(str(body.get("out_dir") or f"runs/daemon_{stage_id.replace('-', '').lower()}"))
                try:
                    with lock:
                        adapter = ArknightsAdapter(device, vision, guides, GameMemory(game))
                        report = adapter.run_stage(
                            stage_id,
                            out_dir=out_dir,
                            practice=practice,
                            custom_playbook=body.get("playbook"),
                            custom_copilot=body.get("copilot"),
                        )
                    self._send_json(200, {"ok": True, "report": report})
                except Exception as exc:
                    self._send_json(500, {"ok": False, "error": str(exc)})
                return
            self._send_json(404, {"ok": False, "error": "not_found"})

    server = ThreadingHTTPServer((host, port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        device.close()
