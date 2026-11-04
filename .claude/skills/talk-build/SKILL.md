---
name: talk-build
description: Use when an approved outline.md should become the slide deck (덱 빌드, 딸깍, 목차 승인 뒤 "만들어"). 새 하위 에이전트가 발표 폴더의 brief.md, outline.md, sources/만 읽고 덱을 만든 뒤 HARNESS: PASS까지 고친다. outline.md 승인 줄에 날짜가 있을 때만 쓴다.
context: fork
agent: general-purpose
model: inherit
effort: max
background: false
argument-hint: "[발표 폴더] [추가 지시, 예: 2절만]"
---

# 덱 빌드

발표 폴더 하나의 덱을 만든다. 그릴링 대화는 볼 수 없다. 파일에 적힌 결정만 따른다.

인자: $ARGUMENTS

## 0. 발표 폴더를 정하고 읽는다

1. 인자의 첫 낱말이 발표 폴더(`talks/...` 경로나 폴더 이름 일부)면 그 폴더다. 없으면 키트 루트에서 `./talk list`를 돌려 맨 위(가장 최근에 고친) 발표를 쓴다. 나머지 인자는 추가 지시다.
2. 아래 파일 이름은 모두 그 발표 폴더 안의 파일이다. 셸 명령은 `cd talks/<폴더> && ./build.sh`처럼 발표 폴더로 들어가 실행한다.
3. `outline.md` 맨 위 "승인" 줄에 날짜가 없으면 아무것도 고치지 말고 "outline.md가 아직 승인되지 않았다"고 보고하고 끝낸다.
4. 이 순서로 읽는다: `README.md`, `talk.json`, `brief.md`, `outline.md`, `frame.md`, `notes.md` 머리말, `docs/design-rules.md`, `docs/api.md`, `docs/pitfalls.md`, `build/deck.py`(템플릿 예시), 그다음 outline 근거 칸이 가리키는 `sources/` 파일.
5. 숫자와 인용은 `brief.md` "원문 확인"과 `sources/`의 원문에서만 가져온다. 원문에 없는 값이 필요하면 그 자리를 비우거나 "to be studied" 자리 표시로 두고 README에 적는다.
6. 처음 만드는 덱이면 키트 루트 `examples/pendulum/`의 완성된 예시를 본다. `outline.md`의 장마다 `build/deck.py`의 그림 함수가 하나씩 있다.

## 셸과 파일

- 파일을 만들거나 고칠 때는 Write와 Edit 도구를 쓴다. 셸 리다이렉션(`>`, `>>`, `cat > 파일 <<EOF`)은 허용 명령이어도 거부되거나 권한 질문이 뜬다.
- 확인용 스크립트와 그림은 발표 폴더의 `audit/tmp/`에 둔다. `/tmp`처럼 키트 밖에는 쓰지 않는다. `audit/tmp/`는 지우지 않는다(`rm`은 권한 질문이 뜬다. `audit/`은 git에 들어가지 않는다).
- `cd talks/<폴더>` 뒤에는 `../../` 경로를 쓰지 않는다. 권한 검사가 그 경로를 키트 밖으로 본다. 키트 루트의 파일은 따로 키트 루트 기준 경로로 읽는다.
- 덱 숫자를 다시 계산하는 코드는 `build/`에 스크립트로 남기고 `build/py`로 돌린다. 발표자가 다시 확인할 수 있다.

## 1. 백업

`build/deck.py`가 키트의 `template/build/deck.py`와 다르면(`cmp`로 본다) 이미 누가 만든 덱이다. 고치기 전에 `.backup-<YYYY-MM-DD>-build/`에 `build/deck.py`, `notes.md`, `outline.md`, `README.md`, `talk.json`을 복사한다.

## 2. 만든다

- `build/deck.py`의 `main()`을 outline 순서대로 쓴다. 템플릿 예시 장, 예시 그림 함수, `note_values()`의 예시 값은 지운다. `SECTIONS`를 outline의 절로 바꾼다.
- 장마다 outline의 틀, 제목, 화면과 클릭 순서를 따른다. 그림은 장마다 함수 하나(`<sceneId>_fig(w, h)`)로 쓰고, 함수 위 주석에 outline의 주장과 근거(파일·쪽)를 적는다.
- 논문 그림이나 사진은 `sources/`의 원본에서 필요한 부분만 잘라 `composition/assets/`에 `.png`나 `.webp`로 둔다. 자르는 코드는 `build/extract_figs.py`에 남기고 `build/py build/extract_figs.py`로 돌린다. 다시 돌려도 같은 그림이 나와야 한다.
- 표지는 `talk.json`에서 나온다. 제목, 주제, 공저자가 비었으면 outline과 brief에서 채워 `talk.json`에 쓴다.
- `notes.md`: 장마다 `## sceneId` 절을 둔다. `---` 아래 준비 메모를 `talk.json` `notes_lang`으로 쓴다(출처 파일과 쪽, 숫자의 조건, 다시 그린 그림이면 그 사실, 조심할 말, 예상 질문). 대본은 outline이나 brief가 요청한 장만 쓴다.
- 15장이 넘는 덱은 절 단위로 만들고 절마다 `./build.sh`로 확인한다.

## 3. 검사한다

1. `./build.sh`. 실패하면 메시지(hold check, notes 절, 수식)대로 고친다.
2. `./check.sh`. 마지막 줄이 `HARNESS: PASS`가 될 때까지 고친다. FAIL이면 그 장 줄 아래 사유를 읽는다.
   - 글자 예산을 넘으면 글을 줄이고 그림이 설명하게 한다. 예산은 발표자가 그 글을 요청한 장만 올린다(`frame.md` `budget-scenes`와 본문에 이유).
   - 제목이 두 줄이면 말을 줄인다. 이름처럼 못 줄이는 제목만 그 장의 글자 크기를 낮춘다.
3. PASS 뒤 `audit/slide-NN.png`를 모두 열어 본다. 겹침, 잘림, 비어 있는 오른쪽, 30px보다 작아 보이는 글자, 그림만으로 읽히지 않는 축과 선을 고친다. `docs/design-rules.md`의 금지 목록과 대조한다.
4. 클릭이 둘 이상인 장은 hold마다 본다: `node build/harness/hold-shots.mjs dist/<덱>.html audit/holds <sceneId> ...`. 클릭 순서가 outline과 같은지, 중간 화면에 잘린 글자가 없는지 본다.
5. 고쳤으면 `./build.sh`와 `./check.sh`를 다시 돌린다.

## 4. 마무리

- 만들면서 바뀐 제목이나 클릭 순서를 `outline.md` 표에 반영한다.
- `README.md` `## 현재 상태` 맨 위에 항목을 쓴다: 날짜, 장 수, 모션 길이(빌드 출력의 `total`), HARNESS 결과, 컨택트 시트 경로, 원문이 없어 비운 곳, 발표자가 정할 것.
- 마지막 응답이 보고다. 발표자의 언어로 짧게 쓴다: 장 수, HARNESS 결과, 키트 루트 기준 경로 두 개(`talks/<폴더>/audit/contact-sheet.png`, `talks/<폴더>/dist/<폴더>.html`), 발표자가 봐야 할 것 세 개 이내. 다음 단계는 컨택트 시트를 보고 고칠 점을 한 번에 말하면 talk-review가 반영한다는 것이다.

## 하지 않는다

- outline에 없는 장을 만들지 않는다. 원문에 없는 숫자, 인용, 결과를 만들지 않는다.
- brief가 요청하지 않으면 `frame.md`의 색과 글꼴을 바꾸지 않는다. 틀 밖의 새 장 모양이 필요하면 만들지 말고 README에 제안으로 적는다.
- 키트의 `template/`, 다른 발표 폴더, `talk.json` `kit.path`의 키트 파일을 고치지 않는다.
