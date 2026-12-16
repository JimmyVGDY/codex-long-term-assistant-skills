#!/usr/bin/env python3
"""中文：按真实根归属约束子任务；English: identity-first local-tool guard, no prompt telemetry."""
import json
import re
import sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "runtime"))
from cp_runtime.context_hook_input import read_context_input
from cp_runtime.g6_task_scope import route as g6_route
from cp_runtime.routing_hook_v5 import registered_path, child_tool


def _g6_owner(data):
    # 中文：在同一次工具调用内恢复一次短暂锁竞争；身份冲突和权限错误仍直接拒绝。
    # English: Retry one transient lock timeout within this tool call; identity and permission errors still fail directly.
    for attempt in range(2):
        try:
            return g6_route(data)
        except TimeoutError:
            if attempt:
                raise TimeoutError("G6_CONTEXT_LOCK_BUSY") from None


def main():
    data = read_context_input(sys.stdin.buffer)
    if not data.get("agent_id"):
        # 中文：真实父工具事件补充来源定位，不依赖用户再发一次提示；观察失败不阻塞普通工作。
        # English: Native parent tools capture provenance without another user prompt; observation failure stays nonblocking.
        from cp_runtime.g6_task_origin import observe_native_locator, record_locator_failure
        native = dict(data)
        if not native.get("hook_event_name") and len(sys.argv) == 2 and sys.argv[1] in {"PreToolUse", "PostToolUse"}:
            native["hook_event_name"] = sys.argv[1]
        if native.get("hook_event_name") == "PreToolUse":
            failure = None
            try:
                if observe_native_locator(native) is None:
                    failure = ValueError("TASK_NATIVE_LOCATOR_FIELDS_MISSING")
            except (OSError, ValueError, RuntimeError) as exc:
                failure = exc
            if failure is not None:
                try:
                    record_locator_failure(native, failure)
                except (OSError, ValueError, RuntimeError):
                    pass
            if isinstance(native.get("session_id"), str) and isinstance(native.get("cwd"), str) and native["cwd"]:
                from cp_runtime.g6_completion import reconcile_parent
                reconcile_parent(native["session_id"], Path(native["cwd"]))
        # 中文：本入口只约束子任务；主任务写入和派发由各自门禁核验。
        # English: This entrypoint guards children only. Parent writes and
        # dispatches retain their dedicated guards and host permissions.
        print("{}")
        return
    owner = _g6_owner(data)
    if owner is not None and owner[0] == "new":
        # 中文：G6 子任务绑定自身账本，没有 V5 上下文读取许可；旧归属和未绑定调用仍使用原 V5 门禁。
        # English: The G6 child is bound to its own ledger and has no V5 context-reader
        # permit.  V5 keeps its original guard for old-owner and unbound calls.
        print("{}")
        return
    path = registered_path(data)
    if path and data.get("agent_id"):
        result = child_tool(path, data)
        print(json.dumps(result, ensure_ascii=True))
    else:
        print("{}")

if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        event = sys.argv[1] if len(sys.argv) == 2 else "PreToolUse"
        code = str(exc) if re.fullmatch(r"(?:G6_|V5_|TASK_|CONTEXT_V2_)[A-Z0-9_]{1,80}", str(exc)) else "V5_CONTEXT_GUARD_FAILED"
        if event == "PreToolUse":
            from cp_runtime.gate_contract import result as gate_result
            decision = gate_result(
                gate_id="child_context", entrypoint="cp_context.py", reason_code=code,
                decision="RETRY_BOUNDED" if isinstance(exc, (TimeoutError, OSError)) else "REPREPARE",
                affected_action="child_tool", next_action="reconcile_same_child_context",
                retry_budget=1 if isinstance(exc, (TimeoutError, OSError)) else 0)
            result = {"hookSpecificOutput": {"hookEventName": event, "permissionDecision": "deny",
                      "permissionDecisionReason": code + "; error_kind=" + type(exc).__name__
                      + "; decision=" + json.dumps(decision, ensure_ascii=True)}}
        else:
            result = {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                      "additionalContext": "Context audit was not verified. Preserve this evidence gap, "
                                           "reconcile the same child, and continue unaffected work. "
                                           "Do not infer the task result from this callback failure."}}
        print(json.dumps(result, ensure_ascii=True))
