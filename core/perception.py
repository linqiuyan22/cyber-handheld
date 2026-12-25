"""Universal local perception (RapidOCR + OpenCV) with ROI benchmarking."""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np


class LocalVision:
    def __init__(self) -> None:
        self._ocr: Any = None

    def _ensure_ocr(self) -> Any:
        if self._ocr is None:
            from rapidocr_onnxruntime import RapidOCR

            self._ocr = RapidOCR()
        return self._ocr

    def ocr_boxes(self, img_bgr: np.ndarray, roi: Optional[Tuple[int, int, int, int]] = None) -> List[Dict[str, Any]]:
        ox, oy = 0, 0
        target = img_bgr
        if roi is not None:
            x1, y1, x2, y2 = roi
            ox, oy = int(x1), int(y1)
            target = img_bgr[oy : int(y2), ox : int(x2)]
        raw, _ = self._ensure_ocr()(target)
        out: List[Dict[str, Any]] = []
        if not raw:
            return out
        for box, text, score in raw:
            xs = [p[0] + ox for p in box]
            ys = [p[1] + oy for p in box]
            out.append(
                {
                    "text": str(text).strip(),
                    "score": float(score),
                    "box": [int(min(xs)), int(min(ys)), int(max(xs)), int(max(ys))],
                    "center": (int(sum(xs) / len(xs)), int(sum(ys) / len(ys))),
                }
            )
        return out

    def find_text(
        self,
        img_bgr: np.ndarray,
        keywords: Sequence[str],
        roi: Optional[Tuple[int, int, int, int]] = None,
        min_score: float = 0.55,
    ) -> Optional[Dict[str, Any]]:
        kws = [k.lower() for k in keywords]
        best: Optional[Dict[str, Any]] = None
        for item in self.ocr_boxes(img_bgr, roi=roi):
            txt = item["text"].lower()
            if item["score"] < min_score:
                continue
            if any(k in txt for k in kws):
                if best is None or item["score"] > best["score"]:
                    best = item
        return best

    def benchmark_ocr(self, img_bgr: np.ndarray) -> Dict[str, Any]:
        """Measure warm full-screen OCR vs compact HUD ROI OCR."""
        h, w = img_bgr.shape[:2]
        _ = self.ocr_boxes(img_bgr, roi=(0, 0, int(w * 0.25), int(h * 0.12)))  # warmup
        t0 = time.perf_counter()
        full_hits = self.ocr_boxes(img_bgr)
        full_ms = (time.perf_counter() - t0) * 1000
        t1 = time.perf_counter()
        roi_hits = self.ocr_boxes(img_bgr, roi=(int(w * 0.72), 0, w, int(h * 0.12)))
        roi_ms = (time.perf_counter() - t1) * 1000
        return {
            "full_screen_ms": round(full_ms, 1),
            "full_elements": len(full_hits),
            "hud_roi_ms": round(roi_ms, 1),
            "hud_elements": len(roi_hits),
        }

    @staticmethod
    def frame_diff_mad(img1: np.ndarray, img2: np.ndarray) -> float:
        s1 = cv2.resize(img1, (160, 90), interpolation=cv2.INTER_AREA).astype(np.float32)
        s2 = cv2.resize(img2, (160, 90), interpolation=cv2.INTER_AREA).astype(np.float32)
        return float(np.abs(s1 - s2).mean())

    @staticmethod
    def check_region_blue_vs_orange(
        img_bgr: np.ndarray,
        norm_box: Tuple[float, float, float, float] = (1300 / 1600, 470 / 900, 1465 / 1600, 800 / 900),
    ) -> Tuple[bool, float, float]:
        h, w = img_bgr.shape[:2]
        x1, y1, x2, y2 = int(w * norm_box[0]), int(h * norm_box[1]), int(w * norm_box[2]), int(h * norm_box[3])
        crop = img_bgr[y1:y2, x1:x2].astype(np.int16)
        b, g, r = crop[:, :, 0], crop[:, :, 1], crop[:, :, 2]
        blue_frac = float(((b > 130) & (b - r > 35) & (g > 60)).mean())
        orange_frac = float(((r > 170) & (r - b > 60) & (g < 150)).mean())
        return (blue_frac > 0.30 and orange_frac < 0.08), blue_frac, orange_frac
