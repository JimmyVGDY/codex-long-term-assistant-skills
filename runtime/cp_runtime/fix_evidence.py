"""中文：核验同一缺陷的两次 JUnit 结果，不执行测试命令。
English: Check paired JUnit observations without executing a test command.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from xml.etree import ElementTree

from .capability_store import bounded_read, safe_path, unique_json_object
from .common import canonical_sha256, seal_record, verify_record, validate_identifier, utc_now, parse_iso
from .project import validate_binding
from .resume_snapshot import bounded_repo_snapshot

MAX_BYTES = 2 * 1024 * 1024


def _read(path: Path) -> bytes:
    return bounded_read(safe_path(path), MAX_BYTES)


def _check(value, error):
    if not value:
        raise ValueError(error)


def _observations(data: bytes, case: str, control: str, marker: str, before: bool) -> int:
    text = data.decode("utf-8-sig")
    _check(len(data) <= MAX_BYTES and "<!DOCTYPE" not in text.upper()
           and "<!ENTITY" not in text.upper() and "\0" not in text, "FIX_XML_UNSAFE")
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError as exc:
        raise ValueError("FIX_XML_INVALID") from exc
    _check(root.tag in {"testsuite", "testsuites"}, "FIX_XML_ROOT")
    _check(case and control and case != control and marker.strip(), "FIX_DISTINCT_CASES_REQUIRED")
    seen = set()
    expected_failures = int(before)
    total_failures = 0
    for node in root.iter("testcase"):
        ident = node.get("classname", "") + "::" + node.get("name", "")
        _check(ident not in seen and node.get("name"), "FIX_CASE_AMBIGUOUS")
        seen.add(ident)
        _check(len(seen) <= 10000 and node.find("error") is None, "FIX_RUN_ERROR")
        failures = node.findall("failure")
        total_failures += len(failures)
        if ident in (case, control):
            _check(node.find("skipped") is None and node.get("status", "run").lower() in
                   {"run", "passed", "failed", "pass", "fail", "success"}, "FIX_CASE_NOT_EXECUTED")
            if before and ident == case:
                _check(len(failures) == 1, "FIX_EXPECTED_OLD_FAILURE")
                failure = failures[0]
                _check(marker in (failure.get("message", "") + "\n" + (failure.text or "")),
                       "FIX_FAILURE_CAUSE_MISMATCH")
            else:
                _check(not failures and node.get("status", "").lower() not in {"failed", "fail"},
                       "FIX_CASE_NOT_GREEN")
    _check({case, control} <= seen, "FIX_CASE_MISSING")
    _check(total_failures == expected_failures and sum(1 for _ in root.iter("failure")) == expected_failures
           and root.find(".//error") is None, "FIX_OTHER_FAILURE")
    for node in root.iter():
        if node.tag in {"testsuite", "testsuites"}:
            _check(int(node.get("errors", 0)) == 0 and 0 <= int(node.get("failures", 0)) <= expected_failures,
                   "FIX_SUITE_CONFLICT")
    return len(seen)


def capture(*, repo: Path, profile: Path, task: str, report: Path, test_file: Path, case: str,
            control: str, marker: str, before: Path | None = None, artifact: Path | None = None) -> dict:
    binding = validate_binding(profile, repo)
    validate_identifier(task, "task_id")
    location = safe_path(test_file)
    _check(location.is_relative_to(binding.repo_path), "FIX_TEST_OUTSIDE_REPO")
    initial = bounded_repo_snapshot(binding.repo_path)
    _check(initial.get("complete"), "FIX_BASELINE_UNKNOWN")
    data = _read(report)
    count = _observations(data, case, control, marker, before is None)
    identity = {"project_id": binding.project_id, "profile": binding.profile_sha256, "task": task,
                "cases": canonical_sha256([case, control, marker]), "test_sha256": hashlib.sha256(_read(location)).hexdigest(),
                "test_path": canonical_sha256(location.relative_to(binding.repo_path).as_posix())}
    prior_hash = None
    if before is not None:
        old = json.loads(_read(before).decode("utf-8-sig"), object_pairs_hook=unique_json_object)
        _check(isinstance(old, dict), "FIX_BEFORE_INVALID")
        verify_record(old, "fix-before")
        _check(old.get("schema") == "fix-observation/1" and old.get("observed") == "REPRODUCED"
               and old.get("identity") == identity and isinstance(old.get("captured_at"), str)
               and parse_iso(old["captured_at"]).tzinfo is not None and parse_iso(old["captured_at"]) <= parse_iso(utc_now()),
               "FIX_BEFORE_MISMATCH")
        _check(re.fullmatch("[a-f0-9]{64}", str(old.get("baseline"))) and old["baseline"] != initial["sha256"],
               "FIX_UNCHANGED_BASELINE")
        prior_hash = old["integrity"]["sha256"]
    artifact_hash = hashlib.sha256(bounded_read(safe_path(artifact), 64 * 1024 * 1024)).hexdigest() if artifact else None
    final = bounded_repo_snapshot(binding.repo_path)
    _check(final.get("complete") and final["sha256"] == initial["sha256"], "FIX_BASELINE_CHANGED")
    return seal_record({"schema": "fix-observation/1", "identity": identity, "baseline": initial["sha256"],
                        "captured_at": utc_now(), "observed": "REPRODUCED" if before is None else "PAIRED_PASS",
                        "report_sha256": hashlib.sha256(data).hexdigest(), "cases_observed": count,
                        "artifact_sha256": artifact_hash, "before_ref": prior_hash,
                        "scope": "provided-junit-only", "execution_authorization": "NONE"})


def add_commands(sub, emit):
    item = sub.add_parser("fix-observation", help="Compare a focused JUnit case with a passing control")
    for name in ("repo", "profile", "report", "test-file", "before", "artifact"):
        item.add_argument("--" + name, type=Path, required=name not in {"before", "artifact"})
    for name in ("task", "case", "control", "marker"):
        item.add_argument("--" + name, required=True)
    item.set_defaults(func=lambda args: emit(capture(**{
        key: val for key, val in vars(args).items() if key not in {"command", "func"}})))
