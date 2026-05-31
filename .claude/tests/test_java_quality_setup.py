#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SETUP_BIN = ROOT / ".claude" / "skills" / "java-quality-setup" / "references" / "bin" / "java-quality-setup"
HARNESS = ROOT / ".claude" / "semgrep" / "java-harness.yml"


class JavaQualitySetupTest(unittest.TestCase):
    def make_project(self, tmp: str) -> Path:
        return Path(tmp)

    def run_setup(self, project: Path, *args: str, path: str = "") -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(SETUP_BIN), *args],
            cwd=project,
            env={**os.environ, "PATH": path, "CLAUDE_HARNESS_DIR": str(ROOT / ".claude")},
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def test_semgrep_setup_reports_missing_tool_and_install_options_without_installing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            completed = self.run_setup(project, "--semgrep")

        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["schema_version"], "java-quality-setup.v1")
        self.assertTrue(payload["success"])
        self.assertEqual(payload["missing_tools"][0]["name"], "semgrep")
        self.assertEqual(payload["install_options"][0]["default_method"], "brew")
        methods = {item["method"] for item in payload["install_options"][0]["options"]}
        self.assertEqual(methods, {"brew", "pipx"})
        self.assertFalse(payload["policy"]["local_cli_install"])
        self.assertEqual(payload["actions"][0]["name"], "semgrep")

    def test_install_runs_only_when_explicit_tool_and_method_are_supplied(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            bin_dir = project / "bin"
            marker = project / "brew-ran"
            bin_dir.mkdir()
            brew = bin_dir / "brew"
            brew.write_text(
                textwrap.dedent(
                    f"""\
                    #!/bin/sh
                    echo "$@" > {marker}
                    echo "installed semgrep"
                    """
                ),
                encoding="utf-8",
            )
            brew.chmod(brew.stat().st_mode | stat.S_IXUSR)

            completed = self.run_setup(
                project,
                "--install",
                "semgrep",
                "--method",
                "brew",
                path=str(bin_dir),
            )

            payload = json.loads(completed.stdout)
            marker_exists = marker.exists()
            marker_text = marker.read_text(encoding="utf-8").strip() if marker_exists else ""

        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        self.assertTrue(marker_exists)
        self.assertEqual(marker_text, "install semgrep")
        self.assertTrue(payload["success"])
        self.assertEqual(payload["actions"][0]["name"], "install")
        result = payload["actions"][0]["result"]
        self.assertEqual(result["command"], ["brew", "install", "semgrep"])
        self.assertEqual(result["exit_code"], 0)
        self.assertTrue(result["success"])
        self.assertIn("installed semgrep", "\n".join(result["stdout_tail"]))

    def test_install_requires_explicit_method(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = self.make_project(tmp)
            completed = self.run_setup(project, "--install", "semgrep")

        self.assertNotEqual(completed.returncode, 0)
        self.assertEqual(completed.stdout, "")
        self.assertIn("--install requires --method", completed.stderr)


if __name__ == "__main__":
    unittest.main()
