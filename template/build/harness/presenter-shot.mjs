// Screenshot of the speaker window of the single-file deck (dist/*.html), to check the notes, the clock and the
// current and next-step previews without presenting.
// node build/harness/presenter-shot.mjs dist/<deck>.html <out.png> [steps]
// Opens the deck over file://, presses P as a presenter would, then presses → in the speaker window `steps` times
// (default 0) and saves the speaker window. Prints what the speaker window shows (slide title, counter, the start of
// the notes) and the audience window's timeline time, as JSON.
// puppeteer-core comes from the deck's node_modules (PUP overrides). Chrome from $CHROME or env.sh (chrome.mjs).
import path from "node:path";
import { createRequire } from "node:module";
import { chromePath } from "./chrome.mjs";

const require = createRequire(import.meta.url);
const puppeteer = require(process.env.PUP || "puppeteer-core");
const [file, out, stepsArg] = process.argv.slice(2);
if (!file || !out) {
  console.error("usage: node build/harness/presenter-shot.mjs dist/<deck>.html <out.png> [steps]");
  process.exit(2);
}
const steps = Math.max(0, parseInt(stepsArg || "0", 10) || 0);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const browser = await puppeteer.launch({
  executablePath: chromePath(),
  headless: "new",
  args: ["--allow-file-access-from-files"],
  defaultViewport: { width: 1280, height: 720, deviceScaleFactor: 1 },
});
const aud = await browser.newPage();
await aud.goto("file://" + path.resolve(file), { waitUntil: "load" });
await aud.waitForFunction(() => !!(window.__hfDeck && window.__hfDeck.tl), { timeout: 30000 });
await sleep(500);
// P opens the speaker window with window.open(<deck>?speaker); a key press counts as a user gesture, so no pop-up block
const opened = browser.waitForTarget((t) => /\?speaker(?:[&=]|$)/.test(t.url()), { timeout: 10000 });
await aud.keyboard.press("p");
const sp = await (await opened).page();
await sp.setViewport({ width: 1280, height: 800, deviceScaleFactor: 1 });
await sp.waitForFunction(() => !!document.querySelector(".hf-sp-count") && !!document.querySelector(".hf-sp-count").textContent,
  { timeout: 15000 });
await sleep(1500);  // the two preview frames load
for (let k = 0; k < steps; k++) {
  await sp.keyboard.press("ArrowRight");
  await sleep(400);
}
await sleep(2600);  // the last step's replay (at most 2.2 s) and the previews catch up
const shown = await sp.evaluate(() => ({
  title: document.querySelector(".hf-sp-title").textContent,
  counter: document.querySelector(".hf-sp-count").textContent,
  status: document.querySelector(".hf-sp-status").textContent,
  notes: document.querySelector(".hf-sp-notes").textContent.slice(0, 160),
}));
const audienceTime = await aud.evaluate(() => +window.__hfDeck.tl.time().toFixed(3));
await sp.screenshot({ path: out });
console.log(JSON.stringify({ speaker: shown, audienceTime, out }, null, 1));
await browser.close();
