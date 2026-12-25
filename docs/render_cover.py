"""Render horizontal 2:1 asymmetric editorial spread GitHub cover (1280x640 @ 2x).

Pure code: handcrafted SVG + Canvas patina + Playwright screenshot.
Strictly zero AI image generation. Zero hardcoded user paths.
Default output: docs/assets/cover-github.png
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
    if path.stat().st_size <= 650_000:
        b64 = base64.b64encode(path.read_bytes()).decode("ascii")
        src = f"url('data:{mime};base64,{b64}') format('{fmt}')"
    else:
        src = f"url('{path.resolve().as_uri()}') format('{fmt}')"
    return (
        f"@font-face {{ font-family: '{family}'; src: {src}; "
        f"font-style: {style}; font-weight: {weight}; font-display: block; }}"
    )


def _build_font_css() -> str:
    home = pathlib.Path.home()
    local_app = pathlib.Path(os.environ.get("LOCALAPPDATA", ""))
    win_fonts = pathlib.Path(r"C:\Windows\Fonts")
    canvas_fonts = home / ".agents" / "skills" / "canvas-design" / "canvas-fonts"
    user_fonts = local_app / "Microsoft" / "Windows" / "Fonts"

    inst_reg = _find_font(canvas_fonts / "InstrumentSerif-Regular.ttf")
    inst_it = _find_font(canvas_fonts / "InstrumentSerif-Italic.ttf")
    italiana = _find_font(canvas_fonts / "Italiana-Regular.ttf")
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
        _font_face_data("InstSerif", inst_reg, style="normal", weight="400"),
        _font_face_data("InstSerif", inst_it, style="italic", weight="400"),
        _font_face_data("Italiana", italiana, style="normal", weight="400"),
        _font_face_data("GeistMono", geist_mono, style="normal", weight="400"),
        _font_face_data("DisplaySong", cjk_display, style="normal", weight="400"),
        _font_face_data("BodySong", cjk_body, style="normal", weight="400"),
    ]
    return "\n".join(b for b in blocks if b)


def _star4(cx: float, cy: float, r: float, color: str = "#DFC48D", op: float = 0.90) -> str:
    ir = r * 0.20
    return (
        f'<path d="M {cx:.1f},{cy - r:.1f} Q {cx + ir:.1f},{cy - ir:.1f} {cx + r:.1f},{cy:.1f} '
        f'Q {cx + ir:.1f},{cy + ir:.1f} {cx:.1f},{cy + r:.1f} Q {cx - ir:.1f},{cy + ir:.1f} '
        f'{cx - r:.1f},{cy:.1f} Q {cx - ir:.1f},{cy - ir:.1f} {cx:.1f},{cy - r:.1f} Z" '
        f'fill="{color}" fill-opacity="{op:.2f}"/>'
    )


def _compass_rays(cx: float, cy: float, r_in: float, r_out_maj: float, r_out_min: float) -> str:
    parts = []
    for i in range(16):
        ang = math.radians(i * 22.5)
        r_out = r_out_maj if i % 4 == 0 else (r_out_min if i % 2 == 0 else r_out_min * 0.65)
        x1, y1 = cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in
        x2, y2 = cx + math.cos(ang) * r_out, cy + math.sin(ang) * r_out
        sw = 0.95 if i % 4 == 0 else 0.55
        op = 0.54 if i % 4 == 0 else 0.28
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#DFC48D" stroke-opacity="{op}" stroke-width="{sw}"/>')
    return "\n".join(parts)


def _mosaic_frieze(x: float, y: float, w: float, h: float, cols: int, rows: int) -> str:
    """Clean Bauhaus/Art-Deco inlaid stone mosaic frieze bounded inside the art plate."""
    palette = ["#F2EAD9", "#D7BA83", "#4D6485", "#33455F", "#7E3136", "#1D2433", "#A4844C"]
    cw = w / cols
    ch = h / rows
    parts = []
    for r in range(rows):
        for c in range(cols):
            x0, y0 = x + c * cw, y + r * ch
            x1, y1 = x0 + cw, y0 + ch
            k = (r * 3 + c * 5) % 4
            p1 = palette[(r * 7 + c * 11) % len(palette)]
            p2 = palette[(r * 5 + c * 13 + 3) % len(palette)]
            if k == 0:
                parts.append(f'<polygon points="{x0:.1f},{y0:.1f} {x1:.1f},{y0:.1f} {x0:.1f},{y1:.1f}" fill="{p1}"/>')
                parts.append(f'<polygon points="{x1:.1f},{y0:.1f} {x1:.1f},{y1:.1f} {x0:.1f},{y1:.1f}" fill="{p2}"/>')
            elif k == 1:
                parts.append(f'<polygon points="{x0:.1f},{y0:.1f} {x1:.1f},{y0:.1f} {x1:.1f},{y1:.1f}" fill="{p1}"/>')
                parts.append(f'<polygon points="{x0:.1f},{y0:.1f} {x1:.1f},{y1:.1f} {x0:.1f},{y1:.1f}" fill="{p2}"/>')
            elif k == 2:
                parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="{p1}"/>')
                parts.append(f'<circle cx="{(x0 + x1)/2:.1f}" cy="{(y0 + y1)/2:.1f}" r="{min(cw, ch)*0.34:.1f}" fill="{p2}"/>')
            else:
                parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="{p2}"/>')
                parts.append(f'<polygon points="{(x0+x1)/2:.1f},{y0+3:.1f} {x1-3:.1f},{(y0+y1)/2:.1f} {(x0+x1)/2:.1f},{y1-3:.1f} {x0+3:.1f},{(y0+y1)/2:.1f}" fill="{p1}"/>')
            # Thin mortar hairline
            parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="none" stroke="#141925" stroke-width="0.8" stroke-opacity="0.55"/>')
    return "\n".join(parts)


def _render_html(font_css: str) -> str:
    # Right art-book plate geometry
    px, py, pw, ph = 744, 62, 474, 512
    frieze_h = 108
    frieze_y = py + ph - frieze_h  # 466
    arch_cx = px + pw / 2  # 981
    arch_rx = 180
    arch_top_y = py + 236  # springline y=298 -> apex at y=118

    mosaic = _mosaic_frieze(px, frieze_y, pw, frieze_h, cols=8, rows=2)
    rays = _compass_rays(arch_cx, 232, 30, 148, 96)

    # Outer frame corner ticks
    ticks = []
    for (tx, ty, sx, sy) in ((20, 20, 1, 1), (1260, 20, -1, 1), (20, 620, 1, -1), (1260, 620, -1, -1)):
        ticks.append(
            f'<path d="M {tx},{ty + sy * 16} V {ty} H {tx + sx * 16}" fill="none" stroke="#DFC48D" stroke-width="1.35" stroke-opacity="0.72"/>'
        )
    ticks_svg = "\n".join(ticks)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1280px; height: 640px; overflow: hidden;
    background: #121621;
    color: #F6EFE3;
    -webkit-font-smoothing: antialiased;
  }}
  .canvas {{
    position: relative;
    width: 1280px; height: 640px; overflow: hidden;
    background:
      radial-gradient(ellipse 680px 540px at 26% 42%, rgba(77, 100, 133, 0.24) 0%, rgba(25, 32, 48, 0.08) 54%, transparent 80%),
      radial-gradient(ellipse 520px 420px at 78% 36%, rgba(190, 158, 98, 0.14) 0%, transparent 66%),
      radial-gradient(ellipse 460px 320px at 56% 90%, rgba(126, 49, 54, 0.12) 0%, transparent 72%),
      linear-gradient(128deg, #10141F 0%, #151B29 48%, #192030 78%, #12151E 100%);
  }}
  .layer {{ position: absolute; inset: 0; width: 1280px; height: 640px; pointer-events: none; }}
  .patina {{ opacity: 0.36; mix-blend-mode: overlay; }}
  .fibers {{ opacity: 0.42; mix-blend-mode: screen; }}
  .grain {{ opacity: 0.48; mix-blend-mode: soft-light; }}
  .vignette {{
    background: radial-gradient(ellipse 84% 84% at 50% 48%, transparent 56%, rgba(6, 8, 14, 0.48) 100%);
  }}

  /* Left open-canvas editorial typography */
  .editorial-left {{
    position: absolute;
    left: 82px; top: 96px; width: 610px;
    z-index: 6;
  }}
  .eyebrow {{
    display: flex; align-items: center; gap: 14px;
    font-family: 'GeistMono', monospace;
    font-size: 10px; letter-spacing: 0.26em;
    color: #D8BC82;
    text-transform: uppercase;
    margin-bottom: 18px;
  }}
  .eyebrow-rule {{
    width: 42px; height: 1px;
    background: linear-gradient(90deg, rgba(223, 196, 141, 0.35), rgba(223, 196, 141, 0.92));
  }}
  .title-en {{
    position: relative;
    font-family: 'InstSerif', Georgia, serif;
    font-weight: 400;
    color: #F7F0E4;
    line-height: 0.90;
    letter-spacing: -0.02em;
    text-shadow: 0 4px 24px rgba(6, 9, 16, 0.48);
  }}
  .title-en .line-a {{
    display: block;
    font-style: normal;
    font-size: 132px;
  }}
  .title-en .line-b {{
    display: block;
    font-style: italic;
    font-size: 136px;
    color: #F0E1C4;
    padding-left: 52px;
    letter-spacing: -0.014em;
    margin-top: -6px;
  }}
  .title-star {{
    position: absolute;
    left: 268px; top: 14px;
    width: 34px; height: 28px;
  }}
  .companion-bar {{
    margin-top: 10px;
    padding-left: 52px;
    width: 506px;
    display: flex; align-items: center; gap: 14px;
  }}
  .companion-rule {{
    flex: 1; height: 1px;
    background: linear-gradient(90deg, rgba(223, 196, 141, 0.16), rgba(223, 196, 141, 0.88));
  }}
  .companion-word {{
    font-family: 'Italiana', Georgia, serif;
    font-size: 13px;
    letter-spacing: 0.36em;
    padding-left: 0.36em;
    color: #DFC48D;
    text-transform: uppercase;
  }}
  .title-zh-row {{
    margin-top: 30px;
    display: flex; align-items: center; gap: 16px;
  }}
  .title-zh {{
    font-family: 'DisplaySong', 'Adobe Song Std', serif;
    font-size: 38px;
    letter-spacing: 0.24em;
    color: #F6EFE3;
    line-height: 1;
  }}
  .wax-seal {{
    display: inline-flex; align-items: center; justify-content: center;
    width: 24px; height: 24px;
    background: #68282E;
    border: 1px solid #C9A96E;
    color: #F6EFE3;
    font-family: 'DisplaySong', serif;
    font-size: 12.5px;
    line-height: 1;
    transform: translateY(-1px);
    box-shadow: inset 0 0 0 1px rgba(246, 239, 227, 0.18);
  }}
  .zh-dash {{
    width: 34px; height: 0.9px;
    background: rgba(223, 196, 141, 0.56);
    transform: translateY(-1px);
  }}
  .tagline {{
    margin-top: 20px;
    font-family: 'BodySong', 'Adobe Song Std', serif;
    font-size: 15px;
    line-height: 1.82;
    letter-spacing: 0.06em;
    color: rgba(244, 236, 222, 0.80);
  }}
  .tagline em {{
    font-style: normal;
    color: #E6CB94;
    border-bottom: 0.8px solid rgba(223, 196, 141, 0.42);
    padding-bottom: 1px;
  }}

  /* Right plate inner header */
  .plate-header {{
    position: absolute;
    left: {px + 18}px; top: {py + 15}px; width: {pw - 36}px;
    display: flex; align-items: center; justify-content: space-between;
    z-index: 7;
    font-family: 'GeistMono', monospace;
    font-size: 8.5px;
    letter-spacing: 0.22em;
  }}
  .plate-header .pl {{ color: rgba(223, 196, 141, 0.84); }}
  .plate-header .pr {{ color: rgba(244, 236, 222, 0.56); letter-spacing: 0.20em; }}

  /* Bottom editorial colophon */
  .colophon {{
    position: absolute;
    left: 44px; right: 44px; bottom: 30px;
    display: flex; align-items: center; justify-content: space-between;
    z-index: 7;
    font-family: 'GeistMono', monospace;
    font-size: 9.2px;
    letter-spacing: 0.20em;
    text-transform: uppercase;
  }}
  .colophon .c-l {{ color: rgba(223, 196, 141, 0.78); }}
  .colophon .c-r {{ color: rgba(244, 236, 222, 0.68); }}
</style>
</head>
<body>
<div class="canvas">
  <svg class="layer" viewBox="0 0 1280 640" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="frescoSky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#3A4E6C"/>
        <stop offset="48%" stop-color="#4B6282"/>
        <stop offset="78%" stop-color="#727D8B"/>
        <stop offset="100%" stop-color="#D7C3A1"/>
      </linearGradient>
      <linearGradient id="plateBg" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#192131"/>
        <stop offset="100%" stop-color="#131722"/>
      </linearGradient>
      <linearGradient id="moonFoil" x1="0.1" y1="0" x2="0.9" y2="1">
        <stop offset="0%" stop-color="#F2DFB4"/>
        <stop offset="56%" stop-color="#CEAF72"/>
        <stop offset="100%" stop-color="#8C6E3B"/>
      </linearGradient>
      <linearGradient id="handheldScreen" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#1B2335"/>
        <stop offset="100%" stop-color="#111622"/>
      </linearGradient>
      <clipPath id="plateClip">
        <rect x="{px}" y="{py}" width="{pw}" height="{ph}"/>
      </clipPath>
      <clipPath id="romanArchClip">
        <path d="M {arch_cx - arch_rx},{frieze_y} V {arch_top_y} A {arch_rx},{arch_rx} 0 0 1 {arch_cx + arch_rx},{arch_top_y} V {frieze_y} Z"/>
      </clipPath>
      <mask id="crescentMask">
        <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="white"/>
        <circle cx="{arch_cx + 16}" cy="212" r="50" fill="black"/>
      </mask>
    </defs>

    <!-- Subtle editorial gridlines on left canvas -->
    <line x1="704" y1="62" x2="704" y2="574" stroke="#DFC48D" stroke-opacity="0.14" stroke-width="0.8"/>
    <line x1="44" y1="596" x2="1236" y2="596" stroke="#DFC48D" stroke-opacity="0.16" stroke-width="0.7"/>

    <!-- Outer museum frame & registration corner ticks -->
    <rect x="20" y="20" width="1240" height="600" fill="none" stroke="#DFC48D" stroke-opacity="0.28" stroke-width="0.9"/>
    <rect x="26" y="26" width="1228" height="588" fill="none" stroke="#F6EFE3" stroke-opacity="0.09" stroke-width="0.6"/>
    {ticks_svg}

    <!-- ==================== RIGHT FRAMED ART-BOOK PLATE ==================== -->
    <!-- Soft shadow behind art plate -->
    <rect x="{px + 8}" y="{py + 10}" width="{pw}" height="{ph}" fill="#07090F" fill-opacity="0.52"/>
    <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="url(#plateBg)"/>

    <g clip-path="url(#plateClip)">
      <!-- Subtle vertical atmospheric bands behind arch -->
      <rect x="{px}" y="{py}" width="110" height="{ph - frieze_h}" fill="#212B3F" fill-opacity="0.45"/>
      <rect x="{px + pw - 110}" y="{py}" width="110" height="{ph - frieze_h}" fill="#2B1F27" fill-opacity="0.34"/>

      <!-- Semicircular Roman Arch Fresco Window -->
      <path d="M {arch_cx - arch_rx},{frieze_y} V {arch_top_y} A {arch_rx},{arch_rx} 0 0 1 {arch_cx + arch_rx},{arch_top_y} V {frieze_y} Z"
            fill="url(#frescoSky)"/>

      <g clip-path="url(#romanArchClip)">
        <!-- Subtle architectural horizon sun-mist -->
        <ellipse cx="{arch_cx}" cy="{frieze_y - 12}" rx="190" ry="72" fill="#F2E6CE" fill-opacity="0.28"/>

        <!-- Fine engraved celestial astrolabe orbital rings -->
        <circle cx="{arch_cx}" cy="232" r="142" fill="none" stroke="#F6EFE3" stroke-opacity="0.20" stroke-width="0.75"/>
        <circle cx="{arch_cx}" cy="232" r="112" fill="none" stroke="#DFC48D" stroke-opacity="0.34" stroke-width="0.9" stroke-dasharray="3 5"/>
        <circle cx="{arch_cx}" cy="232" r="78" fill="none" stroke="#DFC48D" stroke-opacity="0.42" stroke-width="0.8"/>
        <ellipse cx="{arch_cx}" cy="232" rx="152" ry="52" transform="rotate(-18 {arch_cx} 232)" fill="none" stroke="#F6EFE3" stroke-opacity="0.24" stroke-width="0.75"/>
        {rays}

        <!-- True transparent-cutout matte champagne-gold crescent moon (zero flat cutout patch) -->
        <circle cx="{arch_cx + 36}" cy="222" r="56" fill="url(#moonFoil)" mask="url(#crescentMask)"/>

        <!-- Crisp compass star inside astrolabe -->
        {_star4(arch_cx - 34, 214, 16, "#F7F0E4", 0.94)}
        {_star4(arch_cx + 84, 186, 8, "#F2DFB4", 0.86)}
        {_star4(arch_cx - 102, 266, 7, "#F7F0E4", 0.72)}

        <!-- Minimalist Art-Deco geometric handheld-window motif (lower-center arch) -->
        <g transform="translate({arch_cx}, 372)">
          <!-- Stepped ivory stone pedestal anchoring motif to frieze -->
          <rect x="-126" y="74" width="252" height="22" fill="#E8DBC6"/>
          <rect x="-126" y="92" width="252" height="4" fill="#181F2D" fill-opacity="0.22"/>
          <rect x="-112" y="60" width="224" height="14" fill="#F4ECE0"/>
          <rect x="-112" y="60" width="224" height="2" fill="#BE9E62" fill-opacity="0.65"/>

          <!-- Outer handheld geometric frame -->
          <rect x="-94" y="-56" width="188" height="116" rx="12" fill="#F5EEE2" stroke="#1E2534" stroke-width="1.4"/>
          <rect x="-86" y="-48" width="172" height="100" rx="7" fill="none" stroke="#BE9E62" stroke-width="1.1"/>
          <!-- Inner slate screen -->
          <rect x="-56" y="-38" width="112" height="80" rx="3" fill="url(#handheldScreen)"/>
          <rect x="-51" y="-33" width="102" height="70" rx="2" fill="none" stroke="#DFC48D" stroke-opacity="0.46" stroke-width="0.75"/>
          <!-- Fine golden-ratio calibration crosshairs inside screen -->
          <line x1="-51" y1="2" x2="51" y2="2" stroke="#DFC48D" stroke-opacity="0.24" stroke-width="0.6"/>
          <line x1="0" y1="-33" x2="0" y2="37" stroke="#DFC48D" stroke-opacity="0.24" stroke-width="0.6"/>
          <circle cx="0" cy="2" r="20" fill="none" stroke="#DFC48D" stroke-opacity="0.48" stroke-width="0.85"/>
          {_star4(0, 2, 13, "#F6EFE3", 0.92)}
          <circle cx="0" cy="2" r="2.6" fill="#7E3136"/>
          <!-- Left minimalist D-pad -->
          <path d="M -79,2 H -63 M -71,-6 V 10" stroke="#2D384D" stroke-width="4.2" stroke-linecap="square"/>
          <path d="M -79,2 H -63 M -71,-6 V 10" stroke="#BE9E62" stroke-width="1.0" stroke-linecap="square"/>
          <!-- Right minimalist tactile diamonds -->
          <polygon points="71,-10 76,-5 71,0 66,-5" fill="#7E3136"/>
          <polygon points="71,6 76,11 71,16 66,11" fill="#3A4E6C"/>
          <circle cx="64" cy="3" r="2.2" fill="#BE9E62"/>
          <circle cx="78" cy="3" r="2.2" fill="#BE9E62"/>
        </g>
      </g>

      <!-- Double brass molding framing Roman arch -->
      <path d="M {arch_cx - arch_rx},{frieze_y} V {arch_top_y} A {arch_rx},{arch_rx} 0 0 1 {arch_cx + arch_rx},{arch_top_y} V {frieze_y}"
            fill="none" stroke="#DFC48D" stroke-width="1.5" stroke-opacity="0.82"/>
      <path d="M {arch_cx - arch_rx - 8},{frieze_y} V {arch_top_y} A {arch_rx + 8},{arch_rx + 8} 0 0 1 {arch_cx + arch_rx + 8},{arch_top_y} V {frieze_y}"
            fill="none" stroke="#F6EFE3" stroke-width="0.6" stroke-opacity="0.26"/>

      <!-- Delicate side vertical hairline ticks inside plate -->
      <line x1="{px + 22}" y1="{py + 44}" x2="{px + 22}" y2="{frieze_y - 24}" stroke="#DFC48D" stroke-opacity="0.20" stroke-width="0.7"/>
      <line x1="{px + pw - 22}" y1="{py + 44}" x2="{px + pw - 22}" y2="{frieze_y - 24}" stroke="#DFC48D" stroke-opacity="0.20" stroke-width="0.7"/>

      <!-- Bottom inlaid stone mosaic frieze inside plate -->
      <line x1="{px}" y1="{frieze_y}" x2="{px + pw}" y2="{frieze_y}" stroke="#DFC48D" stroke-width="1.4"/>
      {mosaic}
    </g>

    <!-- Double thin antique-gold plate border -->
    <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="none" stroke="#DFC48D" stroke-opacity="0.76" stroke-width="1.2"/>
    <rect x="{px + 6}" y="{py + 6}" width="{pw - 12}" height="{ph - 12}" fill="none" stroke="#F6EFE3" stroke-opacity="0.22" stroke-width="0.6"/>
  </svg>

  <!-- Right plate museum caption -->
  <div class="plate-header">
    <span class="pl">FIG. 01 — EMULATOR SANCTUARY</span>
    <span class="pr">2026</span>
  </div>

  <!-- Left open-canvas editorial serif lockup -->
  <div class="editorial-left">
    <div class="eyebrow"><span class="eyebrow-rule"></span>Winter Edition · No. 01</div>
    <div class="title-en">
      <span class="line-a">Cyber</span>
      <span class="line-b">Handheld</span>
      <svg class="title-star" viewBox="-12 -14 34 28" fill="none">
        <path d="M 0,-10 Q 1.4,-1.4 10,0 Q 1.4,1.4 0,10 Q -1.4,1.4 -10,0 Q -1.4,-1.4 0,-10 Z" fill="#DFC48D"/>
        <circle cx="15" cy="-7" r="1.6" fill="#F6EFE3" fill-opacity="0.82"/>
      </svg>
    </div>
    <div class="companion-bar">
      <span class="companion-rule"></span>
      <span class="companion-word">Companion</span>
    </div>
    <div class="title-zh-row">
      <span class="title-zh">赛博掌机</span>
      <span class="wax-seal">冬</span>
      <span class="zh-dash"></span>
    </div>
    <div class="tagline">
      在电脑里给自家小机攒一台专属安卓掌机——<br/>
      适合<em>家里没有多余备用机</em>的赛博家庭（不是）。
    </div>
  </div>

  <!-- Bottom colophon -->
  <div class="colophon">
    <span class="c-l">Open-Source Android Emulator Companion</span>
    <span class="c-r">MIT &nbsp;·&nbsp; Python 3.10+ &nbsp;·&nbsp; DirectML GPU &nbsp;·&nbsp; 2026</span>
  </div>

  <!-- Tactile antique lithograph print patina & paper fibers -->
  <canvas id="patina" class="layer patina" width="1280" height="640"></canvas>
  <canvas id="fibers" class="layer fibers" width="1280" height="640"></canvas>
  <canvas id="grain" class="layer grain" width="1280" height="640"></canvas>
  <div class="layer vignette"></div>
</div>

<script>
(() => {{
  let seed = 20261227;
  const rand = () => {{ seed = (seed * 1664525 + 1013904223) >>> 0; return seed / 4294967296; }};
  const hash2 = (x, y) => {{
    let h = (x * 374761393 + y * 668265263) ^ 0x5bd1e995;
    h = Math.imul(h ^ (h >>> 13), 1274126177);
    return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
  }};
  const smooth = t => t * t * (3 - 2 * t);
  const vnoise = (x, y) => {{
    const xi = Math.floor(x), yi = Math.floor(y);
    const xf = smooth(x - xi), yf = smooth(y - yi);
    const a = hash2(xi, yi), b = hash2(xi + 1, yi);
    const c = hash2(xi, yi + 1), d = hash2(xi + 1, yi + 1);
    return a + (b - a) * xf + (c - a) * yf + (a - b - c + d) * xf * yf;
  }};
  const fbm = (x, y, oct = 4) => {{
    let sum = 0, amp = 0.5, freq = 1, norm = 0;
    for (let i = 0; i < oct; i++) {{
      sum += vnoise(x * freq, y * freq) * amp;
      norm += amp; amp *= 0.5; freq *= 2.02;
    }}
    return sum / norm;
  }};

  // Layer 1: Soft mottled lithograph fresco wash
  const pw = 320, ph = 160;
  const off = document.createElement('canvas');
  off.width = pw; off.height = ph;
  const octx = off.getContext('2d');
  const id = octx.createImageData(pw, ph);
  for (let y = 0; y < ph; y++) {{
    for (let x = 0; x < pw; x++) {{
      const u = x / pw, v = y / ph;
      const n = fbm(u * 8.0 + 1.8, v * 4.5 + 0.9, 4);
      const val = Math.floor(96 + n * 70);
      const i = (y * pw + x) * 4;
      id.data[i] = Math.min(255, val + 9);
      id.data[i + 1] = Math.min(255, val + 5);
      id.data[i + 2] = Math.max(0, val - 2);
      id.data[i + 3] = 255;
    }}
  }}
  octx.putImageData(id, 0, 0);
  const pctx = document.getElementById('patina').getContext('2d');
  pctx.drawImage(off, 0, 0, 1280, 640);

  // Subtle dusty fresco speckle
  for (let i = 0; i < 650; i++) {{
    const x = rand() * 1280, y = rand() * 640;
    const isLight = rand() < 0.58;
    const r = rand() < 0.88 ? 0.5 + rand() * 0.8 : 1.1 + rand() * 1.2;
    pctx.fillStyle = isLight
      ? `rgba(246, 239, 227, ${{0.06 + rand() * 0.12}})`
      : `rgba(12, 16, 26, ${{0.12 + rand() * 0.20}})`;
    pctx.beginPath();
    pctx.arc(x, y, r, 0, Math.PI * 2);
    pctx.fill();
  }}

  // Layer 2: Delicate cotton-paper fibers
  const fctx = document.getElementById('fibers').getContext('2d');
  for (let i = 0; i < 420; i++) {{
    const x = rand() * 1280, y = rand() * 640;
    const len = 10 + rand() * 34;
    const ang = rand() * Math.PI;
    const cpx = x + Math.cos(ang + 0.32) * len * 0.5;
    const cpy = y + Math.sin(ang + 0.32) * len * 0.5;
    const ex = x + Math.cos(ang) * len, ey = y + Math.sin(ang) * len;
    fctx.strokeStyle = rand() < 0.72
      ? `rgba(246, 239, 227, ${{0.025 + rand() * 0.04}})`
      : `rgba(223, 196, 141, ${{0.03 + rand() * 0.045}})`;
    fctx.lineWidth = 0.45 + rand() * 0.45;
    fctx.beginPath();
    fctx.moveTo(x, y);
    fctx.quadraticCurveTo(cpx, cpy, ex, ey);
    fctx.stroke();
  }}

  // Layer 3: Crisp fine archival paper grain
  const gctx = document.getElementById('grain').getContext('2d');
  const sd = gctx.createImageData(1280, 640);
  const arr = sd.data;
  for (let i = 0; i < arr.length; i += 4) {{
    const g = 128 + Math.floor((rand() - 0.5) * 72);
    arr[i] = Math.min(255, g + 2);
    arr[i + 1] = Math.min(255, g + 1);
    arr[i + 2] = Math.max(0, g - 1);
    arr[i + 3] = 36;
  }}
  gctx.putImageData(sd, 0, 0);
}})();
</script>
</body>
</html>"""


def render(out_path: pathlib.Path) -> None:
    font_css = _build_font_css()
    html = _render_html(font_css)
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
                "async () => { await document.fonts.ready; "
                "return [...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+':'+f.style); }"
            )
            page.wait_for_timeout(160)
            page.screenshot(path=str(out_path), full_page=False)
            browser.close()
        print(f"Rendered [editorial-spread] -> {out_path} ({out_path.stat().st_size} bytes)")
        print("Loaded fonts:", sorted(set(loaded)))
    finally:
        tmp_path.unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()
    render(pathlib.Path(args.out))


if __name__ == "__main__":
    main()
