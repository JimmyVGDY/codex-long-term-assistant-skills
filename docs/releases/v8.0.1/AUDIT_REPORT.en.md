<!-- Generated from locales/en/docs/releases/v8.0.1/AUDIT_REPORT.md; edit that source and run scripts/documentation.py sync. -->

# V8.0.1 Audit Report

[V8.0.1 Release](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/tag/v8.0.1) was published on 2026-12-16 05:13:04 UTC from [15be23096fca](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/commit/15be23096fcada671ab214dd0245946b77417687).

- The new input rule handles only a single hard break immediately before an exact trial marker. A user goal requires a matching creation event and a started turn. It does not authorize dispatch.
- The read-only index provides a location hint filtered by parent, role and task. Native header, ledger identity, reservation time, workspace and turn must match. Unresolved calls retain their reservation.
- Historical ledgers and existing terminal records are preserved. Settlement and a verified business outcome are independent. Recovery never dispatches another model or resets a budget.
- Keep compatible readers and installation backups. Check registration, scripts and hooks before running the native acceptance task.
