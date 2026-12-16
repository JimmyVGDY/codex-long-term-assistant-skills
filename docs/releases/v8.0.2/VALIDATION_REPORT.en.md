<!-- Generated from locales/en/docs/releases/v8.0.2/VALIDATION_REPORT.md; edit that source and run scripts/documentation.py sync. -->

# V8.0.2 Validation Report

## Windows regression

V8.0.1 rejected a parent tool request when a child was still running. A second test with three receipts reproduced an unsupported timestamp operation. The regression suite checks two calls before completion, a late terminal event, idempotent reconciliation and progress when the third child finishes first.

On Windows with Python 3.12.9, 65 tests passed across receipt handling, native hooks, task scopes and budget accounting. These local tests use isolated fixtures. The [V8.0.1 report](../v8.0.1/VALIDATION_REPORT.en.md) records the original live run separately.
