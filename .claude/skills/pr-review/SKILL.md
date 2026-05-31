---
name: pr-review
description: Review another person's GitHub pull request with gh. Use when the user asks to review a teammate's PR, inspect an external PR, draft review comments, approve, comment, or request changes; posting comments requires explicit user approval.
disable-model-invocation: true
---

# PR Review

## Contract

남의 PR을 리뷰한다. 기본은 로컬 draft다. GitHub에 comment/approve/request changes를 남기는 것은 사용자가 명시했을 때만 한다.

Claude Code 기준이며 MCP는 사용하지 않는다.

## Workflow

1. PR metadata와 body를 먼저 본다:
```bash
gh pr view <number-or-url> --json number,title,body,author,baseRefName,headRefName,files,commits,reviewDecision,statusCheckRollup
gh pr diff <number-or-url> --name-only
```
2. Read the PR title and body before reading the diff. 의도, 범위, 리뷰 요청 포인트, rollout note, verification claim을 뽑는다.
3. PR body와 변경 파일이 맞는지 본다. 숨은 scope나 설명 누락을 표시한다.
4. diff와 주변 코드를 필요한 만큼 읽는다.
5. 리뷰 순서: intent drift -> correctness -> domain/transaction -> persistence/query/fetch/lock -> tests -> maintainability.
6. deterministic hook finding은 반복 코멘트하지 말고 hook 개선 후보로 분리한다.
7. line-specific comment를 게시하라고 하면 정확한 라인에 단다:
```bash
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/pr-review/references/bin/gh-pr-inline-comment comment <number-or-url> --path <path> --line <line> --body-file .tmp/pr-review-comment.md
```
8. summary review만 `gh pr review --comment|--approve|--request-changes --body-file ...`를 사용한다.

## Good Comments

- exact changed line에 단다.
- intent: `must`, `question`, `suggestion`, `nit`, or `praise`
- 선호가 아니라 impact를 설명한다.
- 구체적인 fix 또는 decision path를 제시한다.
- formatter/hook이 처리할 문제로 blocking하지 않는다.

Good:

```text
must: This can return a managed entity outside the transaction.

If the caller reads `order.lines` later, it can fail with LazyInitializationException.
Return a DTO here, or keep the entity inside a transactional operation.
```

## Finding Shape

```text
[Severity] file:line
Issue: ...
Impact: ...
Suggested comment: ...
```

## Output

한국어로 보고:

- severity 순 findings
- suggested inline comments
- summary recommendation: approve / comment / request changes
- commands used and verification limits
