"""Render Art-Deco architectural collage GitHub cover (1280x640 @ 2x) via handcrafted SVG + Canvas + Playwright.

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

    big_shoulders = _find_font(
        canvas_fonts / "BigShoulders-Bold.ttf",
        canvas_fonts / "BigShouldersDisplay-Bold.ttf",
    )
    script_sig = _find_font(
        canvas_fonts / "NothingYouCouldDo-Regular.ttf",
        canvas_fonts / "CrimsonPro-Italic.ttf",
    )
    inst_reg = _find_font(canvas_fonts / "InstrumentSerif-Regular.ttf")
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
        _font_face_data("DisplayCond", big_shoulders, weight="700"),
        _font_face_data("ScriptSig", script_sig, weight="400"),
        _font_face_data("InstSerif", inst_reg, weight="400"),
        _font_face_data("Italiana", italiana, weight="400"),
        _font_face_data("GeistMono", geist_mono, weight="400"),
        _font_face_data("DisplaySong", cjk_display, weight="400"),
        _font_face_data("BodySong", cjk_body, weight="400"),
    ]
    return "\n".join(b for b in blocks if b)


def _wavy_strings(x0: float, y0: float, height: float, count: int = 5, spacing: float = 7.2, color: str = "#C7A250") -> str:
    parts = []
    segs = 20
    for i in range(count):
        bx = x0 + i * spacing
        amp = 2.6 + (i % 2) * 0.55
        phase = i * 0.35
        d = []
        for s in range(segs + 1):
            t = s / segs
            y = y0 + t * height
            x = bx + math.sin(t * math.pi * 6.0 + phase) * amp
            cmd = "M" if s == 0 else "L"
            d.append(f"{cmd} {x:.1f},{y:.1f}")
        op = 0.90 if i % 2 == 0 else 0.62
        sw = 1.6 if i == count // 2 else 1.15
        parts.append(
            f'<path d="{" ".join(d)}" fill="none" stroke="{color}" '
            f'stroke-opacity="{op:.2f}" stroke-width="{sw}" stroke-linecap="round"/>'
        )
    return "\n".join(parts)


def _checker_strip_v(x: float, y: float, cols: int, rows: int, cell: float, c_dark: str = "#161618", c_light: str = "#B69146") -> str:
    parts = []
    for r in range(rows):
        for c in range(cols):
            col = c_light if (r + c) % 2 == 0 else c_dark
            op = 0.86 if col == c_light else 0.96
            parts.append(
                f'<rect x="{x + c * cell:.1f}" y="{y + r * cell:.1f}" '
                f'width="{cell:.1f}" height="{cell:.1f}" fill="{col}" fill-opacity="{op:.2f}"/>'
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
                parts.append(f'<polygon points="{x0:.1f},{y0:.1f} {x1:.1f},{y0:.1f} {x0:.1f},{y1:.1f}" fill="{palette[i1]}" stroke="#141311" stroke-width="0.6" stroke-opacity="0.35"/>')
                parts.append(f'<polygon points="{x1:.1f},{y0:.1f} {x1:.1f},{y1:.1f} {x0:.1f},{y1:.1f}" fill="{palette[i2]}" stroke="#141311" stroke-width="0.6" stroke-opacity="0.35"/>')
            else:
                parts.append(f'<polygon points="{x0:.1f},{y0:.1f} {x1:.1f},{y0:.1f} {x1:.1f},{y1:.1f}" fill="{palette[i1]}" stroke="#141311" stroke-width="0.6" stroke-opacity="0.35"/>')
                parts.append(f'<polygon points="{x0:.1f},{y0:.1f} {x1:.1f},{y1:.1f} {x0:.1f},{y1:.1f}" fill="{palette[i2]}" stroke="#141311" stroke-width="0.6" stroke-opacity="0.35"/>')
    return "\n".join(parts)


def _fluted_column(x: float, y: float, w: float, h: float) -> str:
    """Flat Art-Deco fluted classical column stub with matte antique brass bands."""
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
            f'<rect x="{fx:.1f}" y="{shaft_y:.1f}" width="{fw * 0.52:.1f}" height="{shaft_h:.1f}" '
            f'fill="#6F5320" fill-opacity="0.52"/>'
            f'<rect x="{fx + fw * 0.52:.1f}" y="{shaft_y:.1f}" width="{fw * 0.22:.1f}" height="{shaft_h:.1f}" '
            f'fill="#EFE2BA" fill-opacity="0.22"/>'
        )
    return f"""
    <g>
      <!-- Abacus & volute cap -->
      <rect x="{x - 12:.1f}" y="{y:.1f}" width="{w + 24:.1f}" height="8" fill="#EFE7D4"/>
      <rect x="{x - 8:.1f}" y="{y + 8:.1f}" width="{w + 16:.1f}" height="{cap_h - 8:.1f}" fill="url(#brassCol)"/>
      <circle cx="{x - 3:.1f}" cy="{y + 13:.1f}" r="6.5" fill="#F2E9D5" stroke="#8D6C2C" stroke-width="1.4"/>
      <circle cx="{x + w + 3:.1f}" cy="{y + 13:.1f}" r="6.5" fill="#F2E9D5" stroke="#8D6C2C" stroke-width="1.4"/>
      <circle cx="{x - 3:.1f}" cy="{y + 13:.1f}" r="2.2" fill="#8D6C2C"/>
      <circle cx="{x + w + 3:.1f}" cy="{y + 13:.1f}" r="2.2" fill="#8D6C2C"/>
      <rect x="{x - 2:.1f}" y="{y + cap_h:.1f}" width="{w + 4:.1f}" height="{neck_h}" fill="#8B6B2D"/>
      <!-- Shaft -->
      <rect x="{x:.1f}" y="{shaft_y:.1f}" width="{w:.1f}" height="{shaft_h:.1f}" fill="url(#brassCol)"/>
      {"".join(flutes)}
      <!-- Base plinth -->
      <rect x="{x - 6:.1f}" y="{y + h - base_h:.1f}" width="{w + 12:.1f}" height="7" fill="#C9A555"/>
      <rect x="{x - 10:.1f}" y="{y + h - 9:.1f}" width="{w + 20:.1f}" height="9" fill="#E8DEC6"/>
      <!-- Crisp dark side shadow -->
      <line x1="{cx + w/2 - 2:.1f}" y1="{shaft_y:.1f}" x2="{cx + w/2 - 2:.1f}" y2="{shaft_y + shaft_h:.1f}" stroke="#2A200D" stroke-opacity="0.48" stroke-width="3"/>
    </g>
    """


def _botanical_leaf_tile() -> str:
    """Muted charcoal stylized leaf motif for the dark right alcove."""
    return (
        '<pattern id="botanicalPattern" width="44" height="58" patternUnits="userSpaceOnUse">'
        '<rect width="44" height="58" fill="#141417"/>'
        '<path d="M 22,4 C 12,16 12,32 22,44 C 32,32 32,16 22,4 Z" fill="#232327"/>'
        '<path d="M 22,8 L 22,42" stroke="#141417" stroke-width="1.2"/>'
        '<path d="M 0,33 C 9,41 9,53 0,60" fill="none" stroke="#242428" stroke-width="6"/>'
        '<path d="M 44,33 C 35,41 35,53 44,60" fill="none" stroke="#242428" stroke-width="6"/>'
        '<circle cx="22" cy="52" r="2.2" fill="#2D2B27"/>'
        '<circle cx="22" cy="24" r="1.4" fill="#3B3529"/>'
        '</pattern>'
    )


def _handheld_emblem(cx: float, cy: float) -> str:
    """Chalk-ivory geometric Art-Deco crest emblem (handheld + D-pad + 4-point star), echoing the lyre crest."""
    return f"""
    <g transform="translate({cx},{cy})">
      <!-- Outer delicate lyre-shield framing -->
      <path d="M -26,-32 C -36,-10 -32,14 -16,26 C -8,32 8,32 16,26 C 32,14 36,-10 26,-32"
            fill="none" stroke="#F3EEE4" stroke-width="2.1" stroke-linecap="round"/>
      <path d="M -20,-28 C -27,-9 -24,10 -12,20 C -6,25 6,25 12,20 C 24,10 27,-9 20,-28"
            fill="none" stroke="#F3EEE4" stroke-width="1.0" stroke-opacity="0.72"/>
      <!-- Top crown prongs -->
      <path d="M -29,-32 L -20,-32 M 20,-32 L 29,-32" stroke="#F3EEE4" stroke-width="2.2" stroke-linecap="round"/>
      <line x1="-11" y1="-26" x2="-11" y2="16" stroke="#F3EEE4" stroke-width="0.9" stroke-opacity="0.62"/>
      <line x1="11" y1="-26" x2="11" y2="16" stroke="#F3EEE4" stroke-width="0.9" stroke-opacity="0.62"/>
      <!-- Handheld screen inner diamond -->
      <polygon points="0,-24 14,-8 0,8 -14,-8" fill="#0F0F12" stroke="#F3EEE4" stroke-width="1.7"/>
      <path d="M 0,-18 Q 1.6,-9.6 10,-8 Q 1.6,-6.4 0,2 Q -1.6,-6.4 -10,-8 Q -1.6,-9.6 0,-18 Z" fill="#F3EEE4"/>
      <!-- Tiny D-pad left & button right -->
      <path d="M -18,-6 H -14 M -16,-8 V -4" stroke="#DFBE70" stroke-width="1.5" stroke-linecap="round"/>
      <circle cx="16.5" cy="-10" r="1.5" fill="#DFBE70"/>
      <circle cx="16.5" cy="-5.5" r="1.5" fill="#F3EEE4"/>
      <!-- Pedestal base -->
      <path d="M -16,32 H 16" stroke="#F3EEE4" stroke-width="2.2" stroke-linecap="round"/>
      <polygon points="0,27 5,32 0,37 -5,32" fill="#BD1E26" stroke="#F3EEE4" stroke-width="1.1"/>
      <!-- Subtle olive/circuit sprigs wrapping base -->
      <path d="M -26,28 C -20,38 -10,41 -2,40" fill="none" stroke="#F3EEE4" stroke-width="1.2" stroke-linecap="round"/>
      <path d="M 26,28 C 20,38 10,41 2,40" fill="none" stroke="#F3EEE4" stroke-width="1.2" stroke-linecap="round"/>
    </g>
    """


def _diamond_finial(cx: float, cy: float) -> str:
    return f"""
    <g transform="translate({cx},{cy})">
      <line x1="0" y1="-22" x2="0" y2="24" stroke="#C7A250" stroke-width="1.2" stroke-opacity="0.8"/>
      <polygon points="0,-16 8,-7 0,2 -8,-7" fill="none" stroke="#DFBE70" stroke-width="1.5"/>
      <polygon points="0,-11 3.5,-7 0,-3 -3.5,-7" fill="#DFBE70"/>
      <polygon points="0,2 10,12 0,22 -10,12" fill="#141417" stroke="#DFBE70" stroke-width="1.6"/>
      <polygon points="0,7 5,12 0,17 -5,12" fill="#BD1E26"/>
      <circle cx="0" cy="27" r="2" fill="#DFBE70"/>
    </g>
    """


def _spire_vine(side: int) -> str:
    """Delicate muted bronze-obsidian botanical sprig climbing the inner gothic spire wall."""
    sx = 640 + side * 162
    return f"""
    <g opacity="0.72" transform="translate({sx},0) scale({side},1)">
      <path d="M 0,536 C -10,492 8,452 -6,412 C -14,386 -4,364 -10,338" fill="none" stroke="#2D271E" stroke-width="1.8"/>
      <path d="M -2,504 C -18,494 -22,482 -14,478 C -6,474 0,486 -2,504 Z" fill="#2A251D"/>
      <path d="M 2,472 C 16,462 20,450 12,446 C 4,442 0,454 2,472 Z" fill="#2A251D"/>
      <path d="M -4,436 C -20,426 -24,414 -16,410 C -8,406 -2,418 -4,436 Z" fill="#2A251D"/>
      <path d="M -3,398 C 12,388 15,376 7,373 C -1,370 -3,382 -3,398 Z" fill="#2A251D"/>
      <path d="M -8,366 C -22,356 -24,346 -17,343 C -10,340 -6,352 -8,366 Z" fill="#2A251D"/>
    </g>
    """


def _build_sunburst_arch_rays(cx: float, cy: float) -> str:
    parts = []
    angles = range(-165, 16, 15)
    for idx, deg in enumerate(angles):
        rad = math.radians(deg)
        r_in = 16
        r_out = 190 if idx % 2 == 0 else 155
        spread = 0.095 if idx % 2 == 0 else 0.055
        x1, y1 = cx + math.cos(rad - spread) * r_in, cy + math.sin(rad - spread) * r_in
        x2, y2 = cx + math.cos(rad) * r_out, cy + math.sin(rad) * r_out
        x3, y3 = cx + math.cos(rad + spread) * r_in, cy + math.sin(rad + spread) * r_in
        parts.append(
            f'<polygon points="{x1:.1f},{y1:.1f} {x2:.1f},{y2:.1f} {x3:.1f},{y3:.1f}" '
            f'fill="#DFC072" fill-opacity="{0.62 if idx % 2 == 0 else 0.34:.2f}"/>'
        )
    return "\n".join(parts)


def _render_html(font_css: str) -> str:
    left_strings = _wavy_strings(338, 22, 260, count=5, spacing=7.4, color="#CFA957")
    right_strings = _wavy_strings(908, 22, 336, count=5, spacing=7.4, color="#CFA957")

    checker_far_l = _checker_strip_v(18, 128, 2, 16, 12.5, "#151517", "#B89347")
    checker_mid_l = _checker_strip_v(384, 300, 2, 14, 11.5, "#151517", "#A9853B")
    checker_mid_r = _checker_strip_v(874, 300, 2, 14, 11.5, "#151517", "#A9853B")
    checker_far_r = _checker_strip_v(1238, 128, 2, 16, 12.5, "#151517", "#B89347")

    mosaic_palette_l = ["#EFE8D8", "#C8A456", "#8F6E2E", "#5A5044", "#242220", "#DFCFA9"]
    mosaic_palette_r = ["#E9E0CC", "#BF9A4E", "#846427", "#4F483E", "#1F1E1D", "#D6C399"]

    mosaic_l_top = _mosaic_plinth(0, 488, 398, 92, 9, 2, mosaic_palette_l, seed_off=1)
    mosaic_r_top = _mosaic_plinth(882, 488, 398, 92, 9, 2, mosaic_palette_r, seed_off=4)

    check_base_l = "".join(
        f'<rect x="{c * 24:.1f}" y="{580 + r * 20:.1f}" width="24" height="20" '
        f'fill="{"#B99446" if (r + c) % 2 == 0 else "#1B1A19"}" fill-opacity="{"0.88" if (r + c) % 2 == 0 else "0.96"}"/>'
        for r in range(3)
        for c in range(17)
    )
    check_base_r = "".join(
        f'<rect x="{876 + c * 24:.1f}" y="{580 + r * 20:.1f}" width="24" height="20" '
        f'fill="{"#B99446" if (r + c) % 2 == 0 else "#1B1A19"}" fill-opacity="{"0.88" if (r + c) % 2 == 0 else "0.96"}"/>'
        for r in range(3)
        for c in range(17)
    )

    col_left = _fluted_column(52, 388, 72, 114)
    col_right = _fluted_column(1156, 388, 72, 114)

    # Stepped chalk-ivory staircase on left wing ascending right toward the spire
    stairs_svg = """
    <g>
      <polygon points="108,488 108,448 164,448 164,412 220,412 220,376 276,376 276,340 330,340 330,308 386,308 386,488" fill="#F2ECE0"/>
      <!-- Crisp stair riser shading -->
      <rect x="108" y="448" width="56" height="4" fill="#CFC3AA"/>
      <rect x="164" y="412" width="56" height="4" fill="#CFC3AA"/>
      <rect x="220" y="376" width="56" height="4" fill="#CFC3AA"/>
      <rect x="276" y="340" width="54" height="4" fill="#CFC3AA"/>
      <rect x="330" y="308" width="56" height="4" fill="#CFC3AA"/>
      <!-- Thin brass edge lines -->
      <line x1="164" y1="448" x2="164" y2="488" stroke="#9F803E" stroke-width="0.9" stroke-opacity="0.32"/>
      <line x1="220" y1="412" x2="220" y2="488" stroke="#9F803E" stroke-width="0.9" stroke-opacity="0.32"/>
      <line x1="276" y1="376" x2="276" y2="488" stroke="#9F803E" stroke-width="0.9" stroke-opacity="0.32"/>
      <line x1="330" y1="340" x2="330" y2="488" stroke="#9F803E" stroke-width="0.9" stroke-opacity="0.32"/>
      <!-- Chess-pin geometric balusters -->
      <g fill="#F3EEE4" stroke="#242220" stroke-width="1.1">
        <path d="M 186,412 L 188,390 L 196,390 L 198,412 Z"/>
        <circle cx="192" cy="385" r="4.6"/>
        <path d="M 242,376 L 244,354 L 252,354 L 254,376 Z"/>
        <circle cx="248" cy="349" r="4.6"/>
        <path d="M 298,340 L 300,318 L 308,318 L 310,340 Z"/>
        <circle cx="304" cy="313" r="4.6"/>
        <path d="M 352,308 L 354,288 L 361,288 L 363,308 Z"/>
        <circle cx="357.5" cy="283" r="4.2"/>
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
    background: #0D0D0F;
    color: #F3EEE4;
    -webkit-font-smoothing: antialiased;
  }}
  .canvas {{
    position: relative;
    width: 1280px; height: 640px; overflow: hidden;
    background: #0E0E10;
  }}
  .layer {{ position: absolute; inset: 0; width: 1280px; height: 640px; pointer-events: none; }}
  .patina {{ opacity: 0.48; mix-blend-mode: overlay; }}
  .speckle {{ opacity: 0.58; mix-blend-mode: soft-light; }}
  .vignette {{
    background: radial-gradient(ellipse 78% 82% at 50% 48%, transparent 52%, rgba(0, 0, 0, 0.54) 100%);
  }}

  /* Center spire display typography */
  .spire-title-wrap {{
    position: absolute;
    left: 410px; top: 204px; width: 460px;
    text-align: center;
    z-index: 6;
    pointer-events: none;
  }}
  .title-main {{
    font-family: 'DisplayCond', 'Impact', sans-serif;
    font-weight: 700;
    font-size: 102px;
    line-height: 0.85;
    letter-spacing: 0.02em;
    color: #F3EEE4;
    text-transform: uppercase;
    text-shadow: 0 2px 0 rgba(10, 10, 12, 0.72);
  }}
  .title-main .row2 {{
    display: block;
    font-size: 82px;
    letter-spacing: 0.03em;
    margin-top: 2px;
  }}
  .sig-script {{
    position: absolute;
    right: 54px; top: 142px;
    font-family: 'ScriptSig', cursive;
    font-size: 42px;
    line-height: 1;
    color: #E7C878;
    -webkit-text-stroke: 4px #0F0F12;
    paint-order: stroke fill;
    transform: rotate(-7deg);
    letter-spacing: 0.01em;
    text-shadow: 0 2px 8px rgba(0, 0, 0, 0.78);
  }}
  .title-rule-row {{
    margin: 48px auto 0;
    width: 262px;
    display: flex; align-items: center; justify-content: center; gap: 14px;
  }}
  .title-rule {{ flex: 1; height: 1px; background: rgba(199, 162, 80, 0.72); }}
  .title-zh {{
    font-family: 'DisplaySong', 'Adobe Song Std', serif;
    font-size: 27px;
    letter-spacing: 0.34em;
    padding-left: 0.34em;
    color: #F3EEE4;
    line-height: 1;
  }}
  .title-sub {{
    margin-top: 11px;
    font-family: 'GeistMono', monospace;
    font-size: 9.6px;
    letter-spacing: 0.25em;
    color: #D4B05E;
    text-transform: uppercase;
  }}

  /* Corner editorial metadata */
  .meta-tl {{
    position: absolute; top: 24px; left: 48px; z-index: 8;
    font-family: 'GeistMono', monospace; font-size: 9.4px;
    letter-spacing: 0.22em; color: rgba(223, 190, 112, 0.84);
    border-left: 2px solid #C7A250;
    padding-left: 9px;
  }}
  .meta-tr {{
    position: absolute; top: 20px; right: 48px; z-index: 8;
    text-align: right; color: #F3EEE4;
  }}
  .meta-tr .yr {{
    font-family: 'DisplayCond', sans-serif; font-weight: 700;
    font-size: 28px; line-height: 0.92; letter-spacing: 0.04em;
    display: flex; align-items: center; justify-content: flex-end; gap: 8px;
  }}
  .meta-tr .yr-diamond {{
    display: inline-block; width: 10px; height: 10px;
    border: 1.4px solid #DFBE70; background: #BD1E26;
    transform: rotate(45deg) translateY(-1px);
  }}
  .meta-tr .zh {{
    font-family: 'DisplaySong', serif; font-size: 14px;
    letter-spacing: 0.20em; color: #EFE8D9; margin-top: 3px;
  }}
  .meta-tr .tag {{
    font-family: 'BodySong', serif; font-size: 10px;
    letter-spacing: 0.14em; color: #CFA957; margin-top: 2px;
  }}
  .meta-bl {{
    position: absolute; bottom: 18px; left: 48px; z-index: 8;
    background: rgba(12, 12, 14, 0.92);
    border-left: 2.5px solid #BD1E26;
    border-top: 0.7px solid rgba(199, 162, 80, 0.28);
    border-right: 0.7px solid rgba(199, 162, 80, 0.28);
    border-bottom: 0.7px solid rgba(199, 162, 80, 0.28);
    padding: 7px 14px 6px;
  }}
  .meta-bl .line1 {{
    font-family: 'BodySong', serif; font-size: 11.5px;
    letter-spacing: 0.08em; color: #EFE8D9;
  }}
  .meta-bl .line2 {{
    font-family: 'GeistMono', monospace; font-size: 8.8px;
    letter-spacing: 0.18em; color: #CFA957; margin-top: 3px;
  }}
  .meta-br {{
    position: absolute; bottom: 18px; right: 48px; z-index: 8;
    background: rgba(12, 12, 14, 0.92);
    padding: 8px 13px;
    font-family: 'GeistMono', monospace; font-size: 9.8px;
    letter-spacing: 0.20em; color: #DFBE70;
    border-right: 2.5px solid #C7A250;
    border-top: 0.7px solid rgba(199, 162, 80, 0.28);
    border-left: 0.7px solid rgba(199, 162, 80, 0.28);
    border-bottom: 0.7px solid rgba(199, 162, 80, 0.28);
  }}
</style>
</head>
<body>
<div class="canvas">
  <!-- Main architectural collage vector composition -->
  <svg class="layer" viewBox="0 0 1280 640" xmlns="http://www.w3.org/2000/svg">
    <defs>
      <linearGradient id="brassFoil" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0%" stop-color="#DFBE70"/>
        <stop offset="45%" stop-color="#B99344"/>
        <stop offset="100%" stop-color="#806024"/>
      </linearGradient>
      <linearGradient id="brassCol" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stop-color="#8C6A29"/>
        <stop offset="28%" stop-color="#DFBE70"/>
        <stop offset="56%" stop-color="#C6A04D"/>
        <stop offset="100%" stop-color="#76561F"/>
      </linearGradient>
      <linearGradient id="archGoldSky" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#D8B665"/>
        <stop offset="42%" stop-color="#9A7633"/>
        <stop offset="100%" stop-color="#221E18"/>
      </linearGradient>
      <linearGradient id="spireBody" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#19191C"/>
        <stop offset="50%" stop-color="#121215"/>
        <stop offset="100%" stop-color="#0B0B0D"/>
      </linearGradient>
      <linearGradient id="crimsonSpine" x1="0" y1="0" x2="1" y2="0">
        <stop offset="0%" stop-color="#911318"/>
        <stop offset="50%" stop-color="#C21F26"/>
        <stop offset="100%" stop-color="#8A1217"/>
      </linearGradient>
      <linearGradient id="moonGrad" x1="0.1" y1="0" x2="0.9" y2="1">
        <stop offset="0%" stop-color="#DEC077"/>
        <stop offset="58%" stop-color="#A68238"/>
        <stop offset="100%" stop-color="#5E4619"/>
      </linearGradient>
      <clipPath id="leftArchClip">
        <path d="M 62,388 L 62,190 A 132,132 0 0 1 326,190 L 326,388 Z"/>
      </clipPath>
      <clipPath id="rightArchClip">
        <path d="M 956,488 L 956,336 A 126,126 0 0 1 1208,336 L 1208,488 Z"/>
      </clipPath>
      <clipPath id="spireClip">
        <path d="M 640,26 L 456,282 C 446,296 420,308 408,322 L 424,568 L 856,568 L 872,322 C 860,308 834,296 824,282 Z"/>
      </clipPath>
      {_botanical_leaf_tile()}
    </defs>

    <!-- Matte obsidian architectural ground planes -->
    <rect width="1280" height="640" fill="#0E0E10"/>
    <!-- Flanking subtle architectural side panels -->
    <rect x="0" y="0" width="414" height="488" fill="#131316"/>
    <rect x="866" y="0" width="414" height="488" fill="#111114"/>
    <!-- Subtle diagonal light-cut behind left and right wings -->
    <polygon points="0,0 245,0 130,488 0,488" fill="#19181A"/>
    <polygon points="1035,0 1280,0 1280,488 1150,488" fill="#171618"/>
    <!-- Crisp matte antique-brass vertical framing rules -->
    <line x1="414" y1="0" x2="414" y2="580" stroke="#C7A250" stroke-opacity="0.28" stroke-width="1"/>
    <line x1="866" y1="0" x2="866" y2="580" stroke="#C7A250" stroke-opacity="0.28" stroke-width="1"/>
    <!-- Top brass gallery hairline -->
    <line x1="0" y1="14" x2="1280" y2="14" stroke="#C7A250" stroke-opacity="0.34" stroke-width="1"/>

    <!-- ==================== LEFT WING ==================== -->
    <!-- Tall antique gold-foil arched niche -->
    <path d="M 62,388 L 62,190 A 132,132 0 0 1 326,190 L 326,388 Z" fill="url(#archGoldSky)"/>
    <g clip-path="url(#leftArchClip)">
      <!-- Subtle matte dark inner sky curve -->
      <circle cx="274" cy="212" r="142" fill="#141416" fill-opacity="0.76"/>
      <circle cx="274" cy="212" r="154" fill="none" stroke="#DFBE70" stroke-opacity="0.28" stroke-width="0.9" stroke-dasharray="3 5"/>
      <!-- Clean architectural sunburst fan rising behind the staircase -->
      {_build_sunburst_arch_rays(232, 342)}
      <!-- Delicate architectural diamond star -->
      <polygon points="194,108 202,126 220,134 202,142 194,160 186,142 168,134 186,126" fill="#F3EEE4" fill-opacity="0.92"/>
      <line x1="194" y1="84" x2="194" y2="184" stroke="#F3EEE4" stroke-width="1" stroke-opacity="0.58"/>
    </g>
    <path d="M 62,388 L 62,190 A 132,132 0 0 1 326,190 L 326,388" fill="none" stroke="#C7A250" stroke-width="1.6" stroke-opacity="0.78"/>

    <!-- Secondary dark fluted arch pillar behind stairs -->
    <rect x="134" y="294" width="66" height="194" fill="#1B1A19"/>
    <path d="M 134,294 A 33,33 0 0 1 200,294" fill="#1B1A19"/>
    <line x1="148" y1="274" x2="148" y2="488" stroke="#302D29" stroke-width="2"/>
    <line x1="167" y1="264" x2="167" y2="488" stroke="#302D29" stroke-width="2"/>
    <line x1="186" y1="274" x2="186" y2="488" stroke="#302D29" stroke-width="2"/>

    <!-- Stepped chalk-ivory staircase ascending to spire -->
    {stairs_svg}

    <!-- Left checkered strips & wavy antique-gold strings -->
    {checker_far_l}
    {checker_mid_l}
    {left_strings}

    <!-- Lower-left triangulated mosaic plinth & checkered marble base -->
    <rect x="0" y="488" width="424" height="152" fill="#151413"/>
    {mosaic_l_top}
    {check_base_l}
    <line x1="0" y1="488" x2="424" y2="488" stroke="#E8DEC6" stroke-width="2"/>

    <!-- Left fluted gold classical column stub -->
    {col_left}
    <!-- Minimalist antique brass diamond seam accent -->
    <polygon points="108,488 120,500 108,512 96,500" fill="#141417" stroke="#DFBE70" stroke-width="1.5"/>
    <polygon points="108,494 114,500 108,506 102,500" fill="#DFBE70"/>

    <!-- ==================== RIGHT WING ==================== -->
    <!-- Upper obsidian chamber & matte antique-gold crescent moon -->
    <g>
      <circle cx="1034" cy="148" r="108" fill="url(#moonGrad)"/>
      <circle cx="998" cy="124" r="98" fill="#111114"/>
      <circle cx="1034" cy="148" r="108" fill="none" stroke="#DFBE70" stroke-width="0.9" stroke-opacity="0.34"/>
    </g>
    <!-- Faint circular astrolabe hairline framing moon -->
    <circle cx="1034" cy="148" r="134" fill="none" stroke="#C7A250" stroke-opacity="0.18" stroke-width="1"/>
    <!-- Dark stepped corner blocks at top right behind title -->
    <path d="M 866,0 H 996 V 32 H 962 V 62 H 928 V 92 H 866 Z" fill="#19191D"/>

    <!-- Tall dark arched botanical-leaf alcove -->
    <path d="M 956,488 L 956,336 A 126,126 0 0 1 1208,336 L 1208,488 Z" fill="url(#botanicalPattern)"/>
    <path d="M 956,488 L 956,336 A 126,126 0 0 1 1208,336 L 1208,488" fill="none" stroke="#C7A250" stroke-width="1.5" stroke-opacity="0.62"/>
    <!-- Inner subtle gold keyline arch -->
    <path d="M 968,488 L 968,338 A 114,114 0 0 1 1196,338 L 1196,488" fill="none" stroke="#DFBE70" stroke-width="0.7" stroke-opacity="0.28"/>

    <!-- Tall antique gold-foil matte side column accents behind alcove -->
    <rect x="920" y="210" width="24" height="278" fill="#9D7A32" fill-opacity="0.52"/>
    <rect x="1216" y="264" width="20" height="224" fill="#8C6B2A" fill-opacity="0.44"/>

    <!-- Right checkered strips & wavy antique-gold strings -->
    {checker_mid_r}
    {checker_far_r}
    {right_strings}

    <!-- Lower-right triangulated mosaic plinth & checkered marble base -->
    <rect x="856" y="488" width="424" height="152" fill="#151413"/>
    {mosaic_r_top}
    {check_base_r}
    <line x1="856" y1="488" x2="1280" y2="488" stroke="#E8DEC6" stroke-width="2"/>

    <!-- Right fluted gold classical column stub -->
    {col_right}
    <polygon points="1172,488 1184,500 1172,512 1160,500" fill="#141417" stroke="#DFBE70" stroke-width="1.5"/>
    <polygon points="1172,494 1178,500 1172,506 1166,500" fill="#DFBE70"/>

    <!-- ==================== CENTER POINTED OBSIDIAN SPIRE ==================== -->
    <!-- Soft architectural drop shadow framing the spire -->
    <path d="M 640,20 L 448,280 C 436,294 408,308 396,322 L 414,574 L 866,574 L 884,322 C 872,308 844,294 832,280 Z" fill="#000000" fill-opacity="0.62"/>
    <!-- Main pointed obsidian body -->
    <path d="M 640,26 L 456,282 C 446,296 420,308 408,322 L 424,568 L 856,568 L 872,322 C 860,308 834,296 824,282 Z"
          fill="url(#spireBody)" stroke="#C7A250" stroke-width="2.4"/>

    <!-- Inner clipped spire pilasters, crimson spine, and botanical sprigs -->
    <g clip-path="url(#spireClip)">
      <!-- Subtle dark fluted vertical pilasters flanking title -->
      <rect x="438" y="290" width="22" height="278" fill="#202024"/>
      <rect x="466" y="260" width="12" height="308" fill="#19191D"/>
      <rect x="820" y="290" width="22" height="278" fill="#202024"/>
      <rect x="802" y="260" width="12" height="308" fill="#19191D"/>
      <line x1="478" y1="242" x2="478" y2="568" stroke="#C7A250" stroke-opacity="0.22" stroke-width="1"/>
      <line x1="802" y1="242" x2="802" y2="568" stroke="#C7A250" stroke-opacity="0.22" stroke-width="1"/>

      <!-- Fine inner brass gothic arch line -->
      <path d="M 640,48 L 466,288 C 458,300 432,312 421,325 L 435,556 L 845,556 L 859,325 C 848,312 822,300 814,288 Z"
            fill="none" stroke="#C7A250" stroke-opacity="0.54" stroke-width="1.1"/>

      <!-- Subtle bronze botanical vines inside lower pilasters -->
      {_spire_vine(-1)}
      {_spire_vine(1)}

      <!-- SINGLE BOLD ARCHITECTURAL CRIMSON VERTICAL SPINE -->
      <rect x="633" y="54" width="14" height="514" fill="url(#crimsonSpine)"/>
      <line x1="633" y1="54" x2="633" y2="568" stroke="#DFBE70" stroke-opacity="0.34" stroke-width="0.8"/>
      <line x1="647" y1="54" x2="647" y2="568" stroke="#DFBE70" stroke-opacity="0.34" stroke-width="0.8"/>

      <!-- Architectural filigree hairline flanking footer finial -->
      <line x1="484" y1="520" x2="612" y2="520" stroke="#C7A250" stroke-opacity="0.28" stroke-width="0.9"/>
      <line x1="668" y1="520" x2="796" y2="520" stroke="#C7A250" stroke-opacity="0.28" stroke-width="0.9"/>
    </g>

    <!-- Chalk-ivory geometric emblem above title -->
    {_handheld_emblem(640, 142)}

    <!-- Stacked brass diamond finial below title -->
    {_diamond_finial(640, 520)}

    <!-- ==================== 3 STEPPED CRIMSON PEDESTAL STAIRS ==================== -->
    <g>
      <!-- Top stair -->
      <rect x="424" y="568" width="432" height="24" fill="#B81D24"/>
      <rect x="424" y="568" width="432" height="3" fill="#DFBE70" fill-opacity="0.48"/>
      <!-- Mid stair -->
      <rect x="404" y="592" width="472" height="24" fill="#99151B"/>
      <rect x="404" y="592" width="472" height="2.5" fill="#DF565B" fill-opacity="0.34"/>
      <!-- Bottom stair -->
      <rect x="382" y="616" width="516" height="24" fill="#7B0E13"/>
      <rect x="382" y="616" width="516" height="2.2" fill="#C7A250" fill-opacity="0.24"/>
      <!-- Subtle vertical riser bevel lines -->
      <line x1="424" y1="568" x2="404" y2="592" stroke="#53080B" stroke-width="1.2"/>
      <line x1="856" y1="568" x2="876" y2="592" stroke="#53080B" stroke-width="1.2"/>
      <line x1="404" y1="592" x2="382" y2="616" stroke="#450608" stroke-width="1.2"/>
      <line x1="876" y1="592" x2="898" y2="616" stroke="#450608" stroke-width="1.2"/>
      <!-- Minimal matte dark botanical sprig centered on stairs -->
      <g transform="translate(640,616)" fill="#2D0709">
        <path d="M 0,18 V -28" stroke="#2D0709" stroke-width="1.8"/>
        <path d="M 0,-12 C -10,-16 -13,-24 -7,-25 C -2,-26 0,-18 0,-12 Z"/>
        <path d="M 0,-12 C 10,-16 13,-24 7,-25 C 2,-26 0,-18 0,-12 Z"/>
        <path d="M 0,2 C -9,-2 -12,-9 -6,-10 C -2,-11 0,-4 0,2 Z"/>
        <path d="M 0,2 C 9,-2 12,-9 6,-10 C 2,-11 0,-4 0,2 Z"/>
        <polygon points="0,-32 3.5,-27 0,-22 -3.5,-27" fill="#DFBE70" fill-opacity="0.68"/>
      </g>
    </g>

    <!-- Crisp subtle antique-brass outer museum frame -->
    <rect x="12" y="12" width="1256" height="616" fill="none" stroke="#C7A250" stroke-opacity="0.30" stroke-width="1"/>
  </svg>

  <!-- Crisp condensed architectural display typography inside spire -->
  <div class="spire-title-wrap">
    <div class="title-main">
      CYBER
      <span class="row2">HANDHELD</span>
    </div>
    <div class="sig-script">Companion</div>
    <div class="title-rule-row">
      <span class="title-rule"></span>
      <span class="title-zh">赛博掌机</span>
      <span class="title-rule"></span>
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

  <!-- Tactile matte lithograph patina & distressed gold-foil speckle -->
  <canvas id="patina" class="layer patina" width="1280" height="640"></canvas>
  <canvas id="speckle" class="layer speckle" width="1280" height="640"></canvas>
  <div class="layer vignette"></div>
</div>

<script>
(() => {{
  let seed = 20261225;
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

  // Layer 1: Low-res mottled antique gold-foil & lithograph wash patina
  const pw = 320, ph = 160;
  const off = document.createElement('canvas');
  off.width = pw; off.height = ph;
  const octx = off.getContext('2d');
  const id = octx.createImageData(pw, ph);
  for (let y = 0; y < ph; y++) {{
    for (let x = 0; x < pw; x++) {{
      const u = x / pw, v = y / ph;
      const n = fbm(u * 9.0 + 1.4, v * 5.0 + 2.7, 4);
      const streak = fbm(u * 22.0, v * 1.6, 2);
      const val = Math.floor(86 + n * 78 + (streak - 0.5) * 32);
      const i = (y * pw + x) * 4;
      id.data[i] = Math.min(255, val + 12);
      id.data[i + 1] = Math.min(255, val + 6);
      id.data[i + 2] = Math.max(0, val - 8);
      id.data[i + 3] = 255;
    }}
  }}
  octx.putImageData(id, 0, 0);
  const pctx = document.getElementById('patina').getContext('2d');
  pctx.drawImage(off, 0, 0, 1280, 640);

  // Subtle distressed print-plate vertical wear & gold/chalk speckles
  for (let i = 0; i < 900; i++) {{
    const x = rand() * 1280, y = rand() * 640;
    const isLight = rand() < 0.55;
    const r = rand() < 0.85 ? 0.55 + rand() * 0.9 : 1.3 + rand() * 1.4;
    pctx.fillStyle = isLight
      ? `rgba(243, 232, 204, ${{0.08 + rand() * 0.16}})`
      : `rgba(10, 10, 12, ${{0.16 + rand() * 0.24}})`;
    pctx.beginPath();
    pctx.arc(x, y, r, 0, Math.PI * 2);
    pctx.fill();
  }}
  // Subtle dry-etch hairline scratches
  for (let i = 0; i < 28; i++) {{
    const x = rand() * 1280, y = rand() * 640;
    const len = 30 + rand() * 140;
    pctx.strokeStyle = rand() < 0.5 ? 'rgba(235,214,164,0.06)' : 'rgba(8,8,10,0.14)';
    pctx.lineWidth = 0.6;
    pctx.beginPath();
    pctx.moveTo(x, y);
    pctx.lineTo(x + (rand() - 0.5) * 3, y + len);
    pctx.stroke();
  }}

  // Layer 2: Crisp fine matte archival paper grain
  const sctx = document.getElementById('speckle').getContext('2d');
  const sd = sctx.createImageData(1280, 640);
  const arr = sd.data;
  for (let i = 0; i < arr.length; i += 4) {{
    const g = 126 + Math.floor((rand() - 0.5) * 82);
    arr[i] = Math.min(255, g + 3);
    arr[i + 1] = Math.min(255, g + 1);
    arr[i + 2] = Math.max(0, g - 2);
    arr[i + 3] = 44;
  }}
  sctx.putImageData(sd, 0, 0);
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
                "return [...document.fonts].filter(f=>f.status==='loaded').map(f=>f.family+':'+f.weight); }"
            )
            page.wait_for_timeout(160)
            page.screenshot(path=str(out_path), full_page=False)
            browser.close()
        print(f"Rendered [divine-reverie-deco] -> {out_path} ({out_path.stat().st_size} bytes)")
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
