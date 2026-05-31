# Claude Harness Scaffold

This scaffold contains Jira hooks, deterministic static checks, compact test summaries, project rules, and workflow skills.

This is a Claude Code harness. MCP is not used.

## Work process

See `.claude/WORKFLOW.md`.

Normal flow:

`spec` -> `implement` -> `review` -> `commit` -> `pr` -> `pr-feedback` is one end-to-end cycle. Run 5 cycles by default for harness validation.

The main agent stays as orchestrator. Subagents perform the actual changes and verification where possible; small document edits and integration patches may be done directly.

Use `jira` only for explicit manual Jira operations. Prompt/stop/session Jira transitions are handled by hooks.

## Jira lifecycle

| Event | Policy |
|---|---|
| No Jira key in branch | no-op |
| `UserPromptSubmit` + `진행 중` | no-op |
| `UserPromptSubmit` + other status | `해야 할 일` -> `진행 중` |
| `Stop` + `진행 중` | `In Pending` |
| `Stop` + `In Pending` | no-op |
| `Stop` + other status | `해야 할 일` -> `In Pending` |
| `SessionEnd` | same as `Stop` |

## Files

| File | Purpose |
|---|---|
| `.claude/settings.json` | Claude Code hook wiring |
| `.claude/hooks/jira-on-prompt.sh` | `UserPromptSubmit` entrypoint |
| `.claude/hooks/jira-on-stop.sh` | `Stop` entrypoint |
| `.claude/hooks/jira-on-session-end.sh` | `SessionEnd` entrypoint |
| `.claude/hooks/jira_transition.py` | Branch key extraction, status lookup, transition logic |
| `.claude/hooks/static-check-on-edit.sh` | `PostToolUse` entrypoint for edited Java files |
| `.claude/hooks/static_check.py` | Dependency-free Java/Spring static checks |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/implement/references/bin/test-summary` | Implement-local test command wrapper that emits compact JSON |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/implement/references/bin/project-check-summary` | Implement-local project check wrapper that emits compact JSON |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/implement/references/bin/coverage-summary` | Implement-local coverage summary wrapper that emits compact JSON |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/review/references/bin/test-summary` | Review-local test command wrapper that emits compact JSON |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/commit/references/bin/jira-key` | Commit-local branch Jira key extractor |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/jira/references/bin/jira-key` | Jira-local branch Jira key extractor |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/pr-review/references/bin/gh-pr-inline-comment` | PR review-local wrapper for GitHub PR line comments through `gh` |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/pr-feedback/references/bin/gh-pr-inline-comment` | PR feedback-local wrapper for GitHub PR line comment replies through `gh` |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/harness/references/bin/smoke-check` | Creates a sample project and validates hooks/scripts |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/harness/references/bin/verify-harness` | Verifies skills, workflow, and smoke-check results |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/spec/references/bin/spec-ambiguity` | Measures unresolved spec ambiguity as JSON |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/spec/references/bin/spec-next-number` | Suggests the next 3-digit BE/FE spec number as JSON |
| `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/spec/references/bin/spec-scaffold` | Creates a source-of-truth spec scaffold |
| `.claude/harness/config.yaml` | Jira status names and ACLI command templates |
| `.claude/WORKFLOW.md` | Recommended end-to-end work process |
| `.claude/skills/implement/SKILL.md` | Implementation workflow and report format |
| `.claude/skills/review/SKILL.md` | Local code review workflow |
| `.claude/skills/commit/SKILL.md` | Commit workflow with `[티켓명]` subject prefix |
| `.claude/skills/pr/SKILL.md` | GitHub PR creation/update workflow |
| `.claude/skills/pr-feedback/SKILL.md` | Team review feedback handling with `gh` comments |
| `.claude/skills/pr-review/SKILL.md` | Reviewing another person's PR |
| `.claude/skills/jira/SKILL.md` | Explicit Jira operations with Markdown bodies |

## Notes

- Jira key extraction is script-owned, not Claude-owned.
- Use the current skill's `references/bin` helper when a skill needs a script. Do not point ordinary skills at `skills/harness/references/bin`.
- Successful hooks produce no output.
- Failures are logged to `.claude/harness/logs/jira-hook.log`.
- The default branch pattern is `([A-Z][A-Z0-9]+-[0-9]+)`.
- The default commands assume ACLI supports:
  - `acli jira workitem view {key} --json`
  - `acli jira workitem transition --key {key} --status {status} --yes`

## Static checks

The static-check hook runs after `Write`, `Edit`, or `MultiEdit` and scans edited Java files only.

This is a global harness. Static checks should stay dependency-free and project-agnostic. Do not add Checkstyle, formatter plugins, repository-specific build rules, or CI changes here; use each project repository's own configuration for that. Project quality setup belongs in a project setup skill such as `java-quality-setup` when available.

Manual runs:

```bash
.claude/hooks/static_check.py --all
.claude/hooks/static_check.py --changed
.claude/hooks/static_check.py --staged
.claude/hooks/static_check.py src/main/java/example/Order.java
```

Current checks include:

- Lombok `@Data`, `@Setter`, unsafe `@ToString`
- setter methods, method/field naming, primitive `boolean` in request DTOs
- controller method validation missing `@Validated`, request body parameters missing `@Valid`, and unconstrained simple path/query parameters
- Spring `@Value`, `@ComponentScan`, missing `@Validated` or component constraints on `@ConfigurationProperties`
- `@EntityGraph`, positional query parameters, bulk update/delete query patterns
- JPA associations missing explicit `fetch = FetchType.LAZY`
- `@Transactional` on controllers and orchestration/workflow classes
- exception logging with `e.getMessage()`, string-concatenated logs, generic `RuntimeException`
- generated test/build artifacts in changed files
- Java test methods missing JUnit annotations, missing `@DisplayName`, and Java `assert` usage in tests

Suppress a false positive only with a narrow comment:

```java
// claude-static-check: ignore RULE_ID
```

## Test summary

Use `test-summary` instead of reading raw test output when implementing or reviewing. Read raw build/test logs only after `test-summary`, `project-check-summary`, or `coverage-summary` is insufficient, and then inspect only the shortest necessary excerpt.

```bash
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/implement/references/bin/test-summary -- mvn test
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/implement/references/bin/test-summary -- pytest --junitxml=.tmp/test-results/pytest.xml
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/implement/references/bin/test-summary -- npx vitest --run --reporter=junit --outputFile=.tmp/test-results/vitest.xml
```

It parses JUnit XML from Maven Surefire/Failsafe, pytest, Vitest/Jest-style reporters, and common report directories. If no XML report is found, it returns the command exit code and a short output tail.

## Harness verification

Run the compact verifier after changing rules, skills, hooks, or scripts:

```bash
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/harness/references/bin/verify-harness
```

For only script-level behavior, run:

```bash
${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/harness/references/bin/smoke-check
```

## Script output policy

Script output defaults to structured JSON. Human-readable output must be opt-in through an explicit flag or separate mode.

## Spec policy

Specs are the source of truth. Keep the number of spec documents minimal by updating an existing spec when it covers the change. Split specs when BE and FE are implemented together: BE uses `001`-`499`, FE uses `500`-`999`, always 3 digits.

## Moved paths

The `.claude/harness/bin/*` scripts were moved, not deleted:

| Old path | New path |
|---|---|
| `.claude/harness/bin/*` | `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/harness/references/bin/*` |
| `.claude/harness/bin/spec-*` | `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/skills/spec/references/bin/spec-*` |
