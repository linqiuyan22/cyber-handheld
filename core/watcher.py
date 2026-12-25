"""Universal fast-local condition-trigger loop (`watch_and_act`) for ANY Android game or app."""
from __future__ import annotations

import threading
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np

from core.perception import LocalVision
from core.safety import SafetyGuard


def _resolve_roi(roi: Optional[Sequence[float]], w: int, h: int) -> Optional[Tuple[int, int, int, int]]:
    if not roi or len(roi) != 4:
        return None
    x1, y1, x2, y2 = [float(v) for v in roi]
    if 0.0 <= x1 <= 1.0 and 0.0 <= y1 <= 1.0 and 0.0 < x2 <= 1.0 and 0.0 < y2 <= 1.0:
        return (int(round(x1 * w)), int(round(y1 * h)), int(round(x2 * w)), int(round(y2 * h)))
    return (
        max(0, min(w - 1, int(round(x1)))),
        max(0, min(h - 1, int(round(y1)))),
        max(1, min(w, int(round(x2)))),
        max(1, min(h, int(round(y2)))),
    )


def _match_keywords(boxes: List[Dict[str, Any]], keywords: Sequence[str]) -> Optional[Dict[str, Any]]:
    kws = [str(k).strip().lower() for k in keywords if str(k).strip()]
    if not kws:
        return None
    best: Optional[Dict[str, Any]] = None
    for b in boxes:
        txt = str(b.get("text") or "").lower()
        if any(k in txt for k in kws):
            if best is None or float(b.get("score", 0.0)) > float(best.get("score", 0.0)):
                best = b
    return best


def run_watch_rules(
    device: Any,
    vision: LocalVision,
    rules: Sequence[Dict[str, Any]],
    stop_when: Optional[Dict[str, Any]] = None,
    max_duration_sec: float = 35.0,
    poll_interval_ms: int = 250,
    safety: Optional[SafetyGuard] = None,
    stop_event: Optional[threading.Event] = None,
) -> Dict[str, Any]:
    """Execute local condition->action rules at ~4 Hz with zero cloud round-trips inside the loop."""
    max_dur = max(0.5, min(float(max_duration_sec), 180.0))
    poll_sec = max(0.08, min(float(poll_interval_ms) / 1000.0, 2.0))

    norm_rules: List[Dict[str, Any]] = []
    for idx, r in enumerate(rules or []):
        if not isinstance(r, dict):
            continue
        norm_rules.append(
            {
                "id": str(r.get("id") or f"rule_{idx + 1}"),
                "once": bool(r.get("once", True)),
                "cooldown_sec": max(0.2, float(r.get("cooldown_sec", 1.0))),
                "when": dict(r.get("when") or {}),
                "actions": list(r.get("actions") or []),
                "fired": False,
                "last_fired": -999.0,
            }
        )

    t0 = time.monotonic()
    prev_frame: Optional[np.ndarray] = None
    last_frame: Optional[np.ndarray] = None
    triggered: List[Dict[str, Any]] = []
    ticks = 0
    finished_reason = "timeout"

    def _eval_when(
        when: Dict[str, Any],
        elapsed: float,
        mad: float,
        ocr_cache: Dict[Optional[Tuple[int, int, int, int]], List[Dict[str, Any]]],
        frame: np.ndarray,
    ) -> Tuple[bool, Optional[Dict[str, Any]]]:
        fh, fw = frame.shape[:2]
        if not when:
            return False, None
        after_sec = when.get("after_sec")
        if after_sec is not None and elapsed < float(after_sec):
            return False, None
        px_gt = when.get("pixel_change_gt")
        if px_gt is not None and mad <= float(px_gt):
            return False, None

        t_pres = when.get("text_present") or []
        t_abs = when.get("text_absent") or []
        matched_box: Optional[Dict[str, Any]] = None
        if t_pres or t_abs:
            roi = _resolve_roi(when.get("roi"), fw, fh)
            if roi not in ocr_cache:
                ocr_cache[roi] = vision.ocr_boxes(frame, roi=roi)
            boxes = ocr_cache[roi]
            if t_pres:
                matched_box = _match_keywords(boxes, t_pres)
                if matched_box is None:
                    return False, None
            if t_abs:
                if _match_keywords(boxes, t_abs) is not None:
                    return False, None
        return True, matched_box

    def _run_actions(
        actions: Sequence[Dict[str, Any]],
        matched_box: Optional[Dict[str, Any]],
        frame: np.ndarray,
        ocr_cache: Dict[Optional[Tuple[int, int, int, int]], List[Dict[str, Any]]],
    ) -> List[str]:
        ran: List[str] = []
        fh, fw = frame.shape[:2]
        for act in actions:
            if not isinstance(act, dict):
                continue
            at = str(act.get("action") or act.get("type") or "").strip().lower()
            if at == "tap":
                tx: Optional[int] = None
                ty: Optional[int] = None
                if "x" in act and "y" in act:
                    tx, ty = int(act["x"]), int(act["y"])
                elif act.get("target"):
                    kw = str(act["target"]).strip()
                    hit = None
                    if matched_box and kw.lower() in str(matched_box.get("text") or "").lower():
                        hit = matched_box
                    else:
                        if None not in ocr_cache:
                            ocr_cache[None] = vision.ocr_boxes(frame, roi=None)
                        hit = _match_keywords(ocr_cache[None], [kw])
                    if hit:
                        tx, ty = int(hit["center"][0]), int(hit["center"][1])
                elif matched_box is not None:
                    tx, ty = int(matched_box["center"][0]), int(matched_box["center"][1])
                if tx is None or ty is None:
                    ran.append("tap:target_not_found")
                    continue
                if safety is not None:
                    ok_s, reason = safety.check_tap_safe(frame, vision, tx, ty)
                    if not ok_s:
                        ran.append(f"tap:blocked({reason})")
                        continue
                device.tap(tx, ty)
                ran.append(f"tap({tx},{ty})")
            elif at == "swipe":
                x1 = int(act.get("x1", act.get("x", 0)))
                y1 = int(act.get("y1", act.get("y", 0)))
                x2 = int(act.get("x2", 0))
                y2 = int(act.get("y2", 0))
                dur = int(act.get("duration_ms", 250))
                try:
                    device.swipe(
                        x1,
                        y1,
                        x2,
                        y2,
                        dur,
                        start_hold_ms=int(act.get("start_hold_ms", 0)),
                        end_hold_ms=int(act.get("end_hold_ms", 60)),
                    )
                except TypeError:
                    device.swipe(x1, y1, x2, y2, dur)
                ran.append(f"swipe({x1},{y1}->{x2},{y2})")
            elif at in ("sleep", "wait"):
                sec = max(0.0, min(float(act.get("sec", float(act.get("ms", 150)) / 1000.0)), 10.0))
                time.sleep(sec)
                ran.append(f"sleep({sec:.2f}s)")
            else:
                ran.append(f"unsupported({at})")
        return ran

    has_recurring = any(not r["once"] for r in norm_rules)

    while (time.monotonic() - t0) < max_dur:
        if stop_event is not None and stop_event.is_set():
            finished_reason = "stopped"
            break
        ticks += 1
        elapsed = time.monotonic() - t0
        frame = device.screencap()
        last_frame = frame
        mad = 0.0 if prev_frame is None else float(vision.frame_diff_mad(prev_frame, frame))
        prev_frame = frame

        ocr_cache: Dict[Optional[Tuple[int, int, int, int]], List[Dict[str, Any]]] = {}

        if stop_when:
            hit_stop, _ = _eval_when(stop_when, elapsed, mad, ocr_cache, frame)
            if hit_stop:
                finished_reason = "stop_when"
                break

        for r in norm_rules:
            if r["once"] and r["fired"]:
                continue
            if (elapsed - r["last_fired"]) < r["cooldown_sec"]:
                continue
            ok, matched = _eval_when(r["when"], elapsed, mad, ocr_cache, frame)
            if ok:
                ran = _run_actions(r["actions"], matched, frame, ocr_cache)
                r["fired"] = True
                r["last_fired"] = elapsed
                triggered.append({"t": round(elapsed, 2), "rule_id": r["id"], "actions_run": ran})

        if norm_rules and not has_recurring and all(r["fired"] for r in norm_rules) and not stop_when:
            finished_reason = "all_rules_fired"
            break

        time.sleep(poll_sec)

    return {
        "ok": True,
        "finished_reason": finished_reason,
        "elapsed_sec": round(time.monotonic() - t0, 2),
        "ticks": ticks,
        "triggered": triggered,
        "last_frame_bgr": last_frame,
    }
