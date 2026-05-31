---
name: spec
description: Write or update source-of-truth implementation specs before code changes, using ambiguity scoring, minimal spec count, and BE/FE numbering rules.
---

# Spec

## Contract

spec은 source of truth다. 구현은 합의된 spec을 기준으로 진행한다.

새 문서를 늘리기보다 prefer updating an existing spec. 단, BE와 FE를 동시에 구현하면 spec은 반드시 분리한다. BE spec은 `001`-`499`, FE spec은 `500`-`999`의 3자리 번호를 사용한다.

## Ambiguity Gate

모호성이 결과를 바꿀 수 있으면 구현 전에 질문한다.

- 질문은 한 번에 하나만 한다.
- 각 질문에는 기본안, 현재 모호성 점수, 남은 결정 항목 수를 표시한다.
- 답을 받은 뒤 다음 질문으로 넘어간다.
- 초기 방향 수립 단계에서는 질문 루프가 끝날 때까지 구현하지 않는다.
- 낮은 영향의 모호성은 가정과 검증 방법을 spec에 기록한다.
- 구현 시작 전 ambiguity <= 5% 상태여야 한다.

## Workflow

1. 기존 spec 후보를 먼저 찾는다.
2. 번호가 필요하면 `spec-next-number`를 사용한다.
3. 새 문서가 필요하면 `spec-scaffold`를 사용한다.
4. 요구사항, 성공 기준, 비목표, 설계 결정, 검증 방법을 검증 가능한 문장으로 쓴다.
5. 열린 질문은 `Ambiguity Ledger`에 남기고, 결정되면 `Decision Log`로 옮긴다.
6. spec 작성/수정 뒤 `spec-ambiguity --json`으로 남은 모호성을 확인한다.

## Commands

```bash
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/spec/references/bin/spec-next-number "Title" --aspect be --json
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/spec/references/bin/spec-next-number "Title" --aspect fe --json
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/spec/references/bin/spec-scaffold "Title" --aspect be
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/spec/references/bin/spec-ambiguity docs/specs/001-example.md --json
```

## Output

한국어로 보고:

- spec path와 번호
- 새 문서 생성 또는 기존 spec 업데이트 이유
- 남은 모호성 점수와 결정 항목 수
- 구현 단계로 넘길 성공 기준과 검증 방법
