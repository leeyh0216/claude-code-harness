#!/usr/bin/env python3
"""Out-of-band Jira status transitions for Claude Code hooks.

The script intentionally prints nothing on success so Jira automation does not
consume Claude context. Failures are written to the local harness log.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_CONFIG = {
    "branch_key_pattern": r"([A-Z][A-Z0-9]+-[0-9]+)",
    "todo_status": "해야 할 일",
    "in_progress_status": "진행 중",
    "in_pending_status": "In Pending",
    "acli_view_command": "acli jira workitem view {key} --json",
    "acli_transition_command": "acli jira workitem transition --key {key} --status {status} --yes",
    "log_file": ".claude/harness/logs/jira-hook.log",
    "state_file": ".claude/harness/state/jira-active.json",
}


@dataclass(frozen=True)
class Config:
    branch_key_pattern: str
    todo_status: str
    in_progress_status: str
    in_pending_status: str
    acli_view_command: str
    acli_transition_command: str
    log_file: Path
    state_file: Path


def main() -> int:
    event = sys.argv[1] if len(sys.argv) > 1 else ""
    project_dir = Path(os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())).resolve()
    config = load_config(project_dir)

    try:
        consume_stdin()
        key = extract_key_from_branch(project_dir, config.branch_key_pattern)
        if not key:
            return 0

        current_status = get_current_status(project_dir, config, key)
        if event == "prompt":
            ensure_prompt_state(project_dir, config, key, current_status)
        elif event in {"stop", "session-end"}:
            ensure_pending_state(project_dir, config, key, current_status, event)
        else:
            log(config, f"unknown event ignored: {event}")
        return 0
    except Exception as exc:  # Hooks should not break Claude workflow.
        log(config, f"error: {type(exc).__name__}: {exc}")
        return 0


def load_config(project_dir: Path) -> Config:
    raw = dict(DEFAULT_CONFIG)
    global_harness = Path(os.environ.get("CLAUDE_HARNESS_DIR") or Path.home() / ".claude").expanduser()
    for config_path in (global_harness / "harness" / "config.yaml", project_dir / ".claude" / "harness" / "config.yaml"):
        if config_path.exists():
            raw.update(parse_simple_yaml(config_path.read_text(encoding="utf-8")))

    def path_value(name: str) -> Path:
        value = str(raw[name])
        path = Path(value)
        return path if path.is_absolute() else project_dir / path

    return Config(
        branch_key_pattern=str(raw["branch_key_pattern"]),
        todo_status=str(raw["todo_status"]),
        in_progress_status=str(raw["in_progress_status"]),
        in_pending_status=str(raw["in_pending_status"]),
        acli_view_command=str(raw["acli_view_command"]),
        acli_transition_command=str(raw["acli_transition_command"]),
        log_file=path_value("log_file"),
        state_file=path_value("state_file"),
    )


def parse_simple_yaml(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or ":" not in stripped:
            continue
        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()
        if (value.startswith('"') and value.endswith('"')) or (
            value.startswith("'") and value.endswith("'")
        ):
            value = value[1:-1]
        values[key] = value
    return values


def consume_stdin() -> None:
    if not sys.stdin.isatty():
        _ = sys.stdin.read()


def extract_key_from_branch(project_dir: Path, pattern: str) -> str | None:
    result = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=project_dir,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if result.returncode != 0:
        return None
    branch = result.stdout.strip()
    match = re.search(pattern, branch)
    return match.group(1) if match else None


def get_current_status(project_dir: Path, config: Config, key: str) -> str | None:
    command = format_command(config.acli_view_command, key=key, status="")
    result = subprocess.run(
        command,
        cwd=project_dir,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        log(config, f"status lookup failed for {key}: {compact(result.stderr)}")
        return None
    return extract_status(result.stdout)


def ensure_prompt_state(project_dir: Path, config: Config, key: str, current_status: str | None) -> None:
    if current_status == config.in_progress_status:
        write_state(config, key, "prompt", current_status)
        return
    transition(project_dir, config, key, config.todo_status)
    transition(project_dir, config, key, config.in_progress_status)
    write_state(config, key, "prompt", config.in_progress_status)


def ensure_pending_state(
    project_dir: Path,
    config: Config,
    key: str,
    current_status: str | None,
    event: str,
) -> None:
    if current_status == config.in_pending_status:
        write_state(config, key, event, current_status)
        return
    if current_status == config.in_progress_status:
        transition(project_dir, config, key, config.in_pending_status)
    else:
        transition(project_dir, config, key, config.todo_status)
        transition(project_dir, config, key, config.in_pending_status)
    write_state(config, key, event, config.in_pending_status)


def transition(project_dir: Path, config: Config, key: str, status: str) -> None:
    command = format_command(config.acli_transition_command, key=key, status=status)
    result = subprocess.run(
        command,
        cwd=project_dir,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if result.returncode != 0:
        log(config, f"transition failed for {key} -> {status}: {compact(result.stderr)}")


def format_command(template: str, *, key: str, status: str) -> list[str]:
    return shlex.split(template.format(key=key, status=status))


def extract_status(output: str) -> str | None:
    try:
        payload = json.loads(output)
    except json.JSONDecodeError:
        return extract_status_from_text(output)
    return find_status_value(payload)


def find_status_value(value: Any) -> str | None:
    if isinstance(value, dict):
        for key in ("status", "statusName", "state"):
            found = value.get(key)
            if isinstance(found, str):
                return found
            if isinstance(found, dict):
                nested = find_status_value(found)
                if nested:
                    return nested
        for nested in value.values():
            found = find_status_value(nested)
            if found:
                return found
    if isinstance(value, list):
        for item in value:
            found = find_status_value(item)
            if found:
                return found
    return None


def extract_status_from_text(output: str) -> str | None:
    for line in output.splitlines():
        if "status" not in line.lower():
            continue
        _, _, value = line.partition(":")
        if value.strip():
            return value.strip()
    return None


def write_state(config: Config, key: str, event: str, status: str | None) -> None:
    config.state_file.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "key": key,
        "event": event,
        "status": status,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    config.state_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def log(config: Config, message: str) -> None:
    config.log_file.parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).isoformat()
    with config.log_file.open("a", encoding="utf-8") as handle:
        handle.write(f"{timestamp} {message}\n")


def compact(value: str) -> str:
    return " ".join(value.strip().split())[:500]


if __name__ == "__main__":
    raise SystemExit(main())
