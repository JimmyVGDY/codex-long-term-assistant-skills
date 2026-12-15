# Codex Subagent Independent Context and Delegation Protocol

## Core Capabilities

- A subagent handles specialized work in an independent context, keeping intermediate exploration and large reads out of the main session.
- Independent context does not inherit every parent fact automatically; the main agent must provide a minimum complete, unambiguous task packet.
- Every subagent consumes model and tool resources. Multiple agents do not inherently save tokens.
- Independent context is not permission isolation. System read-only status requires a read-only parent session or runtime evidence.

## Minimum Delegation Packet

1. Functional boundary, goals, and non-goals.
2. Current phase, execution profile, risk, and stopping conditions.
3. Baseline, HEAD, packet hash, and freshness.
4. Unique responsibility, file/symbol/call-chain scope, and exclusions.
5. Existing validation, failures, unverified items, and evidence index.
6. Permitted/prohibited operations and isolation level.
7. Approved dispatch profile, permit reference, reserved units, and result schema.

## Return to the Main Session

- Checked scope.
- Consolidated root-cause findings.
- Evidence levels, unverified items, and necessary validation.
- Approved dispatch profile, reserved units, and isolation state.
- Brief conclusion.

Do not return the full parent session, complete diff, long raw logs, every file, or internal reasoning.

## Dispatch profiles

A matching V8 Desktop enhancement uses `desktop-catalog-v3` for new tasks without an explicit project policy. Unknown work prefers GPT-6.2 Sol/medium. Keep the user's main agent selection. Reviewers, Workers and Explorers share the root budget and use only low/medium/high allowed by the bound catalog and host. Existing tasks and explicit project choices keep their policy.

[Model selection and budget](MODEL_ROUTING_AND_COST_POLICY.md)

## Harness Principle

V7.4 follows “a map, not a thousand-page manual”: global rules define boundaries and routing; Skills provide on-demand capability; scripts maintain state, evidence, idempotency, and gates; repositories and external memory retain verifiable facts.
