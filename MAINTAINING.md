# 키트 고치기

## 구조

- `talk`: 명령줄(Python 3.9+, 표준 라이브러리만). 질문하지 않는다. 키트 루트에서 연 에이전트가 부르고, 모자란 것이 있으면 다음 할 일을 한 줄로 알려 주고 멈춘다. `new`는 `template/`을 복사하고, `node_modules`를 키트 것에 링크하고, `talk.json`을 채우고, `brand/`를 입히고, 한 번 빌드한다. `brand`는 `brand/brand.json`(프리셋, 색, 사각형, 색 출처)과 로고·마스코트 파일을 다룬다. 색 계산과 프리셋은 `template/build/theme.py`를 모듈로 불러 쓴다.
- `template/`: 발표 폴더 하나의 뼈대. `build/`(엔진, 검사 도구), `composition/`(글꼴, GSAP), `docs/`(엔진 API, 디자인 규칙, 함정), `frame.md`(디자인 토큰과 규칙), `AGENTS.md`(발표 폴더 안의 파일 역할), `CLAUDE.md`(`@AGENTS.md` 한 줄).
- `.claude/skills/`: 그릴링, 빌드, 리뷰 절차. 키트 루트에만 둔다. 발표 폴더에 복사하면 Claude Code가 같은 이름의 스킬을 두 번 읽는다. `.agents/skills/`는 Codex가 읽는 링크다.
- `.claude/settings.json`: Claude Code의 모델, effort, 허용 명령.
- `AGENTS.md`: 모든 에이전트가 읽는 키트 안내. `CLAUDE.md`는 그 파일을 `@AGENTS.md`로 불러오고 Claude Code만의 줄을 덧붙인다. 심볼릭 링크는 Windows에서 깨지므로 쓰지 않는다.
- `package.json`, `package-lock.json`: node 도구의 고정 버전(hyperframes, @google/design.md, puppeteer-core, mathjax-full). 버전을 올리면 lock도 같이 커밋한다.
- `profile.json`, `talks/`, `brand/`(README 빼고), `node_modules/`, `.venv/`는 사람마다 다르고 git에 넣지 않는다.

## 고친 뒤 확인

1. `./talk doctor --full`: 임시 폴더에 랩미팅 예시 덱을 만들어 빌드하고 검사한다. `HARNESS: PASS`가 나와야 한다.
2. 한국어 슬라이드: `./talk new class 2026-01-01 "Test" --lang ko --dir /tmp/tk` 뒤 그 폴더에서 `./build.sh && ./check.sh`.
3. 색과 로고: `./talk brand set primary=#0B6E4F accent=#C8553D --logo <시험 로고> --mascot <시험 그림> --square off` 뒤 `./talk brand preview`가 `HARNESS: PASS`인지, 컨택트 시트에 색과 로고가 맞게 나오는지 본다. 프리셋을 고쳤으면 `./talk brand preview --preset <이름>`도 본다. 끝나면 `./talk brand reset`.
4. 검사 규칙(`template/build/harness/audit.mjs`)을 더하거나 바꾸면 복사본 덱에 일부러 위반을 심어 FAIL이 나는지 본다.
5. 스킬을 고치면 키트 루트에서 `claude -p --model haiku --output-format stream-json --verbose "hi"`의 첫 줄(`system/init`)에 `talk-grill`, `talk-build`, `talk-review`가 있는지 본다.
6. 흐름 전체는 새 clone에서 본다. clone한 폴더를 Claude Code로 한 번 믿게 한 뒤(`claude "/exit"`, Yes), 발표 하나를 처음부터 만들게 한다.

## 어디를 고치나

- 색: 발표 하나의 원본은 그 폴더 `frame.md`의 `colors:`다. 엔진 CSS, 그림 상수, 검사가 모두 여기서 읽는다. 연한 색 같은 파생 키의 규칙은 `template/build/theme.py`에 있다.
- 프리셋: `template/build/themes.json`. 기본 프리셋 slate와 `template/frame.md`의 `colors:`는 같아야 한다. 프리셋을 고치면 `template/`에서 `python3 build/theme.py preset slate`로 frame.md를 맞추고, `python3 examples/themes.py`로 `examples/themes.png`를 다시 만든다. 학교나 기관의 색을 프리셋으로 넣지 않는다.
- 글꼴, 레이아웃 크기, 글자 예산: `template/frame.md`(토큰), `template/build/clean_themes.py`(CSS와 틀).
- 디자인 규칙: `template/docs/design-rules.md`. 검사로 잡을 수 있는 규칙은 `audit.mjs`에도 넣는다.
- 엔진: `template/build/engine.py`, `figs.py`, `standalone.js`. 바꾸면 `template/docs/api.md`와 `template/docs/pitfalls.md`도 맞춘다.
- 그릴링 순서와 발표 종류: `.claude/skills/talk-grill/`. 빌드 절차: `.claude/skills/talk-build/SKILL.md`. 리뷰와 시안: `.claude/skills/talk-review/`.
- 발표 폴더에서 나온 개선(그 덱 README의 `## 키트에 제안`)은 diff를 보고 `template/`에 옮긴다.

## Claude Code 권한과 신뢰

- 허용 명령은 키트 루트 `.claude/settings.json`에 있다. 발표자가 키트 폴더를 처음 열 때 신뢰 질문에서 Yes를 고르면 그때부터 적용된다. 그 전에는 `model`, `effortLevel`, `permissions.defaultMode`, 스킬만 적용된다(Claude Code 2.1.316에서 확인).
- effort max는 `env`의 `CLAUDE_CODE_EFFORT_LEVEL`로 준다. `effortLevel` 키는 max를 받지 않고 조용히 버린다(low, medium, high, xhigh만 받는다). `effortLevel: "xhigh"`는 env가 적용되지 않을 때의 값이다.
- Claude Code는 git 저장소 안의 폴더를 저장소 루트 단위로 믿는다. 그래서 `talks/` 아래 발표 폴더는 키트 루트를 한 번 믿으면 모두 믿긴다.
- `claude -p`는 신뢰 질문을 띄우지 않는다. 믿지 않은 폴더에서는 허용 목록을 조용히 버리고 명령을 거부한다. 시험은 믿은 clone에서 하거나 `--settings .claude/settings.json`을 같이 준다.
- 하위 에이전트(`/talk-build`, `context: fork`)도 같은 허용 목록을 쓴다.

## 지킬 것

- 이미 만든 발표 폴더는 업데이트되지 않는다. 엔진을 바꿔도 옛 덱이 깨지지 않는다. 대신 바뀐 점은 커밋 메시지에 적는다.
- `template/`의 슬라이드 예시는 모든 틀을 보여 주는 최소 예시로 둔다. 특정 연구 내용을 넣지 않는다.
- 문서는 한국어 문어체로 쓴다. 발표자를 가리킬 때는 "발표자"라고 쓴다.
- 올리기 전에 개인 흔적을 찾는다: 홈 경로(`/Users/`, `/home/`), 사람 이름, 학교와 랩 이름, 남의 로고와 캐릭터 파일.
