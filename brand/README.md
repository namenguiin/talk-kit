# brand: 내 색, 로고, 마스코트

여기 둔 파일은 `./talk new`가 새 발표에 입힌다. 이 폴더의 파일은 git에 들어가지 않는다(이 README만 들어간다). 그래서 `./talk update`로 키트를 새로 받아도 그대로 남는다. 이미 만든 발표는 바뀌지 않는다.

| 파일 | 쓰는 곳 |
|---|---|
| `colors.json` | 덱 색. 예: `{"primary": "#0B6E4F", "accent": "#C8553D"}` |
| `logo.svg`, `logo.png`, `logo.webp` 중 하나 | 끝 장을 뺀 모든 장 좌하단의 작은 로고(절 오프너에서는 흰 바탕 위), 끝 장의 큰 로고 카드. 없으면 로고 자리가 없고 끝 장에는 마무리 말만 가운데 둔다 |
| `mascot.png`나 `mascot.webp` | 표지 우하단 그림(높이 470 px, 폭은 600 px까지) |
| `mascot-closing.png`나 `mascot-closing.webp` | 끝 장 우하단 그림 |

로고 크기는 파일의 가로세로 비율(SVG는 viewBox, PNG와 WebP는 이미지 크기)에서 정해진다. 넓은 글자 로고와 세로로 긴 엠블럼 모두 된다. 마스코트를 쓰지 않을 발표는 그 발표의 `talk.json`에서 `"mascot": false`로 끈다.

## 색

- 기본 키는 `primary`, `accent`, `ink`, `muted`, `line`, `silver`, `gold`, `teal`, `yellow`, `paper`다. 뜻은 `template/frame.md` 본문에 있다.
- `primary`는 절 오프너와 표지의 배경, 강조할 숫자 하나, note 콜아웃이다. 오프너의 흰 글씨가 읽혀야 하므로 진한 색을 고른다.
- `accent`는 장마다 하나뿐인 경고나 강조, 오프너의 테두리 사각형, important 콜아웃이다.
- 연한 바탕색(`tint-blue`, `tint-red`, `tint-teal`, `tint-yellow`, `tint-gold`)과 글자용 진한 색(`teal-ink`, `yellow-ink`, `gold-ink`)은 적지 않으면 기본 키에서 계산된다. 이름의 blue와 red는 역할 이름이다. `tint-blue`는 `primary`의 연한 색이고 `tint-red`는 `accent`의 연한 색이다.
- `./talk new`는 발표 폴더 안에서 `build/py build/theme.py set primary=... accent=...`를 돌려 그 발표의 `frame.md`를 고친다. 흰 글씨와 `primary`의 대비가 4.5:1보다 낮거나 `primary`, `accent`와 흰 바탕의 대비가 3:1보다 낮으면 경고를 낸다.

## 이미 만든 발표에 입히기

발표 폴더에서 색은 `build/py build/theme.py set primary=#0B6E4F`로 바꾼다. 지금 색은 `build/py build/theme.py show`로 본다. 로고와 마스코트는 같은 이름으로 `composition/assets/`에 복사한다. 그다음 `./build.sh`와 `./check.sh`를 돌린다. 에이전트에게 "우리 학교 색과 로고로 바꿔줘"라고 하고 파일 경로를 줘도 된다.

## 남의 로고와 캐릭터

학교 로고, 랩 로고, 학교 캐릭터에는 대개 저작권과 상표권이 있다. 자기 발표에 쓸 때는 그 기관의 사용 규정을 따른다. 이 폴더의 파일은 git에 들어가지 않으므로, 키트를 다시 공유해도 같이 가지 않는다.
