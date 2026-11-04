#!/bin/bash
# 덱 빌드: build/deck.py → composition/index.html(검사용)과 dist/<폴더 이름>.html(발표용 단독 파일).
# 사용법: ./build.sh
cd "$(dirname "$0")" || exit 1
DECK="$PWD"
. build/harness/env.sh
exec "$PY" build/deck.py "$@"
