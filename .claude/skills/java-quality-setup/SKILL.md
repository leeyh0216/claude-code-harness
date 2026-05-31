---
name: java-quality-setup
description: Add or update Java project quality tooling only when the user explicitly asks for JaCoCo, Checkstyle, PMD, SpotBugs, or Semgrep setup.
---

# Java Quality Setup

## Safety Contract

Use this skill only for a user-named Java project. Do not add JaCoCo, Checkstyle, PMD, SpotBugs, Semgrep, or CI changes during normal review/implementation work.

CI files are out of scope unless the user explicitly changes that decision. Never edit README, CLAUDE, or WORKFLOW files as part of this skill.

## Default Paths

- Global harness source: `${CLAUDE_HARNESS_DIR:-$HOME/.claude}/semgrep/java-harness.yml`
- Project Semgrep copy: `.semgrep/claude-harness-java.yml`
- Project-specific rules: `.semgrep/project.yml`

## Workflow

1. Confirm the request names the target project and requested tools.
2. Inspect the existing build first:
```bash
find . -maxdepth 3 \( -name pom.xml -o -name build.gradle -o -name build.gradle.kts \) -print
```
3. For Semgrep setup, run:
```bash
.claude/skills/java-quality-setup/references/bin/java-quality-setup --semgrep
```
4. Read the JSON output before continuing. If `missing_tools` is non-empty, ask the user about one missing tool at a time. Do not install anything from the default setup command.
5. On macOS, propose `brew install semgrep` as the default Semgrep install option. If `brew` is unavailable, present `pipx install semgrep` as the alternative.
6. Install a missing local tool only after explicit user approval and only with an explicit method:
```bash
.claude/skills/java-quality-setup/references/bin/java-quality-setup --install semgrep --method brew
.claude/skills/java-quality-setup/references/bin/java-quality-setup --install semgrep --method pipx
```
7. Edit `pom.xml` only when the user explicitly asks for Maven quality plugins. JaCoCo, Checkstyle, PMD, and SpotBugs are configured through Maven, not local CLI installs. Keep changes narrow and preserve existing plugin management style.
8. Do not edit CI. Report the local commands the user can run.
9. Verify with the smallest available commands:
```bash
semgrep --validate --config .semgrep/claude-harness-java.yml
semgrep --config .semgrep/claude-harness-java.yml --config .semgrep/project.yml src/main/java src/test/java
mvn test
```

If `semgrep` or `mvn` is missing, report that as skipped with the command that was attempted.

The setup script must always emit JSON. Its JSON includes `missing_tools` and `install_options` for local tools such as Semgrep, and install command results are also emitted as JSON.

## Output

Always report:

- Changed files
- Tools added or skipped
- Semgrep rule IDs copied into the project
- Verification commands and results
- Remaining ambiguity, especially build profile, plugin versions, or multi-module ownership
