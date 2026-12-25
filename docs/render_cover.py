"""Render poetic antique editorial serif GitHub cover (1280x640 @ 2x) via handcrafted SVG + Canvas + Playwright.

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

    gloock = _find_font(canvas_fonts / "Gloock-Regular.ttf")
    inst_it = _find_font(canvas_fonts / "InstrumentSerif-Italic.ttf")
    inst_reg = _find_font(canvas_fonts / "InstrumentSerif-Regular.ttf")
    crimson_it = _find_font(canvas_fonts / "CrimsonPro-Italic.ttf")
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
        _font_face_data("GloockSerif", gloock, style="normal", weight="400"),
        _font_face_data("InstSerifIt", inst_it, style="italic", weight="400"),
        _font_face_data("InstSerifReg", inst_reg, style="normal", weight="400"),
        _font_face_data("CrimsonIt", crimson_it, style="italic", weight="400"),
        _font_face_data("Italiana", italiana, style="normal", weight="400"),
        _font_face_data("GeistMono", geist_mono, style="normal", weight="400"),
        _font_face_data("DisplaySong", cjk_display, style="normal", weight="400"),
        _font_face_data("BodySong", cjk_body, style="normal", weight="400"),
    ]
    return "\n".join(b for b in blocks if b)


def _wavy_strings(x0: float, y0: float, height: float, count: int = 5, spacing: float = 7.4, color: str = "#C3A367") -> str:
    parts = []
    segs = 20
    for i in range(count):
        bx = x0 + i * spacing
        amp = 2.4 + (i % 2) * 0.55
        phase = i * 0.38
        d = []
        for s in range(segs + 1):
            t = s / segs
            y = y0 + t * height
            x = bx + math.sin(t * math.pi * 5.8 + phase) * amp
            cmd = "M" if s == 0 else "L"
            d.append(f"{cmd} {x:.1f},{y:.1f}")
        op = 0.72 if i % 2 == 0 else 0.44
        sw = 1.35 if i == count // 2 else 0.95
        parts.append(
            f'<path d="{" ".join(d)}" fill="none" stroke="{color}" '
            f'stroke-opacity="{op:.2f}" stroke-width="{sw}" stroke-linecap="round"/>'
        )
    return "\n".join(parts)


def _inlaid_border_v(x: float, y: float, cols: int, rows: int, cell: float, c_a: str, c_b: str, c_c: str) -> str:
    """Softer inlaid slate/ivory/champagne geometric border strip (no harsh black/yellow checkerboard)."""
    parts = []
    for r in range(rows):
        for c in range(cols):
            idx = (r + c) % 3
            col = c_a if idx == 0 else (c_b if idx == 1 else c_c)
            op = 0.80 if col == c_b else (0.58 if col == c_c else 0.90)
            parts.append(
                f'<rect x="{x + c * cell:.1f}" y="{y + r * cell:.1f}" '
                f'width="{cell - 1:.1f}" height="{cell - 1:.1f}" fill="{col}" fill-opacity="{op:.2f}"/>'
            )
    return "\n".join(parts)


def _mosaic_plinth(x: float, y: float, w: float, h: float, cols: int, rows: int, palette: list[str], seed_off: int = 0) -> str:
    cw = w / cols
    ch = h / rows
    parts = []
    for r in range(rows):
        for c in range(cols):
            x0, y0 = x + c * cw, y + r * ch
            x1, y1 = x0 + cw, y0 + ch
            i1 = (r * 7 + c * 11 + seed_off) % len(palette)
            i2 = (r * 5 + c * 13 + seed_off + 2) % len(palette)
            if (r + c + seed_off) % 2 == 0:
                parts.append(f'<polygon points="{x0:.1f},{y0:.1f} {x1:.1f},{y0:.1f} {x0:.1f},{y1:.1f}" fill="{palette[i1]}" stroke="#1A202E" stroke-width="0.6" stroke-opacity="0.40"/>')
                parts.append(f'<polygon points="{x1:.1f},{y0:.1f} {x1:.1f},{y1:.1f} {x0:.1f},{y1:.1f}" fill="{palette[i2]}" stroke="#1A202E" stroke-width="0.6" stroke-opacity="0.40"/>')
            else:
                parts.append(f'<polygon points="{x0:.1f},{y0:.1f} {x1:.1f},{y0:.1f} {x1:.1f},{y1:.1f}" fill="{palette[i1]}" stroke="#1A202E" stroke-width="0.6" stroke-opacity="0.40"/>')
                parts.append(f'<polygon points="{x0:.1f},{y0:.1f} {x1:.1f},{y1:.1f} {x0:.1f},{y1:.1f}" fill="{palette[i2]}" stroke="#1A202E" stroke-width="0.6" stroke-opacity="0.40"/>')
    return "\n".join(parts)


def _fluted_column(x: float, y: float, w: float, h: float) -> str:
    """Muted champagne-gold fluted classical column stub with parchment volutes."""
    cap_h = 20
    neck_h = 7
    base_h = 16
    shaft_y = y + cap_h + neck_h
    shaft_h = h - cap_h - neck_h - base_h
    cx = x + w / 2
    flutes = []
    n_flutes = 6
    fw = (w - 16) / n_flutes
    for i in range(n_flutes):
        fx = x + 8 + i * fw
        flutes.append(
            f'<rect x="{fx:.1f}" y="{shaft_y:.1f}" width="{fw * 0.50:.1f}" height="{shaft_h:.1f}" '
            f'fill="#6B5430" fill-opacity="0.42"/>'
            f'<rect x="{fx + fw * 0.50:.1f}" y="{shaft_y:.1f}" width="{fw * 0.22:.1f}" height="{shaft_h:.1f}" '
            f'fill="#F5EEE2" fill-opacity="0.22"/>'
        )
    return f"""
    <g>
      <rect x="{x - 12:.1f}" y="{y:.1f}" width="{w + 24:.1f}" height="8" fill="#EFE7D6"/>
      <rect x="{x - 8:.1f}" y="{y + 8:.1f}" width="{w + 16:.1f}" height="{cap_h - 8:.1f}" fill="url(#champagneCol)"/>
      <circle cx="{x - 3:.1f}" cy="{y + 13:.1f}" r="6.5" fill="#F2EAD9" stroke="#90723F" stroke-width="1.3"/>
      <circle cx="{x + w + 3:.1f}" cy="{y + 13:.1f}" r="6.5" fill="#F2EAD9" stroke="#90723F" stroke-width="1.3"/>
      <circle cx="{x - 3:.1f}" cy="{y + 13:.1f}" r="2.0" fill="#90723F"/>
      <circle cx="{x + w + 3:.1f}" cy="{y + 13:.1f}" r="2.0" fill="#90723F"/>
      <rect x="{x - 2:.1f}" y="{y + cap_h:.1f}" width="{w + 4:.1f}" height="{neck_h}" fill="#8B6F3E"/>
      <rect x="{x:.1f}" y="{shaft_y:.1f}" width="{w:.1f}" height="{shaft_h:.1f}" fill="url(#champagneCol)"/>
      {"".join(flutes)}
      <rect x="{x - 6:.1f}" y="{y + h - base_h:.1f}" width="{w + 12:.1f}" height="7" fill="#C3A367"/>
      <rect x="{x - 10:.1f}" y="{y + h - 9:.1f}" width="{w + 20:.1f}" height="9" fill="#E8DBC6"/>
      <line x1="{cx + w/2 - 2:.1f}" y1="{shaft_y:.1f}" x2="{cx + w/2 - 2:.1f}" y2="{shaft_y + shaft_h:.1f}" stroke="#1E1811" stroke-opacity="0.38" stroke-width="2.5"/>
    </g>
    """


def _botanical_filigree_pattern() -> str:
    """Delicate etched champagne-gold & dusty-plum leaf filigree inside the right burgundy-charcoal alcove."""
    return (
        '<pattern id="burgundyBotanical" width="52" height="66" patternUnits="userSpaceOnUse">'
        '<rect width="52" height="66" fill="#231A20"/>'
        '<path d="M 26,6 C 14,20 14,38 26,52 C 38,38 38,20 26,6 Z" fill="#2E2027" stroke="#C3A367" stroke-opacity="0.22" stroke-width="0.9"/>'
        '<path d="M 26,10 L 26,49" stroke="#C3A367" stroke-opacity="0.20" stroke-width="0.7"/>'
        '<path d="M 26,22 L 18,17 M 26,22 L 34,17 M 26,33 L 17,27 M 26,33 L 35,27" stroke="#C3A367" stroke-opacity="0.16" stroke-width="0.65"/>'
        '<path d="M 0,38 C 10,47 10,59 0,68" fill="none" stroke="#855A5E" stroke-opacity="0.26" stroke-width="1.3"/>'
        '<path d="M 52,38 C 42,47 42,59 52,68" fill="none" stroke="#855A5E" stroke-opacity="0.26" stroke-width="1.3"/>'
        '<circle cx="26" cy="59" r="1.8" fill="#C3A367" fill-opacity="0.28"/>'
        '</pattern>'
    )


def _handheld_emblem(cx: float, cy: float) -> str:
    """Refined parchment-ivory & champagne-gold handheld-lyre crest emblem (zero loud red stripe)."""
    return f"""
    <g transform="translate({cx},{cy})">
      <path d="M -28,-30 C -37,-8 -33,14 -16,25 C -8,31 8,31 16,25 C 33,14 37,-8 28,-30"
            fill="none" stroke="#E2C891" stroke-width="1.7" stroke-linecap="round" stroke-opacity="0.92"/>
      <path d="M -21,-26 C -28,-7 -24,10 -12,19 C -6,24 6,24 12,19 C 24,10 28,-7 21,-26"
            fill="none" stroke="#F5EEE2" stroke-width="0.85" stroke-opacity="0.58"/>
      <path d="M -31,-30 H -20 M 20,-30 H 31" stroke="#E2C891" stroke-width="1.8" stroke-linecap="round"/>
      <polygon points="0,-24 14,-8 0,8 -14,-8" fill="#141824" stroke="#F5EEE2" stroke-width="1.5"/>
      <path d="M 0,-18 Q 1.4,-9.4 10,-8 Q 1.4,-6.6 0,2 Q -1.4,-6.6 -10,-8 Q -1.4,-9.4 0,-18 Z" fill="#F5EEE2"/>
      <path d="M -18,-6 H -14 M -16,-8 V -4" stroke="#C3A367" stroke-width="1.35" stroke-linecap="round"/>
      <circle cx="16.5" cy="-10" r="1.4" fill="#C3A367"/>
      <circle cx="16.5" cy="-5.5" r="1.4" fill="#F5EEE2"/>
      <path d="M -18,30 H 18" stroke="#E2C891" stroke-width="1.6" stroke-linecap="round"/>
      <polygon points="0,25.5 4.5,30 0,34.5 -4.5,30" fill="#5D2229" stroke="#E2C891" stroke-width="1.05"/>
      <path d="M -34,26 C -24,35 -12,38 -3,37" fill="none" stroke="#E2C891" stroke-width="1.0" stroke-linecap="round" stroke-opacity="0.72"/>
      <path d="M 34,26 C 24,35 12,38 3,37" fill="none" stroke="#E2C891" stroke-width="1.0" stroke-linecap="round" stroke-opacity="0.72"/>
    </g>
    """


def _spire_botanical_scroll(side: int) -> str:
    """Delicate etched champagne-gold botanical sprig along the sanctuary inner pilasters."""
    sx = 640 + side * 204
    return f"""
    <g opacity="0.54" transform="translate({sx},0) scale({side},1)">
      <path d="M 0,536 C -11,490 9,450 -7,406 C -15,378 -4,354 -10,326" fill="none" stroke="#C3A367" stroke-width="1.15" stroke-opacity="0.72"/>
      <path d="M -2,502 C -17,491 -22,478 -14,475 C -6,472 0,485 -2,502 Z" fill="none" stroke="#C3A367" stroke-width="0.95"/>
      <path d="M 2,468 C 16,458 20,446 12,443 C 4,440 0,452 2,468 Z" fill="none" stroke="#C3A367" stroke-width="0.95"/>
      <path d="M -4,430 C -19,420 -23,408 -15,405 C -7,402 -2,414 -4,430 Z" fill="none" stroke="#C3A367" stroke-width="0.95"/>
      <path d="M -3,392 C 11,382 14,370 6,367 C -2,364 -3,376 -3,392 Z" fill="none" stroke="#C3A367" stroke-width="0.95"/>
      <path d="M -8,358 C -21,348 -23,338 -16,335 C -9,332 -5,344 -8,358 Z" fill="none" stroke="#C3A367" stroke-width="0.95"/>
      <circle cx="-10" cy="324" r="2.1" fill="#E2C891"/>
    </g>
    """


def _build_astrolabe_rays(cx: float, cy: float) -> str:
    parts = []
    for idx, deg in enumerate(range(-170, 11, 12)):
        rad = math.radians(deg)
        r_in = 18
        r_out = 195 if idx % 2 == 0 else 148
        spread = 0.055 if idx % 2 == 0 else 0.025
        x1, y1 = cx + math.cos(rad - spread) * r_in, cy + math.sin(rad - spread) * r_in
        x2, y2 = cx + math.cos(rad) * r_out, cy + math.sin(rad) * r_out
        x3, y3 = cx + math.cos(rad + spread) * r_in, cy + math.sin(rad + spread) * r_in
        parts.append(
            f'<polygon points="{x1:.1f},{y1:.1f} {x2:.1f},{y2:.1f} {x3:.1f},{y3:.1f}" '
            f'fill="#E2C891" fill-opacity="{0.36 if idx % 2 == 0 else 0.18:.2f}"/>'
        )
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="118" fill="none" stroke="#E2C891" stroke-opacity="0.28" stroke-width="0.9" stroke-dasharray="3 5"/>')
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="82" fill="none" stroke="#F5EEE2" stroke-opacity="0.22" stroke-width="0.7"/>')
    return "\n".join(parts)


def _star4(cx: float, cy: float, r: float, color: str = "#E2C891", op: float = 0.85) -> str:
    ir = r * 0.22
    return (
        f'<path d="M {cx:.1f},{cy - r:.1f} Q {cx + ir:.1f},{cy - ir:.1f} {cx + r:.1f},{cy:.1f} '
        f'Q {cx + ir:.1f},{cy + ir:.1f} {cx:.1f},{cy + r:.1f} Q {cx - ir:.1f},{cy + ir:.1f} '
        f'{cx - r:.1f},{cy:.1f} Q {cx - ir:.1f},{cy - ir:.1f} {cx:.1f},{cy - r:.1f} Z" '
        f'fill="{color}" fill-opacity="{op:.2f}"/>'
    )


def _render_html(font_css: str) -> str:
    left_strings = _wavy_strings(316, 24, 248, count=5, spacing=7.2, color="#C3A367")
    right_strings = _wavy_strings(930, 24, 304, count=5, spacing=7.2, color="#C3A367")

    border_far_l = _inlaid_border_v(18, 128, 2, 16, 12.5, "#1E2534", "#D8C5A2", "#4B5F7D")
    border_far_r = _inlaid_border_v(1238, 128, 2, 16, 12.5, "#1E2534", "#D8C5A2", "#6E3A42")

    mosaic_palette_l = ["#F2EAD9", "#D5B982", "#9E8250", "#485A75", "#2B364A", "#6E2C33"]
    mosaic_palette_r = ["#EFE5D2", "#CFAF76", "#8F7343", "#4B5F7D", "#222836", "#5D2229"]

    mosaic_l_top = _mosaic_plinth(0, 488, 378, 92, 9, 2, mosaic_palette_l, seed_off=1)
    mosaic_r_top = _mosaic_plinth(902, 488, 378, 92, 9, 2, mosaic_palette_r, seed_off=5)

    base_tiles_l = "".join(
        f'<rect x="{c * 24:.1f}" y="{580 + r * 20:.1f}" width="24" height="20" '
        f'fill="{"#364760" if (r + c) % 3 == 0 else ("#C3A367" if (r + c) % 3 == 1 else "#1D2230")}" '
        f'fill-opacity="{"0.82" if (r + c) % 3 == 1 else "0.94"}"/>'
        for r in range(3)
        for c in range(16)
    )
    base_tiles_r = "".join(
        f'<rect x="{896 + c * 24:.1f}" y="{580 + r * 20:.1f}" width="24" height="20" '
        f'fill="{"#5D2229" if (r + c) % 3 == 0 else ("#C3A367" if (r + c) % 3 == 1 else "#1D2230")}" '
        f'fill-opacity="{"0.78" if (r + c) % 3 == 1 else "0.92"}"/>'
        for r in range(3)
        for c in range(16)
    )

    col_left = _fluted_column(52, 388, 70, 112)
    col_right = _fluted_column(1158, 388, 70, 112)

    stairs_svg = """
    <g>
      <polygon points="108,488 108,448 160,448 160,414 212,414 212,380 264,380 264,346 316,346 316,314 366,314 366,488" fill="#EFE7D8"/>
      <rect x="108" y="448" width="52" height="4" fill="#CFC0A5"/>
      <rect x="160" y="414" width="52" height="4" fill="#CFC0A5"/>
      <rect x="212" y="380" width="52" height="4" fill="#CFC0A5"/>
      <rect x="264" y="346" width="52" height="4" fill="#CFC0A5"/>
      <rect x="316" y="314" width="50" height="4" fill="#CFC0A5"/>
      <line x1="160" y1="448" x2="160" y2="488" stroke="#90723F" stroke-width="0.8" stroke-opacity="0.28"/>
      <line x1="212" y1="414" x2="212" y2="488" stroke="#90723F" stroke-width="0.8" stroke-opacity="0.28"/>
      <line x1="264" y1="380" x2="264" y2="488" stroke="#90723F" stroke-width="0.8" stroke-opacity="0.28"/>
      <line x1="316" y1="346" x2="316" y2="488" stroke="#90723F" stroke-width="0.8" stroke-opacity="0.28"/>
      <g fill="#F5EEE2" stroke="#2B3345" stroke-width="1.05">
        <path d="M 182,414 L 184,394 L 192,394 L 194,414 Z"/>
        <circle cx="188" cy="389" r="4.2"/>
        <path d="M 234,380 L 236,360 L 244,360 L 246,380 Z"/>
        <circle cx="240" cy="355" r="4.2"/>
        <path d="M 286,346 L 288,326 L 296,326 L 298,346 Z"/>
        <circle cx="292" cy="321" r="4.2"/>
        <path d="M 337,314 L 339,294 L 346,294 L 348,314 Z"/>
        <circle cx="342.5" cy="289" r="3.9"/>
      </g>
    </g>
    """

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"/>
<style>
  {font_css}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1280px; height: 640px; overflow: hidden;
    background: #12151E;
    color: #F5EEE2;
    -webkit-font-smoothing: antialiased;
  }}
  .canvas {{
    position: relative;
    width: 1280px; height: 640px; overflow: hidden;
    background: #12151E;
  }}
  .layer {{ position: absolute; inset: 0; width: 1280px; height: 640px; pointer-events: none; }}
  .patina {{ opacity: 0.42; mix-blend-mode: overlay; }}
  .grain {{ opacity: 0.50; mix-blend-mode: soft-light; }}
  .vignette {{
    background: radial-gradient(ellipse 80% 82% at 50% 48%, transparent 50%, rgba(7, 9, 14, 0.50) 100%);
  }}

  /* Art-directed editorial serif title lockup inside sanctuary spire */
  .spire-title-wrap {{
    position: absolute;
    left: 380px; top: 196px; width: 520px;
    text-align: center;
    z-index: 6;
    pointer-events: none;
  }}
  .title-line1 {{
    font-family: 'GloockSerif', Georgia, serif;
    font-size: 76px;
    line-height: 0.94;
    letter-spacing: 0.09em;
    padding-left: 0.09em;
    color: #F6EFE3;
    text-shadow: 0 2px 18px rgba(8, 10, 18, 0.55);
  }}
  .title-ornament-bridge {{
    width: 230px;
    height: 16px;
    margin: 7px auto 3px;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 10px;
  }}
  .bridge-line {{
    flex: 1;
    height: 0.9px;
    background: linear-gradient(90deg, rgba(226, 200, 145, 0.08), rgba(226, 200, 145, 0.78));
  }}
  .bridge-line.r {{
    background: linear-gradient(270deg, rgba(226, 200, 145, 0.08), rgba(226, 200, 145, 0.78));
  }}
  .bridge-diamond {{
    width: 7px; height: 7px;
    border: 1.2px solid #E2C891;
    transform: rotate(45deg);
    background: #1A202E;
  }}
  .title-line2 {{
    display: inline-flex;
    align-items: baseline;
    justify-content: center;
    line-height: 0.92;
    margin-top: -1px;
  }}
  .title-line2 .cap-h {{
    font-family: 'GloockSerif', Georgia, serif;
    font-size: 86px;
    color: #F6EFE3;
    letter-spacing: 0.01em;
    text-shadow: 0 2px 18px rgba(8, 10, 18, 0.55);
  }}
  .title-line2 .rest-it {{
    font-family: 'InstSerifIt', Georgia, serif;
    font-style: italic;
    font-size: 94px;
    color: #EFE0C2;
    letter-spacing: -0.008em;
    margin-left: 1px;
    text-shadow: 0 2px 18px rgba(8, 10, 18, 0.55);
  }}
  .swash-row {{
    position: relative;
    width: 390px;
    margin: -2px auto 0;
    height: 36px;
  }}
  .swash-svg {{
    position: absolute;
    left: 0; top: 0;
    width: 390px; height: 34px;
  }}
  .companion-note {{
    position: absolute;
    right: 22px; top: 7px;
    font-family: 'CrimsonIt', Georgia, serif;
    font-style: italic;
    font-size: 22px;
    letter-spacing: 0.14em;
    color: #E5CD96;
    padding: 0 4px;
    line-height: 1;
    text-shadow: 0 2px 12px rgba(10, 12, 20, 0.92);
  }}
  .title-zh-row {{
    margin: 24px auto 0;
    width: 330px;
    display: flex; align-items: center; justify-content: center; gap: 13px;
  }}
  .zh-rule {{ flex: 1; height: 0.9px; background: rgba(226, 200, 145, 0.56); }}
  .title-zh-balance {{
    width: 20px; height: 20px;
    display: inline-flex; align-items: center; justify-content: center;
    flex-shrink: 0;
  }}
  .title-zh-balance::before {{
    content: "";
    width: 4.5px; height: 4.5px;
    border: 1px solid rgba(226, 200, 145, 0.72);
    transform: rotate(45deg);
  }}
  .title-zh {{
    font-family: 'DisplaySong', 'Adobe Song Std', serif;
    font-size: 28px;
    letter-spacing: 0.34em;
    padding-left: 0.34em;
    color: #F4ECE0;
    line-height: 1;
  }}
  .wax-seal {{
    display: inline-flex; align-items: center; justify-content: center;
    width: 20px; height: 20px;
    background: #5D2229;
    border: 1px solid #C3A367;
    color: #F5EEE2;
    font-family: 'DisplaySong', serif;
    font-size: 11px;
    line-height: 1;
    flex-shrink: 0;
    box-shadow: inset 0 0 0 1px rgba(245, 238, 226, 0.18);
  }}
  .title-sub {{
    margin-top: 13px;
    font-family: 'Italiana', Georgia, serif;
    font-size: 12px;
    letter-spacing: 0.28em;
    padding-left: 0.28em;
    color: #D6BA82;
    text-transform: uppercase;
  }}

  /* Corner editorial metadata */
  .meta-tl {{
    position: absolute; top: 24px; left: 48px; z-index: 8;
    font-family: 'GeistMono', monospace; font-size: 9.2px;
    letter-spacing: 0.22em; color: rgba(226, 200, 145, 0.84);
    border-left: 2px solid #C3A367;
    padding-left: 9px;
  }}
  .meta-tl::after {{
    content: "";
    display: block;
    width: 44px; height: 0.7px;
    background: rgba(226, 200, 145, 0.38);
    margin-top: 5px;
  }}
  .meta-tr {{
    position: absolute; top: 22px; right: 48px; z-index: 8;
    text-align: right; color: #F5EEE2;
  }}
  .meta-tr .yr {{
    font-family: 'GloockSerif', Georgia, serif;
    font-size: 26px; line-height: 0.96; letter-spacing: 0.04em;
    display: flex; align-items: center; justify-content: flex-end; gap: 9px;
  }}
  .meta-tr .yr-diamond {{
    display: inline-block; width: 9px; height: 9px;
    border: 1.3px solid #E2C891; background: #5D2229;
    transform: rotate(45deg);
  }}
  .meta-tr .zh {{
    font-family: 'DisplaySong', serif; font-size: 13.5px;
    letter-spacing: 0.22em; color: #EFE7D6; margin-top: 3px;
  }}
  .meta-tr .tag {{
    font-family: 'BodySong', serif; font-size: 10px;
    letter-spacing: 0.14em; color: #C3A367; margin-top: 2px;
  }}
  .meta-bl {{
    position: absolute; bottom: 18px; left: 48px; z-index: 8;
    background: rgba(18, 21, 30, 0.92);
    border-left: 2.5px solid #5D2229;
    border-top: 0.7px solid rgba(226, 200, 145, 0.30);
    border-right: 0.7px solid rgba(226, 200, 145, 0.30);
    border-bottom: 0.7px solid rgba(226, 200, 145, 0.30);
    padding: 7px 14px 6px;
  }}
  .meta-bl .line1 {{
    font-family: 'BodySong', serif; font-size: 11.5px;
    letter-spacing: 0.08em; color: #F2EAD9;
  }}
  .meta-bl .line2 {{
    font-family: 'GeistMono', monospace; font-size: 8.6px;
    letter-spacing: 0.18em; color: #C3A367; margin-top: 3px;
  }}
  .meta-br {{
    position: absolute; bottom: 18px; right: 48px; z-index: 8;
    background: rgba(18, 21, 30, 0.92);
    padding: 8px 13px;
    font-family: 'GeistMono', monospace; font-size: 9.6px;
    letter-spacing: 0.20em; color: #E2C891;
    border-right: 2.5px solid #C3A367;
    border-top: 0.7px solid rgba(226, 200, 145, 0.30);
    border-left: 0.7px solid rgba(226, 200, 145, 0.30);
    border-bottom: 0.7px solid rgba(226, 200, 145, 0.30);
  }}
</style>
</head>
<body>
<div class="canvas">
  <svg class="layer" viewBox="0 0 1280 640" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="wingLeftBg" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#192030"/>
        <stop offset="100%" stop-color="#12151E"/>
      </linearGradient>
      <linearGradient id="wingRightBg" x1="1" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#1A1D2B"/>
        <stop offset="100%" stop-color="#12151E"/>
      </linearGradient>
      <linearGradient id="frescoArchLeft" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#4B5F7D"/>
        <stop offset="52%" stop-color="#314159"/>
        <stop offset="100%" stop-color="#1A2232"/>
      </linearGradient>
      <linearGradient id="champagneCol" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stop-color="#8A6E40"/>
        <stop offset="28%" stop-color="#E2C891"/>
        <stop offset="58%" stop-color="#C3A367"/>
        <stop offset="100%" stop-color="#765D33"/>
      </linearGradient>
      <linearGradient id="spireVelvet" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#1C2233"/>
        <stop offset="46%" stop-color="#141824"/>
        <stop offset="100%" stop-color="#0E111A"/>
      </linearGradient>
      <radialGradient id="spireSkylight" cx="50%" cy="22%" r="48%">
        <stop offset="0%" stop-color="#E8DBC6" stop-opacity="0.11"/>
        <stop offset="58%" stop-color="#4B5F7D" stop-opacity="0.06"/>
        <stop offset="100%" stop-color="#141824" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="moonChampagne" x1="0.1" y1="0" x2="0.9" y2="1">
        <stop offset="0%" stop-color="#E9D3A3"/>
        <stop offset="58%" stop-color="#C3A367"/>
        <stop offset="100%" stop-color="#7A6035"/>
      </linearGradient>
      <clipPath id="leftArchClip">
        <path d="M 60,388 L 60,188 A 126,126 0 0 1 312,188 L 312,388 Z"/>
      </clipPath>
      <clipPath id="spireClip">
        <path d="M 640,24 L 444,264 C 428,284 396,298 378,318 L 398,568 L 882,568 L 902,318 C 884,298 852,284 836,264 Z"/>
      </clipPath>
      {_botanical_filigree_pattern()}
    </defs>

    <!-- Soft nocturnal slate-indigo ground planes -->
    <rect width="1280" height="640" fill="#12151E"/>
    <rect x="0" y="0" width="404" height="488" fill="url(#wingLeftBg)"/>
    <rect x="876" y="0" width="404" height="488" fill="url(#wingRightBg)"/>
    <!-- Subtle diagonal fresco plane cuts -->
    <polygon points="0,0 245,0 132,488 0,488" fill="#2A364B" fill-opacity="0.34"/>
    <polygon points="1035,0 1280,0 1280,488 1148,488" fill="#3B232A" fill-opacity="0.28"/>
    <line x1="0" y1="14" x2="1280" y2="14" stroke="#C3A367" stroke-opacity="0.30" stroke-width="1"/>

    <!-- ==================== LEFT WING (DUSTY PRUSSIAN SLATE) ==================== -->
    <path d="M 60,388 L 60,188 A 126,126 0 0 1 312,188 L 312,388 Z" fill="url(#frescoArchLeft)"/>
    <g clip-path="url(#leftArchClip)">
      <circle cx="258" cy="204" r="134" fill="#161C2B" fill-opacity="0.58"/>
      {_build_astrolabe_rays(224, 344)}
      {_star4(186, 134, 22, "#F5EEE2", 0.90)}
      <line x1="186" y1="90" x2="186" y2="178" stroke="#E2C891" stroke-width="0.9" stroke-opacity="0.46"/>
    </g>
    <path d="M 60,388 L 60,188 A 126,126 0 0 1 312,188 L 312,388" fill="none" stroke="#E2C891" stroke-width="1.35" stroke-opacity="0.72"/>
    <path d="M 70,388 L 70,190 A 116,116 0 0 1 302,190 L 302,388" fill="none" stroke="#F5EEE2" stroke-width="0.65" stroke-opacity="0.24"/>

    <!-- Recessed slate fluted arch pillar behind staircase -->
    <rect x="130" y="294" width="64" height="194" fill="#20283A"/>
    <path d="M 130,294 A 32,32 0 0 1 194,294" fill="#20283A"/>
    <line x1="146" y1="274" x2="146" y2="488" stroke="#364760" stroke-width="1.8" stroke-opacity="0.65"/>
    <line x1="162" y1="264" x2="162" y2="488" stroke="#364760" stroke-width="1.8" stroke-opacity="0.65"/>
    <line x1="178" y1="274" x2="178" y2="488" stroke="#364760" stroke-width="1.8" stroke-opacity="0.65"/>

    {stairs_svg}
    {border_far_l}
    {left_strings}

    <!-- Lower-left inlaid stone mosaic plinth -->
    <rect x="0" y="488" width="404" height="152" fill="#171B26"/>
    {mosaic_l_top}
    {base_tiles_l}
    <line x1="0" y1="488" x2="404" y2="488" stroke="#E8DBC6" stroke-width="1.8"/>

    {col_left}
    <polygon points="108,488 119,499 108,510 97,499" fill="#141824" stroke="#E2C891" stroke-width="1.3"/>
    <polygon points="108,494 113,499 108,504 103,499" fill="#E2C891"/>

    <!-- ==================== RIGHT WING (INDIGO MOON & BURGUNDY BOTANICAL) ==================== -->
    <g>
      <circle cx="1044" cy="146" r="106" fill="url(#moonChampagne)"/>
      <circle cx="1008" cy="122" r="96" fill="#191D2A"/>
      <circle cx="1044" cy="146" r="134" fill="none" stroke="#E2C891" stroke-opacity="0.22" stroke-width="0.9"/>
      <circle cx="1044" cy="146" r="146" fill="none" stroke="#F5EEE2" stroke-opacity="0.12" stroke-width="0.7" stroke-dasharray="2 6"/>
      {_star4(978, 92, 8.5, "#F5EEE2", 0.78)}
      {_star4(1148, 224, 6.5, "#E2C891", 0.72)}
    </g>

    <!-- Tall burgundy-charcoal botanical filigree alcove -->
    <path d="M 968,488 L 968,334 A 120,120 0 0 1 1208,334 L 1208,488 Z" fill="url(#burgundyBotanical)"/>
    <path d="M 968,488 L 968,334 A 120,120 0 0 1 1208,334 L 1208,488" fill="none" stroke="#C3A367" stroke-width="1.35" stroke-opacity="0.68"/>
    <path d="M 980,488 L 980,336 A 108,108 0 0 1 1196,336 L 1196,488" fill="none" stroke="#E2C891" stroke-width="0.65" stroke-opacity="0.26"/>

    {border_far_r}
    {right_strings}

    <!-- Lower-right inlaid stone mosaic plinth -->
    <rect x="876" y="488" width="404" height="152" fill="#171B26"/>
    {mosaic_r_top}
    {base_tiles_r}
    <line x1="876" y1="488" x2="1280" y2="488" stroke="#E8DBC6" stroke-width="1.8"/>

    {col_right}
    <polygon points="1172,488 1183,499 1172,510 1161,499" fill="#141824" stroke="#E2C891" stroke-width="1.3"/>
    <polygon points="1172,494 1177,499 1172,504 1167,499" fill="#E2C891"/>

    <!-- ==================== CENTER SANCTUARY PAVILION (NO RED STRIPE!) ==================== -->
    <path d="M 640,18 L 434,262 C 418,282 384,296 366,316 L 388,574 L 892,574 L 914,316 C 896,296 862,282 846,262 Z" fill="#090B11" fill-opacity="0.62"/>
    <path d="M 640,24 L 444,264 C 428,284 396,298 378,318 L 398,568 L 882,568 L 902,318 C 884,298 852,284 836,264 Z"
          fill="url(#spireVelvet)" stroke="#C3A367" stroke-width="2.0"/>

    <g clip-path="url(#spireClip)">
      <!-- Gentle upper parchment skylight wash -->
      <rect x="378" y="24" width="524" height="544" fill="url(#spireSkylight)"/>

      <!-- Subtle concentric gothic inner arch ribs (replaces loud red stripe with refined architecture!) -->
      <path d="M 640,44 L 456,270 C 442,288 410,302 394,320 L 412,556 L 868,556 L 886,320 C 870,302 838,288 824,270 Z"
            fill="none" stroke="#E2C891" stroke-opacity="0.48" stroke-width="1.05"/>
      <path d="M 640,68 L 470,278 C 456,296 426,308 412,324 L 428,546 L 852,546 L 868,324 C 854,308 824,296 810,278 Z"
            fill="none" stroke="#4B5F7D" stroke-opacity="0.34" stroke-width="0.9"/>

      <!-- Delicate celestial halo arc behind emblem -->
      <circle cx="640" cy="126" r="68" fill="none" stroke="#E2C891" stroke-opacity="0.16" stroke-width="0.9" stroke-dasharray="2 5"/>
      <circle cx="640" cy="126" r="96" fill="none" stroke="#4B5F7D" stroke-opacity="0.18" stroke-width="0.8"/>

      <!-- Etched champagne-gold botanical sprigs flanking inner pilasters -->
      {_spire_botanical_scroll(-1)}
      {_spire_botanical_scroll(1)}

      <!-- Subtle footer architectural filigree -->
      <line x1="474" y1="520" x2="612" y2="520" stroke="#C3A367" stroke-opacity="0.34" stroke-width="0.85"/>
      <line x1="668" y1="520" x2="806" y2="520" stroke="#C3A367" stroke-opacity="0.34" stroke-width="0.85"/>
      <polygon points="640,510 649,520 640,530 631,520" fill="#141824" stroke="#E2C891" stroke-width="1.2"/>
      <polygon points="640,515 645,520 640,525 635,520" fill="#C3A367"/>
      {_star4(514, 210, 6.5, "#E2C891", 0.56)}
      {_star4(766, 210, 6.5, "#E2C891", 0.56)}

      <!-- Delicate calligraphic side flourishes framing CYBER -->
      <path d="M 484,244 C 468,240 464,224 478,218" fill="none" stroke="#C3A367" stroke-width="1.0" stroke-opacity="0.62" stroke-linecap="round"/>
      <path d="M 796,244 C 812,240 816,224 802,218" fill="none" stroke="#C3A367" stroke-width="1.0" stroke-opacity="0.62" stroke-linecap="round"/>
      <circle cx="478" cy="218" r="1.7" fill="#E2C891" fill-opacity="0.82"/>
      <circle cx="802" cy="218" r="1.7" fill="#E2C891" fill-opacity="0.82"/>
    </g>

    <!-- Handheld-lyre emblem inside upper spire -->
    {_handheld_emblem(640, 124)}

    <!-- ==================== 3 STEPPED MUTED AGED-BURGUNDY PEDESTAL STAIRS ==================== -->
    <g>
      <rect x="398" y="568" width="484" height="24" fill="#5D2229"/>
      <rect x="398" y="568" width="484" height="2.4" fill="#E2C891" fill-opacity="0.46"/>
      <rect x="378" y="592" width="524" height="24" fill="#491A20"/>
      <rect x="378" y="592" width="524" height="2.0" fill="#C3A367" fill-opacity="0.30"/>
      <rect x="356" y="616" width="568" height="24" fill="#371318"/>
      <rect x="356" y="616" width="568" height="1.8" fill="#C3A367" fill-opacity="0.22"/>
      <line x1="398" y1="568" x2="378" y2="592" stroke="#240C10" stroke-width="1.1"/>
      <line x1="882" y1="568" x2="902" y2="592" stroke="#240C10" stroke-width="1.1"/>
      <line x1="378" y1="592" x2="356" y2="616" stroke="#1B080B" stroke-width="1.1"/>
      <line x1="902" y1="592" x2="924" y2="616" stroke="#1B080B" stroke-width="1.1"/>
      <g transform="translate(640,604)">
        <polygon points="0,-12 7,0 0,12 -7,0" fill="#1F0B0E" stroke="#C3A367" stroke-opacity="0.65" stroke-width="1.1"/>
        <circle cx="0" cy="0" r="2.2" fill="#E2C891"/>
      </g>
    </g>

    <!-- Subtle outer museum frame -->
    <rect x="12" y="12" width="1256" height="616" fill="none" stroke="#C3A367" stroke-opacity="0.26" stroke-width="1"/>
  </svg>

  <!-- Art-directed Serif Typography Lockup -->
  <div class="spire-title-wrap">
    <div class="title-line1">CYBER</div>
    <div class="title-ornament-bridge">
      <span class="bridge-line"></span>
      <span class="bridge-diamond"></span>
      <span class="bridge-line r"></span>
    </div>
    <div class="title-line2">
      <span class="cap-h">H</span><span class="rest-it">andheld</span>
    </div>
    <div class="swash-row">
      <svg class="swash-svg" viewBox="0 0 390 34" fill="none" xmlns="http://www.w3.org/2000/svg">
        <path d="M 16,17 C 68,27 136,11 206,18" stroke="#E2C891" stroke-width="1.25" stroke-linecap="round" stroke-opacity="0.86"/>
        <path d="M 38,23 C 88,29 138,19 182,21" stroke="#C3A367" stroke-width="0.65" stroke-linecap="round" stroke-opacity="0.42"/>
        <circle cx="16" cy="17" r="1.9" fill="#E2C891"/>
        <circle cx="206" cy="18" r="1.5" fill="#F5EEE2" fill-opacity="0.85"/>
        <path d="M 366,17 C 372,15 376,13 380,10" stroke="#E2C891" stroke-width="0.95" stroke-linecap="round" stroke-opacity="0.62"/>
        <circle cx="380" cy="10" r="1.6" fill="#F5EEE2"/>
      </svg>
      <div class="companion-note">Companion</div>
    </div>
    <div class="title-zh-row">
      <span class="zh-rule"></span>
      <span class="title-zh-balance"></span>
      <span class="title-zh">赛博掌机</span>
      <span class="wax-seal">冬</span>
      <span class="zh-rule"></span>
    </div>
    <div class="title-sub">OPEN-SOURCE EMULATOR COMPANION</div>
  </div>

  <!-- Editorial corner metadata -->
  <div class="meta-tl">EDITION 01 &nbsp;·&nbsp; WINTER PREVIEW</div>
  <div class="meta-tr">
    <div class="yr"><span class="yr-diamond"></span>2026</div>
    <div class="zh">赛博掌机</div>
    <div class="tag">开源桌面掌机计划</div>
  </div>
  <div class="meta-bl">
    <div class="line1">适合家里没有多余备用机的赛博家庭（不是）</div>
    <div class="line2">MIT &nbsp;·&nbsp; PYTHON 3.10+ &nbsp;·&nbsp; DIRECTML GPU</div>
  </div>
  <div class="meta-br">© CYBER-HANDHELD</div>

  <!-- Tactile vintage lithograph patina & archival paper grain -->
  <canvas id="patina" class="layer patina" width="1280" height="640"></canvas>
  <canvas id="grain" class="layer grain" width="1280" height="640"></canvas>
  <div class="layer vignette"></div>
</div>

<script>
(() => {{
  let seed = 20261226;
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

  const pw = 320, ph = 160;
  const off = document.createElement('canvas');
  off.width = pw; off.height = ph;
  const octx = off.getContext('2d');
  const id = octx.createImageData(pw, ph);
  for (let y = 0; y < ph; y++) {{
    for (let x = 0; x < pw; x++) {{
      const u = x / pw, v = y / ph;
      const n = fbm(u * 8.5 + 2.1, v * 4.8 + 1.4, 4);
      const streak = fbm(u * 18.0, v * 1.4, 2);
      const val = Math.floor(92 + n * 72 + (streak - 0.5) * 26);
      const i = (y * pw + x) * 4;
      id.data[i] = Math.min(255, val + 10);
      id.data[i + 1] = Math.min(255, val + 6);
      id.data[i + 2] = Math.min(255, val + 1);
      id.data[i + 3] = 255;
    }}
  }}
  octx.putImageData(id, 0, 0);
  const pctx = document.getElementById('patina').getContext('2d');
  pctx.drawImage(off, 0, 0, 1280, 640);

  for (let i = 0; i < 820; i++) {{
    const x = rand() * 1280, y = rand() * 640;
    const isLight = rand() < 0.56;
    const r = rand() < 0.86 ? 0.5 + rand() * 0.85 : 1.2 + rand() * 1.3;
    pctx.fillStyle = isLight
      ? `rgba(245, 238, 226, ${{0.07 + rand() * 0.14}})`
      : `rgba(14, 17, 26, ${{0.14 + rand() * 0.22}})`;
    pctx.beginPath();
    pctx.arc(x, y, r, 0, Math.PI * 2);
    pctx.fill();
  }}

  const gctx = document.getElementById('grain').getContext('2d');
  const sd = gctx.createImageData(1280, 640);
  const arr = sd.data;
  for (let i = 0; i < arr.length; i += 4) {{
    const g = 128 + Math.floor((rand() - 0.5) * 76);
    arr[i] = Math.min(255, g + 2);
    arr[i + 1] = Math.min(255, g + 1);
    arr[i + 2] = Math.max(0, g - 1);
    arr[i + 3] = 40;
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
        print(f"Rendered [editorial-serif] -> {out_path} ({out_path.stat().st_size} bytes)")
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
