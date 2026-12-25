"""General multi-lane Arknights tactical auto-planner (ArknightsGameData + PRTS.plus hints).

Given ANY main/TR stage ID (e.g. `0-6`) and an operator roster, automatically:
  1. Converts ArknightsGameData route coords (bottom-up) -> MAA grid coords (top-down).
  2. Finds all ground blue-box choke lanes via reverse BFS from each endpoint.
  3. Detects air (`FLY`) routes and scores ranged tiles across all 4 orientations.
  4. Selects blockers, AA snipers, medics (covering ALL lanes), Lord Guards, and casters.
  5. Orders deployments DP-safely across lanes (fast low-DP blocker on EVERY lane first).
  6. Validates 100% of tiles against the stage JSON BEFORE entering battle.
"""
from __future__ import annotations

import collections
import json
import pathlib
import re
from typing import Any, Deque, Dict, List, Optional, Sequence, Set, Tuple

import requests

from games.arknights.compiler import (
    fetch_or_load_level_json,
    get_stage_tile_summary,
    normalize_oper_entry,
    sanitize_copilot_opers,
    validate_copilot_tiles,
)

PRTS_PLUS_CACHE = pathlib.Path(__file__).resolve().parent.parent.parent / "cache" / "prts_plus"

DEFAULT_ROSTER: List[str] = [
    "红豆",
    "夜刀",
    "巡林者",
    "安德切尔",
    "黑角",
    "芙蓉",
    "末药",
    "银灰",
    "拉普兰德",
    "阿米娅",
    "玫兰莎",
    "暗索",
]

# Approximate E0 operator metadata for general planning (cost, role, hits_air)
OPERATOR_META: Dict[str, Dict[str, Any]] = {
    "夜刀": {"cost": 7, "role": "fast_block", "hits_air": False},
    "芬": {"cost": 9, "role": "fast_block", "hits_air": False},
    "香草": {"cost": 9, "role": "fast_block", "hits_air": False},
    "翎羽": {"cost": 8, "role": "fast_block", "hits_air": False},
    "红豆": {"cost": 9, "role": "fast_block", "hits_air": False},
    "桃金娘": {"cost": 8, "role": "fast_block", "hits_air": False},
    "德克萨斯": {"cost": 11, "role": "fast_block", "hits_air": False},
    "黑角": {"cost": 14, "role": "defender", "hits_air": False},
    "米格鲁": {"cost": 16, "role": "defender", "hits_air": False},
    "卡缇": {"cost": 18, "role": "defender", "hits_air": False},
    "玫兰莎": {"cost": 13, "role": "guard", "hits_air": False},
    "银灰": {"cost": 18, "role": "lord_guard", "hits_air": True},
    "拉普兰德": {"cost": 19, "role": "lord_guard", "hits_air": True},
    "巡林者": {"cost": 7, "role": "sniper_aa", "hits_air": True},
    "安德切尔": {"cost": 9, "role": "sniper_aa", "hits_air": True},
    "克洛丝": {"cost": 10, "role": "sniper_aa", "hits_air": True},
    "杰西卡": {"cost": 10, "role": "sniper_aa", "hits_air": True},
    "芙蓉": {"cost": 15, "role": "medic", "hits_air": False},
    "安赛尔": {"cost": 15, "role": "medic", "hits_air": False},
    "末药": {"cost": 17, "role": "medic", "hits_air": False},
    "阿米娅": {"cost": 18, "role": "caster", "hits_air": True},
    "史都华德": {"cost": 16, "role": "caster", "hits_air": True},
    "梓兰": {"cost": 10, "role": "caster", "hits_air": True},
    "炎熔": {"cost": 27, "role": "aoe_caster", "hits_air": True},
    "远山": {"cost": 30, "role": "aoe_caster", "hits_air": True},
    "12F": {"cost": 22, "role": "aoe_caster", "hits_air": True},
    "初雪": {"cost": 10, "role": "caster", "hits_air": True},
    "暗索": {"cost": 11, "role": "puller", "hits_air": False},
}

_DIRS = ("Left", "Right", "Up", "Down")


def _stage_to_level_key(stage_id: str) -> Optional[str]:
    sid = stage_id.strip().upper()
    m_main = re.fullmatch(r"(\d+)-(\d+)", sid)
    if m_main:
        return f"main_{int(m_main.group(1)):02d}-{int(m_main.group(2)):02d}"
    m_tr = re.fullmatch(r"TR-(\d+)", sid)
    if m_tr:
        return f"training_{int(m_tr.group(1))}"
    return None


_TACTICAL_ACTION_TYPES = frozenset({"Deploy", "Skill", "Retreat", "SpeedUp", "SkillDaemon", "BulletTime", "MoveCamera"})


def _parse_copilot_content(raw_content: Any) -> Dict[str, Any]:
    if not raw_content:
        return {}
    if isinstance(raw_content, dict):
        return raw_content
    if isinstance(raw_content, str):
        try:
            obj = json.loads(raw_content)
            return obj if isinstance(obj, dict) else {}
        except Exception:
            return {}
    return {}


def filter_copilot_actions(content: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Strip Output text spam from MAA Copilot JSON and keep real tactical actions."""
    kept: List[Dict[str, Any]] = []
    for act in content.get("actions") or []:
        if not isinstance(act, dict):
            continue
        atype = str(act.get("type") or "").strip()
        if atype not in _TACTICAL_ACTION_TYPES:
            continue
        entry: Dict[str, Any] = {"type": atype}
        for key in ("name", "location", "direction", "costs", "kills", "doc"):
            val = act.get(key)
            if val is not None and val != "":
                entry[key] = val
        kept.append(entry)
    return kept


def fetch_prts_plus_by_id(strategy_id: int, timeout_sec: float = 8.0) -> Optional[Dict[str, Any]]:
    """Fetch a single full MAA Copilot strategy by ID from prts.maa.plus/copilot/get/<id>."""
    sid = int(strategy_id)
    if sid <= 0:
        return None
    PRTS_PLUS_CACHE.mkdir(parents=True, exist_ok=True)
    cache_file = PRTS_PLUS_CACHE / f"copilot_{sid}.json"
    if cache_file.exists() and cache_file.stat().st_size > 20:
        try:
            return json.loads(cache_file.read_text(encoding="utf-8"))
        except Exception:
            pass
    try:
        url = f"https://prts.maa.plus/copilot/get/{sid}"
        r = requests.get(url, timeout=timeout_sec, headers={"User-Agent": "cyber-handheld/0.2"})
        if r.status_code != 200:
            return None
        it = (r.json().get("data") or {})
        content = _parse_copilot_content(it.get("content"))
        if not content:
            return None
        actions = filter_copilot_actions(content)
        result = {
            "id": it.get("id") or sid,
            "views": it.get("views") or 0,
            "title": (content.get("doc") or {}).get("title") or "",
            "details": str((content.get("doc") or {}).get("details") or "")[:400],
            "stage_name": content.get("stage_name") or "",
            "opers": [o.get("name") for o in (content.get("opers") or []) if o.get("name")],
            "action_count": len(actions),
            "actions": actions,
            "raw_copilot": content,
        }
        cache_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        return result
    except Exception:
        return None


def fetch_prts_plus_strategies(
    stage_id: str,
    limit: int = 3,
    timeout_sec: float = 6.0,
    roster: Optional[Sequence[str]] = None,
    fetch_details: bool = True,
) -> List[Dict[str, Any]]:
    """Fetch public MAA Copilot strategies from prts.maa.plus INCLUDING full tactical steps via /copilot/get/<id>."""
    lkey = _stage_to_level_key(stage_id)
    if not lkey:
        return []
    PRTS_PLUS_CACHE.mkdir(parents=True, exist_ok=True)
    cache_file = PRTS_PLUS_CACHE / f"{lkey}_full_v2.json"
    roster_set = {str(x).strip() for x in (roster or []) if str(x).strip()}

    if not roster_set and fetch_details and cache_file.exists() and cache_file.stat().st_size > 20:
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            if cached and all("actions" in c for c in cached[:limit]):
                return cached[:limit]
        except Exception:
            pass
    try:
        query_limit = 15 if roster_set else max(limit, 6)
        url = f"https://prts.maa.plus/copilot/query?level_keyword={lkey}&page=1&limit={query_limit}&order_by=views&desc=true"
        r = requests.get(url, timeout=timeout_sec, headers={"User-Agent": "cyber-handheld/0.2"})
        if r.status_code != 200:
            return []
        items = (r.json().get("data") or {}).get("data") or []
        candidates: List[Dict[str, Any]] = []
        for it in items:
            content = _parse_copilot_content(it.get("content"))
            if not content:
                continue
            opers = [o.get("name") for o in (content.get("opers") or []) if o.get("name")]
            candidates.append(
                {
                    "id": it.get("id"),
                    "views": int(it.get("views") or 0),
                    "title": (content.get("doc") or {}).get("title") or "",
                    "opers": opers,
                    "stage_name": content.get("stage_name") or "",
                }
            )
        if not candidates:
            return []

        if roster_set:
            candidates.sort(
                key=lambda c: (
                    len(set(c["opers"]) & roster_set),
                    -len(c["opers"]),
                    c["views"],
                ),
                reverse=True,
            )
        else:
            candidates.sort(key=lambda c: (c["views"], -len(c["opers"])), reverse=True)

        parsed: List[Dict[str, Any]] = []
        for cand in candidates[:limit]:
            if fetch_details and cand.get("id"):
                detail = fetch_prts_plus_by_id(int(cand["id"]), timeout_sec=timeout_sec)
                if detail:
                    if roster_set:
                        detail["roster_overlap"] = len(set(detail["opers"]) & roster_set)
                    parsed.append(detail)
                    continue
            parsed.append({**cand, "action_count": 0, "actions": []})

        if parsed and fetch_details and not roster_set:
            cache_file.write_text(json.dumps(parsed, ensure_ascii=False, indent=2), encoding="utf-8")
        return parsed[:limit]
    except Exception:
        return []


def _range_tiles(cx: int, cy: int, direction: str, offsets: Sequence[Tuple[int, int]], w: int, h: int) -> Set[Tuple[int, int]]:
    out: Set[Tuple[int, int]] = set()
    for dx, dy in offsets:
        if direction == "Right":
            rx, ry = dx, dy
        elif direction == "Left":
            rx, ry = -dx, -dy
        elif direction == "Down":
            rx, ry = -dy, dx
        else:  # Up
            rx, ry = dy, -dx
        tx, ty = cx + rx, cy + ry
        if 0 <= tx < w and 0 <= ty < h:
            out.add((tx, ty))
    return out


_SNIPER_RANGE = [(dx, dy) for dx in range(0, 4) for dy in (-1, 0, 1)]
_CASTER_RANGE = [(dx, dy) for dx in range(0, 3) for dy in (-1, 0, 1)]
_MEDIC_RANGE = [(dx, dy) for dx in range(0, 3) for dy in (-1, 0, 1)] + [(-1, 0)]


def _direction_toward(src: Tuple[int, int], target: Tuple[int, int]) -> str:
    dx, dy = target[0] - src[0], target[1] - src[1]
    if abs(dx) >= abs(dy):
        return "Right" if dx > 0 else "Left"
    return "Down" if dy > 0 else "Up"


def _bfs_lane_chokes(
    end_pos: Tuple[int, int],
    starts: Set[Tuple[int, int]],
    grid_idx: List[List[int]],
    tiles: List[Dict[str, Any]],
    w: int,
    h: int,
) -> Tuple[List[Tuple[Tuple[int, int], str]], Set[Tuple[int, int]]]:
    """Reverse BFS from a blue box over passable ground tiles to locate choke M tiles."""
    def _passable(x: int, y: int) -> bool:
        t = tiles[grid_idx[y][x]]
        tk = str(t.get("tileKey") or "")
        bt = str(t.get("buildableType") or "NONE")
        return bt == "MELEE" or ("start" in tk) or ("end" in tk) or (str(t.get("passableMask") or "") == "ALL")

    q: Deque[Tuple[int, int]] = collections.deque([end_pos])
    dist: Dict[Tuple[int, int], int] = {end_pos: 0}
    parent: Dict[Tuple[int, int], Tuple[int, int]] = {}
    while q:
        x, y = q.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in dist and _passable(nx, ny):
                t = tiles[grid_idx[ny][nx]]
                if str(t.get("buildableType") or "") == "RANGED":
                    continue
                dist[(nx, ny)] = dist[(x, y)] + 1
                parent[(nx, ny)] = (x, y)
                q.append((nx, ny))

    # Trace back from matching WALK starts to collect primary path tiles.
    lane_path: Set[Tuple[int, int]] = set()
    for sp in starts:
        cur = sp
        steps = 0
        while cur in parent and steps < 40:
            lane_path.add(cur)
            cur = parent[cur]
            steps += 1
    lane_path.add(end_pos)

    # Prefer MELEE tiles strictly ON the approach path right before the blue box (dist 1..3).
    candidates: List[Tuple[int, int, int]] = []
    for (x, y), d in dist.items():
        if d == 0:
            continue
        bt = str(tiles[grid_idx[y][x]].get("buildableType") or "NONE")
        if bt != "MELEE":
            continue
        on_path = 0 if (x, y) in lane_path else 1
        candidates.append((on_path, d, x * 100 + y))
    candidates.sort()

    chokes: List[Tuple[Tuple[int, int], str]] = []
    for _, _, code in candidates[:4]:
        cx, cy = code // 100, code % 100
        # Face opposite of the direction toward the blue box (i.e. facing incoming enemies).
        if (cx, cy) in parent:
            px, py = parent[(cx, cy)]
            d_out = _direction_toward((cx, cy), (px, py))
            opp = {"Left": "Right", "Right": "Left", "Up": "Down", "Down": "Up"}[d_out]
        else:
            opp = "Left"
        chokes.append(((cx, cy), opp))
    return chokes, lane_path


def _sample_fly_tiles(routes: List[Dict[str, Any]], w: int, h: int) -> Set[Tuple[int, int]]:
    fly_tiles: Set[Tuple[int, int]] = set()
    for rt in routes:
        if not rt or rt.get("motionMode") != "FLY":
            continue
        sp = rt.get("startPosition") or {}
        ep = rt.get("endPosition") or {}
        sx, sy = int(sp.get("col", 0)), h - 1 - int(sp.get("row", 0))
        ex, ey = int(ep.get("col", 0)), h - 1 - int(ep.get("row", 0))
        pts = [(sx, sy)]
        for cp in rt.get("checkpoints") or []:
            if cp.get("type") == "MOVE":
                pos = cp.get("position") or {}
                pts.append((int(pos.get("col", 0)), h - 1 - int(pos.get("row", 0))))
        pts.append((ex, ey))
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            steps = max(abs(x2 - x1), abs(y2 - y1), 1)
            for s in range(steps + 1):
                tx = int(round(x1 + (x2 - x1) * s / steps))
                ty = int(round(y1 + (y2 - y1) * s / steps))
                if 0 <= tx < w and 0 <= ty < h:
                    fly_tiles.add((tx, ty))
    return fly_tiles


def auto_plan_stage(
    stage_id: str,
    roster: Optional[Sequence[str]] = None,
    guide: Optional[Dict[str, Any]] = None,
    fetch_community: bool = True,
) -> Dict[str, Any]:
    """Automatically generate a tile-validated MAA Copilot plan for ANY main/TR Arknights stage."""
    sid = stage_id.strip().upper()
    lvl_path = fetch_or_load_level_json(sid)
    if lvl_path is None or not lvl_path.exists():
        raise RuntimeError(f"ArknightsGameData level JSON unavailable for stage '{sid}'")

    raw = json.loads(lvl_path.read_text(encoding="utf-8"))
    md = raw["mapData"]
    opts = raw.get("options") or {}
    grid_idx: List[List[int]] = md["map"]
    tiles: List[Dict[str, Any]] = md["tiles"]
    h, w = len(grid_idx), len(grid_idx[0])
    deploy_limit = int(opts.get("characterLimit") or 8)
    init_cost = int(opts.get("initialCost") or 10)
    routes = raw.get("routes") or []

    # 1. Group WALK routes by their blue-box endpoint (converting ak_y bottom-up -> array_row top-down)
    lane_starts: Dict[Tuple[int, int], Set[Tuple[int, int]]] = collections.defaultdict(set)
    for rt in routes:
        if not rt or rt.get("motionMode") != "WALK":
            continue
        sp = rt.get("startPosition") or {}
        ep = rt.get("endPosition") or {}
        sx, sy = int(sp.get("col", 0)), h - 1 - int(sp.get("row", 0))
        ex, ey = int(ep.get("col", 0)), h - 1 - int(ep.get("row", 0))
        lane_starts[(ex, ey)].add((sx, sy))

    lanes: List[Dict[str, Any]] = []
    for blue_box in sorted(lane_starts.keys(), key=lambda p: (p[1], p[0])):
        chokes, path_tiles = _bfs_lane_chokes(blue_box, lane_starts[blue_box], grid_idx, tiles, w, h)
        if chokes:
            lanes.append({"blue_box": blue_box, "chokes": chokes, "path_tiles": path_tiles})

    fly_tiles = _sample_fly_tiles(routes, w, h)
    has_drones = len(fly_tiles) > 0
    all_ground_chokes: Set[Tuple[int, int]] = {c[0] for ln in lanes for c in ln["chokes"][:2]}

    ranged_tiles = [
        (x, y)
        for y in range(h)
        for x in range(w)
        if str(tiles[grid_idx[y][x]].get("buildableType") or "") == "RANGED"
    ]

    pool = list(roster or DEFAULT_ROSTER)
    fast_blocks = [op for op in pool if OPERATOR_META.get(op, {}).get("role") == "fast_block"]
    fast_blocks.sort(key=lambda op: OPERATOR_META.get(op, {}).get("cost", 99))
    lords = [op for op in pool if OPERATOR_META.get(op, {}).get("role") == "lord_guard"]
    defenders = [op for op in pool if OPERATOR_META.get(op, {}).get("role") in ("defender", "guard")]
    snipers = [op for op in pool if OPERATOR_META.get(op, {}).get("role") == "sniper_aa"]
    snipers.sort(key=lambda op: OPERATOR_META.get(op, {}).get("cost", 99))
    medics = [op for op in pool if OPERATOR_META.get(op, {}).get("role") == "medic"]
    medics.sort(key=lambda op: OPERATOR_META.get(op, {}).get("cost", 99))
    casters = [op for op in pool if OPERATOR_META.get(op, {}).get("role") in ("caster", "aoe_caster")]
    enemy_count = int((((guide or {}).get("normal") or {}).get("enemy_count")) or 0)
    if not has_drones and enemy_count >= 45:
        # High swarm count (e.g. 0-9's 64 slugs): prioritize AoE splash casters!
        casters.sort(key=lambda op: (0 if OPERATOR_META.get(op, {}).get("role") == "aoe_caster" else 1, OPERATOR_META.get(op, {}).get("cost", 99)))
    else:
        casters.sort(key=lambda op: (0 if OPERATOR_META.get(op, {}).get("role") == "caster" else 1, OPERATOR_META.get(op, {}).get("cost", 99)))

    used_tiles: Set[Tuple[int, int]] = set()
    used_ops: Set[str] = set()
    lane_assignments: List[Dict[str, Any]] = []

    # 2. Assign up to 2 melee operators per ground lane: front fast blocker + rear anchor
    front_slots: List[Dict[str, Any]] = []
    rear_slots: List[Dict[str, Any]] = []
    # Sort lanes by proximity to fly_tiles so Lord Guards prefer drone-adjacent lanes
    def _fly_dist(pt: Tuple[int, int]) -> float:
        if not fly_tiles:
            return 99.0
        return min(abs(pt[0] - fx) + abs(pt[1] - fy) for fx, fy in fly_tiles)

    heavy_pool = lords + defenders
    for li, ln in enumerate(lanes):
        chokes = ln["chokes"]
        # chokes[0] is closest to blue box (rear anchor), chokes[1] is upstream (front blocker)
        if len(chokes) >= 2:
            rear_pos, rear_dir = chokes[0]
            front_pos, front_dir = chokes[1]
        else:
            front_pos, front_dir = chokes[0]
            rear_pos, rear_dir = None, None
        fb = next((op for op in fast_blocks if op not in used_ops), None)
        if fb and front_pos not in used_tiles:
            used_ops.add(fb)
            used_tiles.add(front_pos)
            front_slots.append({"name": fb, "location": [front_pos[0], front_pos[1]], "direction": front_dir, "lane": li, "role": "fast_block"})
        if rear_pos is not None and rear_pos not in used_tiles:
            # Prefer Lord Guard on lane closest to drones
            hv_candidates = [op for op in heavy_pool if op not in used_ops]
            if hv_candidates:
                if has_drones and _fly_dist(rear_pos) <= 2:
                    hv = next((op for op in lords if op not in used_ops), hv_candidates[0])
                else:
                    hv = hv_candidates[0]
                used_ops.add(hv)
                used_tiles.add(rear_pos)
                rear_slots.append({"name": hv, "location": [rear_pos[0], rear_pos[1]], "direction": rear_dir, "lane": li, "role": "anchor"})
        lane_assignments.append({"blue_box": list(ln["blue_box"]), "front": list(front_pos), "rear": list(rear_pos) if rear_pos else None})

    primary_targets: Set[Tuple[int, int]] = {tuple(s["location"]) for s in front_slots + rear_slots}
    primary_incoming_dir = front_slots[0]["direction"] if front_slots else "Left"
    _dir_delta = {"Left": (-1, 0), "Right": (1, 0), "Up": (0, -1), "Down": (0, 1)}
    upstream_targets: Set[Tuple[int, int]] = set()
    for s in front_slots + rear_slots:
        ddx, ddy = _dir_delta.get(s["direction"], (-1, 0))
        ux, uy = s["location"][0] + ddx, s["location"][1] + ddy
        if 0 <= ux < w and 0 <= uy < h:
            upstream_targets.add((ux, uy))

    # Extra melee choke slots (e.g. 3rd tile in a single-lane corridor) to utilize full deploy limit
    extra_melee_slots: List[Dict[str, Any]] = []
    if lanes:
        for ln in lanes:
            for mpos, mdir in ln["chokes"][2:]:
                if mpos in used_tiles:
                    continue
                extra_op = next((op for op in (lords + defenders) if op not in used_ops), None)
                if extra_op:
                    used_ops.add(extra_op)
                    used_tiles.add(mpos)
                    # Extra flank blockers next to the blue box should face incoming flow when BFS steps sideways.
                    if mdir in ("Up", "Down") and primary_incoming_dir in ("Left", "Right"):
                        mdir = primary_incoming_dir
                    elif mdir in ("Left", "Right") and primary_incoming_dir in ("Up", "Down"):
                        mdir = primary_incoming_dir
                    extra_melee_slots.append({"name": extra_op, "location": [mpos[0], mpos[1]], "direction": mdir, "role": "extra_anchor"})

    def _pick_ranged(offsets: Sequence[Tuple[int, int]], weight_fn) -> Optional[Tuple[Tuple[int, int], str, Set[Tuple[int, int]]]]:
        best = None
        for tx, ty in ranged_tiles:
            if (tx, ty) in used_tiles:
                continue
            for d in _DIRS:
                cov = _range_tiles(tx, ty, d, offsets, w, h)
                sc = weight_fn((tx, ty), d, cov)
                if best is None or sc > best[0]:
                    best = (sc, (tx, ty), d, cov)
        if best is None:
            return None
        return best[1], best[2], best[3]

    # 3. Assign AA Snipers covering FLY routes + ground chokes + actual upstream approach
    sniper_slots: List[Dict[str, Any]] = []
    covered_fly: Set[Tuple[int, int]] = set()
    for sp_op in snipers[:2]:
        if len(front_slots) + len(rear_slots) + len(sniper_slots) >= deploy_limit:
            break
        pick = _pick_ranged(
            _SNIPER_RANGE,
            lambda pos, d, cov: (
                len((cov & fly_tiles) - covered_fly) * 6
                + len(cov & fly_tiles) * 2
                + len(cov & primary_targets) * 3
                + len(cov & upstream_targets) * 2
                + len(cov & all_ground_chokes)
                + (0.5 if d == primary_incoming_dir else 0.0)
                - 0.1 * abs(pos[1] - h / 2)
            ),
        )
        if pick:
            pos, d, cov = pick
            used_tiles.add(pos)
            used_ops.add(sp_op)
            covered_fly |= (cov & fly_tiles)
            sniper_slots.append({"name": sp_op, "location": [pos[0], pos[1]], "direction": d, "role": "sniper_aa"})

    # 4. Assign Medics prioritizing UNCOVERED melee choke operators across ALL lanes
    medic_slots: List[Dict[str, Any]] = []
    healed_targets: Set[Tuple[int, int]] = set()
    for md_op in medics[:2]:
        if len(front_slots) + len(rear_slots) + len(sniper_slots) + len(medic_slots) >= deploy_limit:
            break
        pick = _pick_ranged(
            _MEDIC_RANGE,
            lambda pos, d, cov: (
                len((cov & primary_targets) - healed_targets) * 10
                + len(cov & primary_targets) * 3
                + (1.5 if pos in (cov & primary_targets) else 0.0)
                + (0.3 if d in ("Down", "Up", primary_incoming_dir) else 0.0)
            ),
        )
        if pick:
            pos, d, cov = pick
            used_tiles.add(pos)
            used_ops.add(md_op)
            healed_targets |= (cov & primary_targets)
            medic_slots.append({"name": md_op, "location": [pos[0], pos[1]], "direction": d, "role": "medic"})

    # 5. Fill remaining deploy slots with Casters covering upstream lane + chokes
    caster_slots: List[Dict[str, Any]] = []
    for cs_op in casters:
        if len(front_slots) + len(rear_slots) + len(sniper_slots) + len(medic_slots) + len(caster_slots) >= deploy_limit:
            break
        if cs_op in used_ops:
            continue
        pick = _pick_ranged(
            _CASTER_RANGE,
            lambda pos, d, cov: (
                len(cov & primary_targets) * 4
                + len(cov & upstream_targets) * 3
                + len(cov & fly_tiles) * 2
                + (0.5 if d == primary_incoming_dir else 0.0)
            ),
        )
        if pick:
            pos, d, _ = pick
            used_tiles.add(pos)
            used_ops.add(cs_op)
            caster_slots.append({"name": cs_op, "location": [pos[0], pos[1]], "direction": d, "role": "caster"})

    # 6. DP-safe round-robin deployment order:
    #    - With drones: fast blockers -> AA sniper -> anchor -> medic -> rest
    #    - Without drones (e.g. armored lanes like 0-7): fast blockers -> anchor -> medic -> caster (Arts!) -> snipers -> extra melee
    ordered: List[Dict[str, Any]] = []
    ordered.extend(front_slots)
    if has_drones and sniper_slots:
        ordered.append(sniper_slots[0])
    ordered.extend(rear_slots[:1])
    if medic_slots:
        ordered.append(medic_slots[0])
    ordered.extend(rear_slots[1:])
    if len(medic_slots) > 1:
        ordered.append(medic_slots[1])
    if has_drones:
        ordered.extend(sniper_slots[1:])
        ordered.extend(caster_slots)
    else:
        ordered.extend(caster_slots)
        ordered.extend(sniper_slots)
    if len(ordered) < deploy_limit:
        ordered.extend(extra_melee_slots)
    ordered = ordered[:deploy_limit]

    opers = [normalize_oper_entry(s["name"]) for s in ordered]
    actions: List[Dict[str, Any]] = [{"type": "SpeedUp", "doc": "enable_2x"}]
    for idx, s in enumerate(ordered, 1):
        actions.append(
            {
                "type": "Deploy",
                "name": s["name"],
                "location": s["location"],
                "direction": s["direction"],
                "doc": f"auto_{idx}_{s['role']}",
            }
        )
    if any(o.get("skill_usage", 0) > 0 for o in opers):
        actions.append({"type": "SkillDaemon", "doc": "auto_skills"})

    copilot = sanitize_copilot_opers(
        {
            "minimum_required": "v4.0.0",
            "stage_name": sid,
            "opers": opers,
            "groups": [],
            "actions": actions,
            "doc": {"title": f"Auto-planned {sid} ({len(lanes)}L{'+AIR' if has_drones else ''})"},
        }
    )
    validated = validate_copilot_tiles(copilot, lvl_path)
    community = fetch_prts_plus_strategies(sid, limit=3) if fetch_community else []
    briefing = {
        "stage_id": sid,
        "map_size": [w, h],
        "initial_cost": init_cost,
        "deploy_limit": deploy_limit,
        "ground_lanes": len(lanes),
        "lane_assignments": lane_assignments,
        "has_drones": has_drones,
        "guide_found": bool((guide or {}).get("found")),
        "prts_plus_hits": len(community),
        "prts_plus_refs": community,
        "validated_tiles": validated,
        "summary": (
            f"{sid} ({w}×{h}, 初始费 {init_cost}, 上限 {deploy_limit}, "
            f"{len(lanes)} 条地面通道{' + 空中无人机' if has_drones else ''}) -> "
            f"自动排阵 {len(ordered)} 人: " + " → ".join(f"{s['name']}@{s['location']}{s['direction'][0]}" for s in ordered)
        ),
    }
    return {"briefing": briefing, "copilot": copilot}


def build_stage_tactical_briefing(
    stage_id: str,
    roster: Optional[Sequence[str]] = None,
    guide: Optional[Dict[str, Any]] = None,
    memory_notes: Optional[List[str]] = None,
    strategy_limit: int = 2,
) -> Dict[str, Any]:
    """Build a compact tactical briefing: PRTS Wiki + exact tile map + top prts.maa.plus strategies."""
    sid = stage_id.strip().upper()
    tile_summary = get_stage_tile_summary(sid)
    strategies = fetch_prts_plus_strategies(sid, limit=strategy_limit, roster=roster, fetch_details=True)

    def _fmt_step(a: Dict[str, Any]) -> str:
        at = str(a.get("type") or "")
        if at == "Deploy":
            parts = [f"Deploy {a.get('name','')}@{a.get('location','')} {a.get('direction','')}"]
            if a.get("costs"):
                parts.append(f"c>={a['costs']}")
            if a.get("kills"):
                parts.append(f"k>={a['kills']}")
            return " ".join(parts)
        if at in ("Skill", "Retreat"):
            return f"{at} {a.get('name','')}"
        return at

    compact_strategies: List[Dict[str, Any]] = []
    for st in strategies:
        entry: Dict[str, Any] = {
            "id": st.get("id"),
            "views": st.get("views"),
            "opers": (st.get("opers") or [])[:12],
            "steps": [_fmt_step(a) for a in (st.get("actions") or [])[:14]],
        }
        if st.get("roster_overlap") is not None:
            entry["roster_overlap"] = st["roster_overlap"]
        compact_strategies.append(entry)

    suggested_plan: Optional[Dict[str, Any]] = None
    try:
        planned = auto_plan_stage(sid, roster=roster, guide=guide, fetch_community=False)
        suggested_plan = {
            "summary": planned["briefing"]["summary"],
            "steps": [_fmt_step(a) for a in (planned["copilot"].get("actions") or []) if a.get("type") in ("Deploy", "SpeedUp", "SkillDaemon")],
        }
    except Exception:
        suggested_plan = None

    return {
        "stage_id": sid,
        "wiki": {
            "found": bool((guide or {}).get("found")),
            "briefing": (guide or {}).get("briefing") or "",
        },
        "tiles": tile_summary,
        "prts_plus_strategies": compact_strategies,
        "memory_notes": list(memory_notes or []),
        "suggested_plan": suggested_plan,
        "tip": (
            "调用 game_run_plan 时请传你自己的 playbook（坐标用上面 [col,row]，严禁填 '.' 墙格）"
            "或务必传你当前编队的 roster，避免自动排阵选到未上场干员。"
        ),
    }
