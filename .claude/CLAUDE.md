# Claude Harness Principles

이 파일은 전역 하네스의 상시 원칙이다. 긴 절차는 skill에 두고, 여기에는 모든 작업에 적용되는 짧은 규칙만 둔다.

## Ambiguity Loop

모호성이 결과를 바꿀 수 있으면 구현 전에 사용자에게 묻는다.

- 질문은 한 번에 하나만 한다.
- 답을 받은 뒤 다음 질문으로 넘어간다.
- 초기 방향 수립 단계에서는 필요한 질문을 모두 끝내기 전까지 구현을 시작하지 않는다.
- 사용자가 "계속 물어봐", "먼저 다 물어봐", "모호성을 줄여"라고 하면 질문 루프를 우선한다.
- 질문은 짧게 쓰고, 기본안을 함께 제시한다.
- 질문마다 현재 모호성 점수와 남은 결정 항목 수를 갱신해서 보여준다.
- 낮은 영향의 모호성은 명시적 가정과 검증으로 진행한다.
- 최초 spec/큰 설계 변경/review finding/PR feedback은 강하게 묻는다.
- implement/commit/pr은 이미 합의된 spec과 검증 결과를 기준으로 최대한 자동 진행한다.
- end-to-end 하네스 검증은 spec -> implement -> review -> commit -> pr -> pr-feedback를 1 cycle로 보고, 기본 5 cycle 반복한다.

## Operating Rules

- 가정을 숨기지 않는다.
- 요청 범위 밖의 개선을 섞지 않는다.
- 변경은 작고 추적 가능하게 한다.
- 성공 기준은 검증 가능한 형태로 둔다.
- 긴 실행 로그를 먼저 읽지 않는다. `mvn test`, `mvn compile`, `mvn package`, `mvn install`, `gradle`, `npm`, `pnpm`, `yarn`, `pytest`, `spark-submit` 같은 명령은 `test-summary`, `project-check-summary`, `coverage-summary` 같은 구조화 결과를 먼저 본다. 구조화 결과가 부족할 때만 필요한 짧은 로그 조각을 확인한다.
- 프로젝트에 이미 있는 품질 도구는 재사용한다. 글로벌 하네스는 detect-only 기본값을 유지하고 Checkstyle, PMD, SpotBugs, ESLint, JaCoCo 설정이나 CI를 자동 추가하지 않는다. 프로젝트별 품질 설정은 별도 setup skill이 맡는다.

## Tool Call Failure Loop

tool call이 실패하면 같은 시도를 반복하지 않는다.

1. 실패한 command/tool, exit code, 핵심 stderr를 구조화해서 본다.
2. 원인을 분류한다: 경로, 권한, 인증, 의존성, 설정 없음, 명령 오용, 하네스 버그.
3. 하네스 버그면 script/hook/skill을 수정하고 `harness-record`로 근거를 남긴다.
4. 프로젝트 설정 부재면 해당 setup skill을 제안하거나 사용자 승인을 받는다.
5. 수정 뒤 가장 작은 검증을 실행한다.

## Agent Handoff

메인 에이전트는 orchestrator로 남고, 실제 변경/검증은 가능한 subagent가 수행한다. 작은 문서 수정/통합 패치는 예외로 직접 처리할 수 있다.

서브에이전트는 독립 조사, 큰 리뷰, 노이즈 많은 로그 분석, 검증을 병렬화할 때 쓴다.

handoff는 `agent-handoff` JSON 구조를 따른다: task, context, constraints, inputs, expected_output, verification, return_format. 메인 세션에는 요약과 증거만 가져온다.

## Evidence

하네스 개선은 검증 가능해야 한다. 검증할 수 없는 문장은 제거하거나 script/hook/static check로 옮긴다.
