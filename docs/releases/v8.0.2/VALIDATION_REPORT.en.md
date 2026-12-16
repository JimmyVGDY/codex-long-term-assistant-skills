<!-- Generated from locales/en/docs/releases/v8.0.2/VALIDATION_REPORT.md; edit that source and run scripts/documentation.py sync. -->

# V8.0.2 Validation Report

[V8.0.2 Release](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/tag/v8.0.2) was published on 2026-12-16 08:21:31 UTC from [a37298ca7251](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/commit/a37298ca7251afc9aafe52220e3073afc621ca10).

[PR #37](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/pull/37) · [CI](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49726716357) · [master](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49738447863) · [Release](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49738542317)

## Tagged build

| Platform | Interpreter | Package passed / skipped | Runtime passed / skipped |
| --- | --- | ---: | ---: |
| Ubuntu | [Python 3.11.18](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49738542317/job/153221654691) | 1439 / 46 | 260 / 6 |
| Ubuntu | [Python 3.13.17](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49738542317/job/153221654604) | 1439 / 46 | 260 / 6 |
| Windows | [Python 3.11.9](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49738542317/job/153221654567) | 1482 / 3 | 266 / 0 |
| Windows | [Python 3.13.17](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49738542317/job/153221654632) | 1483 / 2 | 266 / 0 |

| ZIP | SHA-256 |
| --- | --- |
| [Codex-Skills-V8.0.2-zh-CN.zip](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.2/Codex-Skills-V8.0.2-zh-CN.zip) | `c41b0c70888d41b9defe07386e8270cc418fd5a91e02f839ff5947e6c69785cc` |
| [Codex-Skills-V8.0.2-en.zip](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.2/Codex-Skills-V8.0.2-en.zip) | `e8c1f4e9d8b417018fdf86a407fd819758de26cc9d7561b780f3c55e959a505c` |

## Windows regression

V8.0.1 rejected a parent tool request when a child was still running. A second test with three receipts reproduced an unsupported timestamp operation. The regression suite checks two calls before completion, a late terminal event, idempotent reconciliation and progress when the third child finishes first.

On Windows with Python 3.12.9, 65 tests passed across receipt handling, native hooks, task scopes and budget accounting. These local tests use isolated fixtures. The [V8.0.1 report](../v8.0.1/VALIDATION_REPORT.en.md) records the original live run separately.

## Public package and installed hooks

Both public archives matched the Windows and Linux builds. The release workflow signed their digests, which were verified independently before and after publication.

After upgrading a Windows Desktop account from V8.0.1, the plugin was active. Verification, diagnostics and inventory passed. The three payload digests matched for 368 files. All 10 skills, 7 reviewer roles and 12 hook registrations were present. The upgrade preserved the account configuration, integrity keyring, unrelated hooks and existing content in 80 ledgers.

The installed V8.0.1 hook reproduced the parent denial with a running child. The same isolated sessions passed all 13 checks against the installed V8.0.2 hook, including concurrent callbacks and a third child finishing first. The parser recognized the original two-line medium request without replay. The previous live task remained settled and no extra planning units were charged.
