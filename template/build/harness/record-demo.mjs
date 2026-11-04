// Record the motion of chosen slides of the single-file deck (dist/*.html) as the audience sees it.
// node build/harness/record-demo.mjs dist/<deck>.html <outdir> <sceneId> [<sceneId> ...]
// For each scene it jumps to the step just before the scene (the last step of the slide before), starts a screencast
// of the window and presses → once per step: the first press plays the scene's entrance, each further press one click.
// The first slide's entrance plays at load, so its recording starts at its first hold.
// It samples the timeline time 0.25 s into each step and again when the step has played. A first sample between the
// two holds shows the step replays its motion instead of jumping.
// Writes <outdir>/demo.mp4 and prints the samples as JSON. Without ffmpeg the JPEG frames and list.txt stay in
// <outdir> (ffmpeg -f concat -safe 0 -i list.txt makes the video later).
// puppeteer-core comes from the deck's node_modules (PUP overrides). Chrome from $CHROME or env.sh (chrome.mjs).
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";
import { execFileSync } from "node:child_process";
import { chromePath } from "./chrome.mjs";

const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUP || "puppeteer-core");
const [file, outdir, ...ids] = process.argv.slice(2);
if (!file || !outdir || !ids.length) {
  console.error("usage: node build/harness/record-demo.mjs dist/<deck>.html <outdir> <sceneId> [<sceneId> ...]");
  process.exit(2);
}
fs.mkdirSync(outdir, { recursive: true });
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({
  executablePath: chromePath(),
  headless: "new",
  args: ["--allow-file-access-from-files", "--autoplay-policy=no-user-gesture-required"],
  defaultViewport: { width: 1280, height: 720, deviceScaleFactor: 1 },
});
const page = await browser.newPage();
await page.goto("file://" + path.resolve(file), { waitUntil: "load" });
await page.waitForFunction(() => !!(window.__hfDeck && window.__hfDeck.tl), { timeout: 30000 });
await sleep(2500);  // the first slide's entrance
const slides = await page.evaluate(() =>
  JSON.parse(document.querySelector('script[type="application/hyperframes-slideshow+json"]').textContent).slides
    .map((s) => ({ id: s.sceneId, holds: s.fragments })));
const first = [];  // index of each slide's first step in the deck's step list
slides.reduce((n, s) => { first.push(n); return n + s.holds.length; }, 0);

const cdp = await page.createCDPSession();
let cur = null;
cdp.on("Page.screencastFrame", async (f) => {
  if (cur) cur.frames.push({ data: f.data, ts: f.metadata.timestamp });
  try { await cdp.send("Page.screencastFrameAck", { sessionId: f.sessionId }); } catch (e) { /* session closed */ }
});
const time = () => page.evaluate(() => +window.__hfDeck.tl.time().toFixed(3));
const segs = [];
for (const id of ids) {
  const i = slides.findIndex((s) => s.id === id);
  if (i < 0) {
    console.error(`no scene ${id}`);
    continue;
  }
  // the deck jumps to step N (1-based) on a #N hash change: the step before the scene, or the first step of slide 1
  const from = i === 0 ? 1 : first[i];
  await page.evaluate((n) => { location.hash = "#" + n; return true; }, from);
  await sleep(700);
  cur = { id, frames: [], samples: [] };
  await cdp.send("Page.startScreencast", { format: "jpeg", quality: 82, maxWidth: 1280, maxHeight: 720, everyNthFrame: 1 });
  await sleep(400);
  const presses = i === 0 ? slides[i].holds.length - 1 : slides[i].holds.length;
  for (let k = 0; k < presses; k++) {
    await page.keyboard.press("ArrowRight");
    await sleep(250);
    const mid = await time();
    await sleep(2400);  // a step replays in at most 2.2 s
    cur.samples.push({ step: k + 1, mid, end: await time() });
  }
  await sleep(500);
  cur.endTs = Date.now() / 1000;
  await cdp.send("Page.stopScreencast");
  await sleep(200);
  segs.push(cur);
  cur = null;
}
await browser.close();

// frames and a concat list with each frame's duration, then one MP4
const list = [];
let fi = 0;
for (const seg of segs) {
  const fr = seg.frames.sort((a, b) => a.ts - b.ts);
  for (let i = 0; i < fr.length; i++) {
    const name = `f${String(fi++).padStart(5, "0")}.jpg`;
    fs.writeFileSync(path.join(outdir, name), Buffer.from(fr[i].data, "base64"));
    const next = i + 1 < fr.length ? fr[i + 1].ts : Math.max(seg.endTs, fr[i].ts + 0.5);
    list.push(`file '${name}'`, `duration ${Math.min(Math.max(next - fr[i].ts, 0.01), 3.0).toFixed(4)}`);
  }
}
if (fi > 0) list.push(`file 'f${String(fi - 1).padStart(5, "0")}.jpg'`);
fs.writeFileSync(path.join(outdir, "list.txt"), list.join("\n") + "\n");
let video = path.join(outdir, "demo.mp4");
try {
  execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", path.join(outdir, "list.txt"),
    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "22", "-movflags", "+faststart", video]);
  for (const f of fs.readdirSync(outdir)) if (/^f\d{5}\.jpg$/.test(f)) fs.unlinkSync(path.join(outdir, f));
  fs.unlinkSync(path.join(outdir, "list.txt"));
} catch (e) {
  video = "";
  console.error(`no MP4 (${e.code === "ENOENT" ? "ffmpeg not found" : e.message.split("\n")[0]}): frames and list.txt stay in ${outdir}`);
}
console.log(JSON.stringify({ video, segments: segs.map((s) => ({ id: s.id, frames: s.frames.length, samples: s.samples })) }, null, 1));
