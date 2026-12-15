---
name: long-running-task-memory
description: Use for cross-session, multi-stage, multi-module, multi-repository, multi-agent, observation-window, and context-compaction work that needs recoverable checkpoints.
---

# Long-Running Task Memory

Keep the main agent's selection. For subagents, follow [script decisions and bounded flexibility](../multi-agent-independent-review/references/script-first-routing.md) and execute the returned exact parameters. Use the root catalog at low/medium/high. In the V8 catalog unknown work prefers GPT-6.2 Sol/medium without requiring qualification, gain cards or a long justification. Models may propose semantic adjustments, but scripts recalculate them within the existing authorization and root budget. Missing evidence selects a default or degraded path and never becomes a fabricated PASS.

1. Keep task control state, authorization, evidence, and next action in a repository-external agent directory. Code, Git, configuration, and runtime results remain the technical source of truth.
2. Maintain `CURRENT_TASK.md` and `PROGRESS.md`; add `PLAN.md` for multi-stage work.
3. Write event-driven checkpoints at recoverable nodes, before and after high-risk actions, and before pause or context compaction.
4. Use content fingerprints to deduplicate unchanged checkpoints. Archive older active checkpoints after the bounded hot set grows beyond 20.
5. Use a single shared-memory writer. Subagents return structured facts and do not edit shared memory.
6. Recover from the current task, current plan stage, three recent checkpoints, Project Binding, live Git, and runtime state.
7. Task checkpoints do not automatically become Project Memory; project records do not automatically become cross-project knowledge.
8. Scan for credentials and maintain retention and access boundaries.
9. For initial nontrivial development onboarding, index recovery, or shared-capability maintenance, follow the [capability-index workflow](../engineering-quality-delivery/references/capability-index-workflow.md). The index stores invalidatable factual locators; task summaries link IDs and evidence. The coordinator merges increments, while stable memory still requires projection and human review.

Persist verified facts, evidence grade, authorization, state, blockers, risk, and next action—not hidden reasoning. This Skill keeps memory work serial by default and does not create subagents solely for checkpoint maintenance.

## Controlled-Evolution Boundary

This Skill supplies reviewed checkpoints and recovery evidence to cross-task analysis; it does not maintain the evolution contract. Route governance of repeated failures, model cost, Reviewer yield, or Skill-routing deviation to `controlled-evolution-governance`. Ordinary long-running work must not load evolution rules.

For sustained work, interruptions and late results see [continuous work](references/continuous-work.md).
