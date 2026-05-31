---
name: commit
description: Create a git commit from the current intended changes. Use only when the user explicitly asks to commit, commit changes, amend a commit, or summarize and commit; do not create a PR.
disable-model-invocation: true
---

# Commit

## Contract

요청 범위의 변경만 커밋한다. PR 생성, push, Jira 변경은 따로 요청받을 때만 한다.

Claude Code 기준이며 MCP는 사용하지 않는다.

Jira key는 모델이 추측하지 않는다. 필요하면 스크립트만 사용한다:

```bash
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/commit/references/bin/jira-key
```

## Workflow

1. 상태를 확인한다:
```bash
git status --porcelain
git diff --name-status
git diff
```
2. 커밋할 파일을 의도 단위로 고른다. 관련 없는 변경은 건드리지 않는다.
3. 검증이 오래됐으면 가장 작은 유효 검증을 실행한다.
4. 파일을 path로 명시해서 stage한다. 관련 없는 변경이 있으면 `git add .`를 쓰지 않는다.
5. stage 후 `.claude/hooks/static_check.py --staged`를 실행한다.
6. commit subject는 `[티켓명]`으로 시작한다. 예: `[ABC-123] feat: preserve cancellation reason`
7. 본문은 business context와 전체 의도를 요약한다. 파일/클래스 나열은 피한다.
8. non-interactive `git commit -m ...` 또는 `-F <file>`을 사용한다.

## Message Rule

기본 형식:

```text
[ABC-123] feat(scope): business summary

Business context, user-visible impact, and verification.
```

저장소 convention이 있으면 `[티켓명]` prefix 뒤에서 따른다. 없으면 Conventional Commits를 사용한다.

## Safety

- ticket key가 없으면 커밋 전에 사용자에게 물어본다.
- amend/rebase/reset/force-push는 명시 요청이 있을 때만 한다.
- `--no-verify`는 사용자가 명시하고 이유가 있을 때만 쓴다.

## Output

한국어로 보고:

- commit hash와 subject
- staged files
- verification summary
- untouched unrelated changes
