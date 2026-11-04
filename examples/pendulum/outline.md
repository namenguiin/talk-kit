# 목차 (빌드 명세)

- 발표: Lab meeting, 2026-11-09, 8분 · 장 수: 내용 7장(화면 13장)
- 승인: 2026-11-04 (발표자가 승인한 것으로 보라고 지시했다)
- 덱 원본은 `build/deck.py`, 시각 규칙은 `frame.md`, 결정의 원본은 `brief.md`다.
- 틀은 다섯 개다: opener(절 오프너), figure(그림 하나), statement(큰 숫자 1–3개), compare(두세 열), equation(식 한두 개). 표지는 title_card, 끝은 closing_card다.
- 제목은 한 줄(10단어 이하)이다. 화면 글은 talk.json `lang`의 언어, 노트는 `notes_lang`의 언어다.
- 시간: 앞뒤 장 40초, `setup` 1:00, `decay` 0:50, `semilog` 1:00, `fit` 1:00, `vane` 1:00, `cut` 1:10, `next` 1:00. 합계 7:40이다.

| # | sceneId | 틀 | 제목 (한 줄) | 주장 한 문장 | 화면과 클릭 순서 | 근거 (파일·쪽) |
|---|---|---|---|---|---|---|
| 1 | title | title_card | (표지) | 오늘의 주제와 발표자를 밝힌다 | talk.json의 "Lab meeting, 9 Nov 2026", 주제 줄, 이름, 소속 | talk.json |
| 2 | outline | statement | Outline | 오늘은 세 절이다 | 절 번호와 이름 셋: 01 Setup, 02 Decay, 03 Vane and next steps | brief.md 뼈대 |
| 3 | sec01 | opener | Setup | | 절 오프너 | |
| 4 | setup | figure | One pendulum with a paper vane | 1.0 m 진자에 종이 날개를 달고 공기 중에서 흔들어 카메라로 봉우리를 읽었다 | 콜아웃이 있는 틀(1680×500). 다시 그린 모식도다. 진입: 멈춘 진자(받침, 끈, 쇠추, 추 위의 종이 날개)와 라벨 `1.0 m`, `200 g steel bob`, `paper vane`, `schematic`. 클릭 1: 추가 옆으로 당겨지고 점선 호와 `10 cm release`가 나온다. 클릭 2: 진자 오른쪽에 카메라 그림과 `60 fps camera`가 나오고 호의 끝에 봉우리 점이 찍힌다. 클릭 3: question 콜아웃 "How fast does the vane damp the swing?". 그림이 본문 폭을 채운다. 조각 10개, 단어 30개에 꼭 맞는다 | log.md 3–4행 |
| 5 | sec02 | opener | Decay | | 절 오프너 | |
| 6 | decay | figure | The swing shrinks from 10 cm to 0.08 cm | 60 s 동안 진폭이 약 120분의 1로 줄었다 | 콜아웃 없음(1680×690). 선형 축: y 이름 `amplitude (cm)`, 눈금 0, 10. x 이름 `time (s)`, 눈금 0, 30, 60. 진입: 축, 그다음 `decay.csv`의 31개 점이 왼쪽부터 차례로 나오고 라벨 `31 peaks, synthetic test data`. 클릭 1: 곡선 10.0 exp(−t/12.5)가 그려지고 곡선 옆에 라벨 `exponential fit`. 조각 10개 | decay.csv 전체, log.md 6행 |
| 7 | semilog | figure | On a log axis the decay is a straight line | 봉우리 31개가 모두 지수 하나에서 4 % 안에 든다 | 콜아웃 없음(1680×690). `decay`와 같은 데이터, 같은 색이다. y는 로그 눈금(`figs.lin`을 log10 값에 쓴다, 범위 0.05–20 cm)이고 이름 `amplitude (cm)`, 눈금 10, 1, 0.1. x 이름 `time (s)`, 눈금 0, 30, 60. 진입: 축과 점. 클릭 1: 같은 적합이 직선으로 그려진다. 클릭 2: 한 `<text>`의 두 줄 라벨 `all 31 peaks within 4 %`와 `synthetic test data`(`<tspan>`). 조각 10개 | decay.csv, log.md 6행, build/fit_decay.py |
| 8 | fit | equation | Two numbers sum up the decay | 적합에서 τ = 12.5 ± 0.4 s가 나오고 여기서 Q = 19.6이 나온다 | 콜아웃 없음. 진입: 왼쪽 식. 머리 "Decay time", 풀이 "all 31 peaks fitted", 스케치(지수 곡선과 t = τ의 1/e 점선, 글자 없음), 식 두 줄 `A(t)=A_0\,e^{-t/\tau}`와 `\tau=12.5\pm0.4\ \mathrm{s}`. 클릭 1: 오른쪽 식. 머리 "Quality factor", 풀이 "frequency 0.50 Hz", 스케치(주기마다 0.85배로 주는 막대, 글자 없음), 식 두 줄 `Q=\pi f\tau`와 `Q=19.6` | log.md 5–7행 |
| 9 | sec03 | opener | Vane and next steps | | 절 오프너 | |
| 10 | vane | figure | The vane bends after about 40 s | 40 s 뒤 봉우리 10개가 적합에 들어 있고, 로그는 이들이 치우쳤을 수 있다고 적었다 | 콜아웃 없음(1680×690). `semilog`의 그림을 같은 자리, 같은 축으로 다시 띄운다. 진입: 점과 적합선. 클릭 1: 40–60 s 영역에 `LINE` 바탕, 40 s에 `RED` 점선, 뒤 10개 점이 `RED`로 바뀐다(`fillc`). 클릭 2: 한 `<text>`의 두 줄 라벨 `10 of 31 peaks after 40 s`와 `synthetic test data`(`<tspan>`). 조각 10개 | log.md 8행, decay.csv |
| 11 | cut | figure | Late peaks barely move the decay time | 늦은 봉우리를 빼거나 따로 맞춰도 τ는 보고값의 ±0.4 s 안에 있다 | 콜아웃 없음(1680×690). x축 하나의 수직선 그림이다. 이름 `refit decay time (s)`, 눈금 12, 12.5, 13. 진입: 축과 12.1–12.9 s의 `LINE` 띠, 라벨 `reported: 12.5 ± 0.4 s`. 클릭 1: 첫 줄 점(`BLUE`)과 형식 오차 막대, 라벨 `all 31: 12.51`. 클릭 2: 둘째 줄(`BLUE`), `first 21: 12.45`. 클릭 3: 셋째 줄(`RED`), 한 `<text>`의 두 줄 라벨 `last 10: 12.59`와 `synthetic test data`(`<tspan>`). 값은 `fit_decay.loglin`으로 계산하고 손으로 쓰지 않는다. 조각 9개, 단어 30개 안이다 | build/fit_decay.py, decay.csv, log.md 6행 |
| 12 | next | compare | Next: a stiffer vane and three repeat runs | 런이 하나뿐이라 더 단단한 날개로 세 번 반복해 확인한다 | 두 열. 열 그림에는 글자를 넣지 않는다. 진입: 왼쪽 열(휜 날개와 곧은 날개 그림), 이름 "Stiffer vane", 풀이 "Stays flat past 40 s". 클릭 1: 오른쪽 열(겹친 감쇠 직선 세 개), 이름 "Three repeat runs", 풀이 "Spread of decay time". 클릭 2: question 콜아웃 "Should the fit stop at 40 s?". 단어 30개에 꼭 맞는다 | log.md 8행 |
| 13 | thanks | closing_card | (끝 장) | | 맺음말 "Thank you" | |

## 빌드 공통

- 그림 데이터는 `sources/decay.csv`에서 읽는다. `build/fit_decay.py`의 `load`, `loglin`, `split`을 `deck.py`에서 가져다 쓴다.
- `decay`, `semilog`, `vane`의 적합선은 로그의 값(A0 10.0, τ 12.5)으로 그린다. `cut`의 세 값만 재적합이다.
- `synthetic test data`는 `deck.py`의 상수 `DATA_TAG` 하나에서 나오게 한다. 빈 문자열이면 네 장에서 함께 사라진다(`brief.md` 열린 항목 1).
- 화면에 그리스 문자를 Lexend로 쓰지 않는다. 글에는 "decay time"을 쓰고, 기호는 TeX로 쓴다.
- 색 역할은 `brief.md` "색 역할"을 따르고 `frame.md` `## 이 덱의 결정`에 옮겨 적는다.
- 노트는 `brief.md` "노트에 넣을 것"을 빠짐없이 옮긴다. 대본은 쓰지 않는다.
- 글자 예산을 올리지 않는다. 발표자가 요청한 글이 아니다.
