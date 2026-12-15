# Preimplementation Review and State Controller

## 1. When to Review Before Implementation

Prioritize preimplementation review for public API, message, cache, or serialization contracts; database migrations; authorization boundaries; core state machines; cross-service data ownership; high-concurrency resource budgets; production migrations; and difficult rollback.

A local low-risk repair without a shared contract normally does not require multi-agent review before implementation.

## 2. Minimum Input

First create a reviewable design containing goals and non-goals, success boundaries, confirmed facts and assumptions, affected modules and contracts, recommendation and alternatives, compatibility, security, performance, migration, rollback, and minimum postimplementation validation.

Do not ask reviewers to discuss an entire system without design boundaries.

## 3. Reviewer Composition

Use one or two complementary reviewers by default. Critical work may need three, but the default controller budget remains two until explicitly relaxed.

- A matching V8 Desktop enhancement uses `desktop-catalog-v3` for new tasks without an explicit project policy. Unknown work prefers GPT-6.2 Sol/medium. Keep the user's main agent selection. Reviewers, Workers and Explorers share the root budget and use only low/medium/high allowed by the bound catalog and host. Existing tasks and explicit project choices keep their policy.

Before implementation, review the design, contracts, call chains, and known facts only. Do not present hypothetical defects in code that does not yet exist as confirmed findings.

## 4. Consolidation Gate

After collecting results, deduplicate and consolidate by root cause. Distinguish design defects, risk assumptions, evidence gaps, and out-of-scope recommendations. Confirmed blocking defects restrict the affected action; missing review material permits reversible preparation and scoped implementation with verification left unknown.

Allowed conclusions: passed; passed after revision; blocking issues; incomplete.

## 5. State Controller

`scripts/review_controller.py` maintains the ledger only; it does not start agents. Recommended sequence:

```text
init -> isolation -> plan -> dispatch -> result -> merge -> repair(as needed) -> validate/status -> close
```

The controller records functional boundary, risk, isolation, budget, packet hash, model tier, dispatch, results, and stopping state. After context compaction or agent switching, run `status` or `validate` before continuing; do not rely on conversation memory alone.

The new controller references the native root budget without charging again. Bind a real packet with `plan --packet-dir`; `dispatch` returns script preview parameters for the native dispatch tool. `result` separates file claims from native receipts, and `merge` deduplicates without manufacturing semantic adjudication. Missing material is not a qualification wall. Select old policies explicitly with `--policy-id`.
