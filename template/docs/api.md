# 덱 엔진 API

`build/`의 엔진을 소스에서 옮겨 정리한다. 시그니처는 소스 그대로다. 디자인 규칙은 `design-rules.md`, 함정은 `pitfalls.md`에 있다. 12절 예시는 빌드와 검사를 실제로 통과했다.

## 1. 장 하나가 만들어지는 법

- `build/deck.py`의 `main()`이 장 순서를 정한다. 표지 `title_card`, 목차 `ST("outline", ...)`, 절마다 `section(k)`와 본문 장, 끝 장 `closing_card`를 차례로 부른다. 그다음 `attach_notes()`(7절), `add_logo(SLIDES)`, `build(...)`를 부른다.
- 틀 함수는 `slide()`로 `Slide`를 `SLIDES`에 넣는다. 장은 부른 순서대로 쌓인다.
- `holds`는 클릭 정지점이다. 값은 장 시작에서 잰 초다. 값은 오름차순이다. 첫 값은 0보다 크다.
- 장에 들어오면 `holds[0]`까지 재생하고 멈춘다. k번째 클릭은 `holds[k-1]`부터 `holds[k]`까지 재생한다.
- 장 안의 클릭 수는 `len(holds) - 1`이다. 마지막 hold에서 누르면 다음 장으로 간다.
- 요소의 시각 `t`도 장 시작에서 잰 초다. 길이 `d`를 빼면 3절 표의 기본값을 쓴다.
- 모든 움직임은 다음 hold 전에 끝나야 한다. hold와 같은 시각에 끝나거나 시작하는 것은 된다.
- 마지막 hold와 같거나 늦게 시작하는 움직임은 재생될 수 없다. 이것도 빌드를 멈춘다.
- 본문 틀의 제목은 0.1초부터 0.8초까지 올라온다. 그래서 첫 hold는 0.8 이상이다.
- 장 길이는 `holds[-1] + 0.5`(`TAIL`)를 정수 초로 올린 값이다. 장 경계가 정수 초라서 부동소수 겹침이 없다.
- 넘기면 그 구간을 1.3배속으로 다시 재생한다. 클릭 하나는 2.2초 안에 끝난다(`SPEED`, `MAXD`). 뒤로 가면 재생 없이 바로 보인다.

hold 검사(`_check_holds`)에 걸리면 빌드가 이렇게 멈춘다.

```
hold check failed (a step would stop these tweens half-way or never play them):
  charge: hold 3 at 4s stops rise 3.6-4.2s on <div class="co co-note">
```

마지막 hold에 시작하는 움직임은 `charge: rise starts at 4s, not before the last hold 4s, on <div class="co co-note">`로 나온다.

```python
def slide(id: str, label: str, body: str, holds: list[float],
          kicker: str = "", title: str = "", cite: str = "", part: str = "", cls: str = "") -> Slide:
def build(extra_css: str = "", title: str = "Talk", standalone: str = "", lang: str = "en") -> dict:
```

- `Slide`에서 쓸 필드는 `id`(sceneId), `label`(전체 보기와 발표자 창의 장 이름), `holds`, `notes`, `uncapped`다.
- `build()`는 `composition/index.html`과 `dist/<standalone>`을 쓴다. 돌려주는 dict의 `total`은 덱 전체 모션 길이(초)다.

## 2. 표지와 틀

```python
# clean_themes.py
def title_card(sid, title, event, who, affil, square=None, mascot=True):   # square=None: frame.md의 square 설정
def opener(sid, num, title, event="", who="", affil="", art="", square=None):
def closing_card(sid="thanks", mascot=True, text=None):
def add_logo(slides, skip=("thanks",)):   # 옛 이름 add_lab_logo도 된다
def figure(sid, title, svg, holds, cite, callout=None, th=PLAIN, sec="01", pg=""):
def statement(sid, title, items, holds, cite, callout=None, th=PLAIN, sec="01", pg=""):
def compare(sid, title, cols, holds, cite, callout=None, th=PLAIN, sec="01", pg=""):
def equation(sid, title, parts, holds, cite, callout=None, th=PLAIN, sec="01", pg=""):
# deck.py: th=TH(ECHO), cite="", pg=pg()를 채우는 감싸개
def F_(sid, title, fig, holds, callout=None, sec="01"):
def FW(sid, name, by, fig, holds, callout=None, sec="01"):   # 작품 하나를 소개하는 figure 장: 제목 = 작품 이름 + 회색 저자·연도
def ST(sid, title, items, holds, callout=None, sec="01"):
def CP(sid, title, cols, holds, callout=None, sec="01"):
def EQ(sid, title, parts, holds, callout=None, sec="01"):
def section(k):                                    # 절 k의 오프너를 만들고 그 Slide를 돌려준다
```

- 틀은 다섯 개다(opener, figure, statement, compare, equation). `title_card`와 `closing_card`는 opener의 변형이다.
- 본문 장은 감싸개로 만든다. `pg()`는 `len(SLIDES) + 1`, 곧 그 장의 화면 번호다. `cite=""`라서 출처 줄이 없다. `sec`는 제목 뒤의 흐린 절 번호("01")다. `""`이면 번호가 없다.
- 표지, 절 오프너, 끝 장의 holds는 `[1.9]`로 고정이다.
- `SECTIONS = [("01", "Background"), ...]`를 목차 장과 절 오프너가 같이 쓴다. `section(k)`는 sceneId가 `sec<번호>`인 오프너를 만들고 그 `Slide`를 돌려준다.
- 목차 장 항목 k는 `0.4 + 0.3k`초에 나와 0.8초 뒤 끝난다. 절이 다섯 개 이상이면 목차 `holds`를 늘린다.
- `closing_card`의 sid는 `"thanks"`로 둔다. CSS `#sc-thanks`와 `add_logo`의 `skip`이 이 이름을 쓴다.
- 표지의 마스코트, 작은 로고, 끝 장의 로고 카드는 `composition/assets/`에 파일이 있을 때만 나온다(13절).

| 틀 | 내용 인자 | 틀이 다는 움직임(초) |
|---|---|---|
| 본문 공통 | `title`(한 줄) | 제목 rise 0.1~0.8 |
| figure | `fig`: `fig(w, h)`가 SVG나 HTML 문자열을 돌려주는 함수, 또는 문자열 | 없음. 그림 안 요소가 단다 |
| statement | `items = [(num, lab, t)]`, 큰 숫자 1~3개 | 숫자 pop t~t+0.6, 라벨 fade t+0.3~t+0.8 |
| compare | `cols = [(svg, name, say, t)]`, 2~3열, `svg`는 520×300 비율 문자열 | 열 전체 rise t~t+0.6 |
| equation | `parts = [(heading, gloss, sketch_fn, tex_key, tex_src, t)]`, 식 1~2개 | 머리 rise t~t+0.6, 풀이 fade t+0.2~t+0.7, 식 rise t+1.2~t+1.8 |
| 콜아웃 | `callout = (kind, text, t)` | rise t~t+0.6 |

- equation의 스케치(`sketch_fn(w, h)`)에는 움직임이 없다. 둘째 식의 스케치도 진입부터 보인다. 클릭에 맞추려면 스케치 안 요소에 `a()`를 단다.
- compare의 그림은 열 폭에 맞춰 크기가 바뀐다. 그 안에 글자를 넣지 않는다.
- 그림 크기는 틀 상자(`th.content(callout)`)가 정한다. 그림 함수는 받은 `w, h`로 직접 그린다. SVG를 줄여 맞추면 글자가 30px 밑으로 내려간다.
- `ECHO`(덱 기본)와 `PLAIN`의 그림 상자는 `Box(120, 270, 1680, 690)`이다. 콜아웃이 있으면 `Box(120, 270, 1680, 500)`이다. 콜아웃은 y 790px에서 시작한다.
- 테마는 `Theme(key, box, box_co, wide=True, compact=False, square=SQUARE)`다. `BAND`, `RAIL`도 있지만 덱은 `ECHO`를 쓴다. 우상단 accent 사각형은 frame.md 머리말 `square:`를 따른다(기본 켜짐). 덱 전체에서 빼려면 `build/py build/theme.py set square=off`를 돌린다. 한 장만 빼려면 `opener(..., square=False)`나 `dataclasses.replace(ECHO, square=False)`를 그 장에 준다.
- 콜아웃 `kind`는 note(📝 primary), tip과 insight(💡 teal), warning(⚠️ yellow), important(❗ accent), caution(🔥 gold), question(❓ gold)이다. 괄호 안은 frame.md `colors`의 키다.
- 라벨 글은 `LABEL[kind]`다. `set_lang(lang)`이 talk.json `lang`에 맞춰 바꾼다(ko: 참고, 팁, 핵심, 주의, 중요, 경고, 질문).
- 콜아웃을 주면 그림 상자 높이가 처음부터 500px로 줄어든다. 콜아웃은 장당 하나, 한 줄, 15단어 이하다.

## 3. 움직임

```python
def a(preset: str, t: float, d: float | None = None, st: float | None = None, **extra) -> str:
def a2(preset: str, t: float, d: float | None = None, n: int = 2) -> str:
def a3(preset: str, t: float, d: float | None = None) -> str:
```

| 프리셋 | 하는 일 | 추가 인자(`data-*`) | 기본 길이 |
|---|---|---|---|
| `fade` / `out` | 투명도 0→1 / 1→0 | | 0.6 / 0.4 |
| `rise` / `drop` | 34px 아래 / 위에서 들어오며 나타남 | | 0.7 |
| `left` / `right` | 왼쪽 / 오른쪽 70px에서 들어옴 | | 0.7 |
| `pop` / `zoom` | 0.78배에서 튀어 커지며 / 1.14배에서 줄며 나타남 | | 0.6 / 0.8 |
| `wipe` / `wipeU` | 왼쪽부터 / 아래부터 드러남(clip-path) | | 0.9 |
| `barX` / `barY` | 가로 / 세로로 0에서 자람 | | 0.9 |
| `draw` | 선을 그림. 요소에 `pathLength="1"`과 `class="dr"` 필요 | `ease` | 1.1 |
| `undraw` | 그린 선을 지움 | | 0.8 |
| `fly` | (fx, fy)px 떨어진 곳, fs배에서 제자리로 옴 | `fx` `fy` `fs` | 1.0 |
| `shift` | (x0, y0)에서 (sx, sy)로 옮김 | `x0` `y0` `sx` `sy` `ease` | 1.2 |
| `dim` / `undim` | 투명도 1→dim / dim→1 | `dim`(0.25) | 0.5 |
| `pulse` | ps배로 커졌다 돌아옴 | `ps`(1.08) | 0.6 |
| `tint` / `fillc` / `bgc` | 글자색 / SVG fill / 배경색을 c0→c1 | `c0` `c1` | 0.5 |
| `spin` | r0°→r1° 등속 회전 | `r0`(0) `r1`(360) | 2.0 |
| `drift` | 제자리에서 (sx, sy)로 천천히 감 | `sx` `sy` | 2.0 |
| `count` | 숫자를 from→to로 셈. `fmt`는 int, plain, f1, f2, exp | `from` `to` `fmt` | 1.2 |
| `zoombox` | 중첩 svg의 viewBox를 vbK→vbK+1로 일정 배율로 옮김(`zoom_svg`가 만든다) | `vb0`~`vb5` | 1.4 |

- `a()`는 속성 문자열을 돌려준다. `**extra`는 `data-*`가 된다(`sx=120` → `data-sx="120"`). 이름의 `_`는 `-`로 바뀐다. `from`은 예약어라서 `**{"from": 0, "to": 60}`으로 넘긴다.
- 요소 하나에 움직임을 다섯 개까지 쌓는다. 첫째는 `a()`, k번째(2~5)는 `a2(..., n=k)`다. `a3()`은 `a2(..., n=3)`과 같다. `n`이 2~5 밖이면 `a2`가 `ValueError`로 빌드를 멈춘다.
- `data-*` 매개변수는 슬롯이 아니라 요소에 붙는다. 거리가 다른 `shift` 두 번은 `<g>`를 겹쳐 그룹마다 하나씩 준다.
- 요소는 첫 움직임 전까지 그 움직임의 시작 상태로 보인다. `fade`가 달린 요소는 그 시각까지 안 보인다. 움직임이 없는 요소는 진입부터 보인다.
- `st`(`data-st`)는 요소의 자식들을 st초 간격으로 차례로 움직인다. hold 검사는 끝 시각에 `st × (자식 수 - 1)`을 더한다. 같은 요소의 모든 슬롯에 걸린다.
- `ease`(`data-ease`)는 `shift`와 `draw`만 읽는다. 기본은 `power2.inOut`이다. `"none"`은 등속이다. 클릭을 넘어 이어지는 흐름은 등속 구간을 hold마다 이어 붙인다.
- `F_(...).uncapped = True`로 두면 그 장은 2.2초 상한 없이 1.3배속으로 재생한다. 한 클릭에 긴 연속 동작을 보일 때 쓴다.

```python
txt(x, y, "old", t=0.3, extra=" " + a2("out", 2.4))        # 0.3에 나오고 클릭 1 뒤 2.4에 사라진다
f'<g {a("shift", 2.5, 1.0, sx=300, ease="none")}>...</g>'   # 오른쪽으로 300px 등속 이동
```

## 4. 그림 도우미 (`build/figs.py`)

모든 함수는 그림 상자 좌표(px)의 문자열을 돌려준다. `t`를 받는 함수는 그 시각에 나타난다. `extra`는 앞에 공백을 둔 속성 문자열이다.

- `svg(w, h, inner)`: viewBox `0 0 w h`인 `<svg>`로 감싼다.
- `txt(x, y, s, t=None, anim="fade", d=None, anchor="start", fill=INK, size=32, weight=500, extra="")`: SVG 글자 한 줄을 놓는다.
- `sub(base, s, rest="", size=32)`: 아래 첨자(30px)가 붙은 글자열을 만든다. `txt`의 `s`로 넘긴다.
- `head_at(x2, y2, ang, col, width=3, head=16)`, `arrow(x1, y1, x2, y2, col, width=5, head=16)`: (x2, y2)에 ang(라디안) 방향의 열린 화살촉을 그린다. `arrow`는 선까지 그린다.
- `html_at(x, y, w, inner, cls="", t=None, anim="fade", d=None, h=None, style="")`: 그림 상자 안에 HTML div(`.at`)를 놓는다. `svg(...)` 뒤에 이어 붙인다.
- `lin(v0, v1, p0, p1)`: 값 v0~v1을 화면 p0~p1로 옮기는 함수를 돌려준다. y는 `lin(lo, hi, B, T)`로 뒤집는다.
- `poly(X, Y, xs, ys, col, width=4, dash="", extra="", opacity=None)`: 점들을 polyline으로 잇는다. None인 점은 건너뛴다.
- `axes(L, R, T, B, t, ext=24, yname=None, d=0.5, ywide=None, yfill=INK, xname=None)`: 화살촉 달린 축 둘, 세운 y 이름, x 이름을 그린다. `ywide`는 가장 넓은 y 눈금 글자다.
- `xtick(x, B, label, t, d=0.5, anchor="middle", extra="", fill=INK)`, `ytick(y, L, label, t, d=0.5, extra="", fill=INK, right=False)`: 눈금과 36px 숫자를 그린다. `right=True`는 오른쪽 축이다.
- `ylab_x(x_axis, wide=None, right=False)`, `yname_at(x, yc, s, t, d=0.5, fill=INK)`: `ylab_x`는 y 이름의 기준선 x를 돌려준다. `yname_at`은 축을 따라 세운 이름을 놓는다. 오른쪽 축 이름에 쓴다.
- `vline(x, y0, y1, t, col=INK, dash="8 8", width=2.5, d=0.5, extra="")`: 세로 점선을 그린다.
- `clip(L, T, R, B, inner, attrs="")`: inner를 플롯 사각형 안에서만 그린다. 움직임은 `attrs`로 안쪽 `<g>`에 단다.
- `zoom_svg(x, y, w, h, vbs, moves, inner, extra="")`: viewBox가 카메라 경로를 따르는 중첩 svg다. `moves = [(t, d), ...]`는 `len(vbs) - 1`개, 1~5개다.
- `rng(vals, fmt="{:.0f}")`는 최솟값과 최댓값을 이은 범위 글을 만든다. `spread(ys, gap, lo, hi)`는 라벨 y들을 순서를 지키며 gap 이상 벌린다.
- `tw(s, size, weight=500)`: 글자 폭(px)을 잰다. Pillow가 필요하다. 커닝 없이 글자마다 정수 px로 재서 Chrome과 몇 % 다르다. 제목(68px)은 Chrome보다 2~3% 넓게 잰다. 32px 안팎의 글, 특히 i, l, 마침표가 많은 글은 7%까지 좁게 잰다(`pitfalls.md` 끝 절).

```python
# figs.py. 값은 빌드 때 frame.md colors에서 읽는다(theme.PALETTE). 주석은 frame.md 키다.
PRIMARY, ACCENT, INK, MUTED, LINE, SILVER   # primary, accent, ink, muted, line, silver
GOLD, TEAL, YELLOW, PAPER                   # gold, teal, yellow, paper
TEAL_INK, GOLD_INK, YELLOW_INK              # teal-ink, gold-ink, yellow-ink
TINT_PRIMARY, TINT_ACCENT, TINT_TEAL, TINT_YELLOW, TINT_GOLD   # tint-primary, tint-accent, tint-teal, tint-yellow, tint-gold
BLUE, RED, TINT_BLUE, TINT_RED              # 옛 이름. PRIMARY, ACCENT, TINT_PRIMARY, TINT_ACCENT와 같은 값
```

- 색 상수는 빌드 때 frame.md `colors`에서 읽는다. 덱 코드에 hex를 쓰지 않고 이 상수를 쓴다. 그래야 `theme.py set`으로 바꾼 색이 그림에도 간다.
- `PRIMARY`와 `ACCENT`는 발표자 브랜드의 두 역할이다. 기본(slate 프리셋)은 회청색과 주홍이다. brand나 `theme.py`로 색을 바꾸면 상수의 값도 바뀐다. 옛 이름 `BLUE`, `RED`도 같은 값이다.
- 글자 색은 PRIMARY, ACCENT, INK, MUTED, PAPER만 된다. 나머지는 선, 채움, 콜아웃 색이다.
- SVG 글자 클래스는 `.lb`(32px, 500), `.lb.mu`(회색), `.vn`(52px, 700, 값 숫자), `.c`(가운데 맞춤), `.e`(끝 맞춤)다. `.dr`은 `draw`용이다.
- HTML 글자 클래스는 `.lb2`(32px)와 `.mu`·`.bl`·`.rd`, `.hd`(40px, 600)와 `.bl`·`.rd`다. 그림 안 큰 숫자는 `.st-n`, 그 밑 회색 줄은 `.st-l`이다.
- `class="cite"`는 출처 표시다. audit이 그 안의 글을 글자 예산에서 빼고 크기 하한을 20px로 둔다. 모양은 바꾸지 않는다. 장 아래 출처 줄(`slide(cite=...)`가 만드는 `footer.cite`)만 20px 회색으로 그려진다. 발표자가 요청한 장에만 쓴다.
- 엔진의 `.hl`(primary 글자), `.red`(accent 글자), `.b`(굵게)는 써도 된다. `.gold`(금색 글자), `.small`(28px), `slide(kicker=...)`(제목 위 머리말)는 검사에 걸린다(`pitfalls.md`).

## 5. 수식

```python
def tex(key: str, src: str) -> str:
def math_at(x, y, w, key, src, t, h=None, anim="rise", d=0.6, cls="", justify="center"):
def tex_svgs(formulas):
def place_tex(src, x, yc, ex, anchor="start"):
```

- `math_at`은 그림 상자에 HTML 식(`.math`)을 놓는다. SVG 안이 아니라 `svg(...)` 뒤에 이어 붙인다. 모든 `.math` 식은 1ex = 22px 한 배율을 쓴다.
- `tex_svgs({key: TeX})`는 `{key: <svg>}`를 바로 돌려준다. `place_tex`는 그 svg를 그림 SVG 안에 ex당 `ex`px로 놓고 `(markup, width)`를 돌려준다. 그림 속 큰 식과 기호에 쓴다.
- 키가 `i_`로 시작하면 인라인, 아니면 디스플레이로 그린다. 키는 영문자, 숫자, `_`만 쓴다. 키는 식마다 다르게 짓는다. 둘 중 하나라도 어기면 `tex()`가 빌드를 멈춘다.
- 그린 식은 `build/tex_cache.json`에 키와 TeX 원문으로 남는다. node(mathjax-full)는 새 키나 원문이 바뀐 키를 그릴 때만 필요하다.
- 화면의 `.math` 하나는 글자 조각 하나로 센다.

## 6. 그림 파일과 영상

- 그림과 영상은 `composition/assets/`에 두고 `assets/<파일>`로 부른다(`src`, `href`, CSS `url()`). 원본은 `sources/`에 남긴다.
- 단독 파일 빌드가 이 파일들을 data URI로 넣는다. 확장자는 `.png`, `.webp`, `.jpg`, `.jpeg`, `.gif`, `.svg`, `.mp4`가 된다. `.html`은 iframe `srcdoc`으로 들어간다. 다른 확장자는 빌드를 멈춘다. 사진은 `.webp`가 가볍다.
- `assets/`나 `fonts/` 밖을 가리키는 경로가 남으면 `standalone: still points at files`로 멈춘다. `<a href="https://...">` 링크는 그대로 둔다.
- 모든 장에 되풀이하는 그림은 `<img>` 대신 CSS 배경으로 넣는다. 작은 로고가 이렇게 한다.

```python
def run_fig(w, h):   # 영상: 정지 그림 위에 겹친다
    inner = ('<img class="live-poster" src="assets/run.webp" alt="">'
             '<video class="live" id="run-video" src="assets/run.mp4" muted playsinline preload="auto" data-start="0">'
             '</video><button class="live-ctl"></button>')
    return html_at(0, 0, w, inner, cls="cam", h=h)
```

- hyperframes lint는 `<video>`마다 `id`와 `data-start`를 요구한다. 없으면 `media_missing_data_start`, `media_missing_id` 오류로 검사가 FAIL이다.
- 청중 창만 재생한다. 발표자 창, 미리보기, 전체 보기는 `video.live`, `iframe.live`, `.live-ctl`을 지우고 정지 그림을 보인다.
- 영상은 저절로 돌지 않는다. `.live-ctl`을 누르면 돌고 `.cam`을 누르면 멈춘다. 재생 중에는 `.cam`에 `playing` 클래스가 붙고 단추가 숨는다. 장을 드나들면 처음으로 감긴다.
- 재생 단추의 모양은 `clean_themes.py` CSS에 있다. 가운데 둥근 단추이고, ink 60% 바탕에 흰 삼각형이다.
- `iframe.live` 페이지는 장에 들어오고 나갈 때 `{source: "hf-deck", type: "visible", on}` 메시지를 받는다. 페이지가 keydown마다 `{source: "gs3d", type: "keydown", key, code}`를 `parent`에 보내면 페이지 안을 누른 뒤에도 덱 키가 먹는다.
- 영상이나 단추 위를 덮는 SVG 층에는 `pointer-events:none`을 준다.

## 7. 노트 (`notes.md`)

- 장마다 `## <sceneId>` 절이 하나씩 있다. 절은 장 순서를 따른다. 첫 절 앞의 글은 읽지 않는다. `## `로 시작하는 줄은 새 절이 되므로 노트 안에 쓰지 않는다.
- 장마다 절이 있어야 하고 절마다 장이 있어야 한다. 아니면 빌드가 `no section for slide 'x'`나 `section 'x' matches no slide`로 멈춘다.
- 절은 대본, `---` 줄, 준비 메모 순서다. 발표자 창에는 `---` 위만 보인다. 빈 절도 된다.
- 기본은 `---` 아래 메모만 `talk.json` `notes_lang`으로 쓴다. 대본은 요청받은 장에만 쓴다.
- `▶` 단서는 선택이다. 대본에 하나라도 있으면 클릭 수 + 1개를 쓴다(마지막 장은 클릭 수만큼).
- 클릭 단서는 `▶ click: <나타나는 것>`이다. 마지막 단서는 대본 맨 끝의 `▶`나 `▶ next slide`다.
- `{name}`은 숫자 자리다. `note_values()`가 `{name: (text, what it is)}`로 값을 준다. 없는 이름은 빌드를 멈춘다. 숫자 자리는 대본(`---` 위)에서만 읽으므로 준비 메모에는 TeX 중괄호를 써도 된다.

```markdown
## charge

곡선이 다 그려진 뒤 말을 시작한다.
▶ click: 95% 점
▶ click: 콜아웃
▶

---
준비 메모: 출처 파일과 쪽, 숫자의 조건, 예상 질문.
```

단서 수가 틀리면 `[charge] 2 "▶" cue(s), but the slide needs 3: 2 click(s) + 1 for the next slide`로 멈춘다.

## 8. 예산과 예외 (`frame.md` 머리말)

```yaml
budget:
  words: 30
  pieces: 10
  title-words: 10
  title-lines: 1      # 빼면 1
budget-scenes:
  charge: words 40, pieces 12
text-exceptions:
  op-event: teal
```

- `budget`은 덱 전체 한도다. `budget-scenes`는 장 하나만 올린다. 키는 `words`, `pieces`, `title-words`만 된다. 발표자가 그 글을 요청한 장에만 쓴다. 이유는 frame.md 본문에 적는다.
- `text-exceptions`는 `<클래스>: <colors 이름>`이다. 그 클래스 안의 글자는 그 색을 써도 된다. 템플릿은 표지 행사 줄(`op-event`)의 teal만 허용한다.
- 단어는 영문자, 숫자, 한글이 든 낱말이다. 조각은 따로 떨어진 글자 덩어리 수에 보이는 `.math` 수를 더한 값이다. 부모가 직접 글을 가지면 그 안의 `<tspan>`과 인라인 `<span>`은 부모 조각에 합쳐진다. 콜아웃 하나는 조각 3개(이모지, 라벨, 본문)다.
- `.cite`와 `.pgno`는 단어와 조각에서 빠진다. 둘의 크기 하한은 20px다. 마지막 hold에서 사라진 요소는 세지 않는다.

`audit.mjs`는 장마다 마지막 hold 화면 하나만 보고 아래를 검사한다. 중간 hold는 hold-shots로 직접 본다.

1. `lang`이 en이면 `lang="ko"` 요소 밖의 한글.
2. 단어, 조각, 제목 단어 수 한도와 제목 줄 수(`title-lines`).
3. 그림 svg 틀 밖으로 잘린 SVG 글자.
4. 콜아웃: 장당 1개, 15단어 이하, 한 줄.
5. 제목 위, 같은 열에 있고 제목의 60%보다 작은 글자.
6. 30px 미만 글자. `.cite`와 `.pgno` 안의 글은 20px 미만일 때만 잡는다.
7. 글자 색: primary, accent, ink, muted, paper. 콜아웃 라벨은 teal-ink, yellow-ink, gold-ink도 된다.
8. 안전 영역: 글자 상자가 x 60~1860, y 30~1060 안.
9. 칠한 색: SVG fill과 stroke, HTML 배경과 테두리가 frame.md `colors` 안(`.math` 안은 빼고).
10. 페이지 오류 0개, 글꼴 로드.

## 9. talk.json과 표지

| 필드 | 쓰임 |
|---|---|
| `type` | `"lab-meeting"`이면 표지 제목이 `"<event>, <날짜>"`, teal 줄이 `topic`이다. 그 밖은 제목이 `title`, teal 줄이 `"<event>, <날짜>"`(event가 없으면 날짜)다 |
| `date` | `YYYY-MM-DD`. en은 `9 Nov 2026`, ko는 `2026년 11월 9일`로 찍힌다 |
| `event`, `title`, `topic` | 표지 글. `title`의 `"\n"`은 줄바꿈이다 |
| `lang`, `notes_lang` | 화면 글 언어(`en`이나 `ko`, `LABEL`과 검사의 한글 규칙)와 노트 언어(deck.py는 읽지 않는다) |
| `presenter` | `name`, `name_ko`, `affiliation`, `affiliation_ko` |
| `authors` | `[{"name": ..., "name_ko": ...}]`. 표지에서 발표자 이름 뒤에 붙는다 |
| `mascot` | `composition/assets/`의 마스코트 파일을 표지와 끝 장에 쓸지(기본 true). 파일이 없으면 상관없다 |
| `kit` | `path`는 node_modules 링크와 `.venv` python을 찾는 키트 폴더, `version`은 만든 때의 키트 커밋 |

- deck.py의 `_cover()`가 `TITLE, EVENT`를, `_people()`이 `WHO, AFFIL`을 만든다. `WHO`는 발표자와 authors 이름을 쉼표로 잇는다. `AFFIL`은 발표자 소속만 쓴다.
- ko 덱이면 `name_ko`와 `affiliation_ko`를 쓴다. 둘은 `<span lang="ko">`로 감싼다.
- 단독 파일 이름은 덱 폴더 이름(공백은 `_`)에 `.html`을 붙인 것이다.

## 10. 명령

| 명령 | 하는 일 |
|---|---|
| `./build.sh` | deck.py를 돌려 `composition/index.html`과 `dist/<폴더>.html`을 쓴다. 성공하면 `{'slides': ..., 'total': ..., 'bytes': ..., 'standalone': 'dist/<폴더>.html (1.1 MB)'}` 꼴의 한 줄이 나온다 |
| `./check.sh` | 하네스를 돌린다. 끝 줄이 `HARNESS: PASS` 또는 `FAIL`이다. `audit/slide-NN.png`, `audit/contact-sheet.png`, `audit/audit.json`을 쓴다 |
| `bash build/harness/audit.sh [덱 폴더]` | check.sh가 부르는 것이다. design.md lint, hyperframes lint, hyperframes check, audit.mjs 순서다 |
| `./edit.command` | 리허설. 편집 서버(127.0.0.1:3140~3159)를 띄우고 Chrome으로 연다. 발표자 창(P)에서 E로 노트를 고친다. ⌘+Enter로 저장하면 notes.md가 바뀌고 덱을 다시 빌드한다 |
| `build/py build/theme.py show` | 팔레트를 보인다. 파생 키는 어느 키에서 어떻게 나오는지도 보인다(13절) |
| `build/py build/theme.py set primary=#0B6E4F accent=#C8553D` | frame.md `colors`의 그 줄과 거기서 나오는 파생 키를 고친다. `square=on`과 `square=off`도 받는다 |
| `build/py build/theme.py presets`, `preset navy` | 색 프리셋(`build/themes.json`)을 보이고, 고른 프리셋의 바탕 키를 모두 `set`한다 |
| `node build/harness/hold-shots.mjs <dist html> <outdir> <sceneId>...` | 장의 hold마다 `<NN>-<sceneId>-h<k>.png`를 찍는다 |
| `node build/harness/presenter-shot.mjs <dist html> <out.png> [단계 수]` | 단독 파일에서 P로 발표자 창을 열고, 단계 수만큼 → 를 누른 뒤 발표자 창을 찍는다. 장 이름, 번호, 노트 앞부분을 JSON으로 찍는다 |
| `node build/harness/record-demo.mjs <dist html> <outdir> <sceneId>...` | 청중 화면을 녹화해 `<outdir>/demo.mp4`를 쓴다(ffmpeg 필요). 장마다 진입과 클릭을 차례로 재생한다. 클릭 0.25초 뒤의 timeline 시각을 JSON으로 찍는다. 그 값이 두 hold 사이면 모션이 재생된 것이다 |
| `build/py build/harness/draft-compare.py spec.json` | 시안 비교 그림을 만든다. Pillow가 있는 키트 python으로 돈다. 절차는 키트 루트의 `.claude/skills/talk-review/references/drafts.md`에 있다 |

## 11. 단독 파일 키 (`dist/*.html`)

- 다음 단계는 → ↓ Space Enter PageDown이다. 이전 단계는 ← ↑ Backspace PageUp이다. Home과 End는 덱의 첫 단계와 마지막 단계다.
- P나 S는 발표자 창(노트, 시계, 지금과 다음 화면)을 연다. O는 전체 보기, F는 전체 화면, B나 `.`은 검은 화면이다.
- 장 번호를 치고 Enter를 누르면 그 장의 마지막 단계로 간다. 발표자 창의 R은 경과 시간을 0으로 돌린다. E는 노트를 편집한다. 편집은 edit.command로 열었을 때만 된다.
- 주소 끝 `#N`은 N번째 단계로 연다. 장 번호가 아니라 덱 전체 hold를 센 번호다.
- 한글 입력기가 켜져 있어도 글자 키는 물리 키로 읽는다.

## 12. 예시: 그려지는 그래프, 클릭 1의 숫자, 클릭 2의 콜아웃

```python
CHARGE_HOLDS = [2.2, 3.1, 4.0]   # entry, click 1, click 2

def charge_fig(w, h):            # with a callout the box is 1680 x 500
    import math  # noqa: PLC0415
    L, R, T, B = 200, w - 120, 60, h - 140
    X, Y = lin(0, 10, L, R), lin(0, 1, B, T)
    xs = [i / 10 for i in range(101)]
    curve = poly(X, Y, xs, [1 - math.exp(-x / 3) for x in xs], BLUE, width=5,
                 extra=' pathLength="1" class="dr" ' + a("draw", 0.6, 1.4))          # 0.6-2.0 s
    o = [axes(L, R, T, B, 0.2, yname="charge", ywide="1", xname="time (s)"),        # 0.2-0.7 s
         xtick(X(0), B, "0", 0.2), xtick(X(10), B, "10", 0.2),
         ytick(Y(1), L, "1", 0.2), curve,
         f'<circle cx="{X(9):.1f}" cy="{Y(0.95):.1f}" r="12" fill="{RED}" {a("pop", 2.3)}/>',  # 2.3-2.9 s
         txt(X(9) - 24, Y(0.95) + 90, "95%", t=2.3, anim="pop", anchor="end", fill=RED, size=52, weight=700)]
    return svg(w, h, "".join(o))

# in main(), inside section 01
F_("charge", "Charging takes three time constants", charge_fig, holds=CHARGE_HOLDS,
   callout=("note", "Read the value after nine seconds.", 3.2), sec="01")        # 3.2-3.8 s
```

`notes.md`에는 장 순서 자리에 `## charge` 절을 넣는다(`---` 아래 메모 한 줄).

- 진입: 제목(0.1~0.8), 축(0.2~0.7), 곡선(0.6~2.0)이 모두 첫 hold 2.2 전에 끝난다.
- 클릭 1: 점과 95%가 2.3~2.9에 튀어나와 hold 3.1 전에 끝난다.
- 클릭 2: 콜아웃이 3.2~3.8에 올라와 마지막 hold 4.0 전에 끝난다. 장 길이는 4.5를 올린 5초다.
- 조각은 제목 1, 축 이름 2, 눈금 3, 95% 1, 콜아웃 3으로 한도 10에 꼭 맞는다. y축 "0" 눈금을 더하면 11이 되어 FAIL이다.

## 13. 색과 로고 (`build/theme.py`, `composition/assets/`)

- 슬라이드의 모든 색은 frame.md 머리말 `colors`에서 나온다. `build/theme.py`가 빌드할 때 그 블록을 줄 단위로 읽는다. PyYAML은 쓰지 않는다.
- 색 줄은 두 칸 들여 `key: "#RRGGBB"` 꼴로 쓴다. 블록 안에 빈 줄을 두지 않는다. 꼴이 틀리거나 키가 빠지면 빌드가 그 줄이나 키를 대며 멈춘다.
- engine.py는 키마다 CSS 변수 `--<key>`와 `--<key>-rgb`(예: `51, 65, 85`)를 만든다. 반투명 색은 `rgba(var(--paper-rgb), 0.13)`처럼 쓴다.
- 옛 CSS 이름도 된다. `--blue`와 `--blue2`는 `--primary`, `--red`는 `--accent`, `--tint-blue`와 `--soft`는 `--tint-primary`, `--tint-red`는 `--tint-accent`, `--gray`는 `--muted`다.
- 엔진의 `.hl`, `.kicker`, `.rule`은 `--hl`을 쓴다. 기본은 primary이고, `slide(part="p2")`인 장에서는 teal이다. 전에는 이 변수 이름이 `--accent`였다. 이제 `--accent`는 frame.md accent다.
- clean_themes.py `CALLOUTS`와 figs.py 색 상수(4절)도 같은 팔레트를 쓴다.

```bash
build/py build/theme.py show
build/py build/theme.py set primary=#0B6E4F accent=#C8553D
build/py build/theme.py set square=off
build/py build/theme.py presets
build/py build/theme.py preset navy
```

- `set`은 준 키의 줄만 고친다. 값이 바뀐 키에서 나오는 파생 키도 다시 계산해 고친다. 같은 호출에서 파생 키를 직접 주면 그 값을 쓴다.
- 파생 규칙은 둘이다. tint는 바탕 색을 흰색 쪽으로 90% 섞는다. 채널마다 c + 0.9 (255 − c)를 계산해 가장 가까운 정수로 반올림하고, 반이면 짝수로 간다. ink는 바탕 색의 HSL 밝기를 0.005씩 낮춰 자기 tint 위에서 4.5:1이 되는 첫 색이다.

| 파생 키 | 바탕 키 | 규칙 |
|---|---|---|
| `tint-primary`, `tint-accent` | primary, accent | tint |
| `tint-teal`, `tint-yellow`, `tint-gold` | teal, yellow, gold | tint |
| `teal-ink`, `yellow-ink`, `gold-ink` | teal, yellow, gold | ink (각자의 tint 위) |

- 기본 파생 키 여덟 개는 모두 이 규칙으로 계산한 값이다(`theme.derive`). 바탕 키를 바꿀 때 규칙으로 다시 계산한다.
- 흰 글자가 primary 위에서 4.5:1 미만이면 경고한다. primary나 accent가 흰 바탕에서 3:1 미만이어도 경고한다. 경고가 나도 파일은 고치고 0으로 끝난다.
- 모르는 키나 `#RRGGBB`가 아닌 값을 주면 아무것도 고치지 않고 2로 끝난다.
- 프리셋은 `build/themes.json`에 있다. slate가 기본이고 바탕 키를 모두 적는다. navy, forest, violet은 바꾸는 키(primary, accent)만 적고 나머지는 slate를 따른다. `preset <이름>`은 그 프리셋의 바탕 키를 모두 `set`한다.
- 사각형은 frame.md 머리말의 `square: true` 또는 `false`다. 줄이 없으면 켜짐이다. clean_themes.py는 `theme.SQUARE`를 `Theme`과 `opener`의 기본값으로 쓴다. 끝 장은 언제나 사각형이 없다.
- `./talk new`와 키트 루트의 `./talk brand apply <발표>`는 `brand/brand.json`의 프리셋, 색, 사각형 설정을 이 폴더의 `theme.py set`으로 입힌다.

로고와 마스코트는 `composition/assets/`의 파일 이름으로 찾는다. clean_themes.py가 빌드할 때 본다.

| 파일 | 쓰임 |
|---|---|
| `logo.svg`, `logo.png`, `logo.webp` (먼저 찾은 것) | 끝 장을 뺀 모든 장 좌하단의 작은 로고, 끝 장의 큰 로고 카드 |
| `mascot.png`, `mascot.webp` | 표지 우하단 그림. 470px 높이이고 폭은 600px까지다 |
| `mascot-closing.png`, `mascot-closing.webp` | 끝 장 우하단 그림 |

- 로고 상자는 로고의 가로세로 비율로 정한다. SVG는 viewBox를 읽고, 없으면 width와 height를 읽는다. PNG와 WebP는 픽셀 크기를 읽는다.
- 작은 로고는 207 × 42px 상자와 넓이가 같고 300 × 64px 안에 든다. 끝 장 로고는 738 × 150px 상자와 넓이가 같고 1100 × 240px 안에 든다.
- 로고 파일이 없으면 작은 로고와 로고 카드가 빠진다. 끝 장에는 맺음말만 가운데에 남는다. 표지의 이름과 소속은 로고 자리만큼 내려간다.
- 마스코트 파일이 있어도 talk.json `"mascot": false`이면 쓰지 않는다.
- `./talk new`와 `./talk brand apply`는 키트 루트 `brand/`의 같은 이름 파일을 이 폴더로 복사한다.
- 파일을 넣거나 바꾸면 `./build.sh`를 다시 돌린다. 크기를 읽을 수 없는 SVG는 빌드를 멈춘다.
