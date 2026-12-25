"""Native flowing red-line enemy route detector (zero external map JSON needed)."""
from __future__ import annotations

import time
from typing import Any, Dict, List

import numpy as np


def _red_mask(img_bgr: np.ndarray) -> np.ndarray:
    b = img_bgr[:, :, 0].astype(np.int16)
    g = img_bgr[:, :, 1].astype(np.int16)
    r = img_bgr[:, :, 2].astype(np.int16)
    return (r > 165) & (r - g > 80) & (r - b > 80)


def sample_flowing_red_path(device: Any, samples: int = 3, interval: float = 0.15) -> Dict[str, Any]:
    frames: List[np.ndarray] = []
    for i in range(max(2, samples)):
        frames.append(device.screencap())
        if i + 1 < samples:
            time.sleep(interval)
    h, w = frames[0].shape[:2]
    y1, y2 = int(h * 0.12), int(h * 0.82)
    masks = [_red_mask(f[y1:y2, :]) for f in frames]
    dynamic = np.zeros_like(masks[0], dtype=bool)
    for i in range(1, len(masks)):
        dynamic |= masks[i] ^ masks[i - 1]
    ys, xs = np.where(dynamic)
    waypoints: List[List[float]] = []
    if xs.size >= 120:
        edges = np.linspace(xs.min(), xs.max(), 9)
        for bi in range(8):
            sel = (xs >= edges[bi]) & (xs <= edges[bi + 1])
            if int(sel.sum()) >= 20:
                waypoints.append([round(float(xs[sel].mean()) / w, 3), round((float(ys[sel].mean()) + y1) / h, 3)])
    return {
        "samples": len(frames),
        "dynamic_red_px": int(xs.size),
        "coverage_ratio": round(float(xs.size) / max(1, int(masks[0].size)), 5),
        "waypoints_norm": waypoints,
    }
