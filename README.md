# Claude Code Harness

Claude Code harness for spec-driven implementation, local review, GitHub PR review feedback, Jira lifecycle hooks, and structured verification.

The harness is stored under `.claude/` so it can be copied into `~/.claude` or adapted per project.

## Contents

- `.claude/CLAUDE.md`: global operating instructions
- `.claude/WORKFLOW.md`: end-to-end workflow
- `.claude/rules/`: Java and Spring engineering rules
- `.claude/skills/`: Claude Code skills and skill-local helper scripts
- `.claude/hooks/`: Jira lifecycle and static-check hooks
- `.claude/semgrep/`: Semgrep rules for Java/Spring checks
- `.claude/tests/`: harness regression tests

## Quick Verify

```bash
python3 -m unittest discover -s .claude/tests -p 'test_*.py'
.claude/skills/harness/references/bin/verify-harness
.claude/skills/harness/references/bin/smoke-check
semgrep --validate --config .claude/semgrep/java-harness.yml
```

See `.claude/README.md` for detailed usage.
