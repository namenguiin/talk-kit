# talk-kit

HyperFrames 슬라이드쇼 발표를 만드는 키트다. 사람은 이 폴더에서 에이전트를 열고 만들 발표를 말한다. 에이전트는 발표 폴더를 만들고, 발표자와 내용을 정하고, 덱을 빌드하고, 디자인 검사를 통과시킨다. 결과는 브라우저로 여는 HTML 파일 하나다.

## 발표를 만들어 달라고 하면

1. 준비: `./talk doctor`를 본다. ✗가 있으면 `./talk setup`을 돌린다. 질문 없이 node 도구를 깔고 Chrome과 Pillow를 준비한다(node 22 이상 필요).
2. 그릴링: `.claude/skills/talk-grill/SKILL.md`를 따른다. 발표자 정보(`./talk profile`), 새 발표 폴더(`./talk new`), 한 번에 질문 하나, `brief.md`와 `outline.md`, 목차 승인까지다.
3. 빌드: `.claude/skills/talk-build/SKILL.md`를 따른다. 승인된 outline대로 `build/deck.py`와 `notes.md`를 쓰고, `./check.sh`가 `HARNESS: PASS`를 낼 때까지 고친다.
4. 리뷰: `.claude/skills/talk-review/SKILL.md`를 따른다. 발표자가 컨택트 시트를 보고 준 지적을 반영한다.
5. 발표: `talks/<폴더>/dist/<폴더>.html`을 브라우저로 연다(`./talk show <폴더>`). →나 Space는 다음, ←는 이전, F는 전체 화면, P는 발표자 창, O는 전체 보기다.

Claude Code는 세 파일을 스킬 `/talk-grill`, `/talk-build`, `/talk-review`로 읽는다. Codex는 같은 파일을 `.agents/skills/`에서 읽는다. 스킬을 쓰지 않는 에이전트는 파일을 직접 열고 그대로 따른다.

## 명령 (키트 루트에서)

| 명령 | 하는 일 |
|---|---|
| `./talk setup` | node 도구 설치, Chrome·Pillow 준비, 점검 |
| `./talk profile [--name ... --affiliation ...]` | 발표자 정보 보기, 저장(`profile.json`, 표지에 들어간다) |
| `./talk new <종류> <YYYY-MM-DD> [행사] [--title ...] [--lang ko]` | 새 발표 폴더 `talks/<날짜>-<행사>/`. 종류: `lab`, `conf`, `seminar`, `class`, `jc`. 랩미팅은 행사 칸을 비운다(표지가 "Lab meeting, 날짜"가 되고, 그날 주제는 `--topic`에 준다). 학회, 세미나, 수업은 행사 이름을 준다 |
| `./talk list` | 발표 목록, 목차 승인 여부, 검사 상태 |
| `./talk build [발표]`, `./talk check [발표]` | 빌드, 디자인 검사 |
| `./talk show [발표]` | 단독 HTML을 브라우저로 연다 |
| `./talk doctor [--full]` | 설치 점검(`--full`은 예시 덱을 만들어 검사까지) |

`./talk edit`은 발표자가 리허설 때 노트를 고치는 서버다. 에이전트는 부르지 않는다.

## 폴더

- `talks/<폴더>/`: 발표 하나. git에 들어가지 않는다. 그 안의 `AGENTS.md`가 파일마다 역할을 적어 둔다. 엔진 API, 디자인 규칙, 함정은 그 안의 `docs/`에 있다.
- `template/`: 새 발표의 원본. `./talk new`가 복사한다. 발표자가 키트 자체를 고치자고 할 때만 고친다(`MAINTAINING.md`).
- `brand/`: 발표자의 색(`colors.json`), 로고, 마스코트. git에 들어가지 않는다. `./talk new`가 새 발표에 입힌다(`brand/README.md`).
- `profile.json`: 발표자 이름과 소속. git에 들어가지 않는다.
- `.claude/skills/`: 그릴링, 빌드, 리뷰 절차. `.claude/settings.json`: Claude Code의 모델과 허용 명령.

## 지킬 것

- 발표 폴더 안의 일은 그 폴더의 `AGENTS.md`, `frame.md`(디자인 토큰과 규칙), `docs/`를 따른다.
- 숫자와 인용은 원문에서 확인한 것만 화면에 올린다.
- `./check.sh`가 `HARNESS: PASS`를 내기 전에는 덱이 다 됐다고 말하지 않는다.
- 다른 발표 폴더와 `template/`은 발표자가 말할 때만 고친다.
- 색을 바꾸라고 하면: 그 발표만이면 발표 폴더에서 `build/py build/theme.py set primary=#RRGGBB`를 돌린다. 앞으로 만들 모든 발표면 `brand/colors.json`에 적는다.
- 슬라이드는 영어가 기본이다. `--lang ko`나 `talk.json` `lang: "ko"`면 한국어 슬라이드다. 노트의 준비 메모 언어는 `talk.json` `notes_lang`이다.
