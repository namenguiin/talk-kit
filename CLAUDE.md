@AGENTS.md

## Claude Code

- 스킬: `/talk-grill`(새 발표, 그릴링), `/talk-build`(승인된 outline으로 덱 빌드, 하위 에이전트), `/talk-review`(리뷰 반영). 발표자가 발표를 만들자고 하면 `/talk-grill`부터 쓴다.
- 질문은 AskUserQuestion으로 한다.
- 모델과 effort는 `.claude/settings.json`에 있다(Opus 5.5, `env`의 `CLAUDE_CODE_EFFORT_LEVEL=max`). `/talk-build`는 세션 모델을 물려받고 effort max로 돈다.
