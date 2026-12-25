"""Universal local perception (DirectML GPU / tuned CPU RapidOCR + <2ms OpenCV fast paths)."""
from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import cv2
import numpy as np


class LocalVision:
    def __init__(self, prefer_gpu: bool = True) -> None:
        self.prefer_gpu = prefer_gpu
        self._ocr: Any = None
        self.ocr_backend: str = "uninitialized"

    def _ensure_ocr(self) -> Any:
        if self._ocr is not None:
            return self._ocr
        from rapidocr_onnxruntime import RapidOCR

        use_dml = False
        if self.prefer_gpu:
            try:
                import onnxruntime as ort

                use_dml = "DmlExecutionProvider" in ort.get_available_providers()
            except Exception:
                use_dml = False

        if use_dml:
            try:
                self._ocr = RapidOCR(
                    det_use_dml=True,
                    rec_use_dml=True,
                    use_cls=False,
                    det_limit_side_len=640,
                )
                self.ocr_backend = "directml_gpu"
                return self._ocr
            except Exception:
                pass

        # Tuned CPU fallback: avoids 16-thread thrashing on hybrid P/E-core laptops.
        self._ocr = RapidOCR(
            intra_op_num_threads=4,
            inter_op_num_threads=1,
            use_cls=False,
            det_limit_side_len=480,
        )
        self.ocr_backend = "cpu_tuned"
        return self._ocr

    def warmup(self, img_bgr: Optional[np.ndarray] = None) -> str:
        ocr = self._ensure_ocr()
        sample = img_bgr if img_bgr is not None else np.zeros((128, 256, 3), dtype=np.uint8)
        _ = ocr(sample, use_cls=False)
        return self.ocr_backend

    def ocr_boxes(self, img_bgr: np.ndarray, roi: Optional[Tuple[int, int, int, int]] = None) -> List[Dict[str, Any]]:
        ox, oy = 0, 0
        target = img_bgr
        if roi is not None:
            x1, y1, x2, y2 = roi
            ox, oy = int(x1), int(y1)
            target = img_bgr[oy : int(y2), ox : int(x2)]
        raw, _ = self._ensure_ocr()(target, use_cls=False)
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
        """Measure warm full-screen OCR vs compact HUD ROI OCR + <2ms pixel path."""
        h, w = img_bgr.shape[:2]
        self.warmup(img_bgr[0 : int(h * 0.14), int(w * 0.72) : w])
        t0 = time.perf_counter()
        full_hits = self.ocr_boxes(img_bgr)
        full_ms = (time.perf_counter() - t0) * 1000
        t1 = time.perf_counter()
        roi_hits = self.ocr_boxes(img_bgr, roi=(int(w * 0.72), 0, w, int(h * 0.14)))
        roi_ms = (time.perf_counter() - t1) * 1000
        t2 = time.perf_counter()
        _ = self.has_bright_corner_badge(img_bgr, (0.90, 0.02, 0.99, 0.12))
        _ = self.has_dark_story_banner(img_bgr)
        fast_ms = (time.perf_counter() - t2) * 1000
        return {
            "ocr_backend": self.ocr_backend,
            "full_screen_ms": round(full_ms, 1),
            "full_elements": len(full_hits),
            "hud_roi_ms": round(roi_ms, 1),
            "hud_elements": len(roi_hits),
            "pixel_check_ms": round(fast_ms, 2),
        }

    @staticmethod
    def has_bright_corner_badge(
        img_bgr: np.ndarray,
        norm_box: Tuple[float, float, float, float] = (0.89, 0.02, 0.99, 0.13),
        white_thresh: int = 215,
        min_frac: float = 0.06,
    ) -> Tuple[bool, float]:
        """<0.5ms detector for bright white HUD badges (e.g. || pause, 跳过▸, 2X)."""
        h, w = img_bgr.shape[:2]
        x1, y1, x2, y2 = int(w * norm_box[0]), int(h * norm_box[1]), int(w * norm_box[2]), int(h * norm_box[3])
        crop = img_bgr[y1:y2, x1:x2]
        if crop.size == 0:
            return False, 0.0
        frac = float(((crop[:, :, 0] > white_thresh) & (crop[:, :, 1] > white_thresh) & (crop[:, :, 2] > white_thresh)).mean())
        return (frac >= min_frac), frac

    @staticmethod
    def has_dark_story_banner(
        img_bgr: np.ndarray,
        norm_box: Tuple[float, float, float, float] = (0.18, 0.05, 0.72, 0.21),
    ) -> Tuple[bool, float]:
        """<0.5ms detector for Arknights dark translucent in-battle speech bubble banners."""
        h, w = img_bgr.shape[:2]
        x1, y1, x2, y2 = int(w * norm_box[0]), int(h * norm_box[1]), int(w * norm_box[2]), int(h * norm_box[3])
        crop = img_bgr[y1:y2, x1:x2]
        if crop.size == 0:
            return False, 0.0
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        dark_frac = float((gray < 55).mean())
        white_frac = float((gray > 205).mean())
        # Speech banner is predominantly dark with crisp white text pixels.
        return (dark_frac > 0.62 and 0.01 < white_frac < 0.18), dark_frac

    @staticmethod
    def match_template_roi(
        img_bgr: np.ndarray,
        template_bgr: np.ndarray,
        roi: Optional[Tuple[int, int, int, int]] = None,
        min_score: float = 0.78,
    ) -> Optional[Dict[str, Any]]:
        """~2-3ms normalized template match inside an ROI (avoids OCR in hot loops)."""
        ox, oy = 0, 0
        target = img_bgr
        if roi is not None:
            x1, y1, x2, y2 = roi
            ox, oy = int(x1), int(y1)
            target = img_bgr[oy : int(y2), ox : int(x2)]
        th, tw = template_bgr.shape[:2]
        if target.shape[0] < th or target.shape[1] < tw:
            return None
        res = cv2.matchTemplate(target, template_bgr, cv2.TM_CCOEFF_NORMED)
        _, max_val, _, max_loc = cv2.minMaxLoc(res)
        if float(max_val) < min_score:
            return None
        x, y = ox + int(max_loc[0]), oy + int(max_loc[1])
        return {"score": float(max_val), "box": [x, y, x + tw, y + th], "center": (x + tw // 2, y + th // 2)}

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
