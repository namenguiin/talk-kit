#!/bin/bash
# Design harness gate for a talk deck.
# Usage: bash build/harness/audit.sh [deck-dir]    (default: the deck this file sits in; ./check.sh calls it)
# Steps: design.md lint → hyperframes lint → hyperframes check → audit.mjs (frame.md rules, screenshots, contact sheet).
# Prints "HARNESS: PASS" or "HARNESS: FAIL" last and exits 0 or 1 (2 when a tool is missing).
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
DECK="$(cd "${1:-$HERE/../..}" && pwd)"
. "$HERE/env.sh"
hf_need_node
if [ -z "$CHROME" ]; then
  echo "Chrome을 찾지 못했다. Google Chrome을 깔거나 CHROME=<실행 파일 경로>를 준다(./talk setup이 headless Chrome을 받을 수도 있다)."
  exit 2
fi
export HYPERFRAMES_BROWSER_PATH="${HYPERFRAMES_BROWSER_PATH:-$CHROME}"
[ -f "$DECK/composition/index.html" ] || { echo "composition/index.html이 없다. 먼저 ./build.sh"; exit 2; }
status=0

echo "== 1/4 frame.md (design.md lint)"
"$NODE_BIN/design.md" lint "$DECK/frame.md" | python3 "$HERE/designmd_summary.py" || status=1

echo "== 2/4 hyperframes lint"
(set -o pipefail; cd "$DECK/composition" && "$NODE_BIN/hyperframes" lint 2>&1 | tail -3) || status=1

echo "== 3/4 hyperframes check"
(cd "$DECK/composition" && "$NODE_BIN/hyperframes" check --json 2>/dev/null) | python3 "$HERE/check_summary.py" || status=1

echo "== 4/4 clean-deck rules"
PORT=$(python3 -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
(cd "$DECK/composition" && exec python3 -m http.server "$PORT" --bind 127.0.0.1 >/dev/null 2>&1) &
SRV=$!
trap 'kill $SRV 2>/dev/null' EXIT
for _ in $(seq 1 40); do curl -s -o /dev/null "http://127.0.0.1:$PORT/index.html" && break; sleep 0.25; done
node "$HERE/audit.mjs" --url "http://127.0.0.1:$PORT/index.html" --frame "$DECK/frame.md" --out "$DECK/audit" \
  --lang "$TALK_LANG" || status=1

echo
[ $status -eq 0 ] && echo "HARNESS: PASS" || echo "HARNESS: FAIL"
exit $status
