---
name: pr
description: Create or update a GitHub pull request with gh after code is implemented and committed. Use only when the user explicitly asks to create, open, update, draft, or ready a PR; do not create commits unless explicitly asked.
disable-model-invocation: true
---

# PR

## Contract

`gh`로 PR을 생성하거나 갱신한다. 커밋, rebase, merge, Jira 변경은 따로 요청받을 때만 한다.

Claude Code 기준이며 MCP는 사용하지 않는다.

## Workflow

1. 현재 상태를 확인한다:
```bash
git status --porcelain
git branch --show-current
gh pr view --json number,title,body,url,state,reviewDecision,statusCheckRollup 2>/dev/null
```
2. PR이 없으면 branch push 상태를 확인한다. push 대상이 불명확하면 사용자에게 묻는다.
3. PR body는 구현 보고, review 결과, 검증 결과, 위험/트레이드오프에서 만든다.
4. 생성/수정은 body file을 사용한다:
```bash
gh pr create --title "<title>" --body-file .tmp/pr-body.md
gh pr edit <number-or-url> --body-file .tmp/pr-body.md
```
5. 생성/수정 후 checks를 확인한다:
```bash
gh pr checks
```

## PR Body

```markdown
## Summary
- ...

## Review Guide
1. ...

## Verification
- ...

## Risks / Notes
- ...
```

Review Guide는 사용자가 리뷰하기 쉬운 순서로 쓴다: domain -> persistence -> service/use case -> controller/API -> tests -> config/script.

## Output

한국어로 보고:

- PR URL
- title/base/head
- checks status
- review guide order
- 리뷰 요청 전 사용자 결정이 필요한 것
