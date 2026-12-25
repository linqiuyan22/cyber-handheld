"""Arknights plugin for cyber-handheld (PRTS.wiki + red-line + optional MAA executor)."""
from __future__ import annotations

import json
import pathlib
import re
import sys
import threading
import time
from typing import Any, Callable, Dict, List, Optional

import cv2
import numpy as np

from core.perception import LocalVision
from core.safety import SafetyGuard
from games.arknights.compiler import (
    compile_playbook_to_copilot,
    fetch_or_load_level_json,
    sanitize_copilot_opers,
    validate_copilot_tiles,
)
from games.arknights.planner import auto_plan_stage
from games.arknights.redline import sample_flowing_red_path
from games.base import GameAdapter


def _has_practice_banner(img_bgr: np.ndarray) -> float:
    h, w = img_bgr.shape[:2]
    crop = img_bgr[int(h * 45 / 900) : int(h * 90 / 900), int(w * 560 / 1600) : int(w * 1040 / 1600)].astype(np.int16)
    b, g, r = crop[:, :, 0], crop[:, :, 1], crop[:, :, 2]
    return float(((r > 70) & (r - g > 30) & (r - b > 30)).mean())


def _is_battle_active(img_bgr: np.ndarray, vision: Optional[LocalVision] = None) -> bool:
    """Fast <1ms pixel/HUD battle detection with ROI OCR fallback only when uncertain.

    Checks the dark center-top HUD strip + blue rook life shield alongside orange enemy icon
    so fiery orange maps (e.g. Episode 00) never trigger false positives.
    """
    h, w = img_bgr.shape[:2]
    bar = cv2.cvtColor(
        img_bgr[int(h * 0.02) : int(h * 0.07), int(w * 0.42) : int(w * 0.52)],
        cv2.COLOR_BGR2GRAY,
    )
    hud_dark = float((bar < 95).mean())

    bcrop = img_bgr[int(h * 0.015) : int(h * 0.078), int(w * 0.515) : int(w * 0.568)].astype(np.int16)
    bb, bg, br = bcrop[:, :, 0], bcrop[:, :, 1], bcrop[:, :, 2]
    has_blue_rook = float(((bb > 155) & (bb - br > 40) & (bg > 95)).mean()) > 0.025

    # 1. Fast Practice banner path (requires dark HUD strip + blue rook life shield)
    if hud_dark > 0.45 and has_blue_rook and _has_practice_banner(img_bgr) > 0.25:
        return True

    # 2. Fast Formal/Tutorial battle HUD check (<0.5ms)
    ecrop = img_bgr[int(h * 0.015) : int(h * 0.08), int(w * 0.37) : int(w * 0.43)].astype(np.int16)
    eb, eg, er = ecrop[:, :, 0], ecrop[:, :, 1], ecrop[:, :, 2]
    enemy_orange_frac = float(((er > 170) & (er - eb > 80) & (eg > 55) & (eg < 195)).mean())
    has_enemy_orange = 0.03 < enemy_orange_frac < 0.45
    if hud_dark > 0.55 and has_enemy_orange and has_blue_rook:
        return True

    # 3. Fallback ROI OCR only when pixel heuristic is inconclusive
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

    def _read_sanity_text(self, img_bgr: np.ndarray) -> str:
        h, w = img_bgr.shape[:2]
        roi = (int(w * 0.78), 0, w, int(h * 0.12))
        hits = self.vision.ocr_boxes(img_bgr, roi=roi)
        return " ".join(x["text"] for x in hits)

    def _find_stage_node_with_swipe(self, stage_id: str, initial_img: np.ndarray, out_dir: pathlib.Path) -> Optional[Dict[str, Any]]:
        """Find a stage node on the Episode map, swiping horizontally up to 2 times if off-screen."""
        img = initial_img
        h, w = img.shape[:2]
        for attempt in range(3):
            hit = self.vision.find_text(img, [stage_id], roi=(0, int(h * 0.16), w, int(h * 0.78)), min_score=0.60)
            if hit and not (hit["center"][0] > w * 0.75 and hit["center"][1] < h * 0.20):
                return hit
            if attempt < 2:
                print(f"[NAV] '{stage_id}' not visible yet, swiping map left (try {attempt + 1}/2)...", flush=True)
                self.device.swipe(int(w * 0.76), int(h * 0.50), int(w * 0.28), int(h * 0.50), 320)
                time.sleep(1.1)
                img = self.device.screencap(out_dir / f"01_map_swipe{attempt + 1}.png")
        return None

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

    def _build_copilot(
        self,
        stage_id: str,
        guide: Optional[Dict[str, Any]] = None,
        custom_playbook: Optional[Dict[str, Any]] = None,
        custom_copilot: Optional[Dict[str, Any]] = None,
        roster: Optional[List[str]] = None,
    ) -> tuple[Dict[str, Any], Optional[Dict[str, Any]], str]:
        if custom_copilot is not None:
            return sanitize_copilot_opers(custom_copilot), None, "custom_copilot"
        if custom_playbook is not None:
            return (
                compile_playbook_to_copilot(
                    custom_playbook, stage_name=stage_id, level_json=fetch_or_load_level_json(stage_id)
                ),
                None,
                "custom_playbook",
            )
        saved = self.memory.get_stage_playbook(stage_id)
        if saved:
            if saved.get("copilot"):
                return sanitize_copilot_opers(saved["copilot"]), None, "memory"
            if saved.get("playbook"):
                return (
                    compile_playbook_to_copilot(
                        saved["playbook"], stage_name=stage_id, level_json=fetch_or_load_level_json(stage_id)
                    ),
                    None,
                    "memory",
                )
        # No custom or saved plan -> auto-plan from ArknightsGameData + PRTS.plus!
        planned = auto_plan_stage(stage_id, roster=roster, guide=guide)
        print(f"[AUTO-PLAN] {planned['briefing']['summary']}", flush=True)
        return planned["copilot"], planned["briefing"], "auto_planner"

    def _run_maa_copilot(
        self,
        copilot_path: pathlib.Path,
        out_dir: pathlib.Path,
        timeout_sec: float = 200.0,
        stop_event: Optional[threading.Event] = None,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
    ) -> Dict[str, Any]:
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
        t_last_deploy = [0.0]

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
                        t_last_deploy[0] = time.time()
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
        adb_str = str(self.device.adb_path)
        if not asst.connect(adb_str, str(self.device.serial), "MuMuEmulator12"):
            if not asst.connect(adb_str, str(self.device.serial), "General"):
                raise RuntimeError(f"MAA connect failed for {self.device.serial}")

        t0 = time.time()
        asst.append_task("Copilot", {"filename": str(copilot_path.resolve()), "formation": False})
        if not asst.start():
            raise RuntimeError("MAA asst.start() returned False")

        mid_saved = False
        last_skip_check_t = t0 - 2.0
        while asst.running() and (time.time() - t0) < timeout_sec:
            if stop_event is not None and stop_event.is_set():
                print("  [STOP] stop_event set; stopping MAA Copilot", flush=True)
                asst.stop()
                break
            now = time.time()
            elapsed = now - t0
            frame = self.device.screencap()
            # <0.5ms dark-banner fast check first; only run ROI OCR when a speech banner appears!
            if (now - last_skip_check_t) >= 1.2:
                last_skip_check_t = now
                is_banner, _ = LocalVision.has_dark_story_banner(frame)
                if is_banner and self._has_top_right_skip(frame) is not None:
                    hf, wf = frame.shape[:2]
                    print(f"  [STORY] Mid-battle bubble detected at {elapsed:.1f}s; tapping bubble", flush=True)
                    self.device.tap(int(wf * 0.38), int(hf * 0.18))
            with lock:
                n_dep = len(deploys)
                dt_last = (now - t_last_deploy[0]) if t_last_deploy[0] > 0 else 0.0
                if progress_cb is not None:
                    try:
                        progress_cb({"elapsed_sec": round(elapsed, 1), "deploy_count": n_dep, "deploys": list(deploys)})
                    except Exception:
                        pass
            if not mid_saved and ((n_dep >= 4 and dt_last >= 8.0) or elapsed >= 40.0):
                self.device.screencap(out_dir / "04_midbattle.png")
                mid_saved = True
                print(f"  [SHOT] 04_midbattle.png at {elapsed:.1f}s (deploys={n_dep})", flush=True)
            time.sleep(0.45)

        if asst.running():
            asst.stop()
        if not mid_saved:
            self.device.screencap(out_dir / "04_midbattle.png")

        asst_log = user_dir / "debug" / "asst.log"
        skill_warnings = 0
        if asst_log.exists():
            txt = asst_log.read_text(encoding="utf-8", errors="ignore")
            skill_warnings = txt.count("cannot use skill index 1")

        return {
            "elapsed_sec": round(time.time() - t0, 2),
            "deploys": deploys,
            "deploy_count": len(deploys),
            "fastest_screencap": fastest_screencap,
            "skill_index_warnings": skill_warnings,
            "errors": [e for e in events if "Error" in e["msg"]],
            "completed": any(e["msg"] == "TaskChainCompleted" for e in events),
        }

    def run_stage(
        self,
        stage_id: str,
        out_dir: pathlib.Path,
        practice: bool = True,
        custom_playbook: Optional[Dict[str, Any]] = None,
        custom_copilot: Optional[Dict[str, Any]] = None,
        roster: Optional[List[str]] = None,
        stop_event: Optional[threading.Event] = None,
        progress_cb: Optional[Callable[[Dict[str, Any]], None]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        out_dir.mkdir(parents=True, exist_ok=True)
        stage_id = stage_id.strip().upper()
        guide = self.fetch_guide(stage_id)
        t_plan = time.perf_counter()
        copilot, auto_briefing, plan_source = self._build_copilot(
            stage_id, guide=guide, custom_playbook=custom_playbook, custom_copilot=custom_copilot, roster=roster
        )
        plan_ms = round((time.perf_counter() - t_plan) * 1000, 1)
        saved = self.memory.get_stage_playbook(stage_id) or {}
        lvl_json = fetch_or_load_level_json(stage_id)
        if lvl_json is not None and not (plan_source == "memory" and saved.get("skip_tile_validate")):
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

        sanity_before = self._read_sanity_text(before)
        already_in_battle = _is_battle_active(before, vision=self.vision)
        if already_in_battle:
            active = True
            if self.vision.find_text(before, ["PAUSE", "暂停中"], roi=(int(w * 0.35), int(h * 0.35), int(w * 0.65), int(h * 0.60)), min_score=0.60):
                self.device.tap(int(w * 0.955), int(h * 0.065))
                time.sleep(0.55)
            self.device.screencap(out_dir / "03_battle_start.png")
        else:
            top_panel_txt = " ".join(
                x["text"] for x in self.vision.ocr_boxes(before, roi=(int(w * 0.62), 0, w, int(h * 0.22)))
            )
            panel_matches = (stage_id in top_panel_txt.upper()) or (stage_id.replace("0", "O") in top_panel_txt.upper())
            btn_hit = self._has_stage_panel_start(before, practice=practice) if panel_matches else None
            if btn_hit is None and not self._has_prep_start_button(before):
                node = self._find_stage_node_with_swipe(stage_id, before, out_dir)
                if not node:
                    raise RuntimeError(f"Could not find stage node '{stage_id}' on map.")
                self.device.tap(*node["center"])
                time.sleep(1.3)
                before = self.device.screencap(out_dir / "01b_stage_panel.png")
                sanity_before = self._read_sanity_text(before)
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
                if LocalVision.has_dark_story_banner(frame)[0]:
                    # Squad-prep PRTS tutorial tooltip (e.g. 0-7 Support Unit tip) has no SKIP icon.
                    self.device.tap(int(w * 0.38), int(h * 0.18))
                    continue
                if self._has_prep_start_button(frame):
                    self.device.tap(int(w * 1375 / 1600), int(h * 650 / 900))
            if not active:
                raise RuntimeError("Battle HUD did not appear within 40s.")

        redline = sample_flowing_red_path(self.device, samples=3, interval=0.15)
        maa_res = self._run_maa_copilot(copilot_path, out_dir, timeout_sec=200.0, stop_event=stop_event, progress_cb=progress_cb)
        tw = time.time()
        res_img = self.device.screencap()
        while (time.time() - tw) < 90.0:
            if not _is_battle_active(res_img, vision=self.vision):
                break
            self._dismiss_story_skip(res_img)
            time.sleep(1.5)
            res_img = self.device.screencap()
        # Wait past black fade transition until settlement screen is clearly visible
        t_res = time.time()
        while (time.time() - t_res) < 12.0:
            cand = self.device.screencap()
            if float(cand.mean()) > 22.0 and self.vision.find_text(cand, ["行动结束", "MISSION", "首次掉落", "任务失败"], min_score=0.55):
                res_img = cand
                break
            if float(cand.mean()) > 22.0:
                res_img = cand
            time.sleep(0.7)
        self.device.screencap(out_dir / "05_result.png")
        result_texts: List[str] = []
        battle_outcome = "unknown"
        try:
            r_boxes = self.vision.ocr_boxes(res_img)
            result_texts = [str(b.get("text") or "").strip() for b in r_boxes[:12] if str(b.get("text") or "").strip()]
            joined = " ".join(result_texts).upper()
            if "任务失败" in joined or "MISSION FAILED" in joined:
                battle_outcome = "failed"
            elif "行动结束" in joined or "MISSION RESULTS" in joined:
                battle_outcome = "cleared"
        except Exception:
            pass

        sanity_after = ""
        for step in range(8):
            cur = self.device.screencap()
            if self._dismiss_story_skip(cur):
                continue
            top_r = self._read_sanity_text(cur)
            has_map_hint = bool(
                self.vision.find_text(
                    cur,
                    ["EPISODE", "当前进度", "演习", "开始行动", stage_id],
                    roi=(0, int(h * 0.2), w, h),
                    min_score=0.65,
                )
            )
            has_result_hint = bool(self.vision.find_text(cur, ["行动结束", "MISSION", "首次掉落", "等级提升"], min_score=0.65))
            if has_map_hint and not has_result_hint and step >= 1:
                sanity_after = top_r
                break
            self.device.tap(int(w * 0.50), int(h * 0.52))
            time.sleep(2.0)
        self.device.screencap(out_dir / "06a_after_map.png")

        report = {
            "game": self.game_id,
            "stage": stage_id,
            "practice": practice,
            "device_backend": self.device.backend,
            "ocr_backend": self.vision.ocr_backend,
            "plan_source": plan_source,
            "auto_planned": auto_briefing is not None,
            "plan_ms": plan_ms,
            "briefing": auto_briefing,
            "guide_found": bool(guide.get("found")),
            "guide_url": guide.get("url"),
            "sanity_before_ocr": sanity_before,
            "sanity_after_ocr": sanity_after,
            "battle_outcome": battle_outcome,
            "result_texts": result_texts,
            "redline_hint": redline,
            "skill_index_warnings": maa_res.get("skill_index_warnings", 0),
            "maa": maa_res,
        }
        self.memory.record_run_result(
            stage_id,
            {
                "practice": practice,
                "completed": maa_res["completed"],
                "deploys": maa_res["deploy_count"],
                "fastest_screencap": maa_res["fastest_screencap"],
                "elapsed_sec": maa_res["elapsed_sec"],
            },
        )
        (out_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return report
