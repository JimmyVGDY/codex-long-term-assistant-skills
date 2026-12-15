#!/usr/bin/env python3
"""中文：V5.0 确定性 Task Envelope、项目绑定、授权与终态控制器。

English: V5.0 deterministic Task Envelope, project binding, approval, and finalization controller.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict

# 中文：源码目录为 <root>/skills/.../scripts，安装目录为 <CODEX_HOME>/skills/.../scripts。
# English: Source tree: <root>/skills/.../scripts; installed tree: <CODEX_HOME>/skills/.../scripts.
_RUNTIME_ROOT = Path(__file__).resolve().parents[3] / "runtime"
if str(_RUNTIME_ROOT) not in sys.path:
    sys.path.insert(0, str(_RUNTIME_ROOT))

from cp_runtime.approval import check_approval, consume_approval, load_approval  # noqa: E402
from cp_runtime.common import (  # noqa: E402
    RuntimeContractError,
    atomic_write_json,
    repo_snapshot,
    utc_now,
)
from cp_runtime.finalization import build_finalization_report  # noqa: E402
from cp_runtime.project import validate_binding  # noqa: E402
from cp_runtime import g6_catalog
from cp_runtime.g6_route_settings import selected_digest
from cp_runtime.g6_flexible_policy import profiles_for
from cp_runtime.dispatch_policy import CURRENT_POLICY_ID, LEGACY_POLICY_ID, POLICY_FILES, policy, policy_digest  # noqa: E402
from cp_runtime.g6_flexible_policy import (  # noqa: E402
    POLICY_ID as G6_POLICY_ID, POLICY_SHA256 as G6_POLICY_SHA256,
    PROFILES as G6_PROFILES, policy as g6_policy,
)
from cp_runtime.gate_contract import result as gate_result  # noqa: E402

STATE = "execution-state.json"
SCHEMA = 6
PROFILES = {"LIGHT", "STANDARD", "STRICT"}
COMPLEXITIES = {"L0", "L1", "L2", "L3", "L4"}
PROJECT_STAGES = {"UNPROFILED", "ONBOARDING", "ACTIVE", "PAUSED", "ARCHIVED"}
REVIEWER_BUDGETS = {"economy", "balanced", "deep"}
LEGACY_MODEL_PROFILES = {"luna-low", "luna-medium", "terra-medium", "terra-high"}
MODEL_PROFILES = LEGACY_MODEL_PROFILES | set(g6_catalog.reader_profiles(G6_PROFILES))
DELEGATION_BUDGET_CLASSES = {"LIGHT", "STANDARD", "STRICT"}
DELEGATION_BUDGET_LIMITS = {
    "LIGHT": {"max_units": 4, "max_dispatches": 2, "max_parallel": 1, "max_depth": 1, "max_terra_high": 0},
    "STANDARD": {"max_units": 16, "max_dispatches": 6, "max_parallel": 3, "max_depth": 2, "max_terra_high": 1},
    "STRICT": {"max_units": 32, "max_dispatches": 10, "max_parallel": 3, "max_depth": 2, "max_terra_high": 1},
}
HOST_SURFACES = {"main-session", "subagent", "direct-workspace", "worktree", "mcp", "long-running-task"}
ENVIRONMENTS = {"local", "nonproduction", "production"}
PHASES = {
    "IDENTIFY", "PLAN", "IMPLEMENT", "VALIDATE", "REVIEW", "DELIVER",
    "RECOVER", "BLOCKED", "ROLLBACK", "CANCELLED", "CLOSED",
}
TRANSITIONS = {
    "IDENTIFY": {"PLAN", "BLOCKED", "CANCELLED"},
    "PLAN": {"IMPLEMENT", "BLOCKED", "CANCELLED"},
    "IMPLEMENT": {"VALIDATE", "BLOCKED", "ROLLBACK", "CANCELLED"},
    "VALIDATE": {"REVIEW", "IMPLEMENT", "BLOCKED", "ROLLBACK", "CANCELLED"},
    "REVIEW": {"DELIVER", "IMPLEMENT", "VALIDATE", "BLOCKED", "ROLLBACK", "CANCELLED"},
    "DELIVER": {"CLOSED", "BLOCKED", "ROLLBACK"},
    "RECOVER": {"IDENTIFY", "PLAN", "IMPLEMENT", "VALIDATE", "REVIEW", "DELIVER", "BLOCKED"},
    "BLOCKED": {"RECOVER", "PLAN", "IMPLEMENT", "VALIDATE", "REVIEW", "CANCELLED"},
    "ROLLBACK": {"VALIDATE", "DELIVER", "CLOSED", "BLOCKED"},
    "CANCELLED": set(),
    "CLOSED": set(),
}
REQUIRED = {
    "LIGHT": [],
    "STANDARD": ["targeted_validation", "git_diff_review"],
    "STRICT": [
        "preimplementation_review", "targeted_validation", "postimplementation_review",
        "rollback_ready", "memory_checkpoint",
    ],
}
ACTION_TO_OPERATION = {
    "committed": "commit",
    "pushed": "push",
    "deployed": "deploy",
    "restarted": "restart",
    "data-written": "data-write",
    "production-operated": "production-operation",
    "effective": "make-effective",
}


def die(message: str) -> None:
    print("[FAIL] " + message, file=sys.stderr)
    raise SystemExit(1)


def inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def capture_repo_fingerprint(repo: Path) -> Dict[str, Any]:
    """中文：捕获包含 untracked_sha256 的完整仓库指纹。

    English: Capture the complete repository fingerprint, including untracked_sha256.
    """
    fingerprint = repo_snapshot(repo)
    if not fingerprint.get("untracked_sha256"):
        raise RuntimeContractError("仓库指纹缺少 untracked_sha256")
    return fingerprint


def migrate_state(state: Dict[str, Any]) -> Dict[str, Any]:
    version = int(state.get("schema_version", 1))
    if version > SCHEMA:
        die("不支持的 execution-state schema_version")
    if version < 3:
        old_fingerprint = state.get("repo_fingerprint") or {}
        state["schema_version"] = 3
        state.setdefault("baseline_fingerprint", old_fingerprint)
        state.setdefault("current_fingerprint", old_fingerprint)
        state.setdefault("project", {
            "project_id": "",
            "profile_path": "",
            "state_path": "",
            "profile_sha256": "",
            "binding_status": "UNBOUND",
        })
        state.setdefault("routing", {
            "complexity": "L1",
            "project_stage": "UNPROFILED",
            "execution_profile": state.get("profile", "STANDARD"),
            "reviewer_budget": "balanced",
            "model_profile": "terra-medium",
            "host_surface": "direct-workspace",
        })
        state.setdefault("environment", "local")
        state.setdefault("authorized_actions", {})
        state.setdefault("actions", {})
    if version < 4:
        routing = state.setdefault("routing", {})
        execution_profile = str(routing.get("execution_profile") or state.get("profile") or "STANDARD")
        if execution_profile not in DELEGATION_BUDGET_CLASSES:
            execution_profile = "STANDARD"
        routing.setdefault("legacy_reviewer_budget", routing.get("reviewer_budget", "balanced"))
        routing.setdefault("delegation_budget", {
            "schema_version": 1,
            "budget_class": execution_profile,
            "default_model_profile": routing.get("model_profile", "terra-medium"),
            "limits": dict(DELEGATION_BUDGET_LIMITS[execution_profile]),
            "ledger_path": "",
            "association_mode": "explicit-dispatch-permit",
        })
        state["schema_version"] = 4
        state.setdefault("history", []).append({
            "at": utc_now(), "event": "migrate", "from": version, "to": SCHEMA,
        })
    if version < 5:
        state.setdefault("routing", {}).setdefault("reviewer_policy", {
            "policy_id": LEGACY_POLICY_ID, "policy_digest": policy_digest(LEGACY_POLICY_ID),
            "selection_mode": "legacy-four-tier",
        })
        state["schema_version"] = 5
        state.setdefault("history", []).append({
            "at": utc_now(), "event": "pin-legacy-review-policy", "from": version, "to": 5,
        })
    state["repo_fingerprint"] = state.get("current_fingerprint") or state.get("repo_fingerprint") or {}
    return state


def load_state(directory: Path) -> Dict[str, Any]:
    path = directory / STATE
    if not path.is_file():
        die("缺少 execution-state.json，请先 init")
    try:
        state = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError) as exc:
        die("读取 execution-state.json 失败: " + str(exc))
    return migrate_state(state)


def save_state(directory: Path, state: Dict[str, Any]) -> None:
    state["updated_at"] = utc_now()
    state["repo_fingerprint"] = state.get("current_fingerprint", {})
    atomic_write_json(directory / STATE, state)


def validate_project_context(state: Dict[str, Any]) -> None:
    project = state.get("project") or {}
    profile_path = project.get("profile_path")
    if not profile_path:
        return
    binding = validate_binding(
        Path(profile_path), Path(state["repo_path"]), project.get("project_id") or None,
        Path(project["state_path"]) if project.get("state_path") else None,
    )
    if binding.profile_sha256 != project.get("profile_sha256"):
        raise RuntimeContractError("Project Profile 已变化，必须重新绑定任务信封")


def _bound_policy(ledger: str, repo: Path, task: str) -> str:
    from cp_runtime.g6_budget_v1 import read_budget
    from cp_runtime.event_v2 import project_identity_for
    root = read_budget(Path(ledger))["root"]
    fingerprint, project = project_identity_for(str(repo))
    if (Path(root["repo_path"]).resolve() != repo or root["task_id"] != task or
            root["identity"] != {"project_id": project, "repo_fingerprint": fingerprint}):
        die("G6_ENVELOPE_LEDGER_BINDING")
    return g6_catalog.policy_id(root["policy_digest"])


def command_init(args: argparse.Namespace) -> None:
    repo = Path(args.repo_path).expanduser().resolve()
    directory = Path(args.state_dir).expanduser().resolve()
    if inside(directory, repo) and not args.allow_inside_repo:
        die("执行状态默认必须保存在仓库外；需要时显式使用 --allow-inside-repo")
    directory.mkdir(parents=True, exist_ok=True)
    if (directory / STATE).exists() and not args.force:
        die("状态已存在")
    fingerprint = capture_repo_fingerprint(repo)
    project = {
        "project_id": args.project_id or "",
        "profile_path": "",
        "state_path": "",
        "profile_sha256": "",
        "binding_status": "UNBOUND",
    }
    project_stage = args.project_stage
    if args.project_profile:
        try:
            binding = validate_binding(
                Path(args.project_profile), repo, args.project_id,
                Path(args.project_state) if args.project_state else None,
            )
        except RuntimeContractError as exc:
            die(str(exc))
        project = {
            "project_id": binding.project_id,
            "profile_path": str(binding.profile_path),
            "state_path": str(binding.state_path),
            "profile_sha256": binding.profile_sha256,
            "binding_status": "BOUND",
        }
        if project_stage == "UNPROFILED":
            project_stage = "ACTIVE"
    selected_policy=args.reviewer_policy
    activation_source=None
    restoration_ref=None
    if args.delegation_ledger and Path(args.delegation_ledger).is_file() and selected_policy not in POLICY_FILES:
        _check_ledger = _bound_policy(args.delegation_ledger, repo, args.task_id)
        if selected_policy not in {None, _check_ledger}:
            die("G6_ENVELOPE_LEDGER_POLICY_CONFLICT")
        selected_policy = _check_ledger
    if selected_policy is None:
        selected_policy = g6_catalog.policy_id(selected_digest(repo))
    new_policy = selected_policy in g6_catalog.reader_ids()
    digest = g6_catalog.digest_for(selected_policy) if new_policy else policy_digest(selected_policy)
    model_profile = args.model_profile or (g6_catalog.default_profile(digest) if new_policy else "luna-low")
    budget_profile = args.default_model_profile or model_profile
    allowed = set(profiles_for(digest)) if new_policy else LEGACY_MODEL_PROFILES
    if model_profile not in allowed or budget_profile not in allowed:
        die("模型档位与显式策略不一致 / Model profile does not match the selected policy")
    if new_policy:
        rules = g6_policy()
        template = rules["budget_templates"][args.delegation_budget]
        concurrency = rules["concurrency_defaults"][args.delegation_budget]
        limits = {"max_units": template["units"], "max_dispatches": template["attempts"],
                  "max_parallel": concurrency["parallel"], "max_depth": concurrency["depth"],
                  "max_astra_parallel": 1}
    else:
        limits = dict(DELEGATION_BUDGET_LIMITS[args.delegation_budget])
    state = {
        "schema_version": SCHEMA,
        "task_id": args.task_id,
        "title": args.title,
        "profile": args.profile,
        "mode": args.mode,
        "risk_level": args.risk_level,
        "phase": "IDENTIFY",
        "repo_path": str(Path(fingerprint["repo_path"])),
        "environment": args.environment,
        "project": project,
        "routing": {
            "complexity": args.complexity,
            "project_stage": project_stage,
            "execution_profile": args.profile,
            "reviewer_budget": args.reviewer_budget,
            "reviewer_policy": {"policy_id": selected_policy,
                                "policy_digest": digest,
                                "selection_mode": (g6_catalog.algorithm(digest) if new_policy else
                                                   "quality-gain-routing-v1" if selected_policy == "reviewer-matrix-v4" else
                                                   "luna-first-evidence-score" if selected_policy != LEGACY_POLICY_ID else "legacy-four-tier")},
            "model_profile": model_profile,
            "host_surface": args.host_surface,
            "legacy_reviewer_budget": args.reviewer_budget,
            "delegation_budget": {
                "schema_version": 1,
                "budget_class": args.delegation_budget,
                "default_model_profile": budget_profile,
                "limits": limits,
                "ledger_path": args.delegation_ledger,
                "association_mode": "explicit-dispatch-permit",
            },
        },
        "authorization": {},
        "authorized_actions": {},
        "actions": {},
        "skills": {"primary": "", "supporting": [], "deferred": []},
        "required_gates": REQUIRED[args.profile],
        "completed_gates": [],
        "evidence": {"validations": {}, "reviews": {}},
        "baseline_fingerprint": fingerprint,
        "current_fingerprint": fingerprint,
        "repo_fingerprint": fingerprint,
        "history": [{"at": utc_now(), "event": "init", "phase": "IDENTIFY"}],
    }
    if activation_source is not None:
        state["routing"]["desktop_default_activation"]=activation_source
    if restoration_ref is not None:
        state["routing"]["desktop_default_restore_ref"]=restoration_ref
    save_state(directory, state)
    print("[OK] 已初始化 Task Envelope:", directory / STATE)


def command_transition(args: argparse.Namespace) -> None:
    directory = Path(args.state_dir).resolve()
    state = load_state(directory)
    try:
        validate_project_context(state)
    except RuntimeContractError as exc:
        die(str(exc))
    current = state["phase"]
    target = args.to
    if target not in TRANSITIONS.get(current, set()):
        die(f"不允许阶段转换 {current} -> {target}")
    missing = []
    if target == "IMPLEMENT" and state["profile"] == "STRICT" and "preimplementation_review" not in state["completed_gates"]:
        missing.append("preimplementation_review")
    if target == "DELIVER":
        missing = [item for item in state["required_gates"] if item not in state["completed_gates"]]
    decision = gate_result(
        gate_id="workflow_stage", entrypoint="execution_guard.transition",
        reason_code="OPTIONAL_STAGE_EVIDENCE_MISSING" if missing else "STAGE_TRANSITION_ALLOWED",
        decision="CONTINUE_DEGRADED" if missing else "CONTINUE_DEFAULT",
        affected_action="enter_stage", next_action="deliver_local_unverified" if target == "DELIVER" and missing else "execute_authorized_stage",
        exact_parameters={"phase": target, "missing_gates": missing})
    # 中文：转换允许继续，不补造 completed_gates，也不授予外部动作权限。
    # English: A transition permits continuation without fabricating gate passes
    # or authorizing external actions.
    state.setdefault("gate_decisions", {})["workflow_stage"] = decision
    state["phase"] = target
    state["history"].append({"at": utc_now(), "event": "transition", "from": current, "to": target, "note": args.note})
    save_state(directory, state)
    print(json.dumps(decision, ensure_ascii=True))
    print("[OK]", current, "->", target)


def command_set_envelope(args: argparse.Namespace) -> None:
    directory = Path(args.state_dir).resolve()
    state = load_state(directory)
    binding = state["routing"]["reviewer_policy"]
    new_policy = binding["policy_id"] in g6_catalog.reader_ids()
    digest = binding["policy_digest"]
    if new_policy and digest != g6_catalog.digest_for(binding["policy_id"]):
        die("G6_ENVELOPE_POLICY_CONFLICT")
    if new_policy and args.delegation_ledger and Path(args.delegation_ledger).is_file():
        if _bound_policy(args.delegation_ledger, Path(state["repo_path"]), state["task_id"]) != binding["policy_id"]:
            die("G6_ENVELOPE_LEDGER_POLICY_CONFLICT")
    if args.model_profile:
        if args.model_profile not in (set(profiles_for(digest)) if new_policy else LEGACY_MODEL_PROFILES):
            die("模型档位与策略不一致 / Model profile does not match policy")
    if args.primary_skill:
        state["skills"]["primary"] = args.primary_skill
    if args.supporting_skills is not None:
        state["skills"]["supporting"] = [item.strip() for item in args.supporting_skills.split(",") if item.strip()]
    if args.deferred_skills is not None:
        state["skills"]["deferred"] = [item.strip() for item in args.deferred_skills.split(",") if item.strip()]
    for item in args.authorization:
        if "=" not in item:
            die("authorization 使用 key=true|false")
        key, value = item.split("=", 1)
        state["authorization"][key] = value.lower() == "true"
    routing_updates = {
        "complexity": args.complexity,
        "project_stage": args.project_stage,
        "reviewer_budget": args.reviewer_budget,
        "model_profile": args.model_profile,
        "host_surface": args.host_surface,
    }
    for key, value in routing_updates.items():
        if value:
            state["routing"][key] = value
    if args.delegation_budget or args.default_model_profile or args.delegation_ledger is not None:
        current = state["routing"].setdefault("delegation_budget", {})
        budget_class = args.delegation_budget or current.get("budget_class") or state.get("profile", "STANDARD")
        selected = args.default_model_profile or current.get("default_model_profile") or state["routing"].get("model_profile", g6_catalog.default_profile(digest) if new_policy else "terra-medium")
        if selected not in (set(profiles_for(digest)) if new_policy else LEGACY_MODEL_PROFILES):
            die("模型档位与策略不一致 / Model profile does not match policy")
        if new_policy:
            rule = g6_policy()
            template, concurrency = rule["budget_templates"][budget_class], rule["concurrency_defaults"][budget_class]
            limits = {"max_units": template["units"], "max_dispatches": template["attempts"],
                      "max_parallel": concurrency["parallel"], "max_depth": concurrency["depth"],
                      "max_astra_parallel": 1}
        else:
            limits = dict(DELEGATION_BUDGET_LIMITS[budget_class])
        current.update({
            "schema_version": 1,
            "budget_class": budget_class,
            "default_model_profile": selected,
            "limits": limits,
            "ledger_path": args.delegation_ledger if args.delegation_ledger is not None else current.get("ledger_path", ""),
            "association_mode": "explicit-dispatch-permit",
        })
    if args.environment:
        state["environment"] = args.environment
    save_state(directory, state)
    print("[OK] 已更新 Task Envelope")


def command_gate(args: argparse.Namespace) -> None:
    directory = Path(args.state_dir).resolve()
    state = load_state(directory)
    try:
        validate_project_context(state)
    except RuntimeContractError as exc:
        die(str(exc))
    if args.name not in state["completed_gates"]:
        state["completed_gates"].append(args.name)
    state["history"].append({"at": utc_now(), "event": "gate", "name": args.name, "evidence": args.evidence})
    save_state(directory, state)
    print("[OK] 已记录门禁", args.name)


def record_evidence(args: argparse.Namespace, kind: str) -> None:
    directory = Path(args.state_dir).resolve()
    state = load_state(directory)
    try:
        validate_project_context(state)
    except RuntimeContractError as exc:
        die(str(exc))
    fingerprint = capture_repo_fingerprint(Path(state["repo_path"]))
    target = state["evidence"]["validations" if kind == "validation" else "reviews"]
    target[args.name] = {
        "status": args.status,
        "command_or_packet": args.command_or_packet,
        "summary": args.summary,
        "project_id": (state.get("project") or {}).get("project_id", ""),
        "task_id": state.get("task_id", ""),
        "fingerprint": fingerprint,
        "recorded_at": utc_now(),
    }
    state["current_fingerprint"] = fingerprint
    state["repo_fingerprint"] = fingerprint
    save_state(directory, state)
    print("[OK] 已记录", kind, args.name)


def command_authorize_action(args: argparse.Namespace) -> None:
    directory = Path(args.state_dir).resolve()
    state = load_state(directory)
    try:
        validate_project_context(state)
    except RuntimeContractError as exc:
        die(str(exc))
    action = args.action
    operation = ACTION_TO_OPERATION[action]
    project_id = (state.get("project") or {}).get("project_id")
    if not project_id:
        die("受保护动作必须先绑定 Project Profile")
    current = capture_repo_fingerprint(Path(state["repo_path"]))
    try:
        result = check_approval(
            Path(args.approval), project_id, state["task_id"], operation,
            state["environment"], current["sha256"],
        )
        if not result.valid:
            die("Approval 无效: " + ",".join(result.reasons))
        record = consume_approval(
            Path(args.approval), project_id, state["task_id"], operation,
            state["environment"], current["sha256"],
        )
    except RuntimeContractError as exc:
        die(str(exc))
    state["authorized_actions"][action] = {
        "approval_id": record["approval_id"],
        "approval_path": str(Path(args.approval).expanduser().resolve()),
        "operation": operation,
        "environment": state["environment"],
        "baseline_sha256": current["sha256"],
        "baseline_fingerprint": current,
        "authorized_at": utc_now(),
    }
    state["history"].append({
        "at": utc_now(), "event": "authorize-action", "action": action,
        "approval_id": record["approval_id"], "baseline_sha256": current["sha256"],
    })
    save_state(directory, state)
    print("[OK] 已消费 Approval 并授权动作", action)


def command_record_action(args: argparse.Namespace) -> None:
    directory = Path(args.state_dir).resolve()
    state = load_state(directory)
    try:
        validate_project_context(state)
    except RuntimeContractError as exc:
        die(str(exc))
    action = args.action
    authorization = state.get("authorized_actions", {}).get(action)
    if args.status == "success" and not authorization:
        die("成功记录受保护动作前必须先执行 authorize-action")
    current = capture_repo_fingerprint(Path(state["repo_path"]))
    if args.status == "success" and authorization:
        baseline = authorization.get("baseline_fingerprint") or {}
        if action == "committed":
            if not baseline.get("head") or current.get("head") == baseline.get("head"):
                die("Commit 动作读回未检测到 HEAD 变化")
        elif current.get("sha256") != authorization.get("baseline_sha256"):
            die("动作执行前后仓库基线已变化，旧 Approval 失效；必须重新授权")
    state["actions"][action] = {
        "status": args.status,
        "summary": args.summary,
        "evidence": args.evidence,
        "fingerprint": current,
        "approval": authorization,
        "recorded_at": utc_now(),
    }
    state["current_fingerprint"] = current
    state["history"].append({"at": utc_now(), "event": "record-action", "action": action, "status": args.status})
    save_state(directory, state)
    print("[OK] 已记录动作读回", action, args.status)


def command_validate(args: argparse.Namespace) -> None:
    directory = Path(args.state_dir).resolve()
    state = load_state(directory)
    try:
        validate_project_context(state)
    except RuntimeContractError as exc:
        die(str(exc))
    current = capture_repo_fingerprint(Path(state["repo_path"]))
    stale = []
    for group in ("validations", "reviews"):
        for name, item in state["evidence"][group].items():
            if item.get("fingerprint", {}).get("sha256") != current["sha256"]:
                item["status"] = "stale"
                stale.append(group + ":" + name)
    state["current_fingerprint"] = current
    state["repo_fingerprint"] = current
    save_state(directory, state)
    missing = [item for item in state["required_gates"] if item not in state["completed_gates"]]
    if stale:
        print("[WARN] 失效证据:", ",".join(stale))
    if args.require_gates and missing:
        die("缺少门禁: " + ",".join(missing))
    print("[OK] 状态有效; phase={} profile={} project={} stale={} missing={}".format(
        state["phase"], state["profile"], (state.get("project") or {}).get("binding_status", "UNBOUND"),
        len(stale), len(missing),
    ))


def command_finalize(args: argparse.Namespace) -> None:
    directory = Path(args.state_dir).resolve()
    state_path = directory / STATE
    state = load_state(directory)
    try:
        validate_project_context(state)
        report = build_finalization_report(
            state_path,
            Path(state["repo_path"]),
            args.claim,
            Path(args.output_json),
            Path(args.output_markdown) if args.output_markdown else None,
        )
    except RuntimeContractError as exc:
        die(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if args.require_all and report["result"] != "PASS":
        raise SystemExit(2)


def command_status(args: argparse.Namespace) -> None:
    print(json.dumps(load_state(Path(args.state_dir).resolve()), ensure_ascii=False, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init")
    init.add_argument("--state-dir", required=True)
    init.add_argument("--task-id", required=True)
    init.add_argument("--title", default="")
    init.add_argument("--profile", choices=sorted(PROFILES), default="STANDARD")
    init.add_argument("--mode", default="local-modification")
    init.add_argument("--risk-level", default="medium")
    init.add_argument("--repo-path", required=True)
    init.add_argument("--project-profile")
    init.add_argument("--project-state")
    init.add_argument("--project-id")
    init.add_argument("--complexity", choices=sorted(COMPLEXITIES), default="L1")
    init.add_argument("--project-stage", choices=sorted(PROJECT_STAGES), default="UNPROFILED")
    init.add_argument("--reviewer-budget", choices=sorted(REVIEWER_BUDGETS), default="balanced")
    init.add_argument("--model-profile", choices=sorted(MODEL_PROFILES), default=None)
    init.add_argument("--reviewer-policy", choices=[*POLICY_FILES, *g6_catalog.reader_ids()], default=None)
    init.add_argument("--delegation-budget", choices=sorted(DELEGATION_BUDGET_CLASSES), default="STANDARD")
    init.add_argument("--default-model-profile", choices=sorted(MODEL_PROFILES), default=None)
    init.add_argument("--delegation-ledger", default="")
    init.add_argument("--host-surface", choices=sorted(HOST_SURFACES), default="direct-workspace")
    init.add_argument("--environment", choices=sorted(ENVIRONMENTS), default="local")
    init.add_argument("--force", action="store_true")
    init.add_argument("--allow-inside-repo", action="store_true")
    init.set_defaults(func=command_init)

    transition = sub.add_parser("transition")
    transition.add_argument("--state-dir", required=True)
    transition.add_argument("--to", choices=sorted(PHASES), required=True)
    transition.add_argument("--note", default="")
    transition.set_defaults(func=command_transition)

    envelope = sub.add_parser("set-envelope")
    envelope.add_argument("--state-dir", required=True)
    envelope.add_argument("--primary-skill")
    envelope.add_argument("--supporting-skills")
    envelope.add_argument("--deferred-skills")
    envelope.add_argument("--authorization", action="append", default=[])
    envelope.add_argument("--complexity", choices=sorted(COMPLEXITIES))
    envelope.add_argument("--project-stage", choices=sorted(PROJECT_STAGES))
    envelope.add_argument("--reviewer-budget", choices=sorted(REVIEWER_BUDGETS))
    envelope.add_argument("--model-profile", choices=sorted(MODEL_PROFILES))
    envelope.add_argument("--delegation-budget", choices=sorted(DELEGATION_BUDGET_CLASSES))
    envelope.add_argument("--default-model-profile", choices=sorted(MODEL_PROFILES))
    envelope.add_argument("--delegation-ledger")
    envelope.add_argument("--host-surface", choices=sorted(HOST_SURFACES))
    envelope.add_argument("--environment", choices=sorted(ENVIRONMENTS))
    envelope.set_defaults(func=command_set_envelope)

    gate = sub.add_parser("gate")
    gate.add_argument("--state-dir", required=True)
    gate.add_argument("--name", required=True)
    gate.add_argument("--evidence", default="")
    gate.set_defaults(func=command_gate)

    for name, kind in (("record-validation", "validation"), ("record-review", "review")):
        item = sub.add_parser(name)
        item.add_argument("--state-dir", required=True)
        item.add_argument("--name", required=True)
        item.add_argument("--status", choices=["valid", "failed", "blocked", "unknown"], required=True)
        item.add_argument("--command-or-packet", default="")
        item.add_argument("--summary", default="")
        item.set_defaults(func=lambda arguments, current_kind=kind: record_evidence(arguments, current_kind))

    item = sub.add_parser("authorize-action")
    item.add_argument("--state-dir", required=True)
    item.add_argument("--action", choices=sorted(ACTION_TO_OPERATION), required=True)
    item.add_argument("--approval", required=True)
    item.set_defaults(func=command_authorize_action)

    item = sub.add_parser("record-action")
    item.add_argument("--state-dir", required=True)
    item.add_argument("--action", choices=sorted(ACTION_TO_OPERATION), required=True)
    item.add_argument("--status", choices=["success", "failed", "blocked", "unknown"], required=True)
    item.add_argument("--summary", default="")
    item.add_argument("--evidence", default="")
    item.set_defaults(func=command_record_action)

    validate = sub.add_parser("validate")
    validate.add_argument("--state-dir", required=True)
    validate.add_argument("--require-gates", action="store_true")
    validate.set_defaults(func=command_validate)

    item = sub.add_parser("finalize")
    item.add_argument("--state-dir", required=True)
    item.add_argument("--claim", action="append", default=[])
    item.add_argument("--output-json", required=True)
    item.add_argument("--output-markdown")
    item.add_argument("--require-all", action="store_true")
    item.set_defaults(func=command_finalize)

    status_cmd = sub.add_parser("status")
    status_cmd.add_argument("--state-dir", required=True)
    status_cmd.set_defaults(func=command_status)

    arguments = parser.parse_args()
    arguments.func(arguments)


if __name__ == "__main__":
    main()
