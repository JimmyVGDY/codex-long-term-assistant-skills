<!-- Generated from locales/en/docs/releases/v8.0.1/VALIDATION_REPORT.md; edit that source and run scripts/documentation.py sync. -->

# V8.0.1 Validation Report

[V8.0.1 Release](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/tag/v8.0.1) was published on 2026-12-16 05:13:04 UTC from [15be23096fca](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/commit/15be23096fcada671ab214dd0245946b77417687).

[PR #36](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/pull/36) · [CI](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49700653299) · [master](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49713077134) · [Release](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49713213071)

## Tagged build

| Platform | Interpreter | Package passed / skipped | Runtime passed / skipped |
| --- | --- | ---: | ---: |
| Ubuntu | [Python 3.11.18](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49713213071/job/153138843512) | 1437 / 46 | 260 / 6 |
| Ubuntu | [Python 3.13.17](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49713213071/job/153138842183) | 1437 / 46 | 260 / 6 |
| Windows | [Python 3.11.9](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49713213071/job/153138842176) | 1480 / 3 | 266 / 0 |
| Windows | [Python 3.13.17](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49713213071/job/153138842201) | 1481 / 2 | 266 / 0 |

| ZIP | SHA-256 |
| --- | --- |
| [Codex-Skills-V8.0.1-zh-CN.zip](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.1/Codex-Skills-V8.0.1-zh-CN.zip) | `387b38d37e8afc3a0f6f9315953a933788228a8800bddec1f1f8b6f806011408` |
| [Codex-Skills-V8.0.1-en.zip](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.1/Codex-Skills-V8.0.1-en.zip) | `1084769c37d6bcca9dd71906b8ab7301934a032b518a0d4a43474694a5d5449e` |

## Windows Desktop check

All six public downloads matched the draft. Both archives passed provenance verification against the workflow, tag and commit. The installed plugin was active with 10 skills, 7 reviewer roles and 12 hook registrations. Account settings, the integrity keyring and 80 existing ledger prefixes were preserved.

The installed parser recognized the original GPT-6.3 Astra medium trial without reusing it. A separate GPT-6.3 Astra low explorer read the installed version, hashed the parser and confirmed the completion module. The returned digest matched an independent calculation. Desktop recorded the requested pair and one completed turn. Settlement happened automatically and did not repeat. The ledger retained UNKNOWN because no explicit outcome was supplied.

While the child was running, the parent hook denied two calls on Windows. A temporary-file test reproduced the unsupported no-follow timestamp operation. See the [V8.0.2 fix](../v8.0.2/RELEASE_NOTES.en.md).

## Before the fix

V8.0.0 did not recognize the native two-line request with a trailing backslash. A creation receipt without a child link left reconciliation pending. Three regression cases failed on the original implementation, covering Markdown, parent stop and delayed completion. The same inputs were checked after the fix.

## Evidence boundaries

Check input parsing, turn binding, permission and budget, creation receipt, terminal event and result separately. Reject imitated listings, duplicate choices, foreign parents and mismatched turns. Fault injection covers local branches only. Verify installation and live child execution separately on the target account.

The tag workflow produces the build evidence.

The first Windows jobs exposed a mismatch between short and canonical paths. A local short-path fixture reproduced the failure. The repair verifies directory identity and uses long-path-safe I/O for child links, work items and turn intent files.
