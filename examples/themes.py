#!/usr/bin/env python3
"""Make examples/themes.png: the title card, an equation slide and a numbers slide of the template's sample deck in
every colour preset of template/build/themes.json. Run it from the kit root after changing a preset (MAINTAINING.md):

  python3 examples/themes.py

It needs ./talk setup (node tools, Chrome) and Pillow. The decks are built in a temporary folder with a fixed example
presenter and without the kit's brand/ logo or mascot, so the picture does not depend on who runs it.
"""
import glob
import json
import os
import subprocess
import sys
import tempfile

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(KIT, "examples", "themes.png")
SLIDES = ("slide-01.png", "slide-06.png", "slide-08.png")  # title card, equation + insight, numbers + question
PRESENTER = {"name": "Alex Kim", "name_ko": "", "affiliation": "Department of Physics, Example University",
             "affiliation_ko": ""}
TW, TH, GAP, PADX, PADY, LABEL_H, ROW_GAP = 560, 315, 16, 32, 28, 46, 26

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    sys.exit("Pillow가 없다. ./talk setup 뒤 .venv/bin/python examples/themes.py 로 돌린다.")


def run(cmd, cwd):
    r = subprocess.run(cmd, cwd=cwd, text=True, capture_output=True)
    if r.returncode != 0:
        sys.exit(f"{' '.join(cmd)} (in {cwd}) failed:\n{(r.stdout + r.stderr)[-3000:]}")
    return r.stdout


def deck(tmp, name):
    """Build and check the sample deck in preset `name`; return the folder."""
    folder = os.path.join(tmp, name)
    run([os.path.join(KIT, "talk"), "new", "lab", "2026-01-12", "--topic", f"Preset: {name}", "--dir", tmp,
         "--name", name], KIT)
    for f in glob.glob(os.path.join(folder, "composition", "assets", "*")):
        if os.path.basename(f).split(".")[0] in ("logo", "mascot", "mascot-closing"):
            os.remove(f)
    talk_json = os.path.join(folder, "talk.json")
    with open(talk_json, encoding="utf-8") as f:
        talk = json.load(f)
    talk["presenter"] = PRESENTER
    with open(talk_json, "w", encoding="utf-8") as f:
        json.dump(talk, f, ensure_ascii=False, indent=2)
        f.write("\n")
    py = os.path.join(folder, "build", "py")
    run([py, "build/theme.py", "preset", name], folder)
    run([py, "build/theme.py", "set", "square=on"], folder)
    run(["bash", "build.sh"], folder)
    last = run(["bash", "check.sh"], folder).strip().splitlines()[-1]
    if "HARNESS: PASS" not in last:
        sys.exit(f"{name}: {last}")
    print(f"{name}: {last}", flush=True)
    return folder


def main():
    sys.path.insert(0, os.path.join(KIT, "template", "build"))
    import theme  # noqa: E402  the kit's preset table
    presets = theme.presets()
    font_path = os.path.join(KIT, "template", "composition", "fonts", "Lexend-VariableFont_wght.ttf")
    big, small = ImageFont.truetype(font_path, 26), ImageFont.truetype(font_path, 21)
    w = PADX * 2 + len(SLIDES) * TW + (len(SLIDES) - 1) * GAP
    h = PADY * 2 + len(presets) * (LABEL_H + TH) + (len(presets) - 1) * ROW_GAP
    out = Image.new("RGB", (w, h), (243, 244, 246))
    d = ImageDraw.Draw(out)
    y = PADY
    with tempfile.TemporaryDirectory(prefix="talk-themes-") as tmp:
        for name, spec in presets.items():
            folder = deck(tmp, name)
            c = spec["colors"]
            x = PADX
            for key in ("primary", "accent"):
                d.rounded_rectangle((x, y + 8, x + 26, y + 34), radius=5, fill=c[key])
                x += 34
            d.text((x + 8, y + 6), name, font=big, fill=(19, 21, 22))
            note = f"primary {c['primary']}   accent {c['accent']}" + ("   default" if name == theme.DEFAULT_PRESET else "")
            d.text((x + 8 + d.textlength(name, font=big) + 16, y + 11), note, font=small, fill=(102, 102, 102))
            y += LABEL_H
            for j, fn in enumerate(SLIDES):
                tile = Image.open(os.path.join(folder, "audit", fn)).convert("RGB").resize((TW, TH), getattr(Image, "Resampling", Image).LANCZOS)
                x0 = PADX + j * (TW + GAP)
                out.paste(tile, (x0, y))
                d.rectangle((x0 - 1, y - 1, x0 + TW, y + TH), outline=(214, 216, 220))
            y += TH + ROW_GAP
    out.save(OUT, optimize=True)
    print(f"wrote {os.path.relpath(OUT, KIT)} ({out.size[0]} x {out.size[1]})")


if __name__ == "__main__":
    main()
