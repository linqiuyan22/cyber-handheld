"""Render museum-grade weathered velvet-and-gold GitHub cover (1280x640 @ 2x = 2560x1280).

Two-stage pure-code fine-art pipeline (strictly zero AI image generation, zero hardcoded user paths):
  1. Sculpted SVG + CSS render via Playwright with automated layout checks:
       - Unified left column grid (x = 88..635, exact 547px width).
       - Zero pairwise text collisions & every font >= 16px.
       - Right-edge alignment delta <= 4px.
       - Burnished metallic gold-leaf typography, 3D sculpted ivory-and-brass astrolabe handheld,
         wine-velvet curtain folds with gold fringe, subtle drifting carmine petals & bokeh embers.
  2. Native 2560x1280 NumPy/OpenCV fine-art post-production pass:
       - Multi-scale weathered mineral fresco patina (stronger on card/arch/mosaic/edges, gentler over text).
       - Subtle antique gold-leaf dust flakes & mineral speckle.
       - 3-scale optical halation bloom (sigma = 6 / 22 / 68px) on specular highlights.
       - Native cold-press cotton rag paper directional tooth & subtle warm film grain.
       - Organic antique print edge-burn vignette & velvet S-curve color grading.
"""
from __future__ import annotations

import argparse
import base64
import math
import os
import pathlib
import tempfile
from typing import Optional

import cv2
import numpy as np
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


def _flare_star(cx: float, cy: float, r: float, color: str = "#FFF9EB", op: float = 0.96) -> str:
    return (
        _star4(cx, cy, r, color, op)
        + f'<line x1="{cx - r * 2.4:.1f}" y1="{cy:.1f}" x2="{cx + r * 2.4:.1f}" y2="{cy:.1f}" '
          f'stroke="{color}" stroke-opacity="{op * 0.42:.2f}" stroke-width="0.9"/>'
        + f'<line x1="{cx:.1f}" y1="{cy - r * 2.4:.1f}" x2="{cx:.1f}" y2="{cy + r * 2.4:.1f}" '
          f'stroke="{color}" stroke-opacity="{op * 0.42:.2f}" stroke-width="0.9"/>'
    )


def _compass_rays(cx: float, cy: float, r_in: float, r_out_maj: float, r_out_min: float) -> str:
    parts = []
    for i in range(16):
        ang = math.radians(i * 22.5)
        r_out = r_out_maj if i % 4 == 0 else (r_out_min if i % 2 == 0 else r_out_min * 0.62)
        x1, y1 = cx + math.cos(ang) * r_in, cy + math.sin(ang) * r_in
        x2, y2 = cx + math.cos(ang) * r_out, cy + math.sin(ang) * r_out
        sw = 0.95 if i % 4 == 0 else 0.55
        op = 0.58 if i % 4 == 0 else 0.30
        parts.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#EED4A6" stroke-opacity="{op}" stroke-width="{sw}"/>')
    return "\n".join(parts)


def _mosaic_frieze(x: float, y: float, w: float, h: float, cols: int, rows: int) -> str:
    palette = ["#EFE2CA", "#D9B273", "#405575", "#293850", "#6B242D", "#1A1016", "#A47B46"]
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
            parts.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{cw:.1f}" height="{ch:.1f}" fill="none" stroke="#140B10" stroke-width="1.0" stroke-opacity="0.68"/>')
    return "\n".join(parts)


def _corner_filigree(x: float, y: float, sx: int, sy: int, size: float = 34.0) -> str:
    return f"""
    <g transform="translate({x},{y}) scale({sx},{sy})">
      <path d="M 0,{size:.1f} V 0 H {size:.1f}" fill="none" stroke="#E6C78E" stroke-width="1.4" stroke-opacity="0.86"/>
      <path d="M 6,{size * 0.72:.1f} C 6,{size * 0.30:.1f} {size * 0.30:.1f},6 {size * 0.72:.1f},6" fill="none" stroke="#E6C78E" stroke-width="0.9" stroke-opacity="0.60"/>
      <polygon points="0,-4.2 4.2,0 0,4.2 -4.2,0" fill="#6E222D" stroke="#F0D39F" stroke-width="1.1" transform="translate(8,8)"/>
      <circle cx="{size:.1f}" cy="0" r="1.6" fill="#FFECC4" fill-opacity="0.85"/>
      <circle cx="0" cy="{size:.1f}" r="1.6" fill="#FFECC4" fill-opacity="0.85"/>
    </g>
    """


def _curtain_folds_and_fringe(px: float, py: float, pw: float, arch_cx: float) -> str:
    """Sculpted wine-velvet theatre curtain folds & delicate gold fringe tassels echoing RED And WHITE."""
    parts = []
    # Main layered deep wine curtain shape
    parts.append(
        f'<path d="M {px},{py} H {px + pw} V {py + 124} '
        f'Q {px + pw * 0.78},{py + 68} {arch_cx},{py + 48} '
        f'Q {px + pw * 0.22},{py + 68} {px},{py + 124} Z" fill="url(#drapeWine)"/>'
    )
    # Sculpted curved velvet highlight/shadow folds converging toward corners
    for i in range(5):
        t = i / 4.0
        xl = px + t * (arch_cx - px - 12)
        yl = py + 114 - t * 62
        xr = px + pw - t * (px + pw - arch_cx - 12)
        yr = yl
        op = 0.28 - t * 0.04
        parts.append(
            f'<path d="M {xl:.1f},{py} Q {xl + 16:.1f},{yl - 18:.1f} {xl + 3:.1f},{yl + 6:.1f}" '
            f'fill="none" stroke="#1C060A" stroke-width="{9 - i * 1.1:.1f}" stroke-opacity="{op:.2f}"/>'
        )
        parts.append(
            f'<path d="M {xl + 7:.1f},{py} Q {xl + 21:.1f},{yl - 18:.1f} {xl + 9:.1f},{yl + 5:.1f}" '
            f'fill="none" stroke="#B64E54" stroke-width="2.2" stroke-opacity="0.18"/>'
        )
        parts.append(
            f'<path d="M {xr:.1f},{py} Q {xr - 16:.1f},{yr - 18:.1f} {xr - 3:.1f},{yr + 6:.1f}" '
            f'fill="none" stroke="#1C060A" stroke-width="{9 - i * 1.1:.1f}" stroke-opacity="{op:.2f}"/>'
        )
        parts.append(
            f'<path d="M {xr - 7:.1f},{py} Q {xr - 21:.1f},{yr - 18:.1f} {xr - 9:.1f},{yr + 5:.1f}" '
            f'fill="none" stroke="#B64E54" stroke-width="2.2" stroke-opacity="0.18"/>'
        )
    # Crisp gilded scalloped trim line + subtle gold fringe drops
    parts.append(
        f'<path d="M {px},{py + 124} Q {px + pw * 0.22},{py + 68} {arch_cx},{py + 48} '
        f'Q {px + pw * 0.78},{py + 68} {px + pw},{py + 124}" fill="none" stroke="#E8CB92" stroke-width="1.5" stroke-opacity="0.72"/>'
    )
    for side in (-1, 1):
        for s in range(1, 12):
            u = s / 12.0
            # Quadratic bezier from (arch_cx, py+48) to corner (arch_cx + side*pw/2, py+124)
            p0 = (arch_cx, py + 48)
            p1 = (arch_cx + side * pw * 0.28, py + 68)
            p2 = (arch_cx + side * pw * 0.5, py + 124)
            bx = (1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * p1[0] + u ** 2 * p2[0]
            by = (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * p1[1] + u ** 2 * p2[1]
            tlen = 7 + (s % 2) * 3.5
            parts.append(
                f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{bx:.1f}" y2="{by + tlen:.1f}" '
                f'stroke="#E2BF80" stroke-width="0.95" stroke-opacity="0.58"/>'
            )
            parts.append(f'<circle cx="{bx:.1f}" cy="{by + tlen:.1f}" r="1.2" fill="#F8E2B4" fill-opacity="0.68"/>')
    # Central crown jewel clasp
    parts.append(
        f'<g transform="translate({arch_cx},{py + 48})">'
        f'<polygon points="0,-9 8.5,0 0,9 -8.5,0" fill="#7D2230" stroke="#F4D8A4" stroke-width="1.3"/>'
        f'<circle cx="0" cy="0" r="2.4" fill="#FFF4D8"/>'
        f'</g>'
    )
    return "\n".join(parts)


def _drifting_petals_and_embers() -> str:
    """Sparse peripheral dark-carmine velvet petals & soft warm embers (clear of text legibility zone)."""
    petals = [
        (54, 108, 9, 4.2, -28, "#8E2836", 0.56),
        (114, 548, 8, 3.8, 34, "#7B202E", 0.52),
        (246, 566, 6.5, 3.0, -18, "#B4564E", 0.44),
        (706, 118, 9, 4.0, 22, "#922A38", 0.58),
        (686, 466, 7.5, 3.4, -36, "#7A1F2C", 0.50),
        (730, 560, 6.5, 3.0, 14, "#B86054", 0.42),
        (1240, 210, 7.0, 3.2, -20, "#9E3640", 0.46),
        (60, 368, 6.0, 2.8, 42, "#862634", 0.40),
    ]
    out = []
    for x, y, w, h, rot, col, op in petals:
        out.append(
            f'<g transform="translate({x},{y}) rotate({rot})">'
            f'<path d="M {-w},0 Q 0,{-h * 1.4} {w},0 Q 0,{h * 1.2} {-w},0 Z" fill="{col}" fill-opacity="{op}"/>'
            f'</g>'
        )
    embers = [
        (672, 96, 2.1, "#FFE8BE", 0.65),
        (722, 294, 2.4, "#F5CA92", 0.72),
        (716, 412, 1.8, "#FFF2D6", 0.58),
        (668, 536, 1.9, "#F6C88C", 0.60),
        (178, 558, 1.7, "#FFE8BC", 0.48),
        (468, 76, 1.6, "#F8D8A6", 0.46),
        (586, 526, 2.0, "#F2C28B", 0.52),
    ]
    for x, y, r, col, op in embers:
        out.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{col}" fill-opacity="{op}"/>')
    return "\n".join(out)


def _render_html(font_css: str) -> str:
    px, py, pw, ph = 758, 52, 456, 536
    frieze_h = 100
    frieze_y = py + ph - frieze_h  # 488
    arch_cx = px + pw / 2  # 986
    arch_rx = 178
    arch_top_y = py + 236  # springline 288 -> apex 110

    mosaic = _mosaic_frieze(px, frieze_y, pw, frieze_h, cols=8, rows=2)
    rays = _compass_rays(arch_cx, 232, 30, 146, 94)
    curtain = _curtain_folds_and_fringe(px, py, pw, arch_cx)
    petals = _drifting_petals_and_embers()

    outer_corners = "\n".join([
        _corner_filigree(28, 28, 1, 1, 32),
        _corner_filigree(1252, 28, -1, 1, 32),
        _corner_filigree(28, 612, 1, -1, 32),
        _corner_filigree(1252, 612, -1, -1, 32),
    ])
    card_corners = "\n".join([
        _corner_filigree(px - 8, py - 8, 1, 1, 24),
        _corner_filigree(px + pw + 8, py - 8, -1, 1, 24),
        _corner_filigree(px - 8, py + ph + 8, 1, -1, 24),
        _corner_filigree(px + pw + 8, py + ph + 8, -1, -1, 24),
    ])

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1280px; height: 640px; overflow: hidden;
    background: #0F070B;
    color: #FAF2E6;
    -webkit-font-smoothing: antialiased;
    -moz-osx-font-smoothing: grayscale;
  }}
  .canvas {{
    position: relative;
    width: 1280px; height: 640px; overflow: hidden;
    background:
      radial-gradient(ellipse 680px 480px at 28% 42%, rgba(162, 64, 62, 0.30) 0%, rgba(78, 22, 34, 0.22) 42%, transparent 76%),
      radial-gradient(ellipse 560px 400px at 78% 28%, rgba(235, 194, 124, 0.22) 0%, transparent 70%),
      radial-gradient(ellipse 460px 340px at 12% 90%, rgba(92, 32, 46, 0.28) 0%, transparent 72%),
      linear-gradient(128deg, #0D0609 0%, #241017 44%, #1A0E16 78%, #0E080D 100%);
  }}
  .layer {{ position: absolute; inset: 0; width: 1280px; height: 640px; pointer-events: none; }}

  /* Strict unified left column grid: x = 88 .. 635 (width = 547px) */
  .hero-left {{
    position: absolute;
    left: 88px; top: 156px; width: 547px;
    z-index: 6;
    display: flex;
    flex-direction: column;
    align-items: stretch;
  }}
  .emblem-row1 {{
    display: flex;
    align-items: stretch;
    justify-content: space-between;
    width: 100%;
  }}
  /* Burnished multi-band metallic gold-leaf gradient + chiseled relief shadow */
  .foil-word {{
    font-family: 'GloockSerif', Georgia, serif;
    font-weight: 400;
    line-height: 0.90;
    letter-spacing: 0.02em;
    background: linear-gradient(
      168deg,
      #FFFDF6 0%,
      #F9E8C4 28%,
      #DBAA63 54%,
      #BE8452 74%,
      #F0CE91 100%
    );
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    filter:
      drop-shadow(0 2px 0 rgba(26, 9, 13, 0.95))
      drop-shadow(0 7px 18px rgba(6, 2, 4, 0.85))
      drop-shadow(0 0 18px rgba(235, 188, 122, 0.24));
    white-space: nowrap;
  }}
  .title-r1 {{ font-size: 92px; }}
  .title-r2 {{
    font-size: 92px;
    margin-top: 12px;
    width: fit-content;
  }}
  .pocket-stack {{
    display: flex;
    flex-direction: column;
    align-items: flex-end;
    justify-content: space-between;
    text-align: right;
    padding: 8px 0 4px;
  }}
  .title-zh {{
    font-family: 'DisplaySong', 'Adobe Song Std', serif;
    font-size: 30px;
    line-height: 1.08;
    letter-spacing: 0.18em;
    margin-right: -0.02em;
    color: #FBF3E7;
    text-shadow: 0 2px 0 rgba(26, 9, 13, 0.90), 0 0 20px rgba(240, 198, 136, 0.34), 0 5px 14px rgba(8, 3, 6, 0.78);
    white-space: nowrap;
  }}
  .title-script {{
    font-family: 'CrimsonIt', Georgia, serif;
    font-style: italic;
    font-size: 23px;
    line-height: 1.05;
    letter-spacing: 0.04em;
    margin-right: 0;
    color: #EFC28F;
    text-shadow: 0 1px 0 rgba(26, 9, 13, 0.85), 0 0 16px rgba(239, 194, 143, 0.38), 0 4px 12px rgba(8, 3, 6, 0.72);
    white-space: nowrap;
  }}

  .emblem-filigree {{
    margin-top: 22px;
    width: 100%;
    height: 14px;
    display: flex; align-items: center; gap: 12px;
  }}
  .ef-line {{
    flex: 1; height: 1px;
    background: linear-gradient(90deg, rgba(232, 200, 140, 0.90), rgba(232, 200, 140, 0.32));
    box-shadow: 0 0 8px rgba(232, 200, 140, 0.38);
  }}
  .ef-line.l {{
    width: 28px; flex: 0 0 28px;
    background: linear-gradient(90deg, rgba(232, 200, 140, 0.28), rgba(232, 200, 140, 0.92));
  }}
  .ef-diamond {{
    width: 7.5px; height: 7.5px;
    border: 1.2px solid #F2D7A4;
    background: #7A2330;
    transform: rotate(45deg);
    box-shadow: 0 0 12px rgba(242, 215, 164, 0.65);
  }}

  .copy-block {{
    margin-top: 22px;
    width: 100%;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }}
  .sub-1 {{
    font-family: 'BodySong', 'Adobe Song Std', serif;
    font-size: 19px;
    line-height: 1.5;
    letter-spacing: 0.02em;
    color: #FAF2E6;
    text-shadow: 0 2px 12px rgba(8, 3, 6, 0.78);
    white-space: nowrap;
  }}
  .sub-2 {{
    font-family: 'BodySong', 'Adobe Song Std', serif;
    font-size: 17px;
    line-height: 1.5;
    letter-spacing: 0.02em;
    color: #EBC88E;
    text-shadow: 0 0 12px rgba(235, 200, 142, 0.26), 0 2px 10px rgba(8, 3, 6, 0.72);
    white-space: nowrap;
  }}
</style>
</head>
<body>
<div class="canvas">
  <svg class="layer" viewBox="0 0 1280 640" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <radialGradient id="candleSpot" cx="28%" cy="44%" r="46%">
        <stop offset="0%" stop-color="#F7C48B" stop-opacity="0.20"/>
        <stop offset="48%" stop-color="#A63F40" stop-opacity="0.10"/>
        <stop offset="100%" stop-color="#0F070B" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="frescoSky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#22314A"/>
        <stop offset="46%" stop-color="#3E5678"/>
        <stop offset="76%" stop-color="#8C7775"/>
        <stop offset="100%" stop-color="#E7C89B"/>
      </linearGradient>
      <linearGradient id="cardVelvet" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#361420"/>
        <stop offset="42%" stop-color="#1C1119"/>
        <stop offset="100%" stop-color="#120C14"/>
      </linearGradient>
      <linearGradient id="drapeWine" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#762230"/>
        <stop offset="52%" stop-color="#4A121C"/>
        <stop offset="100%" stop-color="#26080E"/>
      </linearGradient>
      <linearGradient id="moonFoil" x1="0.1" y1="0" x2="0.9" y2="1">
        <stop offset="0%" stop-color="#FFF9E8"/>
        <stop offset="38%" stop-color="#EAC988"/>
        <stop offset="76%" stop-color="#C4934E"/>
        <stop offset="100%" stop-color="#8E642E"/>
      </linearGradient>
      <radialGradient id="moonBloom" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="#FFF3D2" stop-opacity="0.62"/>
        <stop offset="44%" stop-color="#E8BC76" stop-opacity="0.24"/>
        <stop offset="100%" stop-color="#E8BC76" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="lightShaft" x1="0.5" y1="0" x2="0.2" y2="1">
        <stop offset="0%" stop-color="#FFF0CC" stop-opacity="0.28"/>
        <stop offset="62%" stop-color="#E8C988" stop-opacity="0.07"/>
        <stop offset="100%" stop-color="#E8C988" stop-opacity="0"/>
      </linearGradient>
      <!-- Sculpted 3D antique ivory & brushed brass handheld gradients -->
      <linearGradient id="bodyIvory" x1="0.15" y1="0" x2="0.85" y2="1">
        <stop offset="0%" stop-color="#FFFBF1"/>
        <stop offset="36%" stop-color="#EFE3CC"/>
        <stop offset="78%" stop-color="#D7C3A1"/>
        <stop offset="100%" stop-color="#B99F78"/>
      </linearGradient>
      <linearGradient id="brassBevel" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#FFF0CE"/>
        <stop offset="42%" stop-color="#CFA560"/>
        <stop offset="78%" stop-color="#8C6530"/>
        <stop offset="100%" stop-color="#DFBC7A"/>
      </linearGradient>
      <linearGradient id="screenGlass" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#1E2C47"/>
        <stop offset="52%" stop-color="#121A2C"/>
        <stop offset="100%" stop-color="#0A0F1B"/>
      </linearGradient>
      <linearGradient id="glassSheen" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.22"/>
        <stop offset="35%" stop-color="#FFEEC8" stop-opacity="0.06"/>
        <stop offset="52%" stop-color="#FFFFFF" stop-opacity="0"/>
      </linearGradient>
      <radialGradient id="astrolabeOrb" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="#FFF9E6" stop-opacity="0.85"/>
        <stop offset="34%" stop-color="#8DE0D2" stop-opacity="0.46"/>
        <stop offset="68%" stop-color="#DFB26A" stop-opacity="0.20"/>
        <stop offset="100%" stop-color="#11192A" stop-opacity="0"/>
      </radialGradient>
      <radialGradient id="screenSpill" cx="50%" cy="50%" r="50%">
        <stop offset="0%" stop-color="#F6DFB6" stop-opacity="0.30"/>
        <stop offset="56%" stop-color="#E8BA84" stop-opacity="0.12"/>
        <stop offset="100%" stop-color="#E8BA84" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="pedestalTop" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#FFF8EC"/>
        <stop offset="100%" stop-color="#DECBB0"/>
      </linearGradient>
      <linearGradient id="pedestalBase" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stop-color="#BFA988"/>
        <stop offset="35%" stop-color="#EFE4D1"/>
        <stop offset="70%" stop-color="#DFCEB4"/>
        <stop offset="100%" stop-color="#A68D6A"/>
      </linearGradient>
      <linearGradient id="goldRim" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#FFF2D4" stop-opacity="0.96"/>
        <stop offset="50%" stop-color="#D9B678" stop-opacity="0.76"/>
        <stop offset="100%" stop-color="#946B38" stop-opacity="0.52"/>
      </linearGradient>
      <filter id="bloomSoft" x="-70%" y="-70%" width="240%" height="240%">
        <feGaussianBlur stdDeviation="5.5" result="b"/>
        <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
      <filter id="bloomWide" x="-90%" y="-90%" width="280%" height="280%">
        <feGaussianBlur stdDeviation="10" result="b"/>
        <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
      </filter>
      <clipPath id="cardClip">
        <rect x="{px}" y="{py}" width="{pw}" height="{ph}"/>
      </clipPath>
      <clipPath id="romanArchClip">
        <path d="M {arch_cx - arch_rx},{frieze_y} V {arch_top_y} A {arch_rx},{arch_rx} 0 0 1 {arch_cx + arch_rx},{arch_top_y} V {frieze_y} Z"/>
      </clipPath>
      <clipPath id="screenClip">
        <rect x="-54" y="-36" width="108" height="76" rx="4"/>
      </clipPath>
      <mask id="crescentMask">
        <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="white"/>
        <circle cx="{arch_cx + 20}" cy="204" r="50" fill="black"/>
      </mask>
    </defs>

    <!-- Subtle engraved celestial background rings fading into dark velvet (mystery & depth!) -->
    <g opacity="0.11" stroke="#E8C78E" fill="none">
      <circle cx="348" cy="296" r="244" stroke-width="1.0" stroke-dasharray="4 8"/>
      <circle cx="348" cy="296" r="286" stroke-width="0.7"/>
      <ellipse cx="348" cy="296" rx="310" ry="118" transform="rotate(-14 348 296)" stroke-width="0.8"/>
    </g>

    <rect width="1280" height="640" fill="url(#candleSpot)"/>

    <!-- Cohesive full museum perimeter frame with anchored corner filigree -->
    <rect x="28" y="28" width="1224" height="584" fill="none" stroke="#E6C78E" stroke-opacity="0.32" stroke-width="0.95"/>
    <rect x="34" y="34" width="1212" height="572" fill="none" stroke="#FAF2E6" stroke-opacity="0.12" stroke-width="0.6"/>
    {outer_corners}

    <g transform="translate(362,612)">
      <polygon points="0,-4.8 4.8,0 0,4.8 -4.8,0" fill="#7A2330" stroke="#E8CA92" stroke-width="1.1"/>
      <circle cx="-18" cy="0" r="1.6" fill="#E8CA92" fill-opacity="0.62"/>
      <circle cx="18" cy="0" r="1.6" fill="#E8CA92" fill-opacity="0.62"/>
    </g>

    <!-- Subtle vertical divider midway between left column (x=635) and right card (x=758) -->
    <line x1="696" y1="84" x2="696" y2="556" stroke="#E6C78E" stroke-opacity="0.20" stroke-width="0.8"/>

    <!-- Sparse peripheral drifting carmine petals & warm bokeh embers -->
    <g filter="url(#bloomSoft)">{petals}</g>

    <!-- ==================== RIGHT ORNATE VERTICAL ART CARD ==================== -->
    <rect x="{px + 10}" y="{py + 12}" width="{pw}" height="{ph}" fill="#060205" fill-opacity="0.68"/>
    <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="url(#cardVelvet)"/>

    <g clip-path="url(#cardClip)">
      <!-- Sculpted wine-velvet theatre curtain folds & gold fringe tassels -->
      {curtain}

      <!-- Semicircular Roman Arch Twilight Window -->
      <path d="M {arch_cx - arch_rx},{frieze_y} V {arch_top_y} A {arch_rx},{arch_rx} 0 0 1 {arch_cx + arch_rx},{arch_top_y} V {frieze_y} Z"
            fill="url(#frescoSky)"/>

      <g clip-path="url(#romanArchClip)">
        <ellipse cx="{arch_cx}" cy="{frieze_y - 6}" rx="208" ry="94" fill="#F8E2BA" fill-opacity="0.38"/>
        <polygon points="{arch_cx + 46},154 {arch_cx + 102},188 {arch_cx - 46},{frieze_y} {arch_cx - 148},{frieze_y}" fill="url(#lightShaft)"/>
        <polygon points="{arch_cx + 14},150 {arch_cx + 48},172 {arch_cx - 108},{frieze_y} {arch_cx - 178},{frieze_y}" fill="url(#lightShaft)" opacity="0.68"/>

        <circle cx="{arch_cx}" cy="232" r="142" fill="none" stroke="#FAF2E6" stroke-opacity="0.26" stroke-width="0.75"/>
        <circle cx="{arch_cx}" cy="232" r="112" fill="none" stroke="#EED4A6" stroke-opacity="0.44" stroke-width="0.95" stroke-dasharray="3 5"/>
        <circle cx="{arch_cx}" cy="232" r="78" fill="none" stroke="#EED4A6" stroke-opacity="0.52" stroke-width="0.85"/>
        <ellipse cx="{arch_cx}" cy="232" rx="152" ry="52" transform="rotate(-18 {arch_cx} 232)" fill="none" stroke="#FAF2E6" stroke-opacity="0.30" stroke-width="0.75"/>
        {rays}

        <circle cx="{arch_cx + 40}" cy="214" r="118" fill="url(#moonBloom)"/>
        <g filter="url(#bloomSoft)">
          <circle cx="{arch_cx + 40}" cy="214" r="56" fill="url(#moonFoil)" mask="url(#crescentMask)"/>
        </g>

        <g filter="url(#bloomSoft)">
          {_flare_star(arch_cx - 38, 206, 15.5, "#FFF9EB", 0.98)}
          {_star4(arch_cx + 88, 176, 8.8, "#FFF1CF", 0.92)}
          {_star4(arch_cx - 100, 260, 7.6, "#FFF8E8", 0.84)}
          <circle cx="{arch_cx - 66}" cy="152" r="2.2" fill="#FFF3D2" fill-opacity="0.82"/>
          <circle cx="{arch_cx + 12}" cy="144" r="1.9" fill="#FAF2E6" fill-opacity="0.78"/>
          <circle cx="{arch_cx + 114}" cy="248" r="2.1" fill="#FFECC0" fill-opacity="0.74"/>
        </g>

        <!-- Warm spill glow behind sculpted handheld -->
        <ellipse cx="{arch_cx}" cy="390" rx="146" ry="90" fill="url(#screenSpill)"/>

        <!-- Sculpted 3D antique ivory-and-brass astrolabe handheld -->
        <g transform="translate({arch_cx}, 392)">
          <!-- Carved marble & brass stepped pedestal with contact shadow -->
          <rect x="-128" y="74" width="256" height="22" fill="url(#pedestalBase)"/>
          <rect x="-128" y="74" width="256" height="2.2" fill="#FFF8E8" fill-opacity="0.65"/>
          <rect x="-128" y="92" width="256" height="4" fill="#140B10" fill-opacity="0.34"/>
          <rect x="-112" y="60" width="224" height="14" fill="url(#pedestalTop)"/>
          <rect x="-112" y="60" width="224" height="2.0" fill="#D9B46E" fill-opacity="0.92"/>
          <!-- Soft grounding contact shadow directly beneath handheld -->
          <ellipse cx="0" cy="61" rx="88" ry="6" fill="#2A1614" fill-opacity="0.42"/>

          <!-- Outer brass chassis bevel & 3D brushed antique-ivory casing -->
          <rect x="-98" y="-56" width="196" height="118" rx="14" fill="#130A0F" fill-opacity="0.42" transform="translate(3,5)"/>
          <rect x="-98" y="-59" width="196" height="120" rx="14" fill="url(#brassBevel)"/>
          <rect x="-94" y="-55" width="188" height="112" rx="11" fill="url(#bodyIvory)"/>
          <!-- Crisp top-right moonlight specular edge highlight -->
          <path d="M -83,-54 H 83 A 10,10 0 0 1 93,-44" fill="none" stroke="#FFFDF8" stroke-width="1.4" stroke-opacity="0.88"/>
          <!-- Delicate engraved inner gold pin-line -->
          <rect x="-86" y="-47" width="172" height="96" rx="7" fill="none" stroke="#BD9554" stroke-width="1.05" stroke-opacity="0.72"/>
          <!-- Subtle tiny corner brass rivets -->
          <circle cx="-88" cy="-49" r="1.4" fill="#8C6732"/>
          <circle cx="88" cy="-49" r="1.4" fill="#8C6732"/>
          <circle cx="-88" cy="51" r="1.4" fill="#8C6732"/>
          <circle cx="88" cy="51" r="1.4" fill="#8C6732"/>

          <!-- Recessed dark bezel & sapphire-obsidian glass screen -->
          <rect x="-58" y="-40" width="116" height="84" rx="5" fill="#7D5C2B"/>
          <rect x="-56" y="-38" width="112" height="80" rx="4" fill="#0B111E"/>
          <g clip-path="url(#screenClip)">
            <rect x="-54" y="-36" width="108" height="76" fill="url(#screenGlass)"/>
            <rect x="-54" y="-36" width="108" height="76" fill="url(#astrolabeOrb)"/>
            <!-- Multi-ring luminous celestial astrolabe orb (echoing Journey to MorPankh globe) -->
            <line x1="-54" y1="2" x2="54" y2="2" stroke="#EBCFA0" stroke-opacity="0.26" stroke-width="0.65"/>
            <line x1="0" y1="-36" x2="0" y2="40" stroke="#EBCFA0" stroke-opacity="0.26" stroke-width="0.65"/>
            <circle cx="0" cy="2" r="26" fill="none" stroke="#F0D4A0" stroke-opacity="0.34" stroke-width="0.75" stroke-dasharray="2 3"/>
            <circle cx="0" cy="2" r="19" fill="none" stroke="#A6E8DC" stroke-opacity="0.64" stroke-width="1.0"/>
            <ellipse cx="0" cy="2" rx="22" ry="9" transform="rotate(-24 0 2)" fill="none" stroke="#FFEAC0" stroke-opacity="0.58" stroke-width="0.85"/>
            <ellipse cx="0" cy="2" rx="22" ry="9" transform="rotate(34 0 2)" fill="none" stroke="#A6E8DC" stroke-opacity="0.44" stroke-width="0.75"/>
            <g filter="url(#bloomWide)">
              {_star4(0, 2, 13.5, "#FFFDF4", 0.99)}
            </g>
            <circle cx="0" cy="2" r="2.8" fill="#8C2836"/>
            <circle cx="-0.9" cy="1.1" r="0.9" fill="#FFFFFF"/>
            <!-- Subtle diagonal glass reflection sheen -->
            <polygon points="-54,-36 22,-36 -54,40" fill="url(#glassSheen)"/>
          </g>
          <rect x="-54" y="-36" width="108" height="76" rx="4" fill="none" stroke="#E8C98F" stroke-opacity="0.68" stroke-width="0.9"/>

          <!-- Sculpted gilded metallic D-pad with dark inset shadow -->
          <g transform="translate(-71, 2)">
            <path d="M -9,1 H 9 M 0,-8 V 10" stroke="#2D1916" stroke-width="6.0" stroke-linecap="square" stroke-opacity="0.55" transform="translate(0.8,1.0)"/>
            <path d="M -8,0 H 8 M 0,-8 V 8" stroke="#6E4E24" stroke-width="5.2" stroke-linecap="square"/>
            <path d="M -8,0 H 8 M 0,-8 V 8" stroke="url(#brassBevel)" stroke-width="3.6" stroke-linecap="square"/>
            <circle cx="0" cy="0" r="2.0" fill="#FFF3D4" fill-opacity="0.72"/>
          </g>

          <!-- Faceted deep ruby / sapphire / antique-gold jewel buttons with bright pin-dots -->
          <g transform="translate(71, 2)">
            <polygon points="0,-13 5.5,-7.5 0,-2 -5.5,-7.5" fill="#8B2634" stroke="#E8C98F" stroke-width="0.7"/>
            <circle cx="-1" cy="-9" r="1.1" fill="#FFD6DC" fill-opacity="0.88"/>
            <polygon points="0,2 5.5,7.5 0,13 -5.5,7.5" fill="#325078" stroke="#E8C98F" stroke-width="0.7"/>
            <circle cx="-1" cy="6" r="1.1" fill="#CFE6FF" fill-opacity="0.85"/>
            <circle cx="-7.5" cy="0" r="2.7" fill="#C99B50" stroke="#FFF2D2" stroke-width="0.6"/>
            <circle cx="7.5" cy="0" r="2.7" fill="#C99B50" stroke="#FFF2D2" stroke-width="0.6"/>
          </g>
        </g>
      </g>

      <path d="M {arch_cx - arch_rx},{frieze_y} V {arch_top_y} A {arch_rx},{arch_rx} 0 0 1 {arch_cx + arch_rx},{arch_top_y} V {frieze_y}"
            fill="none" stroke="url(#goldRim)" stroke-width="1.85"/>
      <path d="M {arch_cx - arch_rx - 8},{frieze_y} V {arch_top_y} A {arch_rx + 8},{arch_rx + 8} 0 0 1 {arch_cx + arch_rx + 8},{arch_top_y} V {frieze_y}"
            fill="none" stroke="#FAF2E6" stroke-width="0.7" stroke-opacity="0.30"/>

      <line x1="{px}" y1="{frieze_y}" x2="{px + pw}" y2="{frieze_y}" stroke="#E6C78E" stroke-width="1.6"/>
      {mosaic}
    </g>

    <rect x="{px}" y="{py}" width="{pw}" height="{ph}" fill="none" stroke="url(#goldRim)" stroke-width="1.5"/>
    <rect x="{px + 6}" y="{py + 6}" width="{pw - 12}" height="{ph - 12}" fill="none" stroke="#FAF2E6" stroke-opacity="0.24" stroke-width="0.6"/>
    {card_corners}
  </svg>

  <!-- Strictly Grid-Aligned Left Column (x = 88 .. 635) -->
  <div class="hero-left" id="heroLeft">
    <div class="emblem-row1">
      <span class="foil-word title-r1" data-chk="CYBER">CYBER</span>
      <div class="pocket-stack">
        <span class="title-zh" data-chk="赛博掌机">赛博掌机</span>
        <span class="title-script" data-chk="with_You">with You</span>
      </div>
    </div>
    <span class="foil-word title-r2" data-chk="HANDHELD">HANDHELD</span>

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
</div>
</body>
</html>"""


def _fbm_2d(h: int, w: int, rng: np.random.Generator, scales: tuple[int, ...] = (16, 48, 128, 320)) -> np.ndarray:
    """Fast deterministic multi-octave smooth value noise in [0, 1]."""
    acc = np.zeros((h, w), dtype=np.float32)
    amp = 0.5
    norm = 0.0
    for sc in scales:
        gh = max(2, h // sc)
        gw = max(2, w // sc)
        grid = rng.random((gh, gw), dtype=np.float32)
        up = cv2.resize(grid, (w, h), interpolation=cv2.INTER_CUBIC)
        acc += up * amp
        norm += amp
        amp *= 0.5
    return np.clip(acc / (norm or 1.0), 0.0, 1.0)


def _apply_fine_art_grade(png_path: pathlib.Path) -> None:
    """Native 2560x1280 NumPy/OpenCV fine-art printmaking & optical halation pass."""
    bgr = cv2.imread(str(png_path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise RuntimeError(f"Failed to reload rendered PNG: {png_path}")
    h, w = bgr.shape[:2]
    rgb = bgr[:, :, ::-1].astype(np.float32) / 255.0

    rng = np.random.default_rng(20261231)

    # Spatial protection mask: gentler fresco distress directly over left text column so legibility stays crisp!
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = xx / float(w)
    ny = yy / float(h)
    text_zone = np.exp(-((nx - 0.28) / 0.24) ** 4 - ((ny - 0.48) / 0.30) ** 4)
    distress_weight = 1.0 - 0.62 * text_zone

    # 1. Multi-scale weathered mineral fresco patina (Journey to MorPankh stone/pigment feel)
    n_coarse = _fbm_2d(h, w, rng, scales=(320, 160, 80, 32))
    n_fine = _fbm_2d(h, w, rng, scales=(48, 24, 12))
    patina = (n_coarse - 0.5) * 0.24 + (n_fine - 0.5) * 0.14
    # Subtle warm parchment mineral mottling
    rgb[..., 0] = np.clip(rgb[..., 0] + patina * 0.46 * distress_weight, 0.0, 1.0)
    rgb[..., 1] = np.clip(rgb[..., 1] + patina * 0.36 * distress_weight, 0.0, 1.0)
    rgb[..., 2] = np.clip(rgb[..., 2] + patina * 0.24 * distress_weight, 0.0, 1.0)

    # Subtle antique gold-leaf mineral dust flakes concentrated along right art card & perimeter
    card_mask = ((nx > 0.57) & (nx < 0.965) & (ny > 0.06) & (ny < 0.94)).astype(np.float32)
    flake_noise = rng.random((h // 2, w // 2), dtype=np.float32)
    flake_field = cv2.resize(flake_noise, (w, h), interpolation=cv2.INTER_NEAREST)
    flake_hit = (flake_field > 0.9965) & ((card_mask > 0.5) | (distress_weight > 0.72))
    flake_val = flake_hit.astype(np.float32) * (0.28 + 0.40 * n_coarse)
    flake_val = cv2.GaussianBlur(flake_val, (3, 3), 0.7)
    rgb[..., 0] = np.clip(rgb[..., 0] + flake_val * 0.92, 0.0, 1.0)
    rgb[..., 1] = np.clip(rgb[..., 1] + flake_val * 0.76, 0.0, 1.0)
    rgb[..., 2] = np.clip(rgb[..., 2] + flake_val * 0.44, 0.0, 1.0)

    # 2. True 3-scale optical halation bloom on luminance highlights (moon, stars, orb, metallic gold ridges)
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    hi = np.clip((lum - 0.68) / 0.32, 0.0, 1.0) ** 1.35
    hi_rgb = rgb * hi[..., None]
    b1 = cv2.GaussianBlur(hi_rgb, (0, 0), sigmaX=6.0)
    b2 = cv2.GaussianBlur(hi_rgb, (0, 0), sigmaX=22.0)
    b3 = cv2.GaussianBlur(hi_rgb, (0, 0), sigmaX=68.0)
    bloom = b1 * 0.30 + b2 * 0.25 + b3 * 0.20
    # Warm champagne-amber halation tint
    bloom[..., 0] *= 1.14
    bloom[..., 1] *= 0.98
    bloom[..., 2] *= 0.80
    rgb = 1.0 - (1.0 - rgb) * (1.0 - np.clip(bloom, 0.0, 1.0))

    # 3. Native 2560x1280 cold-press cotton rag paper directional tooth (fine & tactile, zero burlap!)
    paper_base = _fbm_2d(h, w, rng, scales=(32, 16, 8))
    tooth = rng.normal(0.0, 0.032, size=(h, w)).astype(np.float32)
    laid_rib = np.sin(yy * 0.85)[:, :] * 0.008
    height = paper_base * 0.58 + tooth + laid_rib
    gx = cv2.Sobel(height, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(height, cv2.CV_32F, 0, 1, ksize=3)
    emboss = np.clip((-gx - gy) * 0.24, -0.055, 0.055)
    # Modulate slightly stronger on mid/dark tones like real dyed cotton paper
    paper_mod = emboss * (0.65 + 0.35 * distress_weight)
    rgb[..., 0] = np.clip(rgb[..., 0] + paper_mod * 1.05, 0.0, 1.0)
    rgb[..., 1] = np.clip(rgb[..., 1] + paper_mod * 0.98, 0.0, 1.0)
    rgb[..., 2] = np.clip(rgb[..., 2] + paper_mod * 0.88, 0.0, 1.0)

    # Fine organic analog film grain
    grain = rng.normal(0.0, 0.015, size=(h, w, 1)).astype(np.float32)
    rgb = np.clip(rgb + grain, 0.0, 1.0)

    # 4. Aged antique print edge-burn vignette + velvety roasted-plum black lift
    rad = np.sqrt(((nx - 0.49) / 0.62) ** 2 + ((ny - 0.48) / 0.60) ** 2)
    vig = np.clip(1.0 - 0.38 * np.clip(rad - 0.52, 0.0, 1.2) ** 1.5 - 0.09 * (n_coarse - 0.5), 0.56, 1.03)
    rgb *= vig[..., None]

    # Subtle velvety museum color curve (lift pure dead black to warm plum-ink, preserve highlights)
    rgb = np.clip(rgb, 0.0, 1.0)
    rgb = np.power(rgb, 0.98)
    rgb[..., 0] = 0.036 + rgb[..., 0] * 0.964
    rgb[..., 1] = 0.018 + rgb[..., 1] * 0.976
    rgb[..., 2] = 0.026 + rgb[..., 2] * 0.958

    out_u8 = np.clip(rgb[:, :, ::-1] * 255.0 + 0.5, 0, 255).astype(np.uint8)
    ok, buf = cv2.imencode(".png", out_u8, [int(cv2.IMWRITE_PNG_COMPRESSION), 9])
    if not ok:
        raise RuntimeError("Failed to encode graded PNG")
    png_path.write_bytes(buf.tobytes())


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
                    const map = Object.fromEntries(rects.map(x => [x.name, x]));
                    const align = {
                        cyber_left_vs_hh: Math.abs(map.CYBER.l - map.HANDHELD.l),
                        zh_right_vs_hh: Math.abs(map['赛博掌机'].r - map.HANDHELD.r),
                        script_right_vs_hh: Math.abs(map.with_You.r - map.HANDHELD.r),
                        sub1_overhang: map.sub_1.r - map.HANDHELD.r,
                        sub2_overhang: map.sub_2.r - map.HANDHELD.r,
                    };
                    return { rects, collisions, align };
                }"""
            )
            page.wait_for_timeout(160)
            page.screenshot(path=str(out_path), full_page=False)
            browser.close()

        # Pass 2: Native 2560x1280 fine-art printmaking & optical halation grading
        _apply_fine_art_grade(out_path)

        print(f"Rendered [fine-art-graded] -> {out_path} ({out_path.stat().st_size} bytes)")
        print("Loaded fonts:", sorted(set(loaded)))
        for r in metrics["rects"]:
            print(f"  {r['name']:10s} font={r['size']:.0f}px box=({r['l']:.1f},{r['t']:.1f})-({r['r']:.1f},{r['b']:.1f})")
        print("ALIGN_CHECK:", {k: round(v, 2) for k, v in metrics["align"].items()})
        print(f"OVERLAP_CHECK: {len(metrics['collisions'])} collisions", metrics["collisions"])
        if metrics["collisions"]:
            raise RuntimeError("Text overlap detected: " + "; ".join(metrics["collisions"]))
        min_sz = min(r["size"] for r in metrics["rects"])
        if min_sz < 16:
            raise RuntimeError(f"Font size below 16px floor: {min_sz}")
        al = metrics["align"]
        if al["zh_right_vs_hh"] > 4 or al["script_right_vs_hh"] > 4 or al["sub1_overhang"] > 4 or al["sub2_overhang"] > 4:
            raise RuntimeError(f"Alignment check failed: {al}")
    finally:
        tmp_path.unlink(missing_ok=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    args = ap.parse_args()
    render(pathlib.Path(args.out))


if __name__ == "__main__":
    main()
