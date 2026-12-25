"""Persistent local daemon (zero cold-start MuMu IPC + warm GPU OCR + AI self-play HTTP API)."""
from __future__ import annotations

import json
import pathlib
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict

from core.config import load_config
from core.device import UniversalDevice
from core.guides import GuideManager
from core.memory import GameMemory
from core.perception import LocalVision
from games.arknights.adapter import ArknightsAdapter
from games.arknights.compiler import (
    compile_playbook_to_copilot,
    fetch_or_load_level_json,
    sanitize_copilot_opers,
    validate_copilot_tiles,
)
from games.arknights.planner import auto_plan_stage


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
            if parsed.path == "/guide":
                game = (qs.get("game") or ["arknights"])[0].lower()
                query = (qs.get("query") or [""])[0].strip()
                if not query:
                    self._send_json(400, {"ok": False, "error": "missing query param"})
                    return
                res = guides.fetch_stage_guide(game, query)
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
