# {{FOLDER}}

- 발표: {{TYPE}}, {{DATE}}, {{EVENT}}. 길이, 청중, 한 문장은 `brief.md`에 있다.
- 만든 날: {{CREATED}} (`./talk new`, talk-kit). 엔진과 규칙은 이 폴더에 복사돼 있다. 키트를 업데이트해도 이 덱은 바뀌지 않는다.

## 파일

- `talk.json`: 발표 정보(종류, 날짜, 행사, 제목, 주제, 이름, 슬라이드 언어). 표지가 여기서 나온다.
- `brief.md`: 그릴링에서 정한 결정의 원본. `outline.md`: 장별 설계표(빌드 명세).
- `build/deck.py`: 슬라이드 원본. `frame.md`: 색, 글꼴, 레이아웃, 글자 예산. `notes.md`: 발표자 노트.
- `docs/`: 엔진 API(`api.md`), 디자인 규칙(`design-rules.md`), 함정(`pitfalls.md`).
- `sources/`: 원문(논문 PDF, 그림, 데이터, 메모). 슬라이드의 숫자와 인용은 여기서만 가져온다.
- `composition/assets/`: 슬라이드에 쓰는 그림. 로고와 마스코트도 여기에 둔다.
- `dist/*.html`: 발표용 단독 파일. `audit/contact-sheet.png`: 모든 장을 한 장에 모은 그림.

## 순서

에이전트(Claude Code, Codex)는 키트 루트에서 연다. 스킬(`talk-grill`, `talk-build`, `talk-review`)과 도구 권한이 키트 루트에 있다. 이 발표를 이어 하려면 "{{FOLDER}} 이어서 하자"처럼 폴더 이름을 말한다.

1. 그릴링(`talk-grill`): 한 번에 질문 하나로 내용을 정한다. 결과는 `brief.md`와 `outline.md`다.
2. 빌드(`talk-build`): 승인한 `outline.md`대로 덱을 만들고 검사(HARNESS: PASS)까지 한다.
3. 리뷰(`talk-review`): 컨택트 시트를 보고 고칠 점을 한 번에 말하면 반영한다.
4. 리허설: 키트 루트에서 `./talk edit {{FOLDER}}`(이 폴더에서는 `./edit.command`). 발표자 창(P)에서 노트를 고친다(E).

## 발표하기

- `dist/*.html`을 Chrome으로 연다. 서버도 인터넷도 필요 없다. 이 파일 하나만 USB로 옮겨도 된다.
- 키: → 또는 Space 다음, ← 이전, P 발표자 창(노트, 시계, 다음 장면), O 전체 보기, F 전체 화면, 장 번호 + Enter 그 장으로.
- 키트 루트에서는 `./talk show {{FOLDER}}`가 이 파일을 연다.

## 다시 빌드와 검사

```bash
./build.sh     # composition/index.html + dist/<폴더>.html
./check.sh     # HARNESS: PASS / FAIL, audit/slide-NN.png, audit/contact-sheet.png
```

키트 루트에서는 `./talk build {{FOLDER}}`와 `./talk check {{FOLDER}}`가 같은 일을 한다.

## 색과 로고

- 색의 원본은 `frame.md` 머리말의 `colors`다. `build/py build/theme.py show`로 보고 `build/py build/theme.py set primary=#RRGGBB accent=#RRGGBB`로 바꾼 뒤 다시 빌드한다. 프리셋은 `build/py build/theme.py preset <이름>`, 우상단 사각형은 `build/py build/theme.py set square=off`로 끈다.
- 로고는 `composition/assets/logo.svg`(또는 `.png`, `.webp`)다. 표지 마스코트는 `mascot.png`, 끝 장 마스코트는 `mascot-closing.png`(`.webp`도 된다)다. 파일이 없으면 그 자리가 빠진다.
- 앞으로 만들 모든 발표에 같은 색과 로고를 쓰려면 키트 루트에서 `./talk brand set ...`으로 정한다. `./talk new`가 새 폴더에 입힌다. 이 발표에도 입히려면 키트 루트에서 `./talk brand apply {{FOLDER}}`를 돌린다.

## 현재 상태

새 항목을 맨 위에 쓴다. 날짜, 한 일, 확인한 것(빌드·audit 결과), 남은 일을 적는다.

- {{CREATED}}: 폴더를 만들었다. 슬라이드는 템플릿 예시다.
