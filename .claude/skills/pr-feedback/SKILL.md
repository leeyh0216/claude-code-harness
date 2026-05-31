---
name: pr-feedback
description: Handle teammate feedback on the user's own GitHub PR. Use when the user asks to check PR comments, address review feedback, reply to reviewers, or continue a PR feedback loop; fixes and replies must be handled with inline comments when the original feedback is inline.
disable-model-invocation: true
---

# PR Feedback

## Contract

내 PR에 달린 팀원 피드백을 처리한다. inline review comment는 반드시 같은 thread에 inline reply로 답한다. 남의 PR 리뷰는 `pr-review`를 쓴다.

Claude Code 기준이며 MCP는 사용하지 않는다.

## Workflow

1. PR 상태와 본문을 먼저 본다:
```bash
gh pr view <number-or-url> --json number,title,body,url,headRefName,baseRefName,reviewDecision,latestReviews,comments
gh pr view <number-or-url> --comments
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/pr-feedback/references/bin/gh-pr-inline-comment list <number-or-url>
```
2. 피드백을 thread/path/line 기준으로 묶고 `fixed`, `outdated`, `duplicate`, `needs decision`으로 분류한다.
3. 활성 항목은 사용자에게 한 항목씩 보여준다:
```text
Comment: reviewer / file:line
Concern: ...
Code context: ...
Proposed action: ...
Tradeoff: ...
```
4. 합의한 항목만 수정한다.
5. deterministic하고 global한 문제면 hook/static-check에 옮길 수 있는지 본다.
6. 관련 검증을 실행한다.
7. scope, verification, risk, review guide가 바뀌면 reply 전에 PR body를 갱신한다:
```bash
gh pr edit <number-or-url> --body-file .tmp/pr-body.md
```
8. inline comment에는 inline reply를 단다:
```bash
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/pr-feedback/references/bin/gh-pr-inline-comment reply <number-or-url> <comment-id> --body-file .tmp/pr-feedback-reply.md
```
9. `gh pr comment`는 PR-level comment에만 쓴다. Do not answer a code-line comment with a PR-level comment.

## Reply Style

답글은 짧게:

- 무엇을 바꿨는지
- 왜 comment가 해결되는지
- 어떤 검증을 했는지
- 반영하지 않았다면 이유와 tradeoff

## Output

한국어로 보고:

- active feedback count
- 항목별 상태: fixed / replied / deferred / needs user decision
- verification summary
- inline comment id/url and reply summary
