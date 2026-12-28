# Privacy-specific Laya backlog

Can training Laya to choose REDACT, KEEP or REVIEW reduce exposure without losing useful details? In the [core study](study-error-analysis.md), base Laya left **254 of 300 sensitive spans** partly or wholly visible and damaged **3 of 473 required details** across its own valid previews. Compare the same English checkpoint before and after training, with the scanner held fixed.

**Start with L01.** Build the disjoint candidate pool and audit tooling first. The independent audit and L02 exporter can proceed from those packets. Only the pilot may train before Amir records GO at LH03. The [design](high-level-design.md#privacy-specific-laya) defines the controls and the [implementation plan](implementation-plan.md#privacy-specific-laya-delivery) orders the work.

## Core handoff

- The [core backlog](core-project-backlog.md) preserves the complete merged record at `dc99420177e023d04731a17dc4885aaf0e12a065`. DEV01, A01–A17 and H01–H15 were DONE. The [HS03 NO-GO](stretch-decision-manifest.json) stands for the [frozen core study](experiment-freeze.md). AS01–AS03 and HS01–HS07 are historical. Use the new IDs below for the follow-up.
- **H16 remains with its existing owner.** The archive shows the last merged TODO. [Draft PR #74](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/74) has the [active IN_PROGRESS instructor-demo record](https://github.com/AmirbahadorRostami/privacy-redaction-tool/blob/chore/h16-final-handoff/docs/project-backlog.md#h16--instructor-ready-local-demo). Keep the three-choice demo independent. When reconciling the two PRs, carry the owner's latest H16 row and activity into this file and retain the archive unchanged.

## Ownership and sequencing

Follow [AGENTS.md](../AGENTS.md) for the State column, claims, isolated branches, verification, review, human merge and closeout. The coordinator assigns one implementation agent per L01–L06 task when claimed. Each active PR holds the current row and activity until merge.

**Amir owns all seven human tasks (LH01–LH07)** and provides human acceptance for agent work. He makes the GO or NO-GO decision and arranges the independent label review (LH01) and second-person replay (LH07). Those checks require separate people from the original annotator and run operator respectively. Amir remains the sole task owner. Assignments do not imply acceptance.

### Feasibility

| State | ID | Task and owner | Needs | Acceptance evidence |
| --- | --- | --- | --- | --- |
| HUMAN_REVIEW | **L00** | Plan the follow-up · Codex | Core record through H15 | Archive matches the merged backlog. H16 remains visible. Design, plan, references and task dependencies agree. |
| TODO | **L01** | Prepare candidate and audit packets · Agent | L00 | Use the [source audit](nemotron-source-audit.md) and [allocation](benchmark-allocation.md). Check source, family, template, exact and near-duplicate exclusions before expansion. Validate offsets, scanner origin, policy and provenance. Produce separate proposed labels and blind packets for 100 decisions spanning all actions and categories. Test overlap rejection and repeated occurrences. |
| TODO | **L02** | Export trainer examples · Agent | L01 | Match the [inference serializer](base-laya-adapter.md#decisions-offsets-and-limits) exactly. Isolate expected actions. Test Unicode, repeated values with different actions, bad slices, forbidden metadata, token overflow and rejected groups. Reconcile every accepted and rejected row in a manifest. |
| TODO | **L03** | Build the offline pilot and checkpoint loader · Agent | L02 | Verify a distinct local checkpoint inventory without changing base pins. Exercise optimization, save, reload and validated preview. Test changed files, device fallback, invalid choices, empty scans and sanitized failures. Keep model packages optional. |
| TODO | **LH01** | Audit labels independently · Amir | L01 | A second human labels the 100 decisions blind. Record both passes, coverage, exact agreement before correction, elapsed effort and corrections to every affected row. Require at least 90/100 action matches. |
| TODO | **LH02** | Measure the pilot · Amir | L03, LH01 passed | Within six person-hours, run corrected training examples on the M2 Max. Record optimizer steps, skips, zero calibration items, device, peak memory, time, hashes and offline reload with valid typed decisions. Estimate three runs and supervision. |
| TODO | **LH03** | Decide whether to scale · Amir | H06, LH01, LH02 or documented blocker | Record a separate dated decision with Amir as owner, audit and pilot evidence, remaining hours and run window. Require all [feasibility conditions](implementation-plan.md#feasibility-decision) for GO. On failure or missing evidence record NO-GO and stop. |

### Training and integration

| State | ID | Task and owner | Needs | Acceptance evidence |
| --- | --- | --- | --- | --- |
| TODO | **LH04** | Accept the training pool · Amir | LH03 GO | Sign off on 1,000–3,000 decisions, all five categories and at least 100 reviewed per action. Recheck cross-split exclusions. Preserve corrections, source and action counts, attribution, hashes and effort. |
| TODO | **L04** | Automate three seeded runs · Agent | LH03 GO, L03 | One fixed supervised recipe, three distinct predeclared seeds, independent starts from the same base. Verify identical inputs, tokenizer, limits and zero calibration. Reject overwrites, skipped rows and partial checkpoints. Test failures and repeatable manifest validation. |
| TODO | **L05** | Connect trained variants to batch previews · Agent | LH03 GO, L03 | Bind seed, configuration and verified artifacts through dispatch, worker and archive. Prove baseline parity except weights and identity. Reject substitutions and duplicates. Regression-test the original core archives, model-free rules, unchanged Qwen and export gates. |
| TODO | **L06** | Implement paired scoring · Agent | L05 | Test a known-answer base/seed pair, partial exposure, safe damage, REVIEW, failures, zero denominators, mismatched inputs and family resampling. Require complete sealed predictions before any evaluator join. Preserve the core report. |
| TODO | **LH05** | Train and freeze · Amir | LH04, L04, L05, L06 | Approve the recipe, seeds and analysis before training. Run all three, reload offline and compare development candidate and payload parity. Freeze code, inputs, settings, hashes, run IDs and outcomes separately. Mark incomplete if any seed is missing or incompatible. |

### Evaluation and handoff

| State | ID | Task and owner | Needs | Acceptance evidence |
| --- | --- | --- | --- | --- |
| TODO | **LH06** | Verify and archive predictions · Amir | LH05 complete | Match the H10 input digest and H11 base archive. Confirm 200 unique attempts per seed including errors, 600 new attempts total. Verify the three archives before the custodian joins labels. Stop on mismatched provenance. |
| TODO | **LH07** | Interpret and reproduce · Amir | LH06 | Report each paired difference, uncertainty, denominators, bounds, coverage, errors, scanner misses and effort. Include regressions and the prior-use limitation. A second person verifies hashes and replays a fixed synthetic subset offline. Record discrepancies and the artifact guide. |

## Task activity

### L00 — Laya follow-up planning

- 2026-12-28T16:48:05-05:00 · IN_PROGRESS · Codex (`/root`), assigned by the project owner. Branch `chore/l00-laya-planning`, worktree `/Users/amirbahadorrostami/Desktop/privacy-redaction-tool/.worktrees/l00-laya-planning`, base `dc99420177e023d04731a17dc4885aaf0e12a065`.
- Preserve the core backlog, plan the privacy-specific Laya experiment and update design, implementation and historical references. A07, H06 and H10–H15 are recorded as DONE. HS03 remains NO-GO for the core study. No model runs or human approvals are part of L00.
- Checked `git fetch origin`, clean status, branches and open PRs. H16 has a separate owner and draft PR #74. Next, publish a draft and verify the archive, links, task dependencies and full suite. PR URL, independent reviewer, reviewed revision, findings, merge and cleanup pending.
- [Draft PR #75](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/75) published after claim `31d8870`.
- 2026-12-28T16:52:44-05:00 · AGENT_REVIEW · Substantive revision `f4dd7c3`. Verified `git diff --cached --check dc99420` and a Markdown-only diff. Python compared the archive byte for byte with `git show dc99420:docs/project-backlog.md`, checked the 14 task IDs and dependency order, and verified 222 local links including 71 anchors after restoring the repository map. `git check-ignore` confirmed local training, checkpoint and run paths. The scanner returned the documented repeated-date slices. `uv sync --locked --offline --extra ui --extra dataset` then `uv run --locked --offline --no-sync --no-cache pytest -q -rs` passed 613 tests with no skips on arm64 Python 3.11.15. Documentation only, so no behavioral RED/GREEN or model run. No test labels opened. No findings yet. Next, independent review by Codex `/root/l00_review` on the pushed head.
- 2026-12-28T16:54:31-05:00 · HUMAN_REVIEW · Codex `/root/l00_review` independently reviewed `6b4585ab72f997c4f3720b6a670421da7a8e786d` against `dc99420177e023d04731a17dc4885aaf0e12a065` on `review/l00-6b4585a` in `/Users/amirbahadorrostami/Desktop/privacy-redaction-tool/.worktrees/l00-review-6b4585a`. [Agent review](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/75#pullrequestreview-6537000565) found no outstanding requests. `git diff --check origin/main..HEAD`, archive `cmp`, 222 relative links including 71 anchors, 13 reference-only files, all 14 task IDs and dependency order, H16 ownership, ignore rules and the repeated-date scanner and serializer example passed. `uv sync --locked --offline --extra ui --extra dataset` and `uv run --locked --offline --no-sync --no-cache pytest -q -rs` passed all 613 tests with zero skips on arm64 CPython 3.11.15. Documentation only. No model runs, training or held-out label access. Next, verify the bookkeeping commit and hand off for human review and merge.
- 2026-12-28T16:58:09-05:00 · CHANGES_REQUESTED · Amir requested sole ownership of all human tasks in the Laya follow-up. Update the active assignments and decision record instructions, preserve independent checks and return the revision for review.
- 2026-12-28T16:58:38-05:00 · AGENT_REVIEW · The active backlog and implementation plan now assign all seven human tasks and human acceptance to Amir. L01–L06 are agent work. Independent checks remain in LH01 and LH07. Python checked every owner, the archive, task order and all 222 links including 71 anchors. `git diff --check` passed and `uv run --locked --offline --no-sync --no-cache pytest -q -rs` passed 613 tests with no skips. No executable changes. Next, independent review of the revised assignments.
- 2026-12-28T16:59:57-05:00 · HUMAN_REVIEW · Codex `/root/l00_review` [re-reviewed](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/75#pullrequestreview-6537054109) `4c189ed934de259ec76b3683e23b6486a0cc0b36` on `review/l00-4c189ed` in `/Users/amirbahadorrostami/Desktop/privacy-redaction-tool/.worktrees/l00-review-4c189ed`. No outstanding requests. Verified Amir owns LH01–LH07, acceptance and GO, L01–L06 are agent tasks and independent checks remain. Archive `cmp`, `git diff --check origin/main..HEAD`, task order and 222 local links including 71 anchors passed. `uv run --locked --offline --no-sync --no-cache pytest -q -rs` passed 613 tests with zero skips. Documentation only, no model runs or held-out label access. Next, verify bookkeeping and hand off for human review and merge.
