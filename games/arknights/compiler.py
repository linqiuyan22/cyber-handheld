"""Playbook -> MAA Copilot JSON compiler with 2★ zero-warning handling & tile validation."""
from __future__ import annotations

import json
import pathlib
import re
from typing import Any, Dict, List, Optional, Tuple

import requests

LEVEL_CACHE_DIR = pathlib.Path(__file__).resolve().parent.parent.parent / "cache" / "levels"

NO_SKILL_OPERATORS = frozenset({"夜刀", "巡林者", "黑角", "杜林", "12F", "Lancet-2", "Castle-3", "THRM-EX"})

OPERATOR_POSITION = {
    "夜刀": "MELEE",
    "黑角": "MELEE",
    "米格鲁": "MELEE",
    "卡缇": "MELEE",
    "红豆": "MELEE",
    "芬": "MELEE",
    "香草": "MELEE",
    "翎羽": "MELEE",
    "玫兰莎": "MELEE",
    "泡普卡": "MELEE",
    "月见夜": "MELEE",
    "斑点": "MELEE",
    "临光": "MELEE",
    "德克萨斯": "MELEE",
    "凛冬": "MELEE",
    "推进之王": "MELEE",
    "塞雷娅": "MELEE",
    "星熊": "MELEE",
    "桃金娘": "MELEE",
    "极境": "MELEE",
    "棘刺": "MELEE",
    "山": "MELEE",
    "煌": "MELEE",
    "泥岩": "MELEE",
    "银灰": "MELEE",
    "拉普兰德": "MELEE",
    "暗索": "ALL",
    "巡林者": "RANGED",
    "安德切尔": "RANGED",
    "克洛丝": "RANGED",
    "杰西卡": "RANGED",
    "空爆": "RANGED",
    "能天使": "RANGED",
    "芙蓉": "RANGED",
    "安赛尔": "RANGED",
    "末药": "RANGED",
    "闪灵": "RANGED",
    "夜莺": "RANGED",
    "初雪": "RANGED",
    "梓兰": "RANGED",
    "阿米娅": "RANGED",
    "史都华德": "RANGED",
    "炎熔": "RANGED",
    "远山": "RANGED",
    "12F": "RANGED",
    "艾雅法拉": "RANGED",
    "伊芙利特": "RANGED",
}

_DIR_MAP = {"up": "Up", "down": "Down", "left": "Left", "right": "Right", "none": "None", "上": "Up", "下": "Down", "左": "Left", "右": "Right", "无": "None"}


def fetch_or_load_level_json(stage_id: str) -> Optional[pathlib.Path]:
    sid = stage_id.strip().upper()
    LEVEL_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    m_main = re.fullmatch(r"(\d+)-(\d+)", sid)
    m_tr = re.fullmatch(r"TR-(\d+)", sid)
    if m_main:
        ch, st = int(m_main.group(1)), int(m_main.group(2))
        fname = f"level_main_{ch:02d}-{st:02d}.json"
        url = f"https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData/master/zh_CN/gamedata/levels/obt/main/{fname}"
    elif m_tr:
        fname = f"level_training_{int(m_tr.group(1))}.json"
        url = f"https://raw.githubusercontent.com/Kengxxiao/ArknightsGameData/master/zh_CN/gamedata/levels/obt/training/{fname}"
    else:
        return None
    dest = LEVEL_CACHE_DIR / fname
    if dest.exists() and dest.stat().st_size > 1000:
        return dest
    try:
        r = requests.get(url, timeout=12)
        if r.status_code == 200 and len(r.content) > 1000:
            dest.write_bytes(r.content)
            return dest
    except Exception:
        return None
    return None


def validate_copilot_tiles(copilot: Dict[str, Any], level_json: Optional[pathlib.Path]) -> List[str]:
    if level_json is None or not level_json.exists():
        return ["level_json_missing_skipped"]
    raw = json.loads(level_json.read_text(encoding="utf-8"))
    md = raw["mapData"]
    grid_idx, tiles = md["map"], md["tiles"]
    h, w = len(grid_idx), len(grid_idx[0])
    used: Dict[Tuple[int, int], str] = {}
    errors: List[str] = []
    for act in copilot.get("actions") or []:
        if act.get("type") != "Deploy":
            continue
        name = str(act.get("name") or "")
        loc = act.get("location") or []
        if len(loc) < 2:
            errors.append(f"{name}: invalid_location {loc}")
            continue
        col, a_row = int(loc[0]), int(loc[1])
        if not (0 <= col < w and 0 <= a_row < h):
            errors.append(f"{name}: out_of_bounds {[col, a_row]}")
            continue
        bt = str(tiles[grid_idx[a_row][col]].get("buildableType") or "NONE")
        req = OPERATOR_POSITION.get(name)
        if req == "ALL" and bt not in ("MELEE", "RANGED"):
            errors.append(f"{name}: tile {[col, a_row]} is {bt}")
        elif req and req != "ALL" and bt != req:
            errors.append(f"{name}: needs {req}, tile {[col, a_row]} is {bt}")
        if (col, a_row) in used:
            errors.append(f"{name}: overlaps {used[(col, a_row)]} at {[col, a_row]}")
        used[(col, a_row)] = name
    if errors:
        raise ValueError("Tile validation failed: " + "; ".join(errors))
    return [f"{n}@[{c},{r}]" for (c, r), n in used.items()]


def get_stage_tile_summary(stage_id: str) -> Dict[str, Any]:
    """Return exact deployable MELEE/RANGED tiles, spawns, blue gates, and a compact ASCII map.

    Coordinates strictly match MAA Copilot `[col, row]` (top-down row `0..height-1`, col `0..width-1`).
    """
    sid = stage_id.strip().upper()
    lvl_json = fetch_or_load_level_json(sid)
    if lvl_json is None or not lvl_json.exists():
        return {"found": False, "stage_id": sid, "error": f"level_json_missing:{sid}"}
    raw = json.loads(lvl_json.read_text(encoding="utf-8"))
    md = raw["mapData"]
    opts = raw.get("options") or {}
    grid_idx, tiles = md["map"], md["tiles"]
    h, w = len(grid_idx), len(grid_idx[0])

    melee: List[List[int]] = []
    ranged: List[List[int]] = []
    all_buildable: List[List[int]] = []
    starts: List[List[int]] = []
    ends: List[List[int]] = []
    rows_ascii: List[str] = ["    " + " ".join(str(c) for c in range(w))]

    for r in range(h):
        cells: List[str] = []
        for c in range(w):
            t = tiles[grid_idx[r][c]]
            tk = str(t.get("tileKey") or "")
            bt = str(t.get("buildableType") or "NONE")
            if tk == "tile_start" or tk == "tile_flystart":
                starts.append([c, r])
                cells.append("S")
            elif tk == "tile_end":
                ends.append([c, r])
                cells.append("E")
            elif bt == "MELEE":
                melee.append([c, r])
                cells.append("M")
            elif bt == "RANGED":
                ranged.append([c, r])
                cells.append("R")
            elif bt == "ALL":
                all_buildable.append([c, r])
                cells.append("A")
            else:
                cells.append(".")
        rows_ascii.append(f"r{r}: " + " ".join(cells))

    return {
        "found": True,
        "stage_id": sid,
        "width": w,
        "height": h,
        "initial_cost": int(opts.get("initialCost") or 10),
        "deploy_limit": int(opts.get("characterLimit") or 8),
        "melee_tiles": melee,
        "ranged_tiles": ranged,
        "all_tiles": all_buildable,
        "start_tiles": starts,
        "end_tiles": ends,
        "ascii_map": "\n".join(rows_ascii),
        "legend": "M=地面(MELEE) R=高台(RANGED) S=红门出生点 E=蓝门 .=墙/不可部署; 坐标为 [col, row]",
    }


def normalize_oper_entry(name: str, skill: int = 1, skill_usage: Optional[int] = None) -> Dict[str, Any]:
    if name in NO_SKILL_OPERATORS:
        return {"name": name, "skill": 0, "skill_usage": 0}
    return {"name": name, "skill": int(skill or 1), "skill_usage": 1 if skill_usage is None else int(skill_usage)}


def compile_playbook_to_copilot(
    playbook: Dict[str, Any],
    stage_name: str,
    include_skill_daemon: bool = True,
    level_json: Optional[pathlib.Path] = None,
) -> Dict[str, Any]:
    actions: List[Dict[str, Any]] = []
    opers_map: Dict[str, Dict[str, Any]] = {}
    if playbook.get("speed") == 2:
        actions.append({"type": "SpeedUp", "doc": "set_speed_2x"})
    for rule in playbook.get("rules") or []:
        rid = str(rule.get("id") or "")
        when = dict(rule.get("when") or {})
        act = dict(rule.get("action") or {})
        atype = str(act.get("type") or "").lower()
        if atype == "set_speed":
            if int(act.get("speed") or 1) == 2 and not any(a["type"] == "SpeedUp" for a in actions):
                actions.append({"type": "SpeedUp", "doc": rid or "set_speed_2x"})
        elif atype == "deploy":
            op = str(act.get("operator") or act.get("name") or "").strip()
            tile = act.get("tile") or act.get("location")
            if not op or not tile or len(tile) < 2:
                continue
            maa_act: Dict[str, Any] = {
                "type": "Deploy",
                "name": op,
                "location": [int(tile[0]), int(tile[1])],
                "direction": _DIR_MAP.get(str(act.get("direction") or "left").lower(), "Left"),
            }
            if when.get("kills_gte"):
                maa_act["kills"] = int(when["kills_gte"])
            if when.get("cost_gte"):
                maa_act["costs"] = int(when["cost_gte"])
            if rid:
                maa_act["doc"] = rid
            actions.append(maa_act)
            if op not in opers_map:
                opers_map[op] = normalize_oper_entry(op, int(act.get("skill") or 1), act.get("skill_usage"))
        elif atype in ("skill", "activate_skill"):
            op = str(act.get("operator") or act.get("name") or "").strip()
            if op and op not in NO_SKILL_OPERATORS:
                actions.append({"type": "Skill", "name": op, "doc": rid or f"skill_{op}"})
        elif atype == "retreat":
            op = str(act.get("operator") or act.get("name") or "").strip()
            if op:
                actions.append({"type": "Retreat", "name": op, "doc": rid or f"retreat_{op}"})
    if include_skill_daemon and any(o.get("skill_usage", 0) > 0 for o in opers_map.values()):
        actions.append({"type": "SkillDaemon", "doc": "auto_skills"})
    copilot = {
        "minimum_required": "v4.0.0",
        "stage_name": stage_name,
        "opers": list(opers_map.values()),
        "groups": [],
        "actions": actions,
        "doc": {"title": str(playbook.get("summary") or f"Playbook ({stage_name})")[:80]},
    }
    if level_json is not None:
        validate_copilot_tiles(copilot, level_json=level_json)
    return copilot


def sanitize_copilot_opers(copilot: Dict[str, Any]) -> Dict[str, Any]:
    cp = json.loads(json.dumps(copilot))
    cp["opers"] = [normalize_oper_entry(str(o["name"]), int(o.get("skill", 1)), o.get("skill_usage")) for o in (cp.get("opers") or [])]
    return cp
