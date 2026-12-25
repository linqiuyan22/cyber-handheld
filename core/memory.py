"""Cradle/Voyager-inspired persistent per-game memory (tactics + UI patterns + run history)."""
from __future__ import annotations

import json
import pathlib
import time
from typing import Any, Dict, List, Optional

DEFAULT_MEMORY_ROOT = pathlib.Path(__file__).resolve().parent.parent / "memory"


class GameMemory:
    def __init__(self, game: str, root: pathlib.Path = DEFAULT_MEMORY_ROOT):
        self.game = game.lower()
        self.dir = root / self.game
        self.dir.mkdir(parents=True, exist_ok=True)
        self.notes_file = self.dir / "notes.json"
        self.example_file = self.dir / "notes.example.json"

    def load(self) -> Dict[str, Any]:
        if self.notes_file.exists():
            return json.loads(self.notes_file.read_text(encoding="utf-8"))
        if self.example_file.exists():
            return json.loads(self.example_file.read_text(encoding="utf-8"))
        return {"game": self.game, "stages": {}, "ui_patterns": {}, "reviews": {}, "runs": []}

    def save(self, data: Dict[str, Any]) -> None:
        data["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        self.notes_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    def get_stage_playbook(self, stage_id: str) -> Optional[Dict[str, Any]]:
        return (self.load().get("stages") or {}).get(stage_id)

    def record_ui_pattern(self, name: str, keywords: List[str], norm_xy: Optional[List[float]] = None) -> None:
        data = self.load()
        data.setdefault("ui_patterns", {})[name] = {
            "keywords": keywords,
            "norm_xy": norm_xy,
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        }
        self.save(data)

    def append_review_note(self, stage_id: str, note: str) -> None:
        data = self.load()
        revs = data.setdefault("reviews", {}).setdefault(stage_id, [])
        revs.append({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "note": str(note)})
        data["reviews"][stage_id] = revs[-20:]
        self.save(data)

    def record_run_result(self, stage_id: str, result: Dict[str, Any]) -> None:
        data = self.load()
        runs = data.setdefault("runs", [])
        runs.append({"at": time.strftime("%Y-%m-%dT%H:%M:%S"), "stage_id": stage_id, **result})
        data["runs"] = runs[-30:]
        self.save(data)
