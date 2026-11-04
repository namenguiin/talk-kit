// Render TeX strings to self-contained SVG with MathJax (build time only).
// Usage: node tex.mjs in.json out.json   (in: {key: "tex", ...}, out: {key: "<svg…>", ...})
import fs from "node:fs";
import { mathjax } from "mathjax-full/js/mathjax.js";
import { TeX } from "mathjax-full/js/input/tex.js";
import { SVG } from "mathjax-full/js/output/svg.js";
import { liteAdaptor } from "mathjax-full/js/adaptors/liteAdaptor.js";
import { RegisterHTMLHandler } from "mathjax-full/js/handlers/html.js";
import { AllPackages } from "mathjax-full/js/input/tex/AllPackages.js";

const [, , inPath, outPath] = process.argv;
const src = JSON.parse(fs.readFileSync(inPath, "utf8"));
const adaptor = liteAdaptor();
RegisterHTMLHandler(adaptor);
const tex = new TeX({ packages: AllPackages });
const svg = new SVG({ fontCache: "none" });
const doc = mathjax.document("", { InputJax: tex, OutputJax: svg });

const out = {};
for (const [key, value] of Object.entries(src)) {
  const display = !key.startsWith("i_");
  const node = doc.convert(value, { display });
  let html = adaptor.innerHTML(node);
  // Drop MathJax's assistive MathML (not needed on slides) and keep the <svg> only.
  const m = html.match(/<svg[\s\S]*<\/svg>/);
  html = m ? m[0] : html;
  html = html.replace(/ role="img"/, "").replace(/ focusable="false"/, "");
  out[key] = html;
}
fs.writeFileSync(outPath, JSON.stringify(out));
console.log(`rendered ${Object.keys(out).length} formulas`);
