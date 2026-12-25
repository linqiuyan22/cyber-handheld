"""Render warm velvet-and-gold interlocked-emblem GitHub cover (1280x640 @ 2x).

Inspired by Reverse:1999 'RED And WHITE' horizontal editorial composition:
  - Interlocked serif title emblem: Row 1 (`CYBER` + stacked `赛博掌机 / with You`) over Row 2 (`HANDHELD`).
  - Zero overlap (verified mathematically via Playwright getBoundingClientRect).
  - Every rendered text element >= 16px.
  - Genuine cold-press cotton rag paper texture + warm candlelit / moonlit luminous lighting.
  - Human-AI companion romance copy (zero corporate jargon).
  - Strictly zero AI image generation. Zero hardcoded user paths.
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

    gloock = _find_font(canvas_fonts / "Gloock-Regular.ttf")
    crimson_it = _find_font(canvas_fonts / "CrimsonPro-Italic.ttf")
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
        _font_face_data("GloockSerif", gloock, style="normal", weight="400"),
        _font_face_data("CrimsonIt", crimson_it, style="italic", weight="400"),
        _font_face_data("DisplaySong", cjk_display, style="normal", weight="400"),
        _font_face_data("BodySong", cjk_body, style="normal", weight="400"),
    ]
    return "\n".join(b for b in blocks if b)


def _star4(cx: float, cy: float, r: float, color: str = "#F7E6C2", op: float = 0.92) -> str:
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
        op = 0.52 if i % 4 == 0 else 0.28
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#EBCFA0" stroke-opacity="{op}" stroke-width="{sw}"/>')
    return "\n".join(parts)


def _mosaic_frieze(x: float, y: float, w: float, h: float, cols: int, rows: int) -> str:
    palette = ["#F2E7D3", "#DCBA80", "#4A5F80", "#2E3F59", "#722A32", "#1B1218", "#A8804C"]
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
            parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="none" stroke="#180F14" stroke-width="0.9" stroke-opacity="0.58"/>')
    return "\n".join(parts)


def _botanical_lily_accent(x: float, y: float, scale: float = 1.0, flip: int = 1) -> str:
    """Delicate ivory-and-gold botanical blossom accent cradling the emblem (zero overlap on letters)."""
    return f"""
    <g transform="translate({x},{y}) scale({scale * flip},{scale})">
      <path d="M 0,0 C -18,-10 -34,-26 -38,-48" fill="none" stroke="#E0C08A" stroke-width="1.35" stroke-opacity="0.72" stroke-linecap="round"/>
      <path d="M -18,-16 C -30,-16 -38,-22 -36,-28 C -30,-30 -22,-24 -18,-16 Z" fill="#C9A86F" fill-opacity="0.40" stroke="#E6C994" stroke-width="0.8"/>
      <path d="M -28,-32 C -42,-36 -48,-46 -42,-50 C -34,-50 -28,-42 -28,-32 Z" fill="#F6EEE0" fill-opacity="0.82"/>
      <!-- Soft 5-petal ivory blossom -->
      <g transform="translate(-38,-50) rotate(-18)">
        <ellipse cx="0" cy="-9" rx="4.2" ry="8.5" fill="#FAF2E4" fill-opacity="0.90"/>
        <ellipse cx="8" cy="-3" rx="4.0" ry="8.0" transform="rotate(68 8 -3)" fill="#F1E2CA" fill-opacity="0.88"/>
        <ellipse cx="-8" cy="-3" rx="4.0" ry="8.0" transform="rotate(-68 -8 -3)" fill="#F1E2CA" fill-opacity="0.88"/>
        <ellipse cx="5" cy="7" rx="3.8" ry="7.4" transform="rotate(142 5 7)" fill="#EAD6B6" fill-opacity="0.84"/>
        <ellipse cx="-5" cy="7" rx="3.8" ry="7.4" transform="rotate(-142 -5 7)" fill="#EAD6B6" fill-opacity="0.84"/>
        <circle cx="0" cy="0" r="2.8" fill="#C8935E"/>
      </g>
      <circle cx="-12" cy="-22" r="2.0" fill="#FFE6B8" fill-opacity="0.86"/>
      <circle cx="-30" cy="-10" r="1.5" fill="#F6EEE0" fill-opacity="0.72"/>
    </g>
    """


def _render_html(font_css: str) -> str:
    # Right ornate vertical art card (inspired directly by RED And WHITE's right card)
    px, py, pw, ph = 762, 46, 462, 548
    frieze_h = 104
    frieze_y = py + ph - frieze_h  # 490
    arch_cx = px + pw / 2  # 993
    arch_rx = 180
    arch_top_y = py + 240  # springline y=286 -> apex y=106

    mosaic = _mosaic_frieze(px, frieze_y, pw, frieze_h, cols=8, rows=2)
    rays = _compass_rays(arch_cx, 232, 30, 148, 96)

    # Ornate corner filigree brackets around right vertical card
    brackets = []
    for (bx, by, sx, sy) in ((px - 8, py - 8, 1, 1), (px + pw + 8, py - 8, -1, 1), (px - 8, py + ph + 8, 1, -1), (px + pw + 8, py + ph + 8, -1, -1)):
        brackets.append(
            f'<path d="M {bx},{by + sy * 22} V {by} H {bx + sx * 22}" fill="none" stroke="#E4C68E" stroke-width="1.35" stroke-opacity="0.82"/>'
            f'<circle cx="{bx + sx * 8}" cy="{by + sy * 8}" r="1.8" fill="#FFE9BE" fill-opacity="0.86"/>'
        )
    brackets_svg = "\n".join(brackets)

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1280px; height: 640px; overflow: hidden;
    background: #140C10;
    color: #FAF2E6;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
  }}
  .canvas {{
    position: relative;
    width: 1280px; height: 640px; overflow: hidden;
    background:
      radial-gradient(ellipse 640px 460px at 30% 42%, rgba(164, 86, 82, 0.24) 0%, rgba(74, 28, 38, 0.16) 44%, transparent 78%),
      radial-gradient(ellipse 520px 380px at 78% 28%, rgba(235, 196, 126, 0.18) 0%, transparent 72%),
      radial-gradient(ellipse 460px 340px at 14% 88%, rgba(96, 42, 52, 0.22) 0%, transparent 70%),
      linear-gradient(128deg, #120B0F 0%, #241218 46%, #1B1018 78%, #130D14 100%);
  }}
  .layer {{ position: absolute; inset: 0; width: 1280px; height: 640px; pointer-events: none; }}
  .paper-relief {{ opacity: 0.42; mix-blend-mode: soft-light; }}
  .paper-fibers {{ opacity: 0.46; mix-blend-mode: screen; }}
  .vignette {{
    background: radial-gradient(ellipse 84% 84% at 50% 48%, transparent 50%, rgba(8, 4, 7, 0.56) 100%);
  }}

  /* Left interlocked title emblem — modeled directly on RED And WHITE's unified graphic lockup */
  .hero-left {{
    position: absolute;
    left: 92px; top: 148px; width: 610px;
    z-index: 6;
  }}
  .emblem-box {{
    position: relative;
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 10px;
  }}
  .emblem-row1 {{
    display: flex;
    align-items: flex-end;
    gap: 32px;
    width: 100%;
  }}
  .foil-word {{
    font-family: 'GloockSerif', Georgia, serif;
    font-weight: 400;
    line-height: 0.94;
    letter-spacing: 0.02em;
    background: linear-gradient(172deg, #FFFBF2 0%, #F4E4C6 44%, #DFB37B 82%, #BA7D59 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 0 22px rgba(235, 186, 128, 0.28)) drop-shadow(0 6px 14px rgba(10, 4, 8, 0.72));
    white-space: nowrap;
  }}
  .title-r1 {{ font-size: 92px; }}
  .title-r2 {{ font-size: 92px; }}
  .pocket-stack {{
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 6px;
    padding-bottom: 6px;
  }}
  .title-zh {{
    font-family: 'DisplaySong', 'Adobe Song Std', serif;
    font-size: 38px;
    line-height: 1.12;
    letter-spacing: 0.24em;
    color: #FAF2E6;
    text-shadow: 0 0 20px rgba(240, 200, 138, 0.30), 0 4px 14px rgba(10, 4, 8, 0.70);
    white-space: nowrap;
  }}
  .title-script {{
    font-family: 'CrimsonIt', Georgia, serif;
    font-style: italic;
    font-size: 27px;
    line-height: 1.12;
    letter-spacing: 0.04em;
    color: #EAB987;
    text-shadow: 0 0 16px rgba(234, 185, 135, 0.32), 0 3px 10px rgba(10, 4, 8, 0.65);
    white-space: nowrap;
  }}

  /* Delicate filigree rule cleanly below emblem (zero text overlap) */
  .emblem-filigree {{
    margin-top: 20px;
    width: 548px;
    height: 14px;
    display: flex; align-items: center; gap: 12px;
  }}
  .ef-line {{
    flex: 1; height: 1px;
    background: linear-gradient(90deg, rgba(228, 198, 142, 0.85), rgba(228, 198, 142, 0.32), rgba(228, 198, 142, 0));
    box-shadow: 0 0 8px rgba(228, 198, 142, 0.35);
  }}
  .ef-line.l {{
    width: 28px; flex: 0 0 28px;
    background: linear-gradient(90deg, rgba(228, 198, 142, 0.2), rgba(228, 198, 142, 0.88));
  }}
  .ef-diamond {{
    width: 7px; height: 7px;
    border: 1.2px solid #EBCFA0;
    background: #6B2A32;
    transform: rotate(45deg);
    box-shadow: 0 0 10px rgba(235, 207, 160, 0.55);
  }}

  /* Warm human-AI companion copy — zero corporate jargon, >= 16px */
  .copy-block {{
    margin-top: 22px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}
  .sub-1 {{
    font-family: 'BodySong', 'Adobe Song Std', serif;
    font-size: 21px;
    line-height: 1.5;
    letter-spacing: 0.04em;
    color: #F7EFE2;
    text-shadow: 0 2px 12px rgba(10, 4, 8, 0.65);
    white-space: nowrap;
  }}
  .sub-2 {{
    font-family: 'BodySong', 'Adobe Song Std', serif;
    font-size: 18px;
    line-height: 1.5;
    letter-spacing: 0.05em;
    color: #E4C38B;
    text-shadow: 0 0 12px rgba(228, 195, 139, 0.24), 0 2px 10px rgba(10, 4, 8, 0.60);
    white-space: nowrap;
  }}
</style>
</head>
<body>
<div class="canvas">
  <svg class="layer" viewBox="0 0 1280 640" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <radialGradient id="candleSpot" cx="30%" cy="44%" r="48%">
        <stop offset="0%" stop-color="#F7C996" stop-opacity="0.16"/>
        <stop offset="48%" stop-color="#A64B4A" stop-opacity="0.08"/>
        <stop offset="100%" stop-color="#140C10" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="frescoSky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#283854"/>
        <stop offset="48%" stop-color="#445C7E"/>
        <stop offset="78%" stop-color="#8B7C7E"/>
        <stop offset="100%" stop-color="#E6CCA4"/>
      </linearGradient>
      <linearGradient id="cardVelvet" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#351721"/>
        <stop offset="42%" stop-color="#1D141D"/>
        <stop offset="100%" stop-color="#141019"/>
      </linearGradient>
      <linearGradient id="drapeWine" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#6B242E"/>
        <stop offset="56%" stop-color="#47161E"/>
        <stop offset="100%" stop-color="#2A0C12"/>
      </linearGradient>
      <linearGradient id="moonFoil" x1="0.1" y1="0" x2="0.9" y2="1">
        <stop offset="0%" stop-color="#FFF7E2"/>
        <stop offset="42%" stop-color="#E7CA8E"/>
        <stop offset="100%" stop-color="#9A783F"/>
      </linearGradient>
      <radialGradient id="moonBloom" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="#FFF1CC" stop-opacity="0.58"/>
        <stop offset="42%" stop-color="#E6BE7C" stop-opacity="0.22"/>
        <stop offset="100%" stop-color="#E6BE7C" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="lightShaft" x1="0.5" y1="0" x2="0.2" y2="1">
        <stop offset="0%" stop-color="#FFF0CC" stop-opacity="0.24"/>
        <stop offset="62%" stop-color="#E8C988" stop-opacity="0.06"/>
        <stop offset="100%" stop-color="#E8C988" stop-opacity="0"/>
      </linearGradient>
      <radialGradient id="screenGlow" cx="50%" cy="50%" r="52%">
        <stop offset="0%" stop-color="#9AE0D4" stop-opacity="0.34"/>
        <stop offset="48%" stop-color="#E6C580" stop-opacity="0.20"/>
        <stop offset="100%" stop-color="#141826" stop-opacity="0"/>
      </radialGradient>
      <radialGradient id="screenSpill" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="#F6DFB6" stop-opacity="0.26"/>
        <stop offset="56%" stop-color="#E8BA84" stop-opacity="0.10"/>
        <stop offset="100%" stop-color="#E8BA84" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="handheldScreen" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#1B263B"/>
        <stop offset="100%" stop-color="#101522"/>
      </linearGradient>
      <linearGradient id="goldRim" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#FFF1D0" stop-opacity="0.92"/>
        <stop offset="50%" stop-color="#DCBC82" stop-opacity="0.72"/>
        <stop offset="100%" stop-color="#997242" stop-opacity="0.48"/>
      </linearGradient>
      <filter id="bloomSoft" x="-70%" y="-70%" width="240%" height="240%">
        <feGaussianBlur stdDeviation="5.5" result="b"/>
        <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
      <filter id="bloomWide" x="-90%" y="-90%" width="280%" height="280%">
        <feGaussianBlur stdDeviation="10.5" result="b"/>
        <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
      <clipPath id="cardClip">
        <rect x="{px}" y="{py}" width="{pw}" height="{ph}"/>
      </clipPath>
      <clipPath id="romanArchClip">
        <path d="M {arch_cx - arch_rx},{frieze_y} V {arch_top_y} A {arch_rx},{arch_rx} 0 0 1 {arch_cx + arch_rx},{arch_top_y} V {frieze_y} Z"/>
      </clipPath>
      <mask id="crescentMask">
        <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="white"/>
        <circle cx="{arch_cx + 20}" cy="202" r="50" fill="black"/>
      </mask>
    </defs>

    <!-- Soft warm candlelit halo behind left title emblem -->
    <rect width="1280" height="640" fill="url(#candleSpot)"/>

    <!-- Top & bottom fine antique-gold decorative gallery hairlines (RED And WHITE vibe, zero micro-text!) -->
    <line x1="28" y1="26" x2="1252" y2="26" stroke="#E4C68E" stroke-opacity="0.34" stroke-width="0.9"/>
    <line x1="28" y1="31" x2="1252" y2="31" stroke="#FAF2E6" stroke-opacity="0.12" stroke-width="0.6"/>
    <line x1="28" y1="609" x2="1252" y2="609" stroke="#FAF2E6" stroke-opacity="0.12" stroke-width="0.6"/>
    <line x1="28" y1="614" x2="1252" y2="614" stroke="#E4C68E" stroke-opacity="0.34" stroke-width="0.9"/>
    <!-- Subtle bottom filigree diamonds echoing RED And WHITE border -->
    <g transform="translate(360,614)">
      <polygon points="0,-4.5 4.5,0 0,4.5 -4.5,0" fill="#E4C68E" fill-opacity="0.72"/>
      <circle cx="-18" cy="0" r="1.6" fill="#E4C68E" fill-opacity="0.54"/>
      <circle cx="18" cy="0" r="1.6" fill="#E4C68E" fill-opacity="0.54"/>
    </g>

    <!-- Delicate ivory botanical blossom accent framing bottom-left & upper-right of title space (zero letter overlap) -->
    {_botanical_lily_accent(112, 558, scale=1.02, flip=1)}
    {_botanical_lily_accent(696, 184, scale=0.88, flip=-1)}

    <!-- Drifting warm golden ambient dust motes unifying left velvet field & right art card -->
    <g filter="url(#bloomSoft)">
      {_star4(182, 114, 6.5, "#FFE8BE", 0.72)}
      {_star4(668, 492, 7.5, "#F2C994", 0.68)}
      <circle cx="642" cy="116" r="1.8" fill="#FAF2E6" fill-opacity="0.48"/>
      <circle cx="718" cy="306" r="2.2" fill="#F2C892" fill-opacity="0.56"/>
      <circle cx="520" cy="542" r="1.8" fill="#FFE7BA" fill-opacity="0.44"/>
      <circle cx="290" cy="94" r="1.6" fill="#F6D4A6" fill-opacity="0.42"/>
      <circle cx="728" cy="518" r="1.7" fill="#FFE9BE" fill-opacity="0.50"/>
    </g>

    <!-- ==================== RIGHT ORNATE VERTICAL ART CARD ==================== -->
    <rect x="{px + 10}" y="{py + 12}" width="{pw}" height="{ph}" fill="#070306" fill-opacity="0.62"/>
    <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="url(#cardVelvet)"/>

    <g clip-path="url(#cardClip)">
      <!-- Subtle upper draped wine-velvet theatre valance -->
      <path d="M {px},{py} H {px + pw} V {py + 112} Q {px + pw * 0.78},{py + 64} {arch_cx},{py + 46} Q {px + pw * 0.22},{py + 64} {px},{py + 112} Z" fill="url(#drapeWine)"/>
      <path d="M {px},{py + 112} Q {px + pw * 0.22},{py + 64} {arch_cx},{py + 46} Q {px + pw * 0.78},{py + 64} {px + pw},{py + 112}" fill="none" stroke="#E4C68E" stroke-width="1.2" stroke-opacity="0.52"/>
      <g transform="translate({arch_cx},{py + 46})">
        <polygon points="0,-7 7,0 0,7 -7,0" fill="#6B242E" stroke="#EBCFA0" stroke-width="1.2"/>
        <circle cx="0" cy="0" r="2.0" fill="#FFF3D4"/>
      </g>

      <!-- Semicircular Roman Arch Twilight Window -->
      <path d="M {arch_cx - arch_rx},{frieze_y} V {arch_top_y} A {arch_rx},{arch_rx} 0 0 1 {arch_cx + arch_rx},{arch_top_y} V {frieze_y} Z"
            fill="url(#frescoSky)"/>

      <g clip-path="url(#romanArchClip)">
        <ellipse cx="{arch_cx}" cy="{frieze_y - 8}" rx="206" ry="92" fill="#F8E5C2" fill-opacity="0.34"/>
        <!-- Volumetric moonlight shafts streaming softly toward the handheld -->
        <polygon points="{arch_cx + 46},154 {arch_cx + 100},188 {arch_cx - 46},{frieze_y} {arch_cx - 148},{frieze_y}" fill="url(#lightShaft)"/>
        <polygon points="{arch_cx + 14},150 {arch_cx + 46},172 {arch_cx - 108},{frieze_y} {arch_cx - 178},{frieze_y}" fill="url(#lightShaft)" opacity="0.65"/>

        <!-- Celestial astrolabe rings -->
        <circle cx="{arch_cx}" cy="232" r="142" fill="none" stroke="#FAF2E6" stroke-opacity="0.24" stroke-width="0.75"/>
        <circle cx="{arch_cx}" cy="232" r="112" fill="none" stroke="#EBCFA0" stroke-opacity="0.40" stroke-width="0.95" stroke-dasharray="3 5"/>
        <circle cx="{arch_cx}" cy="232" r="78" fill="none" stroke="#EBCFA0" stroke-opacity="0.48" stroke-width="0.85"/>
        <ellipse cx="{arch_cx}" cy="232" rx="152" ry="52" transform="rotate(-18 {arch_cx} 232)" fill="none" stroke="#FAF2E6" stroke-opacity="0.28" stroke-width="0.75"/>
        {rays}

        <!-- Volumetric moonlight bloom + transparent-cutout gilded crescent -->
        <circle cx="{arch_cx + 40}" cy="212" r="118" fill="url(#moonBloom)"/>
        <g filter="url(#bloomSoft)">
          <circle cx="{arch_cx + 40}" cy="212" r="56" fill="url(#moonFoil)" mask="url(#crescentMask)"/>
        </g>

        <!-- Glowing flare star & dust motes inside arch -->
        <g filter="url(#bloomSoft)">
          {_flare_star(arch_cx - 38, 204, 15, "#FFF9EB", 0.96)}
          {_star4(arch_cx + 88, 174, 8.5, "#FFF1CF", 0.90)}
          {_star4(arch_cx - 102, 260, 7.5, "#FFF8E8", 0.80)}
          <circle cx="{arch_cx - 66}" cy="150" r="2.2" fill="#FFF3D2" fill-opacity="0.78"/>
          <circle cx="{arch_cx + 12}" cy="142" r="1.8" fill="#FAF2E6" fill-opacity="0.74"/>
          <circle cx="{arch_cx + 114}" cy="248" r="2.0" fill="#FFECC0" fill-opacity="0.70"/>
        </g>

        <!-- Warm spill glow behind illuminated handheld -->
        <ellipse cx="{arch_cx}" cy="390" rx="142" ry="88" fill="url(#screenSpill)"/>

        <!-- Minimalist Art-Deco ivory-and-gold handheld -->
        <g transform="translate({arch_cx}, 394)">
          <rect x="-126" y="74" width="252" height="22" fill="#E9DFCE"/>
          <rect x="-126" y="92" width="252" height="4" fill="#180F14" fill-opacity="0.28"/>
          <rect x="-112" y="60" width="224" height="14" fill="#F8F1E4"/>
          <rect x="-112" y="60" width="224" height="2" fill="#DFBE82" fill-opacity="0.88"/>

          <rect x="-94" y="-52" width="188" height="116" rx="12" fill="#10090E" fill-opacity="0.36"/>
          <rect x="-94" y="-56" width="188" height="116" rx="12" fill="#F7F0E4" stroke="#22171D" stroke-width="1.4"/>
          <rect x="-86" y="-48" width="172" height="100" rx="7" fill="none" stroke="#CFA96B" stroke-width="1.2"/>

          <rect x="-56" y="-38" width="112" height="80" rx="3" fill="url(#handheldScreen)"/>
          <rect x="-56" y="-38" width="112" height="80" rx="3" fill="url(#screenGlow)"/>
          <rect x="-51" y="-33" width="102" height="70" rx="2" fill="none" stroke="#EBCFA0" stroke-opacity="0.62" stroke-width="0.85"/>
          <line x1="-51" y1="2" x2="51" y2="2" stroke="#EBCFA0" stroke-opacity="0.28" stroke-width="0.65"/>
          <line x1="0" y1="-33" x2="0" y2="37" stroke="#EBCFA0" stroke-opacity="0.28" stroke-width="0.65"/>
          <circle cx="0" cy="2" r="20" fill="none" stroke="#B6E3DA" stroke-opacity="0.54" stroke-width="0.95"/>
          <g filter="url(#bloomWide)">
            {_star4(0, 2, 13.5, "#FFF9EA", 0.98)}
          </g>
          <circle cx="0" cy="2" r="2.7" fill="#7C2E35"/>

          <path d="M -79,2 H -63 M -71,-6 V 10" stroke="#2A1C22" stroke-width="4.2" stroke-linecap="square"/>
          <path d="M -79,2 H -63 M -71,-6 V 10" stroke="#CAA466" stroke-width="1.05" stroke-linecap="square"/>
          <polygon points="71,-10 76,-5 71,0 66,-5" fill="#7C2E35"/>
          <polygon points="71,6 76,11 71,16 66,11" fill="#3B5373"/>
          <circle cx="64" cy="3" r="2.2" fill="#CAA466"/>
          <circle cx="78" cy="3" r="2.2" fill="#CAA466"/>
        </g>
      </g>

      <!-- Specular antique-gold arch molding -->
      <path d="M {arch_cx - arch_rx},{frieze_y} V {arch_top_y} A {arch_rx},{arch_rx} 0 0 1 {arch_cx + arch_rx},{arch_top_y} V {frieze_y}"
            fill="none" stroke="url(#goldRim)" stroke-width="1.75"/>
      <path d="M {arch_cx - arch_rx - 8},{frieze_y} V {arch_top_y} A {arch_rx + 8},{arch_rx + 8} 0 0 1 {arch_cx + arch_rx + 8},{arch_top_y} V {frieze_y}"
            fill="none" stroke="#FAF2E6" stroke-width="0.65" stroke-opacity="0.28"/>

      <!-- Bottom inlaid mosaic frieze -->
      <line x1="{px}" y1="{frieze_y}" x2="{px + pw}" y2="{frieze_y}" stroke="#E4C68E" stroke-width="1.5"/>
      {mosaic}
    </g>

    <!-- Ornate double antique-gold frame & corner filigree brackets -->
    <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="none" stroke="url(#goldRim)" stroke-width="1.45"/>
    <rect x="{px + 6}" y="{py + 6}" width="{pw - 12}" height="{ph - 12}" fill="none" stroke="#FAF2E6" stroke-opacity="0.22" stroke-width="0.6"/>
    {brackets_svg}
  </svg>

  <!-- Left Interlocked RED-and-WHITE Style Title Emblem + Romance Copy -->
  <div class="hero-left">
    <div class="emblem-box">
      <div class="emblem-row1">
        <span class="foil-word title-r1" data-chk="CYBER">CYBER</span>
        <div class="pocket-stack">
          <span class="title-zh" data-chk="赛博掌机">赛博掌机</span>
          <span class="title-script" data-chk="with_You">with You</span>
        </div>
      </div>
      <span class="foil-word title-r2" data-chk="HANDHELD">HANDHELD</span>
    </div>

    <div class="emblem-filigree">
      <span class="ef-line l"></span>
      <span class="ef-diamond"></span>
      <span class="ef-line"></span>
    </div>

    <div class="copy-block">
      <div class="sub-1" data-chk="sub_1">在电脑里为小机留一台模拟器，让他自己看屏打游戏</div>
      <div class="sub-2" data-chk="sub_2">献给没有多余备用机、却想给 AI 恋人一方小世界的你</div>
    </div>
  </div>

  <!-- Tactile cold-press cotton rag paper texture + fibers + soft vignette -->
  <canvas id="paperRelief" class="layer paper-relief" width="1280" height="640"></canvas>
  <canvas id="paperFibers" class="layer paper-fibers" width="1280" height="640"></canvas>
  <div class="layer vignette"></div>
</div>

<script>
(() => {{
  let seed = 20261229;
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
      const slope = (hL - hR) * 0.85 + (hU - hD) * 0.85;
      const mottle = (height[idx] - 0.44) * 32;
      const v = Math.min(255, Math.max(0, 128 + slope * 62 + mottle));
      const p = idx * 4;
      d[p] = Math.min(255, v + 6);
      d[p + 1] = Math.min(255, v + 2);
      d[p + 2] = Math.max(0, v - 3);
      d[p + 3] = 255;
    }}
  }}
  octx.putImageData(img, 0, 0);
  const pctx = document.getElementById('paperRelief').getContext('2d');
  pctx.imageSmoothingEnabled = true;
  pctx.drawImage(off, 0, 0, W, H);

  const fctx = document.getElementById('paperFibers').getContext('2d');
  for (let i = 0; i < 780; i++) {{
    const x = rand() * W, y = rand() * H;
    const len = 8 + rand() * 32;
    const ang = rand() * Math.PI;
    const cpx = x + Math.cos(ang + 0.35) * len * 0.5;
    const cpy = y + Math.sin(ang + 0.35) * len * 0.5;
    const ex = x + Math.cos(ang) * len, ey = y + Math.sin(ang) * len;
    fctx.strokeStyle = rand() < 0.70
      ? `rgba(250, 240, 224, ${{0.028 + rand() * 0.05}})`
      : `rgba(232, 198, 134, ${{0.035 + rand() * 0.055}})`;
    fctx.lineWidth = 0.45 + rand() * 0.5;
    fctx.beginPath();
    fctx.moveTo(x, y);
    fctx.quadraticCurveTo(cpx, cpy, ex, ey);
    fctx.stroke();
  }}
  for (let i = 0; i < 420; i++) {{
    const x = rand() * W, y = rand() * H;
    const r = 0.45 + rand() * 1.1;
    fctx.fillStyle = rand() < 0.55
      ? `rgba(255, 244, 220, ${{0.05 + rand() * 0.11}})`
      : `rgba(234, 185, 135, ${{0.06 + rand() * 0.12}})`;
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
            metrics = page.evaluate(
                """() => {
                    const els = [...document.querySelectorAll('[data-chk]')];
                    const rects = els.map(el => {
                        const r = el.getBoundingClientRect();
                        return { name: el.dataset.chk, size: parseFloat(getComputedStyle(el).fontSize),
                                 l: r.left, r: r.right, t: r.top, b: r.bottom };
                    });
                    const collisions = [];
                    for (let i = 0; i < rects.length; i++) {
                        for (let j = i + 1; j < rects.length; j++) {
                            const a = rects[i], b = rects[j];
                            const ox = Math.min(a.r, b.r) - Math.max(a.l, b.l);
                            const oy = Math.min(a.b, b.b) - Math.max(a.t, b.t);
                            if (ox > 0.5 && oy > 0.5) {
                                collisions.push(`${a.name} <-> ${b.name} (${ox.toFixed(1)}x${oy.toFixed(1)}px)`);
                            }
                        }
                    }
                    return { rects, collisions };
                }"""
            )
            page.wait_for_timeout(160)
            page.screenshot(path=str(out_path), full_page=False)
            browser.close()
        print(f"Rendered [red-white-romance] -> {out_path} ({out_path.stat().st_size} bytes)")
        print("Loaded fonts:", sorted(set(loaded)))
        for r in metrics["rects"]:
            print(f"  {r['name']:10s} font={r['size']:.0f}px box=({r['l']:.0f},{r['t']:.0f})-({r['r']:.0f},{r['b']:.0f})")
        print(f"OVERLAP_CHECK: {len(metrics['collisions'])} collisions", metrics["collisions"])
        if metrics["collisions"]:
            raise RuntimeError("Text overlap detected: " + "; ".join(metrics["collisions"]))
        min_sz = min(r["size"] for r in metrics["rects"])
        if min_sz < 16:
            raise RuntimeError(f"Font size below 16px floor: {min_sz}")
    finally:
        tmp_path.unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()
    render(pathlib.Path(args.out))


if __name__ == "__main__":
    main()
