"""中文：验证版本化目录、精确派发与降级。 English: Exercise exact dispatch, versioning and fallback."""

from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from cp_runtime import g6_catalog as catalog, g6_route_settings as settings
from cp_runtime import g6_capability_source as source, g6_user_intent as intent
from cp_runtime.g6_flexible_policy import decide
from cp_runtime.routing_contract import RoutingError
from tests.test_g6_flexible_policy import inputs

ROOT = Path(__file__).resolve().parents[1]


class V8RoutingTests(unittest.TestCase):
    def setUp(self):
        self.digest = catalog.digest_for("desktop-catalog-v3")
        self.directory = catalog.for_digest(self.digest)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        home = patch.dict(os.environ, CODEX_HOME=self.temp.name)
        home.start()
        self.addCleanup(home.stop)

    def test_all_72_authorized_combinations(self):
        self.assertEqual(len(self.directory.profiles), 24)
        for role in ("worker", "explorer", "cp_review_compatibility_regression"):
            for name, row in self.directory.profiles.items():
                with self.subTest(role=role, name=name):
                    args = inputs()
                    args["agent_type"] = role
                    pair = (row["model"], row["effort"])
                    self.assertEqual(name, catalog.for_digest(self.digest).lookup(*pair))
                    args["capability"] = source.project(self.directory, {pair}, True, {pair}, set())
                    args["capability"]["source_ref"] = None
                    decision = decide(**args, policy_digest=self.digest, explicit_user_profile=name)
                    params = decision["exact_tool_parameters"]
                    self.assertEqual((params["model"], params["reasoning_effort"]), pair)
                    self.assertEqual(params["fork_turns"], "none")
                    self.assertEqual(decision["planning_units"], row["planning_units"])

    def test_defaults_and_explicit_exclusions(self):
        args = inputs()
        args["capability"]["available_profiles"] = list(self.directory.profiles)
        for kind, target in (("ordinary", "g62-sol-medium"), ("unknown", "g62-sol-medium"),
                             ("lookup", "g6-luna-low"), ("cross_domain_adjudication", "g63-astra-medium"),
                             ("visual", "g61-terra-medium"), ("complex_engineering", "g63-astra-high")):
            args["facts"].update(task_kind=kind, task_kind_source="script_verified", source_refs=["sha256:" + "a"*64])
            self.assertEqual(decide(**args, policy_digest=self.digest)["approved_profile"], target)
        args["capability"]["available_profiles"] = ["g62-astra-medium", "g62-sol-medium"]
        self.assertIsNone(decide(**args, policy_digest=self.digest,
                                 explicit_user_profile="g63-astra-medium")["exact_tool_parameters"])
        for invalid in ("persistent", "max", "ultra", "xhigh"):
            directive = intent.parse("model=gpt-6.3-astra reasoning_effort=" + invalid)
            with self.assertRaises(RoutingError):
                intent.selected(directive, self.directory)
        args["capability"]["available_profiles"] = list(self.directory.profiles)
        args["budget"]["astra_active"] = 1
        self.assertNotIn("astra", decide(**args, policy_digest=self.digest)["approved_profile"])

    def test_v3_explicit_command_and_unmapped_host_pair(self):
        pair = ("gpt-6.3-astra", "medium")
        selected = intent.selected(intent.parse("model=gpt-6.3-astra reasoning_effort=medium"), self.directory)
        self.assertEqual(selected["profile_id"], "g63-astra-medium")
        self.assertIsNone(intent.parse("不要使用 gpt-6.3-astra medium"))
        for provider, native in [({pair}, set()), (set(), {pair})]:
            self.assertEqual(source.project(self.directory, provider, True, native, {pair})["available_profiles"], [])
        self.assertIsNone(self.directory.lookup("future-model", "medium"))
        self.assertIsNone(catalog.for_digest(catalog.digest_for("desktop-catalog-v2")).lookup(*pair))

    def test_new_install_and_pinned_selection(self):
        Path(self.temp.name, "cp-assistant-v6-state.json").write_text("{}", encoding="utf-8")
        with patch("cp_runtime.g6_runtime_support.installed_task_scope_support",
                   return_value={"supported": True, "version": "8.0.0"}):
            self.assertEqual(settings.selected_digest(ROOT), self.digest)
            self.assertEqual(settings.selection(ROOT, "show")["current_digest"], self.digest)
            preview = settings.selection(ROOT, "preview", catalog.LEGACY_ID, 0)
            settings.selection(ROOT, "apply", catalog.LEGACY_ID, 0, preview["request_ref"])
            self.assertEqual(settings.selected_digest(ROOT), catalog.LEGACY)
            self.assertEqual(settings.selection(ROOT, "show")["revision"], 1)

    def test_ledger_bound_default_and_replay(self):
        from cp_runtime import g6_budget_v1 as budget, g6_routing_study as study
        from cp_runtime.routing_contract import ref
        from datetime import datetime, timezone

        path = Path(self.temp.name) / "root.jsonl"
        Path(self.temp.name, "cp-assistant-v6-state.json").write_text("{}", encoding="utf-8")
        with patch("cp_runtime.g6_runtime_support.installed_task_scope_support",
                   return_value={"supported": True, "version": "8.0.0"}):
            state = budget.initialize(path, identity_value=settings._binding(ROOT),
                                      host_session_id="test-session", repo_path=ROOT,
                                      task_id="ledger", authorization_ref=ref("fixture"))
        self.assertEqual(state["root"]["policy_digest"], self.digest)
        baseline = path.read_bytes()
        args = inputs()
        args.pop("budget")
        args["facts"].update(identity=state["root"]["identity"], task_id="ledger",
                             task_kind="complex_engineering", task_kind_source="user_direct",
                             source_refs=[ref("category")])
        now = datetime.now(timezone.utc).isoformat()
        args["decision_time"] = now
        args["capability"]["available_profiles"] = list(self.directory.profiles)
        request = budget.prepare(path, **args)
        permit = request["permit_id"]
        params = request["decision"]["exact_tool_parameters"]
        self.assertEqual(params["model"], "gpt-6.3-astra")
        self.assertEqual(params["reasoning_effort"], "high")
        budget.approve_and_reserve(path, permit_id=permit, host_call_id="call", session_id="test-session",
                                   cwd=ROOT, args=params, now=now)
        budget.record_receipt(path, host_call_id="call", disposition="created",
                              agent_path="/root/work_a", proof_ref=ref("proof"))
        active = budget.snapshot(budget.read_budget(path), work_item_id="status", depth=0)
        self.assertEqual(active["active_groups"]["astra"], 1)
        self.assertEqual(active["inflight_reserved_units"], 16)
        for _ in range(2):
            budget.record_terminal(path, agent_path="/root/work_a", outcome="PASS", proof_ref=ref("done"))
        settled = budget.snapshot(budget.read_budget(path), work_item_id="status", depth=0)
        self.assertEqual((settled["completed_charged_units"], settled["active_calls"]), (16, 0))
        self.assertTrue(path.read_bytes().startswith(baseline))
        self.assertEqual(study.compare(ROOT, catalog.CURRENT_ID, [path])["rows"][0]["candidate"], "g63-astra-high")
        self.assertEqual(study.compare(ROOT, "desktop-catalog-v2", [path])["rows"][0]["candidate"], "g6-sol-medium")

    def test_execution_guard_accepts_exact_v3_and_refuses_cross_catalog(self):
        for policy, ok in (("desktop-catalog-v3", True), ("desktop-catalog-v2", False)):
            folder = Path(self.temp.name) / policy
            proc = subprocess.run([sys.executable, str(ROOT / "skills/engineering-quality-delivery/scripts/execution_guard.py"),
                                   "init", "--state-dir", str(folder), "--task-id", "v8", "--repo-path", str(ROOT),
                                   "--reviewer-policy", policy, "--model-profile", "g63-astra-medium"],
                                  capture_output=True, text=True, timeout=30)
            self.assertEqual(proc.returncode == 0, ok, proc.stderr)
            if ok:
                state = json.loads((folder / "execution-state.json").read_text(encoding="utf-8"))
                self.assertEqual(state["routing"]["reviewer_policy"]["policy_digest"], self.digest)
