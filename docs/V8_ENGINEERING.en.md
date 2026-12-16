<!-- Generated from locales/en/docs/V8_ENGINEERING.md; edit that source and run scripts/documentation.py sync. -->

# Desktop V8 engineering guide

Start with the request, relevant code, consumers and tests. Use diagnostics for onboarding, design and regressions. These internal management and validation tools support Codex Desktop. The base plugin still provides ten skills. Enhanced operation requires matching plugin, account runtime and hooks.

## Model choice

A matching enhanced installation selects `desktop-catalog-v3` for new tasks unless the project has an explicit choice. Existing roots retain their original digest. The user chooses the main model. The root budget, account inventory and exact child-tool capabilities constrain dispatch.

| Work | Preferred candidate |
| --- | --- |
| Lookup and mechanical work | GPT-6 Luna low |
| Structured extraction | GPT-6 Luna high |
| Ordinary or unknown | GPT-6.2 Sol medium |
| Complex implementation | GPT-6.2 Sol high |
| Images and interfaces | GPT-6.1 Terra medium |
| Cross-domain decision and complex engineering | GPT-6.3 Astra medium and high |

Eight models register low, medium and high. GPT-6.2 Astra, GPT-6.1 Sol, GPT-6 Sol and GPT-6 Astra remain available subject to host support. Automatic dispatch excludes xhigh, max, ultra and persistent. Planning units are separate from actual charges. Check visibility, tool acceptance, settlement and quality independently.

A first line can specify `task_kind=visual`, `task_kind=complex_engineering`, `task_kind=complex_implementation` or `task_kind=structured_extraction`. Request an exact pair with `model=gpt-6.3-astra reasoning_effort=medium`. Explicit choices cannot silently change when unavailable or unaffordable. For incomplete native evidence, see the [one-time trial](../locales/en/docs/MODEL_ROUTING_AND_COST_POLICY.md). Preview a switch before changing policy for future tasks. Check all active and historical ledgers before replacing readers.

## Inspection scope

Run the internal commands from the package source root, using authorized inputs. Keep reports outside the inspected repository.

~~~text
python scripts/cp-runtime.py project-inspect --repo-path <repo> --mode quick
python scripts/cp-runtime.py project-inspect --repo-path <repo> --mode standard --deferred-id ISSUE-7
python scripts/cp-runtime.py project-inspect --repo-path <repo> --mode deep
~~~

Quick reads Git names and markers only. Standard reads at most 250 sources and 4 MiB. Deep reads at most 1,600 sources and 24 MiB and inspects the last 30 commits and entry documents. Budget limits, dynamic imports, aliases and external consumers remain explicit unknowns. Duplicate files, repeated migration versions, environment discrepancies, JS/TS cycles and renderer dependencies on server modules require review. Never infer risk from line count alone or delete code because a consumer was not found. Deferred IDs are caller-supplied. Findings grant no write access.

## Regression controls

Run a focused test and a valid control in isolation. Save UTF-8 JUnit XML. Capture the intended failure before changing the working tree, then verify the fix in the same repository with an unchanged test. Replace the paths and case names below.

~~~text
python scripts/cp-runtime.py fix-observation --repo <repo> --profile <profile> --task fix-1 --test-file <test> --report <old.xml> --case Cart::total --control Cart::empty --marker WRONG_SUM
python scripts/cp-runtime.py fix-observation --repo <repo> --profile <profile> --task fix-1 --test-file <test> --report <new.xml> --case Cart::total --control Cart::empty --marker WRONG_SUM --before <before.json> --artifact <artifact>
~~~

Save the original first JSON output as an external `before.json`. Check which command and environment produced each report. Reports and tests are limited to 2 MiB each and artifacts to 64 MiB. Hashes compare content. They cannot establish report provenance, deployment or behavior in production. If reproduction is unsafe, keep alternative evidence and record the gap.

## Recovery and lessons

With a comparable baseline, `resume` reports added and removed commits, path counts, working changes and a bounded sample. Recheck overlapping evidence first. No overlap cannot renew stale conclusions. A dirty starting point or divergent history yields only a partial explanation. Ongoing work, interruptions and retries share one budget. Reconcile first.

Use `knowledge-candidate --card <card.json>` with a promoted project projection, applicability, limitations and summary. Categories are pattern, decision, incident, regression and static-check. The six fields below create a review candidate only. Cross-project validation, privacy review and execution authority are independent.

~~~json
{"symptom":"duplicate pages","cause":"tied sort keys","guard":"add stable ordering","counterexample":"unique sequence","verification":"page across equal dates","expires_when":"pagination changes"}
~~~

Import matched observations into `scripts/ux-benchmark.py`. Compare first response, skill count, repeated reads, retries, repeat confirmations, tool use and repairs. Missing values stay unknown. Process exit alone cannot prove business results.

## Exact trials and automatic settlement in V8.0.1

Send these two lines in one message. A single trailing backslash before the line break is accepted as a Markdown hard break. Quoted requests, duplicates, conflicting choices and negations cannot substitute for the original instruction.

~~~text
model=gpt-6.3-astra reasoning_effort=medium
try the selected exact profile once
~~~

The host may omit the built-in tuple declaration. A recent paired `list_agent_models` call and result in the bound native parent can inform a bounded attempt when the complete account inventory also lists the exact pair. Coverage stays partial. The listing grants neither user authority nor a higher budget. A missing or changed format preserves the conservative path. A model request does not prove backend identity.

A parent tool or stop can recover a created child whose callback was lost. The local Desktop index provides candidate paths only. The assistant checks the original ledger, parent, role, repository, start time and single turn against the native transcript. If the index is unavailable or evidence is ambiguous, leave the reservation in flight and reconcile the same handle. A completed call without an explicit outcome retains `UNKNOWN`. Verify the returned work separately.

## Parent tool availability in V8.0.2

A running child keeps its reservation. Parent tools can continue on Windows while the hook checks the pending marker. The next checks rotate competing markers under lock and settle a verified completion once.
