// Clean-deck audit for HyperFrames slideshow decks.
// Seeks every slide to its last hold and checks the rules in frame.md:
// slide language (English only, or Korean allowed with --lang ko), palette colors only, text size floor,
// word/piece/title budgets, one-line titles,
// no small label above the title, at most one one-line callout, safe area. Screenshots every slide and writes a contact sheet for visual review.
//
// Usage: node audit.mjs --url http://127.0.0.1:PORT/index.html --frame frame.md --out audit [--lang en|ko]
//        [--max-words 30] [--max-title-words 10] [--max-title-lines 1] [--max-pieces 10] [--min-px 30] [--min-exempt-px 18]
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { chromePath } from "./chrome.mjs";

const args = Object.fromEntries(
  process.argv.slice(2).reduce((acc, v, i, arr) => (v.startsWith("--") ? [...acc, [v.slice(2), arr[i + 1]]] : acc), []),
);
const OUT = args.out || "audit";
// slide text language (talk.json "lang"): "en" fails Hangul outside lang="ko" elements, "ko" allows it everywhere
const LANG = args.lang || "en";
const LIM = {
  maxWords: +(args["max-words"] || 30),
  maxTitleWords: +(args["max-title-words"] || 10),
  // a title never wraps (house rule): reword it, or lower that slide's title size
  maxTitleLines: +(args["max-title-lines"] || 1),
  maxPieces: +(args["max-pieces"] || 10),
  minPx: +(args["min-px"] || 30),
  minExemptPx: +(args["min-exempt-px"] || 20),
};
const EXEMPT = ".cite, .pgno";
const TEXT_COLOR_KEYS = ["primary", "accent", "ink", "muted", "paper"];
const CALLOUT_LABEL_KEYS = ["primary", "accent", "teal-ink", "yellow-ink", "gold-ink"];
const MAX_CALLOUT_WORDS = +(args["max-callout-words"] || 15);

// ---- palette from frame.md frontmatter
const fm = fs.readFileSync(args.frame || "frame.md", "utf8").split(/^---\s*$/m)[1] || "";
const colorsBlock = (fm.match(/^colors:\n((?:[ \t]+.+\n)+)/m) || [, ""])[1];
const palette = {};
for (const m of colorsBlock.matchAll(/^\s+([\w-]+):\s*"?(#[0-9A-Fa-f]{6})"?/gm)) palette[m[1]] = m[2].toLowerCase();
const hexRgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16)).join(",");
const PAL_ALL = new Set(Object.values(palette).map(hexRgb));
const PAL_TEXT = new Set(TEXT_COLOR_KEYS.filter((k) => palette[k]).map((k) => hexRgb(palette[k])));
const PAL_CO_LABEL = new Set(CALLOUT_LABEL_KEYS.filter((k) => palette[k]).map((k) => hexRgb(palette[k])));
if (!PAL_ALL.size) throw new Error("no colors parsed from frame.md");
// ---- per-deck text budget from frame.md frontmatter, e.g. "budget:\n  words: 50\n  pieces: 20\n  title-words: 10";
// command-line flags win. A deck raises it only on the presenter's request and says why in frame.md.
const budgetBlock = (fm.match(/^budget:\n((?:[ \t]+.+\n)+)/m) || [, ""])[1];
for (const m of budgetBlock.matchAll(/^\s+([\w-]+):\s*(\d+)/gm)) {
  const key = { words: "maxWords", pieces: "maxPieces", "title-words": "maxTitleWords", "title-lines": "maxTitleLines" }[m[1]];
  if (key && !args[{ maxWords: "max-words", maxPieces: "max-pieces", maxTitleWords: "max-title-words", maxTitleLines: "max-title-lines" }[key]]) LIM[key] = +m[2];
}
// ---- per-slide budget raises from frame.md frontmatter, e.g. "budget-scenes:\n  result2: words 70, pieces 24".
// Only for text the presenter asked for on that one slide, with the reason in frame.md's prose (e.g. one gloss per
// rung of a ladder figure). Every other slide keeps the deck budget above. Command-line flags still win.
// Keys: words, pieces, title-words. The title line count (title-lines) is a deck-wide budget key only.
const sceneBlock = (fm.match(/^budget-scenes:\n((?:[ \t]+.+\n)+)/m) || [, ""])[1];
const SCENE_LIM = {};
for (const m of sceneBlock.matchAll(/^\s+([\w-]+):\s*(.+)$/gm)) {
  const o = {};
  for (const kv of m[2].matchAll(/([\w-]+)\s+(\d+)/g)) {
    const key = { words: "maxWords", pieces: "maxPieces", "title-words": "maxTitleWords" }[kv[1]];
    if (!key) throw new Error(`budget-scenes: ${m[1]} has unknown key '${kv[1]}'`);
    if (!args[{ maxWords: "max-words", maxPieces: "max-pieces", maxTitleWords: "max-title-words" }[key]]) o[key] = +kv[2];
  }
  SCENE_LIM[m[1]] = o;
}
// ---- documented text-colour exceptions from frame.md frontmatter, e.g. "text-exceptions:\n  op-event: teal": text
// inside an element with that class may also use that palette colour. Only for an exception frame.md already states
// in words (the teal event line on the title card, a house rule). Text in that colour anywhere else still fails.
const excBlock = (fm.match(/^text-exceptions:\n((?:[ \t]+.+\n)+)/m) || [, ""])[1];
const TEXT_EXC = {};
for (const m of excBlock.matchAll(/^\s+([\w-]+):\s*([\w-]+)/gm)) {
  if (!palette[m[2]]) throw new Error(`text-exceptions: ${m[1]} names colour '${m[2]}', not in frame.md colors`);
  TEXT_EXC[m[1]] = hexRgb(palette[m[2]]);
}

const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUP || "puppeteer-core");
fs.mkdirSync(OUT, { recursive: true });
// screenshots of a longer earlier build would linger and mislead; start the folder clean
for (const f of fs.readdirSync(OUT)) if (/^slide-\d+\.png$/.test(f)) fs.unlinkSync(path.join(OUT, f));
const CHROME = chromePath();
const browser = await puppeteer.launch({
  executablePath: CHROME,
  args: ["--allow-file-access-from-files"],
  headless: "new",
  defaultViewport: { width: 1920, height: 1080, deviceScaleFactor: 1 },
});
const page = await browser.newPage();
const errors = [];
page.on("pageerror", (e) => errors.push(e.message));
let loaded = false;
for (let attempt = 0; attempt < 3 && !loaded; attempt++) {
  try {
    await page.goto(args.url, { waitUntil: "load" });
    await page.waitForFunction(() => !!(window.__timelines && window.__timelines.main), { timeout: 8000 });
    loaded = true;
  } catch (e) {
    if (attempt === 2) throw e;
    await new Promise((r) => setTimeout(r, 1000));
  }
}
await page.evaluate(() => document.fonts.ready.then(() => true));
const slides = await page.evaluate(() => {
  const isl = JSON.parse(document.querySelector('script[type="application/hyperframes-slideshow+json"]').textContent);
  return isl.slides.map((s) => ({ id: s.sceneId, t: s.fragments[s.fragments.length - 1] }));
});
// Lexend always; Pretendard too when a slide shows Hangul (it draws the Korean glyphs)
const fontsOk = await page.evaluate(() => {
  const ko = /[\u3131-\u318E\uAC00-\uD7A3]/.test(document.getElementById("root").textContent || "");
  return document.fonts.check('600 68px "Lexend"') && (!ko || document.fonts.check('600 68px "Pretendard"', "가"));
});

const report = [];
let fail = 0;
for (const [i, s] of slides.entries()) {
  await page.evaluate((t) => { window.__timelines.main.seek(t, false); return true; }, s.t);
  await new Promise((r) => setTimeout(r, 120));
  const m = await page.evaluate(
    ({ id, EXEMPT, TEXT_EXC }) => {
      const root = document.getElementById("sc-" + id);
      const rgb = (c) => {
        const mm = c && c.match(/rgba?\(([^)]+)\)/);
        if (!mm) return null;
        const p = mm[1].split(",").map((x) => parseFloat(x));
        return { k: p.slice(0, 3).map(Math.round).join(","), a: p.length > 3 ? p[3] : 1 };
      };
      const alpha = (el) => {
        let o = 1;
        for (let e = el; e && e !== document.documentElement; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity);
        return o;
      };
      const visible = (el) => {
        const cs = getComputedStyle(el);
        if (cs.visibility === "hidden" || cs.display === "none") return false;
        return alpha(el) > 0.05;
      };
      const blocks = new Map();
      const paints = [];
      const hangul = [];
      const clipped = [];
      for (const el of root.querySelectorAll("*")) {
        if (el.closest("defs")) continue;
        if (!visible(el)) continue;
        const cs = getComputedStyle(el);
        const isSvg = el instanceof SVGElement;
        // paint colors
        if (isSvg && ["rect", "circle", "ellipse", "path", "polygon", "polyline", "line"].includes(el.tagName)) {
          if (el.closest(".math")) continue;
          if (el.tagName !== "line" && cs.fill !== "none") paints.push({ what: `${el.tagName} fill`, c: cs.fill });
          if (cs.stroke !== "none" && parseFloat(cs.strokeWidth) > 0) paints.push({ what: `${el.tagName} stroke`, c: cs.stroke });
        } else if (!isSvg) {
          const bg = rgb(cs.backgroundColor);
          if (bg && bg.a > 0) paints.push({ what: `${el.className || el.tagName} background`, c: cs.backgroundColor });
          if (parseFloat(cs.borderTopWidth) > 0) paints.push({ what: `${el.className || el.tagName} border`, c: cs.borderTopColor });
        }
        // direct text
        const own = Array.from(el.childNodes).filter((n) => n.nodeType === 3).map((n) => n.textContent).join("").trim();
        if (!own) continue;
        // Korean is allowed only inside an element of the slide marked lang="ko": a Korean name the deck means to show
        // (the presenter's and co-authors' names on the title card). The <html lang> does not count.
        const ko = el.closest('[lang="ko"]');
        if (/[\u3131-\u318E\uAC00-\uD7A3]/.test(own) && !(ko && root.contains(ko))) hangul.push(own.slice(0, 40));
        let block = el;
        while (block.parentElement && block.parentElement !== root) {
          const p = block.parentElement;
          const inline = block instanceof SVGElement ? block.tagName === "tspan" : getComputedStyle(block).display.startsWith("inline");
          const pOwn = Array.from(p.childNodes).some((n) => n.nodeType === 3 && n.textContent.trim());
          if (inline && pOwn) block = p;
          else break;
        }
        // on-screen size: the length of the transformed x unit vector (ctm.a alone is 0 for a y-axis name rotated -90°)
        const sctm = isSvg && el.getScreenCTM ? el.getScreenCTM() : null;
        const scale = sctm ? Math.hypot(sctm.a, sctm.b) : 1;
        const px = parseFloat(cs.fontSize) * scale;
        const exempt = !!el.closest(EXEMPT);
        const color = isSvg ? cs.fill : cs.color;
        let r = block.getBoundingClientRect();
        if (isSvg && el.getBBox && sctm) {
          // SVG text: getBoundingClientRect ignores the viewBox clip, so compare glyph box to the owning <svg> viewport.
          // All four corners go through the CTM: a rotated or flipped text changes which corner ends up top-left.
          const bb = el.getBBox(), ctm = sctm;
          const pts = [[bb.x, bb.y], [bb.x + bb.width, bb.y], [bb.x, bb.y + bb.height], [bb.x + bb.width, bb.y + bb.height]]
            .map(([x, y]) => [ctm.a * x + ctm.c * y + ctm.e, ctm.b * x + ctm.d * y + ctm.f]);
          const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
          const own = el.ownerSVGElement ? el.ownerSVGElement.getBoundingClientRect() : null;
          r = { left: Math.min(...xs), top: Math.min(...ys), right: Math.max(...xs), bottom: Math.max(...ys) };
          if (own && (r.right > own.right + 1 || r.left < own.left - 1 || r.bottom > own.bottom + 1 || r.top < own.top - 1)) clipped.push((el.textContent || "").trim().slice(0, 30));
        }
        const prev = blocks.get(block);
        const rec = prev || { text: (block.textContent || "").replace(/\s+/g, " ").trim(), exempt, minPx: px, colors: [], rect: [r.left, r.top, r.right, r.bottom], title: block.matches(".t, .op-title"), coLabel: !!el.closest(".co-l") };
        rec.minPx = Math.min(rec.minPx, px);
        // a colour allowed for this text by a frame.md text-exceptions class it sits in (e.g. the opener event line)
        rec.colors.push({ c: color, extra: Object.keys(TEXT_EXC).filter((cls) => el.closest("." + cls)).map((cls) => TEXT_EXC[cls]) });
        blocks.set(block, rec);
      }
      const maths = Array.from(root.querySelectorAll(".math")).filter(visible).length;
      const callouts = Array.from(root.querySelectorAll(".co")).filter(visible).map((c) => {
        const x = c.querySelector(".co-x");
        const lh = x ? parseFloat(getComputedStyle(x).lineHeight) : 1;
        return { words: x ? x.textContent.trim().split(/\s+/).filter(Boolean).length : 0, lines: x ? Math.round(x.getBoundingClientRect().height / lh) : 0 };
      });
      // title line count. offsetHeight is layout px, so a scaled stage does not change the ratio.
      const tEl = Array.from(root.querySelectorAll(".t, .op-title")).find(visible);
      let titleLines = 0;
      if (tEl) {
        const tcs = getComputedStyle(tEl);
        const tlh = parseFloat(tcs.lineHeight) || parseFloat(tcs.fontSize) * 1.2;
        titleLines = Math.round(tEl.offsetHeight / tlh);
      }
      // the title card and the closing card (openers without a numeral) may break a long talk title over three lines
      const card = root.classList.contains("no-num");
      return { blocks: Array.from(blocks.values()), paints, hangul, maths, callouts, clipped, titleLines, card };
    },
    { id: s.id, EXEMPT, TEXT_EXC },
  );
  const issues = [];
  const counted = m.blocks.filter((b) => !b.exempt);
  const words = counted.reduce((n, b) => n + b.text.split(/\s+/).filter((w) => /[A-Za-z0-9\uAC00-\uD7A3]/.test(w)).length, 0);
  const pieces = counted.length + m.maths;
  const title = m.blocks.find((b) => b.title);
  const titleWords = title ? title.text.split(/\s+/).filter(Boolean).length : 0;
  if (m.hangul.length && LANG !== "ko") issues.push(`Korean text: ${m.hangul.join(" | ")}`);
  const lim = { ...LIM, ...(SCENE_LIM[s.id] || {}) };
  if (words > lim.maxWords) issues.push(`${words} words > ${lim.maxWords}`);
  if (pieces > lim.maxPieces) issues.push(`${pieces} text pieces > ${lim.maxPieces}`);
  if (titleWords > lim.maxTitleWords) issues.push(`title ${titleWords} words > ${lim.maxTitleWords}`);
  const maxLines = m.card ? Math.max(3, LIM.maxTitleLines) : LIM.maxTitleLines;
  if (m.titleLines > maxLines) issues.push(`title wraps to ${m.titleLines} lines > ${maxLines}`);
  for (const c of m.clipped) issues.push(`text clipped by its figure frame: "${c}"`);
  if (m.callouts.length > 1) issues.push(`${m.callouts.length} callouts > 1`);
  for (const c of m.callouts) {
    if (c.words > MAX_CALLOUT_WORDS) issues.push(`callout ${c.words} words > ${MAX_CALLOUT_WORDS}`);
    if (c.lines > 1) issues.push(`callout body wraps to ${c.lines} lines`);
  }
  if (title) {
    for (const b of m.blocks) {
      if (b === title) continue;
      const above = b.rect[3] <= title.rect[1] + 4;
      const sameColumn = b.rect[0] < title.rect[2] && b.rect[2] > title.rect[0];
      const smaller = b.minPx < title.minPx * 0.6;
      if (above && sameColumn && smaller) issues.push(`small label above the title: "${b.text.slice(0, 40)}"`);
    }
  }
  for (const b of m.blocks) {
    const floor = b.exempt ? LIM.minExemptPx : LIM.minPx;
    if (b.minPx < floor - 0.5) issues.push(`small text ${b.minPx.toFixed(0)}px < ${floor}: "${b.text.slice(0, 40)}"`);
    for (const { c, extra } of b.colors) {
      const mm = c.match(/rgba?\(([^)]+)\)/);
      if (!mm) continue;
      const k = mm[1].split(",").slice(0, 3).map((x) => Math.round(parseFloat(x))).join(",");
      const ok = PAL_TEXT.has(k) || (b.coLabel && PAL_CO_LABEL.has(k)) || extra.includes(k);
      if (!ok) issues.push(`text color rgb(${k}) not in text palette: "${b.text.slice(0, 30)}"`);
    }
    const [l, t, r, bt] = b.rect;
    if (l < 60 || t < 30 || r > 1860 || bt > 1060) issues.push(`outside safe area: "${b.text.slice(0, 30)}"`);
  }
  const offPal = new Set();
  for (const p of m.paints) {
    const mm = p.c.match(/rgba?\(([^)]+)\)/);
    if (!mm) continue;
    const k = mm[1].split(",").slice(0, 3).map((x) => Math.round(parseFloat(x))).join(",");
    if (!PAL_ALL.has(k)) offPal.add(`${p.what} rgb(${k})`);
  }
  for (const o of offPal) issues.push(`color not in palette: ${o}`);
  const shot = path.join(OUT, `slide-${String(i + 1).padStart(2, "0")}.png`);
  await page.screenshot({ path: shot });
  if (issues.length) fail++;
  report.push({ n: i + 1, id: s.id, words, pieces, titleWords, minPx: Math.min(...counted.map((b) => b.minPx), 999), issues });
}
await browser.close();

// contact sheet: every slide at a third of its size, four to a row, drawn by Chrome (no ffmpeg needed)
try {
  const cols = Math.min(4, slides.length);
  const tiles = slides.map((_, i) => `<img src="slide-${String(i + 1).padStart(2, "0")}.png">`).join("");
  const sheet = path.join(path.resolve(OUT), "contact-sheet.html");
  fs.writeFileSync(sheet, `<!doctype html><meta charset="utf-8"><style>html,body{margin:0;background:#999}` +
    `body{display:grid;grid-template-columns:repeat(${cols},640px);gap:10px;padding:10px;width:max-content}` +
    `img{width:640px;height:360px;display:block}</style>${tiles}`);
  const sb = await puppeteer.launch({ executablePath: CHROME, headless: "new", args: ["--allow-file-access-from-files"] });
  const sp = await sb.newPage();
  const rows = Math.ceil(slides.length / cols);
  await sp.setViewport({ width: cols * 650 + 10, height: rows * 370 + 10, deviceScaleFactor: 1 });
  await sp.goto("file://" + sheet, { waitUntil: "load" });
  await sp.evaluate(() => Promise.all(Array.from(document.images).map((im) => im.decode().catch(() => null))).then(() => true));
  await sp.screenshot({ path: path.join(OUT, "contact-sheet.png"), fullPage: true });
  await sb.close();
  fs.unlinkSync(sheet);
} catch (e) {
  console.error("contact sheet failed:", e.message);
}

const pad = (s, n) => String(s).padEnd(n);
console.log(`fonts loaded: ${fontsOk} · page errors: ${errors.length}`);
console.log(`${pad("#", 4)}${pad("slide", 14)}${pad("words", 7)}${pad("pieces", 8)}${pad("title", 7)}${pad("min px", 8)}result`);
for (const r of report) {
  console.log(`${pad(r.n, 4)}${pad(r.id, 14)}${pad(r.words, 7)}${pad(r.pieces, 8)}${pad(r.titleWords, 7)}${pad(r.minPx.toFixed(0), 8)}${r.issues.length ? "FAIL" : "ok"}`);
  for (const x of r.issues) console.log(`      - ${x}`);
}
fs.writeFileSync(path.join(OUT, "audit.json"), JSON.stringify({ limits: LIM, fontsOk, errors, report }, null, 1));
console.log(`\n${fail ? `${fail} slide(s) failed` : "all slides pass"} · screenshots: ${OUT}/slide-*.png · ${OUT}/contact-sheet.png`);
process.exit(fail || errors.length || !fontsOk ? 1 : 0);
