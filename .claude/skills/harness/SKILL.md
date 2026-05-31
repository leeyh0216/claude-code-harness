---
name: harness
description: Maintain the Claude Code global harness, skills, hooks, static checks, and helper scripts with verifier-backed changes and structured JSON outputs.
---

# Harness

## Contract

Claude Code 기준 전역 하네스를 정비한다. MCP는 사용하지 않는다.

메인 에이전트는 orchestrator로 남는다. 실제 코드 변경, 스크립트 변경, 테스트, 반복 검증은 가능한 subagent handoff로 위임하고, 메인 세션에는 요약과 증거만 가져온다. 작은 문서 수정이나 통합 패치는 메인 세션에서 직접 처리할 수 있다.

## Workflow

1. 현재 파일 상태를 먼저 확인하고, 다른 에이전트의 변경을 되돌리지 않는다.
2. 질문이 필요하면 한 번에 하나만 묻고, 매 질문에 모호성 점수와 남은 결정 항목 수를 표시한다.
3. 초기 방향 수립 단계에서는 질문 루프가 끝날 때까지 구현하지 않는다.
4. 하네스 변경은 rule, skill, hook/static check, script 중 검증 가능한 위치에 둔다.
5. 반복 명령은 `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/harness/references/bin` 아래 스크립트로 유지한다.
6. 모든 스크립트 출력은 구조화 JSON을 기본값으로 한다. 사람이 읽는 출력은 명시 옵션으로만 둔다.
7. 긴 실행 로그를 먼저 읽지 않는다. `mvn`, `gradle`, `npm`, `pnpm`, `yarn`, `pytest`, `spark-submit` 계열은 `test-summary`, `project-check-summary`, `coverage-summary` 결과를 먼저 보고, 부족한 경우 필요한 짧은 조각만 확인한다.
8. project quality setup은 프로젝트별 setup skill이 맡는다. 글로벌 하네스는 detect-only 기본값을 유지하고 CI 설정을 변경하지 않는다.
9. `java-quality-setup` skill이 있으면 제안할 수 있지만, 이 하네스 문서가 그 존재를 요구하지 않는다.

## Verification

하네스 변경 후 실행한다:

```bash
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/harness/references/bin/verify-harness
```

스크립트 동작만 바뀌었으면 추가로 실행한다:

```bash
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/harness/references/bin/smoke-check
```

## Evidence

최종 보고에는 변경 파일, 실행 명령, 구조화 결과, 남은 충돌/모호성을 포함한다. 검증할 수 없는 rule/skill 문장은 제거하거나 검증 방법을 붙인다.
