"""Render an Arknights / PRTS industrial-tactical GitHub cover banner (1280x640).

Pure HTML + CSS + inline SVG rendered via Playwright Chromium. ZERO AI image generation.
"""
from __future__ import annotations

import pathlib

from playwright.sync_api import sync_playwright

OUT_PATH = pathlib.Path(__file__).resolve().parent / "assets" / "cover-github.png"

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body {
    width: 1280px; height: 640px; overflow: hidden;
    background: #0B0E13;
    font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans SC", "Segoe UI", sans-serif;
    color: #F4F6F9;
  }
  .canvas {
    position: relative; width: 1280px; height: 640px;
    background:
      radial-gradient(circle at 18% 22%, rgba(0, 184, 255, 0.14), transparent 45%),
      radial-gradient(circle at 86% 78%, rgba(242, 201, 0, 0.11), transparent 42%),
      linear-gradient(135deg, #0B0E13 0%, #10151E 52%, #0D1118 100%);
  }
  /* Subtle blueprint grid */
  .grid {
    position: absolute; inset: 0;
    background-image:
      linear-gradient(rgba(255,255,255,0.032) 1px, transparent 1px),
      linear-gradient(90deg, rgba(255,255,255,0.032) 1px, transparent 1px);
    background-size: 32px 32px;
    mask-image: linear-gradient(to bottom, rgba(0,0,0,0.85), rgba(0,0,0,0.35));
  }
  /* Top diagonal accent bar */
  .top-bar {
    position: absolute; top: 0; left: 0; right: 0; height: 42px;
    background: rgba(14, 18, 25, 0.92);
    border-bottom: 1px solid rgba(255,255,255,0.10);
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 40px;
    font-family: "Consolas", "JetBrains Mono", monospace;
    font-size: 12px; letter-spacing: 0.14em; color: rgba(244,246,249,0.72);
  }
  .top-left { display: flex; align-items: center; gap: 14px; }
  .dot {
    width: 8px; height: 8px; background: #F2C900;
    display: inline-block; transform: rotate(45deg);
    box-shadow: 0 0 10px rgba(242,201,0,0.65);
  }
  .top-right { display: flex; align-items: center; gap: 18px; }
  .pill-edition {
    background: rgba(0, 184, 255, 0.14);
    border: 1px solid rgba(0, 184, 255, 0.45);
    color: #5ED4FF;
    padding: 3px 10px; font-size: 11px; letter-spacing: 0.12em;
  }
  /* Big translucent background rhodes/PRTS geometry */
  .bg-svg {
    position: absolute; inset: 0; pointer-events: none;
  }
  /* Main layout */
  .content {
    position: absolute; top: 42px; bottom: 44px; left: 0; right: 0;
    z-index: 2;
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 56px;
    gap: 44px;
  }
  .hero { flex: 1.15; }
  .kicker {
    display: inline-flex; align-items: center; gap: 10px;
    background: #F2C900; color: #0B0E13;
    font-family: "Consolas", monospace;
    font-weight: 800; font-size: 12px; letter-spacing: 0.14em;
    padding: 5px 14px;
    clip-path: polygon(0 0, 100% 0, calc(100% - 10px) 100%, 0 100%);
    margin-bottom: 20px;
  }
  .title-zh {
    font-size: 74px; font-weight: 900; line-height: 1.04;
    letter-spacing: 0.04em;
    color: #FFFFFF;
    text-shadow: 0 6px 28px rgba(0, 0, 0, 0.55);
  }
  .title-en {
    margin-top: 6px;
    font-family: "Consolas", "Segoe UI", monospace;
    font-size: 24px; font-weight: 700;
    letter-spacing: 0.26em;
    color: #00B8FF;
  }
  .divider {
    width: 140px; height: 3px; margin: 22px 0 20px;
    background: linear-gradient(90deg, #F2C900 0%, #F2C900 65%, #00B8FF 65%, #00B8FF 100%);
  }
  .subtitle {
    font-size: 18px; line-height: 1.65;
    color: rgba(244, 246, 249, 0.86);
    max-width: 560px;
    font-weight: 500;
  }
  .subtitle strong { color: #F2C900; font-weight: 700; }
  .tags {
    margin-top: 26px;
    display: grid; grid-template-columns: repeat(2, max-content); gap: 10px 12px;
  }
  .tag {
    font-family: "Consolas", monospace;
    font-size: 12px; letter-spacing: 0.06em;
    color: #D7E2EE;
    background: rgba(255,255,255,0.055);
    border: 1px solid rgba(255,255,255,0.16);
    border-left: 3px solid #00B8FF;
    padding: 6px 12px;
  }
  .tag.yellow { border-left-color: #F2C900; }

  /* Right telemetry card */
  .card {
    flex: 0.88;
    background: rgba(15, 20, 28, 0.90);
    border: 1px solid rgba(255,255,255,0.14);
    clip-path: polygon(0 0, calc(100% - 24px) 0, 100% 24px, 100% 100%, 24px 100%, 0 calc(100% - 24px));
    padding: 26px 28px 24px;
    box-shadow: 0 18px 48px rgba(0, 0, 0, 0.55);
    position: relative;
  }
  .card::before {
    content: "";
    position: absolute; top: 0; left: 0; right: 24px; height: 2px;
    background: linear-gradient(90deg, #00B8FF 0%, rgba(0,184,255,0.2) 100%);
  }
  .card-hdr {
    display: flex; justify-content: space-between; align-items: center;
    font-family: "Consolas", monospace;
    font-size: 11px; letter-spacing: 0.14em; color: rgba(244,246,249,0.60);
    margin-bottom: 18px;
    padding-bottom: 10px;
    border-bottom: 1px solid rgba(255,255,255,0.09);
  }
  .card-hdr .live { color: #36D399; font-weight: 700; }
  .bar-group { margin-bottom: 16px; }
  .bar-row { margin-bottom: 14px; }
  .bar-meta {
    display: flex; justify-content: space-between; align-items: baseline;
    margin-bottom: 6px;
    font-family: "Consolas", monospace;
  }
  .bar-label { font-size: 12px; color: rgba(244,246,249,0.82); letter-spacing: 0.06em; }
  .bar-val { font-size: 15px; font-weight: 700; color: #FFFFFF; }
  .bar-val .mult {
    font-size: 11px; font-weight: 700; margin-left: 8px;
    padding: 1px 6px; background: rgba(242,201,0,0.18); color: #F2C900;
  }
  .bar-val .mult.cyan { background: rgba(0,184,255,0.18); color: #5ED4FF; }
  .track {
    width: 100%; height: 10px; background: rgba(255,255,255,0.08);
    overflow: hidden; position: relative;
  }
  .fill { height: 100%; }
  .fill.adb { width: 100%; background: linear-gradient(90deg, #5A6577, #FF5A5F); }
  .fill.maafw { width: 11%; min-width: 48px; background: linear-gradient(90deg, #0088CC, #00D2FF); box-shadow: 0 0 12px rgba(0,184,255,0.6); }
  .fill.nemu { width: 7%; min-width: 34px; background: linear-gradient(90deg, #D4AA00, #FFE047); box-shadow: 0 0 12px rgba(242,201,0,0.7); }
  .note-scale {
    font-family: "Consolas", monospace; font-size: 10px;
    color: rgba(244,246,249,0.42); letter-spacing: 0.06em;
    margin-top: -6px; margin-bottom: 18px;
  }
  .status-list {
    border-top: 1px solid rgba(255,255,255,0.09);
    padding-top: 14px;
    display: flex; flex-direction: column; gap: 9px;
  }
  .status-item {
    display: flex; justify-content: space-between; align-items: center;
    font-size: 12.5px;
    background: rgba(255,255,255,0.032);
    padding: 7px 11px;
    border-left: 2px solid rgba(255,255,255,0.22);
  }
  .status-item.ok { border-left-color: #36D399; }
  .status-item.cyan { border-left-color: #00B8FF; }
  .status-item.gold { border-left-color: #F2C900; }
  .st-name { color: rgba(244,246,249,0.88); font-weight: 600; }
  .st-badge {
    font-family: "Consolas", monospace; font-size: 11px; font-weight: 700;
    letter-spacing: 0.08em;
  }
  .st-badge.ok { color: #36D399; }
  .st-badge.cyan { color: #5ED4FF; }
  .st-badge.gold { color: #F2C900; }

  /* Bottom hazard strip */
  .bottom-bar {
    position: absolute; bottom: 0; left: 0; right: 0; height: 44px;
    background: #090C11;
    border-top: 1px solid rgba(255,255,255,0.10);
    display: flex; align-items: center; justify-content: space-between;
    padding: 0 40px 0 0;
    font-family: "Consolas", monospace; font-size: 12px;
    color: rgba(244,246,249,0.62); letter-spacing: 0.10em;
  }
  .hazard {
    width: 240px; height: 100%;
    background: repeating-linear-gradient(
      -45deg,
      #F2C900,
      #F2C900 12px,
      #141820 12px,
      #141820 24px
    );
    clip-path: polygon(0 0, 100% 0, calc(100% - 28px) 100%, 0 100%);
  }
  .bottom-meta { display: flex; align-items: center; gap: 22px; }
  .bottom-meta strong { color: #F4F6F9; }
</style>
</head>
<body>
<div class="canvas">
  <div class="grid"></div>
  <svg class="bg-svg" viewBox="0 0 1280 640" xmlns="http://www.w3.org/2000/svg">
    <!-- Subtle diagonal tactical lines & reticle -->
    <line x1="680" y1="42" x2="540" y2="596" stroke="rgba(255,255,255,0.045)" stroke-width="1"/>
    <line x1="708" y1="42" x2="568" y2="596" stroke="rgba(0,184,255,0.08)" stroke-width="1"/>
    <polygon points="1080,82 1218,162 1218,322 1080,402 942,322 942,162"
             fill="none" stroke="rgba(255,255,255,0.04)" stroke-width="2"/>
    <polygon points="1100,104 1210,168 1210,296 1100,360 990,296 990,168"
             fill="none" stroke="rgba(242,201,0,0.05)" stroke-width="1" stroke-dasharray="6 6"/>
    <!-- Left vertical marker -->
    <rect x="0" y="130" width="6" height="190" fill="#F2C900"/>
    <rect x="0" y="330" width="6" height="44" fill="#00B8FF"/>
  </svg>

  <div class="top-bar">
    <div class="top-left">
      <span class="dot"></span>
      <span>// TERMINAL: PRTS-EMU // CYBER-HANDHELD // VER 0.1.0</span>
    </div>
    <div class="top-right">
      <span>MUMU 15 · ANDROID</span>
      <span class="pill-edition">2026 XMAS PREVIEW</span>
    </div>
  </div>

  <div class="content">
    <div class="hero">
      <div class="kicker">OPEN-SOURCE EMULATOR COMPANION</div>
      <div class="title-zh">赛博掌机</div>
      <div class="title-en">CYBER-HANDHELD</div>
      <div class="divider"></div>
      <div class="subtitle">
        适合<strong>家里没有多余备用机</strong>的赛博家庭（不是）<br/>
        用一台电脑模拟器，给自家小机攒一台专属安卓掌机——<br/>
        自己查攻略、自己打游戏、自己逛安卓世界。
      </div>
      <div class="tags">
        <span class="tag yellow">MaaFramework IPC</span>
        <span class="tag">Multi-Game Wiki</span>
        <span class="tag">Fast / Slow Brain</span>
        <span class="tag">OpenAI-Compat VLM</span>
      </div>
    </div>

    <div class="card">
      <div class="card-hdr">
        <span>TELEMETRY // SCREENCAP LATENCY</span>
        <span class="live">● MEASURED LIVE</span>
      </div>
      <div class="bar-group">
        <div class="bar-row">
          <div class="bar-meta">
            <span class="bar-label">ADB SCREENCAP (LEGACY)</span>
            <span class="bar-val">796.5 ms</span>
          </div>
          <div class="track"><div class="fill adb"></div></div>
        </div>
        <div class="bar-row">
          <div class="bar-meta">
            <span class="bar-label">MAAFW 6.0 IPC</span>
            <span class="bar-val">17.6 ms<span class="mult cyan">45×</span></span>
          </div>
          <div class="track"><div class="fill maafw"></div></div>
        </div>
        <div class="bar-row">
          <div class="bar-meta">
            <span class="bar-label">NEMU DIRECT IPC</span>
            <span class="bar-val">11.1 ms<span class="mult">72×</span></span>
          </div>
          <div class="track"><div class="fill nemu"></div></div>
        </div>
      </div>
      <div class="note-scale">* 15-frame avg on MuMu 15 · Lower is faster · Visual bars clamped for readability</div>

      <div class="status-list">
        <div class="status-item cyan">
          <span class="st-name">DirectML GPU OCR · 10.3s → 360ms</span>
          <span class="st-badge cyan">29× FAST</span>
        </div>
        <div class="status-item ok">
          <span class="st-name">自动排阵 + 常驻后台 + 公共 Wiki</span>
          <span class="st-badge ok">6ms PLAN</span>
        </div>
        <div class="status-item gold">
          <span class="st-name">实机推关 · 0-3 ~ 0-6 · 解锁 TR-5</span>
          <span class="st-badge gold">AUTO CLEAR</span>
        </div>
      </div>
    </div>
  </div>

  <div class="bottom-bar">
    <div class="hazard"></div>
    <div class="bottom-meta">
      <span><strong>MIT</strong> LICENSE</span>
      <span>PYTHON 3.10+</span>
      <span>GITHUB // CYBER-HANDHELD</span>
    </div>
  </div>
</div>
</body>
</html>
"""


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        exec_path = next(
            (
                cand
                for cand in (
                    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
                )
                if pathlib.Path(cand).exists()
            ),
            None,
        )
        browser = p.chromium.launch(headless=True, executable_path=exec_path)
        page = browser.new_page(viewport={"width": 1280, "height": 640}, device_scale_factor=2)
        page.set_content(HTML, wait_until="load")
        page.screenshot(path=str(OUT_PATH), full_page=False)
        browser.close()
    print(f"Rendered crisp cover banner -> {OUT_PATH} ({OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
