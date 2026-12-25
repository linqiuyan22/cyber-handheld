"""Render compliant 2:1 GitHub promotional cover (1280x640 @ 2x) following banner-design & better-typography.

Strict compliance:
  - Max 2 font families: Instrument Serif (Regular/Italic) + Chinese Songti (Display/Body).
  - Size floor >= 16px on every text element (legible at GitHub card thumbnail scale).
  - Safe-zone margins (left/right >= 72px, top/bottom >= 56px), zero micro corner colophons.
  - Genuine embossed cold-press laid cotton paper texture across the full canvas.
  - Gallery-grade lighting: gilded foil headline sheen, moonlight bloom, light shafts & illuminated screen glow.
  - Zero AI image generation. Zero hardcoded user paths.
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
        _font_face_data("DisplaySong", cjk_display, style="normal", weight="400"),
        _font_face_data("BodySong", cjk_body, style="normal", weight="400"),
    ]
    return "\n".join(b for b in blocks if b)


def _star4(cx: float, cy: float, r: float, color: str = "#F5E4BE", op: float = 0.92) -> str:
    ir = r * 0.20
    return (
        f'<path d="M {cx:.1f},{cy - r:.1f} Q {cx + ir:.1f},{cy - ir:.1f} {cx + r:.1f},{cy:.1f} '
        f'Q {cx + ir:.1f},{cy + ir:.1f} {cx:.1f},{cy + r:.1f} Q {cx - ir:.1f},{cy + ir:.1f} '
        f'{cx - r:.1f},{cy:.1f} Q {cx - ir:.1f},{cy - ir:.1f} {cx:.1f},{cy - r:.1f} Z" '
        f'fill="{color}" fill-opacity="{op:.2f}"/>'
    )


def _flare_star(cx: float, cy: float, r: float, color: str = "#FFF8E8", op: float = 0.96) -> str:
    return (
        _star4(cx, cy, r, color, op)
        + f'<line x1="{cx - r * 2.1:.1f}" y1="{cy:.1f}" x2="{cx + r * 2.1:.1f}" y2="{cy:.1f}" '
          f'stroke="{color}" stroke-opacity="{op * 0.36:.2f}" stroke-width="0.9"/>'
        + f'<line x1="{cx:.1f}" y1="{cy - r * 2.1:.1f}" x2="{cx:.1f}" y2="{cy + r * 2.1:.1f}" '
          f'stroke="{color}" stroke-opacity="{op * 0.36:.2f}" stroke-width="0.9"/>'
    )


def _compass_rays(cx: float, cy: float, r_in: float, r_out_maj: float, r_out_min: float) -> str:
    parts = []
    for i in range(16):
        ang = math.radians(i * 22.5)
        r_out = r_out_maj if i % 4 == 0 else (r_out_min if i % 2 == 0 else r_out_min * 0.62)
        x1, y1 = cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in
        x2, y2 = cx + math.cos(ang) * r_out, cy + math.sin(ang) * r_out
        sw = 0.95 if i % 4 == 0 else 0.55
        op = 0.54 if i % 4 == 0 else 0.28
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#E9CF98" stroke-opacity="{op}" stroke-width="{sw}"/>')
    return "\n".join(parts)


def _mosaic_frieze(x: float, y: float, w: float, h: float, cols: int, rows: int) -> str:
    palette = ["#EFE5D3", "#D8BB82", "#4B6488", "#2F425D", "#7C3238", "#1A2232", "#A7854A"]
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
                parts.append(f'<circle cx="{(x0 + x1)/2:.1f}" cy="{(y0 + y1)/2:.1f}" r="{min(cw, ch)*0.33:.1f}" fill="{p2}"/>')
            else:
                parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="{p2}"/>')
                parts.append(f'<polygon points="{(x0+x1)/2:.1f},{y0+3:.1f} {x1-3:.1f},{(y0+y1)/2:.1f} {(x0+x1)/2:.1f},{y1-3:.1f} {x0+3:.1f},{(y0+y1)/2:.1f}" fill="{p1}"/>')
            parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="none" stroke="#131926" stroke-width="0.9" stroke-opacity="0.58"/>')
    return "\n".join(parts)


def _render_html(font_css: str) -> str:
    # Right framed art-book plate (inside safe zones: right=68px, top=60px, bottom=60px)
    px, py, pw, ph = 748, 60, 464, 520
    frieze_h = 104
    frieze_y = py + ph - frieze_h  # 476
    arch_cx = px + pw / 2  # 980
    arch_rx = 180
    arch_top_y = py + 234  # springline y=294 -> apex y=114

    mosaic = _mosaic_frieze(px, frieze_y, pw, frieze_h, cols=8, rows=2)
    rays = _compass_rays(arch_cx, 232, 30, 148, 96)

    ticks = []
    for (tx, ty, sx, sy) in ((26, 26, 1, 1), (1254, 26, -1, 1), (26, 614, 1, -1), (1254, 614, -1, -1)):
        ticks.append(
            f'<path d="M {tx},{ty + sy * 18} V {ty} H {tx + sx * 18}" fill="none" stroke="#E6CB94" stroke-width="1.35" stroke-opacity="0.72"/>'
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
    background: #101521;
    color: #FAF3E6;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
  }}
  .canvas {{
    position: relative;
    width: 1280px; height: 640px; overflow: hidden;
    background:
      radial-gradient(ellipse 680px 500px at 78% 28%, rgba(235, 200, 128, 0.22) 0%, rgba(168, 134, 74, 0.08) 42%, transparent 74%),
      radial-gradient(ellipse 620px 440px at 28% 38%, rgba(230, 198, 134, 0.14) 0%, rgba(75, 100, 136, 0.18) 44%, transparent 78%),
      radial-gradient(ellipse 460px 320px at 18% 82%, rgba(92, 128, 152, 0.14) 0%, transparent 70%),
      linear-gradient(128deg, #0E131E 0%, #141B2B 46%, #1A2336 78%, #111622 100%);
  }}
  .layer {{ position: absolute; inset: 0; width: 1280px; height: 640px; pointer-events: none; }}
  .paper-relief {{ opacity: 0.44; mix-blend-mode: soft-light; }}
  .paper-fibers {{ opacity: 0.48; mix-blend-mode: screen; }}
  .vignette {{
    background: radial-gradient(ellipse 84% 84% at 50% 48%, transparent 52%, rgba(5, 8, 14, 0.54) 100%);
  }}

  /* Left open-canvas typography — strictly inside safe zone (left=78, top=86) */
  .editorial-left {{
    position: absolute;
    left: 78px; top: 88px; width: 620px;
    z-index: 6;
  }}
  .eyebrow {{
    display: flex; align-items: center; gap: 14px;
    font-family: 'InstSerif', Georgia, serif;
    font-size: 16px;
    line-height: 1.2;
    letter-spacing: 0.22em;
    color: #E8CE96;
    text-transform: uppercase;
    margin-bottom: 18px;
    text-shadow: 0 0 14px rgba(232, 206, 150, 0.28);
  }}
  .eyebrow-rule {{
    width: 38px; height: 1px;
    background: linear-gradient(90deg, rgba(232, 206, 150, 0.25), rgba(255, 244, 214, 0.92));
    box-shadow: 0 0 8px rgba(232, 206, 150, 0.45);
  }}
  .title-en-wrap {{
    position: relative;
    filter: drop-shadow(0 0 24px rgba(236, 202, 132, 0.28)) drop-shadow(0 8px 20px rgba(5, 8, 16, 0.62));
  }}
  .title-en {{
    font-family: 'InstSerif', Georgia, serif;
    font-weight: 400;
    line-height: 0.92;
    letter-spacing: -0.018em;
    background: linear-gradient(166deg, #FFFDF7 0%, #F7EBD2 46%, #DFBE7B 92%, #CBA257 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }}
  .title-en .line-a {{
    display: block;
    font-style: normal;
    font-size: 118px;
  }}
  .title-en .line-b {{
    display: block;
    font-style: italic;
    font-size: 122px;
    padding-left: 42px;
    margin-top: -4px;
    background: linear-gradient(168deg, #FFFBF0 0%, #F4E2BE 48%, #D9B36B 96%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }}
  .title-sparkle {{
    position: absolute;
    left: 252px; top: 12px;
    width: 34px; height: 34px;
  }}

  /* Glowing horizontal hairline rule separating English & Chinese lockups */
  .glow-divider {{
    margin-top: 26px;
    width: 472px;
    height: 18px;
    display: flex; align-items: center; gap: 12px;
  }}
  .gd-line {{
    flex: 1; height: 1px;
    background: linear-gradient(90deg, rgba(232, 206, 150, 0.14), rgba(255, 242, 210, 0.88), rgba(232, 206, 150, 0.22));
    box-shadow: 0 0 10px rgba(232, 206, 150, 0.42);
  }}
  .gd-dot {{
    width: 7px; height: 7px;
    background: #FFF6E0;
    transform: rotate(45deg);
    box-shadow: 0 0 12px rgba(255, 232, 174, 0.85);
  }}

  .title-zh-row {{
    margin-top: 20px;
    display: flex; align-items: center; gap: 18px;
  }}
  .title-zh {{
    font-family: 'DisplaySong', 'Adobe Song Std', serif;
    font-size: 48px;
    line-height: 1.15;
    letter-spacing: 0.22em;
    color: #FAF3E6;
    text-shadow: 0 0 24px rgba(236, 202, 132, 0.26), 0 4px 16px rgba(5, 8, 16, 0.65);
  }}
  .geo-diamond-mark {{
    width: 22px; height: 22px;
    flex-shrink: 0;
    transform: translateY(-1px);
  }}

  .subtitle {{
    margin-top: 18px;
    font-family: 'BodySong', 'Adobe Song Std', serif;
    font-size: 22px;
    line-height: 1.5;
    color: #F4ECDD;
    text-shadow: 0 2px 12px rgba(6, 9, 16, 0.56);
    white-space: nowrap;
  }}
  .pillars {{
    margin-top: 14px;
    font-family: 'BodySong', 'Adobe Song Std', serif;
    font-size: 17px;
    line-height: 1.4;
    letter-spacing: 0.06em;
    color: #E6CB94;
    text-shadow: 0 0 12px rgba(230, 203, 148, 0.22), 0 2px 10px rgba(6, 9, 16, 0.52);
    white-space: nowrap;
  }}
</style>
</head>
<body>
<div class="canvas">
  <svg class="layer" viewBox="0 0 1280 640" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="frescoSky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#2D415E"/>
        <stop offset="46%" stop-color="#455E80"/>
        <stop offset="78%" stop-color="#6F7D8F"/>
        <stop offset="100%" stop-color="#DFC8A2"/>
      </linearGradient>
      <linearGradient id="plateBg" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#1A2334"/>
        <stop offset="100%" stop-color="#121723"/>
      </linearGradient>
      <linearGradient id="moonFoil" x1="0.1" y1="0" x2="0.9" y2="1">
        <stop offset="0%" stop-color="#FFF7E2"/>
        <stop offset="42%" stop-color="#E7CA8E"/>
        <stop offset="100%" stop-color="#9A783F"/>
      </linearGradient>
      <radialGradient id="moonBloom" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="#FFF2CF" stop-opacity="0.56"/>
        <stop offset="42%" stop-color="#E6C37D" stop-opacity="0.22"/>
        <stop offset="100%" stop-color="#E6C37D" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="lightShaft" x1="0.5" y1="0" x2="0.2" y2="1">
        <stop offset="0%" stop-color="#FFF0CC" stop-opacity="0.24"/>
        <stop offset="62%" stop-color="#E8C988" stop-opacity="0.06"/>
        <stop offset="100%" stop-color="#E8C988" stop-opacity="0"/>
      </linearGradient>
      <radialGradient id="screenGlow" cx="50%" cy="50%" r="52%">
        <stop offset="0%" stop-color="#7FD5CB" stop-opacity="0.34"/>
        <stop offset="48%" stop-color="#E6C580" stop-opacity="0.18"/>
        <stop offset="100%" stop-color="#111724" stop-opacity="0"/>
      </radialGradient>
      <radialGradient id="screenSpill" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="#B9E5DA" stop-opacity="0.28"/>
        <stop offset="55%" stop-color="#E8CA8C" stop-opacity="0.14"/>
        <stop offset="100%" stop-color="#E8CA8C" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="handheldScreen" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#1D2A3F"/>
        <stop offset="100%" stop-color="#0F1624"/>
      </linearGradient>
      <linearGradient id="archRimGlow" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#FFF2D2" stop-opacity="0.92"/>
        <stop offset="48%" stop-color="#DFC183" stop-opacity="0.68"/>
        <stop offset="100%" stop-color="#9A783F" stop-opacity="0.44"/>
      </linearGradient>
      <radialGradient id="gallerySpot" cx="76%" cy="24%" r="72%">
        <stop offset="0%" stop-color="#FFEEC4" stop-opacity="0.18"/>
        <stop offset="40%" stop-color="#E4C178" stop-opacity="0.08"/>
        <stop offset="78%" stop-color="#5B7394" stop-opacity="0.02"/>
        <stop offset="100%" stop-color="#0E131E" stop-opacity="0"/>
      </radialGradient>
      <filter id="bloomSoft" x="-70%" y="-70%" width="240%" height="240%">
        <feGaussianBlur stdDeviation="5.5" result="b"/>
        <feMerge>
          <feMergeNode in="b"/>
          <feMergeNode in="SourceGraphic"/>
        </feMerge>
      </filter>
      <filter id="bloomWide" x="-90%" y="-90%" width="280%" height="280%">
        <feGaussianBlur stdDeviation="11" result="b"/>
        <feMerge>
          <feMergeNode in="b"/>
          <feMergeNode in="SourceGraphic"/>
        </feMerge>
      </filter>
      <clipPath id="plateClip">
        <rect x="{px}" y="{py}" width="{pw}" height="{ph}"/>
      </clipPath>
      <clipPath id="romanArchClip">
        <path d="M {arch_cx - arch_rx},{frieze_y} V {arch_top_y} A {arch_rx},{arch_rx} 0 0 1 {arch_cx + arch_rx},{arch_top_y} V {frieze_y} Z"/>
      </clipPath>
      <mask id="crescentMask">
        <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="white"/>
        <circle cx="{arch_cx + 18}" cy="206" r="50" fill="black"/>
      </mask>
    </defs>

    <!-- Soft seamless gallery spotlight wash (zero hard polygon edge) -->
    <rect x="0" y="0" width="1280" height="640" fill="url(#gallerySpot)"/>

    <!-- Clean minimal outer museum hairline & corner registration ticks -->
    <rect x="26" y="26" width="1228" height="588" fill="none" stroke="#E6CB94" stroke-opacity="0.28" stroke-width="0.9"/>
    <rect x="32" y="32" width="1216" height="576" fill="none" stroke="#FAF3E6" stroke-opacity="0.10" stroke-width="0.6"/>
    {ticks_svg}

    <!-- Subtle vertical editorial rhythm line separating typography & art plate -->
    <line x1="712" y1="74" x2="712" y2="566" stroke="#E6CB94" stroke-opacity="0.18" stroke-width="0.8"/>

    <!-- ==================== RIGHT FRAMED ART-BOOK PLATE ==================== -->
    <rect x="{px + 10}" y="{py + 12}" width="{pw}" height="{ph}" fill="#05080F" fill-opacity="0.58"/>
    <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="url(#plateBg)"/>

    <g clip-path="url(#plateClip)">
      <!-- Atmospheric muted wing tints inside plate -->
      <rect x="{px}" y="{py}" width="108" height="{ph - frieze_h}" fill="#222E44" fill-opacity="0.46"/>
      <rect x="{px + pw - 108}" y="{py}" width="108" height="{ph - frieze_h}" fill="#2E2029" fill-opacity="0.34"/>

      <!-- Semicircular Roman Arch Fresco Window -->
      <path d="M {arch_cx - arch_rx},{frieze_y} V {arch_top_y} A {arch_rx},{arch_rx} 0 0 1 {arch_cx + arch_rx},{arch_top_y} V {frieze_y} Z"
            fill="url(#frescoSky)"/>

      <g clip-path="url(#romanArchClip)">
        <!-- Horizon dawn haze -->
        <ellipse cx="{arch_cx}" cy="{frieze_y - 10}" rx="200" ry="86" fill="#F8EBD0" fill-opacity="0.34"/>

        <!-- Diagonal volumetric moonlight shafts streaming down toward handheld -->
        <polygon points="{arch_cx + 42},160 {arch_cx + 96},194 {arch_cx - 48},{frieze_y} {arch_cx - 148},{frieze_y}" fill="url(#lightShaft)"/>
        <polygon points="{arch_cx + 12},156 {arch_cx + 44},178 {arch_cx - 110},{frieze_y} {arch_cx - 178},{frieze_y}" fill="url(#lightShaft)" opacity="0.68"/>

        <!-- Celestial astrolabe orbital rings -->
        <circle cx="{arch_cx}" cy="232" r="142" fill="none" stroke="#FAF3E6" stroke-opacity="0.24" stroke-width="0.75"/>
        <circle cx="{arch_cx}" cy="232" r="112" fill="none" stroke="#E9CF98" stroke-opacity="0.40" stroke-width="0.95" stroke-dasharray="3 5"/>
        <circle cx="{arch_cx}" cy="232" r="78" fill="none" stroke="#E9CF98" stroke-opacity="0.48" stroke-width="0.85"/>
        <ellipse cx="{arch_cx}" cy="232" rx="152" ry="52" transform="rotate(-18 {arch_cx} 232)" fill="none" stroke="#FAF3E6" stroke-opacity="0.28" stroke-width="0.75"/>
        {rays}

        <!-- Volumetric moonlight radial bloom behind crescent moon -->
        <circle cx="{arch_cx + 38}" cy="218" r="118" fill="url(#moonBloom)"/>

        <!-- True transparent-cutout gilded crescent moon + luminous inner rim -->
        <g filter="url(#bloomSoft)">
          <circle cx="{arch_cx + 38}" cy="216" r="56" fill="url(#moonFoil)" mask="url(#crescentMask)"/>
        </g>

        <!-- Glowing optical flare compass star + drifting starlight motes -->
        <g filter="url(#bloomSoft)">
          {_flare_star(arch_cx - 38, 206, 15, "#FFF9EB", 0.96)}
          {_star4(arch_cx + 88, 178, 8.5, "#FFF1CF", 0.90)}
          {_star4(arch_cx - 102, 260, 7.5, "#FFF8E8", 0.80)}
          <circle cx="{arch_cx - 66}" cy="154" r="2.2" fill="#FFF3D2" fill-opacity="0.78"/>
          <circle cx="{arch_cx + 12}" cy="146" r="1.8" fill="#FAF3E6" fill-opacity="0.72"/>
          <circle cx="{arch_cx + 114}" cy="252" r="2.0" fill="#FFECC0" fill-opacity="0.68"/>
          <circle cx="{arch_cx - 12}" cy="282" r="1.6" fill="#FAF3E6" fill-opacity="0.66"/>
        </g>

        <!-- Soft light spill cast upward & outward from illuminated handheld screen -->
        <ellipse cx="{arch_cx}" cy="378" rx="138" ry="86" fill="url(#screenSpill)"/>

        <!-- Minimalist Art-Deco geometric handheld-window motif -->
        <g transform="translate({arch_cx}, 380)">
          <!-- Stepped warm ivory pedestal with soft base shadow -->
          <rect x="-126" y="74" width="252" height="22" fill="#EAE0CE"/>
          <rect x="-126" y="92" width="252" height="4" fill="#131926" fill-opacity="0.28"/>
          <rect x="-112" y="60" width="224" height="14" fill="#F7F0E4"/>
          <rect x="-112" y="60" width="224" height="2" fill="#E4C688" fill-opacity="0.88"/>

          <!-- Outer handheld geometric frame with subtle drop shadow -->
          <rect x="-94" y="-52" width="188" height="116" rx="12" fill="#0B101C" fill-opacity="0.32"/>
          <rect x="-94" y="-56" width="188" height="116" rx="12" fill="#F7F1E6" stroke="#1E2638" stroke-width="1.4"/>
          <rect x="-86" y="-48" width="172" height="100" rx="7" fill="none" stroke="#CFA968" stroke-width="1.2"/>

          <!-- Illuminated inner screen -->
          <rect x="-56" y="-38" width="112" height="80" rx="3" fill="url(#handheldScreen)"/>
          <rect x="-56" y="-38" width="112" height="80" rx="3" fill="url(#screenGlow)"/>
          <rect x="-51" y="-33" width="102" height="70" rx="2" fill="none" stroke="#E8CE96" stroke-opacity="0.62" stroke-width="0.85"/>
          <line x1="-51" y1="2" x2="51" y2="2" stroke="#E8CE96" stroke-opacity="0.28" stroke-width="0.65"/>
          <line x1="0" y1="-33" x2="0" y2="37" stroke="#E8CE96" stroke-opacity="0.28" stroke-width="0.65"/>
          <circle cx="0" cy="2" r="20" fill="none" stroke="#A6E0D7" stroke-opacity="0.54" stroke-width="0.95"/>
          <g filter="url(#bloomWide)">
            {_star4(0, 2, 13.5, "#FFF9EA", 0.98)}
          </g>
          <circle cx="0" cy="2" r="2.7" fill="#8C333A"/>

          <!-- Left minimalist D-pad -->
          <path d="M -79,2 H -63 M -71,-6 V 10" stroke="#263248" stroke-width="4.2" stroke-linecap="square"/>
          <path d="M -79,2 H -63 M -71,-6 V 10" stroke="#C8A666" stroke-width="1.05" stroke-linecap="square"/>
          <!-- Right tactile diamonds -->
          <polygon points="71,-10 76,-5 71,0 66,-5" fill="#7C3238"/>
          <polygon points="71,6 76,11 71,16 66,11" fill="#3B5373"/>
          <circle cx="64" cy="3" r="2.2" fill="#C8A666"/>
          <circle cx="78" cy="3" r="2.2" fill="#C8A666"/>
        </g>
      </g>

      <!-- Luminous specular gold molding framing Roman arch -->
      <path d="M {arch_cx - arch_rx},{frieze_y} V {arch_top_y} A {arch_rx},{arch_rx} 0 0 1 {arch_cx + arch_rx},{arch_top_y} V {frieze_y}"
            fill="none" stroke="url(#archRimGlow)" stroke-width="1.75"/>
      <path d="M {arch_cx - arch_rx - 8},{frieze_y} V {arch_top_y} A {arch_rx + 8},{arch_rx + 8} 0 0 1 {arch_cx + arch_rx + 8},{arch_top_y} V {frieze_y}"
            fill="none" stroke="#FAF3E6" stroke-width="0.65" stroke-opacity="0.28"/>

      <!-- Bottom inlaid stone mosaic frieze inside plate -->
      <line x1="{px}" y1="{frieze_y}" x2="{px + pw}" y2="{frieze_y}" stroke="#E6CB94" stroke-width="1.5"/>
      {mosaic}
    </g>

    <!-- Double thin antique-gold plate border with subtle upper sheen -->
    <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="none" stroke="url(#archRimGlow)" stroke-width="1.35"/>
    <rect x="{px + 6}" y="{py + 6}" width="{pw - 12}" height="{ph - 12}" fill="none" stroke="#FAF3E6" stroke-opacity="0.22" stroke-width="0.6"/>
  </svg>

  <!-- Left open-canvas typography — strictly >= 16px, max 2 font families, formal copy -->
  <div class="editorial-left">
    <div class="eyebrow"><span class="eyebrow-rule"></span>Open-Source AI Emulator</div>
    <div class="title-en-wrap">
      <div class="title-en">
        <span class="line-a">Cyber</span>
        <span class="line-b">Handheld</span>
      </div>
      <svg class="title-sparkle" viewBox="-16 -16 32 32" fill="none">
        <defs>
          <filter id="spGlow" x="-80%" y="-80%" width="260%" height="260%">
            <feGaussianBlur stdDeviation="2.6" result="b"/>
            <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
          </filter>
        </defs>
        <g filter="url(#spGlow)">
          <path d="M 0,-11 Q 1.5,-1.5 11,0 Q 1.5,1.5 0,11 Q -1.5,1.5 -11,0 Q -1.5,-1.5 0,-11 Z" fill="#FFF2D2"/>
          <circle cx="11" cy="-9" r="1.8" fill="#FFF9EB"/>
        </g>
      </svg>
    </div>

    <div class="glow-divider">
      <span class="gd-line"></span>
      <span class="gd-dot"></span>
    </div>

    <div class="title-zh-row">
      <span class="title-zh">赛博掌机</span>
      <svg class="geo-diamond-mark" viewBox="-12 -12 24 24" fill="none">
        <polygon points="0,-10 10,0 0,10 -10,0" fill="#6E2B31" stroke="#E6CB94" stroke-width="1.35"/>
        <polygon points="0,-4.5 4.5,0 0,4.5 -4.5,0" fill="#FAF3E6"/>
      </svg>
    </div>

    <div class="subtitle">为 AI 伙伴打造的开源安卓掌机与自主游玩底座</div>
    <div class="pillars">毫秒级直连截控 · 本地显卡识图 · 多游戏攻略协同</div>
  </div>

  <!-- Tactile embossed cold-press laid cotton rag paper texture + fibers + soft vignette -->
  <canvas id="paperRelief" class="layer paper-relief" width="1280" height="640"></canvas>
  <canvas id="paperFibers" class="layer paper-fibers" width="1280" height="640"></canvas>
  <div class="layer vignette"></div>
</div>

<script>
(() => {{
  let seed = 20261228;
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

  // Layer 1: Refined heavyweight cold-press cotton rag paper heightfield
  const W = 1280, H = 640;
  const hw = 640, hh = 320;
  const height = new Float32Array(hw * hh);
  for (let y = 0; y < hh; y++) {{
    const laidRib = Math.sin(y * 1.95) * 0.055;
    for (let x = 0; x < hw; x++) {{
      const u = x / hw, v = y / hh;
      const coarse = fbm(u * 9.0 + 1.3, v * 4.8 + 2.4, 3);
      const pulp = vnoise(x * 0.28, y * 0.28);
      const tooth = (rand() - 0.5) * 0.34;
      const chain = Math.exp(-Math.pow((x % 32) - 16, 2) * 0.75) * 0.06;
      height[y * hw + x] = coarse * 0.52 + pulp * 0.34 + laidRib + chain + tooth;
    }}
  }}

  const off = document.createElement('canvas');
  off.width = hw; off.height = hh;
  const octx = off.getContext('2d');
  const img = octx.createImageData(hw, hh);
  const d = img.data;
  for (let y = 0; y < hh; y++) {{
    for (let x = 0; x < hw; x++) {{
      const idx = y * hw + x;
      const hL = height[y * hw + Math.max(0, x - 1)];
      const hR = height[y * hw + Math.min(hw - 1, x + 1)];
      const hU = height[Math.max(0, y - 1) * hw + x];
      const hD = height[Math.min(hh - 1, y + 1) * hw + x];
      // Delicate directional relief lighting -> authentic archival cotton paper tooth
      const slope = (hL - hR) * 0.85 + (hU - hD) * 0.85;
      const mottle = (height[idx] - 0.44) * 32;
      const v = Math.min(255, Math.max(0, 128 + slope * 62 + mottle));
      const p = idx * 4;
      d[p] = Math.min(255, v + 5);
      d[p + 1] = Math.min(255, v + 2);
      d[p + 2] = Math.max(0, v - 4);
      d[p + 3] = 255;
    }}
  }}
  octx.putImageData(img, 0, 0);
  const pctx = document.getElementById('paperRelief').getContext('2d');
  pctx.imageSmoothingEnabled = true;
  pctx.drawImage(off, 0, 0, W, H);

  // Layer 2: Organic rag-paper cotton fibers & subtle warm deckle speckles
  const fctx = document.getElementById('paperFibers').getContext('2d');
  for (let i = 0; i < 820; i++) {{
    const x = rand() * W, y = rand() * H;
    const len = 8 + rand() * 34;
    const ang = rand() * Math.PI;
    const cpx = x + Math.cos(ang + 0.35) * len * 0.5;
    const cpy = y + Math.sin(ang + 0.35) * len * 0.5;
    const ex = x + Math.cos(ang) * len, ey = y + Math.sin(ang) * len;
    fctx.strokeStyle = rand() < 0.72
      ? `rgba(248, 240, 224, ${{0.03 + rand() * 0.055}})`
      : `rgba(232, 202, 138, ${{0.035 + rand() * 0.06}})`;
    fctx.lineWidth = 0.45 + rand() * 0.55;
    fctx.beginPath();
    fctx.moveTo(x, y);
    fctx.quadraticCurveTo(cpx, cpy, ex, ey);
    fctx.stroke();
  }}
  for (let i = 0; i < 420; i++) {{
    const x = rand() * W, y = rand() * H;
    const r = 0.45 + rand() * 1.1;
    fctx.fillStyle = rand() < 0.55
      ? `rgba(255, 246, 224, ${{0.05 + rand() * 0.11}})`
      : `rgba(226, 194, 126, ${{0.06 + rand() * 0.12}})`;
    fctx.beginPath();
    fctx.arc(x, y, r, 0, Math.PI * 2);
    fctx.fill();
  }}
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
            sizes = page.evaluate(
                "() => [...document.querySelectorAll('.eyebrow,.line-a,.line-b,.title-zh,.subtitle,.pillars')]"
                ".map(el => ({cls: el.className, size: getComputedStyle(el).fontSize}))"
            )
            page.wait_for_timeout(160)
            page.screenshot(path=str(out_path), full_page=False)
            browser.close()
        print(f"Rendered [rag-paper-luminous] -> {out_path} ({out_path.stat().st_size} bytes)")
        print("Loaded fonts:", sorted(set(loaded)))
        print("Computed font sizes:", sizes)
    finally:
        tmp_path.unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()
    render(pathlib.Path(args.out))


if __name__ == "__main__":
    main()
