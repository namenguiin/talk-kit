"""Theme-aware clean layouts for HyperFrames slideshow decks (talk-kit template). Colours come from frame.md
(theme.py), the logo and mascot from optional files in composition/assets/.

Themes: plain, echo, band, rail. Decks use echo (house rule). Content geometry comes from the theme, so figures are
drawn at their final pixel size and text never scales below 30px.
Decorative section numerals are ::before content, not text.
The accent-outlined square top right follows frame.md's front matter line `square: true|false` (theme.SQUARE).
One slide can still pass opener(..., square=False), title_card(..., square=False) or dataclasses.replace(ECHO, square=False).
"""
import os
import re
import struct
from dataclasses import dataclass

from engine import W, a, slide, tex
from theme import PALETTE as P, SQUARE

# Slide chrome words per slide language (talk.json "lang"); deck.py calls set_lang() before building any slide.
LABELS = {
    "en": {"outline": "Outline", "thanks": "Thank you", "note": "Note", "tip": "Tip", "insight": "Insight",
           "warning": "Warning", "important": "Important", "caution": "Caution", "question": "Question"},
    "ko": {"outline": "목차", "thanks": "감사합니다", "note": "참고", "tip": "팁", "insight": "핵심",
           "warning": "주의", "important": "중요", "caution": "경고", "question": "질문"},
}
LABEL = dict(LABELS["en"])

# kind: (label, emoji, border, label ink, background), the colours from frame.md (theme.PALETTE)
CALLOUTS = {
    "note": ("Note", "📝", P["primary"], P["primary"], P["tint-primary"]),
    "tip": ("Tip", "💡", P["teal"], P["teal-ink"], P["tint-teal"]),
    "insight": ("Insight", "💡", P["teal"], P["teal-ink"], P["tint-teal"]),
    "warning": ("Warning", "⚠️", P["yellow"], P["yellow-ink"], P["tint-yellow"]),
    "important": ("Important", "❗", P["accent"], P["accent"], P["tint-accent"]),
    "caution": ("Caution", "🔥", P["gold"], P["gold-ink"], P["tint-gold"]),
    "question": ("Question", "❓", P["gold"], P["gold-ink"], P["tint-gold"]),
}


def set_lang(lang):
    """Use the chrome words (outline title, closing line, callout labels) of the slide language, "en" or "ko"."""
    if lang not in LABELS:
        raise SystemExit(f'talk.json: lang must be one of {sorted(LABELS)}, not "{lang}"')
    LABEL.clear()
    LABEL.update(LABELS[lang])
    for kind, (label, emoji, border, ink, tint) in list(CALLOUTS.items()):
        CALLOUTS[kind] = (LABEL[kind], emoji, border, ink, tint)


@dataclass
class Box:
    x: int
    y: int
    w: int
    h: int


@dataclass
class Theme:
    key: str
    box: Box
    box_co: Box
    wide: bool = True
    compact: bool = False
    square: bool = SQUARE

    def content(self, callout):
        return self.box_co if callout else self.box

    def chrome(self, sec, pg):
        pn = f'<div class="pgno">{pg}</div>' if pg else ""
        num = f'<div class="deco-num" data-sec="{sec}"></div>'
        sq = '<div class="sq"></div>' if self.square else ""
        return {
            "plain": pn,
            "echo": num + sq + pn,
            "band": '<div class="band"></div>' + sq + pn,
            "rail": '<div class="rail"></div>' + num + sq + pn,
        }[self.key]


PLAIN = Theme("plain", Box(120, 270, 1680, 690), Box(120, 270, 1680, 500))
ECHO = Theme("echo", Box(120, 270, 1680, 690), Box(120, 270, 1680, 500))
BAND = Theme("band", Box(120, 262, 1680, 698), Box(120, 262, 1680, 498))
RAIL = Theme("rail", Box(660, 90, 1140, 870), Box(660, 90, 1140, 680), wide=False, compact=True)
THEMES = [PLAIN, ECHO, BAND, RAIL]


def _title(text, t=0.1):
    return f'<h2 class="t" {a("rise", t, 0.7)}>{text}</h2>'


def _callout(spec):
    if not spec:
        return ""
    kind, text, t = spec
    label, emoji, border, ink, tint = CALLOUTS[kind]
    return (
        f'<div class="co co-{kind}" style="--co-b:{border};--co-i:{ink};--co-t:{tint}" {a("rise", t, 0.6)}>'
        f'<div class="co-l"><span class="co-e">{emoji}</span>{label}</div>'
        f'<div class="co-x">{text}</div></div>'
    )


def _cls(th, callout):
    return f"clean th-{th.key}" + (" has-co" if callout else "")


def _emit(sid, title, inner, holds, cite, callout, th, sec, pg):
    body = th.chrome(sec, pg) + _title(title) + inner + _callout(callout)
    return slide(sid, title, body=body, holds=holds, cite=cite, cls=_cls(th, callout))


def opener(sid, num, title, event="", who="", affil="", art="", square=None):
    """Section opener (num="01", title only) or title card (num="", with event, name, affiliation).
    title="" makes a title card without a talk title: the event line alone sits on the golden line (.no-title).
    art: optional decorative HTML placed on the card (title_card and closing_card put the mascot and the logo here).
    square: the accent-outlined square top right, None for frame.md's setting. The closing card drops it, as its logo
    card has an accent border."""
    square = SQUARE if square is None else square
    num_html = f'<div class="op-num" {a("fade", 0.1, 0.9)}>{num}</div>' if num else ""
    title_html = f'<div class="op-title" {a("rise", 0.6, 0.8)}>{title}</div>' if title else ""
    event_html = f'<div class="op-event" {a("fade", 1.0, 0.6)}>{event}</div>' if event else ""
    who_html = f'<div class="op-who" {a("fade", 1.2, 0.6)}><b>{who}</b><span>{affil}</span></div>' if who else ""
    sq_html = f'<div class="op-sq" {a("pop", 1.3, 0.5)}></div>' if square else ""
    body = f"""{num_html}
<div class="op-head">{title_html}
{event_html}</div>
{who_html}
{sq_html}{art}"""
    cls = "clean opener" + ("" if num else " no-num") + ("" if title else " no-title")
    label = title.replace("\n", " ") or event or sid
    return slide(sid, label, body=body, holds=[1.9], cls=cls)


# ------------------------------------------------------------------ brand chrome: title card, closing card, logo
# Optional files in composition/assets/, found by name when this module loads (./talk new copies them from the kit's
# brand/ folder). A missing file leaves its place out.
#   logo.svg | logo.png | logo.webp   (first found) small logo bottom left on every slide but the closing card,
#                                     big logo on the closing card
#   mascot.png | mascot.webp          art at the bottom right of the title card
#   mascot-closing.png | .webp        art at the bottom right of the closing card
ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "composition", "assets")


def _asset(stem, exts):
    """"assets/<stem>.<ext>" of the first file found, or ""."""
    return next((f"assets/{stem}.{e}" for e in exts if os.path.isfile(os.path.join(ASSETS, f"{stem}.{e}"))), "")


def image_size(path):
    """(width, height) of an SVG (its viewBox, else its width and height), PNG or WebP file. No Pillow needed."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        kind = data[12:16]
        if kind == b"VP8X":
            return 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
        if kind == b"VP8L":
            b = int.from_bytes(data[21:25], "little")
            return 1 + (b & 0x3FFF), 1 + ((b >> 14) & 0x3FFF)
        if kind == b"VP8 ":
            w, h = struct.unpack("<HH", data[26:30])
            return w & 0x3FFF, h & 0x3FFF
    tag = re.search(rb"<svg\b[^>]*>", data)
    if tag:
        vb = re.search(rb'viewBox\s*=\s*["\']([^"\']+)["\']', tag.group(0))
        if vb:
            nums = [float(v) for v in re.split(rb"[\s,]+", vb.group(1).strip())]
            if len(nums) == 4 and nums[2] > 0 and nums[3] > 0:
                return nums[2], nums[3]
        wh = [re.search(rb'(?<![\w-])%s\s*=\s*["\']([\d.]+)' % k, tag.group(0)) for k in (b"width", b"height")]
        if all(wh):
            return float(wh[0].group(1)), float(wh[1].group(1))
    raise SystemExit(f"{os.path.relpath(path)}: cannot read its size (an SVG needs a viewBox, or use PNG or WebP)")


def _fit(path, area, max_w, max_h):
    """(width, height) in whole px for an image of the given area at its own aspect ratio, shrunk to fit max_w x max_h.
    The same area gives wide and tall logos about the same visual weight."""
    w, h = image_size(os.path.join(ASSETS, os.path.basename(path)))
    s = min((area / (w * h)) ** 0.5, max_w / w, max_h / h)
    return round(w * s), round(h * s)


LOGO_FILE = _asset("logo", ("svg", "png", "webp"))
MASCOT_FILE = _asset("mascot", ("png", "webp"))
MASCOT_CLOSING_FILE = _asset("mascot-closing", ("png", "webp"))
ART_H, ART_MAX_W = 470, 600  # mascot art: 470 px tall at the bottom right, narrower than 600 px


def _art(path):
    """The mascot <img>: 470 px tall (CSS .op-art), or 600 px wide when that would be wider."""
    w, h = image_size(os.path.join(ASSETS, os.path.basename(path)))
    size = f' style="width:{ART_MAX_W}px;height:auto"' if ART_H * w / h > ART_MAX_W else ""
    return f'<img class="op-art" src="{path}" alt=""{size} {a("pop", 1.3, 0.5)}/>'


def title_card(sid, title, event, who, affil, square=None, mascot=True):
    """Title card in the primary colour. The mascot (assets/mascot.*) sits large at the bottom right when the file
    exists and mascot is true (talk.json "mascot"). title may be "" (event line, names and affiliation only)."""
    art = _art(MASCOT_FILE) if mascot and MASCOT_FILE else ""
    return opener(sid, "", title, event, who, affil, square=square, art=art)


def closing_card(sid="thanks", mascot=True, text=None):
    """The closing line, by default the slide language's word (LABEL["thanks"]). With a logo file the logo sits large
    on a white card with an accent border above the line, the pair centred on the slide. Without one the line is
    alone at the centre. assets/mascot-closing.* sits at the bottom right when it exists and mascot is true.
    No names, small logo or square (house rule). The CSS addresses the card as #sc-thanks: keep sid "thanks"."""
    art = f'<div class="op-logo" {a("pop", 0.3, 0.6)}><i></i></div>' if LOGO_FILE else ""
    if mascot and MASCOT_CLOSING_FILE:
        art += _art(MASCOT_CLOSING_FILE)
    s = opener(sid, "", text or LABEL["thanks"], square=False, art=art)
    s.cls += "" if LOGO_FILE else " no-logo"
    return s


def add_logo(slides, skip=("thanks",)):
    """The small logo bottom left on every slide but the closing card, on a white chip on the openers. Nothing without
    a logo file. A CSS background, not <img>: one image repeated in every scene trips hyperframes' duplicate-media
    check."""
    if not LOGO_FILE:
        return
    for s in slides:
        if s.id in skip:
            continue
        chip = " on-primary" if "opener" in s.cls else ""
        s.body += f'<div class="deck-logo{chip}"><i></i></div>'


add_lab_logo = add_logo  # the older name


def _brand_css():
    """CSS for the logo found in composition/assets/, boxes sized from its own aspect ratio."""
    if not LOGO_FILE:
        return ""
    sw, sh = _fit(LOGO_FILE, 207 * 42, 300, 64)     # small logo: the area of 207 x 42 px, at most 300 x 64
    bw, bh = _fit(LOGO_FILE, 738 * 150, 1100, 240)  # closing card logo: the area of 738 x 150 px, at most 1100 x 240
    cw, ch = bw + 2 * 72 + 2 * 6, bh + 2 * 44 + 2 * 6  # padding 44 px 72 px, border 6 px
    # card, 56 px gap and the closing line's ink (104 px tall, 18 px below its box top) form one block centred on 540 px
    top = round(540 - (ch + 56 + 104) / 2)
    return f"""
/* logo: {LOGO_FILE}. The name and affiliation on the title card sit above the small logo. */
.opener.no-num .op-who {{ bottom: 150px; }}
#sc-thanks .op-logo {{ position: absolute; left: {(W - cw) / 2:g}px; top: {top}px; box-sizing: border-box; width: {cw}px; height: {ch}px;
  padding: 44px 72px; background: var(--paper); border: 6px solid var(--accent); box-shadow: 0 10px 40px rgba(0, 0, 0, 0.18); line-height: 0; }}
#sc-thanks .op-logo i {{ display: block; width: {bw}px; height: {bh}px; background: url("{LOGO_FILE}") no-repeat center / contain; }}
#sc-thanks .op-head {{ top: {top + ch + 56 - 18}px; }}
/* small logo bottom left on every slide; on the openers it sits on a white chip (a logo assumes a light background) */
.deck-logo {{ position: absolute; left: 120px; bottom: 38px; line-height: 0; }}
.deck-logo i {{ display: block; width: {sw}px; height: {sh}px; background: url("{LOGO_FILE}") no-repeat left center / contain; }}
.deck-logo.on-primary {{ left: 104px; bottom: 26px; padding: 12px 16px; border-radius: 10px; background: var(--paper); }}
"""


def figure(sid, title, svg, holds, cite, callout=None, th=PLAIN, sec="01", pg=""):
    b = th.content(callout)
    s = svg(b.w, b.h) if callable(svg) else svg
    inner = f'<div class="fig" style="left:{b.x}px;top:{b.y}px;width:{b.w}px;height:{b.h}px">{s}</div>'
    return _emit(sid, title, inner, holds, cite, callout, th, sec, pg)


def statement(sid, title, items, holds, cite, callout=None, th=PLAIN, sec="01", pg=""):
    b = th.content(callout)
    n = len(items)
    gap = 60
    cw = (b.w - gap * (n - 1)) // n
    ns = min(130 if callout else 150, int(cw / 2.5))
    top = b.y + max(0, (b.h - (ns + 28 + 42)) // 2)
    inner = "".join(
        f'<div class="st-c" style="left:{b.x + i * (cw + gap)}px;top:{top}px;width:{cw}px">'
        f'<div class="st-n" style="font-size:{ns}px" {a("pop", t, 0.6)}>{num}</div>'
        f'<div class="st-l" {a("fade", round(t + 0.3, 2), 0.5)}>{lab}</div></div>'
        for i, (num, lab, t) in enumerate(items)
    )
    return _emit(sid, title, inner, holds, cite, callout, th, sec, pg)


def compare(sid, title, cols, holds, cite, callout=None, th=PLAIN, sec="01", pg=""):
    b = th.content(callout)
    n = len(cols)
    gap = 40 if th.compact else 60
    cw = (b.w - gap * (n - 1)) // n
    ph = min(300, int(b.h * 0.46))
    pw = min(cw, int(ph * 520 / 300))
    ph = int(pw * 300 / 520)
    ns, ss = (40, 32) if th.compact else (44, 36)
    est = ph + 26 + int(ns * 1.2) + 10 + int(ss * 1.3) * (2 if th.compact else 1)
    top = b.y + max(0, (b.h - est) // 2)
    inner = "".join(
        f'<div class="cp-c" style="left:{b.x + i * (cw + gap)}px;top:{top}px;width:{cw}px" {a("rise", t, 0.6)}>'
        f'<div class="cp-p" style="width:{pw}px">{svg}</div>'
        f'<div class="cp-name" style="font-size:{ns}px">{name}</div>'
        f'<div class="cp-say" style="font-size:{ss}px">{say}</div></div>'
        for i, (svg, name, say, t) in enumerate(cols)
    )
    return _emit(sid, title, inner, holds, cite, callout, th, sec, pg)


def equation(sid, title, parts, holds, cite, callout=None, th=PLAIN, sec="01", pg=""):
    """parts: [(heading, gloss, sketch_fn(w, h), tex_key, tex_src, t)]."""
    b = th.content(callout)
    n = len(parts)
    inner = ""
    if th.wide:
        gap = 80
        cw = (b.w - gap * (n - 1)) // n if n > 1 else 1200
        sh = max(160, min(300, b.h - 270))
        for i, (head, gloss, sk, key, src, t) in enumerate(parts):
            left = b.x + i * (cw + gap) if n > 1 else b.x + (b.w - cw) // 2
            inner += (
                f'<div class="eq-c" style="left:{left}px;top:{b.y}px;width:{cw}px">'
                f'<div class="eq-h" {a("rise", t, 0.6)}>{head}</div>'
                f'<div class="eq-g" {a("fade", round(t + 0.2, 2), 0.5)}>{gloss}</div>'
                f'<div class="eq-s">{sk(cw, sh)}</div>'
                f'<div class="math" {a("rise", round(t + 1.2, 2), 0.6)}>{tex(key, src)}</div></div>'
            )
    else:
        gap = 40
        rh = (b.h - gap * (n - 1)) // n
        tw = int(b.w * 0.54)
        sw = b.w - tw - 80
        for i, (head, gloss, sk, key, src, t) in enumerate(parts):
            top = b.y + i * (rh + gap)
            inner += (
                f'<div class="eq-r" style="left:{b.x}px;top:{top}px;width:{b.w}px;height:{rh}px">'
                f'<div class="eq-t" style="width:{tw}px">'
                f'<div class="eq-h" {a("rise", t, 0.6)}>{head}</div>'
                f'<div class="eq-g" {a("fade", round(t + 0.2, 2), 0.5)}>{gloss}</div>'
                f'<div class="math" {a("rise", round(t + 1.2, 2), 0.6)}>{tex(key, src)}</div></div>'
                f'<div class="eq-s" style="left:{tw + 80}px;width:{sw}px">{sk(sw, rh - 20)}</div></div>'
            )
    return _emit(sid, title, inner, holds, cite, callout, th, sec, pg)


CSS = r"""
@font-face { font-family: "EB Garamond"; src: url("fonts/EBGaramond-700.woff2") format("woff2"); font-weight: 700; }
/* colours: the custom properties engine.py BASE_CSS makes from frame.md (--primary, --accent, --paper, --paper-rgb ...) */
.clean .body { left: 0; right: 0; top: 0; bottom: 0; }
.clean .sc-in { background: var(--paper); color: var(--ink); font-family: "Lexend", "Pretendard", sans-serif; }
.clean .sc-in > .pgno { display: none; }
.clean .t { position: absolute; left: 120px; right: 120px; top: 92px; margin: 0; font-size: 68px; line-height: 1.15; font-weight: 600; letter-spacing: -0.01em; color: var(--ink); }
.clean footer.cite { left: 120px; right: 360px; bottom: 48px; font-size: 20px; color: var(--muted); }
.clean .body .pgno { display: block; position: absolute; left: auto; right: 120px; bottom: 48px; font-size: 20px; color: var(--muted); }
.clean .fig, .clean .st-c, .clean .cp-c, .clean .eq-c, .clean .eq-r { position: absolute; }
.clean .fig svg { display: block; }
.clean svg text { font-family: "Lexend", "Pretendard", sans-serif; }
.clean .lb { font-size: 32px; font-weight: 500; fill: var(--ink); }
.clean .lb.mu { fill: var(--muted); font-weight: 400; }
.clean .c { text-anchor: middle; }
.clean .e { text-anchor: end; }
.clean .vn { font-size: 52px; font-weight: 700; }
.clean .dr { stroke-dasharray: 1; }
.clean .st-n { font-weight: 700; letter-spacing: -0.03em; line-height: 1; color: var(--primary); white-space: nowrap; }
.clean .st-l { font-size: 32px; color: var(--muted); margin-top: 28px; }
.clean .cp-p svg { display: block; width: 100%; height: auto; }
.clean .cp-name { font-weight: 600; margin-top: 26px; line-height: 1.2; }
.clean .cp-say { margin-top: 10px; color: var(--ink); line-height: 1.3; }
.clean .eq-h { font-size: 48px; font-weight: 600; color: var(--primary); }
.clean .eq-g { font-size: 32px; color: var(--muted); margin-top: 10px; }
.clean .eq-s { margin-top: 20px; }
.clean .eq-s svg { display: block; }
.clean .math { margin-top: 26px; height: 110px; display: flex; align-items: center; }
.clean .math svg { width: auto; height: auto; }
.clean .eq-r .eq-t { position: absolute; left: 0; top: 0; }
.clean .eq-r .eq-s { position: absolute; top: 10px; margin-top: 0; }
.clean .eq-r .eq-h { font-size: 44px; }
.clean .eq-r .eq-g { font-size: 30px; }

/* callout: tinted box, accent left border, emoji and bold label */
.clean .co { position: absolute; left: 120px; right: 120px; top: 790px; min-height: 130px; box-sizing: border-box;
  padding: 22px 36px 24px; border-left: 8px solid var(--co-b); border-radius: 10px; background: var(--co-t); }
.clean .co-l { font-size: 30px; font-weight: 700; color: var(--co-i); display: flex; align-items: center; }
.clean .co-e { font-family: emoji; margin-right: 14px; font-weight: 400; }
.clean .co-x { font-size: 38px; font-weight: 500; line-height: 1.3; color: var(--ink); margin-top: 6px; }

/* shared chrome */
.clean .sq { position: absolute; width: 44px; height: 44px; box-sizing: border-box; border: 5px solid var(--accent); }
.clean .deco-num { position: absolute; font-family: "EB Garamond", serif; font-weight: 700; font-size: 300px; line-height: 1; pointer-events: none; }
.clean .deco-num::before { content: attr(data-sec); }

/* echo: the opener, small. A ghost section numeral behind the title, an accent-outlined square */
.th-echo .deco-num { left: 96px; top: 14px; font-size: 230px; color: rgba(var(--primary-rgb), 0.07); }
.th-echo .t { right: 240px; }
.th-echo .sq { left: 1756px; top: 106px; }

/* band: header band in the primary colour, white title */
.th-band .band { position: absolute; left: 0; top: 0; width: 1920px; height: 200px; background: var(--primary); }
.th-band .t { top: 66px; right: 240px; font-size: 54px; line-height: 1.12; color: var(--paper); }
.th-band .sq { left: 1756px; top: 78px; }

/* rail: left rail in the primary colour holding the numeral and the title */
.th-rail .rail { position: absolute; left: 0; top: 0; width: 560px; height: 1080px; background: var(--primary); }
.th-rail .deco-num { left: 56px; top: 0; color: rgba(var(--paper-rgb), 0.13); }
.th-rail .t { left: 70px; right: auto; width: 420px; top: 196px; font-size: 54px; line-height: 1.12; color: var(--paper); }
.th-rail .sq { left: 456px; top: 60px; }
.th-rail .body .pgno { left: 70px; right: auto; color: rgba(var(--paper-rgb), 0.85); }
.th-rail footer.cite { left: 660px; right: 240px; }
.th-rail .co { left: 660px; top: 800px; }

/* references (backup): small text is allowed here, marked as citation */
.clean .refs.cite { position: absolute; top: 250px; bottom: 96px; left: 120px; right: 120px; columns: 2; column-gap: 64px; font-size: 21px; line-height: 1.38; color: var(--ink); }
.clean .refs.cite div { break-inside: avoid; margin-bottom: 7px; }

/* opener */
.opener .sc-in { background: var(--primary); color: var(--paper); }
.opener .pgno { display: none; }
.opener .op-num { position: absolute; left: 108px; top: 130px; font-family: "EB Garamond", serif; font-weight: 700; font-size: 470px; line-height: 1; color: rgba(var(--paper-rgb), 0.13); }
.opener .op-head { position: absolute; left: 116px; top: 520px; width: 1560px; }
/* title card: the title group (two title lines + event line) is centred on the upper golden line, 38.2 % of 1080 px */
.opener.no-num .op-head { top: 251px; }
.opener .op-title { font-size: 108px; line-height: 1.08; font-weight: 700; letter-spacing: -0.02em; white-space: pre-line; }
.opener .op-event { margin: 34px 0 0 4px; font-size: 40px; font-weight: 500; font-style: italic; line-height: 1.2; color: var(--teal); }
.opener .op-who { position: absolute; left: 120px; bottom: 96px; line-height: 1.3; color: rgba(var(--paper-rgb), 0.9); }
.opener .op-who b { display: block; font-size: 40px; font-weight: 600; color: var(--paper); }
.opener .op-who span { display: block; font-size: 30px; font-weight: 400; margin-top: 8px; }
.opener .op-sq { position: absolute; left: 1737px; top: 105px; width: 63px; height: 63px; box-sizing: border-box; border: 6px solid var(--accent); background: transparent; }
/* title card without a talk title: the event line alone, centred on the golden line (412.6 px) */
.opener.no-title .op-head { top: 389px; }
.opener.no-title .op-event { margin-top: 0; }

/* brand chrome (title_card, closing_card, add_logo). _brand_css() adds the logo rules, sized from the logo file. */
/* mascot art, 470 px tall at the bottom right, white sticker outline */
.opener .op-art { position: absolute; right: 110px; bottom: 60px; height: 470px; width: auto;
  filter: drop-shadow(3px 0 0 var(--paper)) drop-shadow(-3px 0 0 var(--paper)) drop-shadow(0 3px 0 var(--paper)) drop-shadow(0 -3px 0 var(--paper)); }
/* closing line centred across the slide: under the logo card when there is a logo (_brand_css), alone at the centre
   when there is none (.no-logo) */
#sc-thanks .op-head { left: 120px; width: 1680px; text-align: center; }
#sc-thanks.no-logo .op-head { top: 0; height: 1080px; display: flex; flex-direction: column; justify-content: center; }

/* figure helpers (build/figs.py): absolutely placed HTML and formulas inside a figure box */
.clean sub { font-size: max(30px, 0.72em); line-height: 0; }
.clean .t sub { font-size: 0.62em; }
.clean .t .by { font-size: 44px; font-weight: 400; letter-spacing: 0; color: var(--muted); white-space: nowrap; }
.clean .fig .at { position: absolute; }
.clean .fig .math.at { margin: 0; height: auto; display: flex; align-items: center; justify-content: center; }
.clean .lb2 { font-size: 32px; font-weight: 500; line-height: 1.25; color: var(--ink); }
.clean .lb2.mu { color: var(--muted); font-weight: 400; }
.clean .lb2.bl { color: var(--primary); }
.clean .lb2.rd { color: var(--accent); }
.clean .hd { font-size: 40px; font-weight: 600; line-height: 1.2; color: var(--ink); }
.clean .hd.bl { color: var(--primary); }
.clean .hd.rd { color: var(--accent); }
/* statement items sit centred in their columns so a short last column leaves no dead space on the right */
.clean .st-c { text-align: center; }
.clean .fig .st-n { font-weight: 700; letter-spacing: -0.03em; line-height: 1; white-space: nowrap; }
.clean .fig .st-l { font-size: 32px; color: var(--muted); margin-top: 24px; line-height: 1.25; }
/* live media: a <video class="live"> or <iframe class="live"> over a still <img class="live-poster">.
   build/standalone.js plays them in the audience window only. A video sits in a .cam box with a round play button
   (.live-ctl): the button plays it, a click on the playing video pauses it, and .cam.playing hides the button. */
.clean .live-poster, .clean .live { position: absolute; left: 0; top: 0; width: 100%; height: 100%; border: 0; }
.clean video.live { object-fit: contain; }
.clean img.live-poster { object-fit: contain; }
.clean .cam { cursor: pointer; }
.clean .live-ctl { position: absolute; left: 50%; top: 50%; width: 132px; height: 132px; margin: -66px 0 0 -66px; padding: 0;
  border: 0; border-radius: 50%; background: rgba(var(--ink-rgb), 0.6); cursor: pointer; }
.clean .live-ctl::before { content: ""; position: absolute; left: 50px; top: 36px; border-style: solid;
  border-width: 30px 0 30px 48px; border-color: transparent transparent transparent var(--paper); }
.clean .cam.playing .live-ctl { display: none; }
""" + _brand_css()
