"""Pluggable multi-game community wiki fetcher (5 public game wikis pre-registered)."""
from __future__ import annotations

import json
import pathlib
import re
import time
from typing import Any, Dict, List, Optional

import requests

CACHE_DIR = pathlib.Path(__file__).resolve().parent.parent / "cache" / "guides"
DEFAULT_HEADERS = {
    "User-Agent": "cyber-handheld/0.1 (open-source emulator companion; https://github.com)",
}


def _clean_value(val: str) -> str:
    s = re.sub(r"<!--.*?-->", "", val, flags=re.S)
    s = re.sub(r"\{\{color\|[^|}]+\|([^}]+)\}\}", r"\1", s)
    s = re.sub(r"<br\s*/?>", " ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = re.sub(r"\[\[[^|\]]*\|([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"\[\[([^\]]+)\]\]", r"\1", s)
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def parse_wiki_templates(wikitext: str) -> Dict[str, List[Dict[str, str]]]:
    result: Dict[str, List[Dict[str, str]]] = {}
    i, n = 0, len(wikitext)
    while i < n - 1:
        if wikitext[i] == "{" and wikitext[i + 1] == "{":
            depth, start, j = 0, i, i
            while j < n - 1:
                if wikitext[j] == "{" and wikitext[j + 1] == "{":
                    depth += 1
                    j += 2
                    continue
                if wikitext[j] == "}" and wikitext[j + 1] == "}":
                    depth -= 1
                    j += 2
                    if depth == 0:
                        break
                    continue
                j += 1
            block = wikitext[start + 2 : j - 2] if depth == 0 else ""
            if block and not block.startswith("#"):
                parts: List[str] = []
                p_depth = l_depth = 0
                buf: List[str] = []
                k = 0
                while k < len(block):
                    two = block[k : k + 2]
                    if two == "{{":
                        p_depth += 1
                        buf.append(two)
                        k += 2
                        continue
                    if two == "}}":
                        p_depth = max(0, p_depth - 1)
                        buf.append(two)
                        k += 2
                        continue
                    if two == "[[":
                        l_depth += 1
                        buf.append(two)
                        k += 2
                        continue
                    if two == "]]":
                        l_depth = max(0, l_depth - 1)
                        buf.append(two)
                        k += 2
                        continue
                    if block[k] == "|" and p_depth == 0 and l_depth == 0:
                        parts.append("".join(buf))
                        buf = []
                        k += 1
                        continue
                    buf.append(block[k])
                    k += 1
                parts.append("".join(buf))
                tname = parts[0].strip()
                fields: Dict[str, str] = {}
                for part in parts[1:]:
                    if "=" in part:
                        key, val = part.split("=", 1)
                        fields[key.strip()] = _clean_value(val)
                if fields:
                    result.setdefault(tname, []).append(fields)
            i = max(j, i + 2)
            continue
        i += 1
    return result


def _extract_story_hints(wikitext: str) -> List[str]:
    hints: List[str] = []
    for m in re.finditer(r"\{\{#invoke:IngameStory\|list(.*?)\}\}", wikitext, flags=re.S):
        for line in m.group(1).splitlines():
            line = line.strip()
            if ";;" in line and not line.startswith("|data=C;;"):
                txt = line.split(";;")[-1].strip()
                if len(txt) >= 6:
                    hints.append(_clean_value(txt))
    return hints[:6]


def _parse_prts_stage(title: str, wikitext: str, url: str, http_status: int) -> Dict[str, Any]:
    tmpls = parse_wiki_templates(wikitext)
    n_raw = (tmpls.get("普通关卡信息") or [{}])[0]
    c_raw = (tmpls.get("突袭关卡信息") or [{}])[0]
    e_raw = (tmpls.get("敌方情报") or [{}])[0]

    def _to_int(v: Optional[str]) -> Optional[int]:
        if not v:
            return None
        m = re.search(r"-?\d+", v)
        return int(m.group(0)) if m else None

    normal = {
        "code": n_raw.get("关卡代号", ""),
        "name": n_raw.get("关卡名", ""),
        "stage_id": n_raw.get("关卡id", ""),
        "recommended_level": n_raw.get("推荐等级", ""),
        "deploy_limit": _to_int(n_raw.get("部署上限")),
        "start_cost": _to_int(n_raw.get("初始COST")),
        "life_points": _to_int(n_raw.get("目标点耐久")),
        "enemy_count": _to_int(n_raw.get("敌人数量")),
        "map_size": n_raw.get("地图大小", ""),
        "description": n_raw.get("关卡描述", ""),
    }
    challenge = {"description": c_raw.get("关卡描述", ""), "info": c_raw.get("情报", "")}
    enemies: List[Dict[str, Any]] = []
    for idx in range(1, 20):
        ename = e_raw.get(f"敌人{idx}")
        if not ename:
            continue
        enemies.append({"name": ename, "count": _to_int(e_raw.get(f"敌人{idx}数量")) or 0})
    story_hints = _extract_story_hints(wikitext)
    enemy_str = "、".join(f"{e['name']}×{e['count']}" for e in enemies) or "未知"
    parts = [
        f"【{title}】地图 {normal['map_size'] or '?'}｜部署上限 {normal['deploy_limit']}｜初始费 {normal['start_cost']}｜耐久 {normal['life_points']}｜敌人 {normal['enemy_count']}",
        f"敌方：{enemy_str}",
    ]
    if normal["description"]:
        parts.append(f"说明：{normal['description']}")
    if story_hints:
        parts.append(f"提示：{' / '.join(story_hints[:2])}")
    if challenge["description"]:
        parts.append(f"突袭：{challenge['description']}")
    briefing = "\n".join(parts)[:550]
    return {
        "found": True,
        "source": "prts.wiki",
        "title": title,
        "url": url,
        "http_status": http_status,
        "normal": normal,
        "challenge": challenge,
        "enemies": enemies,
        "story_hints": story_hints,
        "briefing": briefing,
        "summary": briefing,
    }


class MediaWikiSource:
    """Reusable MediaWiki API source (PRTS.wiki, Mooncell, BWIKI, Fandom, etc.)."""

    def __init__(self, name: str, api_url: str, page_url_base: str = ""):
        self.name = name
        self.api_url = api_url
        self.page_url_base = page_url_base or api_url.replace("/api.php", "/w/")

    def search(self, query: str, limit: int = 5, timeout: float = 12.0) -> List[Dict[str, str]]:
        t0 = time.perf_counter()
        resp = requests.get(
            self.api_url,
            params={"action": "query", "list": "search", "srsearch": query, "srlimit": limit, "format": "json"},
            headers=DEFAULT_HEADERS,
            timeout=timeout,
        )
        resp.raise_for_status()
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        return [
            {
                "title": item.get("title", ""),
                "snippet": _clean_value(item.get("snippet", ""))[:240],
                "url": self.page_url_base + item.get("title", "").replace(" ", "_"),
                "latency_ms": str(latency_ms),
            }
            for item in (resp.json().get("query", {}).get("search") or [])
        ]

    def fetch_raw_wikitext(self, title: str, timeout: float = 12.0) -> Dict[str, Any]:
        resp = requests.get(
            self.api_url,
            params={
                "action": "query",
                "prop": "revisions",
                "titles": title,
                "rvprop": "content",
                "rvslots": "main",
                "redirects": 1,
                "format": "json",
            },
            headers=DEFAULT_HEADERS,
            timeout=timeout,
        )
        resp.raise_for_status()
        pages = resp.json().get("query", {}).get("pages") or {}
        for pid, page in pages.items():
            if str(pid) == "-1":
                continue
            revs = page.get("revisions") or []
            wt = ""
            if revs:
                slots = revs[0].get("slots") or {}
                wt = str((slots.get("main") or {}).get("*") or revs[0].get("*") or "")
            ptitle = str(page.get("title") or title)
            return {
                "found": True,
                "title": ptitle,
                "url": self.page_url_base + ptitle.replace(" ", "_"),
                "wikitext": wt,
                "http_status": resp.status_code,
            }
        return {"found": False, "title": title, "http_status": resp.status_code, "wikitext": ""}

    def fetch_page(self, title: str, timeout: float = 12.0) -> Dict[str, Any]:
        raw = self.fetch_raw_wikitext(title, timeout=timeout)
        if not raw["found"]:
            return {"found": False, "source": self.name, "title": title, "http_status": raw["http_status"]}
        cleaned = _clean_value(raw["wikitext"])[:1800]
        return {
            "found": True,
            "source": self.name,
            "title": raw["title"],
            "url": raw["url"],
            "summary": cleaned,
            "briefing": cleaned[:550],
            "http_status": raw["http_status"],
        }


class PrtsWikiSource(MediaWikiSource):
    """PRTS.wiki (Arknights community Wiki supported by Hypergryph Skland)."""

    def __init__(self) -> None:
        super().__init__("prts.wiki", "https://prts.wiki/api.php", "https://prts.wiki/w/")

    def fetch_stage_guide(self, stage_code: str, timeout: float = 12.0) -> Dict[str, Any]:
        hits = self.search(stage_code, limit=5, timeout=timeout)
        best_title = None
        code_l = stage_code.strip().lower()
        for h in hits:
            t = h["title"]
            if t.lower().startswith(code_l + " ") or t.lower() == code_l:
                best_title = t
                break
        if best_title is None and hits:
            best_title = hits[0]["title"]
        if not best_title:
            return {"found": False, "source": self.name, "query": stage_code, "search_hits": hits}
        raw = self.fetch_raw_wikitext(best_title, timeout=timeout)
        if not raw["found"]:
            return {"found": False, "source": self.name, "query": stage_code, "http_status": raw["http_status"]}
        parsed = _parse_prts_stage(raw["title"], raw["wikitext"], raw["url"], raw["http_status"])
        parsed["search_hits"] = hits[:3]
        return parsed

    def fetch_operator(self, name: str, timeout: float = 12.0) -> Dict[str, Any]:
        raw = self.fetch_raw_wikitext(name, timeout=timeout)
        if not raw["found"]:
            return {"found": False, "source": self.name, "operator": name, "http_status": raw["http_status"]}
        tmpls = parse_wiki_templates(raw["wikitext"])
        info = (tmpls.get("干员信息") or [{}])[0]
        rarity = info.get("星级", "")
        brief = f"【{raw['title']}】{int(rarity)+1 if rarity.isdigit() else rarity}★ {info.get('职业','')}/{info.get('分支','')}｜位置：{info.get('位置','')}｜特性：{info.get('特性','')}"
        return {"found": True, "source": self.name, "operator": raw["title"], "url": raw["url"], "http_status": raw["http_status"], "briefing": brief[:400]}


class GuideManager:
    """Unified multi-game guide fetcher with 5 pre-registered public wikis."""

    def __init__(self, cache_dir: pathlib.Path = CACHE_DIR) -> None:
        self.cache_dir = cache_dir
        self.sources: Dict[str, MediaWikiSource] = {
            "arknights": PrtsWikiSource(),
            "fgo": MediaWikiSource("mooncell", "https://fgo.wiki/api.php", "https://fgo.wiki/w/"),
            "genshin": MediaWikiSource("bwiki-ys", "https://wiki.biligame.com/ys/api.php", "https://wiki.biligame.com/ys/"),
            "starrail": MediaWikiSource("bwiki-sr", "https://wiki.biligame.com/sr/api.php", "https://wiki.biligame.com/sr/"),
            "reverse1999": MediaWikiSource("bwiki-1999", "https://wiki.biligame.com/reverse1999/api.php", "https://wiki.biligame.com/reverse1999/"),
        }
        self.local_guides: Dict[str, pathlib.Path] = {}

    def register_mediawiki(self, game: str, name: str, api_url: str, page_url_base: str = "") -> None:
        self.sources[game.lower()] = MediaWikiSource(name=name, api_url=api_url, page_url_base=page_url_base)

    def register_local_guide(self, game: str, path: pathlib.Path) -> None:
        self.local_guides[game.lower()] = pathlib.Path(path)

    def fetch_stage_guide(self, game: str, query: str, use_cache: bool = True, max_age_sec: int = 86400) -> Dict[str, Any]:
        g = game.lower()
        safe_q = re.sub(r"[^a-zA-Z0-9_\u4e00-\u9fff-]+", "_", query.strip())
        cache_file = self.cache_dir / g / f"{safe_q}.json"
        if use_cache and cache_file.exists() and (time.time() - cache_file.stat().st_mtime) < max_age_sec:
            data = json.loads(cache_file.read_text(encoding="utf-8"))
            if data.get("briefing"):
                data["cached"] = True
                return data
        src = self.sources.get(g)
        if src is None:
            p = self.local_guides.get(g)
            if p and p.exists():
                txt = p.read_text(encoding="utf-8", errors="ignore")[:1600]
                return {"found": True, "source": str(p), "briefing": txt, "summary": txt}
            return {"found": False, "game": g, "query": query, "reason": "no_guide_source_registered"}
        try:
            t0 = time.perf_counter()
            if isinstance(src, PrtsWikiSource):
                result = src.fetch_stage_guide(query)
            else:
                hits = src.search(query, limit=3)
                result = src.fetch_page(hits[0]["title"]) if hits else {"found": False, "source": src.name, "query": query}
                result["search_hits"] = hits
            result["game"] = g
            result["latency_ms"] = round((time.perf_counter() - t0) * 1000, 1)
            result["cached"] = False
            if result.get("found"):
                cache_file.parent.mkdir(parents=True, exist_ok=True)
                cache_file.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
            return result
        except Exception as exc:
            return {"found": False, "game": g, "query": query, "error": f"{type(exc).__name__}: {exc}"}

    def fetch_operator(self, game: str, name: str) -> Dict[str, Any]:
        src = self.sources.get(game.lower())
        if isinstance(src, PrtsWikiSource):
            return src.fetch_operator(name)
        return {"found": False, "game": game.lower(), "reason": "operator_lookup_unsupported"}
