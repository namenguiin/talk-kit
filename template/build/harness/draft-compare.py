#!/usr/bin/env python3
"""Comparison sheets for deck drafts (시안 비교 그림), from hold-shots.mjs screenshots.

usage: python3 draft-compare.py spec.json

spec.json
{
  "shots": "<dir with one subdir per variant, files <NN>-<sceneId>-h<k>.png from hold-shots.mjs>",
  "out": "<output dir>",
  "columns": [["현재", "base"], ["시안 A", "A"], ["시안 B", "B"]],
  "rows": [["장치 소개", {"base": "setup", "A": "setup", "B": "setup2"}],
           ["결과 2", {"base": "result2", "A": "뺌", "B": null}]],
  "strips": {"base": ["setup", "result2"], "A": ["setup"], "B": ["setup2"]},
  "strip_titles": {"A": "시안 A: 클릭 순서"}
}

A row cell is a sceneId with screenshots in that variant (its last hold is shown), null (a grey "없음" cell) or
any other text (a grey cell with that text, e.g. "뺌", "위 장에 합침"). Rows are roles in the story, not screen
numbers, so drafts with different slide counts still line up. strip_titles is optional.
Writes compare-final.png (columns x rows, last frames) and steps-<variant>.png (each scene's holds, left to right).
"""
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

# Korean labels: the deck's own Pretendard (same on every machine), weight by variation; Apple SD Gothic Neo as fallback
FONT = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
                    "composition", "fonts", "PretendardVariable.woff2")
FALLBACK = "/System/Library/Fonts/AppleSDGothicNeo.ttc"   # face 6 is bold, 0 regular
INK, GREY, BLUE, EDGE = (19, 21, 22), (120, 120, 120), (33, 85, 164), (200, 200, 200)
PAT = re.compile(r"^(\d+)-(.+)-h(\d+)\.png$")


def font(size, bold=True):
    try:
        f = ImageFont.truetype(FONT, size)
        f.set_variation_by_axes([700 if bold else 400])
        return f
    except OSError:
        pass
    try:
        return ImageFont.truetype(FALLBACK, size, index=6 if bold else 0)
    except OSError:
        return ImageFont.load_default()


F_COL, F_ROW, F_CELL = font(40), font(30), font(28, False)


def holds(shots, variant, scene):
    """(paths in hold order, screen number) of one scene in one variant; ([], None) if it has no shots."""
    d = os.path.join(shots, variant)
    found = sorted((int(m.group(3)), m.group(1), f) for f in os.listdir(d)
                   for m in [PAT.match(f)] if m and m.group(2) == scene)
    return [os.path.join(d, f) for _, _, f in found], (found[0][1] if found else None)


def thumb(path, w):
    im = Image.open(path).convert("RGB")
    return im.resize((w, round(w * im.height / im.width)), Image.LANCZOS)


def grey(w, h, text):
    im = Image.new("RGB", (w, h), (245, 245, 245))
    d = ImageDraw.Draw(im)
    d.text(((w - d.textlength(text, font=F_CELL)) / 2, h / 2 - 16), text, fill=GREY, font=F_CELL)
    return im


def compare(spec, out):
    W, H, LW, TH, G = 720, 405, 230, 70, 16
    cols, rows = spec["columns"], spec["rows"]
    sheet = Image.new("RGB", (LW + len(cols) * (W + G) + G, TH + len(rows) * (H + G) + G), "white")
    d = ImageDraw.Draw(sheet)
    for c, (name, _) in enumerate(cols):
        d.text((LW + G + c * (W + G), 14), name, fill=INK, font=F_COL)
    for r, (rname, cells) in enumerate(rows):
        y = TH + r * (H + G)
        d.text((16, y + H / 2 - 20), rname, fill=INK, font=F_ROW)
        for c, (_, v) in enumerate(cols):
            x, cell = LW + G + c * (W + G), cells.get(v)
            files = holds(spec["shots"], v, cell)[0] if cell else []
            im = thumb(files[-1], W) if files else grey(W, H, cell or "없음")
            sheet.paste(im, (x, y))
            d.rectangle([x, y, x + W - 1, y + H - 1], outline=EDGE)
    sheet.save(os.path.join(out, "compare-final.png"))


def strip(spec, v, scenes, title, path):
    TW, TH, G, LW = 480, 270, 12, 200
    per = [holds(spec["shots"], v, s) for s in scenes]
    ncol = max([len(files) for files, _ in per] + [1])
    sheet = Image.new("RGB", (LW + ncol * (TW + G) + G, 80 + len(scenes) * (TH + G) + G), "white")
    d = ImageDraw.Draw(sheet)
    d.text((16, 16), title, fill=INK, font=F_COL)
    for r, (s, (files, page)) in enumerate(zip(scenes, per)):
        y = 80 + r * (TH + G)
        d.text((16, y + TH / 2 - 34), f"{int(page)}쪽" if page else "", fill=INK, font=F_ROW)
        d.text((16, y + TH / 2 + 4), s, fill=GREY, font=F_CELL)
        for k, f in enumerate(files):
            x = LW + G + k * (TW + G)
            sheet.paste(thumb(f, TW), (x, y))
            d.rectangle([x, y, x + TW - 1, y + TH - 1], outline=EDGE)
            d.text((x + 8, y + 6), "진입" if k == 0 else f"클릭 {k}", fill=BLUE, font=F_CELL)
    sheet.save(path)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    out = spec["out"]
    os.makedirs(out, exist_ok=True)
    compare(spec, out)
    names = {v: n for n, v in spec["columns"]}
    titles = spec.get("strip_titles", {})
    for v, scenes in spec.get("strips", {}).items():
        strip(spec, v, scenes, titles.get(v, f"{names.get(v, v)}: 클릭 순서 (왼쪽부터)"),
              os.path.join(out, f"steps-{v}.png"))
    print("\n".join(sorted(f for f in os.listdir(out) if f.endswith(".png"))))


if __name__ == "__main__":
    main()
