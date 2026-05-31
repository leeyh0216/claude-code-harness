---
name: review
description: Review local user-authored code changes after implementation. Use when the user asks to review their code, run a self-review, inspect current changes, or continue the review phase; report findings first in Korean and fix items interactively.
---

# Review

## Contract

현재 로컬 변경을 리뷰한다. 남의 PR은 `pr-review`, 팀원이 단 PR 피드백 처리는 `pr-feedback`을 쓴다.

Claude Code 기준이며 MCP는 사용하지 않는다.

목표는 버그, 회귀, 누락 테스트, 도메인 모델 훼손, 트랜잭션/영속성 위험, API 계약 변경, rule 위반을 찾는 것이다. 스타일만의 문제는 hook/formatter가 맡을 수 있을 때 낮춘다.

## Workflow

1. 상태와 diff를 확인한다:
```bash
git status --porcelain
git diff --name-status
git diff
```
2. touched path에 해당하는 `.claude/rules/**`만 읽는다.
3. 먼저 `.claude/hooks/static_check.py --changed`를 실행한다.
4. 테스트/빌드 결과는 raw log보다 `references/bin/test-summary`, `references/bin/project-check-summary`, `references/bin/coverage-summary` 구조화 결과를 먼저 본다.
5. deterministic finding은 hook/static-check coverage로 옮길 수 있는지 판단한다.
6. 리뷰 순서: 외부 동작 -> 도메인/entity -> transaction -> repository/query/fetch/lock -> test -> 유지보수성.
7. 항목은 심각도 순으로 제시한다.
8. 수정은 사용자와 한 항목씩 결정한다. 사용자가 요청하기 전에는 모든 항목을 조용히 일괄 수정하지 않는다.

## Finding Shape

```text
[Severity] file:line
Issue: ...
Impact: ...
Context: ...
Suggested fix: ...
Decision needed: ...
```

## Output

한국어로, 가능하면 첫 응답은 한 화면:

- Findings 먼저
- Open questions / assumptions
- Verification performed or skipped
- Short change summary

Finding이 없으면 명확히 말하고, 남은 test gap이나 residual risk만 짧게 남긴다.

## Fix Mode

사용자가 항목을 고르면:

1. 해당 코드와 테스트를 다시 읽는다.
2. 좁게 수정한다.
3. 가장 작은 검증을 실행한다.
4. 해결 여부와 남은 위험을 보고한다.
