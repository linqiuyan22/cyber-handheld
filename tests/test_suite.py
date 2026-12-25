"""Offline + mock-server test suite for cyber-handheld."""
from __future__ import annotations

import json
import pathlib
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer

import numpy as np

from core.brain import OpenAICompatBrain
from core.config import load_config
from core.guides import GuideManager, parse_wiki_templates
from core.loop import UniversalGameLoop
from core.memory import GameMemory
from core.perception import LocalVision
from core.safety import SafetyGuard
from core.som import annotate_som
from core.watcher import run_watch_rules
from games.arknights.adapter import _is_battle_active
from games.arknights.compiler import (
    compile_playbook_to_copilot,
    fetch_or_load_level_json,
    get_stage_tile_summary,
    sanitize_copilot_opers,
    validate_copilot_tiles,
)
from games.arknights.planner import auto_plan_stage, filter_copilot_actions
from games.arknights.tile_overlay import draw_arknights_tiles_overlay, project_stage_tiles


class _FakeDevice:
    def __init__(self) -> None:
        self.taps = []
        self.frames = [np.zeros((180, 320, 3), dtype=np.uint8), np.full((180, 320, 3), 25, dtype=np.uint8)]
        self.idx = 0

    def screencap(self, save_path=None):
        f = self.frames[min(self.idx, len(self.frames) - 1)]
        self.idx += 1
        return f

    def tap(self, x, y):
        self.taps.append((x, y))


class _FakeVision(LocalVision):
    def ocr_boxes(self, img_bgr, roi=None):
        return [{"text": "确认", "score": 0.99, "box": [10, 10, 60, 40], "center": (35, 25)}]

    def find_text(self, img_bgr, keywords, roi=None, min_score=0.55):
        return None


class _MockOpenAIHandler(BaseHTTPRequestHandler):
    seen_models = []

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        self.seen_models.append(body.get("model"))
        reply_json = json.dumps(
            {
                "summary": "mock plan",
                "review_notes": "mock review: ok",
                "immediate_actions": [{"type": "tap", "x": 120, "y": 80}],
            }
        )
        payload = {"choices": [{"message": {"content": f"```json\n{reply_json}\n```"}}]}
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format, *args):
        return


class TestCyberHandheld(unittest.TestCase):
    def test_01_config_loads_without_hardcoded_user_paths(self):
        cfg = load_config()
        self.assertTrue(cfg.serial)
        self.assertIn("openai", cfg.openai_base_url)

    def test_02_nested_wiki_template_parser_and_5_sources(self):
        wt = "{{突袭关卡信息|关卡描述={{color|#FF0000|附加条件：}}禁狙|情报=120%}}"
        self.assertEqual(parse_wiki_templates(wt)["突袭关卡信息"][0]["关卡描述"], "附加条件：禁狙")
        gm = GuideManager()
        for g in ("arknights", "fgo", "genshin", "starrail", "reverse1999"):
            self.assertIn(g, gm.sources)

    def test_03_compiler_2star_skill_safety(self):
        pb = {
            "speed": 2,
            "summary": "test",
            "rules": [
                {"id": "r1", "action": {"type": "deploy", "operator": "夜刀", "tile": [4, 3], "direction": "left"}},
                {"id": "r2", "action": {"type": "deploy", "operator": "阿米娅", "tile": [6, 3], "direction": "left"}},
            ],
        }
        cp = compile_playbook_to_copilot(pb, "0-3")
        by_name = {o["name"]: o for o in cp["opers"]}
        self.assertEqual(by_name["夜刀"]["skill"], 0)
        self.assertEqual(by_name["夜刀"]["skill_usage"], 0)
        self.assertEqual(by_name["阿米娅"]["skill_usage"], 1)
        self.assertEqual(cp["actions"][-1]["type"], "SkillDaemon")
        self.assertEqual(sanitize_copilot_opers({"opers": [{"name": "黑角", "skill": 1, "skill_usage": 1}]})["opers"][0]["skill"], 0)

    def test_04_safety_guard_blocks_only_real_money(self):
        sg = SafetyGuard()
        for blocked in ("立即充值648", "确认支付", "微信支付", "支付宝"):
            self.assertFalse(sg.check_text_safe(blocked)[0])
        for allowed in ("抽卡", "寻访十连", "消耗理智", "使用源石", "购买龙门币礼包", "演习", "开始行动"):
            self.assertTrue(sg.check_text_safe(allowed)[0])

    def test_05_openai_compat_brain_and_loop(self):
        _MockOpenAIHandler.seen_models = []
        srv = HTTPServer(("127.0.0.1", 0), _MockOpenAIHandler)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            with tempfile.TemporaryDirectory() as td:
                brain = OpenAICompatBrain(base_url=f"http://127.0.0.1:{port}/v1", api_key="mock-key", model="mock-vlm")
                mem = GameMemory("demo", root=pathlib.Path(td))
                loop = UniversalGameLoop(_FakeDevice(), _FakeVision(), mem, brain=brain, poll_interval_sec=0.05, stall_sec=5.0, interrupt_cooldown_sec=0.1)
                applied = []
                res = loop.run(
                    stage_id="DEMO-1",
                    max_sec=2.0,
                    max_ticks=3,
                    anomaly_fn=lambda f: "need_decision" if not applied else None,
                    apply_actions_fn=lambda acts: [applied.append(a) or "ok" for a in acts],
                )
                self.assertEqual(len(applied), 1)
                self.assertEqual(res["review_note"], "mock review: ok")
                self.assertIn("mock-vlm", _MockOpenAIHandler.seen_models)
                self.assertEqual(len(mem.load()["runs"]), 1)
        finally:
            srv.shutdown()
            srv.server_close()

    def test_06_auto_planner_multilane_06(self):
        plan = auto_plan_stage("0-6", fetch_community=False)
        br = plan["briefing"]
        cp = plan["copilot"]
        self.assertEqual(br["ground_lanes"], 2)
        self.assertTrue(br["has_drones"])
        deploys = [a for a in cp["actions"] if a["type"] == "Deploy"]
        self.assertLessEqual(len(deploys), br["deploy_limit"])
        self.assertGreaterEqual(len(deploys), 6)
        rows = {tuple(d["location"])[1] for d in deploys[:2]}
        self.assertEqual(len(rows), 2, "First two fast blockers must cover BOTH ground lanes")

    def test_07_fast_pixel_detectors(self):
        img = np.zeros((720, 1280, 3), dtype=np.uint8)
        # Bright corner badge in top-right
        img[20:70, 1180:1260] = 250
        ok, frac = LocalVision.has_bright_corner_badge(img, (0.90, 0.02, 0.99, 0.13))
        self.assertTrue(ok)
        self.assertGreater(frac, 0.1)
        # Dark story banner with sparse white text pixels
        img[40:145, 250:900] = 20
        img[70:78, 300:650] = 240
        ok_b, _ = LocalVision.has_dark_story_banner(img)
        self.assertTrue(ok_b)

    def test_08_custom_playbook_validation_and_review_memory(self):
        lvl = fetch_or_load_level_json("0-7")
        good_pb = {
            "speed": 2,
            "summary": "custom 0-7 test",
            "rules": [
                {"id": "b1", "action": {"type": "deploy", "operator": "夜刀", "tile": [3, 3], "direction": "right"}},
                {"id": "c1", "action": {"type": "deploy", "operator": "阿米娅", "tile": [5, 2], "direction": "left"}},
            ],
        }
        cp = compile_playbook_to_copilot(good_pb, "0-7", level_json=lvl)
        tiles = validate_copilot_tiles(cp, lvl)
        self.assertEqual(len(tiles), 2)
        bad_pb = {
            "rules": [
                {"id": "bad", "action": {"type": "deploy", "operator": "夜刀", "tile": [5, 2], "direction": "left"}},
            ]
        }
        with self.assertRaises(ValueError):
            compile_playbook_to_copilot(bad_pb, "0-7", level_json=lvl)
        with tempfile.TemporaryDirectory() as td:
            mem = GameMemory("arknights", root=pathlib.Path(td))
            mem.append_review_note("0-7", "阿米娅早点下很舒服")
            self.assertEqual(mem.load()["reviews"]["0-7"][0]["note"], "阿米娅早点下很舒服")

    def test_09_battle_active_rejects_fiery_map_frame(self):
        # Synthetic fiery-orange map (BGR: high R, low B, bright background, no blue rook)
        map_img = np.zeros((900, 1600, 3), dtype=np.uint8)
        map_img[:] = (35, 115, 220)
        map_img[25:110, 1470:1565] = (250, 250, 250)  # bright white sanity numbers
        self.assertFalse(_is_battle_active(map_img, vision=None))

        # Synthetic battle HUD (dark center-top bar + orange enemy icon + blue rook shield)
        hud_img = np.full((900, 1600, 3), 60, dtype=np.uint8)
        hud_img[int(900 * 0.02) : int(900 * 0.07), int(1600 * 0.42) : int(1600 * 0.52)] = (35, 35, 35)
        hud_img[int(900 * 0.025) : int(900 * 0.060), int(1600 * 0.385) : int(1600 * 0.415)] = (30, 120, 220)
        hud_img[int(900 * 0.02) : int(900 * 0.07), int(1600 * 0.525) : int(1600 * 0.560)] = (220, 145, 50)
        self.assertTrue(_is_battle_active(hud_img, vision=None))

    def test_10_prts_plus_action_filter_and_tile_summary(self):
        raw_content = {
            "actions": [
                {"type": "Output", "doc": "spam warning"},
                {"type": "SpeedUp"},
                {"type": "Deploy", "name": "炎熔", "location": [4, 3], "direction": "Left", "costs": 27},
                {"type": "Skill", "name": "炎熔"},
                {"type": "Retreat", "name": "芬"},
                {"type": "SkillDaemon"},
            ]
        }
        kept = filter_copilot_actions(raw_content)
        self.assertEqual([a["type"] for a in kept], ["SpeedUp", "Deploy", "Skill", "Retreat", "SkillDaemon"])
        self.assertEqual(kept[1]["costs"], 27)
        lvl = fetch_or_load_level_json("0-7")
        if lvl and lvl.exists():
            summary = get_stage_tile_summary("0-7")
            self.assertTrue(summary["found"])
            self.assertGreater(len(summary["melee_tiles"]), 0)
            self.assertGreater(len(summary["ranged_tiles"]), 0)
            self.assertIn("M", summary["ascii_map"])
            self.assertIn("R", summary["ascii_map"])

    def test_11_tile_overlay_projection(self):
        with tempfile.TemporaryDirectory() as td:
            tp_dir = pathlib.Path(td) / "resource" / "Arknights-Tile-Pos"
            tp_dir.mkdir(parents=True)
            tiles = [[{"heightType": 1, "buildableType": 0} for _ in range(8)] for _ in range(7)]
            tiles[3][4] = {"heightType": 1, "buildableType": 2}  # RANGED center
            tiles[2][3] = {"heightType": 0, "buildableType": 1}  # MELEE
            sample = {
                "code": "0-9",
                "stageId": "main_00-09",
                "levelId": "obt/main/level_main_00-09",
                "name": "临光",
                "width": 8,
                "height": 7,
                "view": [[0.0, -4.81, -7.76], [0.5975, -5.31, -8.6421]],
                "tiles": tiles,
            }
            (tp_dir / "main_00-09-obt-main-level_main_00-09.json").write_text(json.dumps(sample), encoding="utf-8")
            proj = project_stage_tiles("0-9", 1600, 900, maa_dir=td)
            self.assertTrue(proj["ok"])
            self.assertEqual(len(proj["melee_tiles"]), 1)
            self.assertEqual(len(proj["ranged_tiles"]), 1)
            rx, ry = proj["ranged_tiles"][0]["x"], proj["ranged_tiles"][0]["y"]
            self.assertTrue(0 < rx < 1600 and 0 < ry < 900)
            frame = np.zeros((900, 1600, 3), dtype=np.uint8)
            out, info = draw_arknights_tiles_overlay(frame, "0-9", maa_dir=td, preview_width=800)
            self.assertEqual(out.shape, (450, 800, 3))
            self.assertTrue(info["ok"])
            self.assertGreater(int(out.sum()), 0)

    def test_12_som_annotator(self):
        class _MockSomVision(LocalVision):
            def ocr_boxes(self, img_bgr, roi=None):
                return [
                    {"text": "开始行动", "score": 0.98, "box": [1200, 700, 1480, 780], "center": (1340, 740)},
                    {"text": "演习", "score": 0.95, "box": [950, 700, 1120, 780], "center": (1035, 740)},
                    {"text": "noise", "score": 0.20, "box": [10, 10, 40, 30], "center": (25, 20)},
                ]

        img = np.zeros((900, 1600, 3), dtype=np.uint8)
        out, elems = annotate_som(img, _MockSomVision(), preview_width=800)
        self.assertEqual(out.shape, (450, 800, 3))
        self.assertEqual(len(elems), 2)
        self.assertEqual(elems[0]["tag"], "@1")
        self.assertEqual(elems[0]["text"], "演习")
        self.assertEqual(elems[1]["tag"], "@2")
        self.assertEqual(elems[1]["x"], 1340)

    def test_13_watch_and_act_engine(self):
        class _MockDev:
            def __init__(self):
                self.taps = []
                self.calls = 0

            def screencap(self):
                self.calls += 1
                return np.zeros((720, 1280, 3), dtype=np.uint8)

            def tap(self, x, y):
                self.taps.append((x, y))

            def swipe(self, x1, y1, x2, y2, duration_ms=250, start_hold_ms=0, end_hold_ms=60):
                return None

        class _MockWatchVision(LocalVision):
            def __init__(self):
                super().__init__()
                self.n = 0

            def ocr_boxes(self, img_bgr, roi=None):
                self.n += 1
                if self.n >= 2:
                    return [{"text": "开始行动", "score": 0.97, "box": [900, 600, 1100, 670], "center": (1000, 635)}]
                return [{"text": "读取中", "score": 0.90, "box": [500, 300, 700, 350], "center": (600, 325)}]

        dev = _MockDev()
        res = run_watch_rules(
            dev,
            _MockWatchVision(),
            rules=[
                {
                    "id": "click_start",
                    "once": True,
                    "when": {"text_present": ["开始行动"]},
                    "actions": [{"action": "tap", "target": "开始行动"}],
                }
            ],
            max_duration_sec=3.0,
            poll_interval_ms=80,
        )
        self.assertEqual(res["finished_reason"], "all_rules_fired")
        self.assertEqual(dev.taps, [(1000, 635)])
        self.assertEqual(len(res["triggered"]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
