// Screenshot every hold of the given scenes from a deck's standalone file (dist/*.html), for 시안 comparisons.
// node hold-shots.mjs <deck.html> <outdir> <sceneId> [<sceneId> ...]   ->  <outdir>/<NN>-<sceneId>-h<k>.png
// Opens the file over file://, reads the slideshow island (sceneId, absolute fragment times) and calls
// window.__hfDeck.jump(t) at each fragment, so no http.server is needed (audit.sh's server drops images on big decks).
// puppeteer-core comes from the deck's node_modules (PUP overrides); Chrome from $CHROME or env.sh (chrome.mjs).
import { createRequire } from "module";
import { chromePath } from "./chrome.mjs";
import fs from "fs";
import path from "path";
const require = createRequire(import.meta.url);
const PUP = process.env.PUP || "puppeteer-core";
const puppeteer = require(PUP);
const [file, out, ...ids] = process.argv.slice(2);
fs.mkdirSync(out, { recursive: true });
const exe = chromePath();
const browser = await puppeteer.launch({ executablePath: exe, headless: "new", args: ["--allow-file-access-from-files"] });
const page = await browser.newPage();
await page.setViewport({ width: 1920, height: 1080, deviceScaleFactor: 1 });
await page.goto("file://" + path.resolve(file), { waitUntil: "load" });
await page.waitForFunction(() => !!(window.__hfDeck && window.__hfDeck.tl), { timeout: 30000 });
await new Promise((r) => setTimeout(r, 800));
const isl = await page.evaluate(() =>
  JSON.parse(document.querySelector('script[type="application/hyperframes-slideshow+json"]').textContent).slides
    .map((s, i) => ({ id: s.sceneId, n: i + 1, f: s.fragments })));
const res = [];
for (const id of ids) {
  const s = isl.find((x) => x.id === id);
  if (!s) { console.error("no scene", id); continue; }
  for (let k = 0; k < s.f.length; k++) {
    await page.evaluate((t) => { window.__hfDeck.jump(t); return true; }, s.f[k]);
    await new Promise((r) => setTimeout(r, 350));
    const p = path.join(out, `${String(s.n).padStart(2, "0")}-${id}-h${k + 1}.png`);
    await page.screenshot({ path: p });
    res.push(p);
  }
}
console.log(JSON.stringify(res, null, 1));
await browser.close();
