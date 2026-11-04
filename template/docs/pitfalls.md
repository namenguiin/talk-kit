# 엔진과 검사의 함정

덱을 만들다 막히면 여기서 증상을 찾는다. 항목은 증상, 원인, 할 일 순서다.
명령은 덱 폴더에서 돌린다. 함수와 인자는 `api.md`, 디자인 규칙은 `design-rules.md`에 있다.

## 빌드 (`./build.sh`)

- `hold check failed`와 `swing: hold 2 at 4s stops rise 3.6-4.2s`로 멈춘다. 발표는 hold마다 서므로 hold를 걸친 움직임은 반쯤 간 채 멈춰 보인다. 그 요소의 `t + d`(`data-st`가 있으면 `st × (자식 수 - 1)`을 더한 값)를 다음 hold 이하로 당긴다.
- `rise starts at 4s, not before the last hold 4s`로 멈춘다. 마지막 hold와 같거나 늦게 시작하는 움직임은 재생될 때가 없다. 시각을 마지막 hold 앞으로 옮기거나 `holds`에 hold를 하나 더한다.
- `slide()`가 `AssertionError`로 멈춘다. `holds`가 오름차순이 아니거나 첫 값이 0이다. 첫 hold는 0보다 크게, 나머지는 커지는 순서로 쓴다.
- 장면 경계는 `build()`가 정한다. 마지막 hold에 0.5초(`TAIL`)를 더해 정수 초로 올린다. 경계가 소수면 hyperframes lint가 `start + duration`을 부동소수로 더해 겹침 오류를 내므로 이 반올림을 지우지 않는다.
- `notes.md: no section for slide 'x'`나 `section 'x' matches no slide`로 멈춘다. `notes.md`의 `## sceneId` 절이 장과 하나씩 맞지 않아서다. 장을 더하거나 빼면 그 절도 더하거나 지운다.
- 장을 빼지 않았는데 `section '메모' matches no slide`가 난다. 노트 안의 `## 메모` 같은 한 낱말 줄이 새 절로 읽혔다. 노트 안에서는 줄을 `## `로 시작하지 않는다.
- `2 "▶" cue(s), but the slide needs 3`으로 멈춘다. 노트에 `▶`가 하나라도 있으면 클릭 수(`len(holds) - 1`)에 다음 장으로 넘기는 하나를 더한 만큼 있어야 한다(마지막 장은 넘김 없이). 클릭 수를 바꿨으면 `▶`를 다시 맞추거나 대본과 `▶`를 지우고 `---` 아래 메모만 남긴다.
- `unknown number name: {d}`로 멈춘다. 대본(`---` 위)의 `{이름}`은 숫자 자리라서 `\mathrm{d}t` 같은 TeX도 숫자 자리로 읽힌다. 대본의 식은 유니코드로 적는다. `---` 아래 준비 메모는 채우지도 검사하지도 않으므로 TeX를 그대로 써도 된다.

## 그림과 SVG

- 그림 맨 위나 맨 아래 글자가 `text clipped by its figure frame`으로 FAIL이다. audit는 글자를 getBBox로 재고, Lexend 글자 상자는 기준선 위로 글자 크기의 1.0배, 아래로 0.25배다. 그 상자를 글자가 속한 svg의 틀과 비교하고 1 px까지 봐준다.
  - 맨 위 글자는 기준선 y를 글자 크기 이상으로 둔다. 64 px 글자는 y = 62에서 걸리고 63부터 통과한다.
  - 맨 아래 글자는 기준선 + 0.25 × 글자 크기가 틀 높이를 넘지 않게 둔다. 690 px 틀의 기준선 680에는 44 px까지 들고 46 px부터 걸린다.
- 콜아웃을 단 장에서 그림이 콜아웃과 겹친다. 콜아웃이 있으면 figure 틀이 1680×690에서 1680×500으로 줄어든다. `figure`(`F_`)에는 그림 문자열 대신 `<sceneId>_fig(w, h)` 함수를 넘겨 틀 크기로 그리게 한다.
- 그림 안 글자가 `small text 24px < 30`으로 FAIL이다. audit는 화면에 그려진 크기를 재므로 viewBox나 CSS로 줄인 그림의 글자도 줄어든 대로 센다. 그림은 틀 크기 그대로 그리고 줄이지 않는다.
  - compare 열 그림은 520×300 비율로 놓이고, 콜아웃이 있으면 398 px, 네 열이면 375 px 폭으로 줄어든다. 그 안의 32 px 글자는 24 px 안팎이 되므로 열 그림에는 글자를 넣지 않는다.
- wipe를 건 중첩 svg 그림이 틀 밖으로 삐져나온다. 중첩 `<svg overflow="hidden">` 자체에 CSS clip-path(wipe)를 걸면 Chrome이 overflow 자르기를 끈다. 움직임은 안쪽 `<g>`에 건다(`figs.clip(L, T, R, B, inner, attrs)`가 그렇게 만든다).
- `draw`를 건 선이 처음부터 보이거나 점선으로 그려진다. `draw`와 `undraw`는 dash offset을 1에서 0으로(지울 때는 0에서 -1로) 옮긴다. 그 선에 `pathLength="1"`과 `class="dr"`(stroke-dasharray: 1)를 함께 단다.
- 영상 재생 단추나 iframe이 클릭을 받지 않는다. 그림 전체를 덮는 SVG 층이 위에서 클릭을 가로채서다. 그 층에 `pointer-events:none`을 준다(`html_at(0, 0, w, svg(w, h, ...), style="pointer-events:none")`).
- 숨겨 둔 요소의 글자가 예산에 세어지고 `outside safe area`로도 잡힌다. audit의 `visible()`은 요소 자신의 display만 봐서 조상이 `display:none`인 글자를 센다. 숨길 요소에는 `display:none` 대신 `visibility:hidden`을 준다. visibility는 자식에게 이어져서 audit이 거르고, 클릭도 지나간다.
- hyperframes lint가 `font_family_without_font_face` 오류를 낸다. `@font-face`가 없는 글꼴 이름(예: "Apple Color Emoji")을 CSS에 썼다. 이모지는 `font-family: emoji`로 쓴다.

## 수식

- 분수가 있는 식만 글자가 작아 보인다. 식을 높이(height)로 맞춰서다. `.math` 안의 식(`math_at`, `equation`)은 엔진이 MathJax의 ex 단위 값에 22를 곱해 px로 맞추므로(1ex = 22 px) 높이를 주지 않는다.
- 그림 안 식들의 글자 크기가 들쭉날쭉하다. `figs.tex_svgs`로 그려 `figs.place_tex(src, x, yc, ex)`로 놓은 식은 `ex`가 크기를 정한다. 같은 크기로 보일 식에는 같은 `ex`를 준다.
- `tex key 'eq-1': use letters, digits and _ only`로 멈춘다. key에 영문, 숫자, 밑줄 말고 다른 글자가 있으면 자리 표시가 식으로 바뀌지 않으므로 엔진이 빌드를 멈춘다. key는 `eq1`, `eq_decay`처럼 짓는다.
- `tex key 'x' is already used for another formula`로 멈춘다. key 하나에 식 하나다. 같은 key에 다른 식을 주면 뒤의 식이 두 자리에 다 들어가므로 엔진이 빌드를 멈춘다. 같은 식을 여러 장에 쓸 때만 같은 key를 쓴다.
- 글줄 안에 넣을 작은 식이 크게 display로 나온다. `build/tex.mjs`는 key가 `i_`로 시작할 때만 inline으로 그린다. 글줄 안 식의 key는 `i_`로 시작한다.
- 식을 더하거나 고친 빌드에서만 node를 못 찾아 멈춘다. 바뀐 식만 node(`build/tex.mjs`)로 그리고 나머지는 `build/tex_cache.json`에서 꺼내기 때문이다. `./build.sh`로 빌드하면 env.sh가 흔한 node 설치 경로를 PATH에 더한다.
- 화면의 ν가 v로 읽힌다. Lexend의 그리스 문자 ν는 v와 거의 같다. 단어(frequency)로 쓰거나 기호를 TeX로 놓는다.

## 움직임

- 클릭 뒤에 흐르던 움직임이 hold에서 멈춘다. 발표는 hold마다 timeline을 세운다. 계속 흐를 움직임은 구간마다 `<g>`를 하나씩 겹쳐 싸고, 그룹마다 hold에서 끝나는 일정 속도의 `shift` 하나를 준다(`a("shift", 1.0, 2.0, sx=200, ease="none")`).
- 한 요소에 `shift` 칸을 둘 걸었더니 같은 길을 두 번 간다. 한 요소의 칸(`data-a`부터 `data-a5`까지)은 `data-x0`, `data-sx`, `data-ease`, `data-dim`, `data-c0`, `data-c1` 같은 값을 함께 읽는다. 값이 다른 움직임은 요소를 겹쳐 나눈다(칸마다 따로 읽는 것은 `zoombox`의 `data-vbN`뿐이다).
- 흐르는 입자 줄 끝에 빈자리가 생긴다. `shift`는 그려 둔 입자만 옮긴다. 화면 밖에서 들어올 입자까지 줄을 총 이동 거리만큼 길게 그려 둔다.
- 클릭마다 움직임 빠르기가 다르다. 넘길 때 앞 hold에서 다음 hold까지를 1.3배속(`SPEED`)으로 다시 재생하고, 한 클릭은 2.2초(`MAXD`)를 넘지 않게 줄인다. hold 간격이 2.86초를 넘는 클릭은 빨라지므로, 같은 속도가 필요하면 간격을 같게 두거나 그 장에 `F_(...).uncapped = True`를 준다.
- ← 키, 장 번호 이동, 전체 보기(O)에서는 움직임이 안 보인다. 이것들은 그 hold 화면으로 바로 간다. 모션은 → 키로 앞으로 넘기며 확인한다.
- 확대(`figs.zoom_svg`) 안 글자가 작다거나 잘렸다고 FAIL이다. 중첩 svg 안 글자는 배율만큼 커지고 작아지며, audit는 그 글자를 확대 틀과 비교한다. 보이는 배율에서 30 px 이상이 되게 잡고, 틀 밖으로 밀려날 글자는 확대 전에 `out`으로 내보낸다.

## 단독 파일 (`dist/<덱>.html`)

- `standalone: still points at files: [...]`로 멈춘다. 단독 파일은 `assets/`, `fonts/` 상대 경로만 data URI로 바꾸고, 그 밖의 src, href, `url()`은 남은 파일로 본다. 그림은 `composition/assets/`에 두고 `assets/<파일>`로 단다(외부 주소는 `<a href="https://...">` 링크만 된다).
- 장의 링크를 누르면 발표 창이 그 페이지로 넘어간다. `target`이 없는 `<a>`는 같은 창에서 열린다. 링크는 `<a href="https://..." target="_blank">`로 쓴다.
- `KeyError: '.webm'`처럼 확장자를 대며 멈춘다. `_standalone`의 `MIME` 표에 없는 확장자다. 표에는 .png .jpg .jpeg .gif .webp .svg .mp4 .woff2 .ttf만 있으므로 영상은 .mp4, 사진은 .webp나 .jpg로 바꾼다.
- iframe 페이지의 그림이나 스크립트가 단독 파일에서만 안 뜬다. 엔진은 `src="assets/<이름>.html"` 페이지를 srcdoc으로 넣는데, srcdoc 안 상대 경로는 `dist/` 기준으로 풀린다. 페이지는 스크립트, 그림, 데이터를 다 품은 한 파일로 만든다(Chrome은 2 MB 넘는 data: URL frame을 막으므로 data:로도 넣지 않는다).
- 단독 파일이 그림 크기 합보다 훨씬 크다. 엔진은 `src`가 나올 때마다 data URI를 한 벌씩 넣는다. 여러 장에 되풀이하는 그림은 CSS 배경 규칙 하나로 단다(`add_logo`가 그렇게 한다).
- 발표자 창과 전체 보기(O)에서 영상이나 iframe 자리가 빈다. 그 창들은 `class="live"` 요소를 지우고 밑의 정지 그림만 보인다. `video.live`, `iframe.live` 밑에 `<img class="live-poster">`를 같이 둔다.
- iframe 안을 누른 뒤 키가 안 먹는다. 키가 iframe 문서로 간다. 그 페이지가 keydown마다 `parent.postMessage({source: "gs3d", type: "keydown", key: e.key, code: e.code}, "*")`를 보내게 한다.
- 단독 파일 창에서 잰 좌표가 audit 값과 다르다. 단독 파일은 1920×1080 무대를 창 크기에 맞춰 줄인다. 좌표는 창을 1920×1080으로 두고 재거나 `composition/index.html`에서 잰다.

## 색과 로고

- 색을 바꿨는데 화면이 그대로다. 엔진은 빌드할 때 frame.md `colors`를 읽는다. `./build.sh`를 다시 돌리고 열린 창을 새로 고친다.
- `frame.md line 12: write a colour as  key: "#RRGGBB"`로 멈춘다. colors 블록의 그 줄 꼴이 틀렸다. 두 칸 들여 `primary: "#334155"`처럼 쓴다. 따옴표는 큰따옴표만 된다.
- `frame.md colors: missing tint-gold`처럼 키가 없다고 멈춘다. 그 줄을 지웠거나 블록 안에 빈 줄이 있다. 빈 줄 뒤의 줄은 블록으로 읽히지 않는다. 빈 줄을 지우고 빠진 키를 되살린다.
- `theme.py: unknown colour key`로 멈춘다. `set`은 frame.md에 이미 있는 키만 받는다. 키 이름은 `build/py build/theme.py show`로 본다. 새 키는 frame.md에 줄을 손으로 더한다. 옛 이름 `tint-blue`, `tint-red`는 이제 `tint-primary`, `tint-accent`다.
- 손으로 고친 콜아웃 바탕이 `set` 뒤에 바뀌었다. 바탕 키를 바꾸면 거기서 나오는 파생 키를 다시 계산해 덮는다. 손으로 고른 파생 값은 같은 호출에 같이 준다(`set teal=#7A5CFA tint-teal=#F0F0F0`).
- `set`이 `warning: white text ... below 4.5:1`을 찍는다. 오프너의 흰 제목과 이름이 primary 바탕에서 잘 읽히지 않는다는 뜻이다. 더 진한 primary를 고른다. primary나 accent가 흰 바탕에서 3:1 미만이라는 경고면 그 색의 큰 숫자와 선이 흐려 보인다.
- 로고가 보이지 않는다. 파일 이름이 `composition/assets/logo.svg`(또는 `.png`, `.webp`)인지 본다. 다른 이름은 찾지 않는다. 파일을 넣거나 바꾼 뒤에는 다시 빌드한다.
- `logo.svg: cannot read its size`로 멈춘다. 그 SVG의 루트 `<svg>`에 viewBox도 width, height도 없다. viewBox를 넣거나 PNG로 바꾼다.
- 로고가 작아 보인다. 로고 상자는 넓이로 정하므로 파일 가장자리의 빈 여백도 넓이에 든다. 파일의 여백을 잘라 낸다.
- SVG 로고의 글자가 다른 글꼴로 나온다. CSS 배경으로 그리는 SVG는 덱의 글꼴을 쓰지 못하고 시스템 글꼴로 그린다. 글자를 패스로 바꾼 SVG나 PNG를 쓴다.
- 영상 장이 `media_missing_data_start`나 `media_missing_id`로 FAIL이다. hyperframes lint는 `<video>`마다 `id`와 `data-start="0"`을 요구한다(`api.md` 6절).

## 검사 (`./check.sh`)

- 중간 클릭 화면의 잘린 글자나 틀린 등장 순서가 PASS로 지나간다. audit는 각 장의 마지막 hold 화면만 센다. 클릭이 둘 이상인 장은 `node build/harness/hold-shots.mjs dist/<덱>.html audit/holds <sceneId> ...`로 hold마다 찍어 본다.
- hold-shots.mjs가 Chrome을 못 연다. 이 스크립트는 `CHROME` 환경 변수, 없으면 `build/harness/env.sh`가 찾은 Chrome을 쓴다(`chrome.mjs`). 그래도 못 찾으면 명령 앞에 `CHROME=<실행 파일>`을 붙인다.
- `audit/slide-NN.png`에 그림이나 영상이 빈 채 찍힌다. audit.sh가 띄우는 `python3 -m http.server`는 대기열이 짧아 그림이 많은 덱에서 연결을 놓칠 수 있다. 그림이 비면 단독 파일을 hold-shots.mjs(file://)로 찍어 먼저 확인한다.
- `hyperframes check`가 움직임 중간 시각에서 `content_overlap`을 낸다. check는 hold가 아닌 시각도 찍는다. `count`처럼 폭이 변하는 숫자는 폭을 고정한 `inline-block`에 넣는다.
- PASS인데 frame.md 색 대비 경고(design.md lint)와 `composition_file_too_large` 경고가 보인다. 둘 다 템플릿 덱에서도 나오는 경고이고 검사를 막지 않는다. 경고를 없애려고 색을 바꾸거나 composition을 쪼개지 않는다.
- `title wraps to 2 lines > 1`로 FAIL이다. 제목은 한 줄이 규칙이고(frame.md `budget`의 `title-lines`, 기본 1), echo 제목 칸은 1560 px에 68 px semibold다. 말을 줄여 맞추고, 이름처럼 못 줄이는 제목만 `EXTRA_CSS`에 `#sc-<sceneId> .t { font-size: 60px }` 꼴로 그 장의 크기를 낮춘다.
- 표지 제목에 `\n`을 넣어 두 줄로 만들어도 같은 FAIL이다. `budget-scenes`는 `title-lines`를 받지 않는다(쓰면 audit가 `unknown key`로 멈춘다). 두 줄 표지가 꼭 필요하면 frame.md `budget`에 `title-lines: 2`를 두고 `## 이 덱의 결정`에 이유를 적는다(이 값은 모든 장에 걸린다).
- 한 장만 `42 words > 30`처럼 예산을 넘는다. 발표자가 그 장에 글을 요청했다면 덱 전체 `budget`은 그대로 두고, frame.md frontmatter `budget-scenes:` 아래에 두 칸 들여 `<sceneId>: words 58, pieces 24` 꼴로 그 장만 올린다(키는 `words`, `pieces`, `title-words`). 이유는 frame.md `## 이 덱의 결정` 절에 날짜와 함께 적는다.
- 출처 줄 때문에 예산을 넘거나 `small text`로 잡힌다. audit는 `.cite` 안 글자만 예산에서 빼고 20 px까지 봐준다. 발표자가 요청한 출처 글만 `class="cite"`로 표시한다. 이 표시는 글자 크기와 자리를 바꾸지 않는다. 장 아래 20 px 출처 줄은 `slide(cite=...)`가 만드는 `footer.cite`뿐이다.
- `text color rgb(...) not in text palette`로 FAIL이다. 글자색은 frame.md의 primary, accent, ink, muted, paper만 통과한다(콜아웃 라벨은 teal-ink, yellow-ink, gold-ink도). 회색 글자는 `MUTED`로 쓰고 `SILVER`, `GOLD`, `TEAL`은 선과 면에만 쓴다.
- `.gold`, `.small` 클래스나 `slide(kicker=...)`를 쓴 장이 FAIL이다. 셋 다 옛 엔진에 남은 것이다. `.gold`는 gold 글자(글자 팔레트 밖), `.small`은 28 px 회색 글자(30 px 미만), kicker는 제목 위의 작은 머리말(`small label above the title`)이라 검사에 걸린다. 강조는 `.hl`이나 `.red`, 부연은 노트로 보낸다.
- `color not in palette`로 FAIL이다. 덱 코드나 `EXTRA_CSS`에 hex를 직접 썼다. figs.py 색 상수나 CSS 변수(`var(--primary)`)를 쓴다. 새 색이 정말 필요하면 frame.md `colors`에 키를 더하고 `## 이 덱의 결정`에 그 역할을 적는다. 더한 키는 빌드 때 `--<키>` CSS 변수가 된다.
- `Korean text: ...`로 FAIL이다. talk.json `lang`이 `en`이면 장면 안 `lang="ko"` 요소의 한글만 통과한다(`<html lang>`은 세지 않는다). 한국어 덱이면 talk.json `lang`을 `ko`로 두고, 영어 덱의 한국어 이름에는 `lang="ko"`를 단다.
- 돌린 y축 이름이 작다거나 잘렸다고 나온다. audit는 돌린 글자의 크기를 변환 행렬의 길이로 재고 네 꼭짓점으로 잘림을 본다. `figs.ylab_x`가 준 x를 그대로 쓰는지, 이름이 플롯 높이보다 긴지 본다.
- audit.mjs에 규칙을 더했으면 덱 복사본에 일부러 위반을 심어 FAIL이 나는지 본다. 위반한 글자가 정말 틀 밖에 있는지도 좌표로 확인한다. 복사본은 키트 루트의 `.claude/skills/talk-review/references/drafts.md` 1절대로 만들고 `bash build/harness/audit.sh <복사본 폴더>`로 검사한다.
- 움직임 중간 화면을 재려고 쓴 puppeteer 스크립트는 발표 폴더의 `audit/tmp/`에 두고 `node audit/tmp/<이름>.mjs`로 돌린다. `/tmp`처럼 키트와 발표 폴더 밖에 쓰면 권한 질문이 뜨고, 빌드 하위 에이전트에서는 거부될 수 있다. puppeteer는 `createRequire(<덱>/build/harness/hold-shots.mjs)`로, Chrome은 `build/harness/chrome.mjs`의 `chromePath()`로 얻는다.
- 직접 쓴 puppeteer 스크립트가 끝나지 않는다. `waitForFunction`이나 `evaluate`가 GSAP timeline 객체를 돌려주면 직렬화하다 멈춘다. `!!(...)`로 불리언을 돌려주거나 끝에 `return true`를 둔다.

## 발표자 창

- 키는 청중 창과 발표자 창 어느 쪽에서 눌러도 같은 덱을 넘긴다. 청중 창이 현재 단계를 쥐고 발표자 창은 그 상태를 받아 따라간다.
- P를 눌러도 발표자 창이 안 뜬다. 발표자 창은 청중 창에서 P(또는 S)로 여는 팝업이다. `Pop-ups are blocked` 안내가 뜨면 그 파일에 팝업을 허용하고 P를 다시 누른다.
- 발표자 창에 노트 편집(E)이 없다. 편집은 `./edit.command`가 띄운 서버(http)로 연 창에서만 된다. `dist/<덱>.html`을 바로 열면(file://) 노트는 읽기 전용이다.
- 노트를 고치는 중에 → 키가 장을 넘기지 않는다. 편집 글상자가 키를 받는다. 저장(⌘+Enter)이나 Esc로 닫은 뒤 넘긴다.
- 발표자 창에 준비 메모가 안 보인다. 발표자 창은 각 절의 `---` 위(대본)만 보인다. 발표 중에 볼 말은 `---` 위에 쓴다.
- `notes.md`를 손으로 고치고 `./build.sh`를 돌렸는데 옛 노트가 보인다. 열린 창은 연 때의 파일을 들고 있다. 청중 창과 발표자 창을 둘 다 새로 고친다(E로 저장한 노트는 바로 바뀐다).
- `./edit.command`가 `dist/ should hold exactly one .html file`로 멈춘다. 단독 파일 이름은 덱 폴더 이름에서 나오므로 폴더 이름을 바꾸면 옛 파일이 남는다. `dist/`의 옛 html을 지운다.
- 발표자 창을 띄우지 않고 확인하려면 `node build/harness/presenter-shot.mjs dist/<덱>.html audit/tmp/speaker.png 3`을 쓴다. 단독 파일에서 P를 누르고 발표자 창에서 → 를 세 번 누른 뒤 찍는다. 발표자 창이 보이는 장 이름, 번호, 노트 앞부분도 JSON으로 찍힌다.
- 모션을 영상으로 보려면 `node build/harness/record-demo.mjs dist/<덱>.html audit/demo <sceneId> ...`를 쓴다. 장마다 진입과 클릭을 차례로 재생하며 청중 화면을 녹화해 `audit/demo/demo.mp4`를 쓴다. ffmpeg가 없으면 JPEG 프레임과 `list.txt`만 남는다. 두 스크립트 모두 노트를 고쳤으면 먼저 `./build.sh`를 돌린다.

## 장 번호 세기

- 발표자가 말하는 "N장", "N페이지"는 화면 순서다. `build/deck.py` `main()`에서 표지(`title_card`), 목차(`ST("outline", ...)`), 절 오프너(`section(k)`), 끝 장(`closing_card`)까지 한 장씩 세어 `sceneId`를 찾는다. outline.md의 `#` 열은 장이 빠지고 들어오면서 화면 순서와 어긋날 수 있다.
- `audit/slide-NN.png`의 NN, 전체 보기(O)의 번호, 발표자 창의 `Slide n / N`, 본문 장 오른쪽 아래 쪽번호가 모두 이 순서다. 센 결과는 이 번호들과 대 보면 맞는지 안다.
- 발표자가 말한 번호와 묘사가 한 장씩 어긋날 때가 있다. 번호와 묘사가 다르면 묘사를 믿는다. 확신이 없으면 화면 번호, `sceneId`, 제목을 붙여 한 번 묻는다.

## 장 하나를 고칠 때 함께 바꿀 곳

- 고치기 전에 고칠 파일을 `.backup-<YYYY-MM-DD>-<이름>/`에 복사한다. README 항목에 그 폴더 이름을 적는다.
- 파일은 바꿀 곳만 고치고 통째로 다시 쓰지 않는다. 다른 세션이 같은 덱을 고치고 있을 수 있다. 빌드 결과에 내가 하지 않은 변경이 보이면 백업과 `diff`해 누구 것인지 가린다.
- 장 하나를 고치면 네 곳을 같이 고친다. `build/deck.py`의 그림 함수와 그 위 주석(발표자 요청 원문), `notes.md`의 그 장 메모(끝난 할 일 줄은 지운다), `outline.md`의 그 장 줄, `README.md` `## 현재 상태` 항목이다.
- 장을 빼면 그 `sceneId`, 그 장이 소개한 개념 이름, "N장" 꼴 언급을 `build/deck.py`, `notes.md`, `outline.md`에서 grep한다. 다른 장이 그 개념을 쓰면 손대지 말고 발표자에게 한 줄로 알린다. `notes.md`의 그 절을 지우고, 뒤 장 번호가 당겨진다는 것을 보고에 적는다.
- 등장 순서만 바꾸라는 요청이면 `t`만 바꾸고 위치와 크기는 그대로 둔다. 노트에 `▶`가 있으면 단서 순서도 바꾼다. 바꾼 뒤 hold-shots.mjs로 hold마다 순서를 본다.

## 파이썬과 글자 폭

- `python3 build/deck.py`로 바로 돌리면 `figs.tw needs Pillow`로 멈추거나 새 식에서 node를 못 찾을 수 있다. `./build.sh`는 env.sh로 키트의 `.venv` 파이썬(없으면 `python3`)을 고르고 node 경로를 PATH에 더한다. 빌드는 늘 `./build.sh`로 한다.
- Pillow가 필요한 다른 스크립트(`build/harness/draft-compare.py`, `build/extract_figs.py`)는 `build/py <스크립트>`로 돌린다. `build/py`는 env.sh가 고른 같은 파이썬(talk.json `kit.path` 아래 `.venv/bin/python`, 없으면 `python3`)을 쓴다.
- `figs.tw`는 Pillow BASIC 배치로 재서 어느 컴퓨터에서나 같은 값을 낸다. 대신 글자마다 폭을 정수 px로 끊어 Chrome과 몇 % 다르다. 넓은 글자와 AV, Ty 같은 짝이 많으면 넓게, i, l, 마침표가 많으면 좁게 잰다(32 px에서 최대 8% 좁았다).
- 틀에 꼭 맞춰야 하는 글은 tw 값에 여유를 두고 그 장 스크린샷으로 확인한다. tw만 믿고 1 px까지 채우면 Chrome에서 넘칠 수 있다.
- 제목이 한 줄에 드는지는 `figs.tw(제목, 68, 600)`이 1560 px보다 1% 넘게 작은지로 미리 본다(`design-rules.md`와 같다). tw는 제목 CSS의 자간 -0.01em을 빼지 않아 제목을 대개 Chrome보다 넓게 잰다(39자 제목에서 tw 1474 px, Chrome 1444 px).
- Chrome에서 잰 값으로 손으로 맞춘 자리는 주석에 그렇다고 적는다(잰 글, 크기, 잰 방법). `figs.LEXEND36` 표가 그 예다. 그 자리를 tw로 다시 재면 몇 px 어긋난다.
