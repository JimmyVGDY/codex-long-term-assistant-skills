"""中文：真实仓库和合成 JUnit 报告的交付边界。 English: Git fixtures and synthetic JUnit evidence."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from cp_runtime.common import RuntimeContractError
from cp_runtime.fix_evidence import capture, _observations
from cp_runtime.inspection import inspect
from cp_runtime.project import onboard_project
from cp_runtime.resume import build_resume_view, render_resume_text
from cp_runtime.evidence import record_evidence

RED = b'<testsuite><testcase classname="s" name="fix"><failure message="wrong sum"/></testcase><testcase classname="s" name="valid"/></testsuite>'
GREEN = RED.replace(b'<failure message="wrong sum"/>', b'')


class EngineeringTests(unittest.TestCase):
    def git(self, *args):
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.repo = self.base / "code"
        self.repo.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "Local Test")
        self.git("config", "user.email", "fixture@example.invalid")
        self.test_file = self.repo / "test_sum.py"
        self.test_file.write_text("assert add(2, 2) == 4\n", encoding="utf-8")
        self.file = self.repo / "sum.py"
        self.file.write_text("def add(a, b): return a\n", encoding="utf-8")
        self.git("add", ".")
        self.git("commit", "-qm", "fixture")
        self.profile = onboard_project(self.repo, "v8", "fixture", self.base / "profile").profile_path

    def test_control_and_binding(self):
        report, before = self.base / "report.xml", self.base / "before.json"
        args = dict(repo=self.repo, profile=self.profile, task="fix", report=report, test_file=self.test_file,
                    case="s::fix", control="s::valid", marker="wrong sum")
        report.write_bytes(RED)
        old = capture(**args)
        self.assertNotIn("wrong sum", json.dumps(old))
        before.write_text(json.dumps(old), encoding="utf-8")
        report.write_bytes(GREEN)
        with self.assertRaisesRegex(ValueError, "FIX_UNCHANGED_BASELINE"):
            capture(**args, before=before)
        self.file.write_text("def add(a, b): return a+b\n", encoding="utf-8")
        result = capture(**args, before=before, artifact=self.file)
        self.assertEqual(result["observed"], "PAIRED_PASS")
        self.assertEqual(result["execution_authorization"], "NONE")
        self.test_file.write_text("assert True\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "FIX_BEFORE_MISMATCH"):
            capture(**args, before=before)
        old["baseline"] = "1" * 64
        before.write_text(json.dumps(old), encoding="utf-8")
        with self.assertRaises(RuntimeContractError):
            capture(**args, before=before)

    def test_wrong_reason_skip_error_and_empty_assertion(self):
        for payload in (GREEN, RED.replace(b"wrong sum", b"import failed"), RED.replace(b"failure", b"error"),
                        RED.replace(b'name="valid"/>', b'name="valid"><skipped/></testcase>'),
                        RED.replace(b"valid", b"fix"), b"<!DOCTYPE z>" + RED, b"<testsuite/>"):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                _observations(payload, "s::fix", "s::valid", "wrong sum", True)

    def test_read_only_scan_transitive_boundary_and_controls(self):
        sample = {"src/renderer/app.ts": "import { check } from '../core';",
                  "src/core.ts": "export { check } from './hash';",
                  "src/hash.ts": "import { createHash } from 'node:crypto';",
                  "src/renderer/types.ts": "import type { Stats } from 'node:fs';",
                  "src/renderer/only.ts": "import { type Stats } from 'node:fs';",
                  "src/a.js": "import './b';", "src/b.js": "import './a';",
                  "src/migrations/001_a.sql": "select 1;", "src/migrations/001_b.sql": "select 2;",
                  "src/shared/misc.ts": "export const unused = 1;",
                  "src/.env": "SAMPLE_DUMMY=example-value", "package.json": "{}"}
        for key, value in sample.items():
            path = self.repo / key
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_text(value, encoding="utf-8")
        self.git("add", "-f", ".")
        self.git("commit", "-qm", "changes")
        self.assertEqual(inspect(self.repo)["coverage"]["scanned"], 0)
        result = inspect(self.repo, "deep", ["KNOWN-1"])
        self.assertEqual(result["deferred_issue_ids"], ["KNOWN-1"])
        self.assertTrue(result["coverage"]["scan_completed"])
        self.assertFalse(result["coverage"]["complete_within_limits"])
        self.assertIn("DYNAMIC_IMPORTS_ALIASES_AND_EXTERNAL_CONSUMERS_NOT_PROVEN", result["unknowns"])
        self.assertEqual(result["facts"]["tracked_sensitive_names"], 1)
        self.assertNotIn("example-value", json.dumps(result))
        self.assertNotIn("src/.env", json.dumps(result))
        self.assertTrue({"DEPENDENCY_CYCLE", "MIGRATION_VERSION_REUSED", "NO_STATIC_CONSUMER"} <=
                        {h["kind"] for h in result["hints"]})
        self.assertEqual([h["path"] for h in result["hints"] if h["kind"] == "RENDERER_SERVER_DEPENDENCY"],
                         [["src/renderer/app.ts", "src/core.ts", "src/hash.ts"]])
        self.git("diff", "--exit-code", "HEAD")

    def test_resume_explains_commits_dirty_and_scoped_evidence(self):
        proof = self.base / "proof.json"
        record_evidence(proof, "ev", self.profile, "task", self.repo, "review", "test",
                        "valid", "case", "fixture", ["sum.py"])
        self.file.write_text("def add(a, b): return a + b\n", encoding="utf-8")
        self.git("add", "sum.py")
        self.git("commit", "-qm", "change")
        (self.repo / ".env").write_text("ignored", encoding="utf-8")
        self.git("add", "-f", ".env")
        view = build_resume_view(self.repo, self.profile, task_id="task", evidence_paths=[proof])
        delta = view["repository"]["drift"]
        self.assertEqual((delta["commits_added"], delta["worktree_paths"]), (1, 1))
        self.assertEqual(delta["sample"], ["sum.py"])
        self.assertIn("review/ev", render_resume_text(view))
        self.assertEqual(view["evidence"][0]["freshness"], "STALE")
