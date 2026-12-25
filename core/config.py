"""Zero-hardcode configuration loader (config.yaml + env vars + auto-detection)."""
from __future__ import annotations

import os
import pathlib
import shutil
from dataclasses import dataclass
from typing import Any, Dict, List

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent


def _load_yaml_config(path: pathlib.Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        import yaml  # type: ignore

        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def auto_find_mumu_root() -> str:
    """Probe common MuMu install roots without hardcoding any user directory."""
    candidates = [
        pathlib.Path(r"D:\Program Files\Netease\MuMu"),
        pathlib.Path(r"C:\Program Files\Netease\MuMu"),
        pathlib.Path(r"D:\Program Files\Netease\MuMuPlayer-12.0"),
        pathlib.Path(r"C:\Program Files\Netease\MuMuPlayer-12.0"),
        pathlib.Path(r"E:\Program Files\Netease\MuMu"),
    ]
    for root in candidates:
        if root.exists():
            if any(root.rglob("external_renderer_ipc.dll")):
                return str(root)
    return ""


def auto_find_mumu_dlls(mumu_root: str) -> List[str]:
    if not mumu_root:
        return []
    root = pathlib.Path(mumu_root)
    if not root.exists():
        return []
    found: List[str] = []
    for rel in (
        pathlib.Path("nx_main") / "sdk" / "external_renderer_ipc.dll",
        pathlib.Path("shell") / "sdk" / "external_renderer_ipc.dll",
    ):
        p = root / rel
        if p.exists():
            found.append(str(p))
    if not found:
        for p in root.rglob("external_renderer_ipc.dll"):
            found.append(str(p))
            if len(found) >= 3:
                break
    return found


def auto_find_adb(mumu_root: str) -> str:
    if mumu_root:
        root = pathlib.Path(mumu_root)
        for rel in (
            pathlib.Path("nx_main") / "adb.exe",
            pathlib.Path("shell") / "adb.exe",
        ):
            cand = root / rel
            if cand.exists():
                return str(cand)
    which = shutil.which("adb")
    if which:
        return which
    return "adb"


@dataclass
class AppConfig:
    mumu_root: str
    adb_path: str
    serial: str
    instance_index: int
    prefer_backend: str
    maa_dir: str
    openai_base_url: str
    openai_api_key: str
    openai_model: str
    channel_url: str
    channel_token: str


def load_config(config_path: pathlib.Path | None = None) -> AppConfig:
    cfg_file = config_path or (REPO_ROOT / "config.yaml")
    data = _load_yaml_config(cfg_file)
    dev = data.get("device") or {}
    ark = data.get("arknights") or {}
    br = data.get("brain") or {}

    mumu_root = os.getenv("CYBER_HANDHELD_MUMU_ROOT") or str(dev.get("mumu_root") or "").strip() or auto_find_mumu_root()
    adb_path = os.getenv("CYBER_HANDHELD_ADB") or str(dev.get("adb_path") or "").strip() or auto_find_adb(mumu_root)
    serial = os.getenv("CYBER_HANDHELD_SERIAL") or str(dev.get("serial") or "127.0.0.1:16384").strip()
    idx_raw = os.getenv("CYBER_HANDHELD_INSTANCE_INDEX") or dev.get("instance_index", 0)
    prefer = os.getenv("CYBER_HANDHELD_BACKEND") or str(dev.get("prefer_backend") or "auto").strip()
    maa_dir = os.getenv("CYBER_HANDHELD_MAA_DIR") or str(ark.get("maa_dir") or "").strip()

    return AppConfig(
        mumu_root=mumu_root,
        adb_path=adb_path,
        serial=serial,
        instance_index=int(idx_raw or 0),
        prefer_backend=prefer,
        maa_dir=maa_dir,
        openai_base_url=os.getenv("OPENAI_BASE_URL") or str(br.get("openai_base_url") or "https://api.openai.com/v1").strip(),
        openai_api_key=os.getenv("OPENAI_API_KEY") or str(br.get("openai_api_key") or "").strip(),
        openai_model=os.getenv("OPENAI_MODEL") or str(br.get("openai_model") or "gpt-4o-mini").strip(),
        channel_url=os.getenv("GAME_CHANNEL_URL") or str(br.get("channel_url") or "").strip(),
        channel_token=os.getenv("GAME_CHANNEL_TOKEN") or str(br.get("channel_token") or "").strip(),
    )
