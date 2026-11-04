# 발표 폴더 (talk-kit)

이 폴더는 발표 하나다. 슬라이드는 Python(`build/deck.py`)으로 쓰고, 빌드하면 HyperFrames 슬라이드쇼가 된다. 발표자와는 발표자가 쓰는 언어로 대화한다.

에이전트 세션은 키트 루트에서 연다. 스킬(`talk-grill`, `talk-build`, `talk-review`)과 도구 권한이 키트 루트에 있다. 이 폴더의 파일을 다룰 때는 아래 규칙을 따른다. 셸 명령은 이 폴더로 들어가 실행한다(`cd talks/<폴더> && ./build.sh`). 키트 루트의 `./talk build <폴더>`, `./talk check <폴더>`도 같은 일을 한다.

## 단계

1. 그릴링(`talk-grill`): 한 번에 질문 하나로 내용을 정한다. 결정은 `brief.md`, 장별 표는 `outline.md`에 쓴다. 발표자가 표를 승인하면 2단계로 넘긴다.
2. 빌드(`talk-build`): 하위 에이전트가 `brief.md`, `outline.md`, `sources/`만 보고 덱을 만들고 `HARNESS: PASS`까지 고친다.
3. 리뷰(`talk-review`): 발표자가 컨택트 시트(`audit/contact-sheet.png`)를 보고 준 지적을 반영한다.
4. 리허설: 발표자가 `./edit.command`(키트 루트에서는 `./talk edit <폴더>`)로 덱을 열고 발표자 창(P)에서 노트를 고친다(E).

단계를 마칠 때마다 `README.md`의 `## 현재 상태` 맨 위에 항목 하나를 쓴다(날짜, 한 일, 빌드·검사 결과, 남은 일). 다음 세션은 이 폴더의 `README.md`부터 읽는다.

## 파일

- `talk.json`: 발표 사실. 종류(`type`), 날짜, 행사(`event`), 제목(`title`), 랩미팅 주제(`topic`), 발표자와 공저자, 슬라이드 언어(`lang`: en 또는 ko), 노트 언어(`notes_lang`), 마스코트를 쓸지(`mascot`). 표지는 여기서 나온다.
- `brief.md`: 결정의 원본. `outline.md`: 빌드 명세. `frame.md`: 색(`colors`가 유일한 팔레트다), 글꼴, 레이아웃, 글자 예산. `notes.md`: 발표자 노트.
- `sources/`: 원문(논문 PDF, 그림, 데이터, 메모).
- `build/deck.py`: 이 발표의 슬라이드. `build/engine.py`, `clean_themes.py`, `figs.py`, `theme.py`, `standalone.js`: 엔진(고칠 일이 드물다). `build/harness/`: 검사 도구.
- `composition/assets/`: 슬라이드의 그림. `logo.*`, `mascot.*`, `mascot-closing.*` 파일이 있으면 로고와 마스코트가 나온다.
- 규칙 문서: `docs/design-rules.md`(디자인 규칙), `docs/api.md`(엔진 API), `docs/pitfalls.md`(함정).

## 지킬 것

- 슬라이드의 숫자, 인용, 그림은 `sources/`의 원문에서만 가져온다. 원문에 없는 값은 만들지 않는다. 없으면 발표자에게 묻거나, 빈칸으로 두고 README에 적는다.
- 원문을 확인하면 그 자리에서 `sources/`에 복사한다. 웹 문서는 본문을 텍스트로 저장한다.
- 화면 글의 언어는 `talk.json`의 `lang`이다. en이면 영어(한글은 `lang="ko"` 이름만), ko면 한국어다. 노트는 `notes_lang`으로 쓴다. 발표 대본은 발표자가 원한 장만 쓴다.
- 레이아웃은 `clean_themes.py`의 틀(opener, figure, statement, compare, equation, title_card, closing_card)만 쓴다. 새 틀이 필요하면 만들기 전에 발표자에게 보인다.
- 색은 `frame.md` `colors`에서만 온다. 덱 코드에 hex를 쓰지 않는다. 색을 바꿀 때는 `build/py build/theme.py set`을 쓴다.
- 빌드는 `./build.sh`, 검사는 `./check.sh`다. `HARNESS: PASS` 전에는 다 됐다고 말하지 않는다. PASS 뒤에도 `audit/slide-NN.png`를 눈으로 본다.
- 다른 Python 스크립트는 `build/py <스크립트>`로 돌린다. Pillow가 있는 키트 python을 쓴다.
- 이 폴더 밖에는 쓰지 않는다. 발표자가 경로를 준 자료는 `sources/`에 복사해서 쓴다. 확인용 임시 스크립트와 그림은 `audit/tmp/`에 둔다. 키트와 이 폴더 밖을 건드리면 권한 질문이 뜨고, 빌드 하위 에이전트에서는 거부될 수 있다.
- 파일은 고칠 곳만 고친다. 여러 장을 바꾸기 전에는 `.backup-<날짜>-<이름>/`에 고칠 파일을 복사한다.
- 발표자가 말하는 "N장", "N페이지"는 화면 순서다. `build/deck.py`의 `main()`에서 표지부터 센다.
- 키트의 `template/`과 `talk.json` `kit.path`가 가리키는 키트 파일은 고치지 않는다. 엔진을 고쳤거나 키트에 올릴 만한 개선이 있으면 README의 `## 키트에 제안` 절에 적는다.
