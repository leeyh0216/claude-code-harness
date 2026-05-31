---
name: jira
description: Perform explicit Jira Cloud ticket operations with acli. Use when the user asks to view, transition, comment on, or update a Jira ticket; lifecycle transitions from prompt/stop/session hooks are handled separately.
disable-model-invocation: true
---

# Jira

## Contract

명시적으로 요청받은 Jira 작업만 한다. 작업 시작/중단 lifecycle은 `.claude/hooks/jira-on-*.sh`가 처리하므로 여기서 반복하지 않는다.

Claude Code 기준이며 MCP는 사용하지 않는다.

Jira key는 모델이 추측하지 않는다:

```bash
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/jira/references/bin/jira-key
```

JSON의 `status`가 `not_found`이면 모든 Jira 작업은 no-op으로 보고한다.

## Workflow

1. `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/jira/references/bin/jira-key`로 ticket key를 얻는다.
2. 변경 전 현재 ticket 상태를 `acli`로 읽는다.
3. 요청받은 작업만 한다: view, comment, assign, transition, description/body update.
4. Jira description, comment, update body는 Markdown으로 작성한다.
5. transition은 현재 상태와 available transitions를 확인하고 실행한다. workflow 이름을 추측하지 않는다.
6. 실패 시 stderr의 짧은 원인만 보고하고 secret은 출력하지 않는다.

## Safety

- branch에 Jira key가 없으면 no-op.
- 이 skill 안에서는 자동 TODO/reset chain을 만들지 않는다.
- hook lifecycle 상태 전환과 중복 실행하지 않는다.
- 긴 Jira 본문은 `.tmp/jira-body.md` 같은 body file로 만든다.

## Output

한국어로 보고:

- ticket key
- requested action
- before/after status when changed
- command result or failure reason
