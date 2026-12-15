<!-- Generated from locales/en/docs/releases/v8.0.0/VALIDATION_REPORT.md; edit that source and run scripts/documentation.py sync. -->

# V8.0.0 Validation Report

[V8.0.0](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/tag/v8.0.0) was published on 2026-12-15 18:04:56 UTC. The tag points to [8dffcc5443d9](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/commit/8dffcc5443d91b19116682e8ab34f9070a341c28).

[PR #34](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/pull/34) · [CI](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49574728426) · [master](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49592798281) · [Release](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49593009603)

## Tagged build

| Runner | Interpreter | Package passed / skipped | Runtime passed / skipped |
| --- | --- | ---: | ---: |
| Ubuntu | [Python 3.11.18](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49593009603/job/152715755438) | 1420 / 45 | 260 / 6 |
| Ubuntu | [Python 3.13.17](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49593009603/job/152715755376) | 1420 / 45 | 260 / 6 |
| Windows | [Python 3.11.9](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49593009603/job/152715755440) | 1462 / 3 | 266 / 0 |
| Windows | [Python 3.13.17](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/actions/runs/49593009603/job/152715755528) | 1463 / 2 | 266 / 0 |

All four jobs completed without failures. Each row represents one environment. Environment skips are separate from passed cases.

## Public downloads

| File | SHA-256 |
| --- | --- |
| [Codex-Skills-V8.0.0-en.zip](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.0/Codex-Skills-V8.0.0-en.zip) | `6654182efdb3c6b9182d87652341c4b414777696f2e6cc42b318f5b0fcac8852` |
| [Codex-Skills-V8.0.0-provenance.json](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.0/Codex-Skills-V8.0.0-provenance.json) | `630df39bb854a98be63a56ef74857fab30a054b6d04dd9bd3b9b43c47815113e` |
| [Codex-Skills-V8.0.0-zh-CN.zip](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.0/Codex-Skills-V8.0.0-zh-CN.zip) | `d5d85b616a778832f63a665e2d333cc4df48bd14419273eb1223690335d3feac` |
| [SHA256SUMS.txt](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.0/SHA256SUMS.txt) | `1d25e91555d0e3dd2187006a797363b24f1cdffe2e8b2c40371cf8d104d9795e` |
| [witness-en.json](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.0/witness-en.json) | `645b36efbd178ac1b6349bdbe0a4b68124ce929f4307ea96e509869cf45f64aa` |
| [witness-zh-CN.json](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/releases/download/v8.0.0/witness-zh-CN.json) | `0f1433d7667e6b83cce66abbf6a1b08e4fc3ea8a6b14770f64d704f2f23d82eb` |

## Development snapshots

During development on Windows Python 3.12.9 the routing, budget and hook suite passed 73 of 75 checks with two environment skips. Engineering and recovery passed 34 of 36 with two skips. Catalog tests cover eight models, three permitted efforts and three roles. Synthetic routing does not establish live availability or execution for each combination.

The tables above record the signed release, separately from development checks.

The combined candidate passed 113 of 117 targeted cases, with four environment skips. The earlier workspace check included an ignored directory. The old full run also encountered a Windows environment restoration issue with empty temporary Git configuration values. Repeat checks isolated host-injected settings without changing user Git configuration.

The Desktop management component installed and verified the candidate in an isolated Windows account directory. The matching reader selected `desktop-catalog-v3` for new work. A separate account inventory query timed out on cold start and succeeded on retry. All 24 standard effort pairs across eight models mapped into the catalog. This does not prove live child execution on each model in a fresh session.

For the revised development snapshot, Windows Python 3.12.9 and Ubuntu Python 3.12.3 each built both languages twice. Corresponding archives matched byte for byte across systems. Tagged artifacts retain their own signed provenance. Corrected directory links passed a strict site build and 57 documentation and release checks.
