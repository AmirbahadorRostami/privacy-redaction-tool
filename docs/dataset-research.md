# Dataset selection for privacy redaction and optional Laya fine-tuning

Research date: November 8, 2026. This note supports the revised proposal. Recommendations below are project design choices; published dataset facts are linked to their sources. Dataset cards and visible sample rows were inspected. Full datasets have not been downloaded, audited or used for training.

**Follow-up scope.** This research note records the original proposal. The [source audit](nemotron-source-audit.md) and [benchmark allocation](benchmark-allocation.md) document subsequent work. The [November decision](stretch-decision-manifest.json) was NO-GO for the core comparison. Use the [current plan](implementation-plan.md#feasibility-decision) for the separate Laya pilot and training decision. The data conversion and isolation guidance below still applies.

## Recommendation

Use **NVIDIA Nemotron-PII as the first training-data candidate**, with **Gretel PII Masking English v1 as a fallback**. Retain a small, independently reviewed benchmark tailored to the project's privacy policy. Public annotations can reduce passage creation and identifier-location work, but they do not provide all the decisions required by this project.

Keep the required comparison of rules, an existing Laya checkpoint and a generative LLM. Treat privacy-specific fine-tuning as optional. Start from the same general English Laya checkpoint used in the baseline, and preserve the scanner when comparing before and after training.

## Dataset shortlist

| Dataset | Published evidence and availability | Recommended role | Adaptation needed |
| --- | --- | --- | --- |
| [NVIDIA Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII) | Synthetic English documents; character spans, entity labels, document metadata and train/test files. Listed license: CC BY 4.0. | First training source; also a pool of separate passages to adapt for development and evaluation. | Verify offsets and contextual meaning; map only the project's categories; add KEEP, REVIEW and task-relevant safe-detail labels. |
| [Gretel PII Masking English v1](https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1) | Synthetic English text with entity strings/types; 50,000 training, 5,000 validation and 5,000 test records. Listed license: Apache 2.0. | Fallback if the first source fails the pilot; optional supplementary domains. | Resolve each entity to the correct occurrence in the text. Inspect ambiguous, absent and repeated matches. Apply the project policy. |
| [Text Anonymization Benchmark](https://github.com/NorskRegnesentral/text-anonymization-benchmark) | 1,268 English court cases, human annotations, offsets, masking decisions and co-reference information. Repository states MIT licensing. | Reference for annotation design and an optional later transfer study. | Legal cases concern real people and a specified anonymization target. Its direct/quasi-identifier policy differs from ours. It would expand the synthetic-only study and is not in the proposed training pool. |
| [AI4Privacy PII Masking 200k](https://huggingface.co/datasets/ai4privacy/pii-masking-200k) | Multilingual collection with a separate English file. Its [LICENSE](https://huggingface.co/datasets/ai4privacy/pii-masking-200k/blob/main/LICENSE) and [license.md](https://huggingface.co/datasets/ai4privacy/pii-masking-200k/blob/main/license.md) contain custom eligibility and redistribution provisions. | Reserve alternative, not the first choice for this course project. | Check the terms applicable to the pinned revision and intended distribution before use. Do not describe it as unconditionally permissive. |

**Nemotron metadata discrepancy.** The current viewer reports 200,000 total rows and a 100,000-row training split, while the narrative card describes 100,000 total and 50,000 per split. Record the actual counts from the pinned files during ingestion; the proposal deliberately does not rely on a corpus-size claim. The displayed `spans` column is string-valued, so ingestion must inspect and safely parse its actual representation rather than assume a native list. [Dataset page](https://huggingface.co/datasets/nvidia/Nemotron-PII)

**A concrete reason to audit.** A visible Gretel example labels a vehicle's next-service date as a date of birth. That is a sample-level inconsistency, not an estimate of the dataset's overall error rate. It demonstrates why converting every source label directly into REDACT would be unreliable. [Published sample viewer](https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1)

## What public data can and cannot replace

The source datasets mainly describe entity identity and location. Our task additionally asks whether that particular occurrence should be removed under a contextual policy. An address can be a private residence, a public venue or unclear. A date can be a birthday or a necessary appointment detail.

The inspected schemas do not supply the full combination of our three actions and task-specific safe-detail annotations. TAB has masking decisions, but for a different threat model. Consequently:

- Reuse suitable text and span annotations instead of writing all positive examples from scratch.
- Add or review action labels according to our policy; a source entity type is evidence, not a final decision.
- Retain human review for contextual exceptions, full address boundaries and useful details.
- Do not treat unannotated text as automatically safe. It can contain missed entities.
- Create a modest set of difficult negatives and ambiguous cases if the public records do not cover them.

This reduces drafting and span-marking effort. The amount saved is not yet measured. Time the first 100-decision audit and estimate remaining work from the observed correction rate and minutes per example before expanding the sample.

**H04 context metadata.** The [runtime/study handoff](runtime-study-handoff.md) retains the existing architecture and dataset allocation. Sentences extracted around validated model findings are display metadata, not source annotations, policy labels or independent human judgments. They do not replace annotation/adjudication or resolve ambiguous imported entities. Keep gold/provenance outside detector payloads and retain the partition-before-expansion procedure below. H04 adds no dataset audit or training-feasibility evidence.

## Proposed data conversion

1. **Pin and inventory.** Record repository ID, immutable revision, file hashes, original split, license text, source row ID, schema and actual counts. Use only one primary source initially to keep ingestion manageable. Preserve attribution and record modifications when distributing derived material.
2. **Partition before expansion.** Keep a source document, its duplicate/template family, all derived candidates and all paraphrases together. Reserve development and test groups before creating training rows. Check exact and near-duplicate overlap across sources as well as across splits. Document template-leakage risks that cannot be eliminated.
3. **Select the operating envelope.** Prefer short unstructured English passages suitable for prompts. Keep enough context for the policy decision. Reject or manually repair examples that lose decisive context when shortened; recalculate all offsets after changes. Do not silently truncate.
4. **Validate evidence.** Check that each offset identifies the stated substring. Parse annotation strings with a safe parser, never executable evaluation. For entity-string annotations, find all literal occurrences and manually resolve ambiguity; never silently choose the first match.
5. **Map entities.** Use the table below. Exclude out-of-scope categories from the training objective rather than converting them all to KEEP. Include scanner-proposed false positives and full-span annotations to avoid teaching only easy positive cases.
6. **Assign actions.** Review each contextual exception and ambiguous case. Audit automatically mapped positives in a stratified sample. Corrections must propagate to all derived rows. Preserve reviewer decisions and adjudication notes.
7. **Package decisions.** One model input contains the original passage, an explicitly marked candidate occurrence, the shared privacy policy and the three action definitions. Store the correct action separately. Gold labels, source entity tags and annotation explanations must not leak into the model's input.
8. **Record coverage separately.** Gold candidates missed by the scanner can inform diagnosis. They remain end-to-end misses at evaluation even if the trained model could classify them when supplied. Track decision accuracy on actual scanner candidates separately from the full redactor's privacy and information-loss measures.

| Source entity type or case | Project treatment |
| --- | --- |
| Name, first name, last name | Map to PERSON only when context identifies a private individual. Combine adjacent name components where needed to match the full-expression policy. |
| Email, phone number | Map to EMAIL or PHONE; personal contacts are REDACT, clearly public organizational contacts are KEEP, uncertain status is REVIEW. |
| Street address or address | Map to HOME_ADDRESS only when residential context supports it. Include unit and related address components where necessary; a street-only annotation may be incomplete. |
| Date of birth | Map to DOB after verifying that the text actually describes a birth date. |
| General date, time, public venue | Candidate KEEP examples only after checking their contextual role. Mark needed appointment details separately for utility evaluation. |
| Unsupported categories | Omit from the supervised decision pool or review under an explicitly revised policy; do not silently expand the scope. |
| Insufficient context | REVIEW when the policy cannot resolve the status. Annotator disagreement alone does not establish this label. |

## Dataset sizes and separation

These are proposed project targets, not published requirements for successful fine-tuning.

| Collection | Planned size and role |
| --- | --- |
| Core development set | 100 prompts for implementation choices and, if enabled, training diagnostics. No gradient updates on these examples. |
| Core held-out test set | 200 prompts with adjudicated privacy and required-safe-detail labels. Open to final scoring only after configuration freeze. |
| Optional training pool | 1,000–3,000 candidate decisions from disjoint source groups, including at least 100 reviewed examples of each action. Record both decision count and number of unique source documents. If coverage cannot be achieved within budget, stop the stretch work. |
| Training smoke test | A small subset of the optional training pool used to verify optimization, saving, reloading and valid outputs. It is not a performance benchmark. |
| Calibration, only if used | Separate source groups excluded from gradient updates and final testing. Disable automatic item-level calibration splitting if it would mix candidates from the same document across splits. |

Prefer upstream training records for the optional training pool. Development passages can be reserved from that upstream pool before conversion; benchmark test passages can use disjoint upstream test records plus independently authored scenarios. Record the exact allocation. A public split does not automatically prevent shared templates or unknown prior exposure in pretrained models.

All 300 project benchmark prompts still need review under the project policy, even when their passages originate in public data. Add a natural user task and mark its required safe details. Keep official source-benchmark scores separate from scores on our adapted prompts. Select the blinded utility-check subset before inspecting detector outputs.

## Training route and scope control

Laya documents `laya.train.finetune`, labeled JSONL input, a supervised `soft-ce` option, a frozen-encoder mode and MPS execution. Its checkpoint can be reloaded with `laya.load`. This supports a small Python pilot; it does not establish performance or memory use on this particular Mac. [Laya fine-tuning guide](https://nandhakishorm.github.io/laya/finetune/)

Proposed experiment: one fixed supervised recipe, three prespecified random seeds, the same initial checkpoint and the same scanner. Save every run and report every valid result. Freeze the recipe using development evidence only; do not select a winner using the final test. Use an explicitly learned REVIEW action. Confidence thresholds and confidence-calibration claims are outside the initial stretch experiment.

The trained model is an additional configuration of the System 1 detector, making four configurations within three detector categories. Compare Laya before and after training to isolate adaptation as far as the fixed pipeline allows. Comparisons with the untuned LLM remain system comparisons with different adaptation budgets. Record training effort and data access for transparency. A negative or unchanged result is still a valid completed experiment.

## November 17 decision checkpoint

The proposal uses November 17, 2026, ahead of the November 24 experiment freeze. The team records GO only if all conditions are met:

- The three required detectors run through validation and preview on development examples.
- An independent review of 100 proposed training decisions, covering all three actions and all five information categories, confirms at least 90% of their action labels; correct all detected action and span errors. This is a project quality gate, not proof of overall dataset accuracy.
- A small local training run completes, saves, reloads and produces schema-valid decisions. Memory and observed runtime support the planned run budget.
- The remaining curation, three runs, analysis and documentation fit **30 additional person-hours** before November 24 without delaying the core study. This is a stop limit, not a promise that training can be completed in 30 hours.

Use at most six person-hours for the training compatibility spike; stop earlier for an unresolved blocker. No accuracy gain is required to pass the feasibility gate. If any condition fails, record NO-GO and retain the original study. If work is unfinished at the freeze, archive its status as an incomplete extension and exclude it from comparative claims.

## Decisions to resolve through the pilot

| Question | Resolution |
| --- | --- |
| How many usable rows remain after length, policy and duplicate checks? | Count the pinned source files and filtered pool; do not rely on the conflicting Nemotron card totals. |
| Are KEEP and REVIEW cases sufficiently varied? | Inspect action counts by information type and scenario. Add targeted fictional cases where needed; never manufacture labels to meet a quota. |
| Does the adapter preserve full names and complete addresses? | Audit original substrings, merged boundaries and repeated occurrences; correct the mapping before expansion. |
| Can the M2 Max complete three runs in time? | Measure the smoke test, including backward passes, checkpoint I/O and validation; extrapolate conservatively and decide at the gate. |
| What if public labels require extensive correction? | Stop scaling the pool. Try the fallback only if it fits the same deadline and effort cap; otherwise declare NO-GO. |

The dataset search identifies a feasible starting point for reducing manual work. Dataset quality, training success and improvement on privacy redaction remain to be established by the proposed experiments.
