"""Talk deck (talk-kit template). The sample slides below show every layout. The talk-build skill replaces them with
the slides of outline.md.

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
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from engine import SLIDES, a, a2, build  # noqa: E402
import clean_themes  # noqa: E402
from clean_themes import (CSS, ECHO, LABEL, add_logo, closing_card, compare, equation, figure,  # noqa: E402
                          opener, statement, title_card)
from figs import (ACCENT, INK, LINE, MUTED, PRIMARY, SILVER, axes, lin, poly, svg, txt, xtick, ytick,  # noqa: E402
                  zoom_svg)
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
SECTIONS = [("01", "Background"), ("02", "Method"), ("03", "Results"), ("04", "Outlook")]

EXTRA_CSS = r"""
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


# ------------------------------------------------------------------ sample: an illustrative damped pendulum
# Made-up numbers, not a measurement: angle(t) = 10° e^(-t/tau) cos(2 pi t / T) with period T = 2 s and decay time
# tau = 20 s, so the quality factor is Q = pi tau / T = 31.4.
PERIOD, DECAY = 2.0, 20.0
ZOOM_T, ZOOM_D = 1.8, 1.4  # the zoom starts after the first hold; the dashed box and the old ticks leave just before it
ZOOM_AT = 10.0             # the zoom shows the swing from 10 s to 12 s
SWING_HOLDS = [1.4, 4.0]


def swing_fig(w, h):
    """The swing angle over 30 s. A dashed box marks one period, and a click zooms into it (engine preset zoombox).
    The curve sits in a nested SVG in data units with a non-scaling stroke. The box and the full-scale ticks fade out
    before the move, the zoomed ticks fade in after it."""
    import math  # noqa: PLC0415 (only this sample needs it)
    L, R, T, B = 200, w - 120, 60, h - 140
    full, zoom = (0.0, -11.0, 30.0, 22.0), (ZOOM_AT, -11.0, PERIOD, 22.0)  # x, y, width, height in data units
    xs = [i / 50 for i in range(30 * 50 + 1)]
    ys = [10 * math.exp(-x / DECAY) * math.cos(2 * math.pi * x / PERIOD) for x in xs]
    pts = " ".join(f"{x:.2f},{-y:.3f}" for x, y in zip(xs, ys))  # y flipped: SVG y runs down
    vec = 'vector-effect="non-scaling-stroke"'
    layer = (f'<line x1="0" y1="0" x2="30" y2="0" stroke="{LINE}" stroke-width="2" {vec}/>'
             f'<g {a("wipe", 0.4, 1.0)}><polyline points="{pts}" fill="none" stroke="{PRIMARY}" stroke-width="5" '
             f'stroke-linejoin="round" {vec}/></g>')
    X0, X1 = lin(0, 30, L, R), lin(ZOOM_AT, ZOOM_AT + PERIOD, L, R)
    Y = lin(-11, 11, B, T)
    gone = " " + a2("out", ZOOM_T - 0.3, 0.3)
    box = (f'<rect x="{X0(ZOOM_AT):.1f}" y="{Y(10.5):.1f}" width="{X0(ZOOM_AT + PERIOD) - X0(ZOOM_AT):.1f}" '
           f'height="{Y(-10.5) - Y(10.5):.1f}" fill="none" stroke="{INK}" stroke-width="3" stroke-dasharray="12 9" '
           f'{a("fade", 1.0, 0.4)}{gone}/>')
    o = [axes(L, R, T, B, 0.2, yname="angle (°)", ywide="−10", xname="time (s)"),
         zoom_svg(L, T, R - L, B - T, [(full[0], -full[1] - full[3], full[2], full[3]),
                                       (zoom[0], -zoom[1] - zoom[3], zoom[2], zoom[3])], [(ZOOM_T, ZOOM_D)], layer,
                  extra=' preserveAspectRatio="none"'),
         box, ytick(Y(10), L, "10", 0.2), ytick(Y(-10), L, "−10", 0.2),
         xtick(X0(0), B, "0", 0.2, extra=gone), xtick(X0(15), B, "15", 0.2, extra=gone),
         xtick(X0(30), B, "30", 0.2, extra=gone),
         xtick(X1(ZOOM_AT), B, "10", ZOOM_T + ZOOM_D), xtick(X1(ZOOM_AT + PERIOD), B, "12", ZOOM_T + ZOOM_D)]
    return svg(w, h, "".join(o))


# ------------------------------------------------------------------ sample sketches (no text: the layouts label them)
def sketch_decay(w, h):
    """A damped swing in miniature: the curve inside its dashed envelope."""
    import math  # noqa: PLC0415
    X, Y = lin(0, 6, 8, w - 8), lin(-1, 1, h - 10, 10)
    xs = [i / 20 for i in range(121)]
    env = [math.exp(-x / 3) for x in xs]
    swing = [e * math.cos(2 * math.pi * x) for x, e in zip(xs, env)]
    return svg(w, h, poly(X, Y, xs, env, SILVER, width=3, dash="10 8")
               + poly(X, Y, xs, [-e for e in env], SILVER, width=3, dash="10 8") + poly(X, Y, xs, swing, PRIMARY, width=5))


def sketch_peaks(w, h):
    """The height of each swing, one bar per period, each 0.8 of the one before; the first bar in the primary colour."""
    bw = w / 9
    o = [f'<line x1="0" y1="{h - 4}" x2="{w}" y2="{h - 4}" stroke="{SILVER}" stroke-width="3"/>']
    for i in range(7):
        v = 0.9 * 0.8 ** i
        o.append(f'<rect x="{(i + 1) * bw:.0f}" y="{h - 4 - v * (h - 20):.0f}" width="{bw * 0.7:.0f}" '
                 f'height="{v * (h - 20):.0f}" rx="4" fill="{PRIMARY if i == 0 else SILVER}"/>')
    return svg(w, h, "".join(o))


def pendulum(length, bob, col):
    """A pendulum pictogram for the compare layout (520 x 300): pivot bar, string `length` px, bob of radius `bob`,
    and the dashed arc of its swing (35 degrees either way)."""
    import math  # noqa: PLC0415
    y = 24 + length
    dx, dy = length * math.sin(math.radians(35)), 24 + length * math.cos(math.radians(35))
    return (f'<svg viewBox="0 0 520 300" width="520" height="300">'
            f'<path d="M {260 - dx:.1f} {dy:.1f} A {length} {length} 0 0 0 {260 + dx:.1f} {dy:.1f}" fill="none" '
            f'stroke="{SILVER}" stroke-width="5" stroke-dasharray="12 10"/>'
            f'<line x1="180" y1="24" x2="340" y2="24" stroke="{INK}" stroke-width="10" stroke-linecap="round"/>'
            f'<line x1="260" y1="24" x2="260" y2="{y}" stroke="{col}" stroke-width="8"/>'
            f'<circle cx="260" cy="{y}" r="{bob}" fill="{col}"/></svg>')


# ------------------------------------------------------------------ notes
def note_values():
    """{name: (text, what it is)} for the {name} number slots in notes.md (edit_server.py lists them)."""
    return {"zoom_s": (f"{PERIOD:g}", "length of the zoomed time window on the sample chart (s)")}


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
    F_("swing", "Each swing is a little smaller", swing_fig, holds=SWING_HOLDS,
       callout=("note", "Zoomed in, one swing takes two seconds.", 3.0), sec="01")

    section(1)
    EQ("equations", "Two numbers describe the decay", [
        ("Decay time", "amplitude falls to 1/e", sketch_decay, "decay",
         r"\theta(t)=\theta_0\,e^{-t/\tau}\cos\frac{2\pi t}{T}", 0.3),
        ("Quality factor", "how long it rings", sketch_peaks, "quality", r"Q=\frac{\pi\tau}{T}", 2.4),
    ], holds=[2.2, 4.3, 5.1], callout=("insight", "A longer decay time means a higher Q.", 4.4), sec="02")

    section(2)
    ST("numbers", "Three numbers describe one pendulum", [
        ("2 s", "period", 0.4), ("20 s", "decay time", 0.9), ("31", "quality factor", 1.4),
    ], holds=[2.3, 3.1], callout=("question", "Where does the lost energy go?", 2.4), sec="03")

    section(3)
    CP("next", "Two changes to try next", [
        (pendulum(210, 26, PRIMARY), "Longer string", "Slower swing, same decay?", 0.3),
        (pendulum(140, 52, ACCENT), "Heavier bob", "Less damping from the air", 1.2),
    ], holds=[1.2, 2.1], sec="04")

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
