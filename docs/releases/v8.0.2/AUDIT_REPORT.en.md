<!-- Generated from locales/en/docs/releases/v8.0.2/AUDIT_REPORT.md; edit that source and run scripts/documentation.py sync. -->

# V8.0.2 Audit Report

[V8.0.2 Release](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/tag/v8.0.2) was published on 2026-12-16 08:21:31 UTC from [a37298ca7251](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/commit/a37298ca7251afc9aafe52220e3073afc621ca10).

- A pending marker does not authorize another model call. Verify its identity, task scope, repository, ledger and receipt before rotation.
- The single-item path performs no timestamp update. When several markers compete, replace the verified bytes atomically under the existing lock. Preserve link checks and the two-item processing limit.
- A missing terminal record keeps the reservation open. A completed turn without a declared outcome keeps UNKNOWN. Neither case creates a new task budget.

## Scope of verification

All six public assets matched the verified draft byte for byte. Both ZIPs passed provenance checks against the repository, tag, commit and release workflow. The public Chinese package was used for the account upgrade. A rollback backup was verified.

The installed hook checks used isolated fixture sessions. No new model call was made for this patch. The earlier live run remains attributed to V8.0.1. No independent reviewer signed off on the full V8.0.2 diff.
