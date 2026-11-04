// Chrome or Chromium for puppeteer: $CHROME, else the one build/harness/env.sh finds (macOS apps, google-chrome or
// chromium on the PATH, the headless shell ./talk setup downloads). Stops with a hint when there is none.
import { execFileSync } from "child_process";
import path from "path";
import { fileURLToPath } from "url";

export function chromePath() {
  if (process.env.CHROME) return process.env.CHROME;
  const env = path.join(path.dirname(fileURLToPath(import.meta.url)), "env.sh");
  try {
    const out = execFileSync("bash", ["-c", '. "$1" >/dev/null 2>&1; printf "%s" "$CHROME"', "chrome", env],
      { encoding: "utf8" }).trim();
    if (out) return out;
  } catch {
    // env.sh failed: report the missing browser below
  }
  throw new Error("no Chrome or Chromium found. Install Google Chrome or Chromium, run ./talk setup in the kit "
    + "(it downloads a headless Chrome), or set CHROME=<path to the browser binary>.");
}
