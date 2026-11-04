# 예시: 진자 감쇠 랩미팅 (8분, 13장)

새로 clone한 키트에서 Claude Code(Opus 5.5, effort max)에게 아래처럼 한 번 말해서 나온 덱이다. 사람은 중간에 아무것도 하지 않았다. 요청부터 `HARNESS: PASS`까지 34분이 걸렸다. 데이터는 시험용으로 지어낸 값이다.

> 다음 주 월요일(2026-11-09) 랩미팅 발표를 만들어줘. 나는 Alex Kim이고 소속은 Department of Physics, Example University야. 주제는 종이 날개를 단 진자의 감쇠 측정이야. 자료는 (폴더 경로)에 있어(log.md, decay.csv). 발표는 8분이고 청중은 우리 랩 사람들이야. 지금은 내가 질문에 답할 수 없으니 그릴링 질문은 하지 말고, 네가 추천안으로 정해서 brief.md와 outline.md를 쓰고, outline은 내가 승인한 것으로 보고 승인 줄에 오늘 날짜를 쓴 다음 덱 빌드와 검사(HARNESS: PASS)까지 끝내줘.

에이전트는 `talk-grill`로 brief와 outline을 쓰고 `talk-build`로 덱을 만들었다. 보통은 그릴링에서 질문 6–10개를 받는다. 덱을 만든 뒤 키트의 기본 색이 지금의 slate 프리셋으로 바뀌어서, 같은 원본을 지금 엔진으로 다시 빌드해 실었다. 내용은 에이전트가 만든 그대로다.

![컨택트 시트](contact-sheet.png)

| 파일 | 내용 |
|---|---|
| `pendulum-lab-meeting.html` | 발표용 단독 파일. 내려받아 브라우저로 연다(→ 다음, P 발표자 창, O 전체 보기) |
| `contact-sheet.png` | 모든 장을 한 장에 모은 그림 |
| `brief.md` | 그릴링 결정, 원문 확인, 열린 항목 |
| `outline.md` | 장별 빌드 명세 |
| `build/deck.py` | 슬라이드 원본. outline의 장마다 그림 함수 하나 |
| `build/fit_decay.py` | 덱의 숫자를 다시 계산한 스크립트 |
| `notes.md` | 발표자 노트(한국어 준비 메모) |
| `sources/` | 입력 자료 |
| `talk.json` | 발표 정보 |

이 폴더는 빌드할 수 있는 발표 폴더가 아니다. 엔진 파일 없이 결과와 원본만 모았다. 직접 다시 만들려면 `./talk new lab 2026-11-09` 뒤에 이 파일들을 그 폴더에 복사하고 `./build.sh`를 돌린다.
