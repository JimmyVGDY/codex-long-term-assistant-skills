# Technical choices and failure rehearsal

Use this for new products, major features, technology selection, system redesign and expensive-to-reverse decisions. Skip it for local fixes, isolated questions and repeated steps under an accepted design.

1. Name the user, observable problem, constraints, success signal and first-release exclusions. Separate evidence from hypotheses and intended outcomes.
2. Check whether a step can disappear, states or interfaces can merge, or an existing tool can do the work. Verify actual consumers through the [reuse workflow](component-module-reuse.md). For third-party dependencies check version, maintenance, license, data transfer and exit cost. Mark missing evidence unknown.
3. Compare viable options on business fit, ownership, cost, permissions, performance, migration and rollback. Consider a simpler process, existing or open-source software and a small custom implementation. Explain the cost of rejecting each alternative. If only one option works, show why.
4. Identify hard-to-reverse data models, public contracts and irrevocable writes. Reuse decision records. Explain rollback losses, authorization and the smallest experiment that could overturn the decision. Continue within existing authority.
5. Work backward from likely failure. For each priority scenario give the trigger, first signal, prevention, test and stop condition. Prioritize data loss, authorization errors and irrecoverability.

For an asynchronous vendor, rehearse a timeout after acceptance. Repeat a submission with one idempotency key and check for one job and one charge. If remote status is unavailable, keep the record pending reconciliation. Local simulations cannot establish vendor acceptance.

Record the recommendation, smallest experiment, exit cost and reconsideration trigger in the existing plan. A decision grants no external write access.
