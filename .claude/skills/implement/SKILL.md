---
name: implement
description: Implement a code change, bug fix, refactor, or test update from a user request, Jira context, or existing spec. Use when the user asks to implement, fix, add, change, refactor, or make tests pass; report the result in Korean with review-ready structure.
---

# Implement

## Contract

요청한 코드 변경을 끝까지 구현한다. 커밋, PR, Jira 변경, spec 작성은 사용자가 따로 요청할 때만 한다.

Claude Code 기준이며 MCP는 사용하지 않는다.

토큰을 아낀다:
- 필요한 파일과 관련 rule만 읽는다.
- 긴 로그는 읽지 말고 `references/bin/test-summary`, `references/bin/project-check-summary`, `references/bin/coverage-summary` 구조화 결과를 우선 사용한다.
- 반복 가능한 검사는 hook/static-check/script로 옮긴다.
- Do not add project-specific formatter, Checkstyle, build-plugin, or library dependencies to this global harness.

## Workflow

1. 범위 확인: 기대 동작, 영향 파일, 테스트, 기존 패턴.
2. 주변 코드와 `.claude/rules/**` 중 touched path에 해당하는 rule만 읽는다.
3. 모호하거나 다중 파일이면 짧은 계획을 먼저 말한다.
4. 가장 작은 일관된 단위로 메인 코드와 테스트를 같이 수정한다.
5. 구현 중 self-check는 가볍게 한다. 깊은 리뷰는 별도 `review` skill 단계에서 한다.
6. 검증은 좁게 시작하고 실패 원인이 이번 변경이면 고친다.
7. 최종 보고는 사용자가 눈으로 리뷰하기 쉬운 순서로 정렬한다.

## Verification

가능하면 아래를 사용한다:

```bash
.claude/hooks/static_check.py --changed
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/implement/references/bin/test-summary -- mvn test -Dtest=<TestClass>
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/implement/references/bin/test-summary -- mvn test
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/implement/references/bin/test-summary -- pytest --junitxml=.tmp/test-results/pytest.xml
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/implement/references/bin/test-summary -- npx vitest --run --reporter=junit --outputFile=.tmp/test-results/vitest.xml
```

Raw build/test output은 summary가 부족할 때만 필요한 짧은 부분만 본다.

## Report

한국어로, 가능하면 한 화면에:

- Review Order: 사용자가 볼 파일/클래스 순서
- Change Map: 주요 클래스와 메서드 변화
- Behavior: 도메인, 트랜잭션, 데이터, API, edge case 영향
- Verification: 실행 명령과 구조화 결과
- Review Points: tradeoff, 남은 위험, 확인 못 한 것

## Final Check

- 요청 동작이 실제 구현됐다.
- 도메인 로직은 domain/entity 쪽에 우선 배치했다.
- Spring controller/service/repository/entity rule을 touched path 기준으로 지켰다.
- `.claude/hooks/static_check.py --changed`를 실행했거나 생략 이유를 보고했다.
- 테스트를 추가/수정했거나 생략 이유를 보고했다.
- 결과가 `review` 단계로 넘어갈 수 있다.
