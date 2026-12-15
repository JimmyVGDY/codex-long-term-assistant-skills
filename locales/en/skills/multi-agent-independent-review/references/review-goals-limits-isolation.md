# Review Goals, Budgets, and Runtime Isolation

## 1. Goal

Multi-agent review independently covers important risks; it does not maximize reviewer count:

> Discover once, attribute consistently, repair centrally, reuse evidence, and rereview only affected areas.

The coordinating agent alone dispatches, budgets, consolidates, and makes the final decision. Reviewers do not modify the workspace, maintain shared ledgers, or spawn further agents.

## 2. Root budget

A matching V8 Desktop enhancement uses `desktop-catalog-v3` for new tasks without an explicit project policy. Unknown work prefers GPT-6.2 Sol/medium. Keep the user's main agent selection. Reviewers, Workers and Explorers share the root budget and use only low/medium/high allowed by the bound catalog and host. Existing tasks and explicit project choices keep their policy.

Read the actual limits, holds and outstanding calls from the root journal. Standard and Strict tasks allow up to three concurrent calls and one Astra across versions. Earlier V3/V4 rules apply only to their original roots. See [routing](script-first-routing.md).

## 4. Runtime Isolation

TOML `sandbox_mode = "read-only"` expresses configuration intent only. Record the parent session's actual sandbox, confirmed agent type, controlled probe, and final isolation level separately:

| Level | Definition | Permitted Claim |
|---|---|---|
| `system-readonly` | Parent session is read-only, or a controlled probe is explicitly denied by the sandbox, and agent type is confirmed | System-isolated review |
| `logical-readonly` | Parent session is writable and the reviewer refrains from writing by instruction | Logically read-only review |
| `self-review` | Implementation agent checks its own work | Not a substitute for independent review |
| `unknown` | Evidence is insufficient | Unverified |

Production, real data, authorization security, money, inventory, and irreversible migrations require `system-readonly` by default. A writable parent session without sandbox-denial evidence can claim only `logical-readonly`.

A controlled write probe may run only in a disposable temporary Git repository. Never probe in the real project, a production directory, an account home directory, or a real-data directory.
