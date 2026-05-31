#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
SPEC_BIN = ROOT / ".claude" / "skills" / "spec" / "references" / "bin"


class SpecToolsTest(unittest.TestCase):
    def test_next_number_uses_three_digit_be_and_fe_ranges(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs/specs"
            docs.mkdir(parents=True)
            (docs / "001-order-api.md").write_text("# Order API\n", encoding="utf-8")
            (docs / "500-order-ui.md").write_text("# Order UI\n", encoding="utf-8")

            be = subprocess.run(
                [sys.executable, str(SPEC_BIN / "spec-next-number"), "Payment API", "--docs-dir", str(docs), "--aspect", "be"],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )
            fe = subprocess.run(
                [sys.executable, str(SPEC_BIN / "spec-next-number"), "Payment UI", "--docs-dir", str(docs), "--aspect", "fe"],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )

        self.assertEqual(be.returncode, 0, be.stderr)
        self.assertEqual(fe.returncode, 0, fe.stderr)
        be_payload = json.loads(be.stdout)
        fe_payload = json.loads(fe.stdout)
        self.assertEqual(be_payload["schema_version"], "spec-next-number.v1")
        self.assertEqual(be_payload["status"], "ok")
        self.assertEqual(be_payload["number"], "002")
        self.assertEqual(be_payload["range_start"], "001")
        self.assertEqual(be_payload["range_end"], "499")
        self.assertEqual(fe_payload["number"], "501")
        self.assertEqual(fe_payload["range_start"], "500")
        self.assertEqual(fe_payload["range_end"], "999")
        self.assertIn("Split BE and FE specs", be_payload["policy"])

    def test_scaffold_sets_aspect_from_split_policy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            docs = Path(tmp) / "docs/specs"
            created = subprocess.run(
                [sys.executable, str(SPEC_BIN / "spec-scaffold"), "Checkout UI", "--docs-dir", str(docs), "--aspect", "fe"],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
            )

            payload = json.loads(created.stdout)
            path = Path(payload["path"])
            text = path.read_text(encoding="utf-8")

        self.assertEqual(created.returncode, 0, created.stderr)
        self.assertEqual(payload["schema_version"], "spec-scaffold.v1")
        self.assertEqual(payload["status"], "created")
        self.assertEqual(payload["number"], "500")
        self.assertEqual(payload["aspect"], "fe")
        self.assertIn('spec: "500"', text)
        self.assertIn('aspect: "fe"', text)

    def test_ambiguity_default_output_is_json_with_status(self) -> None:
        completed = subprocess.run(
            [sys.executable, str(SPEC_BIN / "spec-ambiguity"), "-"],
            input="# Complete\n\n## Problem\nResolved.\n",
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        payload = json.loads(completed.stdout)
        self.assertEqual(payload["schema_version"], "spec-ambiguity.v1")
        self.assertIn(payload["status"], {"pass", "fail"})
        self.assertIn("ambiguity_percent", payload)


if __name__ == "__main__":
    unittest.main()
