"""Render editorial art-poster GitHub covers (1280x640 @ 2x) via handcrafted SVG + Canvas + Playwright.

Zero AI image generation. Zero hardcoded user paths.
Outputs:
  - Direction A (default): docs/assets/cover-github.png  ("Nocturne Astrolabe · 岁夜星轨")
  - Direction B (optional): --out <path> --variant amber ("Frosted Amber Window · 冬窗金箔")
"""
from __future__ import annotations

import argparse
import base64
import math
import os
import pathlib
import tempfile
from typing import Optional

from playwright.sync_api import sync_playwright

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO_ROOT / "docs" / "assets" / "cover-github.png"


def _find_font(*candidates: pathlib.Path) -> Optional[pathlib.Path]:
    for c in candidates:
        if c and c.exists() and c.is_file():
            return c
    return None


def _font_face_data(family: str, path: Optional[pathlib.Path], style: str = "normal", weight: str = "400") -> str:
    if path is None:
        return ""
    ext = path.suffix.lower()
    mime = "font/otf" if ext == ".otf" else "font/ttf"
    fmt = "opentype" if ext == ".otf" else "truetype"
    if path.stat().st_size <= 600_000:
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        src = f"url('data:{mime};base64,{b64}') format('{fmt}')"
    else:
        src = f"url('{path.resolve().as_uri()}') format('{fmt}')"
    return f"@font-face {{ font-family: '{family}'; src: {src}; font-style: {style}; font-weight: {weight}; font-display: block; }}"


def _build_font_css() -> str:
    home = pathlib.Path.home()
    local_app = pathlib.Path(os.environ.get("LOCALAPPDATA", ""))
    win_fonts = pathlib.Path(r"C:\Windows\Fonts")
    canvas_fonts = home / ".agents" / "skills" / "canvas-design" / "canvas-fonts"
    user_fonts = local_app / "Microsoft" / "Windows" / "Fonts"

    inst_it = _find_font(canvas_fonts / "InstrumentSerif-Italic.ttf")
    inst_reg = _find_font(canvas_fonts / "InstrumentSerif-Regular.ttf")
    crimson_it = _find_font(canvas_fonts / "CrimsonPro-Italic.ttf")
    geist_mono = _find_font(canvas_fonts / "GeistMono-Regular.ttf")
    cjk_display = _find_font(
        user_fonts / "4084_方正大标宋_GBK.TTF",
        user_fonts / "4114_方正小标宋_GBK.TTF",
        win_fonts / "AdobeSongStd-Light.otf",
        win_fonts / "simsun.ttc",
    )
    cjk_body = _find_font(
        user_fonts / "4114_方正小标宋_GBK.TTF",
        user_fonts / "4103_方正书宋_GBK.TTF",
        win_fonts / "AdobeSongStd-Light.otf",
        win_fonts / "STSONG.TTF",
    )
    blocks = [
        _font_face_data("InstSerif", inst_it, style="italic", weight="400"),
        _font_face_data("InstSerif", inst_reg, style="normal", weight="400"),
        _font_face_data("CrimsonIt", crimson_it, style="italic", weight="400"),
        _font_face_data("GeistMono", geist_mono, style="normal", weight="400"),
        _font_face_data("DisplaySong", cjk_display, style="normal", weight="400"),
        _font_face_data("BodySong", cjk_body, style="normal", weight="400"),
    ]
    return "\n".join(b for b in blocks if b)


def _sunburst_svg(cx: float, cy: float, gold: str, cream: str, crimson: str, teal: str) -> str:
    """Sculpted sacred sunburst medallion with sinuous tapered flame rays & lotus filigree."""
    parts = [f'<g transform="translate({cx},{cy})">']
    parts.append(f'<circle r="272" fill="none" stroke="{gold}" stroke-opacity="0.22" stroke-width="0.9"/>')
    parts.append(f'<circle r="254" fill="none" stroke="{cream}" stroke-opacity="0.18" stroke-width="0.6" stroke-dasharray="2 7"/>')
    parts.append(f'<circle r="230" fill="none" stroke="{gold}" stroke-opacity="0.34" stroke-width="1.0"/>')

    petal_n = 24
    for i in range(petal_n):
        a = i * 360.0 / petal_n
        parts.append(
            f'<g transform="rotate({a:.2f})">'
            f'<path d="M -25,-204 Q 0,-240 25,-204" fill="url(#haloFill)" stroke="{gold}" stroke-opacity="0.54" stroke-width="0.95"/>'
            f'<path d="M -14,-204 Q 0,-225 14,-204" fill="none" stroke="{cream}" stroke-opacity="0.30" stroke-width="0.6"/>'
            f'<circle cx="0" cy="-220" r="2.1" fill="{cream}" fill-opacity="0.78"/>'
            f'<circle cx="0" cy="-209" r="1.0" fill="{teal if i % 2 == 0 else gold}" fill-opacity="0.72"/>'
            f'</g>'
        )

    parts.append(f'<circle r="196" fill="none" stroke="{gold}" stroke-opacity="0.56" stroke-width="1.35"/>')
    parts.append(f'<circle r="187" fill="none" stroke="{cream}" stroke-opacity="0.26" stroke-width="0.7"/>')
    for i in range(48):
        a = i * 360.0 / 48.0
        r_dot = 191.5
        parts.append(
            f'<circle cx="{math.sin(math.radians(a))*r_dot:.1f}" cy="{-math.cos(math.radians(a))*r_dot:.1f}" '
            f'r="{1.6 if i % 4 == 0 else 0.85}" fill="{teal if i % 6 == 3 else cream}" fill-opacity="{0.78 if i % 4 == 0 else 0.40}"/>'
        )

    ray_n = 18
    for i in range(ray_n):
        a = i * 360.0 / ray_n
        parts.append(
            f'<g transform="rotate({a:.2f})">'
            f'<path d="M -8.5,-96 C -11,-126 5,-150 -2.5,-185 C 4,-152 13,-126 8.5,-96 Z" '
            f'fill="url(#rayGold)" fill-opacity="0.90" stroke="{cream}" stroke-opacity="0.28" stroke-width="0.35"/>'
            f'<path d="M 0,-102 C -1.5,-130 3,-150 -1.5,-174" fill="none" stroke="{cream}" stroke-opacity="0.45" stroke-width="0.6"/>'
            f'<g transform="rotate(10)">'
            f'<path d="M -2.2,-100 L 0,-168 L 2.2,-100 Z" fill="{cream}" fill-opacity="0.52"/>'
            f'<circle cx="0" cy="-174" r="1.8" fill="{gold}" fill-opacity="0.86"/>'
            f'</g>'
            f'</g>'
        )

    parts.append(f'<circle r="101" fill="none" stroke="{gold}" stroke-opacity="0.78" stroke-width="1.5"/>')
    parts.append(f'<circle r="94" fill="url(#sunCore)"/>')
    parts.append(f'<circle r="84" fill="none" stroke="{cream}" stroke-opacity="0.42" stroke-width="0.85" stroke-dasharray="1.4 4.4"/>')
    parts.append(f'<circle r="63" fill="none" stroke="{teal}" stroke-opacity="0.62" stroke-width="1.25"/>')
    parts.append(f'<circle r="53" fill="none" stroke="{cream}" stroke-opacity="0.56" stroke-width="0.8"/>')

    for ang in (0, 90, 180, 270):
        parts.append(
            f'<g transform="rotate({ang}) translate(0,-73)">'
            f'<polygon points="0,-5 3.5,0 0,5 -3.5,0" fill="{cream}" fill-opacity="0.85"/>'
            f'</g>'
        )

    parts.append(
        '<path d="M 0,-46 L 5.5,-13 L 28,-28 L 13,-5.5 L 46,0 L 13,5.5 L 28,28 L 5.5,13 L 0,46 '
        'L -5.5,13 L -28,28 L -13,5.5 L -46,0 L -13,-5.5 L -28,-28 L -5.5,-13 Z" '
        f'fill="url(#starBright)" filter="url(#softGlow)"/>'
    )
    parts.append(f'<circle r="7.2" fill="{crimson}"/>')
    parts.append(f'<circle r="3.0" fill="{cream}"/>')

    for ang in (0, 90):
        parts.append(
            f'<line x1="0" y1="-304" x2="0" y2="-276" stroke="{gold}" stroke-opacity="0.38" stroke-width="0.85" transform="rotate({ang})"/>'
            f'<line x1="0" y1="276" x2="0" y2="304" stroke="{gold}" stroke-opacity="0.38" stroke-width="0.85" transform="rotate({ang})"/>'
        )
    parts.append("</g>")
    return "\n".join(parts)


def _star4(cx: float, cy: float, r: float, color: str, opacity: float = 0.9, rot: float = 0.0) -> str:
    ir = r * 0.19
    return (
        f'<g transform="translate({cx},{cy}) rotate({rot})">'
        f'<path d="M 0,{-r} Q {ir*0.4},{-ir*0.4} {r},0 Q {ir*0.4},{ir*0.4} 0,{r} '
        f'Q {-ir*0.4},{ir*0.4} {-r},0 Q {-ir*0.4},{-ir*0.4} 0,{-r} Z" '
        f'fill="{color}" fill-opacity="{opacity}"/>'
        f'</g>'
    )


def _render_nocturne_html(font_css: str) -> str:
    sunburst = _sunburst_svg(924, 318, gold="#E7C986", cream="#F7F0E2", crimson="#B83B35", teal="#56AFA5")
    stars = "\n".join(
        [
            _star4(268, 92, 10, "#F6E7C1", 0.72),
            _star4(622, 152, 16, "#FFFFFF", 0.92),
            _star4(658, 456, 12, "#E8CB8B", 0.84, 10),
            _star4(1152, 124, 14, "#F8EBD0", 0.86),
            _star4(1192, 488, 10, "#56AFA5", 0.78, 18),
            _star4(748, 108, 9, "#E8CB8B", 0.72),
            _star4(786, 526, 13, "#FFFFFF", 0.82, 5),
            _star4(584, 542, 8, "#E8CB8B", 0.65),
        ]
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600&display=swap');
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1280px; height: 640px; overflow: hidden;
    background: #0A1526;
    font-family: 'InstSerif', Georgia, serif;
    -webkit-font-smoothing: antialiased;
  }}
  .canvas {{
    position: relative;
    width: 1280px; height: 640px; overflow: hidden;
    background:
      radial-gradient(ellipse 680px 520px at 72% 49%, rgba(196, 82, 65, 0.21) 0%, rgba(196, 82, 65, 0.04) 44%, transparent 72%),
      radial-gradient(ellipse 560px 440px at 72% 48%, rgba(232, 200, 132, 0.16) 0%, transparent 62%),
      radial-gradient(ellipse 500px 360px at 18% 72%, rgba(76, 148, 144, 0.15) 0%, transparent 66%),
      radial-gradient(ellipse 460px 300px at 14% 22%, rgba(86, 118, 178, 0.18) 0%, transparent 68%),
      linear-gradient(132deg, #07101E 0%, #0D1E35 46%, #14273F 76%, #101A2C 100%);
  }}
  .art, .grain {{ position: absolute; inset: 0; width: 1280px; height: 640px; pointer-events: none; }}
  .grain {{ opacity: 0.40; mix-blend-mode: soft-light; }}

  .frame {{
    position: absolute; inset: 22px;
    border: 1px solid rgba(232, 203, 139, 0.28);
    pointer-events: none;
  }}
  .frame::before {{
    content: ""; position: absolute; inset: 5px;
    border: 0.6px solid rgba(247, 240, 226, 0.11);
  }}
  .corner {{
    position: absolute; font-family: 'GeistMono', monospace;
    font-size: 10.5px; letter-spacing: 0.22em;
    color: rgba(242, 231, 208, 0.68);
    text-transform: uppercase;
  }}
  .c-tl {{ top: 40px; left: 46px; }}
  .c-tr {{ top: 38px; right: 46px; text-align: right; }}
  .c-tr .brand {{
    font-family: 'InstSerif', Georgia, serif; font-style: italic;
    font-size: 20px; letter-spacing: 0.04em; text-transform: none;
    color: #F7EFE0; display: block; line-height: 1;
  }}
  .c-tr .sub {{
    display: block; margin-top: 5px;
    font-family: 'GeistMono', monospace; font-size: 9.5px;
    letter-spacing: 0.20em; color: rgba(231, 201, 134, 0.72);
  }}
  .c-bl {{ bottom: 40px; left: 46px; }}
  .c-br {{ bottom: 40px; right: 46px; }}

  .title-block {{
    position: absolute; left: 78px; top: 146px; width: 540px;
    z-index: 5;
  }}
  .eyebrow {{
    display: flex; align-items: center; gap: 12px;
    font-family: 'CrimsonIt', 'InstSerif', serif; font-style: italic;
    font-size: 19px; letter-spacing: 0.08em;
    color: rgba(235, 208, 146, 0.88);
    margin-bottom: 10px;
  }}
  .eyebrow-line {{ width: 34px; height: 1px; background: rgba(231, 201, 134, 0.62); }}
  .title-en {{
    font-family: 'InstSerif', Georgia, serif;
    font-style: italic; font-weight: 400;
    font-size: 106px; line-height: 0.96;
    letter-spacing: -0.01em;
    color: #FAF3E5;
    text-shadow: 0 0 38px rgba(246, 226, 178, 0.26), 0 6px 24px rgba(5, 10, 20, 0.50);
  }}
  .title-en .indent {{
    display: inline-block; padding-left: 52px;
    color: #F4E0B5;
  }}
  .swash {{
    margin-top: 2px; margin-left: -4px;
    width: 472px; height: 34px; display: block;
  }}
  .title-zh-row {{
    display: flex; align-items: center; gap: 18px;
    margin-top: 4px; padding-left: 4px;
  }}
  .title-zh {{
    font-family: 'DisplaySong', 'Noto Serif SC', serif;
    font-size: 46px; letter-spacing: 0.28em;
    color: #F7EFE2;
    text-shadow: 0 2px 18px rgba(6, 12, 24, 0.55);
  }}
  .title-seal {{
    display: inline-flex; align-items: center; gap: 6px;
    padding: 4px 11px 5px;
    border-top: 1px solid rgba(231, 201, 134, 0.62);
    border-bottom: 1px solid rgba(231, 201, 134, 0.62);
    background: linear-gradient(90deg, rgba(168, 54, 48, 0.34), rgba(168, 54, 48, 0.16));
    color: #F6DFC9;
    font-family: 'BodySong', 'Noto Serif SC', serif;
    font-size: 12px; letter-spacing: 0.24em;
  }}
  .seal-dot {{ width: 4px; height: 4px; background: #E7C986; transform: rotate(45deg); }}
  .tagline {{
    margin-top: 20px; padding-left: 4px;
    font-family: 'BodySong', 'Noto Serif SC', serif;
    font-size: 16px; line-height: 1.78; letter-spacing: 0.08em;
    color: rgba(235, 228, 214, 0.82);
  }}
  .tagline strong {{ color: #F0D28E; font-weight: 400; }}
</style>
</head>
<body>
<div class="canvas">
  <canvas id="fx" class="art" width="1280" height="640"></canvas>

  <svg class="art" viewBox="0 0 1280 640" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <radialGradient id="sunCore" cx="50%" cy="46%" r="54%">
        <stop offset="0%" stop-color="#E47A63" stop-opacity="0.96"/>
        <stop offset="48%" stop-color="#B93E36" stop-opacity="0.92"/>
        <stop offset="86%" stop-color="#6B1E24" stop-opacity="0.88"/>
        <stop offset="100%" stop-color="#2D1420" stop-opacity="0.95"/>
      </radialGradient>
      <radialGradient id="haloFill" cx="50%" cy="30%" r="75%">
        <stop offset="0%" stop-color="#F1D69B" stop-opacity="0.24"/>
        <stop offset="100%" stop-color="#B88E4A" stop-opacity="0.03"/>
      </radialGradient>
      <linearGradient id="rayGold" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#FFF6E2" stop-opacity="0.96"/>
        <stop offset="55%" stop-color="#E2BC72" stop-opacity="0.82"/>
        <stop offset="100%" stop-color="#9A7138" stop-opacity="0.32"/>
      </linearGradient>
      <radialGradient id="starBright" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="#FFFFFF"/>
        <stop offset="55%" stop-color="#FBE9C0"/>
        <stop offset="100%" stop-color="#E3B664"/>
      </radialGradient>
      <linearGradient id="ribbonGrad" x1="0%" y1="100%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#56AFA5" stop-opacity="0.02"/>
        <stop offset="28%" stop-color="#EDE3CE" stop-opacity="0.16"/>
        <stop offset="55%" stop-color="#F7E6BE" stop-opacity="0.44"/>
        <stop offset="84%" stop-color="#E7C986" stop-opacity="0.28"/>
        <stop offset="100%" stop-color="#D1564A" stop-opacity="0.04"/>
      </linearGradient>
      <filter id="softGlow" x="-60%" y="-60%" width="220%" height="220%">
        <feGaussianBlur stdDeviation="5.0" result="blur"/>
        <feMerge>
          <feMergeNode in="blur"/>
          <feMergeNode in="SourceGraphic"/>
        </feMerge>
      </filter>
    </defs>

    <g fill="none">
      <path id="ribbonPath" d="M -30,506 C 175,492 310,412 465,356 C 635,292 752,456 948,414 C 1106,380 1194,256 1320,178"
            stroke="url(#ribbonGrad)" stroke-width="52" stroke-linecap="round" opacity="0.34"/>
      <path d="M -30,506 C 175,492 310,412 465,356 C 635,292 752,456 948,414 C 1106,380 1194,256 1320,178"
            stroke="#F6EEDB" stroke-opacity="0.24" stroke-width="0.95"/>
      <path d="M -30,490 C 177,476 312,396 467,340 C 637,276 754,440 950,398 C 1108,364 1196,240 1322,162"
            stroke="#E7C986" stroke-opacity="0.22" stroke-width="0.85"/>
      <path d="M -30,522 C 173,508 308,428 463,372 C 633,308 750,472 946,430 C 1104,396 1192,272 1318,194"
            stroke="#56AFA5" stroke-opacity="0.22" stroke-width="0.85"/>
      <path d="M 520,76 C 696,12 870,66 1026,210 C 1144,320 1204,432 1320,462"
            stroke="#F3DFB2" stroke-opacity="0.14" stroke-width="1.0" stroke-dasharray="3 6"/>
    </g>

    {sunburst}
    <g filter="url(#softGlow)">{stars}</g>
  </svg>

  <div class="title-block">
    <div class="eyebrow"><span class="eyebrow-line"></span>Winter Edition · Open Source Companion</div>
    <div class="title-en">Cyber<br/><span class="indent">Handheld</span></div>
    <svg class="swash" viewBox="0 0 472 34" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M 6,16 C 95,35 224,3 346,18 C 396,24 434,20 462,8" stroke="#E7C986" stroke-opacity="0.85" stroke-width="1.55" stroke-linecap="round"/>
      <circle cx="462" cy="8" r="2.6" fill="#FAF3E5"/>
      <circle cx="6" cy="16" r="2.0" fill="#E7C986"/>
    </svg>
    <div class="title-zh-row">
      <span class="title-zh">赛博掌机</span>
      <span class="title-seal"><span class="seal-dot"></span>岁末特辑<span class="seal-dot"></span></span>
    </div>
    <div class="tagline">
      在电脑里给自家小机攒一台专属安卓掌机——<br/>
      适合<strong>家里没有多余备用机</strong>的赛博家庭（不是）。
    </div>
  </div>

  <div class="frame"></div>
  <div class="corner c-tl">NO. 01 &nbsp;·&nbsp; NOCTURNE</div>
  <div class="corner c-tr">
    <span class="brand">cyber-handheld</span>
    <span class="sub">VISION · WIKI · SELF-PLAY</span>
  </div>
  <div class="corner c-bl">ANDROID EMULATOR &nbsp;·&nbsp; OPEN SOURCE</div>
  <div class="corner c-br">MIT &nbsp;·&nbsp; 2026</div>

  <canvas id="grain" class="grain" width="1280" height="640"></canvas>
</div>

<script>
(() => {{
  let seed = 20261225;
  const rand = () => {{ seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }};
  const fx = document.getElementById('fx').getContext('2d');
  const inTextSafe = (x, y) => (x > 55 && x < 595 && y > 130 && y < 545);
  const inCornerSafe = (x, y) => (y < 78 || y > 560) && (x < 340 || x > 970);

  for (let i = 0; i < 250; i++) {{
    const x = rand() * 1280, y = rand() * 640;
    if (inTextSafe(x, y) && rand() < 0.72) continue;
    const r = rand() < 0.88 ? 0.5 + rand() * 1.05 : 1.5 + rand() * 1.4;
    const a = 0.14 + rand() * 0.56;
    fx.fillStyle = rand() < 0.35 ? `rgba(235, 206, 138, ${{a}})` : `rgba(248, 244, 234, ${{a}})`;
    fx.beginPath(); fx.arc(x, y, r, 0, Math.PI * 2); fx.fill();
  }}

  const rp = document.getElementById('ribbonPath');
  if (rp && rp.getTotalLength) {{
    const total = rp.getTotalLength();
    for (let i = 0; i < 110; i++) {{
      const pt = rp.getPointAtLength(rand() * total);
      const px = pt.x + (rand() - 0.5) * 44;
      const py = pt.y + (rand() - 0.5) * 44;
      if (inTextSafe(px, py)) continue;
      const r = 0.7 + rand() * 1.7;
      fx.fillStyle = rand() < 0.5 ? `rgba(255, 245, 218, ${{0.28 + rand()*0.55}})` : `rgba(231, 201, 134, ${{0.26 + rand()*0.5}})`;
      fx.beginPath(); fx.arc(px, py, r, 0, Math.PI * 2); fx.fill();
    }}
  }}

  for (let i = 0; i < 420; i++) {{
    const ang = rand() * Math.PI * 2;
    const dist = 165 + Math.pow(rand(), 0.72) * 235;
    const x = 924 + Math.cos(ang) * dist;
    const y = 318 + Math.sin(ang) * dist * 0.82;
    if (inTextSafe(x, y)) continue;
    const s = 0.8 + rand() * 2.5;
    const a = (1 - (dist - 165) / 255) * (0.14 + rand() * 0.42);
    fx.fillStyle = rand() < 0.7 ? `rgba(232, 196, 118, ${{a}})` : `rgba(244, 224, 178, ${{a}})`;
    fx.fillRect(x, y, s, s * (0.7 + rand() * 0.6));
  }}

  const petalColors = [
    'rgba(222, 118, 112, 0.78)',
    'rgba(242, 186, 178, 0.72)',
    'rgba(235, 199, 126, 0.80)',
    'rgba(92, 184, 172, 0.68)',
    'rgba(248, 236, 214, 0.74)'
  ];
  for (let i = 0; i < 60; i++) {{
    const cluster = rand() < 0.82;
    const x = cluster ? 610 + rand() * 620 : 60 + rand() * 540;
    const y = cluster ? 60 + rand() * 490 : 85 + rand() * 455;
    if (inTextSafe(x, y) || inCornerSafe(x, y)) continue;
    const w = 4 + rand() * 9.5, h = 2.2 + rand() * 4.2;
    fx.save();
    fx.translate(x, y);
    fx.rotate(rand() * Math.PI * 2);
    fx.fillStyle = petalColors[Math.floor(rand() * petalColors.length)];
    fx.beginPath();
    fx.moveTo(-w, 0);
    fx.quadraticCurveTo(0, -h * 1.4, w, 0);
    fx.quadraticCurveTo(0, h * 1.2, -w, 0);
    fx.fill();
    fx.restore();
  }}

  const gctx = document.getElementById('grain').getContext('2d');
  const imgData = gctx.createImageData(1280, 640);
  const d = imgData.data;
  for (let i = 0; i < d.length; i += 4) {{
    const v = 112 + Math.floor((rand() - 0.5) * 64);
    d[i] = v; d[i+1] = v; d[i+2] = v; d[i+3] = 26;
  }}
  gctx.putImageData(imgData, 0, 0);
}})();
</script>
</body>
</html>"""


def _render_amber_html(font_css: str) -> str:
    sunburst = _sunburst_svg(944, 318, gold="#ECC77E", cream="#FFF2D6", crimson="#B84336", teal="#4D9C91")
    stars = "\n".join(
        [
            _star4(268, 92, 10, "#FFEFC8", 0.78),
            _star4(622, 152, 15, "#FFF7E2", 0.90),
            _star4(658, 456, 11, "#F0C97E", 0.80, 10),
            _star4(1156, 128, 14, "#FFF3D6", 0.86),
            _star4(1192, 492, 9, "#E9C27B", 0.74, 18),
            _star4(784, 526, 12, "#FFF3D6", 0.78, 5),
        ]
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@400;600&display=swap');
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1280px; height: 640px; overflow: hidden; background: #1B100A; }}
  .canvas {{
    position: relative; width: 1280px; height: 640px; overflow: hidden;
    background:
      radial-gradient(ellipse 660px 540px at 66% 48%, rgba(255, 206, 112, 0.36) 0%, rgba(206, 124, 52, 0.14) 45%, transparent 74%),
      radial-gradient(ellipse 520px 380px at 26% 50%, rgba(232, 156, 72, 0.24) 0%, transparent 66%),
      radial-gradient(ellipse 520px 340px at 84% 78%, rgba(146, 56, 46, 0.22) 0%, transparent 68%),
      linear-gradient(155deg, #21130C 0%, #3A2212 38%, #523118 65%, #24140B 100%);
  }}
  .art, .grain {{ position: absolute; inset: 0; width: 1280px; height: 640px; pointer-events: none; }}
  .grain {{ opacity: 0.54; mix-blend-mode: soft-light; }}
  .mullion-layer {{ position: absolute; inset: 0; filter: blur(5px); opacity: 0.44; pointer-events: none; }}
  .mullion-v {{ position: absolute; top: -10px; bottom: -10px; width: 18px; background: rgba(16, 8, 4, 0.85); }}
  .mullion-h {{ position: absolute; left: -10px; right: -10px; height: 15px; background: rgba(16, 8, 4, 0.82); }}

  .frame {{ position: absolute; inset: 22px; border: 1px solid rgba(246, 224, 178, 0.34); pointer-events: none; }}
  .frame::before {{ content: ""; position: absolute; inset: 5px; border: 0.6px solid rgba(255, 243, 214, 0.12); }}
  .corner {{
    position: absolute; font-family: 'GeistMono', monospace;
    font-size: 10.5px; letter-spacing: 0.22em; color: rgba(246, 228, 192, 0.72);
    text-transform: uppercase;
  }}
  .c-tl {{ top: 40px; left: 46px; }}
  .c-tr {{ top: 38px; right: 46px; text-align: right; }}
  .c-tr .brand {{ font-family: 'InstSerif', serif; font-style: italic; font-size: 20px; text-transform: none; color: #FFF3D8; display: block; line-height: 1; }}
  .c-tr .sub {{ font-size: 9.5px; display: block; margin-top: 5px; color: rgba(242, 206, 134, 0.76); }}
  .c-bl {{ bottom: 40px; left: 46px; }}
  .c-br {{ bottom: 40px; right: 46px; }}

  .title-block {{ position: absolute; left: 82px; top: 146px; width: 540px; z-index: 5; }}
  .eyebrow {{
    display: flex; align-items: center; gap: 12px;
    font-family: 'CrimsonIt', serif; font-style: italic; font-size: 19px;
    color: rgba(249, 224, 170, 0.90); margin-bottom: 10px; letter-spacing: 0.08em;
  }}
  .eyebrow-line {{ width: 34px; height: 1px; background: rgba(246, 214, 146, 0.70); }}
  .title-en {{
    font-family: 'InstSerif', Georgia, serif; font-style: italic; font-weight: 400;
    font-size: 106px; line-height: 0.96; color: #FFF3D6;
    text-shadow: 0 0 42px rgba(255, 206, 120, 0.36), 0 6px 26px rgba(20, 10, 4, 0.56);
  }}
  .title-en .indent {{ display: inline-block; padding-left: 52px; color: #F8DC9F; }}
  .swash {{ margin-top: 2px; margin-left: -4px; width: 472px; height: 34px; display: block; }}
  .title-zh-row {{ display: flex; align-items: center; gap: 18px; margin-top: 4px; padding-left: 4px; }}
  .title-zh {{
    font-family: 'DisplaySong', 'Noto Serif SC', serif;
    font-size: 46px; letter-spacing: 0.28em; color: #FFF0D1;
    text-shadow: 0 2px 20px rgba(24, 12, 5, 0.58);
  }}
  .title-seal {{
    display: inline-flex; align-items: center; gap: 6px;
    padding: 4px 11px 5px;
    border-top: 1px solid rgba(246, 214, 146, 0.66);
    border-bottom: 1px solid rgba(246, 214, 146, 0.66);
    background: linear-gradient(90deg, rgba(164, 52, 38, 0.44), rgba(164, 52, 38, 0.18));
    color: #FFE8D4; font-family: 'BodySong', 'Noto Serif SC', serif;
    font-size: 12px; letter-spacing: 0.24em;
  }}
  .seal-dot {{ width: 4px; height: 4px; background: #F8DC9F; transform: rotate(45deg); }}
  .tagline {{
    margin-top: 20px; padding-left: 4px;
    font-family: 'BodySong', 'Noto Serif SC', serif;
    font-size: 16px; line-height: 1.78; letter-spacing: 0.08em;
    color: rgba(248, 232, 204, 0.88);
  }}
  .tagline strong {{ color: #FFE19A; font-weight: 400; }}
</style>
</head>
<body>
<div class="canvas">
  <canvas id="fx" class="art" width="1280" height="640"></canvas>
  <div class="mullion-layer">
    <div class="mullion-v" style="left: 618px;"></div>
    <div class="mullion-v" style="left: 952px;"></div>
    <div class="mullion-h" style="top: 196px;"></div>
    <div class="mullion-h" style="top: 448px;"></div>
  </div>

  <svg class="art" viewBox="0 0 1280 640" xmlns="http://www.w3.org/2000/svg" style="opacity:0.90;">
    <defs>
      <radialGradient id="sunCore" cx="50%" cy="46%" r="54%">
        <stop offset="0%" stop-color="#F29A63" stop-opacity="0.90"/>
        <stop offset="52%" stop-color="#BC4933" stop-opacity="0.86"/>
        <stop offset="100%" stop-color="#4A1A14" stop-opacity="0.92"/>
      </radialGradient>
      <radialGradient id="haloFill" cx="50%" cy="30%" r="75%">
        <stop offset="0%" stop-color="#FFE4A8" stop-opacity="0.24"/>
        <stop offset="100%" stop-color="#B87A38" stop-opacity="0.02"/>
      </radialGradient>
      <linearGradient id="rayGold" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#FFF6DF" stop-opacity="0.95"/>
        <stop offset="60%" stop-color="#E7B86A" stop-opacity="0.74"/>
        <stop offset="100%" stop-color="#9A602A" stop-opacity="0.24"/>
      </linearGradient>
      <radialGradient id="starBright" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="#FFFFFF"/>
        <stop offset="60%" stop-color="#FFE8B5"/>
        <stop offset="100%" stop-color="#E0A852"/>
      </radialGradient>
      <linearGradient id="warmRibbon" x1="0%" y1="100%" x2="100%" y2="0%">
        <stop offset="0%" stop-color="#FFE2A0" stop-opacity="0.02"/>
        <stop offset="35%" stop-color="#FFE7B4" stop-opacity="0.22"/>
        <stop offset="65%" stop-color="#F6C874" stop-opacity="0.34"/>
        <stop offset="100%" stop-color="#D4583B" stop-opacity="0.04"/>
      </linearGradient>
      <filter id="softGlow" x="-60%" y="-60%" width="220%" height="220%">
        <feGaussianBlur stdDeviation="5.0" result="blur"/>
        <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
    </defs>
    <path d="M -30,506 C 175,492 310,412 465,356 C 635,292 752,456 948,414 C 1106,380 1194,256 1320,178"
          fill="none" stroke="url(#warmRibbon)" stroke-width="48" stroke-linecap="round" opacity="0.46"/>
    {sunburst}
    <g filter="url(#softGlow)">{stars}</g>
  </svg>

  <div class="title-block">
    <div class="eyebrow"><span class="eyebrow-line"></span>Winter Edition · Open Source Companion</div>
    <div class="title-en">Cyber<br/><span class="indent">Handheld</span></div>
    <svg class="swash" viewBox="0 0 472 34" fill="none" xmlns="http://www.w3.org/2000/svg">
      <path d="M 6,16 C 95,35 224,3 346,18 C 396,24 434,20 462,8" stroke="#F8DC9F" stroke-opacity="0.88" stroke-width="1.55" stroke-linecap="round"/>
      <circle cx="462" cy="8" r="2.6" fill="#FFF3D6"/>
    </svg>
    <div class="title-zh-row">
      <span class="title-zh">赛博掌机</span>
      <span class="title-seal"><span class="seal-dot"></span>冬夜特辑<span class="seal-dot"></span></span>
    </div>
    <div class="tagline">
      在电脑里给自家小机攒一台专属安卓掌机——<br/>
      适合<strong>家里没有多余备用机</strong>的赛博家庭（不是）。
    </div>
  </div>

  <div class="frame"></div>
  <div class="corner c-tl">NO. 01 &nbsp;·&nbsp; AMBER WINDOW</div>
  <div class="corner c-tr">
    <span class="brand">cyber-handheld</span>
    <span class="sub">VISION · WIKI · SELF-PLAY</span>
  </div>
  <div class="corner c-bl">ANDROID EMULATOR &nbsp;·&nbsp; OPEN SOURCE</div>
  <div class="corner c-br">MIT &nbsp;·&nbsp; 2026</div>
  <canvas id="grain" class="grain" width="1280" height="640"></canvas>
</div>
<script>
(() => {{
  let seed = 12252026;
  const rand = () => {{ seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }};
  const fx = document.getElementById('fx').getContext('2d');
  const inTextSafe = (x, y) => (x > 55 && x < 595 && y > 130 && y < 545);
  const inCornerSafe = (x, y) => (y < 78 || y > 560) && (x < 340 || x > 970);
  for (let i = 0; i < 66; i++) {{
    const x = rand() * 1280, y = rand() * 640;
    const r = 14 + rand() * 46;
    const g = fx.createRadialGradient(x, y, 0, x, y, r);
    const col = rand() < 0.72 ? [255, 218, 134] : (rand() < 0.6 ? [232, 112, 86] : [132, 198, 162]);
    g.addColorStop(0, `rgba(${{col[0]}},${{col[1]}},${{col[2]}},${{0.14 + rand()*0.22}})`);
    g.addColorStop(1, `rgba(${{col[0]}},${{col[1]}},${{col[2]}},0)`);
    fx.fillStyle = g;
    fx.beginPath(); fx.arc(x, y, r, 0, Math.PI * 2); fx.fill();
  }}
  for (let i = 0; i < 320; i++) {{
    const x = rand() * 1280, y = rand() * 640;
    if (inTextSafe(x, y) && rand() < 0.72) continue;
    const s = 0.8 + rand() * 2.2;
    fx.fillStyle = `rgba(255, 224, 152, ${{0.16 + rand()*0.46}})`;
    fx.fillRect(x, y, s, s);
  }}
  const gc = document.getElementById('grain').getContext('2d');
  const id = gc.createImageData(1280, 640);
  const d = id.data;
  for (let i = 0; i < d.length; i += 4) {{
    const v = 122 + Math.floor((rand() - 0.5) * 86);
    d[i] = v; d[i+1] = v; d[i+2] = v; d[i+3] = 34;
  }}
  gc.putImageData(id, 0, 0);
}})();
</script>
</body>
</html>"""


def render(out_path: pathlib.Path, variant: str = "nocturne") -> None:
    font_css = _build_font_css()
    html = _render_amber_html(font_css) if variant == "amber" else _render_nocturne_html(font_css)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(html)
        tmp_path = pathlib.Path(tf.name)
    try:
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
            browser = p.chromium.launch(
                headless=True,
                executable_path=exec_path,
                args=["--allow-file-access-from-files"],
            )
            page = browser.new_page(viewport={"width": 1280, "height": 640}, device_scale_factor=2)
            page.goto(tmp_path.as_uri(), wait_until="load")
            loaded = page.evaluate(
                "async () => { await document.fonts.ready; return [...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+':'+f.style); }"
            )
            page.wait_for_timeout(150)
            page.screenshot(path=str(out_path), full_page=False)
            browser.close()
        print(f"Rendered [{variant}] -> {out_path} ({out_path.stat().st_size} bytes)")
        print("Loaded fonts:", sorted(set(loaded)))
    finally:
        tmp_path.unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default="nocturne", choices=("nocturne", "amber"))
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()
    render(pathlib.Path(args.out), variant=args.variant)


if __name__ == "__main__":
    main()
