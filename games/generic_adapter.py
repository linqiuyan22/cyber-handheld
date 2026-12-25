"""Universal adapter for ANY Android game or app inside the emulator."""
from __future__ import annotations

import pathlib
from typing import Any, Dict, List, Optional

from core.loop import UniversalGameLoop
from core.safety import SafetyGuard
from games.base import GameAdapter


class GenericGameAdapter(GameAdapter):
    game_id = "generic"

    def __init__(self, device, vision, guides, memory, safety: Optional[SafetyGuard] = None) -> None:
        super().__init__(device, vision, guides, memory)
        self.safety = safety or SafetyGuard()

    def observe_state(self) -> Dict[str, Any]:
        img = self.device.screencap()
        boxes = self.vision.ocr_boxes(img)
        return {
            "game": self.game_id,
            "backend": self.device.backend,
            "size": [img.shape[1], img.shape[0]],
            "texts": [b["text"] for b in boxes[:40]],
            "elements": boxes[:25],
        }

    def fetch_guide(self, query: str) -> Dict[str, Any]:
        return self.guides.fetch_stage_guide(self.game_id, query)

    def execute_action(self, act: Dict[str, Any]) -> str:
        atype = str(act.get("type") or "").lower()
        if atype == "tap_text":
            img = self.device.screencap()
            hit = self.vision.find_text(img, list(act.get("keywords") or []))
            if not hit:
                return "text_not_found"
            ok, reason = self.safety.check_tap_safe(img, self.vision, *hit["center"])
            if not ok:
                return f"blocked({reason})"
            self.device.tap(*hit["center"])
            return f"tapped_text({hit['text']}@{hit['center']})"
        if atype == "tap":
            img = self.device.screencap()
            x, y = int(act["x"]), int(act["y"])
            ok, reason = self.safety.check_tap_safe(img, self.vision, x, y)
            if not ok:
                return f"blocked({reason})"
            self.device.tap(x, y)
            return f"tapped({x},{y})"
        if atype == "swipe":
            self.device.swipe(
                int(act["x1"]), int(act["y1"]), int(act["x2"]), int(act["y2"]), int(act.get("duration_ms", 250))
            )
            return "swiped"
        if atype == "wait":
            import time

            time.sleep(min(5.0, float(act.get("sec", 1.0))))
            return "waited"
        return f"unsupported_action({atype})"

    def run_stage(
        self,
        stage_id: str,
        out_dir: pathlib.Path,
        goal: str = "",
        brain: Any = None,
        watch_sec: float = 0.0,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        out_dir.mkdir(parents=True, exist_ok=True)
        img = self.device.screencap(out_dir / "01_current.png")
        obs = self.observe_state()
        guide = self.fetch_guide(goal or stage_id) if (goal or stage_id) else {}
        executed: List[str] = []
        if brain is not None and getattr(brain, "enabled", False):
            resp = brain.ask(
                event="plan",
                stage_id=stage_id or goal,
                prompt=f"Goal: {goal or stage_id}. Guide: {guide.get('briefing', '')[:400]}",
                state=obs,
                image_bgr=img,
            )
            for act in (resp.get("playbook") or {}).get("immediate_actions") or []:
                executed.append(self.execute_action(act))
        loop_report = None
        if watch_sec > 0:
            loop = UniversalGameLoop(self.device, self.vision, self.memory, safety=self.safety, brain=brain)
            loop_report = loop.run(
                stage_id=stage_id or goal or "generic",
                guide_briefing=str(guide.get("briefing") or ""),
                max_sec=watch_sec,
                apply_actions_fn=lambda acts: [self.execute_action(a) for a in acts],
            )
        return {
            "game": self.game_id,
            "backend": self.device.backend,
            "observed_texts": obs["texts"][:20],
            "guide_found": bool(guide.get("found")),
            "executed_actions": executed,
            "loop": loop_report,
        }
