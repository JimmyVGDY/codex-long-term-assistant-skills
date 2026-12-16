<!-- Generated from locales/en/docs/releases/v8.0.1/AUDIT_REPORT.md; edit that source and run scripts/documentation.py sync. -->

# V8.0.1 Audit Report

- The new input rule handles only a single hard break immediately before an exact trial marker. A user goal requires a matching creation event and a started turn. It does not authorize dispatch.
- The read-only index provides a location hint filtered by parent, role and task. Native header, ledger identity, reservation time, workspace and turn must match. Unresolved calls retain their reservation.
- Historical ledgers and existing terminal records are preserved. Settlement and a verified business outcome are independent. Recovery never dispatches another model or resets a budget.
- Keep compatible readers and installation backups. Check registration, scripts and hooks before running the native acceptance task.
