<!-- Generated from locales/en/docs/releases/v8.0.2/AUDIT_REPORT.md; edit that source and run scripts/documentation.py sync. -->

# V8.0.2 Audit Report

- A pending marker does not authorize another model call. Verify its identity, task scope, repository, ledger and receipt before rotation.
- The single-item path performs no timestamp update. When several markers compete, replace the verified bytes atomically under the existing lock. Preserve link checks and the two-item processing limit.
- A missing terminal record keeps the reservation open. A completed turn without a declared outcome keeps UNKNOWN. Neither case creates a new task budget.
