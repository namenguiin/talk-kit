#!/usr/bin/env python3
"""The talk's palette. The colors block in frame.md's front matter is the one source of every slide colour.

engine.py (the CSS custom properties), clean_themes.py (callouts) and figs.py (figure constants such as BLUE and RED)
read PALETTE at build time, so a colour edited in frame.md shows on every slide at the next ./build.sh. audit.mjs
reads the same block for its palette check.

Run it in the talk folder with the deck's python:
  build/py build/theme.py show
      print every colour key, its value and the rule behind each derived key
  build/py build/theme.py set primary=#0B6E4F accent=#C8553D
      rewrite those lines of frame.md and recompute the keys derived from a changed key (DERIVED), unless the same
      call sets that derived key itself. It warns (exit 0) when white text on primary falls below 4.5:1 or primary or
      accent on white below 3:1. An unknown key or a value that is not #RRGGBB stops it (exit 2) before any write.
"""
from __future__ import annotations

import colorsys
import os
import re
import sys
from fractions import Fraction

FRAME = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frame.md")
# one colour line of the block: two-space indent, key, optional double quotes (audit.mjs parses the same shape)
ENTRY = re.compile(r'^(\s+)([\w-]+)(:\s*"?)(#[0-9A-Fa-f]{6})("?\s*)$')
HEX = re.compile(r"#[0-9A-Fa-f]{6}")

BASE = ("primary", "accent", "ink", "muted", "line", "silver", "gold", "teal", "yellow", "paper")
# derived key: (base key, rule). "tint": the base mixed 90 % toward white (callout backgrounds). "ink": the base
# darkened, hue and saturation kept, until it reaches 4.5:1 on its tint (callout labels, dark curves).
DERIVED = {
    "tint-blue": ("primary", "tint"),
    "tint-red": ("accent", "tint"),
    "tint-teal": ("teal", "tint"),
    "tint-yellow": ("yellow", "tint"),
    "tint-gold": ("gold", "tint"),
    "teal-ink": ("teal", "ink"),
    "yellow-ink": ("yellow", "ink"),
    "gold-ink": ("gold", "ink"),
}
INK_ON = {"teal-ink": "tint-teal", "yellow-ink": "tint-yellow", "gold-ink": "tint-gold"}
REQUIRED = BASE + tuple(DERIVED)


def _lines(path: str = FRAME):
    """(lines of frame.md, first and one-past-last line index of the colors block)."""
    with open(path, encoding="utf-8") as f:
        lines = f.read().split("\n")
    if not lines or lines[0].strip() != "---":
        raise SystemExit("frame.md: the file must start with a --- front matter line")
    close = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if close is None:
        raise SystemExit("frame.md: the front matter has no closing --- line")
    start = next((i for i in range(1, close) if lines[i].rstrip() == "colors:"), None)
    if start is None:
        raise SystemExit("frame.md: the front matter has no colors: block")
    end = start + 1
    while end < close and lines[end][:1] in (" ", "\t") and lines[end].strip():
        end += 1
    return lines, start + 1, end


def load(path: str = FRAME) -> dict[str, str]:
    """{key: "#RRGGBB"} in frame.md order. Every key of REQUIRED must be there."""
    lines, a, b = _lines(path)
    out: dict[str, str] = {}
    for i in range(a, b):
        if lines[i].strip().startswith("#"):
            continue
        m = ENTRY.match(lines[i])
        if not m:
            raise SystemExit(f'frame.md line {i + 1}: write a colour as  key: "#RRGGBB"  (found {lines[i].strip()!r})')
        out[m.group(2)] = m.group(4).upper()
    missing = [k for k in REQUIRED if k not in out]
    if missing:
        raise SystemExit("frame.md colors: missing " + ", ".join(missing))
    return out


PALETTE = load()


def rgb(h: str) -> tuple[int, int, int]:
    return int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)


def css_vars(p: dict[str, str] | None = None) -> str:
    """One line per key: --<key>: #RRGGBB and --<key>-rgb: R, G, B (for alpha, as in rgba(var(--paper-rgb), 0.13))."""
    p = p or PALETTE
    return "\n".join(f"  --{k}: {v}; --{k}-rgb: {', '.join(str(c) for c in rgb(v))};" for k, v in p.items())


def _luminance(h: str) -> float:
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb(h)
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a: str, b: str) -> float:
    """WCAG contrast ratio of two colours, 1 to 21."""
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def tint(h: str) -> str:
    """h mixed 90 % toward white, c + 0.9 (255 - c) per channel, ties to even: #2155A4 -> #E9EEF6."""
    return "#" + "".join(f"{round(Fraction(c) + Fraction(9, 10) * (255 - c)):02X}" for c in rgb(h))


def ink(h: str, on: str, target: float = 4.5) -> str:
    """h with its HSL lightness lowered in steps of 0.005 until it reaches `target` contrast on the colour `on`."""
    hh, light, sat = colorsys.rgb_to_hls(*(c / 255 for c in rgb(h)))
    k = 0
    while light - 0.005 * k > 0:
        c = "#" + "".join(f"{round(v * 255):02X}" for v in colorsys.hls_to_rgb(hh, light - 0.005 * k, sat))
        if contrast(c, on) >= target:
            return c
        k += 1
    return "#000000"


def warnings(p: dict[str, str]) -> list[str]:
    out = []
    c = contrast(p["paper"], p["primary"])
    if c < 4.5:
        out.append(f"warning: white text ({p['paper']}) on primary ({p['primary']}) is {c:.2f}:1, below 4.5:1. "
                   "Openers put their titles and names in white on primary.")
    for k in ("primary", "accent"):
        c = contrast(p[k], p["paper"])
        if c < 3:
            out.append(f"warning: {k} ({p[k]}) on white ({p['paper']}) is {c:.2f}:1, below 3:1. "
                       f"Slides use {k} for large text and marks on white.")
    return out


def _rule(key: str) -> str:
    base, rule = DERIVED[key]
    return f"{base} mixed 90% toward white" if rule == "tint" else f"{base} darkened until 4.5:1 on {INK_ON[key]}"


def cmd_show(args: list[str]) -> int:
    if args:
        return _usage()
    p = load()
    alias = {"primary": "figs BLUE, PRIMARY · CSS --primary, --blue", "accent": "figs RED, ACCENT · CSS --accent, --red"}
    for k, v in p.items():
        if k not in DERIVED:
            print(f"{k:12s} {v}  {alias.get(k, '')}".rstrip())
    print("derived (theme.py set recomputes one when its base changes):")
    for k in DERIVED:
        print(f"{k:12s} {p[k]}  {_rule(k)}")
    for w in warnings(p):
        print(w, file=sys.stderr)
    return 0


def cmd_set(args: list[str]) -> int:
    if not args:
        return _usage()
    old = load()
    want: dict[str, str] = {}
    for arg in args:
        k, sep, v = arg.partition("=")
        k, v = k.strip(), v.strip()
        if not sep or not k:
            return _stop(f"{arg!r}: write key=#RRGGBB, for example primary=#0B6E4F")
        if k not in old:
            return _stop(f"unknown colour key {k!r}. frame.md has: {', '.join(old)}")
        if not HEX.fullmatch(v):
            return _stop(f"{k}={v}: a colour is # and six hex digits, for example #0B6E4F")
        want[k] = v.upper()
    new = {**old, **want}
    changed = {k for k, v in want.items() if v != old[k]}
    why = {k: "set" for k in changed}
    for key in sorted(DERIVED, key=lambda k: DERIVED[k][1] != "tint"):  # tints first: an ink is measured on its tint
        base, rule = DERIVED[key]
        if key in want or base not in changed:
            continue
        new[key] = tint(new[base]) if rule == "tint" else ink(new[base], new[INK_ON[key]])
        if new[key] != old[key]:
            why[key] = f"from {base}"
    if not why:
        print("frame.md already has these colours.")
    else:
        lines, a, b = _lines()
        for i in range(a, b):
            m = ENTRY.match(lines[i])
            if m and m.group(2) in why:
                lines[i] = f"{m.group(1)}{m.group(2)}{m.group(3)}{new[m.group(2)]}{m.group(5)}"
        tmp = FRAME + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        os.replace(tmp, FRAME)
        for k in new:
            if k in why:
                print(f"{k:12s} {old[k]} -> {new[k]}  ({why[k]})")
        print("frame.md updated. ./build.sh shows the new colours.")
    sys.stdout.flush()
    for w in warnings(new):
        print(w, file=sys.stderr)
    return 0


def _stop(msg: str) -> int:
    print(f"theme.py: {msg}", file=sys.stderr)
    return 2


def _usage() -> int:
    print("usage: build/py build/theme.py show\n"
          "       build/py build/theme.py set key=#RRGGBB [key=#RRGGBB ...]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    cmds = {"show": cmd_show, "set": cmd_set}
    argv = sys.argv[1:]
    sys.exit(cmds[argv[0]](argv[1:]) if argv and argv[0] in cmds else _usage())
