# 목차 (빌드 명세)

- 발표: (행사, 날짜, 발표 시간) · 장 수: (예산 안)
- 승인: (발표자가 승인한 날짜. 승인 전에는 빌드(`talk-build`)를 하지 않는다)
- 덱 원본은 `build/deck.py`, 시각 규칙은 `frame.md`, 결정의 원본은 `brief.md`다.
- 틀은 다섯 개다: opener(절 오프너), figure(그림 하나), statement(큰 숫자 1–3개), compare(두세 열), equation(식 한두 개). 표지는 title_card, 끝은 closing_card다.
- 제목은 한 줄(10단어 이하)이다. 화면 글은 talk.json `lang`의 언어, 노트는 `notes_lang`의 언어다.

| # | sceneId | 틀 | 제목 (한 줄) | 주장 한 문장 | 화면과 클릭 순서 | 근거 (파일·쪽) |
|---|---|---|---|---|---|---|
| 1 | title | title_card | (표지) | | talk.json의 제목·행사·이름 | talk.json |
| 2 | outline | statement | Outline | 오늘의 절 | 절 번호와 이름 | |
