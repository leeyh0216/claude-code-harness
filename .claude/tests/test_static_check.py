#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STATIC_CHECK = ROOT / ".claude" / "hooks" / "static_check.py"
SEMGREP_RULES = ROOT / ".claude" / "semgrep" / "java-harness.yml"
PROJECT_CHECK_SUMMARY = ROOT / ".claude" / "skills" / "harness" / "references" / "bin" / "project-check-summary"


class StaticCheckTest(unittest.TestCase):
    def run_static_check(self, project: Path, *paths: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, str(STATIC_CHECK), *(str(path) for path in paths)],
            cwd=project,
            env={**os.environ, "CLAUDE_PROJECT_DIR": str(project)},
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )

    def test_good_java_outputs_passing_json_contract(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            source = project / "src/main/java/com/example/GoodOrderController.java"
            source.parent.mkdir(parents=True)
            source.write_text(
                textwrap.dedent(
                    """
                    package com.example;

                    import jakarta.validation.Valid;
                    import jakarta.validation.constraints.Pattern;
                    import org.springframework.validation.annotation.Validated;
                    import org.springframework.web.bind.annotation.PathVariable;
                    import org.springframework.web.bind.annotation.RequestBody;
                    import org.springframework.web.bind.annotation.RestController;

                    @Validated
                    @RestController
                    class GoodOrderController {
                        CreateOrderResponse create(
                                @Pattern(regexp = "\\\\d{12}") @PathVariable String orderNo,
                                @Valid @RequestBody CreateOrderRequest request
                        ) {
                            return new CreateOrderResponse(orderNo, request.gift());
                        }

                        record CreateOrderRequest(Boolean gift) {
                        }

                        record CreateOrderResponse(String orderNo, Boolean gift) {
                        }
                    }
                    """
                ).strip()
                + "\n",
                encoding="utf-8",
            )

            completed = self.run_static_check(project, source)

        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["schema_version"], "static-check.v1")
        self.assertEqual(payload["status"], "pass")
        self.assertTrue(payload["success"])
        self.assertEqual(payload["summary"]["violations"], 0)

    def test_bad_java_outputs_failing_json_contract_and_violations(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            source = project / ".tmp/TEST-generated.xml"
            source.parent.mkdir(parents=True)
            source.write_text("<testsuite tests=\"1\"/>\n", encoding="utf-8")

            completed = self.run_static_check(project, source)

        self.assertEqual(completed.returncode, 2, completed.stderr + completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["schema_version"], "static-check.v1")
        self.assertEqual(payload["status"], "fail")
        self.assertFalse(payload["success"])
        rule_ids = {item["rule_id"] for item in payload["violations"]}
        self.assertEqual(rule_ids, {"HARNESS_GENERATED_ARTIFACT_COMMITTED"})

    def test_bad_java_is_left_to_semgrep(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            source = project / "src/main/java/com/example/BadOrderController.java"
            source.parent.mkdir(parents=True)
            source.write_text(
                textwrap.dedent(
                    """
                    package com.example;

                    import lombok.Data;
                    import org.springframework.beans.factory.annotation.Value;
                    import org.springframework.stereotype.Controller;
                    import org.springframework.transaction.annotation.Transactional;

                    @Data
                    @Controller
                    class BadOrderController {
                        @Value("${order.endpoint}")
                        private String BadEndpoint;

                        @Transactional
                        public void BadMethod() {
                        }
                    }
                    """
                ).strip()
                + "\n",
                encoding="utf-8",
            )

            completed = self.run_static_check(project, source)

        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["status"], "pass")
        self.assertEqual(payload["summary"]["violations"], 0)


class SemgrepHarnessTest(unittest.TestCase):
    expected_rule_ids = {
        "JAVA_EXCEPTION_LOG_OBJECT",
        "JAVA_FIELD_NAMING",
        "JAVA_GENERIC_RUNTIME_EXCEPTION",
        "JAVA_LOG_PARAMETERIZED",
        "JAVA_LOMBOK_DATA",
        "JAVA_LOMBOK_SETTER",
        "JAVA_METHOD_CAMEL_CASE",
        "JAVA_SETTER_METHOD",
        "JAVA_TEST_DISPLAY_NAME",
        "JAVA_TEST_MISSING_TEST_ANNOTATION",
        "JAVA_TEST_NO_ASSERT_KEYWORD",
        "JAVA_TOSTRING_WHITELIST",
        "SPRING_BULK_MUTATION_QUERY",
        "SPRING_CONFIG_PROPERTIES_VALIDATED",
        "SPRING_CONFIG_PROPERTY_CONSTRAINT",
        "SPRING_CONTROLLER_TRANSACTIONAL",
        "SPRING_CONTROLLER_VALIDATED",
        "SPRING_ENTITY_LAZY_ASSOCIATION",
        "SPRING_HTTP_PARAM_CONSTRAINT",
        "SPRING_NO_COMPONENT_SCAN",
        "SPRING_NO_ENTITY_GRAPH",
        "SPRING_NO_VALUE",
        "SPRING_ORCHESTRATION_TRANSACTIONAL",
        "SPRING_QUERY_POSITIONAL_PARAM",
        "SPRING_REQUEST_BODY_VALID",
        "SPRING_REQUEST_BOOLEAN_WRAPPER",
    }

    def test_semgrep_harness_contains_migrated_rule_ids(self) -> None:
        text = SEMGREP_RULES.read_text(encoding="utf-8")
        rule_ids = set(re.findall(r"^  - id: ([A-Za-z0-9_.-]+)$", text, flags=re.MULTILINE))
        self.assertTrue(self.expected_rule_ids.issubset(rule_ids), self.expected_rule_ids - rule_ids)
        self.assertIn("rules:\n", text)

    def test_semgrep_harness_yaml_syntax_when_parser_available(self) -> None:
        if not shutil.which("ruby"):
            self.skipTest("ruby YAML parser is not available")
        completed = subprocess.run(
            ["ruby", "-e", 'require "yaml"; YAML.load_file(ARGV.fetch(0))', str(SEMGREP_RULES)],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

    def test_semgrep_validate_or_fixture_expected_mapping(self) -> None:
        fixture = textwrap.dedent(
            """
            package com.example.controller;

            import lombok.Data;
            import org.springframework.beans.factory.annotation.Value;
            import org.springframework.stereotype.Controller;
            import org.springframework.transaction.annotation.Transactional;

            @Data // EXPECT: JAVA_LOMBOK_DATA
            @Controller
            class BadOrderController {
                @Value("${order.endpoint}") // EXPECT: SPRING_NO_VALUE
                private String BadEndpoint; // EXPECT: JAVA_FIELD_NAMING

                @Transactional // EXPECT: SPRING_CONTROLLER_TRANSACTIONAL
                public void BadMethod(Exception e) { // EXPECT: JAVA_METHOD_CAMEL_CASE
                    log.info("id=" + "1"); // EXPECT: JAVA_LOG_PARAMETERIZED
                    log.error("failed {}", e.getMessage()); // EXPECT: JAVA_EXCEPTION_LOG_OBJECT
                    throw new RuntimeException("failed"); // EXPECT: JAVA_GENERIC_RUNTIME_EXCEPTION
                }

                record CreateOrderRequest(boolean gift) { // EXPECT: SPRING_REQUEST_BOOLEAN_WRAPPER
                }
            }
            """
        ).strip()
        expected = set(re.findall(r"EXPECT: ([A-Z_]+)", fixture))
        text = SEMGREP_RULES.read_text(encoding="utf-8")
        rule_ids = set(re.findall(r"^  - id: ([A-Za-z0-9_.-]+)$", text, flags=re.MULTILINE))
        self.assertTrue(expected.issubset(rule_ids), expected - rule_ids)

        if shutil.which("semgrep"):
            with tempfile.TemporaryDirectory() as tmp:
                project = Path(tmp)
                source = project / "src/main/java/com/example/controller/BadOrderController.java"
                source.parent.mkdir(parents=True)
                source.write_text(fixture + "\n", encoding="utf-8")
                completed = subprocess.run(
                    ["semgrep", "--config", str(SEMGREP_RULES), "--json", str(source)],
                    cwd=project,
                    text=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    check=False,
                )
            self.assertIn(completed.returncode, {0, 1}, completed.stderr)
            payload = json.loads(completed.stdout)
            found = {item["check_id"] for item in payload.get("results", [])}
            found = found | {check_id.rsplit(".", 1)[-1] for check_id in found}
            self.assertTrue(expected.intersection(found), completed.stdout + completed.stderr)

    def test_project_check_summary_parses_semgrep_json(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            report = project / ".tmp/semgrep-claude-harness.json"
            report.parent.mkdir(parents=True)
            report.write_text(
                json.dumps(
                    {
                        "results": [
                            {
                                "check_id": "JAVA_LOMBOK_DATA",
                                "path": "src/main/java/com/example/Bad.java",
                                "start": {"line": 7, "col": 5},
                                "extra": {
                                    "severity": "WARNING",
                                    "message": "Lombok @Data is not allowed.",
                                },
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )

            completed = subprocess.run(
                [sys.executable, str(PROJECT_CHECK_SUMMARY)],
                cwd=project,
                env={**os.environ, "CLAUDE_PROJECT_DIR": str(project)},
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )

        self.assertEqual(completed.returncode, 1, completed.stderr + completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["status"], "fail")
        self.assertEqual(payload["findings"][0]["tool"], "semgrep")
        self.assertEqual(payload["findings"][0]["rule_id"], "JAVA_LOMBOK_DATA")

    def test_project_check_summary_detects_nested_node_package_and_junit_module(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            frontend = project / "frontend"
            frontend.mkdir()
            (frontend / "package.json").write_text(
                json.dumps(
                    {
                        "scripts": {
                            "lint": "eslint .",
                            "typecheck": "tsc --noEmit",
                            "test": "vitest run",
                        }
                    }
                ),
                encoding="utf-8",
            )
            (frontend / "tsconfig.json").write_text('{"compilerOptions": {}}\n', encoding="utf-8")
            frontend_report = frontend / ".tmp/test-results/junit.xml"
            frontend_report.parent.mkdir(parents=True)
            frontend_report.write_text(
                textwrap.dedent(
                    """\
                    <testsuite name="frontend" tests="4" failures="0" errors="0" skipped="0">
                      <testcase classname="Widget" name="renders"/>
                      <testcase classname="Widget" name="submits"/>
                      <testcase classname="Widget" name="validates"/>
                      <testcase classname="Widget" name="reports"/>
                    </testsuite>
                    """
                ),
                encoding="utf-8",
            )
            backend = project / "backend"
            backend.mkdir()
            (backend / "pom.xml").write_text("<project />\n", encoding="utf-8")
            backend_report = backend / "target/surefire-reports/TEST-com.example.BackendTest.xml"
            backend_report.parent.mkdir(parents=True)
            backend_report.write_text(
                textwrap.dedent(
                    """\
                    <testsuite name="com.example.BackendTest" tests="8" failures="0" errors="0" skipped="0">
                      <testcase classname="BackendTest" name="case1"/>
                      <testcase classname="BackendTest" name="case2"/>
                      <testcase classname="BackendTest" name="case3"/>
                      <testcase classname="BackendTest" name="case4"/>
                      <testcase classname="BackendTest" name="case5"/>
                      <testcase classname="BackendTest" name="case6"/>
                      <testcase classname="BackendTest" name="case7"/>
                      <testcase classname="BackendTest" name="case8"/>
                    </testsuite>
                    """
                ),
                encoding="utf-8",
            )

            completed = subprocess.run(
                [sys.executable, str(PROJECT_CHECK_SUMMARY)],
                cwd=project,
                env={**os.environ, "CLAUDE_PROJECT_DIR": str(project)},
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )

        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertTrue(payload["detected"]["npm"])
        self.assertTrue(payload["detected"]["eslint"])
        self.assertTrue(payload["detected"]["typescript"])
        self.assertTrue(payload["detected"]["node_test"])
        self.assertTrue(payload["detected"]["maven"])
        self.assertEqual(payload["tests"]["total"], 12)
        self.assertEqual(len(payload["tests"]["reports"]), 2)
        reports = {report["module"]: report for report in payload["tests"]["reports"]}
        self.assertEqual(set(reports), {"backend", "frontend"})
        self.assertEqual(reports["backend"]["path"], "backend/target/surefire-reports/TEST-com.example.BackendTest.xml")
        self.assertEqual(reports["backend"]["total"], 8)
        self.assertEqual(reports["frontend"]["path"], "frontend/.tmp/test-results/junit.xml")
        self.assertEqual(reports["frontend"]["total"], 4)

    def test_project_check_summary_run_configured_uses_nested_package_cwd(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            frontend = project / "frontend"
            frontend.mkdir()
            (frontend / "package.json").write_text(
                json.dumps({"scripts": {"lint": "echo lint", "typecheck": "echo typecheck", "test": "echo test"}}),
                encoding="utf-8",
            )
            bin_dir = project / "bin"
            bin_dir.mkdir()
            marker = project / "npm-cwds.txt"
            npm = bin_dir / "npm"
            npm.write_text(
                textwrap.dedent(
                    f"""\
                    #!/bin/sh
                    pwd >> {marker}
                    echo "$@"
                    """
                ),
                encoding="utf-8",
            )
            npm.chmod(npm.stat().st_mode | stat.S_IXUSR)

            completed = subprocess.run(
                [sys.executable, str(PROJECT_CHECK_SUMMARY), "--run-configured"],
                cwd=project,
                env={**os.environ, "CLAUDE_PROJECT_DIR": str(project), "PATH": str(bin_dir)},
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            marker_text = marker.read_text(encoding="utf-8")

        self.assertEqual(completed.returncode, 0, completed.stderr + completed.stdout)
        payload = json.loads(completed.stdout)
        self.assertEqual([item["tool"] for item in payload["runs"]], ["node-lint", "node-typecheck", "node-test"])
        self.assertEqual({item["module"] for item in payload["runs"]}, {"frontend"})
        self.assertEqual({item["cwd"] for item in payload["runs"]}, {"frontend"})
        self.assertEqual([str(Path(line).resolve()) for line in marker_text.splitlines()], [str(frontend.resolve())] * 3)
        self.assertTrue(all("output_tail" in item for item in payload["runs"]))
        self.assertTrue(all("stdout" not in item and "stderr" not in item for item in payload["runs"]))


if __name__ == "__main__":
    unittest.main()
