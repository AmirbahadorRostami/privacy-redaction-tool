# Building and evaluating the redactor

## Privacy-specific Laya delivery

The [proposal](proposal.docx) called privacy fine-tuning a stretch goal. This follow-up will compare base Laya with three independently trained versions of the same English checkpoint. The [high-level design](high-level-design.md#privacy-specific-laya) defines the comparison. The [active backlog](project-backlog.md) tracks assignments and evidence. On December 30, 2026 Amir reordered the work: measure the "redact everything found" rule, fix the scanner, and fine-tune only if that rule damages too many needed details. The first two steps are recorded in the [scanner-v2 results](scanner-v2-results.md). Amir then chose to prepare the training data (L01). Full curation and training still need his GO at LH03, and he accepts the pilot before he labels the audit sample.

The [original decision](stretch-decision-manifest.json) remains NO-GO for the [core freeze](experiment-freeze.md). The November dates have passed. Use the evidence below to decide whether the follow-up is feasible and agree on a new run window. The original six-hour pilot and 30-hour scaling limits are the proposed planning budget for this phase. Record any revised budget before work against it begins.

**Human ownership.** Amir owns LH01–LH07, accepts the agent deliverables and makes the feasibility decision. He labels the audit sample blind against agent proposals and runs a scripted reproduction check. No second person is required.

### What carries forward

| Core milestone | Reuse and limits |
| --- | --- |
| 1–2. Runtime, policy and benchmark | Use arm64 Python 3.11 on the 32 GB M2 Max, the [approved policy](privacy-policy.md), [source audit](nemotron-source-audit.md) and [allocation](benchmark-allocation.md). Keep all 100 development and 200 test prompts out of gradient updates. The four reserved families alone do not establish training coverage. |
| 3–4. Detection, preview and review | Use [scanner-v2](scanner-rules.md), the [base adapter](base-laya-adapter.md), Unicode validation, [rendering](span-rendering.md) and review gates. Keep rules free of model dependencies and Qwen discovery independent. Interactive use retains its three choices. |
| 5–6. Evaluation and archives | Preserve the [protocol](evaluation-protocol.md), H10 manifests, 600 core quality attempts, 540 scheduled warm timing attempts and [accepted results](study-error-analysis.md). Use a separate run namespace and pair each seed only with base Laya. The accepted base predictions used scanner-v1, so rerun base Laya on scanner-v2 in the new namespace before pairing. |
| 7. Reproduction and handoff | Use the [reproduction guide](reproduction-guide.md) for base evidence. The [H16 instructor demo](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/74) is a separate workstream. Its delivery does not depend on fine-tuning. |

The [original milestone plan](https://github.com/AmirbahadorRostami/privacy-redaction-tool/blob/dc99420177e023d04731a17dc4885aaf0e12a065/docs/implementation-plan.md) records the initial schedule and checklists. Check the [archived backlog](core-project-backlog.md) for actual outcomes and deviations.

### Repository map

Paths below are relative to `src/redact/`. The follow-up configuration is a planned addition. See [setup and testing](../README.md#set-up-and-test) for the locked environment.

| Area | Existing modules | Follow-up responsibility |
| --- | --- | --- |
| Data | `benchmark.py`, `benchmark_validation.py`, `scanner.py`, `training_export.py` | L01 builds disjoint packets. L02 [exports one example per occurrence](../data/training/README.md#export-trainer-examples). |
| Decisions | `detectors/laya.py`, `laya_runtime.py`, `laya_trained.py`, `laya_training.py`, `policy.py` | L03 [trains and reloads one checkpoint](../data/training/README.md#train-and-reload-one-checkpoint) under its own inventory. L04 freezes the recipe. |
| Preview | `contracts.py`, `pipeline.py`, `render.py`, `session.py`, `streamlit_app.py` | L05 reuses validation and rendering and checks that the UI stays unchanged. |
| Runs | `cli.py`, `batch.py`, `batch_worker.py`, `batch_archive.py` | L05 keeps follow-up dispatch and artifacts separate from core jobs. |
| Scores | `evaluate.py`, `report.py`, `report_statistics.py` | L06 pairs each trained seed with archived base predictions. |

### Prepare the data and pilot

1. **L02 · Export one example per occurrence.** Call `detectors.laya.serialize_candidate` and preserve its exact `state` and `questions` in JSONL. Add only `expected` with an `action` key as the training target. Keep row IDs and provenance in a separate manifest. Reject wrong offsets, missing targets, changed question options, leaks and truncation. Verify the model input matches inference on repeated and Unicode literals. Develop this on new fictional fixtures. It does not wait for the training pool.
2. **L03 · Isolate the trainer and loader.** Add an optional training entry point. Verify the unchanged English base using `laya_runtime.py`. Load derived files through a separate verified inventory. Share the decision logic in `detectors/laya.py`, which currently emits a base identity. Test invalid or exchanged artifacts and sanitized failure paths. Never replace the base pins. Keep the pilot separate from the core configuration parser.
3. **LH02 · Run the compatibility pilot.** Use a small set of new fictional examples. This tests the training path, so it does not wait for audited labels, and its weights are discarded. Check the locked Laya 0.4.31 trainer locally. Start with `TrainConfig(loss="soft-ce", calib_frac=0.0, seed=seed, max_len=4096, head_max_len=192)`. Verify train-item counts, zero calibration items, optimizer updates and actual device. Save to a new directory, reload offline in a fresh process and obtain valid typed decisions and shared previews. Capture elapsed time, peak memory, skips, backend changes and supervision effort. Stop after six person-hours or earlier for a blocker. A dry run cannot establish training feasibility.
4. **L01 · Build a blind audit packet.** Reuse `benchmark.py` and `benchmark_validation.py` under `src/redact/`. Start with the pinned Nemotron training split. Follow the [dataset conversion procedure](dataset-research.md#proposed-data-conversion) and retain attribution and transformations. Group source documents, templates, paraphrases and exact or near-duplicates before deriving rows. Check against both benchmark partitions using input-only group records. Quarantine unresolved matches. Use new fictional contexts for underrepresented actions, or audit Gretel under the same controls if the primary source fails. The policy covers candidates holding only part of an identifier [for addresses](privacy-policy.md#home_address). Propose one rule for the other categories. Amir accepts it before any proposals or blind labels are made. Record it as a training-label convention and leave `privacy-policy-v1.0` unchanged. Keep the agent proposals in a separate file from the blind packet.
5. **LH01 · Label the sample blind.** An agent proposes actions for 100 scanner decisions covering PERSON, EMAIL, PHONE, HOME_ADDRESS and DOB, including REDACT, KEEP and REVIEW. Amir records his own actions before opening the proposals. Save both passes, agreement before corrections overall and by action, review time and reasons for changes. Propagate corrections to all derived rows. KEEP needs contextual evidence. Disagreement alone cannot justify REVIEW. Describe the result as one human against agent proposals, never as agreement between two human annotators.

### Feasibility decision

**LH03 · Amir decides whether to scale.** Record his dated GO or NO-GO decision and link the evidence in a separate follow-up manifest. Preserve the HS03 manifest. Proceed to full curation and training only on explicit GO.

| Evidence | Required for GO |
| --- | --- |
| Core workflow | Confirm the [H06 previews](core-project-backlog.md#h06--core-preview-acceptance) and compatible [H10 settings](experiment-freeze.md#detectors-and-operating-settings). |
| Training labels | At least 90 of 100 agent-proposed actions match Amir's blind decisions before correction. Coverage is complete and all known span and action errors are corrected. |
| Local feasibility | The measured optimization, save, offline reload and preview succeed. The device and peak memory support the intended recipe. |
| Capacity | Estimate curation, supervision of three runs, verification and reporting from measured effort. Confirm a run window and at most 30 additional person-hours under the proposed budget. Protect the core handoff. |

If evidence is missing or any condition fails, record NO-GO and the blocker. An accuracy gain is unnecessary at this stage. If work later exceeds the approved budget or a seed cannot be verified, retain an incomplete record and withhold comparative claims.

### Train, integrate and freeze

- **LH04 · Accept the pool.** Label 1,000–3,000 decisions in two agent passes, neither seeing the other's labels, with coverage of all five categories. Amir reviews every disagreement, every proposed REVIEW and a random sample of at least 100 agreed decisions, stratified by action and category, with at least 100 Amir-reviewed decisions per action in total. If more than 10 sampled actions are wrong, fix the cause and repeat with a new sample. Include ambiguous and harmless scanner hits. Revalidate source separation, lengths, literal slices and token budgets. Sign off on the counts by category, action and unique document, corrections, exclusions, licenses and data digest.
- **L04 · Make runs reproducible.** Freeze one supervised recipe, including encoder mode, learning rates, batch size, accumulation, epochs and three distinct seeds. Use training and development evidence only. Launch each seed from the same verified English weights with a separate output directory. Reconcile exported rows against trainer counts, fail on skipped training items or nonzero calibration, and record code, lockfile, hardware, time, resource use and checkpoint digests.
- **L05 · Integrate batch inference.** Give each trained variant a distinct `laya-ft-s<seed>` identity in the follow-up configuration, worker, detection and archive. Keep core-only validation in `pipeline.py`, `batch.py` and `batch_archive.py` strict for existing jobs. Exercise the new path through `batch_worker.py` and the shared preview. Compare ordered scanner candidates, serialized payloads, tokens and limits with base on development inputs. Preserve action validation, timeout handling, empty scans and errors with no partial results.
- **L06 · Verify paired reporting.** Reuse `evaluate.py` and `report_statistics.py` with a separate pair-specific intersection. Test known-answer synthetic archives with mismatched hashes, duplicate or missing IDs, family mismatches, partial masking, unresolved reviews, invalid previews and empty denominators. Test that a missing prediction prevents the label join.
- **LH05 · Execute and seal.** Approve the recipe, seeds and analysis before training. Reload each trained checkpoint offline. Freeze all three inventories plus the code, policy, scanner, serializer, input fingerprint, baseline archive identity, runtime and analysis settings before test inference. Require H10 parity, including 1,200 code points, 4,096/192 token limits, eager MPS, 120-second load and 60-second attempt limits. Store artifacts as described in the [training workspace](../data/training/README.md).

### Evaluate and hand off

**LH06** verifies input identity and the accepted H11 base archive. Run the three frozen variants serially on input-only records, once per prompt. Confirm 600 unique attempts including failures in the new archive. Only after verification may the evaluation custodian join the restricted labels. Never expose gold to training, prediction or test fixtures. Preserve all original runs on retry.

**LH07** follows the [paired evaluation design](high-level-design.md#paired-follow-up-evaluation). Publish each seed's privacy and utility changes, counts, bounds, uncertainty, review burden, errors, scanner limitations and training effort. Compute the scanner-only limit on the 200 test prompts from the joined labels and report trained results next to it. Disclose that core outcomes were already known. Include unchanged and worse outcomes. Deliver a sanitized manifest, setup and replay instructions, results and limitations. A script run from a clean checkout checks hashes and reproduces a fixed fictional subset offline, including exact spans and score counts. State that the same operator ran it.

### Verification throughout

Follow [AGENTS.md](../AGENTS.md). For executable changes, run a focused failing behavioral test first, then the passing test and the full available suite with `uv run --locked pytest`. Exercise rules in a model-free environment. Record real offline M2 Max results separately from fake-runtime checks. Test stale previews, blocked exports, privacy-safe logs, tampered artifacts, interrupted runs and unchanged core archive compatibility. Keep model weights, local rows, interactive text and restricted labels out of Git and PRs.
