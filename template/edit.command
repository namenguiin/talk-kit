#!/bin/bash
# 리허설과 노트 편집. 편집 서버를 띄우고 덱을 Chrome(없으면 기본 브라우저)으로 연다.
# Finder에서 더블클릭하거나 터미널에서 ./edit.command 로 실행한다(키트에서는 ./talk edit).
# 덱을 한 번 클릭하고 P를 누르면 발표자 창이 따로 뜬다. 발표자 창에서 E를 누르면 지금 장의 노트를 고칠 수 있다.
# 저장하면 notes.md가 바뀌고 덱(composition/, dist/)이 다시 빌드된다.
# 이 터미널을 닫거나 Ctrl+C를 누르면 편집 서버가 멈춘다. NO_OPEN=1이면 브라우저를 열지 않는다.
cd "$(dirname "$0")" || exit 1
DECK="$PWD"
. build/harness/env.sh

LOG="$(mktemp "${TMPDIR:-/tmp}/decknotes.XXXXXX")"
"$PY" build/edit_server.py >"$LOG" 2>&1 &
PID=$!
TPID=""
cleanup() { kill "$PID" $TPID 2>/dev/null; rm -f "$LOG"; }
trap 'cleanup; exit 0' HUP INT TERM
trap cleanup EXIT

URL=""
for _ in $(seq 1 120); do
  URL=$(grep -Eo 'http://127\.0\.0\.1:[0-9]+/' "$LOG" | head -1)
  [ -n "$URL" ] && break
  if ! kill -0 "$PID" 2>/dev/null; then
    cat "$LOG"
    echo "편집 서버가 시작되지 않았다. 위 메시지를 확인한다."
    read -r -p "Enter를 누르면 창이 닫힌다 "
    exit 1
  fi
  sleep 0.5
done
if [ -z "$URL" ]; then
  cat "$LOG"
  echo "60초 안에 편집 서버 주소가 나오지 않았다."
  read -r -p "Enter를 누르면 창이 닫힌다 "
  exit 1
fi

OPENED="열지 않음(NO_OPEN)"
if [ -z "${NO_OPEN:-}" ]; then
  if [ "$(uname)" = "Darwin" ]; then
    if open -a "Google Chrome" "$URL" 2>/dev/null; then OPENED="Chrome"; else open "$URL"; OPENED="기본 브라우저"; fi
  elif [ -n "$CHROME" ] && [ "${CHROME##*/}" != "chrome-headless-shell" ]; then
    ("$CHROME" "$URL" >/dev/null 2>&1 &); OPENED="$CHROME"
  else
    xdg-open "$URL" >/dev/null 2>&1; OPENED="기본 브라우저"
  fi
fi
echo ""
echo "  노트 편집 주소: $URL"
echo "  연 곳: $OPENED"
echo "  덱을 한 번 클릭하고 P를 누르면 발표자 창이 따로 뜬다. 발표자 창에서 E를 누르면 지금 장의 노트를 고친다."
echo "  저장 ⌘+Enter(Ctrl+Enter), 취소 Esc. 저장하면 notes.md가 바뀌고 덱이 다시 빌드된다."
echo "  이 터미널을 닫거나 Ctrl+C를 누르면 편집 서버가 멈춘다."
echo ""
tail -n 0 -f "$LOG" &
TPID=$!
wait "$PID"
