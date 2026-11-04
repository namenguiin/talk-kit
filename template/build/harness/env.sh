# Shared setup for the deck scripts (build.sh, check.sh, edit.command, build/harness/audit.sh). Source it from bash.
# Sets:
#   DECK       the deck folder (the folder two levels above this file, unless DECK is already set)
#   KIT        the talk-kit checkout the deck came from (talk.json "kit.path"; may be empty)
#   NODE_BIN   node_modules/.bin with hyperframes and design.md (the deck's node_modules, a link to the kit's)
#   PY         python3, or the kit's .venv python when ./talk setup made one (Pillow for figs.tw)
#   CHROME     a Chrome or Chromium binary for puppeteer and hyperframes (env CHROME wins)
#   TALK_LANG  the slide text language from talk.json ("en" or "ko")
_hf_here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DECK="${DECK:-$(cd "$_hf_here/../.." && pwd)}"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"

_hf_talk() {  # one talk.json field (dotted path), empty when missing
  python3 - "$DECK/talk.json" "$1" <<'EOF' 2>/dev/null
import json, sys
try:
    v = json.load(open(sys.argv[1], encoding="utf-8"))
    for k in sys.argv[2].split("."):
        v = v.get(k, "") if isinstance(v, dict) else ""
    print(v if isinstance(v, str) else "")
except Exception:
    print("")
EOF
}
KIT="$(_hf_talk kit.path)"
TALK_LANG="$(_hf_talk lang)"
TALK_LANG="${TALK_LANG:-en}"

# node_modules: the deck links the kit's (./talk new). Relink when the deck moved but the kit is still there.
if [ ! -d "$DECK/node_modules/hyperframes" ] && [ -n "$KIT" ] && [ -d "$KIT/node_modules/hyperframes" ]; then
  if [ -L "$DECK/node_modules" ] || [ ! -e "$DECK/node_modules" ]; then
    rm -f "$DECK/node_modules"
    ln -s "$KIT/node_modules" "$DECK/node_modules"
  fi
fi
NODE_BIN="$DECK/node_modules/.bin"
hf_need_node() {  # stop with a hint when the node tools are missing
  if [ ! -x "$NODE_BIN/hyperframes" ]; then
    echo "node 도구가 없다: $DECK/node_modules"
    echo "  키트 폴더에서 ./talk setup 을 돌리거나, 이 폴더에서 npm install 로 package.json의 도구를 깐다."
    exit 2
  fi
}

PY=python3
[ -n "$KIT" ] && [ -x "$KIT/.venv/bin/python" ] && PY="$KIT/.venv/bin/python"

hf_find_chrome() {
  local c
  for c in \
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
    "$HOME/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
    "/Applications/Chromium.app/Contents/MacOS/Chromium" \
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"; do
    [ -x "$c" ] && { printf '%s\n' "$c"; return 0; }
  done
  for c in google-chrome google-chrome-stable chromium chromium-browser microsoft-edge; do
    command -v "$c" >/dev/null 2>&1 && { command -v "$c"; return 0; }
  done
  # the headless shell hyperframes or puppeteer downloaded (./talk setup runs "hyperframes browser ensure"), then
  # puppeteer's Chrome for Testing. The same layout on Linux and macOS: <cache>/<platform>-<version>/<build>/<binary>
  for c in "$HOME"/.cache/hyperframes/chrome/chrome-headless-shell/*/chrome-headless-shell-*/chrome-headless-shell \
           "$HOME"/.cache/puppeteer/chrome-headless-shell/*/chrome-headless-shell-*/chrome-headless-shell \
           "$HOME"/.cache/puppeteer/chrome/*/chrome-linux64/chrome \
           "$HOME"/.cache/puppeteer/chrome/*/chrome-mac-*/"Google Chrome for Testing.app"/Contents/MacOS/"Google Chrome for Testing"; do
    [ -x "$c" ] && { printf '%s\n' "$c"; return 0; }
  done
  return 1
}
if [ -z "${CHROME:-}" ]; then CHROME="$(hf_find_chrome || true)"; fi
export CHROME
