# Privacy-specific Laya backlog

Can training Laya to choose REDACT, KEEP or REVIEW reduce exposure without losing useful details? In the [core study](study-error-analysis.md), base Laya left **254 of 300 sensitive spans** partly or wholly visible and damaged **3 of 473 required details** across its own valid previews. Compare the same English checkpoint before and after training, with the scanner held fixed.

**Data preparation has started.** The scanner is fixed (S01, S02), and [neither base Laya nor Rules](scanner-v2-results.md#base-laya-and-rules-on-scanner-v2) was good enough on it to skip training. On December 30, 2026 (Toronto) Amir chose to prepare the fine-tuning data. This covers L01 and the blind labels in LH01. Only the pilot may train before Amir records GO at LH03. The [design](high-level-design.md#privacy-specific-laya) defines the controls and the [implementation plan](implementation-plan.md#privacy-specific-laya-delivery) orders the work.

## Core handoff

- The [core backlog](core-project-backlog.md) preserves the complete merged record at `34665ec99f0c49e2f21fb619c7577080c570f91f`. It includes the [DEV02 approval record](core-project-backlog.md#dev02--main-approvals) from [PR #76](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/76). DEV01, A01–A17 and H01–H15 were DONE. The [HS03 NO-GO](stretch-decision-manifest.json) stands for the [frozen core study](experiment-freeze.md). AS01–AS03 and HS01–HS07 are historical. Use the new IDs below for the follow-up.
- [H16](follow-up-activity-archive.md#h16--instructor-ready-local-demo) continues separately in [PR #74](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/74). The archived TODO predates the revised instructor demo scope.

| State | ID | Task and accountable owner | Needs | Acceptance evidence |
| --- | --- | --- | --- | --- |
| DONE | **H16** | **Prepare the repository for instructors to test the local demo.** All three | A17 and the existing Streamlit prototype | Provide a shareable GitHub revision and an instructor quickstart. From a fresh checkout on a supported machine, an instructor can set up and launch the app, then use the local browser UI to try Rules, Base Laya and Qwen3-4B on the same fictional prompt, review and correct findings, and download the redacted text without Codex. Verify the full path from a fresh checkout. |

## Ownership and sequencing

Follow [AGENTS.md](../AGENTS.md) for states, review and merging. Each task's PR sets its row to DONE once its acceptance evidence is complete, and that takes effect when Amir merges. Checks and review results go in the PR. Study evidence stays in the repository. Entries up to L02 are in the [activity archive](follow-up-activity-archive.md).

**Amir owns all seven human tasks (LH01–LH07)** and provides human acceptance for agent work. He makes the GO or NO-GO decision. No second person is required. An agent proposes the audit labels and Amir labels the same decisions before seeing them (LH01). A scripted check from a clean checkout replaces the second-person replay (LH07). Assignments do not imply acceptance.

**Scanner first.** On December 30, 2026 Amir first chose to train before improving the scanner, then reversed that order the same day. The follow-up now uses scanner-v2. Exports and pilot weights made with scanner-v1 cannot be reused. Base Laya was rerun on scanner-v2 for the development prompts. The held-out comparison still needs its own base run. See the [scanner limit](high-level-design.md#scanner-limit).

### Core administration

| State | ID | Task | Acceptance evidence |
| --- | --- | --- | --- |
| DONE | **DEV02** | **Require designated approval for main.** Coordinator | All paths require the selected owner. Only the repository owner may merge through a PR without a second reviewer. Verify the active rule and ownership file. |
| DONE | **DEV03** | **Streamline the Laya follow-up plan.** Amir | The audit and replay need no second person, the pilot precedes labeling, the scanner limit is documented, and the backlog, design and implementation plan agree. |
| DONE | **DEV04** | **Shorten the repository rules and agent workflow.** Amir | AGENTS.md keeps every rule that protects the study, personal data and human approval. The PR template, README and backlog agree with it, and earlier task activity is preserved unchanged. [PR #82](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/82). |

The [archived record](core-project-backlog.md#dev02--main-approvals) ends before the merge. See the [closeout](follow-up-activity-archive.md#dev02--main-approvals) for the verified outcome.

### Scanner

| State | ID | Task and owner | Needs | Acceptance evidence |
| --- | --- | --- | --- | --- |
| DONE | **S01** | Measure the "redact everything found" rule · Agent | Accepted development labels | Exposure and needed-detail damage on the 100 development prompts, next to base Laya and Rules, using the shared scoring code. [Results](scanner-v2-results.md). |
| DONE | **S02** | Fix the scanner's biggest gaps · Agent | S01 | New scanner revision, tests for every added format, before and after counts on development prompts and on source documents not used to write the patterns. Core archives stay readable. [Results](scanner-v2-results.md). |

### Feasibility

| State | ID | Task and owner | Needs | Acceptance evidence |
| --- | --- | --- | --- | --- |
| DONE | **L00** | Plan the follow-up · Codex | Core record through H15 | Archive matches the merged backlog. H16 remains visible. Design, plan, references and task dependencies agree. |
| DONE | **L02** | Export trainer examples · Agent | L00 | Match the [inference serializer](base-laya-adapter.md#decisions-offsets-and-limits) exactly. Isolate expected actions. Test Unicode, repeated values with different actions, bad slices, forbidden metadata, token overflow and rejected groups. Develop on new fictional fixtures. Reconcile every accepted and rejected row in a manifest. [PR #81](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/81). |
| DONE | **L03** | Build the offline pilot and checkpoint loader · Agent | L02 | Verify a distinct local checkpoint inventory without changing base pins. Exercise optimization, save, reload and validated preview. Test changed files, device fallback, invalid choices, empty scans and sanitized failures. Keep model packages optional. [PR #83](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/83), [run on the study Mac](laya-pilot-run.md). |
| DONE | **LH02** | Measure the pilot · Amir | L03 | Within six person-hours, train on a small set of new fictional examples on the study Mac. Label quality is not under test, and the pilot weights are discarded. Record optimizer steps, skips, zero calibration items, device, peak memory, time, hashes and offline reload with valid typed decisions. Estimate three runs and supervision. Amir accepted the [L03 run](laya-pilot-run.md) on December 30, 2026. |
| DONE | **L01** | Prepare candidate and audit packets · Agent | L00 | Use the [source audit](nemotron-source-audit.md) and [allocation](benchmark-allocation.md). Check source, family, template, exact and near-duplicate exclusions before expansion. Validate offsets, scanner origin, policy and provenance. Propose one labeling rule for candidates that cover only part of an identifier, and get Amir's acceptance before any labeling. Produce agent-proposed labels and a separate blind packet, without the proposals, for 100 decisions spanning all actions and categories. Test overlap rejection and repeated occurrences. No overlap with the 300 benchmark prompts was found. Template links are not in the input exports, so they were not checked. [PR #85](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/85). |
| TODO | **LH01** | Label the audit sample blind · Amir | L01, LH02 passed | Amir labels the 100 decisions before opening the agent proposals. Save his labels first, then record coverage, exact agreement before correction, agreement by action, elapsed effort and corrections to every affected row. Require at least 90/100 action matches. Report it as one human against agent proposals. |
| TODO | **LH03** | Decide whether to scale · Amir | H06, LH01, LH02 or documented blocker | Record a separate dated decision with Amir as owner, audit and pilot evidence, remaining hours and run window. Require all [feasibility conditions](implementation-plan.md#feasibility-decision) for GO. On failure or missing evidence record NO-GO and stop. |

### Training and integration

| State | ID | Task and owner | Needs | Acceptance evidence |
| --- | --- | --- | --- | --- |
| TODO | **LH04** | Accept the training pool · Amir | LH03 GO | Two agent passes, neither seeing the other's labels, label 1,000–3,000 decisions under the policy. Amir reviews every disagreement, every proposed REVIEW and a random sample of at least 100 agreed decisions, stratified by action and category. If that sample has more than 10 wrong actions, fix the cause and repeat with a new sample. Cover all five categories with at least 100 Amir-reviewed decisions per action, adding to the sample where needed. Recheck cross-split exclusions. Preserve both passes, corrections, source and action counts, attribution, hashes and effort. |
| TODO | **L04** | Automate three seeded runs · Agent | LH03 GO, L03 | One fixed supervised recipe, three distinct predeclared seeds, independent starts from the same base. Verify identical inputs, tokenizer, limits and zero calibration. Reject overwrites, skipped rows and partial checkpoints. Test failures and repeatable manifest validation. |
| TODO | **L05** | Connect trained variants to batch previews · Agent | LH03 GO, L03 | Bind seed, configuration and verified artifacts through dispatch, worker and archive. Prove baseline parity except weights and identity. Reject substitutions and duplicates. Regression-test the original core archives, model-free rules, unchanged Qwen and export gates. |
| TODO | **L06** | Implement paired scoring · Agent | L05 | Test a known-answer base/seed pair, partial exposure, safe damage, REVIEW, failures, zero denominators, mismatched inputs and family resampling. Require complete sealed predictions before any evaluator join. Preserve the core report. |
| TODO | **LH05** | Train and freeze · Amir | LH04, L04, L05, L06 | Approve the recipe, seeds and analysis before training. Run all three, reload offline and compare development candidate and payload parity. Freeze code, inputs, settings, hashes, run IDs and outcomes separately. Mark incomplete if any seed is missing or incompatible. |

### Evaluation and handoff

| State | ID | Task and owner | Needs | Acceptance evidence |
| --- | --- | --- | --- | --- |
| TODO | **LH06** | Verify and archive predictions · Amir | LH05 complete | Match the H10 input digest and H11 base archive. Confirm 200 unique attempts per seed including errors, 600 new attempts total. Verify the three archives before the custodian joins labels. Stop on mismatched provenance. |
| TODO | **LH07** | Interpret and reproduce · Amir | LH06 | Report each paired difference, uncertainty, denominators, bounds, coverage, errors, scanner misses and effort. Include regressions and the prior-use limitation. Compute the scanner-only limit on the 200 test prompts and report trained results next to it. From a clean checkout, a script verifies hashes and replays a fixed synthetic subset offline. State that the same operator ran it. Record discrepancies and the artifact guide. |
