#!/bin/bash
# 디자인 검사(하네스): frame.md 규칙, hyperframes lint·check, 장마다 스크린샷.
# 마지막 줄이 HARNESS: PASS 또는 HARNESS: FAIL이다. 스크린샷은 audit/slide-NN.png, 한눈에 보기는 audit/contact-sheet.png.
# 사용법: ./check.sh            (먼저 ./build.sh)
cd "$(dirname "$0")" || exit 1
exec bash build/harness/audit.sh .
