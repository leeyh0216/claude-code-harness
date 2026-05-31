#!/usr/bin/env python3
"""Small dependency-free static checks for Claude Code hooks.

The hook reads Claude Code tool JSON from stdin and checks edited paths.
It can also be run manually:

  .claude/hooks/static_check.py --all
  .claude/hooks/static_check.py path/to/File.java

Output is JSON so skills can consume it without reading raw logs.

Java/Spring source rules live in .claude/semgrep/java-harness.yml. This global
hook intentionally stays dependency-free so it still works when Semgrep is not
installed or not configured in the target project.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


JAVA_SUFFIX = ".java"
GENERATED_ARTIFACT_PATTERNS = (
    re.compile(r"(^|/)\.tmp/"),
    re.compile(r"(^|/)target/"),
    re.compile(r"(^|/)build/"),
    re.compile(r"(^|/)surefire-reports/"),
    re.compile(r"(^|/)failsafe-reports/"),
    re.compile(r"(^|/)test-results/"),
    re.compile(r"(^|/)reports/"),
    re.compile(r"(^|/)junit[^/]*\.xml$"),
    re.compile(r"(^|/)TEST-[^/]*\.xml$"),
)
GENERATED_ARTIFACT_ALLOWED_PATTERNS = (
    re.compile(r"(^|/)\.tmp/.*\.md$"),
)


@dataclass(frozen=True)
class Violation:
    rule_id: str
    path: Path
    line: int
    message: str
    suggestion: str

    def format(self, root: Path) -> str:
        try:
            rel = self.path.relative_to(root)
        except ValueError:
            rel = self.path
        return (
            f"{rel}:{self.line} [{self.rule_id}] {self.message}\n"
            f"  fix: {self.suggestion}"
        )

    def to_dict(self, root: Path) -> dict[str, object]:
        try:
            rel = self.path.relative_to(root).as_posix()
        except ValueError:
            rel = self.path.as_posix()
        return {
            "rule_id": self.rule_id,
            "path": rel,
            "line": self.line,
            "message": self.message,
            "suggestion": self.suggestion,
        }


def project_root() -> Path:
    env_root = os.environ.get("CLAUDE_PROJECT_DIR")
    if env_root:
        return Path(env_root).resolve()
    return Path.cwd().resolve()


def hook_file_paths(root: Path) -> list[Path]:
    try:
        payload = json.load(sys.stdin)
    except json.JSONDecodeError:
        return []

    tool_input = payload.get("tool_input") or {}
    candidates: list[str] = []

    for key in ("file_path", "path"):
        value = tool_input.get(key)
        if isinstance(value, str):
            candidates.append(value)

    for key in ("file_paths", "paths"):
        value = tool_input.get(key)
        if isinstance(value, list):
            candidates.extend(str(item) for item in value if isinstance(item, str))

    return [resolve_path(root, item) for item in candidates]


def resolve_path(root: Path, value: str) -> Path:
    path = Path(value)
    if not path.is_absolute():
        path = root / path
    return path.resolve()


def all_java_files(root: Path) -> list[Path]:
    excluded = {".git", ".claude", "build", "target", "node_modules", ".gradle"}
    result: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name not in excluded]
        for filename in filenames:
            if filename.endswith(JAVA_SUFFIX):
                result.append(Path(dirpath, filename).resolve())
    return result


def git_changed_files(root: Path) -> list[Path]:
    try:
        diff_completed = subprocess.run(
            ["git", "diff", "--name-only", "--diff-filter=ACMR", "HEAD"],
            cwd=root,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        untracked_completed = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard"],
            cwd=root,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        return []
    if diff_completed.returncode != 0:
        return []
    lines = diff_completed.stdout.splitlines()
    if untracked_completed.returncode == 0:
        lines.extend(untracked_completed.stdout.splitlines())
    return [resolve_path(root, line) for line in lines]


def git_staged_files(root: Path) -> list[Path]:
    try:
        completed = subprocess.run(
            ["git", "diff", "--cached", "--name-only", "--diff-filter=ACMR"],
            cwd=root,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    except OSError:
        return []
    if completed.returncode != 0:
        return []
    return [resolve_path(root, line) for line in completed.stdout.splitlines()]


def scan_path(path: Path, root: Path, *, allow_tmp_markdown: bool) -> list[Violation]:
    if not path.exists():
        return []
    try:
        rel = path.relative_to(root).as_posix()
    except ValueError:
        rel = path.as_posix()
    if allow_tmp_markdown and any(pattern.search(rel) for pattern in GENERATED_ARTIFACT_ALLOWED_PATTERNS):
        return []
    if any(pattern.search(rel) for pattern in GENERATED_ARTIFACT_PATTERNS):
        return [
            Violation(
                "HARNESS_GENERATED_ARTIFACT_COMMITTED",
                path,
                1,
                "Generated test/build artifact is part of the change.",
                "Remove generated output from the commit and keep verification results in the PR/report.",
            )
        ]
    return []


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Claude harness static checks.")
    parser.add_argument("paths", nargs="*", help="Files to scan. If omitted, read Claude hook JSON from stdin.")
    parser.add_argument("--all", action="store_true", help="Scan all Java files under the project.")
    parser.add_argument("--staged", action="store_true", help="Scan staged Java files.")
    parser.add_argument("--changed", action="store_true", help="Scan files changed from HEAD.")
    parser.add_argument("--quiet-ok", action="store_true", help="Print nothing when there are no findings.")
    return parser.parse_args()


def main() -> int:
    root = project_root()
    args = parse_args()

    if args.all:
        paths = all_java_files(root)
        allow_tmp_markdown = True
    elif args.staged:
        paths = git_staged_files(root)
        allow_tmp_markdown = False
    elif args.changed:
        paths = git_changed_files(root)
        allow_tmp_markdown = True
    elif args.paths:
        paths = [resolve_path(root, item) for item in args.paths]
        allow_tmp_markdown = True
    else:
        paths = hook_file_paths(root)
        allow_tmp_markdown = True

    unique_paths = sorted(set(paths))
    violations: list[Violation] = []
    for path in unique_paths:
        violations.extend(scan_path(path, root, allow_tmp_markdown=allow_tmp_markdown))

    payload = {
        "schema_version": "static-check.v1",
        "status": "pass" if not violations else "fail",
        "tool": "static_check",
        "success": not violations,
        "root": str(root),
        "scanned_files": [
            path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix()
            for path in unique_paths
        ],
        "summary": {
            "files": len(unique_paths),
            "violations": len(violations),
        },
        "violations": [violation.to_dict(root) for violation in violations],
    }

    if not violations:
        if not args.quiet_ok:
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
