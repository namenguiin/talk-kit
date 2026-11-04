---
name: talk-review
description: Use when a built deck needs changes from the presenter's review (리뷰 반영, "N장 고쳐줘", "다른 식으로 표현할 수 없을까", 색이나 로고 바꾸기). 컨택트 시트를 보고 준 지적을 한 번에 반영하고, 표현을 바꾸자는 질문에는 시안 2–3개를 비교 그림으로 보여 준다.
argument-hint: "[발표 폴더] [지적 목록]"
---

# 리뷰 반영

인자: $ARGUMENTS

## 0. 발표 폴더를 정한다

- 인자의 첫 낱말이 발표 폴더(`talks/...` 경로나 폴더 이름 일부)면 그 폴더다. 없으면 대화에서 다룬 발표, 그것도 없으면 `./talk list`의 맨 위 발표다.
- 아래 파일 이름은 그 발표 폴더 안의 파일이다. 셸 명령은 `cd talks/<폴더> && ./build.sh`처럼 발표 폴더로 들어가 실행한다. 파일은 Write와 Edit 도구로 고친다(셸 리다이렉션은 거부된다). 셸 규칙은 `.claude/skills/talk-build/SKILL.md` "셸과 파일"과 같다.

## 1. 지적을 모은다

- 지적이 인자나 대화에 있으면 그것을 쓴다. 없으면 `talks/<폴더>/audit/contact-sheet.png` 경로를 알려 주고 고칠 점을 한 번에 적어 달라고 한다.
- "어때?", "뭘 말해야 하지?"는 의견을 모으는 단계다. 고칠 계획만 정리해 보여 주고, 발표자가 "반영해"라고 하면 고친다.
- 지적이 여럿이면 장 순서로 목록을 만들고 하나씩 처리한다.

## 2. 장을 찾는다

- "N장", "N페이지"는 화면 순서다. `build/deck.py` `main()`에서 표지부터 한 장씩 세어 `sceneId`를 찾는다.
- 번호와 묘사가 다르면 묘사를 믿는다. 어느 장인지 확신이 없으면 화면 번호, `sceneId`, 제목을 붙여 한 번 묻는다.
- 장을 빼거나 여러 장을 다시 짜는 요청이면 대응표(화면 번호, `sceneId`, 제목, 할 일)로 한 번 확인받는다.

## 3. 고친다

- 고치기 전에 `.backup-<YYYY-MM-DD>-<이름>/`에 고칠 파일을 복사한다.
- 장 하나를 고치면 네 곳을 같이 고친다: `build/deck.py`(그림 함수와 그 위 주석에 발표자의 요청 원문), `notes.md`(그 장의 메모), `outline.md`(그 장 줄), `README.md`(현재 상태 항목).
- 등장 순서만 바꾸라는 요청이면 위치와 크기는 그대로 둔다. 배치를 바꾸라는 말이 있을 때만 배치를 바꾼다.
- 장을 빼면 그 `sceneId`와 그 장이 소개한 개념 이름을 `build/deck.py`, `notes.md`, `outline.md`에서 grep한다. 다른 장이 그 개념을 쓰면 발표자에게 알린다. `notes.md`의 그 절도 지운다.
- 새 요소가 클릭에 나오면 다음 hold 전에 움직임이 끝나게 둔다(`t + d < hold`).
- 표현 방식을 묻는 질문("다른 식으로 표현할 수 없을까?")이나 여러 장을 다시 짜는 요청에는 바로 고치지 않는다. `.claude/skills/talk-review/references/drafts.md`(키트 루트 기준)대로 시안 2–3개를 복사본에서 만들어 비교 그림으로 보인다. 원본은 발표자가 시안 하나를 고른 뒤에만 고친다.
- 색을 바꾸라는 지적은 발표 폴더에서 `build/py build/theme.py set primary=#RRGGBB`나 `build/py build/theme.py preset <이름>`으로 고친다(키 목록은 `frame.md`). 우상단 사각형을 빼라면 `build/py build/theme.py set square=off`다. 로고와 마스코트는 `composition/assets/`의 `logo.*`, `mascot.*`, `mascot-closing.*` 파일이다. 앞으로 만들 모든 발표에 쓰려면 키트 루트에서 `./talk brand set ...`으로 정하고, 그 brand를 이 발표에 다시 입히려면 `./talk brand apply <발표>`를 돌린다(`brand/README.md`).

## 4. 확인한다

- `./build.sh`, `./check.sh`로 `HARNESS: PASS`를 확인한다.
- 바뀐 장의 `audit/slide-NN.png`를 열어 본다. 클릭이 바뀐 장은 `node build/harness/hold-shots.mjs dist/<덱>.html audit/holds <sceneId>`로 hold마다 본다.

## 5. 기록하고 보고한다

- 지적이 이 장을 넘어서는 취향이면(예: "제목 위 작은 글씨는 어느 장에도 두지 마") `frame.md` 본문 끝 `## 이 덱의 결정` 절에 날짜와 함께 적는다. 모든 발표에 쓸 규칙이면 `README.md` `## 키트에 제안` 절에도 적는다.
- 보고: 고친 장(화면 번호와 `sceneId`), HARNESS 결과, 확인한 그림 경로, 남은 것. 발표자의 언어로 짧게 쓴다.
