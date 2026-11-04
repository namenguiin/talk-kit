"""Lab meeting deck: damping of a pendulum with a paper vane (talk-kit). The slides follow outline.md row by row.

Rebuild:  ./build.sh               (build/deck.py: composition/index.html and dist/<folder>.html)
Check:    ./check.sh               (design harness: HARNESS: PASS or FAIL, audit/slide-NN.png, audit/contact-sheet.png)
Notes:    notes.md, one section per slide, read at every build (speaker_notes.py, attach_notes below).
          ./edit.command edits them from the speaker window of the single file (build/edit_server.py).
Present:  open dist/<folder>.html in a browser, no server (P speaker window, O overview, F full screen).
Talk facts (type, date, event, title, names, slide language) live in talk.json; the constants below read it.
Visual rules: frame.md. Slide plan: outline.md (decisions behind it: brief.md).
"""
import datetime
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from engine import SLIDES, a, build  # noqa: E402
import clean_themes  # noqa: E402
from clean_themes import (CSS, ECHO, LABEL, add_logo, closing_card, compare, equation, figure,  # noqa: E402
                          opener, statement, title_card)
from figs import (BLUE, GOLD, INK, LINE, MUTED, PAPER, RED, SILVER, TEAL_INK, arrow, axes, lin, poly, svg,  # noqa: E402
                  txt, vline, xtick, ytick)
from fit_decay import CUT_S, F_HZ, LOG_A0, LOG_DTAU, LOG_TAU, load, loglin, split  # noqa: E402
import speaker_notes  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "talk.json"), encoding="utf-8") as _f:
    TALK = json.load(_f)
LANG = TALK.get("lang", "en")          # slide text language, "en" or "ko"
clean_themes.set_lang(LANG)
TH = ECHO


def _date(iso):
    d = datetime.date.fromisoformat(iso)
    return f"{d.year}년 {d.month}월 {d.day}일" if LANG == "ko" else f"{d.day} {d:%b %Y}"


def _people():
    """(WHO, AFFIL) for the title card: the presenter first, then talk.json "authors"; Korean names on Korean slides."""
    key = "name_ko" if LANG == "ko" else "name"
    people = [TALK["presenter"]] + list(TALK.get("authors") or [])
    names = [p.get(key) or p.get("name", "") for p in people]
    who = ", ".join(n for n in names if n)
    if LANG == "ko":
        who = f'<span lang="ko">{who}</span>'
    p = TALK["presenter"]
    affil = (p.get("affiliation_ko") if LANG == "ko" else "") or p.get("affiliation", "")
    return who, (f'<span lang="ko">{affil}</span>' if LANG == "ko" else affil)


def _cover():
    """(TITLE, EVENT) of the title card (frame.md Layout 1). Lab meeting: the title is "<event>, <date>" and the teal
    line is the topic. Other talks: the talk title, then "<event>, <date>" in teal. "\n" in a title is a line break."""
    when = _date(TALK["date"])
    event = TALK.get("event", "")
    if TALK.get("type") == "lab-meeting":
        return f"{event or 'Lab meeting'}, {when}", TALK.get("topic", "")
    return TALK.get("title", ""), (f"{event}, {when}" if event else when)


TITLE, EVENT = _cover()
WHO, AFFIL = _people()
MASCOT = TALK.get("mascot", True)      # mascot art on the title and closing cards, when composition/assets has it
DIST_NAME = os.path.basename(ROOT).replace(" ", "_") + ".html"   # the single-file deck in dist/
# section openers and the outline slide share these titles; sec numbers on content slides follow them
SECTIONS = [("01", "Setup"), ("02", "Decay"), ("03", "Vane and next steps")]

# next: each column centred in its half, so the body has no empty right side (frame.md Do's and Don'ts)
EXTRA_CSS = r"""
#sc-next .cp-c { text-align: center; }
#sc-next .cp-p { margin: 0 auto; }
"""


def pg():
    return str(len(SLIDES) + 1)


# One-line wrappers: the echo frame, the next page number, no citation line (sources go to notes.md).
def F_(sid, title, fig, holds, callout=None, sec="01"):
    return figure(sid, title, fig, holds, "", callout=callout, th=TH, sec=sec, pg=pg())


# A slide that presents one work (paper, book, article): the title is the work's name, then its authors' surnames
# and year in grey 44 px on the same line (CSS `.t .by`). The slide name in the overview and the presenter window
# drops the markup.
def FW(sid, name, by, fig, holds, callout=None, sec="01"):
    from html import escape
    s = F_(sid, f'{escape(name)} <span class="by">{escape(by)}</span>', fig, holds, callout=callout, sec=sec)
    s.label = f"{name}, {by}"
    return s


def ST(sid, title, items, holds, callout=None, sec="01"):
    return statement(sid, title, items, holds, "", callout=callout, th=TH, sec=sec, pg=pg())


def CP(sid, title, cols, holds, callout=None, sec="01"):
    return compare(sid, title, cols, holds, "", callout=callout, th=TH, sec=sec, pg=pg())


def EQ(sid, title, parts, holds, callout=None, sec="01"):
    return equation(sid, title, parts, holds, "", callout=callout, th=TH, sec=sec, pg=pg())


def section(k):
    """The opener of section k (SECTIONS[k]), sceneId "sec<number>". Returns its Slide."""
    num, name = SECTIONS[k]
    return opener(f"sec{num}", num, name)


# ------------------------------------------------------------------ data
# Every peak on the slides comes from sources/decay.csv through fit_decay.py. The curves on decay, semilog and vane are
# the fit log.md reports (A0 10.0 cm, tau 12.5 s); only cut shows refits (fit_decay.loglin).
# log.md line 1 calls this run "synthetic test data", so the four slides drawn from decay.csv say so (brief.md open
# item 1). For a real measurement set DATA_TAG = "" and rebuild: the tag leaves all four slides at once.
DATA_TAG = "synthetic test data"
T_S, A_CM = load()
N_PEAKS = len(T_S)
N_LATE = sum(1 for t in T_S if t > CUT_S)
DOT_R = 9
Y_NAME, Y_WIDE = "amplitude (cm)", "0.1"   # one y name, placed for the widest tick of the three charts


def fit_cm(t):
    """The fit log.md line 6 reports, in cm."""
    return LOG_A0 * math.exp(-t / LOG_TAU)


def chart(w, h):
    """(L, R, T, B, X): the plot box and time axis of decay, semilog and vane, so the axes stay put between them."""
    L, R, T, B = 150, w - 50, 60, h - 120
    return L, R, T, B, lin(0, 60, L + 28, R - 20)


def time_ticks(X, B, t):
    return "".join(xtick(X(v), B, str(v), t) for v in (0, 30, 60))


def log_frame(w, h, t):
    """Axes and ticks shared by semilog and vane, and their (X, Y). The y axis is logarithmic, 0.05 to 20 cm."""
    L, R, T, B, X = chart(w, h)
    ly = lin(math.log10(0.05), math.log10(20), B, T)

    def Y(v):
        return ly(math.log10(v))

    o = axes(L, R, T, B, t, yname=Y_NAME, ywide=Y_WIDE, xname="time (s)") + time_ticks(X, B, t)
    return o + "".join(ytick(Y(v), L, f"{v:g}", t) for v in (10, 1, 0.1)), X, Y


def dots(X, Y, ts, vs, attrs=""):
    """Peaks as one <g> in the primary colour. attrs animates the group, or with st its dots one after the other."""
    c = "".join(f'<circle cx="{X(t):.1f}" cy="{Y(v):.1f}" r="{DOT_R}"/>' for t, v in zip(ts, vs))
    return f'<g fill="{BLUE}" {attrs}>{c}</g>'


def tag_line(x):
    """DATA_TAG as the second line of a label: a <tspan> of the same <text>, so the pair stays one text piece."""
    return f'<tspan x="{x:.1f}" dy="42" fill="{MUTED}" font-weight="400">{DATA_TAG}</tspan>' if DATA_TAG else ""


# ------------------------------------------------------------------ setup
SETUP_HOLDS = [1.4, 2.8, 4.1, 4.9]   # entry, the pull, the camera and the peak, the question
SETUP_Q = 4.2


# Claim: a 1.0 m pendulum with a paper vane swings in air and a camera reads its peaks. Evidence: log.md lines 3-4.
# A redrawn schematic. The vane above the bob is an assumption of the drawing (brief.md open item 8), and the pull is
# drawn at 16 degrees so that it reads from the back of the room (10 cm on 1.0 m is about 5.7 degrees).
def setup_fig(w, h):
    px, py, length, bob, vane_r, pull = 470, 34, 352, 34, 268, 16
    th = math.radians(pull)
    sn, cs = math.sin(th), math.cos(th)
    t_pull, d_pull = 1.5, 0.8

    def shifted(r, inner):
        """Labels ride with the point r px down the string: the same path as the spin, at the same constant speed."""
        return f'<g {a("shift", t_pull, d_pull, sx=round(-r * sn, 1), sy=round(-r * (1 - cs), 1), ease="none")}>{inner}</g>'

    # the swing, drawn first so that the pendulum passes over it
    xl, xr, ya = px - length * sn, px + length * sn, py + length * cs
    rest = vline(px, py, ya + 62, t_pull, col=SILVER, dash="10 10", width=3)
    arc = (f'<path d="M {xl:.1f} {ya:.1f} A {length} {length} 0 0 0 {xr:.1f} {ya:.1f}" fill="none" stroke="{SILVER}" '
           f'stroke-width="4" stroke-dasharray="12 10" {a("fade", 1.9, 0.5)}/>')
    # the pendulum: its group turns about the pivot (data-svg-origin is GSAP's origin in figure px)
    vy, vane_w, vane_h = py + vane_r, 120, 34
    swing = (f'<g {a("fade", 0.2, 0.5)}><g {a("spin", t_pull, d_pull, r0=0, r1=pull, svg_origin=f"{px} {py}")}>'
             f'<line x1="{px}" y1="{py}" x2="{px}" y2="{py + length}" stroke="{INK}" stroke-width="4"/>'
             f'<rect x="{px - vane_w / 2}" y="{vy - vane_h / 2}" width="{vane_w}" height="{vane_h}" rx="3" fill="{GOLD}" '
             f'stroke="{INK}" stroke-width="3"/>'
             f'<circle cx="{px}" cy="{py + length}" r="{bob}" fill="{SILVER}" stroke="{INK}" stroke-width="3"/></g></g>')
    support = (f'<g {a("fade", 0.2, 0.5)}><line x1="{px - 170}" y1="{py - 8}" x2="{px + 170}" y2="{py - 8}" '
               f'stroke="{INK}" stroke-width="10" stroke-linecap="round"/>'
               f'<circle cx="{px}" cy="{py}" r="7" fill="{INK}"/></g>')
    # the release: rest position to pulled bob, under the swing
    my = ya + 62
    release = (f'<g {a("fade", 2.1, 0.5)}>{arrow((xl + px) / 2, my, xl, my, INK, width=3, head=14)}'
               f'{arrow((xl + px) / 2, my, px, my, INK, width=3, head=14)}</g>')
    # the camera on the right, looking at the end of the arc
    cx, cy = 1290, 290
    camera = (f'<g {a("rise", 2.9, 0.6)}>'
              f'<circle cx="{cx + 52}" cy="{cy - 36}" r="34" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>'
              f'<circle cx="{cx + 136}" cy="{cy - 36}" r="34" fill="{PAPER}" stroke="{INK}" stroke-width="3"/>'
              f'<rect x="{cx}" y="{cy}" width="190" height="112" rx="12" fill="{SILVER}" stroke="{INK}" stroke-width="3"/>'
              f'<polygon points="{cx},{cy + 28} {cx - 54},{cy + 8} {cx - 54},{cy + 104} {cx},{cy + 84}" fill="{INK}"/></g>')
    sight = (f'<line x1="{cx - 60}" y1="{cy + 56}" x2="{xr + 22:.1f}" y2="{ya:.1f}" stroke="{SILVER}" stroke-width="3" '
             f'stroke-dasharray="10 10" {a("fade", 3.2, 0.4)}/>')
    peak = f'<circle cx="{xr:.1f}" cy="{ya:.1f}" r="13" fill="{BLUE}" {a("pop", 3.4, 0.6)}/>'
    o = [rest, arc, support, swing, release, sight, camera, peak,
         txt(px + 18, py + length * 0.5, "1.0 m", t=0.6),
         shifted(vane_r, txt(px - vane_w / 2 - 22, vy + 11, "paper vane", t=0.6, anchor="end")),
         shifted(length, txt(px - bob - 22, py + length + 11, "200 g steel bob", t=0.6, anchor="end")),
         txt(w, 44, "schematic", t=0.6, anchor="end", fill=MUTED, weight=400),
         txt((xl + px) / 2, my + 44, "10 cm release", t=2.1, anchor="middle"),
         txt(cx + 95, cy + 164, "60 fps camera", t=3.0, anchor="middle")]
    return svg(w, h, "".join(o))


# ------------------------------------------------------------------ decay
DECAY_HOLDS = [2.3, 3.8]             # entry (axes, then the peaks left to right), the fit


# Claim: over 60 s the amplitude fell about 120-fold (9.949 to 0.081 cm). Evidence: decay.csv all rows, log.md line 6.
def decay_fig(w, h):
    L, R, T, B, X = chart(w, h)
    Y = lin(0, 10, B, T)
    xs = [i / 4 for i in range(241)]
    curve = poly(X, Y, xs, [fit_cm(x) for x in xs], TEAL_INK, width=5,
                 extra=' pathLength="1" class="dr" ' + a("draw", 2.4, 1.1))
    tag = f', <tspan fill="{MUTED}" font-weight="400">{DATA_TAG}</tspan>' if DATA_TAG else ""
    o = [axes(L, R, T, B, 0.2, yname=Y_NAME, ywide=Y_WIDE, xname="time (s)"), time_ticks(X, B, 0.2),
         ytick(Y(0), L, "0", 0.2), ytick(Y(10), L, "10", 0.2),
         curve, dots(X, Y, T_S, A_CM, a("pop", 0.7, 0.3, st=0.03)),
         txt(X(7), Y(8.2), f"{N_PEAKS} peaks{tag}", t=1.7),
         txt(X(14.5), Y(4.0), "exponential fit", t=3.2)]
    return svg(w, h, "".join(o))


# ------------------------------------------------------------------ semilog
SEMILOG_HOLDS = [1.4, 2.5, 3.2]      # axes and peaks, the fit, the label


# Claim: all 31 peaks sit within 4 % of one exponential. Evidence: decay.csv, log.md line 6 (the line), fit_decay.py
# (the largest departure from that line, 3.8 %, is a recomputed value).
def semilog_fig(w, h):
    frame, X, Y = log_frame(w, h, 0.2)
    worst = max(abs(v / fit_cm(t) - 1) for t, v in zip(T_S, A_CM))
    line = poly(X, Y, [0, 60], [fit_cm(0), fit_cm(60)], TEAL_INK, width=5,
                extra=' pathLength="1" class="dr" ' + a("draw", 1.5, 0.9))
    lx = X(27)
    o = [frame, line, dots(X, Y, T_S, A_CM, a("pop", 0.5, 0.3, st=0.015)),
         txt(lx, Y(9), f"all {N_PEAKS} peaks within {math.ceil(100 * worst)} %{tag_line(lx)}", t=2.6)]
    return svg(w, h, "".join(o))


# ------------------------------------------------------------------ fit
FIT_HOLDS = [2.2, 4.3]               # the decay time, the quality factor
FIT_Q = 2.4


# Claim: the fit gives tau = 12.5 +- 0.4 s and from it Q = 19.6. Evidence: log.md lines 5-7. No text in the sketches.
def sketch_tau(w, h):
    """An exponential with its 1/e guides at t = tau."""
    X, Y = lin(0, 4.2, 12, w - 12), lin(0, 1, h - 12, 12)
    xs = [i / 25 for i in range(106)]
    guide = f'stroke="{SILVER}" stroke-width="3" stroke-dasharray="10 10"'
    e = math.exp(-1)
    return svg(w, h, f'<g {a("fade", 0.4, 0.6)}>'
               f'<polyline points="{X(0)},{Y(1)} {X(0)},{Y(0)} {X(4.2)},{Y(0)}" fill="none" stroke="{SILVER}" stroke-width="3"/>'
               f'<line x1="{X(0)}" y1="{Y(e):.1f}" x2="{X(1):.1f}" y2="{Y(e):.1f}" {guide}/>'
               f'<line x1="{X(1):.1f}" y1="{Y(e):.1f}" x2="{X(1):.1f}" y2="{Y(0)}" {guide}/>'
               + poly(X, Y, xs, [math.exp(-x) for x in xs], TEAL_INK, width=5)
               + f'<circle cx="{X(1):.1f}" cy="{Y(e):.1f}" r="10" fill="{TEAL_INK}"/></g>')


def sketch_ratio(w, h):
    """The height of each swing, one bar per period, exp(-1 / (f tau)) = 0.85 of the bar before."""
    ratio = math.exp(-1 / (F_HZ * LOG_TAU))
    n, step, base = 12, (w - 24) / 12, h - 12
    bars = "".join(f'<rect x="{12 + i * step:.1f}" y="{base - (h - 24) * ratio ** i:.1f}" width="{step * 0.68:.1f}" '
                   f'height="{(h - 24) * ratio ** i:.1f}" rx="4" fill="{BLUE}"/>' for i in range(n))
    return svg(w, h, f'<line x1="12" y1="{base}" x2="{w - 12}" y2="{base}" stroke="{SILVER}" stroke-width="3" '
                     f'{a("fade", FIT_Q + 0.2, 0.4)}/><g {a("fade", FIT_Q + 0.2, 0.3, st=0.05)}>{bars}</g>')


# ------------------------------------------------------------------ vane
VANE_HOLDS = [1.0, 1.9, 2.6]         # the semilog chart again, the 40 s mark and late peaks, the label


# Claim: the 10 peaks after 40 s are in the fit, and the log says they may be biased. Evidence: log.md line 8, decay.csv.
# The chart of semilog comes back in the same place on the same axes (design-rules.md 6).
def vane_fig(w, h):
    L, R, T, B, X = chart(w, h)
    frame, _, Y = log_frame(w, h, 0.2)
    x40 = X(CUT_S)
    n_early = N_PEAKS - N_LATE
    shade = f'<rect x="{x40:.1f}" y="{T}" width="{R - x40:.1f}" height="{B - T}" fill="{LINE}" {a("fade", 1.1, 0.5)}/>'
    line = poly(X, Y, [0, 60], [fit_cm(0), fit_cm(60)], TEAL_INK, width=5, extra=" " + a("fade", 0.2, 0.5))
    late = dots(X, Y, T_S[n_early:], A_CM[n_early:], a("fillc", 1.3, 0.5, c0=BLUE, c1=RED))
    late = f'<g {a("fade", 0.2, 0.5)}>{late}</g>'
    lx = x40 + 28
    o = [shade, frame, vline(x40, T, B, 1.1, col=RED, width=4, d=0.5), line,
         dots(X, Y, T_S[:n_early], A_CM[:n_early], a("fade", 0.2, 0.5)), late,
         txt(lx, T + 60, f"{N_LATE} of {N_PEAKS} peaks after {CUT_S:g} s{tag_line(lx)}", t=2.0)]
    return svg(w, h, "".join(o))


# ------------------------------------------------------------------ cut
CUT_HOLDS = [1.2, 2.0, 2.8, 3.6]     # the reported band, then one refit per click


# Claim: leaving out the late peaks, or fitting them alone, keeps the decay time inside the reported +-0.4 s.
# Evidence: fit_decay.py refits of decay.csv (straight line through ln A, formal 1-sigma error bars), log.md line 6.
def cut_fig(w, h):
    L, R, B = 60, w - 60, h - 120
    X = lin(11.9, 13.1, L, R)
    lo, hi = LOG_TAU - LOG_DTAU, LOG_TAU + LOG_DTAU
    rows = [("all", loglin(T_S, A_CM), 170, BLUE, 1.3),
            ("first", loglin(*split(T_S, A_CM, 0, CUT_S)), 290, BLUE, 2.1),
            ("last", loglin(*split(T_S, A_CM, CUT_S + 1, 60)), 410, RED, 2.9)]
    lab_x = 680
    o = [f'<rect x="{X(lo):.1f}" y="0" width="{X(hi) - X(lo):.1f}" height="{B}" fill="{LINE}" {a("fade", 0.3, 0.5)}/>',
         vline(X(LOG_TAU), 84, B, 0.3, col=SILVER, dash="10 10", width=3),
         f'<g {a("fade", 0.2, 0.5)}>{arrow(L, B, R + 24, B, INK, width=3)}</g>',
         txt(R + 24, B + 100, "refit decay time (s)", t=0.2, d=0.5, anchor="end", size=36, weight=400),
         txt(X(LOG_TAU), 58, f"reported: {LOG_TAU:g} ± {LOG_DTAU:g} s", t=0.5, anchor="middle")]
    o += [xtick(X(v), B, f"{v:g}", 0.2) for v in (12, 12.5, 13)]
    for name, r, y, col, t in rows:
        x, x0, x1 = X(r["tau"]), X(r["tau"] - r["dtau"]), X(r["tau"] + r["dtau"])
        bar = (f'<g stroke="{col}" stroke-width="5" {a("fade", t, 0.4)}><line x1="{x0:.1f}" y1="{y}" x2="{x1:.1f}" y2="{y}"/>'
               f'<line x1="{x0:.1f}" y1="{y - 16}" x2="{x0:.1f}" y2="{y + 16}"/>'
               f'<line x1="{x1:.1f}" y1="{y - 16}" x2="{x1:.1f}" y2="{y + 16}"/></g>')
        tag = tag_line(lab_x) if name == "last" else ""
        o += [bar, f'<circle cx="{x:.1f}" cy="{y}" r="13" fill="{col}" {a("pop", t, 0.5)}/>',
              txt(lab_x, y + 11, f'{name} {r["n"]}: {r["tau"]:.2f}{tag}', t=t + 0.1, anchor="end")]
    return svg(w, h, "".join(o))


# ------------------------------------------------------------------ next
NEXT_HOLDS = [1.2, 2.1, 3.0]         # the stiffer vane, the repeat runs, the question
NEXT_Q = 2.2


# Claim: one run is not enough, so a stiffer vane and three repeat runs come next. Evidence: log.md line 8.
# Both pictures are sketches for the compare layout (520 x 300), without text. No values.
def vane_pair():
    """The paper vane as it bends, an arrow, and a stiffer vane that stays flat."""
    def hang(x, vane):
        return (f'<line x1="{x}" y1="10" x2="{x}" y2="222" stroke="{INK}" stroke-width="6"/>{vane}'
                f'<circle cx="{x}" cy="250" r="38" fill="{SILVER}" stroke="{INK}" stroke-width="4"/>')
    style = f'fill="{GOLD}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"'
    bent = f'<path d="M 34 176 Q 130 62 226 176 L 226 212 Q 130 98 34 212 Z" {style}/>'
    flat = f'<rect x="294" y="110" width="192" height="36" rx="3" {style}/>'
    return (f'<svg viewBox="0 0 520 300" width="520" height="300">{hang(130, bent)}{hang(390, flat)}'
            f'{arrow(236, 128, 284, 128, INK, width=6, head=18)}</svg>')


def three_runs():
    """Three decay lines on one set of axes, leaving one start point at slightly different slopes."""
    x0, y0 = 40, 34
    lines = "".join(f'<line x1="{x0}" y1="{y0}" x2="490" y2="{y}" stroke="{TEAL_INK}" stroke-width="6" '
                    f'stroke-linecap="round"/>' for y in (214, 240, 266))
    return (f'<svg viewBox="0 0 520 300" width="520" height="300">'
            f'<polyline points="14,6 14,290 516,290" fill="none" stroke="{SILVER}" stroke-width="5"/>{lines}</svg>')


# ------------------------------------------------------------------ notes
def note_values():
    """{name: (text, what it is)} for the {name} number slots in notes.md (edit_server.py lists them)."""
    return {}


def attach_notes():
    """Speaker notes from notes.md (speaker_notes.py), one section per slide, {name} slots from note_values().
    An empty section is fine. Once a note has "▶" cues, their count must match the slide's clicks."""
    try:
        tmpl = speaker_notes.parse(speaker_notes.read())
    except ValueError as e:
        raise SystemExit(str(e))
    values = {k: text for k, (text, _) in note_values().items()}
    ids = [s.id for s in SLIDES]
    bad = [f"no section for slide '{i}'" for i in ids if i not in tmpl]
    bad += [f"section '{i}' matches no slide" for i in tmpl if i not in ids]
    bad += [f"[{s.id}] {msg}" for s in SLIDES if s.id in tmpl for msg in speaker_notes.problems(tmpl[s.id], values)]
    bad += [f"[{s.id}] {msg}" for k, s in enumerate(SLIDES)
            if s.id in tmpl and speaker_notes.cues(speaker_notes.script(tmpl[s.id]))
            for msg in speaker_notes.cue_problems(tmpl[s.id], len(s.holds) - 1, k == len(SLIDES) - 1)]
    if bad:
        raise SystemExit("notes.md:\n  " + "\n  ".join(bad))
    for s in SLIDES:
        s.notes = speaker_notes.render(tmpl[s.id], values)


def main():
    title_card("title", TITLE, EVENT, WHO, AFFIL, mascot=MASCOT)
    ST("outline", LABEL["outline"], [(num, name, round(0.4 + 0.3 * k, 1)) for k, (num, name) in enumerate(SECTIONS)],
       holds=[2.1], sec="")

    section(0)
    F_("setup", "One pendulum with a paper vane", setup_fig, holds=SETUP_HOLDS,
       callout=("question", "How fast does the vane damp the swing?", SETUP_Q), sec="01")

    section(1)
    F_("decay", "The swing shrinks from 10 cm to 0.08 cm", decay_fig, holds=DECAY_HOLDS, sec="02")
    F_("semilog", "On a log axis the decay is a straight line", semilog_fig, holds=SEMILOG_HOLDS, sec="02")
    EQ("fit", "Two numbers sum up the decay", [
        ("Decay time", f"all {N_PEAKS} peaks fitted", sketch_tau, "eq_tau",
         r"\begin{aligned}A(t)&=A_0\,e^{-t/\tau}\\ \tau&=12.5\pm0.4\ \mathrm{s}\end{aligned}", 0.3),
        ("Quality factor", f"frequency {F_HZ:.2f} Hz", sketch_ratio, "eq_q",
         r"\begin{aligned}Q&=\pi f\tau\\ Q&=19.6\end{aligned}", FIT_Q),
    ], holds=FIT_HOLDS, sec="02")

    section(2)
    F_("vane", "The vane bends after about 40 s", vane_fig, holds=VANE_HOLDS, sec="03")
    F_("cut", "Late peaks barely move the decay time", cut_fig, holds=CUT_HOLDS, sec="03")
    CP("next", "Next: a stiffer vane and three repeat runs", [
        (vane_pair(), "Stiffer vane", "Stays flat past 40 s", 0.3),
        (three_runs(), "Three repeat runs", "Spread of decay time", 1.3),
    ], holds=NEXT_HOLDS, callout=("question", "Should the fit stop at 40 s?", NEXT_Q), sec="03")

    closing_card(mascot=MASCOT)

    attach_notes()
    add_logo(SLIDES)
    name = TALK["presenter"].get("name_ko" if LANG == "ko" else "name") or TALK["presenter"].get("name", "")
    info = build(extra_css=CSS + EXTRA_CSS, title=f"{(TITLE or EVENT).replace(chr(10), ' ')} · {name}",
                 standalone=DIST_NAME, lang=LANG)
    print({k: v for k, v in info.items() if k != "fragments"})


if __name__ == "__main__":
    if sys.argv[1:] == ["--note-values"]:  # edit_server.py lists the number names and values for the notes editor
        print(json.dumps(note_values(), ensure_ascii=False))
    else:
        main()
