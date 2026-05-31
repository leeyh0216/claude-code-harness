# Claude 업무 프로세스

일반 기능 작업은 아래 흐름을 기본으로 한다.

| Phase | Skill | Gate |
|---|---|---|
| 설계가 필요함 | `spec` | 기존 spec skill 사용. 새로 만들지 않는다. |
| 구현 | `implement` | 코드와 테스트 구현, review-ready report 출력 |
| 내 코드 리뷰 | `review` | findings를 사용자와 하나씩 결정하고 수정 |
| 커밋 | `commit` | 의도 파일만 stage, `[티켓명]` subject |
| PR 생성/갱신 | `pr` | Summary, Review Guide, Verification, Risks 포함 |
| 팀원 피드백 | `pr-feedback` | inline comment는 같은 thread에 답변, 반복 |
| Jira 수동 작업 | `jira` | 명시 요청만 처리. lifecycle은 hook 담당 |

Claude Code 기준 프로세스이며 MCP는 사용하지 않는다.

## 최소 개입 지점

사용자는 아래 세 지점에서만 자세히 개입한다.

1. `implement` 결과 보고: Review Order와 Change Map을 보고 방향이 맞는지 판단한다.
2. `review` findings: 항목별로 고칠지, 보류할지, 다른 방식으로 갈지 결정한다.
3. `pr-feedback` 항목: 팀원 코멘트별 tradeoff와 답변 방식을 결정한다.

그 외 반복 작업은 script/hook으로 처리한다.

## 모호성 질문 규칙

- 모호성이 결과를 바꿀 수 있으면 사용자에게 묻는다.
- 질문은 한 번에 하나만 한다.
- 답을 받은 뒤 다음 질문으로 넘어간다.
- 초기 방향 수립 단계에서는 질문을 끝낼 때까지 구현하지 않는다.
- 질문마다 기본안을 제시한다.
- 질문마다 모호성 점수와 남은 결정 항목 수를 갱신한다.
- 낮은 영향의 모호성은 가정과 검증으로 진행한다.
- 하네스 end-to-end 검증은 spec -> implement -> review -> commit -> pr -> pr-feedback를 1 cycle로 보고 기본 5회 반복한다.
- 메인 에이전트는 orchestrator로 남고 실제 변경/검증은 가능한 subagent가 수행한다. 작은 문서 수정/통합 패치는 예외다.

## 효율화 원칙

- 하네스를 개선할 때는 매 반복마다 외부 레퍼런스, 공식 문서, star가 많은 Claude/AI 관련 저장소를 확인하고, 실제 설계에 반영된 내용만 research notes에 남긴다.
- 토큰 사용량을 계속 줄인다. 스킬은 짧게 유지하고, 반복 검증은 스크립트로 옮긴다.
- rule이 제대로 동작하지 않거나 rule 충돌이 보이면 rule, hook, static check 중 가장 결정적인 위치에 반영한다.
- global harness이므로 프로젝트 의존 라이브러리, 빌드 플러그인, Checkstyle 같은 formatting 강제는 기본으로 추가하지 않는다.
- 정적 체크는 Python stdlib 기반의 명확한 위험 패턴만 다룬다. 프로젝트별 formatting/build 규칙은 각 repo 설정을 따른다.
- project quality setup은 별도 setup skill이 맡는다. `java-quality-setup` skill이 있으면 제안할 수 있지만, 글로벌 하네스는 detect-only 기본값을 유지하고 CI를 변경하지 않는다.
- 변경 후에는 `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/harness/references/bin/verify-harness`를 실행한다.
- 일반 작업 환경에서는 `acceptEdits`를 기본으로 쓰고, `bypassPermissions`는 격리된 컨테이너/VM에서만 쓴다.
- 규칙은 짧고 안정적으로 유지하고, 반드시 지켜야 하는 것은 hook/static check로 옮긴다.
- 긴 실행 로그는 현재 사용하는 스킬의 `references/bin/test-summary`, `project-check-summary`, `coverage-summary`로 구조화한다.
- `mvn test`, `mvn compile`, `mvn package`, `mvn install`, `gradle`, `npm`, `pnpm`, `yarn`, `pytest`, `spark-submit` 로그를 먼저 읽지 않는다. 구조화 결과가 부족할 때만 필요한 짧은 조각을 확인한다.
- 서로 다른 작업은 컨텍스트를 분리한다.
- 모든 스크립트 출력은 구조화 JSON을 기본값으로 한다.
- 서브에이전트는 독립 조사, 큰 리뷰, 노이즈 많은 로그 분석, 검증에 사용한다.
- 사용자의 개입 지점은 구현 결과 보고, 리뷰 항목 판단, PR 피드백 대응으로 제한한다.

## 스킬 호출 기준

- 구현과 로컬 리뷰를 분리한다. `implement`는 가벼운 self-check까지만 하고, 깊은 판단은 `review`에서 한다.
- commit과 PR을 분리한다. commit은 로컬 history 품질, PR은 협업/리뷰 품질이 목적이다.
- PR-level comment와 inline code-line comment를 구분한다. 코드 라인 피드백은 `gh-pr-inline-comment` wrapper로 처리한다.
- Jira key는 모델이 추측하지 않는다. 현재 사용하는 스킬의 `references/bin/jira-key`만 사용한다.

## 반복 검증

하네스 변경 후:

```bash
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/harness/references/bin/verify-harness
```

실제 PR/피드백 흐름을 건드린 경우:

```bash
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/harness/references/bin/smoke-check
```
