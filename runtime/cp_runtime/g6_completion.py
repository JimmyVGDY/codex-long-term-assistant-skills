"""中文：用只读 Desktop 索引定位未结子任务，身份和结束只由原账本与原生转录证明。
English: Locate pending children through a read-only Desktop index. Only the ledger and native transcript prove ownership and completion.
"""
from __future__ import annotations

import json
import os
import sqlite3
import time
from itertools import islice
from pathlib import Path

from .atomic_io import native_path
from . import g6_budget_v1 as budget
from .capability_store import bounded_read, safe_path
from .common import RuntimeContractError, atomic_write_bytes, atomic_write_json, resolve_codex_home, verify_record
from .event_v2 import OwnerTokenLock
from .path_identity import same_path, path_aliases, path_is_within
from .routing_contract import _constant, _object, exact, ref

READ_ERRORS = (RuntimeContractError, OSError, ValueError, TimeoutError, KeyError, TypeError,
               RecursionError, sqlite3.Error, OverflowError)


def _folder(session: str) -> Path:
    return resolve_codex_home() / "cp-assistant/g6-routing/pending-children" / ref(session)[7:]


def _bound_prefix(candidate: Path, root: Path) -> Path | None:
    """中文：短路径只在同卷、同一目录且无内部链接时展开。
    English: Expand only a verified short-name spelling of the same directory on the same volume.
    """
    if not candidate.is_absolute() or ".." in candidate.parts or any(":" in p for p in candidate.parts[1:]):
        return None
    for base in path_aliases(root):
        if candidate.is_relative_to(base):
            return root / candidate.relative_to(base)
        if os.name != "nt" or candidate.anchor.casefold() != base.anchor.casefold():
            continue
        prefix = Path(*candidate.parts[:len(base.parts)])
        if len(prefix.parts) != len(base.parts) or not any("~" in part for part in prefix.parts):
            continue
        if any(a.casefold() != b.casefold() and "~" not in a for a, b in zip(prefix.parts, base.parts)):
            continue
        if same_path(safe_path(prefix), base) and prefix.samefile(base):
            return root.joinpath(*candidate.parts[len(base.parts):])
    return None


def _source(session: str, task: str, role: str, repo: Path, deadline: float) -> Path | None:
    from .native_transcript import transcript_path

    home = resolve_codex_home()
    index = safe_path(home / "state_5.sqlite")
    if not index.is_file():
        return None
    for suffix in ("-wal", "-shm", "-journal"):
        safe_path(index.with_name(index.name + suffix))
    query = """SELECT t.id, t.rollout_path, t.cwd
                 FROM thread_spawn_edges AS e JOIN threads AS t ON t.id=e.child_thread_id
                WHERE e.parent_thread_id=? AND t.agent_path=? AND t.agent_role=? LIMIT 2"""
    db = sqlite3.connect(index.as_uri() + "?mode=ro", uri=True, timeout=0.04)
    try:
        db.set_progress_handler(lambda: int(time.monotonic() >= deadline), 500)
        db.execute("PRAGMA query_only=ON")
        db.execute("PRAGMA trusted_schema=OFF")
        tables = db.execute("SELECT name FROM sqlite_schema WHERE type='table' AND name IN "
                            "('threads','thread_spawn_edges') AND sql NOT LIKE 'CREATE VIRTUAL%'").fetchall()
        if len(tables) != 2:
            return None
        rows = db.execute(query, (session, task, role)).fetchall()
    finally:
        db.close()
    if len(rows) != 1 or not all(isinstance(v, str) and 0 < len(v) <= 4096 for v in rows[0]):
        return None
    child, raw, cwd = rows[0]
    if _bound_prefix(Path(cwd), repo) != repo or not same_path(Path(cwd), repo):
        return None
    candidate = _bound_prefix(Path(raw), safe_path(home / "sessions"))
    if candidate is None or not candidate.name.endswith(child + ".jsonl"):
        return None
    file = transcript_path(candidate)
    if not path_is_within(file, safe_path(home / "sessions")):
        return None
    with file.open("rb") as stream:
        line = stream.readline(131073)
    if len(line) > 131072 or not line.endswith(b"\n"):
        return None
    header = json.loads(line, object_pairs_hook=_object, parse_constant=_constant)
    meta = header["payload"]
    spawn = meta["source"]["subagent"]["thread_spawn"]
    if (header.get("type") != "session_meta" or meta["id"] != child or spawn["parent_thread_id"] != session
            or spawn["agent_path"] != task or spawn["agent_role"] != role or spawn["depth"] != 1
            or _bound_prefix(Path(meta["cwd"]), repo) != repo or not same_path(Path(meta["cwd"]), repo)):
        return None
    return file


def link_pending(ledger: Path, state: dict, session: str, active: dict, limit: int) -> None:
    from .g6_reconciliation import _recover_child_creation

    deadline = time.monotonic() + 0.35
    if ref(session) != state["root"]["host_session_ref"]:
        return
    for agent, pid in islice(active.items(), limit):
        if time.monotonic() >= deadline:
            break
        permit = state["permits"][pid]
        task = "/root/" + permit["task_name"]
        if ref(task) != agent:
            continue
        try:
            file = _source(session, task, permit["agent_type"], Path(state["root"]["repo_path"]), deadline)
            if file is not None and time.monotonic() < deadline:
                _recover_child_creation(ledger, file, reserved_only=pid)
        except READ_ERRORS:
            continue


def track_created(ledger: Path, session: str, call: str) -> None:
    """中文：只排队已登记创建回执，不保存正文、绝对路径或额外授权。
    English: Queue only a registered creation receipt, without text, absolute paths or authority.
    """
    from .g6_task_scope import read
    try:
        if not isinstance(call, str) or not call:
            return
        state = budget.read_budget(ledger)
        pid = state["host_calls"].get(ref(call))
        if (state["root"]["host_session_ref"] != ref(session) or pid in state["terminals"]
                or state["receipts"].get(pid, {}).get("disposition") != "created"):
            return
        binding = read(session, ledger_path=ledger)
        if not binding:
            return
        record = {"schema": "pending-child/1", "permit_id": pid, "session_ref": ref(session),
                  "task_scope": binding.get("task_scope"), "ledger_ref": ref(str(ledger.resolve()))}
        target = safe_path(_folder(session) / (ref(record)[7:] + ".json"))
        native_path(target.parent).mkdir(parents=True, exist_ok=True)
        with OwnerTokenLock(target, timeout=0.1):
            if not native_path(target).exists():
                atomic_write_json(target, record, seal=True)
    except READ_ERRORS:
        return


def _check_pending(path: Path, session: str, cwd: Path, *, rotate: bool) -> None:
    from .g6_task_scope import read
    from .g6_reconciliation import recover_bound_terminals

    raw = bounded_read(safe_path(path), 4096)
    value = json.loads(raw, object_pairs_hook=_object, parse_constant=_constant)
    if not isinstance(value, dict):
        return
    verify_record(value, "pending child")
    value.pop("integrity")
    exact(value, {"schema", "permit_id", "session_ref", "task_scope", "ledger_ref"}, "PENDING_CHILD_FIELDS")
    if (value["schema"] != "pending-child/1" or value["session_ref"] != ref(session)
            or path.name != ref(value)[7:] + ".json"):
        return
    binding = read(session, task_scope=value["task_scope"])
    if not binding or not same_path(Path(binding["repo_path"]), cwd):
        return
    ledger = Path(binding["new_ledger_path"])
    if ref(str(ledger.resolve())) != value["ledger_ref"]:
        return
    state, pid = budget.read_budget(ledger), value["permit_id"]
    if pid not in state["receipts"] or state["receipts"][pid]["disposition"] != "created":
        return
    if pid not in state["terminals"]:
        recover_bound_terminals(ledger, limit=2, parent_session=session, target_permit=pid)
        state = budget.read_budget(ledger)
    if pid in state["terminals"]:
        native_path(safe_path(path)).unlink(missing_ok=True)
    elif rotate:
        # 中文：Windows 下不支持禁止跟随链接的 utime。持锁原子替换已核验的原字节，轮转到队尾。
        # English: Windows lacks no-follow utime. Rotate under lock by replacing the verified marker verbatim.
        atomic_write_bytes(safe_path(path), raw)


def reconcile_parent(session: str, cwd: Path) -> None:
    """中文：普通父工具返回前有界对账，失败仅保留待处理项。
    English: Bounded reconciliation on ordinary parent activity. Failed checks stay pending.
    """
    try:
        folder = safe_path(_folder(session))
        if not native_path(folder).is_dir():
            return
        deadline = time.monotonic() + 0.65
        rows = [folder / p.name for p in islice(native_path(folder).glob("*.json"), 65)]
        if len(rows) > 64:
            return
        for item in sorted(rows, key=lambda p: native_path(p).lstat().st_mtime_ns)[:2]:
            if time.monotonic() >= deadline:
                break
            try:
                with OwnerTokenLock(safe_path(item), timeout=0.02):
                    _check_pending(item, session, cwd, rotate=len(rows) > 1)
            except READ_ERRORS:
                continue
    except READ_ERRORS:
        return
