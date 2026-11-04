---
version: alpha
name: Clean
description: One idea per slide, big type, almost no small text, one callout for the takeaway. The colors block is the deck's only palette.
square: true
colors:
  primary: "#334155"
  accent: "#E4572E"
  ink: "#131516"
  muted: "#666666"
  line: "#E6E6E6"
  silver: "#94A3B8"
  gold: "#C8962E"
  teal: "#58DDB3"
  yellow: "#F5C946"
  paper: "#FFFFFF"
  tint-primary: "#EBECEE"
  tint-accent: "#FCEEEA"
  tint-teal: "#EEFCF7"
  tint-yellow: "#FEFAEC"
  tint-gold: "#FAF4EA"
  teal-ink: "#1A8261"
  yellow-ink: "#906E08"
  gold-ink: "#8E6A21"
typography:
  title:
    fontFamily: Lexend
    fontSize: 68px
    fontWeight: 600
    lineHeight: 1.15
    letterSpacing: "-0.01em"
  statement:
    fontFamily: Lexend
    fontSize: 40px
    fontWeight: 400
    lineHeight: 1.35
  number:
    fontFamily: Lexend
    fontSize: 170px
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "-0.03em"
  label:
    fontFamily: Lexend
    fontSize: 32px
    fontWeight: 500
    lineHeight: 1.3
  callout-label:
    fontFamily: Lexend
    fontSize: 30px
    fontWeight: 700
    lineHeight: 1.2
  callout-body:
    fontFamily: Lexend
    fontSize: 38px
    fontWeight: 500
    lineHeight: 1.3
  opener-numeral:
    fontFamily: EB Garamond
    fontSize: 470px
    fontWeight: 700
    lineHeight: 1
  opener-title:
    fontFamily: Lexend
    fontSize: 108px
    fontWeight: 700
    lineHeight: 1.08
    letterSpacing: "-0.02em"
rounded:
  none: 0px
  sm: 10px
spacing:
  margin: 120px
  gap: 56px
budget:
  words: 30
  pieces: 10
  title-words: 10
text-exceptions:
  op-event: teal
components:
  slide:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
  opener:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.paper}"
  opener-event:
    backgroundColor: "{colors.primary}"
    textColor: "{colors.teal}"
  emphasis:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.primary}"
  alert:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.accent}"
  secondary:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.muted}"
  callout-note:
    backgroundColor: "{colors.tint-primary}"
    textColor: "{colors.primary}"
  callout-tip:
    backgroundColor: "{colors.tint-teal}"
    textColor: "{colors.teal-ink}"
  callout-insight:
    backgroundColor: "{colors.tint-teal}"
    textColor: "{colors.teal-ink}"
  callout-warning:
    backgroundColor: "{colors.tint-yellow}"
    textColor: "{colors.yellow-ink}"
  callout-important:
    backgroundColor: "{colors.tint-accent}"
    textColor: "{colors.accent}"
  callout-caution:
    backgroundColor: "{colors.tint-gold}"
    textColor: "{colors.gold-ink}"
  callout-question:
    backgroundColor: "{colors.tint-gold}"
    textColor: "{colors.gold-ink}"
  callout-body:
    backgroundColor: "{colors.tint-gold}"
    textColor: "{colors.ink}"
  inactive-shape:
    backgroundColor: "{colors.line}"
  neutral-shape:
    backgroundColor: "{colors.silver}"
  material-shape:
    backgroundColor: "{colors.gold}"
  soft-shape:
    backgroundColor: "{colors.teal}"
  highlight-shape:
    backgroundColor: "{colors.yellow}"
---

## Overview

Clean, intuitive talk slides. Each slide makes one point. The picture carries the explanation. Everything else goes into the speaker notes. Section openers fill the slide with the primary colour behind a ghost serif numeral. The one sentence the audience must keep goes in a callout. Each deck has its own copy of this file and records its own colour roles and decisions under "이 덱의 결정" at the end.

## Colors

The `colors` block above is the deck's only palette. `build/theme.py` reads it at every build. engine.py turns each key into a CSS custom property (`--primary`, `--tint-primary` and so on). clean_themes.py takes the callout colours from it, and figs.py the figure constants. audit.mjs fails any paint outside the block. The default is the `slate` preset of `build/themes.json`, a slate blue-gray and a vermilion that belong to no school. `./talk new` replaces it with the presenter's brand (the kit's `brand/` folder). In a talk folder, `build/py build/theme.py preset navy` takes another preset, `build/py build/theme.py set primary=#0B6E4F accent=#C8553D` sets single colours and recomputes the keys derived from them, and `build/py build/theme.py show` lists every key.

- **Primary:** opener background, the one emphasized number or element on a slide, note callouts, figure curves of the main quantity. In figs.py it is `PRIMARY` (older name `BLUE`), in CSS `--primary` (older name `--blue`). Pick a dark colour: the openers put white text on it.
- **Accent:** the single thing to notice (an alert, a ratio), the square outline, the border of the closing logo card, important callouts. Large text only. In figs.py it is `ACCENT` (older name `RED`), in CSS `--accent` (older name `--red`).
- **Ink:** titles, main text, callout body text, chart axes with their arrowheads, tick labels and axis names.
- **Muted:** secondary diagram labels, the author and year after a work's title, the page number. CSS `--muted` (also `--gray`).
- **Line, Silver:** inactive bars, context items, backgrounds of diagrams. Never text.
- **Gold, Teal, Yellow:** material colours inside diagrams and callout borders (question and caution, tip and insight, warning). Never text, with one exception. The italic event line on the title card is teal (front matter `text-exceptions`, read by audit.mjs). The names say the default hue of each role; a brand may set another colour for the role.
- **Paper:** the slide background, text on primary, the white chip and card under the logo.
- **Derived keys.** `theme.py set` recomputes a derived key when its base key changes, unless the same call sets the derived key too.
  - `tint-primary`, `tint-accent`, `tint-teal`, `tint-yellow`, `tint-gold`: the base mixed 90% toward white, c + 0.9 (255 − c) per channel, rounded to the nearest integer with ties to even. Callout backgrounds only.
  - `teal-ink`, `yellow-ink`, `gold-ink`: the base with its HSL lightness lowered in steps of 0.005 until it reaches 4.5:1 contrast on its tint. Callout labels and dark curve variants only.
- `theme.py set` warns when white text on primary falls below 4.5:1, or when primary or accent on white falls below 3:1.
- The engine keeps older CSS names as aliases: `--blue`, `--red`, `--tint-blue` and `--tint-red` are the primary and accent roles, `--soft` is `--tint-primary` and `--blue2` is `--primary`. The one paint outside the palette is the soft black shadow under the closing card's logo card.
- **Square.** The front matter line `square: true` puts an accent-outlined square on the openers and in the top right corner of every echo slide. `square: false` (or `build/py build/theme.py set square=off`) leaves it out everywhere.
- A deck fixes colour roles for its diagrams (one role keeps one colour on every slide) and lists them under "이 덱의 결정".

## Typography

Lexend for everything. Slide text is English unless talk.json sets "lang": "ko". Then Korean is allowed on every slide. Pretendard (OFL, composition/fonts) draws the Hangul glyphs next to Lexend's Latin ones, and `word-break: keep-all` keeps Korean words whole. Title 68px semibold, one line. Statements 40px. Diagram labels 32px. Chart axis names and tick labels 36px, regular weight. Big numbers 170px bold. Callout label 30px bold with its emoji, callout body 38px. Text below 30px appears in two places only: the page number (20px) and source text marked `class="cite"` (at least 20px, outside the text budget). On openers the event line under the title is 40px italic teal, the names 40px, the affiliation 30px. Lexend has no italic face, so the italic is the browser's slanted Lexend. On English slides Korean appears only inside `lang="ko"` elements (names), never as running text. audit.mjs enforces this from talk.json.

## Layout

Five layouts only.

1. **opener**: primary full bleed, ghost numeral top left, big white title overlapping the numeral's lower part, accent-outlined square top right (front matter `square`). Section openers have no subtitle. The title card (`title_card`) has no numeral. Its title group (the title lines and the teal italic line under them) is centred on the upper golden line, 38.2% of the height. Lab meetings take the meeting and date as the title, "Lab meeting, 9 Nov 2026" (a comma, not a middle dot), and the talk topic as the teal line. Other talks take the talk title, then the event line. Without a title the teal line alone sits on the golden line (`.no-title`). Name and affiliation sit at the bottom left, above the logo when there is one. A mascot file (`composition/assets/mascot.png` or `.webp`) stands large at the bottom right of the title card, 470px tall with a white sticker outline. The closing card (`closing_card`) shows the closing line, "Thank you" by default. With a logo file the logo sits large on a white card with a 6px accent border, and the line sits 56px below it. Card and line form one block centred on the slide. Without a logo the line stands alone at the centre. A closing mascot file (`mascot-closing.png` or `.webp`) stands at the bottom right. The closing card shows no names, no small logo and no square. The outline slide is a statement slide of the section numbers 01–04 and their names (`SECTIONS` in deck.py, shared with the openers).
2. **figure**: title + one animated diagram, chart, video or live viewer filling the body + optional callout.
3. **statement**: title + one to three big numbers, each with a label of at most four words + optional callout.
4. **compare**: title + two or three columns, each a picture plus a name and one short line + optional callout.
5. **equation**: title + one or two equations, each with a two-word heading, a four-word gloss, and a small sketch + optional callout.

Margins 120px. Title top at 92px. Body from 270px to 960px. When a callout is present it sits at the bottom of the body, top at 790px, and the body above it shrinks. The page number sits at the bottom right, 48px from the edge. There is no citation line.

The logo and mascot are optional files in `composition/assets/`, found by name at build time. `./talk new` copies them from the kit's `brand/` folder. A missing file leaves its place out.

- `logo.svg`, `logo.png` or `logo.webp` (the first found): the small logo at the bottom left of every slide but the closing card, on a small white chip on the openers, and the big logo on the closing card. The boxes follow the logo's own aspect ratio (an SVG's viewBox, a PNG's or WebP's pixel size). The small logo gets the area of a 207 × 42px box, at most 300 × 64px. The closing card logo gets the area of 738 × 150px, at most 1100 × 240px.
- `mascot.png` or `mascot.webp`: art at the bottom right of the title card, 470px tall, at most 600px wide.
- `mascot-closing.png` or `mascot-closing.webp`: art at the bottom right of the closing card.
- talk.json `"mascot": false` leaves both mascot files out.

## Components

- Text budget (front matter `budget`, read by audit.mjs): at most 30 visible words and 10 separate pieces of text per slide, a title of at most 10 words on one line. A deck raises it only on the presenter's request and says why under "이 덱의 결정".
- Callouts: note (📝, primary), tip (💡, teal), insight (💡, teal), warning (⚠️, yellow), important (❗, accent), caution (🔥, gold), question (❓, gold). A tinted box with an 8px left border in the callout colour, the emoji and a bold label, one line of body text of at most 15 words. At most one per slide.
- Reveal on click: the picture first, then the number, then the callout.
- Chart axes, tick labels and axis names are ink. Axes end in arrowheads, x to the right and y up. Every y name runs up along its axis, rotated, centred on the plot height, 18px outside the widest tick label (`figs.axes(..., ywide=)`). Every axis carries tick numbers. An x axis whose unit does not say what it is carries a name. A reference line carries its identity. On a two-axis chart each y name and its ticks take the colour of their curve. Curves are labelled directly, without legends.
- A zoom is one continuous camera move, not a cut (`figs.zoom_svg`, engine preset `zoombox`). The drawing sits in a nested SVG whose viewBox moves at a constant zoom rate. A dashed box marks the target first. Text that the zoom pushes past the frame fades out before the move.
- A schematic says so on the slide ("schematic"). A chart redrawn from numbers a paper reports says so ("redrawn from reported values").
- Live media (videos, WebGL iframes) sit over a still poster. They never autoplay and run only in the audience window of the single-file deck (build/standalone.js). A video plays from its round play button.
- No citation or footnote line on any slide. Sources, caveats and provenance go to the speaker notes (notes.md) and README.md.

## Do's and Don'ts

- Do: one idea per slide, big type, the picture explains, details in the notes.
- Do: put the single takeaway, question, or warning in a callout.
- Do: when a slide introduces a named concept, show the name itself large on the slide, not a callout that defines it. The definition goes in the notes.
- Do: let the picture show a difference the speaker would otherwise have to explain. Example: each stage of a measurement chain shows what it hands on, the raw trace, then the cleaned trace, then the fitted number with its unit.
- Do: set formulas in the LaTeX font (MathJax): `math_at` on equation slides, `tex_svgs` + `place_tex` for a big formula or symbols inside a figure.
- Don't: leave the right side of the body empty. A figure spans the body width (120 to 1800px). If filling it would look forced, centre the figure instead. Statement items sit centred in their columns.
- Don't: any small label above a title (no "Part 1", no section tags, no kickers), on any slide including openers.
- Don't: more than one callout on a slide, or a callout longer than one line.
- Don't: bullet lists, paragraphs, cards, underline rules under titles.
- Don't: on English slides (talk.json "lang": "en"), Korean text outside `lang="ko"` names.
- Don't: footnotes or citation lines.
- Don't: text in silver, gold, teal, yellow, light gray, or a tint. The one exception is the teal event line on the title card.

## 이 덱의 결정

이 덱만의 결정을 날짜와 함께 여기에 적는다. 다이어그램의 색 역할, 글자 예산을 올린 이유, 리뷰에서 나온 취향이 여기에 온다.
