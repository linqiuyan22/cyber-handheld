"""Fast-local / slow-VLM closed control loop for ANY Android/MuMu game."""
from __future__ import annotations

import time
from typing import Any, Callable, Dict, List, Optional, Sequence

import numpy as np

from core.device import UniversalDevice
from core.memory import GameMemory
from core.perception import LocalVision
from core.playbook import validate_playbook
from core.safety import SafetyGuard


class UniversalGameLoop:
    def __init__(
        self,
        device: UniversalDevice,
        vision: LocalVision,
        memory: GameMemory,
        safety: Optional[SafetyGuard] = None,
        brain: Any = None,
        poll_interval_sec: float = 0.5,
        stall_sec: float = 10.0,
        interrupt_cooldown_sec: float = 8.0,
        popup_dismiss_keywords: Sequence[str] = ("跳过", "点击继续", "继续", "知道了"),
    ) -> None:
        self.device = device
        self.vision = vision
        self.memory = memory
        self.safety = safety or SafetyGuard()
        self.brain = brain
        self.poll_interval_sec = poll_interval_sec
        self.stall_sec = stall_sec
        self.interrupt_cooldown_sec = interrupt_cooldown_sec
        self.popup_dismiss_keywords = tuple(popup_dismiss_keywords)

    def run(
        self,
        stage_id: str,
        guide_briefing: str = "",
        max_sec: float = 30.0,
        max_ticks: Optional[int] = None,
        anomaly_fn: Optional[Callable[[np.ndarray], Optional[str]]] = None,
        pause_fn: Optional[Callable[[], None]] = None,
        resume_fn: Optional[Callable[[], None]] = None,
        apply_actions_fn: Optional[Callable[[List[Dict[str, Any]]], List[str]]] = None,
        done_fn: Optional[Callable[[np.ndarray], bool]] = None,
        allow_popup_skip: bool = True,
    ) -> Dict[str, Any]:
        t0 = time.time()
        last_change_t = t0
        last_interrupt_t = -999.0
        prev_frame: Optional[np.ndarray] = None
        ticks = 0
        popups_dismissed: List[str] = []
        interrupts: List[Dict[str, Any]] = []
        applied_actions: List[str] = []
        finished_reason = "timeout"

        while (time.time() - t0) < max_sec:
            if max_ticks is not None and ticks >= max_ticks:
                finished_reason = "max_ticks"
                break
            ticks += 1
            frame = self.device.screencap()
            if done_fn is not None and done_fn(frame):
                finished_reason = "done"
                break
            mad = 999.0 if prev_frame is None else self.vision.frame_diff_mad(prev_frame, frame)
            if mad > 1.8:
                last_change_t = time.time()
            prev_frame = frame

            if allow_popup_skip and self.popup_dismiss_keywords:
                hit = self.vision.find_text(frame, self.popup_dismiss_keywords, min_score=0.72)
                if hit:
                    ok, _ = self.safety.check_tap_safe(frame, self.vision, *hit["center"])
                    if ok:
                        self.device.tap(*hit["center"])
                        popups_dismissed.append(hit["text"])
                        self.memory.record_ui_pattern(
                            f"popup_{hit['text']}",
                            [hit["text"]],
                            [round(hit["center"][0] / frame.shape[1], 3), round(hit["center"][1] / frame.shape[0], 3)],
                        )
                        time.sleep(self.poll_interval_sec)
                        continue

            reason = anomaly_fn(frame) if anomaly_fn is not None else None
            if reason is None and (time.time() - last_change_t) >= self.stall_sec:
                reason = f"screen_stall_{round(time.time() - last_change_t, 1)}s"

            if reason and (time.time() - last_interrupt_t) >= self.interrupt_cooldown_sec:
                last_interrupt_t = time.time()
                ev_rec: Dict[str, Any] = {"t": round(time.time() - t0, 2), "reason": reason, "escalated": False}
                if self.brain is not None and getattr(self.brain, "enabled", False):
                    if pause_fn is not None:
                        pause_fn()
                    obs_texts = [b["text"] for b in self.vision.ocr_boxes(frame)[:25]]
                    resp = self.brain.ask(
                        event="interrupt",
                        stage_id=stage_id,
                        prompt=f"Anomaly: {reason}. Guide: {guide_briefing[:400]}",
                        state={"reason": reason, "texts": obs_texts, "tick": ticks},
                        image_bgr=frame,
                    )
                    ev_rec["escalated"] = True
                    ev_rec["brain_ok"] = bool(resp.get("ok"))
                    ok_pb, errs, norm_pb = validate_playbook(resp.get("playbook") or {})
                    ev_rec["playbook_valid"] = ok_pb
                    if errs:
                        ev_rec["playbook_errors"] = errs
                    acts = norm_pb.get("immediate_actions") or []
                    if acts and apply_actions_fn is not None:
                        res_acts = apply_actions_fn(acts)
                        applied_actions.extend(res_acts)
                        ev_rec["applied"] = res_acts
                    if resume_fn is not None:
                        resume_fn()
                interrupts.append(ev_rec)
                last_change_t = time.time()
            time.sleep(self.poll_interval_sec)

        review_note = None
        if self.brain is not None and getattr(self.brain, "enabled", False):
            rev = self.brain.ask(
                event="review",
                stage_id=stage_id,
                prompt=f"Ended ({finished_reason}). interrupts={len(interrupts)}, popups={popups_dismissed}",
                state={"finished_reason": finished_reason, "ticks": ticks, "applied_actions": applied_actions},
            )
            review_note = (rev.get("playbook") or {}).get("review_notes") or rev.get("summary")
            if review_note:
                self.memory.append_review_note(stage_id, str(review_note))

        summary = {
            "stage_id": stage_id,
            "finished_reason": finished_reason,
            "elapsed_sec": round(time.time() - t0, 2),
            "ticks": ticks,
            "popups_dismissed": popups_dismissed,
            "interrupts": interrupts,
            "applied_actions": applied_actions,
            "review_note": review_note,
        }
        self.memory.record_run_result(stage_id, summary)
        return summary
