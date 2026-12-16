"""中文：从原始用户输入到只读原生结束读回的回归。 English: Regression cases for user syntax and child settlement."""
import json
import os
from pathlib import Path
import sqlite3
import unittest
from unittest.mock import patch
from datetime import datetime, timezone, timedelta

from cp_runtime import g6_user_intent as intent, g6_budget_v1 as budget
from tests import test_g6_native_context_stop_regression as fixtures
from tests import test_g6_task_scope as scope_fixtures
from cp_runtime import g6_capability_source as capability, g6_catalog as catalogs, g6_task_origin as origin
from cp_runtime.routing_contract import RoutingError


class IntentTests(unittest.TestCase):
    def test_exact_markdown_break(self):
        for tag in ("试用所选精确档位一次", "try the selected exact profile once"):
            for newline in ("\n", "\r\n"):
                for suffix in ("", "  ", "\\"):
                    message = "model=gpt-6.3-astra reasoning_effort=medium" + suffix + newline + tag + newline
                    self.assertEqual(intent.parse(message), {"choice": ["gpt-6.3-astra", "medium"],
                                                            "kind": None, "pilot_once": True})

    def test_malformed_quoted_conflicting_and_negated_are_not_pilots(self):
        cmd = "model=gpt-6.3-astra reasoning_effort=medium"
        tag = "try the selected exact profile once"
        for value in (cmd + "\\", cmd + "\\\\\n" + tag, "> " + cmd + "\\\n" + tag,
                      cmd + "\\\n" + cmd + "\n" + tag, cmd + "\\\n" + tag + "\n" + tag,
                      cmd + "\\\n" + tag + "\n" + cmd, "do not use " + cmd + "\\\n" + tag,
                      cmd + "\\\nother text\n" + tag, cmd + "\\\n\n" + tag):
            self.assertIsNone(intent.parse(value), value)


class ChildCompletionTests(unittest.TestCase):
    event = fixtures.G6NativeContextStopRegressionTests.event
    run_hook = fixtures.G6NativeContextStopRegressionTests.run_hook

    def setUp(self):
        self.role = self.agent_role = "explorer"
        fixtures.G6NativeContextStopRegressionTests.setUp(self)
        self.base = self.repo.parent
        self.db = self.home / "state_5.sqlite"
        header, final = map(json.loads, self.transcript.read_bytes().splitlines())
        header["timestamp"] = "2026-10-09T10:38:38Z"
        final["timestamp"] = "2026-10-09T10:38:39Z"
        self.native = [header, {"type": "event_msg", "timestamp": "2026-10-09T10:38:38Z",
                                "payload": {"type": "task_started", "turn_id": "child-turn"}}, final,
                       {"type": "event_msg", "timestamp": "2026-10-09T10:38:40Z",
                        "payload": {"type": "task_complete", "turn_id": "child-turn", "status": "PASS"}}]
        self.write_events()
        db = sqlite3.connect(self.db)
        try:
            db.executescript("CREATE TABLE thread_spawn_edges(parent_thread_id TEXT, child_thread_id TEXT);"
                             "CREATE TABLE threads(id TEXT, agent_path TEXT, agent_role TEXT, cwd TEXT, rollout_path TEXT);")
            db.execute("INSERT INTO thread_spawn_edges VALUES (?,?)", (self.session, self.child))
            db.execute("INSERT INTO threads VALUES (?,?,?,?,?)",
                       (self.child, self.task_path, self.role, str(self.repo), str(self.transcript)))
            db.commit()
        finally:
            db.close()
        self.parent = self.event("Stop")
        for k in ("agent_id", "agent_type", "agent_transcript_path"):
            self.parent.pop(k, None)
        self.parent["transcript_path"] = str(self.home / "sessions" / "parent.jsonl")

    def write_events(self):
        self.transcript.write_bytes(b"".join(json.dumps(event).encode() + b"\n" for event in self.native))

    def test_missing_both_child_hooks_recovers_once_on_parent_stop(self):
        db = self.db.read_bytes()
        prior = budget.read_budget(self.root)
        self.assertEqual(len(prior["terminals"]), 0)
        self.run_hook("cp_hook.py", self.parent)
        settled = budget.read_budget(self.root)
        self.assertEqual(len(settled["terminals"]), 1)
        self.assertEqual(next(iter(settled["terminals"].values()))["outcome"], "UNKNOWN")
        self.assertEqual(settled["reservations"], prior["reservations"])
        self.assertEqual(self.db.read_bytes(), db)
        self.run_hook("cp_hook.py", self.parent)
        self.assertEqual(settled["sequence"], budget.read_budget(self.root)["sequence"])

    def test_foreign_or_mismatched_source_stays_inflight(self):
        self.native[0]["payload"]["source"]["subagent"]["thread_spawn"]["parent_thread_id"] = "foreign"
        self.write_events()
        self.run_hook("cp_hook.py", self.parent)
        self.assertFalse(budget.read_budget(self.root)["terminals"])

    def test_ambiguous_turn_does_not_release_capacity(self):
        self.native.insert(1, {"type": "event_msg", "timestamp": "2026-10-09T10:38:38Z",
                               "payload": {"type": "task_started", "turn_id": "other"}})
        self.write_events()
        self.run_hook("cp_hook.py", self.parent)
        self.assertEqual(budget.snapshot(budget.read_budget(self.root), work_item_id="check",
                                         depth=0)["active_calls"], 1)

    def test_stale_header_and_foreign_index_fail_closed(self):
        self.native[0]["timestamp"] = "2026-10-09T10:38:00Z"
        self.write_events()
        self.run_hook("cp_hook.py", self.parent)
        self.assertFalse(budget.read_budget(self.root)["terminals"])
        self.native[0]["timestamp"] = "2026-10-09T10:38:38Z"
        self.write_events()
        db = sqlite3.connect(self.db)
        with db:
            db.execute("UPDATE threads SET cwd=?", (str(self.home),))
        db.close()
        self.run_hook("cp_hook.py", self.parent)
        self.assertFalse(budget.read_budget(self.root)["terminals"])

    def test_parent_tool_rechecks_late_child_without_second_call(self):
        complete = self.native.pop()
        self.write_events()
        post = dict(self.parent, hook_event_name="PostToolUse", tool_name="spawn_agent",
                    tool_response={"task_name": self.task_path}, tool_use_id="native-call-1",
                    tool_input={"task_name": self.task_path.split("/")[-1], "agent_type": self.role})
        self.run_hook("cp_hook.py", post)
        self.assertFalse(budget.read_budget(self.root)["terminals"])
        self.run_hook("cp_context.py", dict(self.parent, hook_event_name="PreToolUse"))
        self.assertFalse(budget.read_budget(self.root)["terminals"])
        self.native.append(complete)
        self.write_events()
        self.run_hook("cp_context.py", dict(self.parent, hook_event_name="PreToolUse"))
        state = budget.read_budget(self.root)
        self.assertEqual((len(state["terminals"]), len(state["reservations"])), (1, 1))
        self.assertEqual(budget.snapshot(state, work_item_id="read", depth=0)["active_calls"], 0)

    @unittest.skipUnless(os.name == "nt", "Windows short-name API")
    def test_short_directory_alias_matches_the_same_repository_and_session(self):
        import ctypes
        from cp_runtime.g6_completion import _bound_prefix
        root = self.base / "Long Directory Name For Alias Check"
        root.mkdir()
        buffer = ctypes.create_unicode_buffer(32768)
        count = ctypes.windll.kernel32.GetShortPathNameW(str(root), buffer, len(buffer))
        if not 0 < count < len(buffer) or "~" not in Path(buffer.value).name:
            self.skipTest("Short file names not enabled on this volume")
        short, full = Path(buffer.value), root.resolve()
        self.assertEqual(_bound_prefix(short, full), full)
        self.assertEqual(_bound_prefix(short / "child.jsonl", full), full / "child.jsonl")
        self.assertIsNone(_bound_prefix(short, self.repo))
        self.assertIsNone(_bound_prefix(short / ".." / "outside", full))

    def test_ambiguous_index_and_no_index_do_not_settle(self):
        db = sqlite3.connect(self.db)
        with db:
            db.execute("INSERT INTO thread_spawn_edges VALUES (?,?)", (self.session, self.child))
        db.close()
        self.run_hook("cp_hook.py", self.parent)
        self.db.unlink()
        self.run_hook("cp_hook.py", self.parent)
        self.assertFalse(self.db.exists())
        self.assertFalse(budget.read_budget(self.root)["terminals"])

    def test_active_child_allows_parent_tool_then_settles_once(self):
        from cp_runtime import g6_completion as completion
        from cp_runtime.atomic_io import native_path

        end = self.native.pop()
        self.write_events()
        with patch.dict(os.environ, CODEX_HOME=str(self.home)):
            completion.track_created(self.root, self.session, "native-call-1")
            folder = native_path(completion._folder(self.session))
        pending, = folder.glob("*.json")
        previous = pending.read_bytes()
        parent = dict(self.parent, hook_event_name="PreToolUse")
        for _ in range(2):
            self.assertEqual(self.run_hook("cp_context.py", parent), {})
            self.assertEqual(pending.read_bytes(), previous)
            self.assertFalse(budget.read_budget(self.root)["terminals"])
        self.native.append(end)
        self.write_events()
        self.assertEqual(self.run_hook("cp_context.py", parent), {})
        self.assertFalse(pending.exists())
        state = budget.read_budget(self.root)
        self.assertEqual(len(state["terminals"]), 1)
        self.assertEqual(self.run_hook("cp_context.py", parent), {})
        self.assertEqual(state["head_hash"], budget.read_budget(self.root)["head_hash"])

    def _prepare_third_child(self):
        from tests.test_g6_budget_v1 import facts, capability as available, ref
        import copy
        for number in (2, 3):
            name = "queued_child_" + str(number)
            call_id = "native-" + str(number)
            prepared = budget.prepare(self.root, facts=facts(name), capability=available(), gates=[],
                                      agent_type=self.role, task_name=name, message="Check the fixture.",
                                      decision_time="2026-10-09T10:38:00Z")
            budget.approve_and_reserve(self.root, permit_id=prepared["permit_id"], host_call_id=call_id,
                                       session_id=self.session, cwd=self.repo,
                                       args=prepared["decision"]["exact_tool_parameters"],
                                       now="2026-10-09T10:38:37Z")
            budget.record_receipt(self.root, host_call_id=call_id, disposition="created",
                                  agent_path="/root/" + name, proof_ref=ref(name))
        child = "01a1203e-51f7-73f2-aa8c-2dcdf97944d3"
        last = self.transcript.with_name("rollout-" + child + ".jsonl")
        events = copy.deepcopy(self.native)
        events[0]["payload"]["id"] = child
        events[0]["payload"]["source"]["subagent"]["thread_spawn"]["agent_path"] = "/root/" + name
        last.write_bytes(b"".join(json.dumps(e).encode() + b"\n" for e in events))
        db = sqlite3.connect(self.db)
        with db:
            db.execute("INSERT INTO thread_spawn_edges VALUES (?,?)", (self.session, child))
            db.execute("INSERT INTO threads VALUES (?,?,?,?,?)",
                       (child, "/root/" + name, self.role, str(self.repo), str(last)))
        db.close()
        return prepared, name, call_id

    def test_rotation_reaches_third_child_without_following_links(self):
        from cp_runtime import g6_completion as completion
        from cp_runtime.atomic_io import native_path

        prepared, _, _ = self._prepare_third_child()
        self.native.pop()
        self.write_events()
        parent = dict(self.parent, hook_event_name="PreToolUse")
        with patch.dict(os.environ, CODEX_HOME=str(self.home)):
            folder = native_path(completion._folder(self.session))
            markers = {}
            for i, call in enumerate(("native-call-1", "native-2", "native-3")):
                completion.track_created(self.root, self.session, call)
                marker, = set(folder.glob("*.json")) - set(markers)
                markers[marker] = marker.read_bytes()
                os.utime(marker, (1700000000 + i, 1700000000 + i))
            with patch.object(os, "utime", side_effect=NotImplementedError):
                completion.reconcile_parent(self.session, self.repo)
            self.assertFalse(budget.read_budget(self.root)["terminals"])
            self.assertEqual(markers, {p: p.read_bytes() for p in folder.glob("*.json")})
        for _ in range(3):
            self.assertEqual(self.run_hook("cp_context.py", parent), {})
            if budget.read_budget(self.root)["terminals"]:
                break
        self.assertEqual(set(budget.read_budget(self.root)["terminals"]), {prepared["permit_id"]})
        self.assertEqual(len(list(folder.glob("*.json"))), 2)

    def test_racing_parent_callbacks_release_only_completed_permit(self):
        from concurrent.futures import ThreadPoolExecutor
        prepared, name, call_id = self._prepare_third_child()
        post = dict(self.parent, hook_event_name="PostToolUse", tool_name="spawn_agent",
                    tool_response={"task_name": "/root/" + name}, tool_use_id=call_id,
                    tool_input={"task_name": name, "agent_type": self.role})
        self.run_hook("cp_hook.py", post)
        parent = dict(self.parent, hook_event_name="PreToolUse")
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: self.run_hook("cp_context.py", parent), range(2)))
        self.assertEqual(results, [{}, {}])
        state = budget.read_budget(self.root)
        self.assertEqual(set(state["terminals"]), {prepared["permit_id"]})
        self.assertEqual(len(state["reservations"]), 3)
        self.assertEqual(budget.snapshot(state, work_item_id="read", depth=0)["active_calls"], 2)

    def test_wrong_turn_or_time_cannot_settle(self):
        self.native[-1]["payload"]["turn_id"] = "foreign-turn"
        self.write_events()
        self.run_hook("cp_hook.py", self.parent)
        self.assertFalse(budget.read_budget(self.root)["terminals"])
        self.native[-1]["payload"]["turn_id"] = "child-turn"
        self.native[-1]["timestamp"] = "2026-10-09T10:37:00Z"
        self.write_events()
        self.run_hook("cp_hook.py", self.parent)
        self.assertFalse(budget.read_budget(self.root)["terminals"])

    def test_abort_or_explicit_terminal_is_distinct_from_a_generic_status(self):
        self.native[-1]["payload"].update(type="turn_aborted", status="PASS")
        self.write_events()
        self.run_hook("cp_hook.py", self.parent)
        self.assertEqual(next(iter(budget.read_budget(self.root)["terminals"].values()))["outcome"], "CANCELLED")

    def test_preserve_explicit_failure_when_final_text_is_present(self):
        self.native[-1]["payload"]["terminal_outcome"] = "FAILED"
        self.write_events()
        self.run_hook("cp_hook.py", self.parent)
        self.assertEqual(next(iter(budget.read_budget(self.root)["terminals"].values()))["outcome"], "FAILED")


class BoundInputTests(unittest.TestCase):
    setUp = scope_fixtures.TaskScopeTests.setUp
    parent = scope_fixtures.TaskScopeTests.parent
    emit = scope_fixtures.TaskScopeTests.emit
    user = scope_fixtures.TaskScopeTests.user

    def bind(self):
        return origin.observe_native_locator({"session_id": self.session, "turn_id": self.turn,
            "cwd": str(self.repo), "transcript_path": str(self.transcript),
            "hook_event_name": "PreToolUse", "tool_use_id": "call_fixture"})

    def test_raw_prompt_binds_to_one_turn_and_keeps_source_bytes(self):
        self.bind()
        message = "model=gpt-6.3-astra reasoning_effort=medium\\\n试用所选精确档位一次\n"
        original = self.user(message)[0]
        old = self.transcript.read_bytes()
        with patch("cp_runtime.g6_default_activation.resolve", return_value={
                "policy_digest": catalogs.digest_for(catalogs.CURRENT_ID)}):
            event = {"hook_event_name": "UserPromptSubmit", "session_id": self.session,
                     "turn_id": self.turn, "cwd": str(self.repo), "prompt": message}
            intent.observe(event)
            self.assertEqual(intent.read(self.session, self.turn, self.repo)["choice"], ["gpt-6.3-astra", "medium"])
            self.assertTrue(intent.read(self.session, self.turn, self.repo)["pilot_once"])
            self.assertIsNone(intent.read(self.session, "other-turn", self.repo))
            with self.assertRaisesRegex(RoutingError, "CATALOG_TURN_INTENT_CONFLICT"):
                intent.observe({**event, "prompt": message.replace("medium", "low")})
        self.assertEqual(old, self.transcript.read_bytes())
        self.assertEqual(original["text_ref"], origin.ref(message))

    def test_long_turn_index_path_preserves_one_time_choice(self):
        from cp_runtime.atomic_io import native_path
        long_home = self.base / ("long-" + "x" * 72) / "codex"
        long_home.mkdir(parents=True)
        event = {"hook_event_name": "UserPromptSubmit", "session_id": self.session,
                 "turn_id": self.turn, "cwd": str(self.repo),
                 "prompt": "model=gpt-6.3-astra reasoning_effort=medium\\\ntry the selected exact profile once"}
        with patch.dict(os.environ, CODEX_HOME=str(long_home)), patch("cp_runtime.g6_default_activation.resolve",
                return_value={"policy_digest": catalogs.digest_for(catalogs.CURRENT_ID)}):
            try:
                intent.observe(event)
                intent.observe(event)
                choice = intent.read(self.session, self.turn, self.repo)
                self.assertEqual(choice["choice"], ["gpt-6.3-astra", "medium"])
                self.assertTrue(choice["pilot_once"])
            finally:
                import shutil
                shutil.rmtree(native_path(long_home))

    def test_incomplete_or_quoted_model_listing_never_proves_a_pair(self):
        self.bind()
        listing = ("Available model overrides (optional; inherited parent model is preferred):\n"
                   "- \x60gpt-6.3-astra\x60: Example. Reasoning efforts: low, medium (default), high, ultra.")
        self.user(listing)
        hint = lambda: capability._native_list_hint(self.repo, self.session, datetime.now(timezone.utc))
        self.assertIsNone(hint())
        item = {"call_id": "call_local", "internal_chat_message_metadata_passthrough": {"turn_id": self.turn}}
        call = dict(item, type="function_call", name="list_agent_models", arguments="{}", status="completed")
        reply = dict(item, type="function_call_output", output=listing)
        self.emit("response_item", {**call, "namespace": "untrusted"})
        self.emit("response_item", reply)
        self.assertIsNone(hint())
        self.emit("response_item", call)
        self.assertIsNone(hint())
        self.emit("response_item", reply)
        pairs, witness = hint()
        self.assertEqual(pairs, {("gpt-6.3-astra", e) for e in ("low", "medium", "high")})
        self.assertTrue(witness.startswith("sha256:"))
        catalog = catalogs.for_digest(catalogs.digest_for(catalogs.CURRENT_ID))
        for provider, complete, native in ((set(), True, None), (pairs, False, None), (pairs, True, set())):
            rows = capability.project(catalog, provider, complete, native, set(), observed=pairs)
            self.assertNotIn("g63-astra-medium", rows["available_profiles"])
        projected = capability.project(catalog, pairs, True, None, set(), observed=pairs)
        self.assertEqual(projected["coverage"], "PARTIAL")
        self.assertIn("g63-astra-medium", projected["available_profiles"])
        self.assertIsNone(capability._native_list_hint(self.repo, self.session,
                          datetime.now(timezone.utc) + timedelta(minutes=6)))
        self.emit("response_item", reply)
        self.assertIsNone(hint())

    def test_tool_text_or_wrong_turn_cannot_change_approved_set(self):
        self.bind()
        listed = ("Available model overrides (optional; inherited parent model is preferred):\n"
                  "- \x60gpt-6.3-astra\x60: Example. Reasoning efforts: low, medium (default), high.")
        self.assertIsNone(capability._observed_pairs(listed + "\ntrailing text"))
        self.assertIsNone(capability._observed_pairs(listed + "\n" + listed.splitlines()[-1]))
        self.emit("response_item", {"type": "function_call", "arguments": "{}", "name": "list_agent_models",
                                     "call_id": "call_bound", "status": "completed",
                                     "internal_chat_message_metadata_passthrough": {"turn_id": self.turn}})
        self.emit("response_item", {"type": "function_call_output", "call_id": "call_bound",
                                     "internal_chat_message_metadata_passthrough": {"turn_id": "foreign"},
                                     "output": listed})
        self.assertIsNone(capability._native_list_hint(self.repo, self.session, datetime.now(timezone.utc)))

    def test_goal_requires_native_pair_and_is_revalidated(self):
        objective = "New project test"
        text = '<codex_internal_context source="user_goal">\nUser set the goal: "' + objective + '"\nUser set goal status: "active".\n</codex_internal_context>'
        wrapper = {"type": "message", "role": "user", "id": "real-goal",
                   "content": [{"type": "input_text", "text": text}],
                   "internal_chat_message_metadata_passthrough": {
                       "turn_id": "auto-compact-1", "content_item_kinds": ["user.goal"],
                       "content_item_metadata": [{"provenance": {"type": "harness", "hook": False}}]}}
        self.emit("response_item", wrapper)
        self.bind()
        self.assertFalse(origin.prepare(self.session, self.repo)["origins"])
        stamp = int(datetime.now(timezone.utc).timestamp())
        updated = {"type": "thread_goal_updated", "threadId": self.session,
                   "goal": {"threadId": self.session, "status": "active", "objective": objective,
                            "createdAt": stamp, "updatedAt": stamp, "tokensUsed": 0, "timeUsedSeconds": 0}}
        self.emit("event_msg", updated)
        self.emit("event_msg", {"type": "task_started", "turn_id": self.turn})
        self.bind()
        rows = origin.prepare(self.session, self.repo)["origins"]
        self.assertEqual(len(rows), 1)
        for malformed in ({**updated, "threadId": "different"},
                          {**updated, "goal": {**updated["goal"], "objective": "different"}},
                          {**updated, "goal": {**updated["goal"], "tokensUsed": 1}}):
            self.emit("response_item", {**wrapper, "id": "bad-goal"})
            self.emit("event_msg", malformed)
            self.emit("event_msg", {"type": "task_started", "turn_id": self.turn})
        self.bind()
        self.assertEqual(origin.prepare(self.session, self.repo)["origins"], rows)
        self.assertEqual(rows[0]["turn_ref"], origin.ref(self.turn))
        item = origin.read_origin(self.session, self.repo, rows[0]["origin_ref"])
        self.assertEqual(item["source"], "native-parent-goal")
        self.assertNotIn(objective, json.dumps(item))
        self.transcript.write_bytes(self.transcript.read_bytes().replace(b'"tokensUsed": 0', b'"tokensUsed": 1'))
        with self.assertRaises(RoutingError):
            origin.read_origin(self.session, self.repo, item["origin_ref"])
