"""Exact Arknights 3D camera tile projection & visual overlay renderer (via Arknights-Tile-Pos)."""
from __future__ import annotations

import json
import math
import pathlib
import re
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np

_BUILDABLE_MAP = {0: "NONE", 1: "MELEE", 2: "RANGED", 3: "ALL"}


def _build_projection_matrices(screen_w: int, screen_h: int) -> Tuple[np.ndarray, np.ndarray]:
    """Match Arknights Unity camera projection (fov=40 deg, 30 deg X pitch)."""
    ratio = float(screen_h) / float(screen_w)
    tan20 = math.tan(math.pi * 20.0 / 180.0)
    matrix_p = np.array(
        [
            [ratio / tan20, 0.0, 0.0, 0.0],
            [0.0, 1.0 / tan20, 0.0, 0.0],
            [0.0, 0.0, -(1000.0 + 0.3) / (1000.0 - 0.3), -(1000.0 * 0.3 * 2.0) / (1000.0 - 0.3)],
            [0.0, 0.0, -1.0, 0.0],
        ],
        dtype=np.float32,
    )
    matrix_x = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, math.cos(math.pi * 30.0 / 180.0), -math.sin(math.pi * 30.0 / 180.0), 0.0],
            [0.0, -math.sin(math.pi * 30.0 / 180.0), -math.cos(math.pi * 30.0 / 180.0), 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float32,
    )
    return matrix_p, matrix_x


def _aspect_adapter(screen_w: int, screen_h: int) -> Tuple[float, float]:
    ratio = float(screen_h) / float(screen_w)
    from_ratio, to_ratio = 9.0 / 16.0, 3.0 / 4.0
    if ratio < from_ratio - 1e-5:
        return 0.0, 0.0
    t = (ratio - from_ratio) / (to_ratio - from_ratio)
    return -1.4 * t, -2.8 * t


def find_tile_pos_json(stage_id: str, maa_dir: Optional[str]) -> Optional[pathlib.Path]:
    """Locate the matching Arknights-Tile-Pos JSON file for a stage code (e.g. '0-9', 'TR-4')."""
    if not maa_dir:
        return None
    tp_dir = pathlib.Path(maa_dir) / "resource" / "Arknights-Tile-Pos"
    if not tp_dir.exists():
        return None
    sid = stage_id.strip().upper()
    m_main = re.fullmatch(r"(\d+)-(\d+)", sid)
    if m_main:
        ch, st = int(m_main.group(1)), int(m_main.group(2))
        patterns = [
            f"main_{ch:02d}-{st:02d}-obt-main-level_main_{ch:02d}-{st:02d}.json",
            f"main_{ch:02d}-{st:02d}#f#-obt-main-level_main_{ch:02d}-{st:02d}.json",
        ]
        for pat in patterns:
            cand = tp_dir / pat
            if cand.exists():
                return cand
    m_tr = re.fullmatch(r"TR-(\d+)", sid)
    if m_tr:
        num = int(m_tr.group(1))
        for pat in (f"tr_{num:02d}-*.json", f"tr_{num}-*.json"):
            hits = sorted(tp_dir.glob(pat))
            if hits:
                return hits[0]

    # Fallback: scan JSON filenames containing stage code fragment
    norm = sid.lower().replace("-", "_")
    for cand in sorted(tp_dir.glob(f"*{norm}*.json")):
        if "#f#" in cand.name:
            continue
        return cand
    for cand in sorted(tp_dir.glob("*.json")):
        try:
            head = cand.read_text(encoding="utf-8", errors="ignore")[:300]
            if f'"code": "{sid}"' in head or f'"code":"{sid}"' in head:
                return cand
        except Exception:
            continue
    return None


def project_stage_tiles(
    stage_id: str,
    screen_w: int,
    screen_h: int,
    maa_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """Project all deployable tiles of a stage onto exact screen pixel coordinates."""
    sid = stage_id.strip().upper()
    tp_path = find_tile_pos_json(sid, maa_dir)
    if tp_path is None:
        return {"ok": False, "stage_id": sid, "error": f"Arknights-Tile-Pos JSON not found for {sid}"}

    data = json.loads(tp_path.read_text(encoding="utf-8"))
    w_grid = int(data["width"])
    h_grid = int(data["height"])
    raw_tiles = data["tiles"]
    view0 = data["view"][0]

    matrix_p, matrix_x = _build_projection_matrices(screen_w, screen_h)
    ay, az = _aspect_adapter(screen_w, screen_h)
    raw = np.array(
        [
            [1.0, 0.0, 0.0, -float(view0[0])],
            [0.0, 1.0, 0.0, -(float(view0[1]) + ay)],
            [0.0, 0.0, 1.0, -(float(view0[2]) + az)],
            [0.0, 0.0, 0.0, 1.0],
        ],
        dtype=np.float32,
    )
    mvp = np.dot(matrix_p, np.dot(matrix_x, raw))

    def _proj(wx: float, wy: float, wz: float) -> Tuple[int, int]:
        vx, vy, _, vw = np.dot(mvp, np.array([wx, wy, wz, 1.0], dtype=np.float32))
        nx = (1.0 + vx / vw) * 0.5
        ny = (1.0 + vy / vw) * 0.5
        return int(round(nx * screen_w)), int(round((1.0 - ny) * screen_h))

    melee: List[Dict[str, Any]] = []
    ranged: List[Dict[str, Any]] = []
    all_buildable: List[Dict[str, Any]] = []
    grid_pts: List[List[Dict[str, Any]]] = []

    for r in range(h_grid):
        row_items: List[Dict[str, Any]] = []
        for c in range(w_grid):
            t = raw_tiles[r][c]
            bt_code = int(t.get("buildableType", 0))
            ht = int(t.get("heightType", 0))
            bt = _BUILDABLE_MAP.get(bt_code, "NONE")
            wx = c - (w_grid - 1) / 2.0
            wy = (h_grid - 1) / 2.0 - r
            wz = ht * -0.4
            px, py = _proj(wx, wy, wz)
            # Project corners of the unit tile for crisp perspective quads
            quad = [
                _proj(wx - 0.46, wy + 0.46, wz),
                _proj(wx + 0.46, wy + 0.46, wz),
                _proj(wx + 0.46, wy - 0.46, wz),
                _proj(wx - 0.46, wy - 0.46, wz),
            ]
            item = {"tile": [c, r], "type": bt, "height": ht, "x": px, "y": py, "quad": quad}
            row_items.append(item)
            if bt == "MELEE":
                melee.append({"tile": [c, r], "x": px, "y": py})
            elif bt == "RANGED":
                ranged.append({"tile": [c, r], "x": px, "y": py})
            elif bt == "ALL":
                all_buildable.append({"tile": [c, r], "x": px, "y": py})
        grid_pts.append(row_items)

    return {
        "ok": True,
        "stage_id": sid,
        "source_file": tp_path.name,
        "width": w_grid,
        "height": h_grid,
        "melee_tiles": melee,
        "ranged_tiles": ranged,
        "all_tiles": all_buildable,
        "_grid_pts": grid_pts,
    }


def draw_arknights_tiles_overlay(
    img_bgr: np.ndarray,
    stage_id: str,
    maa_dir: Optional[str] = None,
    preview_width: int = 800,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Draw exact perspective-projected MELEE/RANGED tile boxes and [c,r] labels on preview image.

    Walls / unbuildable tiles (buildableType=NONE) are intentionally left unmarked so VLM models
    never mistake walls for ranged high ground.
    """
    orig_h, orig_w = img_bgr.shape[:2]
    info = project_stage_tiles(stage_id, orig_w, orig_h, maa_dir=maa_dir)

    if orig_w > preview_width:
        ph = max(1, int(round(orig_h * preview_width / float(orig_w))))
        out = cv2.resize(img_bgr, (preview_width, ph), interpolation=cv2.INTER_AREA)
    else:
        out = img_bgr.copy()
    ph, pw = out.shape[:2]
    sx = pw / float(orig_w)
    sy = ph / float(orig_h)

    if not info.get("ok"):
        return out, info

    grid_pts = info.pop("_grid_pts", [])
    overlay = out.copy()

    # BGR colors: Green=MELEE (ground), Gold/Amber=RANGED (high ground), Magenta=ALL
    styles = {
        "MELEE": ((75, 225, 110), (45, 160, 70)),
        "RANGED": ((55, 205, 255), (30, 145, 200)),
        "ALL": ((230, 120, 255), (165, 70, 190)),
    }

    for row_items in grid_pts:
        for item in row_items:
            bt = item["type"]
            if bt not in styles:
                continue
            edge_col, fill_col = styles[bt]
            pts = np.array([[int(round(qx * sx)), int(round(qy * sy))] for qx, qy in item["quad"]], dtype=np.int32)
            cv2.fillPoly(overlay, [pts], fill_col)
            cv2.polylines(out, [pts], True, edge_col, 2, cv2.LINE_AA)

    cv2.addWeighted(overlay, 0.16, out, 0.84, 0, out)

    # Crisp labels on every deployable tile
    for row_items in grid_pts:
        for item in row_items:
            bt = item["type"]
            if bt not in styles:
                continue
            edge_col, _ = styles[bt]
            cx = int(round(item["x"] * sx))
            cy = int(round(item["y"] * sy))
            if cx < 4 or cx > pw - 4 or cy < 4 or cy > ph - 4:
                continue
            c, r = item["tile"]
            prefix = "M" if bt == "MELEE" else ("R" if bt == "RANGED" else "A")
            lbl = f"{c},{r}"
            tw, th = cv2.getTextSize(lbl, cv2.FONT_HERSHEY_SIMPLEX, 0.38, 1)[0]
            x0, y0 = cx - tw // 2 - 3, cy - th // 2 - 2
            x1, y1 = cx + tw // 2 + 3, cy + th // 2 + 3
            cv2.rectangle(out, (max(0, x0), max(0, y0)), (min(pw - 1, x1), min(ph - 1, y1)), (12, 16, 22), -1)
            cv2.putText(out, lbl, (max(1, x0 + 3), min(ph - 2, y1 - 3)), cv2.FONT_HERSHEY_SIMPLEX, 0.38, edge_col, 1, cv2.LINE_AA)

    # Bottom yellow 100px X ruler right above the operator card dock (y = 0.79h)
    ry = int(round(orig_h * 0.79 * sy))
    cv2.line(out, (0, ry), (pw - 1, ry), (90, 215, 255), 1)
    for x in range(100, orig_w, 100):
        px = int(round(x * sx))
        cv2.line(out, (px, ry - 4), (px, ry + 4), (90, 215, 255), 1)
        if x % 200 == 0:
            lbl = str(x)
            cv2.rectangle(out, (max(0, px - 16), max(0, ry - 17)), (min(pw - 1, px + 16), max(1, ry - 4)), (0, 0, 0), -1)
            cv2.putText(out, lbl, (max(1, px - 14), max(9, ry - 7)), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (110, 235, 255), 1, cv2.LINE_AA)

    # Top-left compact legend
    leg = f"{stage_id.upper()} | Green=MELEE(M) | Gold=RANGED(R) | Unmarked=WALL"
    (lw, lh), _ = cv2.getTextSize(leg, cv2.FONT_HERSHEY_SIMPLEX, 0.38, 1)
    cv2.rectangle(out, (6, 6), (14 + lw, 14 + lh), (10, 14, 20), -1)
    cv2.putText(out, leg, (10, 10 + lh), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (235, 240, 245), 1, cv2.LINE_AA)

    return out, info
