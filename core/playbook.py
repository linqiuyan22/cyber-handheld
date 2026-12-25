"""Game-agnostic Playbook JSON normalization & validation."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

SCHEMA_VERSION = "1.0"
VALID_EVENTS = {"menu", "plan", "interrupt", "review"}


def validate_playbook(raw: Any, valid_action_types: Optional[set[str]] = None) -> Tuple[bool, List[str], Dict[str, Any]]:
    errors: List[str] = []
    if not isinstance(raw, dict):
        return False, ["playbook must be a JSON object"], {}
    ev = str(raw.get("event") or "plan")
    if ev not in VALID_EVENTS:
        errors.append(f"invalid event: {ev}")
        ev = "plan"
    norm: Dict[str, Any] = {
        "schema_version": str(raw.get("schema_version") or SCHEMA_VERSION),
        "event": ev,
        "stage_id": str(raw.get("stage_id") or ""),
        "summary": str(raw.get("summary") or ""),
        "say_to_user": raw.get("say_to_user") if isinstance(raw.get("say_to_user"), str) else None,
        "speed": raw.get("speed") if raw.get("speed") in (1, 2) else None,
        "immediate_actions": [],
        "rules": [],
        "review_notes": raw.get("review_notes"),
    }
    for i, act in enumerate(raw.get("immediate_actions") or []):
        if isinstance(act, dict) and act.get("type"):
            if valid_action_types and act["type"] not in valid_action_types:
                errors.append(f"immediate_actions[{i}]: unknown action type {act['type']}")
            norm["immediate_actions"].append(dict(act))
        else:
            errors.append(f"immediate_actions[{i}]: missing type")
    seen_ids: set[str] = set()
    for i, rule in enumerate(raw.get("rules") or []):
        if not isinstance(rule, dict):
            errors.append(f"rules[{i}]: not an object")
            continue
        rid = str(rule.get("id") or f"rule_{i + 1}")
        if rid in seen_ids:
            rid = f"{rid}_{i + 1}"
        seen_ids.add(rid)
        act = rule.get("action")
        if not isinstance(act, dict) or not act.get("type"):
            errors.append(f"rules[{i}] ({rid}): missing action.type")
            continue
        norm["rules"].append(
            {
                "id": rid,
                "once": bool(rule.get("once", True)),
                "when": dict(rule.get("when") or {}),
                "action": dict(act),
            }
        )
    return (len(errors) == 0), errors, norm
