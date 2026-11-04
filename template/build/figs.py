"""Figure helpers for Clean decks (talk-kit template): SVG text, arrows, chart axes, zoom boxes.

Every helper returns an SVG or HTML string sized in figure
pixels (the content box of clean_themes.figure). Animation attributes come from engine.a(): pass t (seconds into the
scene) to make an element enter with a preset.
Rules these helpers carry (frame.md): text at 30 px or more (axis names and ticks 36 px), ink axes ending in
arrowheads, every y name rotated up its axis left of the tick labels, palette colours only.
"""
from __future__ import annotations

import json
import math
import os
import re
import subprocess

from engine import SLOTS, a, a2, tex
from theme import PALETTE as _P

# Palette constants, read from frame.md colors at build time (theme.py). PRIMARY and ACCENT are the two brand roles.
# BLUE and RED are their older names (after `theme.py set primary=#0B6E4F` BLUE is that green), kept so older decks run.
PRIMARY, ACCENT, INK, MUTED, LINE, SILVER = _P["primary"], _P["accent"], _P["ink"], _P["muted"], _P["line"], _P["silver"]
GOLD, TEAL, YELLOW, PAPER = _P["gold"], _P["teal"], _P["yellow"], _P["paper"]
TEAL_INK, GOLD_INK, YELLOW_INK = _P["teal-ink"], _P["gold-ink"], _P["yellow-ink"]
TINT_PRIMARY, TINT_TEAL, TINT_YELLOW, TINT_ACCENT, TINT_GOLD = (_P["tint-primary"], _P["tint-teal"], _P["tint-yellow"],
                                                               _P["tint-accent"], _P["tint-gold"])
BLUE, RED, TINT_BLUE, TINT_RED = PRIMARY, ACCENT, TINT_PRIMARY, TINT_ACCENT


_FONTS = {}
_HANGUL_RUN = re.compile(r"([\u3131-\u318E\uAC00-\uD7A3]+)")
_FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "composition", "fonts")


def tw(s, size, weight=500):
    """Advance width (px) of plain text s at `size` px and `weight`: Lexend, with Hangul runs in Pretendard (the slide
    fonts). Pillow's BASIC layout (no shaping, no GPOS kerning) gives the same number on every machine and Pillow
    version. Without kerning and with whole-pixel advances it differs from Chrome by a few %: 2-3 % wider at title size
    (68 px), up to ~7 % narrower for i/l/period-heavy text near 32 px. Leave a margin for small text. Needs Pillow (./talk setup)."""
    try:
        from PIL import ImageFont
    except ImportError:
        raise SystemExit("figs.tw needs Pillow: run ./talk setup in the kit, or python3 -m pip install pillow")

    def font(name):
        key = (name, size, weight)
        if key not in _FONTS:
            f = ImageFont.truetype(os.path.join(_FONT_DIR, name), size, layout_engine=ImageFont.Layout.BASIC)
            f.set_variation_by_axes([weight])
            _FONTS[key] = f
        return _FONTS[key]

    total = 0.0
    for k, run in enumerate(_HANGUL_RUN.split(s)):
        if run:
            total += font("PretendardVariable.woff2" if k % 2 else "Lexend-VariableFont_wght.ttf").getlength(run)
    return total


def svg(w, h, inner):
    return f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}">{inner}</svg>'


def txt(x, y, s, t=None, anim="fade", d=None, anchor="start", fill=INK, size=32, weight=500, extra=""):
    an = f" {a(anim, t, d)}" if t is not None else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" font-size="{size}" '
            f'font-weight="{weight}" fill="{fill}"{an}{extra}>{s}</text>')


def sub(base, s, rest="", size=32):
    """SVG base_s rest: the subscript tspan at 30 px (the floor), baseline restored for the rest."""
    dy = round(0.26 * size)
    tail = f'<tspan dy="-{dy}">{rest}</tspan>' if rest else ""
    return f'{base}<tspan dy="{dy}" font-size="30">{s}</tspan>{tail}'


def head_at(x2, y2, ang, col, width=3, head=16):
    """Open arrowhead at (x2, y2) pointing along ang (radians)."""
    hx1, hy1 = x2 - head * math.cos(ang - 0.5), y2 - head * math.sin(ang - 0.5)
    hx2, hy2 = x2 - head * math.cos(ang + 0.5), y2 - head * math.sin(ang + 0.5)
    return (f'<polyline points="{hx1:.1f},{hy1:.1f} {x2:.1f},{y2:.1f} {hx2:.1f},{hy2:.1f}" fill="none" stroke="{col}" '
            f'stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>')


def arrow(x1, y1, x2, y2, col, width=5, head=16):
    ang = math.atan2(y2 - y1, x2 - x1)
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{width}" '
            f'stroke-linecap="round"/>' + head_at(x2, y2, ang, col, width, head))


def html_at(x, y, w, inner, cls="", t=None, anim="fade", d=None, h=None, style=""):
    an = f" {a(anim, t, d)}" if t is not None else ""
    hh = f"height:{h}px;" if h is not None else ""
    return f'<div class="at {cls}" style="left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;{hh}{style}"{an}>{inner}</div>'


def math_at(x, y, w, key, src, t, h=None, anim="rise", d=0.6, cls="", justify="center"):
    """A MathJax formula placed in the figure box; every formula shares one ex scale (engine RUNTIME_JS)."""
    hh = f"height:{h}px;" if h is not None else ""
    return (f'<div class="at math {cls}" style="left:{x:.0f}px;top:{y:.0f}px;width:{w:.0f}px;{hh}'
            f'justify-content:{justify}" {a(anim, t, d)}>{tex(key, src)}</div>')


def tex_svgs(formulas):
    """{key: MathJax <svg>} for {key: TeX}, rendered now with tex.mjs into build/tex_cache.json (the cache engine.tex
    fills at build end). For formulas drawn inside a figure SVG at their own size (place_tex); math_at keeps the
    shared ex scale instead."""
    here = os.path.dirname(os.path.abspath(__file__))
    cache_p = os.path.join(here, "tex_cache.json")
    cache = json.load(open(cache_p, encoding="utf-8")) if os.path.exists(cache_p) else {}
    todo = {k: v for k, v in formulas.items() if cache.get(k, {}).get("src") != v}
    if todo:
        inp, out = os.path.join(here, "_tex_in_fig.json"), os.path.join(here, "_tex_out_fig.json")
        with open(inp, "w", encoding="utf-8") as f:
            json.dump(todo, f, ensure_ascii=False)
        subprocess.run(["node", os.path.join(here, "tex.mjs"), inp, out], check=True, cwd=here)
        for k, s in json.load(open(out, encoding="utf-8")).items():
            cache[k] = {"src": todo[k], "svg": s}
        with open(cache_p, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
        for p in (inp, out):
            os.remove(p)
    return {k: cache[k]["svg"] for k in formulas}


def place_tex(src, x, yc, ex, anchor="start"):
    """A MathJax <svg> (ex units) re-rooted in figure units at `ex` units per ex, vertically centred on yc, starting at
    or centred on x (anchor "start" or "middle"). Returns (markup, width)."""
    w_ex = float(re.search(r'width="([\d.]+)ex"', src).group(1))
    h_ex = float(re.search(r'height="([\d.]+)ex"', src).group(1))
    vb = re.search(r'viewBox="([^"]+)"', src).group(1)
    w, h = w_ex * ex, h_ex * ex
    x0 = x - w / 2 if anchor == "middle" else x
    inner = src[src.index(">") + 1:src.rindex("</svg>")]
    return (f'<svg x="{x0:.1f}" y="{yc - h / 2:.1f}" width="{w:.1f}" height="{h:.1f}" viewBox="{vb}" '
            f'overflow="visible">{inner}</svg>', w)


def lin(v0, v1, p0, p1):
    return lambda v: p0 + (v - v0) / (v1 - v0) * (p1 - p0)


def poly(X, Y, xs, ys, col, width=4, dash="", extra="", opacity=None):
    pts = " ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in zip(xs, ys) if x is not None and y is not None)
    da = f' stroke-dasharray="{dash}"' if dash else ""
    op = f' stroke-opacity="{opacity}"' if opacity is not None else ""
    return (f'<polyline points="{pts}" fill="none" stroke="{col}" stroke-width="{width}" stroke-linejoin="round" '
            f'stroke-linecap="round"{da}{op}{extra}/>')


# Lexend 400 advance widths at 36 px (measured with Chrome canvas measureText), to set y names beside tick labels
LEXEND36 = {"0": 21.85, "1": 18.0, "2": 19.73, "3": 19.04, "4": 22.32, "5": 20.45, "6": 20.05, "7": 19.51,
            "8": 20.84, "9": 19.84, ".": 8.21, "−": 20.88, " ": 10.08, "k": 20.45, "A": 25.2, "m": 33.16, "s": 17.24,
            "G": 27.58}


def ylab_x(x_axis, wide=None, right=False):
    """Baseline x of a y name (yname_at) beside the axis at x_axis, whose tick labels start 22 px from it; wide is the
    widest tick label, None for an axis without ticks. Rotated, a name reaches about 28 px from its baseline away from
    the axis (caps) and 10 px towards it (descenders, subscripts); it keeps 18 px from the tick labels, 20 px from a
    bare axis."""
    w = sum(LEXEND36.get(c, 21.0) for c in wide) if wide else 0.0
    if right:
        return x_axis + (22 + w + 18 + 28 if wide else 20 + 28)
    return x_axis - (22 + w + 18 + 10 if wide else 28)


def yname_at(x, yc, s, t, d=0.5, fill=INK):
    """A y name running up along its axis, centred on yc (house rule): rotated -90 deg about (x, yc)."""
    return txt(x, yc, s, t=t, d=d, anchor="middle", fill=fill, size=36, weight=400,
               extra=f' transform="rotate(-90 {x:.0f} {yc:.0f})"')


def axes(L, R, T, B, t, ext=24, yname=None, d=0.5, ywide=None, yfill=INK, xname=None):
    """Ink axes ending in arrowheads; the y name runs up along the y axis left of its tick labels, centred on the plot
    height (frame.md). ywide: the widest y tick label. xname sits under the x arrow tip's end, right-aligned."""
    xt, yt = R + ext, T - ext
    o = [f'<g {a("fade", t, d)}><line x1="{L}" y1="{B}" x2="{xt}" y2="{B}" stroke="{INK}" stroke-width="3"/>'
         f'<line x1="{L}" y1="{yt}" x2="{L}" y2="{B}" stroke="{INK}" stroke-width="3"/>'
         f'{head_at(xt, B, 0.0, INK)}{head_at(L, yt, -math.pi / 2, INK)}</g>']
    if yname:
        o.append(yname_at(ylab_x(L, ywide), (T + B) / 2, yname, t, d, fill=yfill))
    if xname:
        o.append(txt(xt, B + 100, xname, t=t, d=d, anchor="end", size=36, weight=400))
    return "".join(o)


def xtick(x, B, label, t, d=0.5, anchor="middle", extra="", fill=INK):
    return (f'<g {a("fade", t, d)}{extra}><line x1="{x:.1f}" y1="{B}" x2="{x:.1f}" y2="{B + 12}" stroke="{INK}" '
            f'stroke-width="3"/></g>' + txt(x, B + 52, label, t=t, d=d, anchor=anchor, size=36, weight=400, extra=extra,
                                            fill=fill))


def ytick(y, L, label, t, d=0.5, extra="", fill=INK, right=False):
    x0, x1, xl, anchor = (L, L + 12, L + 22, "start") if right else (L - 12, L, L - 22, "end")
    return (f'<g {a("fade", t, d)}{extra}><line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="{INK}" '
            f'stroke-width="3"/></g>' + txt(xl, y + 12, label, t=t, d=d, anchor=anchor, size=36, weight=400, extra=extra,
                                            fill=fill))


def vline(x, y0, y1, t, col=INK, dash="8 8", width=2.5, d=0.5, extra=""):
    return (f'<line x1="{x:.1f}" y1="{y0:.1f}" x2="{x:.1f}" y2="{y1:.1f}" stroke="{col}" stroke-width="{width}" '
            f'stroke-dasharray="{dash}" {a("fade", t, d)}{extra}/>')


def clip(L, T, R, B, inner, attrs=""):
    """inner drawn only inside the plot rectangle: a nested svg clips by itself (no clipPath id to clone). The animation
    attrs go on an inner <g>: a CSS clip-path (the wipe) on the nested <svg> itself turns its overflow clip off in Chrome."""
    body = f"<g {attrs}>{inner}</g>" if attrs else inner
    return (f'<svg x="{L}" y="{T}" width="{R - L}" height="{B - T}" viewBox="{L} {T} {R - L} {B - T}" '
            f'overflow="hidden">{body}</svg>')


def zoom_svg(x, y, w, h, vbs, moves, inner, extra=""):
    """A nested <svg> at (x, y, w, h) whose viewBox follows a camera path: vbs = [vb0, vb1, ...] (each (x, y, w, h) in
    the inner drawing's units), moves = [(t, d), ...], one move per step, at most one per engine tween slot (five:
    data-a … data-a5). Each move runs at a constant zoom rate: engine preset "zoombox" (house rule: a
    continuous camera move, not a cut). Give the boxes the frame's aspect ratio; preserveAspectRatio
    keeps it otherwise. Text inside scales with the zoom: size it so it reads at 30 px or more at the zoom it is shown
    at, and fade out text that the zoom pushes past the frame (the audit flags clipped text)."""
    if len(moves) != len(vbs) - 1 or not 1 <= len(moves) <= len(SLOTS):
        raise ValueError(f"zoom_svg: one move per step, one to {len(SLOTS)} steps")
    f = lambda q: " ".join(f"{v:g}" for v in q)  # noqa: E731
    anims = " ".join(a("zoombox", t, d) if k == 0 else a2("zoombox", t, d, n=k + 1) for k, (t, d) in enumerate(moves))
    vb_attrs = " ".join(f'data-vb{k}="{f(q)}"' for k, q in enumerate(vbs))
    return (f'<svg x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" viewBox="{f(vbs[0])}" overflow="hidden" '
            f'{anims} {vb_attrs}{extra}>{inner}</svg>')


def rng(vals, fmt="{:.0f}"):
    return f"{fmt.format(min(vals))}–{fmt.format(max(vals))}"


def spread(ys, gap, lo, hi):
    """Label positions near ys (kept in order) at least gap apart, inside [lo, hi]."""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    out = [0.0] * len(ys)
    prev = lo - gap
    for i in order:
        out[i] = max(ys[i], prev + gap)
        prev = out[i]
    over = prev - hi
    if over > 0:
        for i in order:
            out[i] -= over
    return out
