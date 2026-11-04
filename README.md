# talk-kit

에이전트가 발표 자료를 만들어 주는 키트다. 저장소를 받고, 이 폴더에서 Claude Code를 열고, "다음 주 랩미팅 발표 만들자"라고 말하면 된다.

에이전트가 한 번에 질문 하나씩 물어 내용을 정한다(그릴링). 장별 목차를 승인하면 덱을 만들고 디자인 검사를 통과할 때까지 고친다(딸깍). 결과는 브라우저로 여는 HTML 파일 하나다. 모든 장에 움직임이 있고, 클릭마다 한 단계씩 나오고, 노트와 시계가 있는 발표자 창이 있다.

랩미팅, 학회 구두 발표, 세미나, 수업 발표, 저널 클럽에 맞는 틀이 들어 있다. 슬라이드 글은 영어가 기본이고 한국어도 된다.

![예시 덱의 컨택트 시트](examples/pendulum/contact-sheet.png)

위 그림은 새로 받은 키트에 한 번 말해서 나온 8분 랩미팅 덱이다. 요청 문장, brief, outline, 슬라이드 원본, 발표용 HTML이 [`examples/pendulum/`](examples/pendulum/)에 있다.

## 필요한 것

- macOS나 Linux. Windows는 WSL에서 쓴다.
- Python 3.9 이상, Node.js 22 이상, git
- Chrome이나 Chromium. 없으면 설치 단계가 검사용 headless Chrome을 받는다.
- 에이전트: [Claude Code](https://code.claude.com/docs)를 권한다. 기본 설정은 Opus 5.5, effort max다. Codex처럼 `AGENTS.md`를 읽는 다른 에이전트도 같은 절차를 따른다.

## 시작

```bash
git clone https://github.com/namenguiin/talk-kit.git
cd talk-kit
claude
```

처음 열면 Claude Code가 이 폴더를 믿는지 묻는다. ↓ 키로 `Yes, I trust this folder`를 고르고 Enter를 누른다. 기본값이 `No`라서 Enter만 누르면 닫힌다. 믿은 뒤부터 이 폴더의 설정(모델, 빌드 명령 허용)이 적용된다.

그다음 만들 발표를 말한다.

- "11월 16일 랩미팅 발표 만들자. 결과 그림은 ~/Downloads/results/에 있어"
- "KPS 가을 학회 12분 구두 발표야. 초록은 sources에 넣어 둘게"
- "다음 주 저널 클럽에서 이 논문 소개할 거야: https://arxiv.org/abs/..."

도구 설치(`./talk setup`), 이름과 소속 저장(`./talk profile`), 발표 폴더 만들기(`./talk new`)는 에이전트가 필요할 때 한다. 직접 해도 된다.

## 흐름

1. 그릴링: 자리(시간, 청중), 청중이 들고 갈 한 문장, 절 구성, 절마다 근거와 보이는 방식을 묻는다. 논문 PDF, 그림, 데이터는 발표 폴더의 `sources/`에 넣거나 경로를 말한다. 화면에 올라가는 숫자와 인용은 원문에서 확인한 것만 쓴다.
2. 딸깍: 장별 목차(`outline.md`)를 승인하면 하위 에이전트가 덱을 만든다. 디자인 검사(`HARNESS: PASS`)를 통과할 때까지 고친다. 예시 덱(13장)은 요청부터 검사 통과까지 34분이 걸렸고, Opus 5.5 max로 API 요금 약 10달러어치 토큰을 썼다. 구독 요금제면 그만큼 사용량 한도를 쓴다.
3. 리뷰: `talks/<폴더>/audit/contact-sheet.png`(모든 장을 한 장에 모은 그림)를 보고 고칠 점을 한 번에 말한다. "다른 식으로 표현할 수 없을까?"라고 물으면 시안 2–3개를 비교 그림으로 보여 준다.

## 발표하기

- `talks/<폴더>/dist/<폴더>.html`을 브라우저로 연다(`./talk show`). 서버도 인터넷도 필요 없다. 이 파일 하나를 USB로 옮겨 발표해도 된다.
- 키: → 또는 Space 다음, ← 이전, P 발표자 창(노트, 시계, 다음 장), O 전체 보기, F 전체 화면, B 화면 가리기, 장 번호 + Enter 그 장으로.
- 리허설하며 노트를 고칠 때는 `./talk edit`. 덱이 열리면 P로 발표자 창을 띄우고 E로 지금 장의 노트를 고친다.

## 내 학교·랩 색과 로고

기본 색은 어느 학교 색도 아닌 회청색과 주홍(slate)이고 로고는 없다. 처음 한 번 에이전트에게 "우리 학교 색이랑 로고로 해줘"라고 말한다. 에이전트가 학교 공식 UI 가이드에서 색 코드를 찾아 출처와 함께 보여 주고, 로고 파일은 발표자에게 받는다. 정한 것은 `brand/`에 저장되고 그 뒤 만드는 발표마다 입혀진다. `brand/`는 git에 들어가지 않는다.

![색 프리셋: slate, navy, forest, violet](examples/themes.png)

직접 정할 때는 `./talk brand`를 쓴다.

```bash
./talk brand presets                                # 프리셋 목록(위 그림)
./talk brand set --preset navy                      # 프리셋 고르기
./talk brand set primary=#0B6E4F accent=#C8553D     # 학교·랩 색
./talk brand set --logo ~/Downloads/logo.svg --mascot ~/Downloads/mascot.png
./talk brand set --square off                       # 우상단 테두리 사각형 끄기
./talk brand preview                                # 예시 덱으로 미리 보기
./talk brand apply <발표>                           # 이미 만든 발표에 입히기
```

primary는 표지와 절 오프너의 배경이고, 장마다 강조할 숫자 하나의 색이다. 그 위에 흰 글씨가 얹히니 진한 색을 고른다. accent는 장마다 하나뿐인 경고나 강조와 테두리 사각형의 색이다. 대비가 모자라면 `./talk brand`가 경고한다. 자세한 것은 [`brand/README.md`](brand/README.md)에 있다.

## 디자인 규칙

한 장에 생각 하나, 큰 글씨, 그림이 설명하고 세부는 노트로 보낸다. 제목은 한 줄이고 각주는 없다. 검사(`./check.sh`)가 글자 크기, 장마다 글자 수, 팔레트 밖 색, 제목 줄 수, 잘린 글자, 안전 영역을 잡는다. 규칙은 `template/frame.md`와 `template/docs/design-rules.md`에 있다.

## 모델과 권한

- `.claude/settings.json`이 Opus 5.5, effort max를 쓴다. max는 `effortLevel` 키로는 저장되지 않아서 `env`의 `CLAUDE_CODE_EFFORT_LEVEL`로 준다. 이 값이 `/effort`보다 앞서므로, 바꾸려면 `.claude/settings.local.json`(git에 안 들어간다)에 `{"model": "sonnet", "env": {"CLAUDE_CODE_EFFORT_LEVEL": "high"}}`처럼 적는다. 덱 빌드 하위 에이전트도 세션 모델을 따른다.
- 같은 파일이 파일 편집과 빌드에 쓰는 명령(`./talk`, `./build.sh`, `./check.sh`, `python3`, `node`, 파일 읽기와 복사)을 미리 허용한다. 지우기(`rm`)와 git은 매번 묻는다.

## 다른 에이전트

- 절차는 `AGENTS.md`와 `.claude/skills/{talk-grill,talk-build,talk-review}/SKILL.md`에 있다. Codex는 같은 스킬을 `.agents/skills/`에서 읽는다.
- 키트 루트에서 에이전트를 열고 "AGENTS.md대로 발표 만들자"라고 하면 된다. 가장 강한 모델과 가장 높은 추론 설정을 권한다.

## 업데이트와 문제

- `./talk update`가 키트를 새로 받는다(git pull, npm ci). 이미 만든 발표는 엔진을 복사해 가지고 있어서 바뀌지 않는다.
- `./talk doctor --full`이 설치를 점검하고 예시 덱을 만들어 검사까지 돌린다.
- `node 22 이상이 필요하다`: macOS는 `brew install node`, Linux는 https://nodejs.org 의 안내를 따른다.
- Chrome을 못 찾으면 `CHROME=<실행 파일 경로>`를 주거나 `./talk setup`을 다시 돌린다.
- 키트 자체를 고치려면 `MAINTAINING.md`를 본다.

## 라이선스

키트의 코드와 문서는 MIT다(`LICENSE`). 함께 들어 있는 GSAP(`template/composition/vendor/gsap.min.js`)은 GSAP Standard License를, 글꼴(Lexend, EB Garamond, Pretendard)은 SIL Open Font License 1.1을 따른다. 자세한 것은 `THIRD_PARTY_NOTICES.md`에 있다.
