"""Universal action SafetyGuard: blocks real-money payments ONLY.

In-game gacha/pulls (抽卡/寻访), Sanity spend (消耗理智), and normal in-game shops
are completely allowed so your AI companion can genuinely play on its own account.
"""
from __future__ import annotations

from typing import Dict, Optional, Sequence, Tuple

import numpy as np

from core.perception import LocalVision

DEFAULT_FORBIDDEN_KEYWORDS: Tuple[str, ...] = (
    "充值",
    "确认支付",
    "立即支付",
    "微信支付",
    "支付宝",
    "实名支付",
)


class SafetyGuard:
    def __init__(self, forbidden_keywords: Sequence[str] = DEFAULT_FORBIDDEN_KEYWORDS) -> None:
        self.forbidden_keywords = tuple(k.lower() for k in forbidden_keywords)

    def check_text_safe(self, text: str) -> Tuple[bool, Optional[str]]:
        t = str(text or "").lower()
        for kw in self.forbidden_keywords:
            if kw in t:
                return False, f"blocked_keyword:{kw}"
        return True, None

    def check_tap_safe(
        self,
        img_bgr: np.ndarray,
        vision: LocalVision,
        x: int,
        y: int,
        pad: int = 45,
        allow_override: bool = False,
    ) -> Tuple[bool, str]:
        if allow_override:
            return True, "override"
        h, w = img_bgr.shape[:2]
        roi = (max(0, x - pad * 2), max(0, y - pad), min(w, x + pad * 2), min(h, y + pad))
        for item in vision.ocr_boxes(img_bgr, roi=roi):
            ok, reason = self.check_text_safe(item["text"])
            if not ok:
                return False, f"{reason} (near '{item['text']}')"
        return True, "safe"

    @staticmethod
    def check_practice_start_safe(
        img_bgr: np.ndarray,
        vision: LocalVision,
        norm_box: Tuple[float, float, float, float] = (1300 / 1600, 470 / 900, 1465 / 1600, 800 / 900),
    ) -> Tuple[bool, Dict[str, float]]:
        ok, blue_frac, orange_frac = vision.check_region_blue_vs_orange(img_bgr, norm_box=norm_box)
        return ok, {"blue_frac": round(blue_frac, 3), "orange_frac": round(orange_frac, 3)}
