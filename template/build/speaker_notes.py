"""Speaker notes source: notes.md at the deck root.

One section per slide: a line "## <sceneId>", then the note text up to the next such line. Text before the first
section is a header for people and is ignored. The text keeps its line breaks. "{name}" in the script is a number
slot that deck.py fills from note_values() in build/deck.py at every build; an unknown name stops the build. Prep
notes below "---" are never filled, so TeX braces are fine there.
A section is the script, then optionally a line "---" and prep notes (warnings, refs, likely questions). Only the
script reaches the speaker window. In the script every "▶" is a cue: a bare "▶" anywhere in the text, or
"▶ click: <what appears>" / "▶ next slide" whose label runs to the end of the line. Each click inside the slide has
one cue, and one more cue ends the script to mark the move to the next slide; cue_problems() checks them.
deck.py reads the file at build time. edit_server.py rewrites one section when the speaker window saves.
"""
from __future__ import annotations

import os
import re

DECK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.path.join(DECK, "notes.md")
HEAD = re.compile(r"^## +(\S+)[ \t]*$", re.M)
SLOT = re.compile(r"\{([A-Za-z_][A-Za-z0-9_]*)\}")
PREP = re.compile(r"^---[ \t]*$", re.M)
CUE = "▶"


def read(path: str = PATH) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


def _sections(text: str):
    """(sceneId, start of body, end of body) for every section, in file order."""
    heads = list(HEAD.finditer(text))
    return [(m.group(1), m.end(), heads[k + 1].start() if k + 1 < len(heads) else len(text))
            for k, m in enumerate(heads)]


def parse(text: str) -> dict[str, str]:
    """{sceneId: note template}. A section that appears twice is an error."""
    out: dict[str, str] = {}
    for sid, a, b in _sections(text):
        if sid in out:
            raise ValueError(f"notes.md: section '{sid}' appears twice")
        out[sid] = text[a:b].strip()
    return out


def slots(template: str) -> list[str]:
    return [m.group(1) for m in SLOT.finditer(template)]


def problems(template: str, names) -> list[str]:
    """What keeps a note template from being saved: a line that would open a new section, an unknown {name} in the
    script (render() fills only the script, so braces in the prep notes are left alone)."""
    out = []
    if HEAD.search(template):
        out.append('a line starts with "## ", which would open a new section')
    unknown = sorted(set(slots(script(template))) - set(names))
    if unknown:
        out.append("unknown number name: " + ", ".join("{" + n + "}" for n in unknown))
    return out


def script(template: str) -> str:
    """The part of a note template above the first "---" line: what the speaker window shows."""
    m = PREP.search(template)
    return (template[:m.start()] if m else template).strip()


def cues(script_text: str) -> list[tuple[str, int]]:
    """(kind, end) for every cue in a script: kind "click" ("▶ click: ..."), "next" ("▶ next slide") or "bare" (a
    lone "▶"), end the offset after the cue. A labelled cue runs to the end of its line. standalone.js setNotes()
    splits the text the same way."""
    out, i = [], 0
    while (j := script_text.find(CUE, i)) >= 0:
        eol = script_text.find("\n", j)
        eol = len(script_text) if eol < 0 else eol
        rest = script_text[j + 1:eol].strip()
        kind = "click" if rest.startswith("click:") else "next" if rest == "next slide" else "bare"
        i = j + 1 if kind == "bare" else eol
        out.append((kind, i))
    return out


def cue_problems(template: str, clicks: int, last: bool) -> list[str]:
    """Cues that do not match the slide: one cue per click inside the slide, then one cue that ends the script for the
    move to the next slide (none on the last slide)."""
    text = script(template)
    cs = cues(text)
    want = clicks + (0 if last else 1)
    out = []
    if len(cs) != want:
        need = f"{clicks} click(s)" + ("" if last else " + 1 for the next slide")
        out.append(f'{len(cs)} "{CUE}" cue(s), but the slide needs {want}: {need}')
    nexts = [k for k, (kind, _) in enumerate(cs) if kind == "next"]
    if last and nexts:
        out.append(f'the last slide has no "{CUE} next slide"')
    if not last and cs:
        kind, end = cs[-1]
        if text[end:].strip():
            out.append(f'the last "{CUE}" moves to the next slide, so it must end the note')
        if kind == "click":
            out.append(f'the last cue moves to the next slide: write "{CUE}" or "{CUE} next slide", not "{CUE} click:"')
        if any(k != len(cs) - 1 for k in nexts):
            out.append(f'"{CUE} next slide" can only be the last cue')
    return out


def render(template: str, values: dict[str, str]) -> str:
    return SLOT.sub(lambda m: values[m.group(1)], script(template))


def replace(text: str, sid: str, template: str) -> str:
    """text with the body of section sid set to template. Everything else stays byte for byte."""
    for s, a, b in _sections(text):
        if s == sid:
            tail = "\n\n" if b < len(text) else "\n"
            return text[:a] + "\n\n" + template.strip() + tail + text[b:]
    raise KeyError(sid)
