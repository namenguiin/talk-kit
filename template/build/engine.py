"""HyperFrames slideshow deck builder (engine).

Content modules call `slide(...)` to register scenes. `build()` writes
composition/index.html with:
  - one scene per slide (data-composition-id), stacked absolutely,
  - one paused GSAP timeline registered on window.__timelines["main"],
  - the slideshow JSON island (sceneId, notes, absolute fragment times),
  - a scenes bootstrap postMessage for the hyperframes slideshow player (lint, check, preview),
  - a nav-replay driver that animates forward navigation inside the
    slideshow player and the standalone file (engine renders/checks stay pure seeks).
With build(standalone=name) it also writes dist/<name>: the same deck as one HTML
file with GSAP, fonts and pictures inlined, for a computer with nothing installed
(a conference PC). It runs from file:// in a current browser. build/standalone.js
gives it the keys, a speaker window (notes, timer, next step) and the overview.

Animation markup: any element may carry
  data-a="<preset>" data-t="<rel seconds>" [data-d="<dur>"] [data-st="<stagger>"]
and up to four more tweens with data-a2/data-t2/data-d2 … data-a5/data-t5/data-d5 (SLOTS: a camera path of five
moves, or a label that leaves and returns twice).
shift and draw also read data-ease (a GSAP ease name, default power2.inOut); "none" gives constant-speed motion that
nested groups chain across holds (a flow that keeps moving across clicks, a stroke and a dot riding it at one speed).

Slide text language: build(lang="en"|"ko") sets <html lang>. Hangul on slides is drawn with Pretendard (fonts/,
OFL); the single-file deck carries Pretendard only when a slide shows Hangul, so an English deck stays small.
"""
from __future__ import annotations

import base64
import html
from html.parser import HTMLParser
import json
import math
import os
import re
import subprocess
from dataclasses import dataclass, field

import theme  # frame.md colors: the one palette source

W, H = 1920, 1080
TAIL = 0.5  # seconds after the last hold before the next scene starts
# default tween length per preset (s). The runtime reads this table and the hold check uses it.
DEF = {"fade": 0.6, "rise": 0.7, "drop": 0.7, "left": 0.7, "right": 0.7, "pop": 0.6, "zoom": 0.8, "wipe": 0.9,
       "wipeU": 0.9, "barX": 0.9, "barY": 0.9, "draw": 1.1, "undraw": 0.8, "fly": 1.0, "shift": 1.2, "dim": 0.5,
       "undim": 0.5, "out": 0.4, "pulse": 0.6, "tint": 0.5, "fillc": 0.5, "bgc": 0.5, "spin": 2.0, "drift": 2.0,
       "count": 1.2, "zoombox": 1.4}
SLOTS = ("", "2", "3", "4", "5")  # tween slots per element: data-a, data-a2 … data-a5 (runtime and hold check)

HERE = os.path.dirname(os.path.abspath(__file__))
DECK = os.path.dirname(HERE)
COMP = os.path.join(DECK, "composition")
DIST = os.path.join(DECK, "dist")  # the standalone file (see _standalone)

# ---------------------------------------------------------------- helpers

def esc(s: str) -> str:
    return html.escape(s, quote=True)


def a(preset: str, t: float, d: float | None = None, st: float | None = None, **extra) -> str:
    """Attribute string for one tween. Extra kwargs become data-* attrs."""
    parts = [f'data-a="{preset}"', f'data-t="{t:g}"']
    if d is not None:
        parts.append(f'data-d="{d:g}"')
    if st is not None:
        parts.append(f'data-st="{st:g}"')
    for k, v in extra.items():
        parts.append(f'data-{k.replace("_", "-")}="{v}"')
    return " ".join(parts)


def a2(preset: str, t: float, d: float | None = None, n: int = 2) -> str:
    """Attribute string for an element's n-th tween, n = 2 to 5 (SLOTS). a() gives the first."""
    if str(n) not in SLOTS[1:]:
        raise ValueError(f"a2: n is 2 to {len(SLOTS)} (tween slots data-a2 to data-a{len(SLOTS)}), not {n!r}")
    s = f'data-a{n}="{preset}" data-t{n}="{t:g}"'
    if d is not None:
        s += f' data-d{n}="{d:g}"'
    return s


def a3(preset: str, t: float, d: float | None = None) -> str:
    return a2(preset, t, d, n=3)


# ---------------------------------------------------------------- math

_TEX: dict[str, str] = {}


_TEX_KEY = re.compile(r"[A-Za-z0-9_]+")


def tex(key: str, src: str) -> str:
    """Register a TeX formula; returns a placeholder replaced after rendering.
    Keys starting with i_ render inline, others display. A key is letters, digits and _ (any other key would stay on
    the slide as placeholder text), and one key holds one formula (a reused key would show its last formula in every
    place), so both stop the build."""
    if not _TEX_KEY.fullmatch(key):
        raise ValueError(f"tex key {key!r}: use letters, digits and _ only")
    if _TEX.get(key, src) != src:
        raise ValueError(f"tex key {key!r} is already used for another formula: {_TEX[key]!r}")
    _TEX[key] = src
    return f"@@TEX:{key}@@"


def _render_tex(doc: str) -> str:
    if not _TEX:
        return doc
    cache_p = os.path.join(HERE, "tex_cache.json")
    cache = json.load(open(cache_p, encoding="utf-8")) if os.path.exists(cache_p) else {}
    todo = {k: v for k, v in _TEX.items() if cache.get(k, {}).get("src") != v}
    if todo:
        inp = os.path.join(HERE, "_tex_in.json")
        out = os.path.join(HERE, "_tex_out.json")
        with open(inp, "w", encoding="utf-8") as f:
            json.dump(todo, f, ensure_ascii=False)
        subprocess.run(["node", os.path.join(HERE, "tex.mjs"), inp, out], check=True, cwd=HERE)
        for k, svg in json.load(open(out, encoding="utf-8")).items():
            cache[k] = {"src": todo[k], "svg": svg}
        with open(cache_p, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
        for pth in (inp, out):
            os.remove(pth)
    return re.sub(r"@@TEX:([A-Za-z0-9_]+)@@", lambda m: cache[m.group(1)]["svg"], doc)


# ---------------------------------------------------------------- slides

@dataclass
class Slide:
    id: str
    label: str
    body: str
    holds: list[float]
    notes: str = ""  # speaker notes: the deck fills them in after registering the slides (deck.py attach_notes)
    kicker: str = ""
    title: str = ""
    cite: str = ""
    part: str = ""  # "p1" | "p2" | "": p2 turns the .hl highlight (--hl) teal
    cls: str = ""
    start: float = 0.0
    duration: float = 0.0
    # uncapped: the player replays this slide's clicks at SPEED without the MAXD cap, for one long continuous motion
    # per click (one long spiral drawn by a single click). Set it on the Slide that slide() returns.
    uncapped: bool = False


SLIDES: list[Slide] = []


def slide(id: str, label: str, body: str, holds: list[float],
          kicker: str = "", title: str = "", cite: str = "", part: str = "", cls: str = "") -> Slide:
    assert holds == sorted(holds) and holds[0] > 0, (id, holds)
    s = Slide(id, label, body, holds, kicker=kicker, title=title, cite=cite, part=part, cls=cls)
    SLIDES.append(s)
    return s


def _scene_html(s: Slide) -> str:
    head = ""
    if s.title:
        kick = f'<div class="kicker" {a("fade", 0.0, 0.5)}>{s.kicker}</div>' if s.kicker else ""
        head = (
            f'<header class="top">{kick}'
            f'<h2 class="h" {a("rise", 0.08, 0.7)}>{s.title}</h2>'
            f'<div class="rule" {a("barX", 0.25, 0.8)}></div></header>'
        )
    cite = f'<footer class="cite" {a("fade", 0.5, 0.6)}>{s.cite}</footer>' if s.cite else ""
    return (
        f'<div class="scene {s.part} {s.cls}" id="sc-{s.id}" data-composition-id="{s.id}" '
        f'data-start="{s.start:g}" data-duration="{s.duration:g}" data-label="{esc(s.label)}" '
        f'data-width="{W}" data-height="{H}">'
        f'<div class="sc-in">{head}<main class="body">{s.body}</main>{cite}'
        f'<div class="pgno">{SLIDES.index(s) + 1}</div></div></div>'
    )


class _Tweens(HTMLParser):
    """(preset, start, end, element) for every data-aN tween in one scene, as the runtime schedules them.
    data-st staggers the element's children, so the tween ends st * (children - 1) later."""
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[tuple[str, float, float, str]] = []
        self.open: list[list] = []  # [tag, attrs, element children]

    def _enter(self, tag, attrs, closed):
        if self.open:
            self.open[-1][2] += 1
        node = [tag, dict(attrs), 0]
        if closed or tag in self.VOID:
            self._emit(node)
        else:
            self.open.append(node)

    def handle_starttag(self, tag, attrs):
        self._enter(tag, attrs, False)

    def handle_startendtag(self, tag, attrs):
        self._enter(tag, attrs, True)

    def handle_endtag(self, tag):
        while self.open:
            node = self.open.pop()
            self._emit(node)
            if node[0] == tag:
                break

    def _emit(self, node):
        tag, at, kids = node
        st = float(at["data-st"]) if at.get("data-st") else 0.0
        who = f'<{tag} class="{at["class"]}">' if at.get("class") else f"<{tag}>"
        for n in SLOTS:
            name = at.get(f"data-a{n}")
            if not name:
                continue
            t = float(at.get(f"data-t{n}") or 0)
            d = float(at[f"data-d{n}"]) if at.get(f"data-d{n}") else DEF.get(name, 0.6)
            self.out.append((name, t, t + d + st * max(kids - 1, 0), who))


def _check_holds() -> list[str]:
    """Present mode plays from one hold to the next and stops there. A hold inside a tween freezes it
    half-way on screen, and a tween that starts at or after the last hold never plays."""
    bad = []
    for s in SLIDES:
        p = _Tweens()
        p.feed(_scene_html(s))
        p.close()
        for name, t0, t1, who in p.out:
            for k, h in enumerate(s.holds):
                if t0 < h - 1e-6 and t1 > h + 1e-6:
                    bad.append(f"{s.id}: hold {k + 1} at {h:g}s stops {name} {t0:g}-{t1:g}s on {who}")
            if t0 >= s.holds[-1] - 1e-6:
                bad.append(f"{s.id}: {name} starts at {t0:g}s, not before the last hold {s.holds[-1]:g}s, on {who}")
    return bad


# ---------------------------------------------------------------- CSS / JS

BASE_CSS = r"""
@font-face { font-family: "Lexend"; src: url("fonts/Lexend-VariableFont_wght.ttf") format("truetype"); font-weight: 100 900; }
@font-face { font-family: "EB Garamond"; src: url("fonts/EBGaramond-700.woff2") format("woff2"); font-weight: 700; }
@font-face { font-family: "Pretendard"; src: url("fonts/PretendardVariable.woff2") format("woff2"); font-weight: 45 930; }
:root {
__PALETTE__
  /* older names of the roles, like BLUE and RED in figs.py: --blue, --red, --tint-blue, --tint-red are primary and accent */
  --blue: var(--primary); --red: var(--accent); --gray: var(--muted); --blue2: var(--primary); --soft: var(--tint-primary);
  --tint-blue: var(--tint-primary); --tint-red: var(--tint-accent);
  --hl: var(--primary);
}
html, body { margin: 0; width: 100%; height: 100%; overflow: hidden; background: var(--paper); }
#root { position: relative; width: 100%; height: 100%; overflow: hidden; background: var(--paper);
  font-family: "Lexend", "Pretendard", sans-serif; color: var(--ink); word-break: keep-all; }
.scene { position: absolute; left: 0; top: 0; width: 100%; height: 100%; pointer-events: none; }
.scene.p2 { --hl: var(--teal); }
/* every scene layer covers the stage, so the layers let clicks through and only the shown scene takes them
   (a hidden .sc-in has visibility: hidden and is not hit-tested): the live viewer and the video buttons need this */
.sc-in { position: absolute; inset: 0; opacity: 0; visibility: hidden; pointer-events: auto; }
.top { position: absolute; left: 110px; right: 110px; top: 70px; }
.kicker { font-size: 24px; letter-spacing: 0.14em; font-weight: 600; color: var(--hl); text-transform: uppercase; margin-bottom: 14px; }
.h { margin: 0; font-size: 58px; line-height: 1.22; font-weight: 700; letter-spacing: -0.01em; max-width: 1640px; word-break: keep-all; }
.rule { height: 6px; width: 180px; background: var(--hl); margin-top: 26px; transform-origin: 0 50%; border-radius: 3px; }
.body { position: absolute; left: 110px; right: 110px; top: 300px; bottom: 120px; }
/* the citation line under a slide (slide(cite=...)). class="cite" on any other element only marks it for audit.mjs */
footer.cite { position: absolute; left: 110px; right: 520px; bottom: 44px; font-size: 20px; color: var(--muted); line-height: 1.35; }
.pgno { position: absolute; left: 60px; bottom: 44px; font-size: 20px; color: var(--muted); display: none; }
.hl { color: var(--hl); }
.red { color: var(--red); }
.gold { color: var(--gold); }
.b { font-weight: 700; }
.small { font-size: 28px; color: var(--gray); }
.math svg { display: block; }
.imath svg { display: inline-block; vertical-align: middle; }
""".replace("__PALETTE__", theme.css_vars())

# Single-file deck only (see _standalone and build/standalone.js). The stage is scaled into the window with black
# bars. The speaker window keeps #root laid out but hidden, as the overview clones its scenes.
STANDALONE_CSS = r"""
html[data-standalone], html[data-standalone] body { background: #000; }
html[data-standalone] #root { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; transform-origin: 0 0; }
html[data-mode="speaker"], html[data-mode="speaker"] body { background: #16181B; }
html[data-mode="speaker"] #root { visibility: hidden; }
.hf-black { position: fixed; inset: 0; z-index: 10; display: none; background: #000; }
.hf-black.on { display: block; }
/* slide number and messages (pop-ups or full screen blocked): centred, wraps instead of running off a narrow window */
.hf-goto { position: fixed; left: 0; right: 0; bottom: 7%; z-index: 30; display: none; box-sizing: border-box;
  width: fit-content; max-width: 90vw; margin: 0 auto; padding: 12px 26px; border-radius: 10px;
  background: rgba(19, 21, 22, 0.9); color: #FFFFFF; text-align: center;
  font: 600 30px/1.3 "Lexend", "Pretendard", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif; }
.hf-goto.on { display: block; }
.hf-ov { position: fixed; inset: 0; z-index: 20; display: none; align-items: center; justify-content: center;
  background: #131516; overflow: hidden; }
.hf-ov.on { display: flex; }
.hf-ov-grid { display: grid; gap: 20px; }
.hf-ov-cell { min-width: 0; cursor: pointer; }
.hf-ov-thumb { position: relative; overflow: hidden; background: #FFFFFF; outline: 4px solid transparent; outline-offset: 4px; }
.hf-ov-cell.sel .hf-ov-thumb { outline-color: #FFFFFF; }
.hf-ov-stage { position: absolute; left: 0; top: 0; width: 1920px; height: 1080px; transform-origin: 0 0; pointer-events: none;
  background: var(--paper); font-family: "Lexend", sans-serif; color: var(--ink); }
.hf-ov-label { margin-top: 9px; overflow: hidden; color: #B9BDC2; font: 500 15px/1.3 "Lexend", sans-serif;
  white-space: nowrap; text-overflow: ellipsis; }
.hf-ov-label b { margin-right: 8px; color: #FFFFFF; font-weight: 600; }
.hf-ov-cell.sel .hf-ov-label { color: #FFFFFF; }
.hf-ov-cell.now .hf-ov-label b { color: #F5C946; }
.hf-sp { position: fixed; inset: 0; z-index: 5; box-sizing: border-box; display: grid; gap: 18px; padding: 18px;
  grid-template-columns: min(40vw, calc((100vh - 222px) * 8 / 9)) minmax(0, 1fr);
  color: #E8EAED; font-family: "Lexend", sans-serif; }
.hf-sp-left { display: flex; flex-direction: column; gap: 18px; min-width: 0; min-height: 0; }
.hf-sp-screen { position: relative; flex: none; width: 100%; aspect-ratio: 16 / 9; overflow: hidden; border-radius: 4px; background: #000; }
.hf-sp-screen iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; pointer-events: none; }
.hf-sp-tag { position: absolute; right: 8px; bottom: 8px; z-index: 1; padding: 3px 9px; border-radius: 4px;
  background: rgba(0, 0, 0, 0.62); color: #FFFFFF; font-size: 15px; font-weight: 500; }
.hf-sp-end { position: absolute; inset: 0; display: none; align-items: center; justify-content: center; color: #9AA0A6; font-size: 22px; }
.hf-sp-next.end iframe { visibility: hidden; }
.hf-sp-next.end .hf-sp-end { display: flex; }
.hf-sp-meta { display: grid; grid-template-columns: auto auto 1fr; align-items: baseline; gap: 8px 24px; }
.hf-sp-reset { align-self: center; }
.hf-sp-elapsed { font-size: 58px; font-weight: 600; line-height: 1; font-variant-numeric: tabular-nums; cursor: pointer; }
.hf-sp-clock { color: #9AA0A6; font-size: 30px; font-variant-numeric: tabular-nums; }
.hf-sp-count { grid-column: 1 / -1; color: #C9CDD2; font-size: 19px; white-space: pre; }
.hf-sp-right { display: flex; flex-direction: column; min-width: 0; min-height: 0; }
.hf-sp-head { display: flex; align-items: center; gap: 16px; margin-bottom: 14px; padding-bottom: 12px; border-bottom: 1px solid #33363B; }
.hf-sp-title { flex: 1; overflow: hidden; color: #FFFFFF; font-size: 22px; font-weight: 600; white-space: nowrap; text-overflow: ellipsis; }
.hf-sp-status { display: none; padding: 3px 10px; border-radius: 4px; background: #D93025; color: #FFFFFF; font-size: 16px; font-weight: 600; }
.hf-sp-status.on { display: block; }
.hf-sp-notes { flex: 1; min-height: 0; overflow: auto; color: #E8EAED; font-size: 26px; line-height: 1.6; word-break: keep-all;
  white-space: pre-wrap; font-family: "Lexend", "Pretendard", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif; }
.hf-sp-notes span.past { color: #6B7078; }
.hf-sp-notes .hf-sp-cue { color: #A88A3A; font-weight: 600; }
.hf-sp-notes .hf-sp-cue.now { color: #F5C946; }
/* notes editor (only when build/edit_server.py serves the file; see notesEditor in standalone.js) */
.hf-sp-btn { flex: none; padding: 6px 14px; border: 1px solid #4A4F57; border-radius: 6px; background: #22252A; color: #E8EAED;
  font: 500 15px/1.2 "Lexend", sans-serif; cursor: pointer; }
.hf-sp-btn:hover { border-color: #9AA0A6; }
.hf-sp-btn.primary { border-color: #3F6FD8; background: #3F6FD8; color: #FFFFFF; }
.hf-sp-btn:disabled { opacity: 0.5; cursor: default; }
.hf-sp-editbtn { display: none; }
.hf-sp.can-edit .hf-sp-editbtn { display: block; }
.hf-sp-flash { display: none; max-width: 45%; overflow: hidden; color: #58DDB3; font-size: 16px; font-weight: 600;
  white-space: nowrap; text-overflow: ellipsis; }
.hf-sp-flash.on { display: block; }
.hf-sp-flash.err { color: #FF7A7A; }
.hf-sp-editor { display: none; flex: 1; min-height: 0; flex-direction: column; gap: 10px; }
.hf-sp.editing .hf-sp-notes { display: none; }
.hf-sp.editing .hf-sp-editor { display: flex; }
.hf-sp-ed-title { flex: none; overflow: hidden; color: #9AA0A6; font-size: 16px; white-space: nowrap; text-overflow: ellipsis; }
.hf-sp-editor textarea { flex: 1; min-height: 0; box-sizing: border-box; width: 100%; margin: 0; padding: 14px 16px; resize: none;
  border: 1px solid #3A3E44; border-radius: 6px; outline: none; background: #0F1113; color: #E8EAED;
  font: 20px/1.6 "Lexend", "Pretendard", "Apple SD Gothic Neo", "Malgun Gothic", sans-serif; }
.hf-sp-editor textarea:focus { border-color: #5B84C4; }
.hf-sp-ed-vals { flex: none; max-height: 34%; overflow: auto; color: #9AA0A6; font-size: 15px; line-height: 1.55; }
.hf-sp-ed-vals b { color: #E8EAED; font-weight: 600; }
.hf-sp-ed-vals .bad, .hf-sp-ed-vals .bad b { color: #FF7A7A; }
.hf-sp-ed-vals summary { margin-top: 6px; color: #C9CDD2; cursor: pointer; }
.hf-sp-ed-names { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
.hf-sp-ed-names button { padding: 3px 8px; border: 1px solid #3A3E44; border-radius: 4px; background: #1D2024; color: #E8EAED;
  font: 13px/1.3 "Lexend", sans-serif; cursor: pointer; }
.hf-sp-ed-names button i { margin-left: 6px; color: #9AA0A6; font-style: normal; }
.hf-sp-ed-bar { flex: none; display: flex; align-items: center; gap: 10px; }
.hf-sp-ed-msg { flex: 1; color: #9AA0A6; font-size: 15px; white-space: pre-wrap; }
.hf-sp-ed-msg.err { color: #FF7A7A; }
"""

RUNTIME_JS = r"""
(function () {
  var SCENES = __SCENES__;
  var TOTAL = __TOTAL__;
  var tl = gsap.timeline({ paused: true });
  var E = { out: "power3.out", soft: "power2.out", io: "power2.inOut", back: "back.out(1.6)" };
  function num(el, k, d) { var v = el.getAttribute(k); return v === null || v === "" ? d : parseFloat(v); }
  function fmt(v, f) {
    if (f === "exp") return "10<sup>" + Math.round(v) + "</sup>";
    if (f === "f1") return v.toFixed(1);
    if (f === "f2") return v.toFixed(2);
    if (f === "plain") return String(Math.round(v));
    return Math.round(v).toLocaleString("en-US");
  }
  function vars(name, el, d) {
    switch (name) {
      case "fade": return [{ opacity: 0 }, { opacity: 1, duration: d, ease: E.soft }];
      case "rise": return [{ opacity: 0, y: 34 }, { opacity: 1, y: 0, duration: d, ease: E.out }];
      case "drop": return [{ opacity: 0, y: -34 }, { opacity: 1, y: 0, duration: d, ease: E.out }];
      case "left": return [{ opacity: 0, x: -70 }, { opacity: 1, x: 0, duration: d, ease: E.out }];
      case "right": return [{ opacity: 0, x: 70 }, { opacity: 1, x: 0, duration: d, ease: E.out }];
      case "pop": return [{ opacity: 0, scale: 0.78, transformOrigin: "50% 50%" }, { opacity: 1, scale: 1, duration: d, ease: E.back }];
      case "zoom": return [{ opacity: 0, scale: 1.14, transformOrigin: "50% 50%" }, { opacity: 1, scale: 1, duration: d, ease: E.out }];
      case "wipe": return [{ clipPath: "inset(0% 100% 0% 0%)" }, { clipPath: "inset(0% 0% 0% 0%)", duration: d, ease: E.io }];
      case "wipeU": return [{ clipPath: "inset(100% 0% 0% 0%)" }, { clipPath: "inset(0% 0% 0% 0%)", duration: d, ease: E.io }];
      case "barX": return [{ scaleX: 0 }, { scaleX: 1, duration: d, ease: E.out }];
      case "barY": return [{ scaleY: 0 }, { scaleY: 1, duration: d, ease: E.out }];
      // autoRound: false: GSAP rounds px values, and the dash offset of a pathLength="1" stroke would jump from 1 to 0
      // halfway instead of drawing. data-ease: "none" draws at constant speed (a dot riding the stroke keeps pace)
      case "draw": return [{ strokeDashoffset: 1 }, { strokeDashoffset: 0, duration: d, ease: el.getAttribute("data-ease") || E.io, autoRound: false }];
      case "undraw": return [{ strokeDashoffset: 0 }, { strokeDashoffset: -1, duration: d, ease: E.io, autoRound: false }];
      case "fly": return [{ opacity: 0, x: num(el, "data-fx", 0), y: num(el, "data-fy", 0), scale: num(el, "data-fs", 1) },
                          { opacity: 1, x: 0, y: 0, scale: 1, duration: d, ease: E.out }];
      case "shift": return [{ x: num(el, "data-x0", 0), y: num(el, "data-y0", 0) },
                            { x: num(el, "data-sx", 0), y: num(el, "data-sy", 0), duration: d, ease: el.getAttribute("data-ease") || E.io }];
      case "dim": return [{ opacity: 1 }, { opacity: num(el, "data-dim", 0.25), duration: d, ease: E.soft }];
      case "undim": return [{ opacity: num(el, "data-dim", 0.25) }, { opacity: 1, duration: d, ease: E.soft }];
      case "out": return [{ opacity: 1 }, { opacity: 0, duration: d, ease: E.soft }];
      case "pulse": return [{ scale: 1 }, { scale: num(el, "data-ps", 1.08), duration: d / 2, ease: "sine.inOut", yoyo: true, repeat: 1 }];
      case "tint": return [{ color: el.getAttribute("data-c0") }, { color: el.getAttribute("data-c1"), duration: d, ease: E.soft }];
      case "fillc": return [{ fill: el.getAttribute("data-c0") }, { fill: el.getAttribute("data-c1"), duration: d, ease: E.soft }];
      case "bgc": return [{ backgroundColor: el.getAttribute("data-c0") }, { backgroundColor: el.getAttribute("data-c1"), duration: d, ease: E.soft }];
      case "spin": return [{ rotation: num(el, "data-r0", 0) }, { rotation: num(el, "data-r1", 360), duration: d, ease: "none" }];
      case "drift": return [{ x: 0, y: 0 }, { x: num(el, "data-sx", 0), y: num(el, "data-sy", 0), duration: d, ease: "sine.inOut" }];
    }
    return null;
  }
  var DEF = __DEF__, SLOTS = __SLOTS__;
  var touched = typeof WeakSet !== "undefined" ? new WeakSet() : null;
  function add(el, name, t, d, st, s0, n) {
    d = isNaN(d) ? (DEF[name] || 0.6) : d;
    var at = s0 + t;
    if (name === "zoombox") {
      // zoom a nested <svg> from viewBox data-vb0 to data-vb1 at a constant zoom rate: each axis window shrinks
      // geometrically about the point the two windows share. The viewBox attribute is tweened through 16 linear
      // pieces (no callbacks), so a seek with suppressed events still draws the right frame.
      // A camera path of several moves on one svg: data-a="zoombox" runs vb0 -> vb1, data-a2 vb1 -> vb2, and so on
      // up to data-a5 (zoom in, pan, pull back, push in).
      var k = n ? parseInt(n, 10) - 1 : 0;
      var v0 = el.getAttribute("data-vb" + k).split(/[\s,]+/).map(parseFloat);
      var v1 = el.getAttribute("data-vb" + (k + 1)).split(/[\s,]+/).map(parseFloat);
      var ez = gsap.parseEase("power2.inOut"), nz = 16;
      var span = function (a0, w0, a1, w1, s) {
        if (Math.abs(w0 - w1) < 1e-12) return [a0 + (a1 - a0) * s, w0];
        var fx = (a1 * w0 - a0 * w1) / (w0 - w1), wz = w0 * Math.pow(w1 / w0, s);
        return [fx - (fx - a0) * wz / w0, wz];
      };
      var box = function (s) {
        var x = span(v0[0], v0[2], v1[0], v1[2], s), y = span(v0[1], v0[3], v1[1], v1[3], s);
        return [x[0], y[0], x[1], y[1]].map(function (q) { return q.toFixed(6); }).join(" ");
      };
      for (var iz = 0; iz < nz; iz++)
        tl.fromTo(el, { attr: { viewBox: box(ez(iz / nz)) } },
          { attr: { viewBox: box(ez((iz + 1) / nz)) }, duration: d / nz, ease: "none", immediateRender: k === 0 && iz === 0 },
          at + d * iz / nz);
      return;
    }
    if (name === "count") {
      var from = num(el, "data-from", 0), to = num(el, "data-to", 0), f = el.getAttribute("data-fmt") || "int";
      var o = { v: from };
      el.innerHTML = fmt(from, f);
      tl.fromTo(o, { v: from }, { v: to, duration: d, ease: "power2.out", onUpdate: function () { el.innerHTML = fmt(o.v, f); } }, at);
      return;
    }
    var targets = isNaN(st) ? [el] : Array.prototype.slice.call(el.children);
    var v = vars(name, el, d);
    if (!v) return;
    var first = true;
    if (touched) { for (var i = 0; i < targets.length; i++) if (touched.has(targets[i])) first = false; }
    v[1].immediateRender = first;
    if (!isNaN(st)) v[1].stagger = st;
    tl.fromTo(targets, v[0], v[1], at);
    if (touched) targets.forEach(function (x) { touched.add(x); });
  }
  SCENES.forEach(function (sc) {
    var root = document.getElementById("sc-" + sc.id);
    var inner = root.querySelector(".sc-in");
    tl.set(inner, { autoAlpha: 1 }, sc.start);
    tl.set(inner, { autoAlpha: 0 }, sc.start + sc.duration);
    var els = root.querySelectorAll(SLOTS.map(function (n) { return "[data-a" + n + "]"; }).join(","));
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      SLOTS.forEach(function (n) {
        var name = el.getAttribute("data-a" + n);
        if (!name) return;
        add(el, name, num(el, "data-t" + n, 0), num(el, "data-d" + n, NaN), num(el, "data-st", NaN), sc.start, n);
      });
    }
  });
  if (tl.duration() < TOTAL) tl.set({}, {}, TOTAL);
  // equal math scale: every formula SVG uses MathJax ex units; size them by one ex height
  document.querySelectorAll(".math svg").forEach(function (m) {
    ["width", "height"].forEach(function (k) {
      var v = m.getAttribute(k);
      if (v && /ex$/.test(v)) m.style[k] = (parseFloat(v) * 22) + "px";
    });
  });
  window.__timelines = window.__timelines || {};
  window.__timelines["main"] = tl;

  // ---- inside the hyperframes slideshow player (hyperframes preview/present): scenes bootstrap, nav replay.
  // ---- in the single-file deck (<html data-standalone>, see _standalone): nav replay for build/standalone.js.
  var pw = null;
  try { if (window.parent && window.parent !== window && window.parent.document.querySelector("hyperframes-slideshow")) pw = window.parent; } catch (e) { pw = null; }
  var solo = !pw && document.documentElement.hasAttribute("data-standalone");
  if (!pw && !solo) { tl.seek(SCENES[0].start + 0.001, false); return; }

  if (pw) {
    var msg = { source: "hf-preview", type: "timeline", durationInFrames: Math.round(TOTAL * 30), durationSeconds: TOTAL,
                compositionWidth: 1920, compositionHeight: 1080, scenes: SCENES };
    var post = function () { try { pw.postMessage(msg, "*"); } catch (e) {} };
    var sched = function () { setTimeout(post, 350); setTimeout(post, 1200); setTimeout(post, 2600); };
    if (document.readyState === "complete") sched(); else window.addEventListener("load", sched);
  }

  var raw = tl.seek.bind(tl), shown = null, drv = null, SPEED = 1.3, MAXD = 2.2;
  // Replays run on wall-clock time. With GSAP's default lag smoothing, a window that draws only a few
  // frames per second (unfocused or occluded) advances 33 ms per frame, so a replay stalls mid-motion.
  gsap.ticker.lagSmoothing(0);
  function idx(t) { for (var i = SCENES.length - 1; i >= 0; i--) if (t >= SCENES[i].start - 1e-6) return i; return 0; }
  tl.seek = function (pos, sup) {
    if (typeof pos !== "number" || !isFinite(pos)) return raw(pos, sup);
    // A repeated seek to the target of the running replay (a resent position) would kill it and jump to the end,
    // so let the replay finish.
    if (drv && Math.abs(pos - shown) < 1e-4) return tl;
    if (drv) { drv.kill(); drv = null; }
    var from = null;
    if (shown === null) from = SCENES[idx(pos)].start;
    else if (pos > shown + 1e-4) { var ia = idx(shown), ib = idx(pos); from = ib === ia ? shown : SCENES[ib].start; }
    shown = pos;
    if (from === null || pos - from < 0.03) return raw(pos, sup);
    raw(from, false);
    var p = { t: from };
    // An uncapped scene (Slide.uncapped) keeps its long motion per click at SPEED instead of squeezing it into MAXD.
    var cap = SCENES[idx(pos)].uncapped ? Infinity : MAXD;
    drv = gsap.to(p, { t: pos, duration: Math.min((pos - from) / SPEED, cap), ease: "none",
      onUpdate: function () { raw(p.t, false); }, onComplete: function () { drv = null; } });
    return tl;
  };

  if (solo) {
    // build/standalone.js drives the single-file deck through these. seek replays forward motion as above,
    // jump shows a step at once (overview, slide number, speaker-window previews).
    window.__hfDeck = { tl: tl, scenes: SCENES, seek: function (pos) { return tl.seek(pos, false); },
      jump: function (pos) { if (drv) { drv.kill(); drv = null; } shown = pos; return raw(pos, false); } };
  }
})();
"""

# .mp4 (a video) is inlined as a data URI like the pictures. An .html page (a live iframe, a WebGL viewer for example)
# goes into srcdoc instead: Chrome refuses a data: URL over 2 MB in a frame (the frame shows about:blank#blocked),
# and such a page with its scripts and data passes 2 MB easily.
MIME = {".png": "image/png", ".svg": "image/svg+xml", ".woff2": "font/woff2", ".ttf": "font/ttf",
        ".mp4": "video/mp4", ".webp": "image/webp", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".gif": "image/gif"}
HANGUL = re.compile(r"[\u3131-\u318E\uAC00-\uD7A3]")
# the Pretendard rule in BASE_CSS; the single-file deck drops it (2 MB) when no slide shows Hangul
PRETENDARD_FACE = re.compile(r'@font-face \{ font-family: "Pretendard";[^}]*\}\n?')


def _standalone(doc: str, hangul: bool = True) -> str:
    """composition/index.html as one file for a computer with nothing installed (a conference PC): no server, no
    npx, no network. GSAP, fonts and pictures go in as data URIs, so the deck is a single file that depends on no
    path. <html data-standalone> makes RUNTIME_JS hand the timeline to build/standalone.js, which adds the keys,
    the speaker window and the overview."""
    if not hangul:
        doc = PRETENDARD_FACE.sub("", doc, count=1)
    uris = {}

    def uri(rel):
        if rel not in uris:
            with open(os.path.join(COMP, rel), "rb") as f:
                uris[rel] = f"data:{MIME[os.path.splitext(rel)[1].lower()]};base64,{base64.b64encode(f.read()).decode()}"
        return uris[rel]

    tag = '<script src="vendor/gsap.min.js"></script>'
    with open(os.path.join(COMP, "vendor", "gsap.min.js"), encoding="utf-8") as f:
        gsap = f.read()
    with open(os.path.join(HERE, "standalone.js"), encoding="utf-8") as f:
        solo_js = f.read()
    if tag not in doc or "</script" in gsap.lower() or "</script" in solo_js.lower():
        raise SystemExit("standalone: gsap.min.js tag missing, or gsap.min.js or standalone.js contains </script")
    end = doc.rindex("</body>")
    head = f"<style>{STANDALONE_CSS}</style>\n</head>"
    out = (doc[:end] + f"<script>{solo_js}</script>\n" + doc[end:]).replace("</head>", head, 1)
    out = out.replace(tag, "<script>\x00</script>", 1).replace("<html ", "<html data-standalone ", 1)
    pages = {}

    def page(m):  # a placeholder now and the escaped page last, so its own src= and url() stay out of the check below
        key = f"\x00page{len(pages)}\x00"
        with open(os.path.join(COMP, m.group(1)), encoding="utf-8") as f:
            pages[key] = html.escape(f.read(), quote=True)
        return f'srcdoc="{key}"'

    out = re.sub(r'\bsrc="(assets/[^"]+\.html)"', page, out)
    out = re.sub(r'\b(src|href)="((?:assets|fonts)/[^"]+)"', lambda m: f'{m.group(1)}="{uri(m.group(2))}"', out)
    out = re.sub(r'url\("?((?:assets|fonts)/[^")]+)"?\)', lambda m: f'url("{uri(m.group(1))}")', out)
    # hyperlinks on slides are not files: <a href="https://..."> stays as it is (a reference card that links its
    # papers). Every other src or href, an <image href> included, must still be embedded.
    links = set(re.findall(r'<a\b[^>]*?\bhref="(https?://[^"]+)"', out))
    left = sorted({v for v in re.findall(r'\b(?:src|href)="([^"]*)"', out) + re.findall(r'url\(\s*"?([^")\s]*)', out)
                   if not v.startswith(("data:", "#")) and v not in links})
    if left:
        raise SystemExit(f"standalone: still points at files: {left}")
    for key, body in pages.items():
        out = out.replace(key, body, 1)
    return out.replace("<script>\x00</script>", f"<script>{gsap}</script>", 1)


def build(extra_css: str = "", title: str = "Talk", standalone: str = "", lang: str = "en") -> dict:
    """lang: the slide text language, "en" or "ko" (talk.json). It sets <html lang>; the audit reads talk.json."""
    # integer milliseconds so scene boundaries never overlap by float rounding
    t_ms = 0
    for s in SLIDES:
        d_ms = int(round((s.holds[-1] + TAIL) * 1000))
        d_ms = int(math.ceil(d_ms / 1000.0) * 1000)  # whole seconds: start+duration is exact in float
        s.start = t_ms / 1000.0
        s.duration = d_ms / 1000.0
        t_ms += d_ms
    total = t_ms / 1000.0
    bad = _check_holds()
    if bad:
        raise SystemExit("hold check failed (a step would stop these tweens half-way or never play them):\n  "
                         + "\n  ".join(bad))
    scenes = [{"id": s.id, "start": s.start, "duration": s.duration, **({"uncapped": True} if s.uncapped else {})}
              for s in SLIDES]
    island = {
        "slides": [
            {"sceneId": s.id, "notes": s.notes, "fragments": [round(s.start + h, 3) for h in s.holds]}
            for s in SLIDES
        ],
        "slideSequences": [],
    }
    island_json = json.dumps(island, ensure_ascii=False, indent=1)
    scenes_html = "".join(_scene_html(s) for s in SLIDES)
    js = (RUNTIME_JS.replace("__SCENES__", json.dumps(scenes)).replace("__TOTAL__", f"{total:g}")
          .replace("__DEF__", json.dumps(DEF)).replace("__SLOTS__", json.dumps(list(SLOTS))))
    doc = f"""<!doctype html>
<html lang="{esc(lang)}">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width={W}, height={H}" />
<title>{esc(title)}</title>
<script src="vendor/gsap.min.js"></script>
<style>{BASE_CSS}{extra_css}</style>
</head>
<body>
<script type="application/hyperframes-slideshow+json">
{island_json}
</script>
<div id="root" data-composition-id="main" data-start="0" data-width="{W}" data-height="{H}" data-duration="{total:g}">
{scenes_html}
</div>
<script>{js}</script>
</body>
</html>
"""
    doc = _render_tex(doc)
    os.makedirs(COMP, exist_ok=True)
    with open(os.path.join(COMP, "index.html"), "w", encoding="utf-8") as f:
        f.write(doc)
    info = {"slides": len(SLIDES), "total": total, "bytes": len(doc.encode()),
            "fragments": {s.id: [round(s.start + h, 3) for h in s.holds] for s in SLIDES}}
    if standalone:
        solo = _standalone(doc, hangul=bool(HANGUL.search(scenes_html)))
        os.makedirs(DIST, exist_ok=True)
        with open(os.path.join(DIST, standalone), "w", encoding="utf-8") as f:
            f.write(solo)
        info["standalone"] = f"dist/{standalone} ({len(solo.encode()) / 1e6:.1f} MB)"
    return info
