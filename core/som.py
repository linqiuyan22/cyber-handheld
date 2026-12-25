"""Universal Set-of-Mark (SoM) visual annotator for ANY Android game or app."""
from __future__ import annotations

from typing import Any, Dict, List, Tuple

import cv2
import numpy as np

from core.perception import LocalVision


def annotate_som(
    img_bgr: np.ndarray,
    vision: LocalVision,
    preview_width: int = 800,
    max_elements: int = 40,
    min_score: float = 0.50,
) -> Tuple[np.ndarray, List[Dict[str, Any]]]:
    """Run OCR and overlay numbered `@1`, `@2`, ... badges onto a resized preview image.

    Returned `elements` always store TRUE device pixel coordinates so callers can tap `@N`
    directly without doing mental resolution scaling.
    """
    orig_h, orig_w = img_bgr.shape[:2]
    raw_boxes = vision.ocr_boxes(img_bgr)
    filtered = [
        b for b in raw_boxes
        if float(b.get("score", 0.0)) >= min_score and str(b.get("text") or "").strip()
    ]
    # Sort top-to-bottom (row-grouped by 18px), then left-to-right for natural reading order.
    filtered.sort(key=lambda b: (int(b["center"][1] // 18), int(b["center"][0])))
    filtered = filtered[:max_elements]

    if orig_w > preview_width:
        ph = max(1, int(round(orig_h * preview_width / float(orig_w))))
        out = cv2.resize(img_bgr, (preview_width, ph), interpolation=cv2.INTER_AREA)
    else:
        out = img_bgr.copy()
    ph, pw = out.shape[:2]
    sx = pw / float(orig_w)
    sy = ph / float(orig_h)

    elements: List[Dict[str, Any]] = []
    placed_pills: List[Tuple[int, int, int, int]] = []

    def _overlaps(a: Tuple[int, int, int, int], b: Tuple[int, int, int, int]) -> bool:
        return not (a[2] <= b[0] or a[0] >= b[2] or a[3] <= b[1] or a[1] >= b[3])

    for idx, item in enumerate(filtered, 1):
        x1, y1, x2, y2 = item["box"]
        cx, cy = item["center"]
        tag = f"@{idx}"
        elements.append(
            {
                "id": idx,
                "tag": tag,
                "text": str(item["text"]).strip(),
                "score": round(float(item["score"]), 3),
                "x": int(cx),
                "y": int(cy),
                "box": [int(x1), int(y1), int(x2), int(y2)],
            }
        )

        # Draw crisp box in preview coordinates
        px1, py1 = max(0, int(round(x1 * sx))), max(0, int(round(y1 * sy)))
        px2, py2 = min(pw - 1, int(round(x2 * sx))), min(ph - 1, int(round(y2 * sy)))
        cv2.rectangle(out, (px1, py1), (px2, py2), (80, 225, 255), 1, cv2.LINE_AA)

        # Place high-contrast pill just above-left of the box, nudging if colliding with earlier pills
        (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, 0.36, 1)
        bw, bh = tw + 6, th + 5
        lx = max(1, min(pw - bw - 1, px1))
        ly = max(1, py1 - bh - 1) if py1 >= bh + 2 else min(ph - bh - 1, py2 + 1)
        rect = (lx, ly, lx + bw, ly + bh)
        if any(_overlaps(rect, prev) for prev in placed_pills):
            alt_ly = min(ph - bh - 1, py2 + 1)
            alt_rect = (lx, alt_ly, lx + bw, alt_ly + bh)
            if not any(_overlaps(alt_rect, prev) for prev in placed_pills):
                lx, ly, rect = lx, alt_ly, alt_rect
            else:
                alt_lx = max(1, min(pw - bw - 1, px2 - bw))
                lx, ly = alt_lx, ly
                rect = (lx, ly, lx + bw, ly + bh)
        placed_pills.append(rect)

        cv2.rectangle(out, (lx, ly), (lx + bw, ly + bh), (14, 18, 28), -1)
        cv2.rectangle(out, (lx, ly), (lx + bw, ly + bh), (80, 225, 255), 1)
        cv2.putText(out, tag, (lx + 3, ly + bh - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (255, 235, 110), 1, cv2.LINE_AA)

    return out, elements
