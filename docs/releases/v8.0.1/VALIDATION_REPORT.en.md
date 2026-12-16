<!-- Generated from locales/en/docs/releases/v8.0.1/VALIDATION_REPORT.md; edit that source and run scripts/documentation.py sync. -->

# V8.0.1 Validation Report

## Before the fix

V8.0.0 did not recognize the native two-line request with a trailing backslash. A creation receipt without a child link left reconciliation pending. Three regression cases failed on the original implementation, covering Markdown, parent stop and delayed completion. The same inputs were checked after the fix.

## Evidence boundaries

Check input parsing, turn binding, permission and budget, creation receipt, terminal event and result separately. Reject imitated listings, duplicate choices, foreign parents and mismatched turns. Fault injection covers local branches only. Verify installation and live child execution separately on the target account.

The tag workflow produces the build evidence.

The first Windows jobs exposed a mismatch between short and canonical paths. A local short-path fixture reproduced the failure. The repair verifies directory identity and uses long-path-safe I/O for child links, work items and turn intent files.
