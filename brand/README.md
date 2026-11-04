# brand: 내 학교·랩 색, 로고, 마스코트

여기 둔 설정은 `./talk new`가 새 발표에 입힌다. 이 폴더의 파일은 git에 들어가지 않는다(이 README만 들어간다). 그래서 `./talk update`로 키트를 새로 받아도 남는다. 이미 만든 발표는 `./talk brand apply <발표>`로 입힐 때만 바뀐다.

파일을 손으로 만들지 말고 `./talk brand`를 쓴다. 값과 파일을 검사하고, 대비가 모자라면 경고한다.

| 명령 | 하는 일 |
|---|---|
| `./talk brand` | 지금 설정을 보인다. 아직 정하지 않았으면 "설정 전"이라고 한다 |
| `./talk brand presets` | 색 프리셋 목록: slate(기본), navy, forest, violet. 그림은 `examples/themes.png` |
| `./talk brand set --preset navy` | 프리셋을 고른다. 같은 호출에 색을 주지 않으면 전에 준 색은 지운다 |
| `./talk brand set primary=#0B6E4F accent=#C8553D` | 색을 정한다. 프리셋 위에 덮인다. 다른 색 키도 된다(아래). `primary=none`은 그 색을 프리셋 값으로 되돌린다 |
| `./talk brand set --logo <파일>` | 로고. svg, png, webp, jpg(png로 바꿔 저장한다). `none`이면 뺀다 |
| `./talk brand set --mascot <파일>`, `--mascot-closing <파일>` | 표지 마스코트, 끝 장 마스코트. png, webp, jpg |
| `./talk brand set --square off` | 표지와 절 오프너, 모든 장 우상단의 테두리 사각형을 끈다(`on`으로 다시 켠다) |
| `./talk brand set --source "<주소>"` | 색을 가져온 곳(학교 UI 가이드 주소 등)을 적어 둔다 |
| `./talk brand preview [--preset 이름]` | 예시 덱을 `talks/_brand-preview/`에 만들어 검사한다. `audit/contact-sheet.png`를 본다 |
| `./talk brand apply <발표>` | 이미 만든 발표에 지금 brand를 입히고 다시 빌드한다 |
| `./talk brand reset` | 설정과 로고·마스코트 파일을 지운다. 새 발표는 기본 프리셋으로 돌아간다 |

## 파일

- `brand.json`: `{"preset": "slate", "colors": {"primary": "#0B6E4F", "accent": "#C8553D"}, "square": true, "source": "..."}`. `./talk brand set`이 쓴다.
- `logo.svg`, `logo.png`, `logo.webp` 중 하나: 끝 장을 뺀 모든 장 좌하단의 작은 로고(절 오프너에서는 흰 바탕 위), 끝 장의 큰 로고 카드. 없으면 로고 자리가 없고 끝 장에는 마무리 말만 가운데 둔다.
- `mascot.png`나 `mascot.webp`: 표지 우하단 그림(높이 470 px, 폭은 600 px까지).
- `mascot-closing.png`나 `mascot-closing.webp`: 끝 장 우하단 그림.

로고 크기는 파일의 가로세로 비율(SVG는 viewBox, PNG와 WebP는 이미지 크기)에서 정해진다. 넓은 글자 로고와 세로로 긴 엠블럼 모두 된다. 마스코트는 배경이 투명한 png나 webp가 좋다. 마스코트를 쓰지 않을 발표는 그 발표의 `talk.json`에서 `"mascot": false`로 끈다.

## 학교 색 고르기

- 학교나 기관의 공식 UI(브랜드) 가이드에서 hex 코드를 가져온다. 가이드 주소는 `--source`로 남긴다.
- `primary`는 표지와 절 오프너의 배경, 강조할 숫자 하나, note 콜아웃, 그림의 주 곡선이다. 흰 글씨가 그 위에 얹히니 진한 색을 고른다. 흰 글씨 대비는 4.5:1 이상이어야 한다.
- `accent`는 장마다 하나뿐인 경고나 강조, 테두리 사각형, important 콜아웃이다. 흰 바탕에서 3:1 이상이어야 큰 글자와 선이 보인다.
- 대표색이 밝은 색(노랑, 하늘색, 연두)이면 primary로 쓰지 않는다. 진한 보조색을 primary로 둔다. 밝은 대표색은 accent로 쓰되, 흰 바탕 대비가 모자라면 같은 색 계열의 진한 색을 쓴다.
- 다른 색 키(`teal`, `yellow`, `gold`, `silver`, `ink`, `muted`, `line`, `paper`)도 `set`으로 바꿀 수 있다. `teal`은 표지의 이탤릭 부제와 tip 콜아웃, `yellow`는 warning 콜아웃, `gold`는 question과 caution 콜아웃, `silver`는 맥락 막대와 비활성 도형이다. 이름은 기본 색에서 왔고 역할은 `template/frame.md` 본문에 있다.
- 연한 바탕색(`tint-*`)과 콜아웃 이름표의 진한 색(`*-ink`)은 바탕 색에서 계산된다.

## 남의 로고와 캐릭터

학교 로고, 랩 로고, 학교 캐릭터에는 대개 저작권과 상표권이 있다. 자기 발표에 쓸 때는 그 기관의 사용 규정을 따른다. 이 폴더의 파일은 git에 들어가지 않으므로, 키트를 다시 공유해도 같이 가지 않는다.
