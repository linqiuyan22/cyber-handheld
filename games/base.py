"""GameAdapter interface so adding a new game never modifies core/."""
from __future__ import annotations

import pathlib
from abc import ABC, abstractmethod
from typing import Any, Dict

from core.device import UniversalDevice
from core.guides import GuideManager
from core.memory import GameMemory
from core.perception import LocalVision


class GameAdapter(ABC):
    game_id: str = "generic"

    def __init__(
        self,
        device: UniversalDevice,
        vision: LocalVision,
        guides: GuideManager,
        memory: GameMemory,
    ) -> None:
        self.device = device
        self.vision = vision
        self.guides = guides
        self.memory = memory

    @abstractmethod
    def observe_state(self) -> Dict[str, Any]: ...

    @abstractmethod
    def fetch_guide(self, query: str) -> Dict[str, Any]: ...

    @abstractmethod
    def run_stage(self, stage_id: str, out_dir: pathlib.Path, **kwargs: Any) -> Dict[str, Any]: ...
