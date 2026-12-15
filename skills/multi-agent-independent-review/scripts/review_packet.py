#!/usr/bin/env python3
"""中文：创建、验证并复用确定性渐进式 Review Packet；Reviewer 先读摘要，再按分配范围展开。

English: Create, validate, and reuse a deterministic progressive Review Packet. Reviewers read summaries first and expand only within assigned scope.
"""
from __future__ import annotations

import argparse
import codecs
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

_RUNTIME_ROOT = Path(__file__).resolve().parents[3] / "runtime"
if str(_RUNTIME_ROOT) not in sys.path:
    sys.path.insert(0, str(_RUNTIME_ROOT))
from cp_runtime.common import RuntimeContractError, verify_record  # noqa: E402
from cp_runtime.dispatch_context import read_request_json  # noqa: E402
from cp_runtime.dispatch_policy import CURRENT_POLICY_ID, LEGACY_POLICY_ID, POLICY_FILES, DispatchPolicyError, policy_digest  # noqa: E402
from cp_runtime.review_contract import result_template as matrix_result_template, validate_result as validate_matrix_result  # noqa: E402
from cp_runtime import g6_catalog
from cp_runtime.g6_flexible_policy import PROFILES as G6_PROFILES  # noqa: E402

MAX_SNAPSHOT_BYTES = 1024 * 1024
FULL_HASH_LIMIT = 4 * 1024 * 1024
SAMPLE_BYTES = 1024 * 1024
SENSITIVE_NAMES = {
    ".env",
    ".env.local",
    ".env.production",
    "credentials",
    "credentials.json",
    "secrets.json",
    "id_rsa",
    "id_ed25519",
}
SENSITIVE_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".jks", ".keystore"}
MODEL_PROFILES: Dict[str, Dict[str, str]] = {
    "luna-low": {},
    "luna-medium": {},
    "terra-medium": {},
    "terra-high": {},
}
DEFAULT_PROFILE_BY_TIER = {
    "economy": "luna-low",
    "balanced": "luna-medium",
    "deep": "terra-medium",
}
MODEL_PROFILE_COST_UNITS = {
    "luna-low": 1.0,
    "luna-medium": 2.0,
    "terra-medium": 4.0,
    "terra-high": 8.0,
}
COST_FORMULA_VERSION = "profile-weight-v1"
FORBIDDEN_CALIBRATION_KEYS = {
    "prompt", "raw_prompt", "response", "full_response", "diff", "patch",
    "token", "tokens", "input_tokens", "output_tokens", "api_key", "cookie",
    "actual" + "_model", "actual" + "_reasoning_effort",
    "runtime" + "_model", "runtime" + "_reasoning_effort",
    "runtime" + "_model_evidence", "host" + "_runtime_attestation",
    "diagnostic" + "_model_observation",
}


def die(message: str, code: int = 1) -> None:
    print("[FAIL] " + message, file=sys.stderr)
    raise SystemExit(code)


def reject_forbidden_calibration_fields(value: Any, path: str = "result") -> None:
    if isinstance(value, dict):
        for key, child in value.items():
            if str(key).lower() in FORBIDDEN_CALIBRATION_KEYS:
                die("Reviewer 校准结果包含禁止字段: {}.{}".format(path, key))
            reject_forbidden_calibration_fields(child, path + "." + str(key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            reject_forbidden_calibration_fields(child, "{}[{}]".format(path, index))


def run(command: Iterable[str], cwd: Path) -> bytes:
    cmd = list(command)
    result = subprocess.run(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if result.returncode:
        die(result.stderr.decode(errors="replace"))
    return result.stdout


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def inside(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def safe_relative(repo: Path, relative: str) -> Path:
    path = (repo / relative).resolve()
    if not inside(path, repo):
        die("检测到越界路径: " + relative)
    return path


def sensitive_path(relative: str) -> bool:
    path = Path(relative)
    lower_parts = {part.lower() for part in path.parts}
    if path.name.lower() in SENSITIVE_NAMES:
        return True
    if path.suffix.lower() in SENSITIVE_SUFFIXES:
        return True
    return bool(lower_parts & {".ssh", ".aws", ".gnupg", "secrets", "credentials"})


def sampled_file_digest(path: Path) -> Tuple[str, str]:
    """中文：摘要包含模式、大小和内容；snapshot_sha256 只哈希快照字节。

    English: Digest mode, size and content; snapshot_sha256 hashes only copied bytes.
    """
    info = path.lstat()
    digest = hashlib.sha256()
    digest.update(str(info.st_mode).encode())
    digest.update(b"\0")
    digest.update(str(info.st_size).encode())
    digest.update(b"\0")
    if stat.S_ISLNK(info.st_mode):
        digest.update(os.readlink(path).encode(errors="surrogateescape"))
        return digest.hexdigest(), "symlink"
    if not stat.S_ISREG(info.st_mode):
        digest.update(str(info.st_mtime_ns).encode())
        return digest.hexdigest(), "metadata"
    with path.open("rb") as handle:
        if info.st_size <= FULL_HASH_LIMIT:
            for block in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(block)
            return digest.hexdigest(), "full"
        digest.update(handle.read(SAMPLE_BYTES))
        handle.seek(max(0, info.st_size - SAMPLE_BYTES))
        digest.update(handle.read(SAMPLE_BYTES))
        digest.update(str(info.st_mtime_ns).encode())
        return digest.hexdigest(), "sampled"


def is_probably_text(path: Path) -> bool:
    if not path.is_file():
        return False
    with path.open("rb") as handle:
        sample = handle.read(8193)
    if b"\0" in sample:
        return False
    try:
        codecs.getincrementaldecoder("utf-8")().decode(sample[:8192], final=len(sample) <= 8192)
        return True
    except UnicodeDecodeError:
        return False


def list_untracked(repo: Path) -> List[str]:
    raw = run(["git", "ls-files", "--others", "--exclude-standard", "-z"], repo)
    return sorted(
        item.decode("utf-8", errors="surrogateescape")
        for item in raw.split(b"\0")
        if item
    )


def describe_untracked(
    repo: Path, output: Optional[Path] = None
) -> Tuple[List[Dict[str, Any]], List[str]]:
    entries: List[Dict[str, Any]] = []
    changed: List[str] = []
    snapshot_root = output / "untracked" if output else None
    for relative in list_untracked(repo):
        changed.append(relative)
        path = safe_relative(repo, relative)
        if not path.exists() and not path.is_symlink():
            entries.append(
                {
                    "path": relative,
                    "snapshot": None,
                    "reason": "missing",
                    "sha256": "",
                    "hash_mode": "none",
                }
            )
            continue
        digest, hash_mode = sampled_file_digest(path)
        entry: Dict[str, Any] = {
            "path": relative,
            "size": path.lstat().st_size,
            "sha256": digest,
            "hash_mode": hash_mode,
            "snapshot": None,
            "reason": "",
        }
        if sensitive_path(relative):
            entry["reason"] = "excluded-sensitive-path"
        elif path.is_symlink():
            entry["reason"] = "symlink-metadata-only"
        elif not path.is_file():
            entry["reason"] = "non-regular-file"
        elif path.stat().st_size > MAX_SNAPSHOT_BYTES:
            entry["reason"] = "too-large-for-snapshot"
        elif not is_probably_text(path):
            entry["reason"] = "binary-or-non-utf8"
        elif snapshot_root is not None:
            target = snapshot_root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, target)
            entry["snapshot"] = target.relative_to(output).as_posix() if output else None
            entry["snapshot_sha256"] = sha256_bytes(target.read_bytes())
        else:
            entry["reason"] = "snapshot-not-requested"
        entries.append(entry)
    return entries, changed


def canonical_manifest_bytes(manifest: Dict[str, Any]) -> bytes:
    return json.dumps(
        manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode()


def prepare_output(output: Path, force: bool) -> None:
    if output.exists() and any(output.iterdir()):
        if not force:
            die("输出目录非空；为避免混入旧审查包，请使用新目录或显式 --force")
        shutil.rmtree(output)
    output.mkdir(parents=True, exist_ok=True)


def git_packet_inputs(repo: Path, base: str) -> Dict[str, bytes]:
    return {
        "diff": run(["git", "diff", "--binary", "--no-ext-diff", base, "--"], repo),
        "status": run(["git", "status", "--porcelain=v1", "--untracked-files=all"], repo),
        "diff_stat": run(["git", "diff", "--stat", "--no-ext-diff", base, "--"], repo),
        "name_status": run(["git", "diff", "--name-status", "--no-ext-diff", base, "--"], repo),
    }


def packet_summary(manifest: Dict[str, Any]) -> str:
    related = manifest.get("related_files") or []
    constraints = manifest.get("constraints") or []
    excluded = [
        item["path"]
        for item in manifest.get("untracked_files", [])
        if not item.get("snapshot")
    ]
    lines = [
        "# 审查包摘要",
        "",
        "- 功能边界：`{}`".format(manifest["boundary_id"]),
        "- 阶段 / 流程档位：`{}` / `{}`".format(manifest["phase"], manifest["profile"]),
        "- Reviewer 成本档位：`{}`".format(manifest["effort_tier"]),
        "- 默认模型档位：`{}`".format(manifest["default_model_profile"]),
        "- 基线 / HEAD：`{}` / `{}`".format(manifest["base_ref"], manifest["head_commit"]),
        "- 改动文件数：{}".format(manifest["changed_file_count"]),
        "- diff 字节数：{}".format(manifest["diff_bytes"]),
        "- packet SHA-256：`{}`".format(manifest["packet_sha256"]),
        "",
        "## 推荐读取顺序",
        "",
        "1. `manifest.json`、本摘要与 `diff-stat.txt`。",
        "2. 当前 Reviewer 被分配的文件、符号、直接上下游和已有验证证据。",
        "3. 仅在需要定位证据时读取 `diff.patch` 对应 hunks；不要把整个 patch 重复塞入每个子 Agent 上下文。",
    ]
    if related:
        lines.extend(["", "## 关联文件", ""] + ["- `{} `".format(item).replace(" `", "`") for item in related])
    if constraints:
        lines.extend(["", "## 约束", ""] + ["- " + item for item in constraints if item.strip()])
    if excluded:
        lines.extend(
            ["", "## 未快照范围", ""]
            + ["- `{}`：需直接读取原仓库或标记未验证。".format(item) for item in excluded]
        )
    return "\n".join(lines).rstrip() + "\n"


def command_create(args: argparse.Namespace) -> None:
    repo = Path(args.repo_path).expanduser().resolve()
    output = Path(args.output_dir).expanduser().resolve()
    ledger = getattr(args, "delegation_ledger", None)
    if ledger:
        from cp_runtime.g6_budget_v1 import read_budget
        from cp_runtime.path_identity import same_path
        root = read_budget(Path(ledger))["root"]
        if not same_path(Path(root["repo_path"]), repo): die("G6_REVIEW_ROOT_REPOSITORY")
        pid = g6_catalog.policy_id(root["policy_digest"])
        if args.policy_id not in (None,pid): die("G6_REVIEW_POLICY_BINDING")
        args.policy_id = pid
    elif not args.policy_id:
        from cp_runtime.g6_route_settings import selected_digest
        args.policy_id = g6_catalog.policy_id(selected_digest(repo))
    if not (repo / ".git").exists():
        # 中文：工作树可能使用 .git 文件，最终以 rev-parse 结果为准。
        # English: Worktrees may use a .git file; rev-parse is the final authority.
        run(["git", "rev-parse", "--is-inside-work-tree"], repo)
    if inside(output, repo) and not args.allow_inside_repo:
        die("审查包默认必须写在仓库外；需要时显式 --allow-inside-repo")
    prepare_output(output, args.force)

    head = run(["git", "rev-parse", "HEAD"], repo).decode().strip()
    base = args.base_ref
    inputs = git_packet_inputs(repo, base)
    tracked_changed = run(["git", "diff", "--name-only", base, "--"], repo).decode(
        errors="replace"
    ).splitlines()
    untracked_entries, untracked_changed = describe_untracked(repo, output)
    changed_files = sorted(set(tracked_changed + untracked_changed))

    (output / "diff.patch").write_bytes(inputs["diff"])
    (output / "status.txt").write_bytes(inputs["status"])
    (output / "diff-stat.txt").write_bytes(inputs["diff_stat"])
    (output / "name-status.txt").write_bytes(inputs["name_status"])
    (output / "changed-files.txt").write_text(
        "\n".join(changed_files) + ("\n" if changed_files else ""), encoding="utf-8"
    )

    related = [item.strip() for item in args.related_files.split(",") if item.strip()]
    constraints: List[str] = []
    if args.constraints_file:
        constraints = Path(args.constraints_file).read_text(encoding="utf-8-sig").splitlines()
    validations: Any = []
    if args.validations_file:
        validations = json.loads(
            Path(args.validations_file).read_text(encoding="utf-8-sig")
        )

    manifest: Dict[str, Any] = {
        "schema_version": 3,
        "boundary_id": args.boundary_id,
        "phase": args.phase,
        "profile": args.profile,
        "effort_tier": args.effort_tier,
        "default_model_profile": g6_catalog.default_profile(g6_catalog.digest_for(args.policy_id)) if args.policy_id in g6_catalog.reader_ids() else "luna-low" if args.policy_id != LEGACY_POLICY_ID else DEFAULT_PROFILE_BY_TIER[args.effort_tier],
        "policy_id": args.policy_id,
        "policy_digest": g6_catalog.digest_for(args.policy_id) if args.policy_id in g6_catalog.reader_ids() else policy_digest(args.policy_id),
        "base_ref": base,
        "head_commit": head,
        "diff_sha256": sha256_bytes(inputs["diff"]),
        "status_sha256": sha256_bytes(inputs["status"]),
        "diff_stat_sha256": sha256_bytes(inputs["diff_stat"]),
        "name_status_sha256": sha256_bytes(inputs["name_status"]),
        "diff_bytes": len(inputs["diff"]),
        "changed_file_count": len(changed_files),
        "changed_files": changed_files,
        "untracked_files": untracked_entries,
        "related_files": related,
        "validation_evidence": validations,
        "constraints": constraints,
        "read_order": [
            "manifest.json",
            "packet-summary.md",
            "diff-stat.txt",
            "changed-files.txt",
            "assigned source files and direct dependencies",
            "relevant diff.patch hunks only",
        ],
        "created_by": "review_packet.py",
    }
    core = canonical_manifest_bytes(manifest)
    manifest["packet_sha256"] = sha256_bytes(
        core
        + inputs["diff"]
        + inputs["status"]
        + inputs["diff_stat"]
        + inputs["name_status"]
    )
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (output / "packet-summary.md").write_text(packet_summary(manifest), encoding="utf-8")
    (output / "PACKET_SHA256").write_text(manifest["packet_sha256"] + "\n", encoding="ascii")
    print("[OK] 已创建审查包", output)
    print(manifest["packet_sha256"])
    excluded = [item for item in untracked_entries if not item.get("snapshot")]
    if excluded:
        print(
            "[WARN] 未快照的 untracked 文件:",
            len(excluded),
            "；Reviewer 必须标记未验证或按授权直接读取原仓库。",
        )


def validate_snapshots(packet_dir: Path, manifest: Dict[str, Any]) -> None:
    for entry in manifest.get("untracked_files", []):
        snapshot = entry.get("snapshot")
        if not snapshot:
            continue
        path = (packet_dir / snapshot).resolve()
        if not inside(path, packet_dir) or not path.is_file():
            die("审查包快照缺失或越界: " + str(snapshot))
        actual = sha256_bytes(path.read_bytes())
        if actual != entry.get("snapshot_sha256"):
            die("审查包快照 hash 不一致: " + str(snapshot))


def load_manifest(packet_dir: Path) -> Dict[str, Any]:
    path = packet_dir / "manifest.json"
    if not path.is_file():
        die("缺少 manifest.json")
    try:
        manifest = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        die("manifest.json 不是有效 JSON: {}".format(exc))
    if manifest.get("schema_version") not in {2, 3}:
        die("不支持的审查包 schema_version")
    return manifest


def command_validate(args: argparse.Namespace) -> None:
    packet_dir = Path(args.packet_dir).resolve()
    manifest = load_manifest(packet_dir)
    diff_data = (packet_dir / "diff.patch").read_bytes()
    status_data = (packet_dir / "status.txt").read_bytes()
    if manifest.get("schema_version") == 2:
        core = dict(manifest)
        expected = core.pop("packet_sha256")
        actual = sha256_bytes(canonical_manifest_bytes(core) + diff_data + status_data)
    else:
        diff_stat = (packet_dir / "diff-stat.txt").read_bytes()
        name_status = (packet_dir / "name-status.txt").read_bytes()
        for key, data in (
            ("diff_sha256", diff_data),
            ("status_sha256", status_data),
            ("diff_stat_sha256", diff_stat),
            ("name_status_sha256", name_status),
        ):
            if manifest.get(key) != sha256_bytes(data):
                die("审查包组件 hash 不一致: " + key)
        core = dict(manifest)
        expected = core.pop("packet_sha256")
        actual = sha256_bytes(
            canonical_manifest_bytes(core) + diff_data + status_data + diff_stat + name_status
        )
    validate_snapshots(packet_dir, manifest)
    if expected != actual:
        die("审查包 hash 不一致")
    marker = (packet_dir / "PACKET_SHA256").read_text(encoding="ascii").strip()
    if marker != actual:
        die("PACKET_SHA256 与 manifest 不一致")
    print("[OK] 审查包有效", actual)


def untracked_fingerprint(entries: List[Dict[str, Any]]) -> Dict[str, Tuple[str, str]]:
    return {
        str(item.get("path")): (str(item.get("sha256", "")), str(item.get("hash_mode", "")))
        for item in entries
    }


def command_freshness(args: argparse.Namespace) -> None:
    packet_dir = Path(args.packet_dir).expanduser().resolve()
    repo = Path(args.repo_path).expanduser().resolve()
    manifest = load_manifest(packet_dir)
    base = manifest["base_ref"]
    head = run(["git", "rev-parse", "HEAD"], repo).decode().strip()
    inputs = git_packet_inputs(repo, base)
    current_untracked, _ = describe_untracked(repo, None)
    differences: List[str] = []
    if head != manifest.get("head_commit"):
        differences.append("HEAD 已变化")
    for label, manifest_key, input_key in (
        ("diff", "diff_sha256", "diff"),
        ("status", "status_sha256", "status"),
    ):
        if sha256_bytes(inputs[input_key]) != manifest.get(manifest_key):
            differences.append(label + " 已变化")
    if untracked_fingerprint(current_untracked) != untracked_fingerprint(manifest.get("untracked_files", [])):
        differences.append("untracked 内容已变化")
    if differences:
        print("[STALE] 审查包已过期: " + "；".join(differences))
        raise SystemExit(2)
    print("[FRESH] 审查包仍与当前工作区一致: " + manifest["packet_sha256"])


def command_result_template(args: argparse.Namespace) -> None:
    manifest = load_manifest(Path(args.packet_dir).resolve())
    if manifest.get("policy_id") in g6_catalog.reader_ids():
        value = {"status": "incomplete", "findings": [],
                 "checked_scope": ["packet_sha256=" + manifest["packet_sha256"]],
                 "unverified_items": ["Review has not been completed."], "summary": ""}
        Path(args.output).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("[OK] GPT-6 report template; native receipt and packet freshness remain separate")
        return
    if args.review_dir:
        manifest = load_manifest(Path(args.packet_dir).resolve())
        state = read_request_json(Path(args.review_dir) / "review-state.json")
        if state.get("schema_version") != 8:
            die("--review-dir 绑定模板只接受 V8；旧模板继续使用原四档参数")
        verify_record(state, "Reviewer V8")
        phase = args.review_phase or manifest.get("phase", "post")
        row = state["phases"][phase]["rounds"][str(args.review_round)]
        if manifest["boundary_id"] != state["boundary_id"] or manifest["packet_sha256"] != row["packet_sha256"]:
            die("V8 复审状态与 packet 不匹配")
        if args.task_id and args.task_id != state["task_id"]:
            die("V8 task_id 不匹配")
        assignment = row["dispatch"][args.reviewer]["dispatch_assignment"]
        value = matrix_result_template(boundary_id=state["boundary_id"], task_id=state["task_id"],
                                       phase=phase, round_number=args.review_round, reviewer=args.reviewer,
                                       packet_sha256=manifest["packet_sha256"], assignment=assignment,
                                       difficulty=args.task_difficulty)
        Path(args.output).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("[OK] V5 Reviewer 结果模板已绑定评分和派发状态", args.output)
        return
    if load_manifest(Path(args.packet_dir).resolve()).get("policy_id", LEGACY_POLICY_ID) != LEGACY_POLICY_ID:
        die("评分策略审查包必须使用 --review-dir 绑定 V8 派发结果模板")
    packet_dir = Path(args.packet_dir).resolve()
    manifest = load_manifest(packet_dir)
    profile = args.model_profile or manifest.get("default_model_profile") or DEFAULT_PROFILE_BY_TIER.get(
        manifest.get("effort_tier", "balanced"), "luna-medium"
    )
    if profile not in MODEL_PROFILES:
        die("未知 model-profile")
    minimum_profile = args.minimum_acceptable_profile or profile
    if minimum_profile not in MODEL_PROFILES:
        die("未知 minimum-acceptable-profile")
    profile_order = {name: index for index, name in enumerate(MODEL_PROFILES)}
    if profile_order[minimum_profile] > profile_order[profile]:
        die("minimum-acceptable-profile 不得高于请求档位")
    task_id = args.task_id or manifest["boundary_id"]
    review_phase = args.review_phase or manifest.get("phase") or "post"
    result_id = "RVR_" + hashlib.sha256(
        ("{}|{}|{}|{}|{}|{}".format(
            manifest["boundary_id"], task_id, review_phase, args.review_round,
            args.reviewer, manifest["packet_sha256"],
        )).encode("utf-8")
    ).hexdigest()
    result = {
        "schema_version": 4,
        "result_id": result_id,
        "reviewer": args.reviewer,
        "task_id": task_id,
        "review_phase": review_phase,
        "review_round": args.review_round,
        "boundary_id": manifest["boundary_id"],
        "packet_sha256": manifest["packet_sha256"],
        "status": "incomplete",
        "isolation_level": "unknown",
        "dispatch_assignment": {
            "approved_profile": profile,
            "minimum_acceptable_profile": minimum_profile,
            "dispatch_permit_ref": "",
            "policy_status": "legacy-unbound",
            "cost_basis_units": MODEL_PROFILE_COST_UNITS[profile],
        },
        "task_difficulty": args.task_difficulty,
        "duration_ms": 0,
        "estimated_cost_units": MODEL_PROFILE_COST_UNITS[profile],
        "cost_formula_version": COST_FORMULA_VERSION,
        "calibration_finalized": False,
        "accepted": 0,
        "rejected": 0,
        "duplicate": 0,
        "repaired": 0,
        "regressions_prevented": 0,
        "checked_scope": [],
        "findings": [],
        "unverified_items": [],
        "summary": "",
    }
    Path(args.output).write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print("[OK] 已创建结果模板", args.output)


def command_validate_result(args: argparse.Namespace) -> None:
    packet_dir = Path(args.packet_dir).resolve()
    manifest = load_manifest(packet_dir)
    result = json.loads(Path(args.result_file).read_text(encoding="utf-8-sig"))
    if manifest.get("policy_id") in g6_catalog.reader_ids():
        from cp_runtime.g6_review_receipt_v1 import _report
        record = {"type": "response_item", "payload": {"type": "message", "role": "assistant",
                  "phase": "final_answer", "content": [{"type": "output_text", "text": json.dumps(result)}]}}
        value, reason = _report((json.dumps(record) + "\n").encode("utf-8"))
        if value is None or "packet_sha256=" + manifest["packet_sha256"] not in value["checked_scope"]:
            die("G6_REVIEW_PACKET_OR_SCHEMA: " + reason)
        print("[SCHEMA_ONLY] GPT-6 report shape and packet reference verified; no native execution claim")
        return
    if result.get("schema_version") == 5:
        if not args.review_dir:
            die("V5 验证必须提供 --review-dir 绑定真实派发约束")
        state = read_request_json(Path(args.review_dir) / "review-state.json")
        verify_record(state, "Reviewer V8")
        if state.get("schema_version") != 8:
            die("V5 结果只能绑定 V8 状态")
        row = state["phases"][result["review_phase"]]["rounds"][str(result["review_round"])]
        assignment = row["dispatch"][result["reviewer"]]["dispatch_assignment"]
        validate_matrix_result(result, expected_assignment=assignment, expected_identity={
            "task_id": state["task_id"], "boundary_id": manifest["boundary_id"],
            "packet_sha256": manifest["packet_sha256"],
        })
        if state["boundary_id"] != manifest["boundary_id"] or row["packet_sha256"] != manifest["packet_sha256"] \
                or (args.reviewer and args.reviewer != result["reviewer"]):
            die("V5 结果与审查包、Reviewer 或轮次不一致")
        print("[OK] V5 Reviewer 结构化结果及派发绑定有效", args.result_file)
        return
    if manifest.get("policy_id", LEGACY_POLICY_ID) != LEGACY_POLICY_ID:
        die("评分策略审查包不接受旧 V4 结果")
    required = {
        "schema_version",
        "result_id",
        "reviewer",
        "boundary_id",
        "packet_sha256",
        "status",
        "isolation_level",
        "dispatch_assignment",
        "checked_scope",
        "findings",
        "unverified_items",
    }
    missing = sorted(required - set(result))
    if missing:
        die("Reviewer 结果缺少字段: " + ",".join(missing))
    schema_version = result["schema_version"]
    if schema_version != 4:
        die("Reviewer 结果 schema_version 必须是 4；旧 V2/V3 结果只能由旧台账只读审计")
    allowed_root = set(required) | {"summary"}
    if schema_version == 4:
        required_v3 = {
            "task_id", "review_phase", "review_round", "task_difficulty", "duration_ms",
            "estimated_cost_units", "cost_formula_version", "calibration_finalized",
            "accepted", "rejected", "duplicate", "repaired", "regressions_prevented",
        }
        missing_v3 = sorted(required_v3 - set(result))
        if missing_v3:
            die("Reviewer v4 结果缺少校准字段: " + ",".join(missing_v3))
        allowed_root.update(required_v3)
        reject_forbidden_calibration_fields(result)
        if not str(result["task_id"]).strip():
            die("task_id 不能为空")
        if result["review_phase"] not in {"pre", "post"}:
            die("review_phase 必须是 pre 或 post")
        if not isinstance(result["review_round"], int) or result["review_round"] < 1:
            die("review_round 必须是正整数")
        if str(result["task_difficulty"]).upper() not in {"LOW", "MEDIUM", "HIGH", "CRITICAL", "UNKNOWN"}:
            die("task_difficulty 非法")
        for name in ("duration_ms", "accepted", "rejected", "duplicate", "repaired", "regressions_prevented"):
            if not isinstance(result[name], int) or isinstance(result[name], bool) or result[name] < 0:
                die("{} 必须是非负整数".format(name))
        if result["calibration_finalized"] is not False:
            die("Reviewer 结果的 calibration_finalized 必须为 false；由控制器单独最终化")
    unexpected_root = sorted(set(result) - allowed_root)
    if unexpected_root:
        die("Reviewer 结果包含 schema 未允许字段: " + ",".join(unexpected_root))
    if schema_version == 4:
        identity = "{}|{}|{}|{}|{}|{}".format(
            manifest["boundary_id"], result["task_id"], result["review_phase"],
            result["review_round"], result["reviewer"], manifest["packet_sha256"],
        )
    expected_result_id = "RVR_" + hashlib.sha256(identity.encode("utf-8")).hexdigest()
    if result["result_id"] != expected_result_id:
        die("Reviewer 结果 result_id 与审查包身份不匹配")
    if result["boundary_id"] != manifest["boundary_id"]:
        die("Reviewer 结果 boundary_id 不匹配")
    if result["packet_sha256"] != manifest["packet_sha256"]:
        die("Reviewer 结果 packet_sha256 不匹配")
    if args.reviewer and result["reviewer"] != args.reviewer:
        die("Reviewer 结果身份不匹配")
    if result["status"] not in {"pass", "nonblocking", "blocking", "incomplete"}:
        die("Reviewer 结果 status 非法")
    if not isinstance(result["findings"], list) or not isinstance(result["unverified_items"], list):
        die("Reviewer findings/unverified_items 必须是数组")
    if schema_version == 4:
        required_finding = {
            "id", "dimension", "severity", "evidence_level", "blocking", "summary",
            "location", "root_cause_group", "required_validation", "disposition",
            "adoption_reason", "repaired", "regression_prevented", "regression_evidence",
        }
        for index, finding in enumerate(result["findings"]):
            if not isinstance(finding, dict):
                die("finding[{}] 必须是对象".format(index))
            missing_finding = sorted(required_finding - set(finding))
            if missing_finding:
                die("finding[{}] 缺少校准字段: {}".format(index, ",".join(missing_finding)))
            unexpected_finding = sorted(set(finding) - required_finding)
            if unexpected_finding:
                die("finding[{}] 包含 schema 未允许字段: {}".format(index, ",".join(unexpected_finding)))
            if not isinstance(finding["repaired"], bool) or not isinstance(finding["regression_prevented"], bool):
                die("finding repaired/regression_prevented 必须是布尔值")
            evidence = finding["regression_evidence"]
            if not isinstance(evidence, list) or any(not isinstance(item, str) for item in evidence):
                die("finding regression_evidence 必须是字符串数组")
    assignment = result["dispatch_assignment"]
    if not isinstance(assignment, dict):
        die("dispatch_assignment 必须是对象")
    allowed_assignment = {
        "approved_profile", "minimum_acceptable_profile", "dispatch_permit_ref",
        "policy_status", "cost_basis_units",
    }
    unexpected_assignment = sorted(set(assignment) - allowed_assignment)
    if unexpected_assignment:
        die("dispatch_assignment 包含 schema 未允许字段: " + ",".join(unexpected_assignment))
    approved_profile = assignment.get("approved_profile")
    if approved_profile not in MODEL_PROFILES:
        die("dispatch_assignment.approved_profile 非法")
    minimum_profile = assignment.get("minimum_acceptable_profile")
    if minimum_profile not in MODEL_PROFILES:
        die("dispatch_assignment.minimum_acceptable_profile 非法")
    profile_order = {name: index for index, name in enumerate(MODEL_PROFILES)}
    if profile_order[minimum_profile] > profile_order[approved_profile]:
        die("minimum_acceptable_profile 不得高于 approved_profile")
    permit_ref = str(assignment.get("dispatch_permit_ref") or "")
    if permit_ref and not re.fullmatch(r"sha256:[a-f0-9]{64}", permit_ref):
        die("dispatch_permit_ref 必须是 sha256 引用")
    if assignment.get("policy_status") not in {"approved", "legacy-unbound"}:
        die("dispatch_assignment.policy_status 非法")
    if result["cost_formula_version"] != COST_FORMULA_VERSION:
        die("cost_formula_version 非法")
    expected_cost = MODEL_PROFILE_COST_UNITS[approved_profile]
    if float(assignment.get("cost_basis_units") or 0) != expected_cost or float(result["estimated_cost_units"]) != expected_cost:
        die("成本依据必须由 approved_profile 按 {} 计算".format(COST_FORMULA_VERSION))
    print("[OK] Reviewer 结构化结果有效", args.result_file)


def main() -> None:
    parser = argparse.ArgumentParser(description="创建、验证和复用渐进式审查包")
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser("create")
    create.add_argument("--repo-path", required=True)
    create.add_argument("--output-dir", required=True)
    create.add_argument("--boundary-id", required=True)
    create.add_argument("--base-ref", default="HEAD")
    create.add_argument("--phase", choices=["pre", "post"], default="post")
    create.add_argument("--profile", choices=["LIGHT", "STANDARD", "STRICT"], default="STANDARD")
    create.add_argument("--effort-tier", choices=["economy", "balanced", "deep"], default="balanced")
    create.add_argument("--policy-id", choices=[*POLICY_FILES, *g6_catalog.reader_ids()], default=None)
    create.add_argument("--delegation-ledger", help="Use the policy pinned to an existing G6 root.")
    create.add_argument("--related-files", default="")
    create.add_argument("--constraints-file")
    create.add_argument("--validations-file")
    create.add_argument("--allow-inside-repo", action="store_true")
    create.add_argument("--force", action="store_true")
    create.set_defaults(func=command_create)

    validate = sub.add_parser("validate")
    validate.add_argument("--packet-dir", required=True)
    validate.set_defaults(func=command_validate)

    freshness = sub.add_parser("freshness")
    freshness.add_argument("--packet-dir", required=True)
    freshness.add_argument("--repo-path", required=True)
    freshness.set_defaults(func=command_freshness)

    template = sub.add_parser("result-template")
    template.add_argument("--packet-dir", required=True)
    template.add_argument("--review-dir", default="")
    template.add_argument("--reviewer", required=True)
    template.add_argument("--task-id", default="")
    template.add_argument("--review-phase", choices=["pre", "post"], default="")
    template.add_argument("--review-round", type=int, default=1)
    template.add_argument("--task-difficulty", choices=["LOW", "MEDIUM", "HIGH", "CRITICAL", "UNKNOWN"], default="UNKNOWN")
    template.add_argument("--approved-profile", "--model-profile", dest="model_profile",
                          choices=[*MODEL_PROFILES, *g6_catalog.reader_profiles(G6_PROFILES)], default="")
    template.add_argument("--minimum-acceptable-profile", choices=list(MODEL_PROFILES), default="")
    template.add_argument("--output", required=True)
    template.set_defaults(func=command_result_template)

    result = sub.add_parser("validate-result")
    result.add_argument("--packet-dir", required=True)
    result.add_argument("--review-dir", default="")
    result.add_argument("--result-file", required=True)
    result.add_argument("--reviewer")
    result.set_defaults(func=command_validate_result)

    args = parser.parse_args()
    try:
        args.func(args)
    except (DispatchPolicyError, RuntimeContractError, OSError, ValueError, KeyError, TypeError) as exc:
        die(str(exc))


if __name__ == "__main__":
    main()
