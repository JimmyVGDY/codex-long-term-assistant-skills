<!-- Generated from locales/en/.github/CONTRIBUTING.md; edit that source and run scripts/documentation.py sync. -->

# Contributing guide

Chinese version: [CONTRIBUTING.md](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/blob/master/.github/CONTRIBUTING.md)

Thank you for contributing to the Codex Cross-Project Engineering Assistant. Every change should preserve safety boundaries, bilingual consistency, and rollback capability.

## Before starting

1. Search existing Issues and Pull Requests to avoid duplicate work.
2. A defect report should include a minimal reproduction, actual result, expected result, and environment details.
3. Open an Issue before a substantial behavior change to define scope, compatibility, and validation evidence.
4. Never place vulnerabilities or sensitive information in a public Issue. Follow the [security policy](https://github.com/JimmyVGDY/codex-long-term-assistant-skills/blob/master/.github/SECURITY.en.md).

## Development conventions

- Create a short-lived branch from `master`; recommended prefixes are `feat/`, `fix/`, `docs/`, `test/`, and `ci/`.
- Keep `master` as the only long-lived branch. After merging temporary development branches, remove their local and remote references; check unmerged work and preserve working-tree changes before cleanup.
- Keep changes minimal and sufficient. Do not bundle unrelated refactors, dependency upgrades, or formatting.
- Provide separate Chinese and English natural-language documents. Use clean paired Chinese/English blocks for source comments and docstrings.
- Do not hard-code a model or reasoning effort in Reviewer TOML files.
- A matching V8 Desktop enhancement uses `desktop-catalog-v3` for new tasks without an explicit project policy. Unknown work prefers GPT-6.2 Sol/medium. Keep the user's main agent selection. Reviewers, Workers and Explorers share the root budget and use only low/medium/high allowed by the bound catalog and host. Existing tasks and explicit project choices keep their policy. Keep project isolation, privacy, journal integrity and execution_authorization=NONE.
- When adding runtime files, update the matching tests, English coverage, and release-build gates.

## Commit format

Commit messages follow:

```text
<type> | <Chinese summary>
```

Common types include `feat`, `fix`, `docs`, `test`, `ci`, `refactor`, and `chore`. Keep each commit single-purpose and independently reversible.

The summary remains Chinese so repository history follows one consistent convention.

## Local validation

```powershell
python scripts\localization-audit.py --strict
python scripts\check-links.py --strict
python scripts\validate-package.py
```

The link check covers every tracked Markdown path, same-repository URL, and heading anchor; a scheduled workflow additionally probes external links. Changes that affect release construction should also build and verify both reproducible language archives. Mark every skipped check in the Pull Request and describe the remaining risk.

## Pull Request content

A Pull Request should include:

- purpose and scope;
- key implementation details and compatibility impact;
- executed commands and actual results;
- unverified items, risks, and rollback path;
- documentation and bilingual synchronization status.

Merge, release, and deployment are distinct actions. Pull Request approval does not grant release or environment-operation authority.
