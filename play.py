"""Single CLI entry point for cyber-handheld (赛博掌机)."""
from __future__ import annotations

import argparse
import json
import pathlib
import time

from core.brain import HttpChannelBrain, OpenAICompatBrain
from core.config import load_config
from core.daemon import serve_daemon
from core.device import UniversalDevice
from core.guides import GuideManager
from core.memory import GameMemory
from core.perception import LocalVision
from games.arknights.adapter import ArknightsAdapter
from games.arknights.planner import auto_plan_stage, build_stage_tactical_briefing
from games.generic_adapter import GenericGameAdapter


def _build_brain(cfg):
    if cfg.channel_url:
        return HttpChannelBrain(url=cfg.channel_url, token=cfg.channel_token)
    if cfg.openai_api_key:
        return OpenAICompatBrain(base_url=cfg.openai_base_url, api_key=cfg.openai_api_key, model=cfg.openai_model)
    return None


def cmd_bench(args: argparse.Namespace) -> None:
    cfg = load_config()
    device = UniversalDevice(cfg=cfg, prefer_backend=args.backend)
    vision = LocalVision()
    guides = GuideManager()
    try:
        print("=== 1. SCREENCAP BENCHMARK (ADB vs MaaFramework vs Direct NemuIpc) ===")
        cap_stats = device.benchmark_all(n=args.frames)
        print(json.dumps(cap_stats, ensure_ascii=False, indent=2))

        print("\n=== 2. LOCAL OCR BENCHMARK (Warm Full-Screen vs HUD ROI) ===")
        device.connect()
        frame = device.screencap()
        ocr_stats = vision.benchmark_ocr(frame)
        print(json.dumps(ocr_stats, ensure_ascii=False, indent=2))

        print("\n=== 3. MULTI-GAME PUBLIC WIKI API BENCHMARK (5 Wikis) ===")
        probes = [
            ("arknights", "0-4"),
            ("fgo", "阿尔托莉雅"),
            ("genshin", "蒙德"),
            ("starrail", "三月七"),
            ("reverse1999", "十四行诗"),
        ]
        wiki_results = []
        for game, query in probes:
            r = guides.fetch_stage_guide(game, query, use_cache=False)
            row = {
                "game": game,
                "source": r.get("source"),
                "found": bool(r.get("found")),
                "http_status": r.get("http_status"),
                "latency_ms": r.get("latency_ms"),
                "title": r.get("title"),
            }
            wiki_results.append(row)
            print(" ", json.dumps(row, ensure_ascii=False))

        out_path = pathlib.Path(args.save_json) if args.save_json else None
        if out_path is not None:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(
                json.dumps({"screencap": cap_stats, "ocr": ocr_stats, "wikis": wiki_results}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            print(f"\nSaved benchmark report -> {out_path}")
    finally:
        device.close()


def cmd_inspect(args: argparse.Namespace) -> None:
    cfg = load_config()
    device = UniversalDevice(cfg=cfg, prefer_backend=args.backend)
    vision = LocalVision()
    try:
        backend = device.connect()
        t0 = time.perf_counter()
        save_p = pathlib.Path(args.save) if args.save else None
        img = device.screencap(save_path=save_p)
        t_cap = (time.perf_counter() - t0) * 1000
        t1 = time.perf_counter()
        boxes = vision.ocr_boxes(img)
        t_ocr = (time.perf_counter() - t1) * 1000
        print(f"[INSPECT] backend={backend} size={img.shape[1]}x{img.shape[0]} cap={t_cap:.1f}ms ocr={t_ocr:.1f}ms elements={len(boxes)}")
        for b in boxes[:30]:
            print(f"  {b['text']!r:<26} center={b['center']} score={b['score']:.2f}")
    finally:
        device.close()


def cmd_guide(args: argparse.Namespace) -> None:
    gm = GuideManager()
    if args.operator:
        res = gm.fetch_operator(args.game, args.operator)
    else:
        res = gm.fetch_stage_guide(args.game, args.query, use_cache=not args.refresh)
        if args.game.lower() == "arknights" and not args.raw:
            notes_raw = (GameMemory("arknights").load().get("reviews") or {}).get(args.query.strip().upper()) or []
            note_texts = [str(n.get("note") or "") for n in notes_raw[-5:] if n.get("note")]
            res = build_stage_tactical_briefing(args.query, guide=res, memory_notes=note_texts)
    print(json.dumps(res, ensure_ascii=False, indent=2))


def cmd_plan(args: argparse.Namespace) -> None:
    gm = GuideManager()
    t0 = time.perf_counter()
    guide = gm.fetch_stage_guide(args.game, args.stage)
    roster = [x.strip() for x in args.roster.split(",") if x.strip()] if args.roster else None
    res = auto_plan_stage(args.stage, roster=roster, guide=guide, fetch_community=not args.offline)
    res["plan_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    print(json.dumps(res, ensure_ascii=False, indent=2))


def cmd_serve(args: argparse.Namespace) -> None:
    serve_daemon(host=args.host, port=args.port, prefer_backend=args.backend)


def cmd_run(args: argparse.Namespace) -> None:
    cfg = load_config()
    device = UniversalDevice(cfg=cfg, prefer_backend=args.backend)
    vision = LocalVision()
    guides = GuideManager()
    memory = GameMemory(args.game)
    brain = _build_brain(cfg)
    try:
        backend = device.connect()
        practice = (args.mode == "practice") and (not args.formal)
        print(f"[AGENT] game={args.game} backend={backend} stage={args.stage} mode={'practice' if practice else 'formal'} brain={'on' if brain else 'offline'}")
        out_dir = pathlib.Path(args.out_dir)
        if args.game.lower() == "arknights":
            adapter = ArknightsAdapter(device, vision, guides, memory)
            custom_playbook = None
            custom_copilot = None
            if args.playbook:
                raw_pb = json.loads(pathlib.Path(args.playbook).read_text(encoding="utf-8"))
                if isinstance(raw_pb.get("copilot"), dict):
                    custom_copilot = raw_pb["copilot"]
                elif isinstance(raw_pb.get("playbook"), dict):
                    custom_playbook = raw_pb["playbook"]
                elif "actions" in raw_pb and "opers" in raw_pb:
                    custom_copilot = raw_pb
                else:
                    custom_playbook = raw_pb
            roster = [x.strip() for x in args.roster.split(",") if x.strip()] if args.roster else None
            report = adapter.run_stage(
                args.stage,
                out_dir=out_dir,
                practice=practice,
                custom_playbook=custom_playbook,
                custom_copilot=custom_copilot,
                roster=roster,
            )
        else:
            adapter = GenericGameAdapter(device, vision, guides, memory)
            report = adapter.run_stage(args.stage, out_dir=out_dir, goal=args.goal, brain=brain, watch_sec=args.watch_sec)
        print(json.dumps(report, ensure_ascii=False, indent=2))
    finally:
        device.close()


def main() -> None:
    p = argparse.ArgumentParser(description="cyber-handheld (赛博掌机) CLI")
    sub = p.add_subparsers(dest="cmd", required=True)

    pb = sub.add_parser("bench", help="Benchmark ADB vs maafw vs NemuIpc, OCR, and 5 public game wikis")
    pb.add_argument("--backend", default="auto", choices=("auto", "maafw", "nemu_ipc", "adb"))
    pb.add_argument("--frames", type=int, default=15)
    pb.add_argument("--save-json", default="runs/bench_report.json")
    pb.set_defaults(func=cmd_bench)

    pi = sub.add_parser("inspect", help="Inspect current emulator screen (any game or app)")
    pi.add_argument("--backend", default="auto", choices=("auto", "maafw", "nemu_ipc", "adb"))
    pi.add_argument("--save", default="")
    pi.set_defaults(func=cmd_inspect)

    pg = sub.add_parser("guide", help="Query live public game wikis (PRTS / Mooncell / BWIKI)")
    pg.add_argument("--game", default="arknights")
    pg.add_argument("--query", default="0-4")
    pg.add_argument("--operator", default="")
    pg.add_argument("--refresh", action="store_true")
    pg.add_argument("--raw", action="store_true", help="Print raw wiki parse without tactical briefing")
    pg.set_defaults(func=cmd_guide)

    ppl = sub.add_parser("plan", help="Auto-generate a tile-validated pre-battle tactical plan")
    ppl.add_argument("--game", default="arknights", choices=("arknights",))
    ppl.add_argument("--stage", default="0-6")
    ppl.add_argument("--roster", default="", help="Comma-separated operator names")
    ppl.add_argument("--offline", action="store_true")
    ppl.set_defaults(func=cmd_plan)

    ps = sub.add_parser("serve", help="Run persistent local daemon (warm MuMu IPC + GPU OCR)")
    ps.add_argument("--host", default="127.0.0.1")
    ps.add_argument("--port", type=int, default=18765)
    ps.add_argument("--backend", default="auto", choices=("auto", "maafw", "nemu_ipc", "adb"))
    ps.set_defaults(func=cmd_serve)

    pr = sub.add_parser("run", help="Run a game stage or generic emulator goal")
    pr.add_argument("--game", default="generic", choices=("generic", "arknights"))
    pr.add_argument("--stage", default="0-3")
    pr.add_argument("--goal", default="")
    pr.add_argument("--mode", default="practice", choices=("practice", "formal"))
    pr.add_argument("--formal", action="store_true")
    pr.add_argument("--playbook", default="", help="Optional path to custom playbook or MAA copilot JSON")
    pr.add_argument("--roster", default="", help="Comma-separated operator names for auto-planner")
    pr.add_argument("--watch-sec", type=float, default=0.0)
    pr.add_argument("--backend", default="auto", choices=("auto", "maafw", "nemu_ipc", "adb"))
    pr.add_argument("--out-dir", default="runs/run_out")
    pr.set_defaults(func=cmd_run)

    args = p.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
