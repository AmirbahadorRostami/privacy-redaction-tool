# Building and evaluating the redactor
## Python implementation plan

**Goal**  Deliver a local redaction tool and a reproducible three-way comparison. Pursue the optional Laya fine-tuning experiment only if it passes the November 17 checkpoint.

**Architecture**  Three detector adapters share validation, redaction, preview and scoring. Rules and Laya share candidate discovery, while the generative detector searches the full prompt. An optional offline training job produces checkpoints for the existing Laya adapter.

**Tech stack**  Python on an Apple M2 Max with 32 GB unified memory, Streamlit, pytest, general English Laya and Qwen3-4B Q4_K_M GGUF via llama-cpp-python.

**Spec**  [Proposal](proposal.docx) and [high-level design](high-level-design.md). Use the [dataset research note](dataset-research.md) for source selection, reuse terms and conversion.

### Schedule and ownership

| Window | Deliverable and owner |
| --- | --- |
| Nov 9–10 | Runtime lead runs the local model and rules smoke checks. Evaluation lead pins and samples the public source, drafts the policy and reserves benchmark groups. |
| Nov 11–17 | Runtime lead connects all three detectors through validation and preview. Both reviewers annotate benchmark examples. If capacity permits, the training owner prepares the 100-decision audit and runs a small train/save/reload pilot. Record GO or NO-GO on November 17. |
| Nov 18–24 | Finish the UI, benchmark adjudication, metric checks and development pilot. On GO, curate the separate training pool and complete the three fixed-seed runs within the optional effort cap. Freeze the core protocol and any eligible stretch checkpoints by November 24. |
| Nov 25–Dec 1 | Evaluation lead runs the frozen held-out comparison and timing study. If the stretch was completed by the freeze, run its separate paired evaluation. Runtime lead checks completeness, failures and resource measurements. |
| Dec 2–9 | Team interprets errors, reproduces a subset, finishes the report and rehearses the demo. Confirm the submission deadline against the course instructions. |

The evaluation lead owns data policy, annotation and scoring. The runtime lead owns the adapters and interface. Both label independently and reproduce a sample run. If a third member is available, they can own the evaluation runner and optional training. Four development strata, 25 prompts each, give the team 100 examples for pilot work. Reserve all 200 test examples for the frozen experiment.

### Repository map

```text
src/redact/contracts.py        actions, spans, status, manifest records
src/redact/policy.py           versioned policy and entity definitions
src/redact/scanner.py          deterministic candidate discovery
src/redact/context.py          exact-source display context (probe helper exists)
src/redact/detectors/rules.py  standard-library-only context rules
src/redact/detectors/laya.py   candidate-by-candidate typed decisions
src/redact/detectors/qwen.py   full-prompt extraction and grounding
src/redact/render.py           overlap groups and stable placeholders
src/redact/pipeline.py         shared detector dispatch, validation and preview
src/redact/session.py          revision, review, edit and export states
src/redact/cli.py              smoke, validate-data, evaluate, report
src/redact/benchmark.py        source import, provenance and split checks
src/redact/evaluate.py         counts, bounds, intervals and timings
src/redact/training.py         optional training export, pilot and run manifests
app.py                        local interactive entry point
config/                       policy, patterns, schemas, frozen run settings
data/                         synthetic inputs, labels and family splits
data/training/                optional disjoint candidate decisions and audit
tests/                        contract, adapter, workflow and metric fixtures
runs/<run_id>/                manifests, predictions, metrics and plots
```

The map includes planned modules as well as implemented ones; the [backlog](project-backlog.md) is authoritative for delivery state. Standalone `smoke.py`/`smoke_probe.py` provide the current H04 model probes, not completed model adapters.

Use an arm64 Python 3.11 environment. Keep local model dependencies optional so the rules-only command can run with the standard library. Model assets belong in a separate local directory. Save an installation lockfile for the tested combination and record each artifact's upstream revision, license and SHA-256.

<!-- PAGEBREAK -->

### Milestone 1. Prove local feasibility

- [ ] Create a 20-prompt development smoke set spanning all five information types, a clean prompt, two dates in different roles, repeated text, part of a street address and a prompt containing instructions to ignore the policy. Mark these as development examples in the final 100.
- [ ] Download and pin the general English checkpoint `convaiinnovations/laya`. Load the exact local checkpoint and issue a typed choice. Inspect the real response before implementing the adapter. Test a clearly private span, a clearly safe span and an ambiguous one. Record model outputs separately from expected labels. [Laya model card](https://huggingface.co/convaiinnovations/laya)
- [ ] Download Qwen3-4B Q4_K_M GGUF. Install a compatible Metal build of llama-cpp-python. Load from the local file, use the checkpoint's chat template and test generation of an empty and a nonempty findings array with a JSON schema. Disable thinking for this short extraction task where supported and record the actual rendering. [Qwen checkpoint](https://huggingface.co/Qwen/Qwen3-4B-GGUF) and [Python runtime](https://llama-cpp-python.readthedocs.io/en/latest/)
- [ ] Restart with outbound networking blocked after setup. Check model loading, analysis and clear/reset. Record Python, macOS, runtime versions, backend, tokenizer, available memory and sample latency. A fallback from GPU to CPU must appear in the manifest.
- [ ] Verify that importing and running the rules adapter with both model directories hidden succeeds. Build a CLI smoke report with pass/fail, error code, expected shape and actual counts for each adapter.

**Done when** all three paths execute the smoke set or the team has identified a specific blocking failure and followed the HLD contingency. Technical feasibility means executable, inspectable output. Disappointing privacy performance is a study result.

**H04 handoff after PR #17 merge (November 18).** Real pinned Laya/Qwen probes and repeated network-denied processes are recorded in the [runtime verification](local-runtime-verification.md); [runtime/study handoff](runtime-study-handoff.md) consolidates decisions. Laya produced 25 typed choices with no truncation; its candidate-free prompt was skipped. Clarified Qwen instructions passed 18/20 responses with two retained occurrence errors. These observations do not complete the combined checklist above: final adapters/scanner coverage, universal token limits, template thinking control, clear/reset and H09 client/server checks remain outstanding. Preserve the actual outputs; poor valid decisions are study results. Do not infer optional-training GO from runtime feasibility.

### Milestone 2. Create the benchmark and policy

- [ ] Pin [Nemotron-PII](https://huggingface.co/datasets/nvidia/Nemotron-PII) as the first source. If its usable sample fails the pilot, check [Gretel PII Masking English v1](https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1) within the same schedule. In `benchmark.py`, record source revision, file hash, license, split, row ID, actual counts and transformation provenance. Validate source offsets against the literal text. Resolve repeated entity strings to specific occurrences. Use the dataset note's mapping and audit procedure.
- [ ] Group related source documents, templates, near-duplicates and planned paraphrases before allocating them. Reserve the optional training groups separately. Assemble 60 benchmark families with five variants per family. Allocate 15 families each to sensitive, harmless lookalike, mixed/ambiguous, and difficult formatting or embedded instructions. Within each stratum assign five families to development and ten to test with a recorded seed. This yields 100 development and 200 test prompts.
- [ ] Include all five entity types across multiple independent families in both splits. Vary names, punctuation, capitalization, word order and cue distance. Include public/private contrasts and duplicate strings that refer to different things. Keep family variants, source templates and near-duplicates together.
- [ ] Pair suitable public passages with realistic task instructions. Author fictional cases for underrepresented categories, difficult negatives and ambiguous contexts. Use example domains for newly authored email addresses. Recalculate offsets after changes. Store UTF-8 prompt text, prompt ID, family and source group IDs, stratum, split, task instruction and policy version. Treat details as private or public according to the scenario.
- [ ] Two annotators independently mark spans and actions, plus each task-essential safe fact and why it matters. Compare exact-span matches and action agreement on matched spans. Reconcile disagreements against the policy and retain the original labels, adjudicated labels and reasons.
- [ ] Validate exact span slices, required facts that avoid sensitive spans, unique IDs and separation by source group, family and near-duplicate across training, development and test. Keep test inputs and gold labels separate. Freeze data hashes and restrict test-label access during development and optional training.

**Done when** the validator returns 300 rows, 60 families, the requested split, five represented categories, no split overlaps, and zero unresolved annotation conflicts.

<!-- PAGEBREAK -->

### Milestone 3. Implement the three detectors

| Work item | Build and verification |
| --- | --- |
| Shared contract | Implement detect(text, policy, config) and a normalized result using HLD fields. Reject invalid categories, offsets, status codes and mismatched input revisions. Test with an emoji preceding the span and a quote appearing twice. |
| Scanner and rules | Propose email, phone, name, address and date candidates with bounded patterns and context cues. Version each rule. Produce REDACT, KEEP or REVIEW. Test personal contact vs public helpdesk, birthday vs deadline, street address with unit, and unrecognized formats. Save candidate coverage by category. |
| System 1 | Pass scanner candidates to Laya using one serializer for the original text, marked occurrence, policy and fixed action definitions. Reuse the serializer for training export. Load the pinned general English checkpoint for the baseline. Check that an unknown response, tokenizer overflow or model error blocks the whole result. Log candidate counts and error codes in synthetic runs. |
| Generative LLM | Give Qwen the full prompt and policy. Ask for exact quote, one-based occurrence, category and action. Validate the complete array and ground every quote. Test hallucinated text, out-of-range occurrence, JSON truncation, two identical dates with different roles, and a valid empty response. |
| Parsed review metadata | Retain the probe's code-derived per-finding context after complete validation; keep it separate from shared evidence spans and raw Qwen schema. Future A08/A10 consumers must preserve error/null boundaries, source revision, privacy and legacy parsed archives. Do not add sentence IDs, shared indexing, scanner candidates for Qwen or output repair. See the [context contract](finding-context.md). |
| Reproducibility | Save a manifest identifying installed code, checkpoint hashes, policy, scanner, prompt template, grammar, seed, token limits, hardware and timing settings. Repeating a fixture must preserve offsets. Record model decision variation if observed. |

**Example adapter output.** For “Born May 12. Due June 3.” a generative record with quote “May 12”, occurrence 1, category DOB and action REDACT must resolve to [5,11). A reported quote “May 13” fails validation. An empty array is structurally valid and will score as a missed birthday. The generative adapter must discover text from the original prompt even if the scanner would have missed it.

### Milestone 4. Implement shared redaction and user review

- [ ] Apply the HLD precedence rules to duplicate, overlapping and adjacent findings. Generate typed placeholders in original order, reuse exact repeats within a prompt and apply replacements from right to left. Keep a map of removed original positions for scoring.
- [ ] Expose the three detector names in Streamlit. Preserve the original input and render marked passages and the current proposed output. Add review controls and an exact-quote/occurrence field for a missed passage. Keep all overrides tied to the current input revision.
- [ ] Require an explicit copy/download action. A changed input, changed detector, error, unresolved review item or stale result blocks export. Clear removes session data. Include a no-matches message and keyboard-accessible labels.
- [ ] Bind to loopback, disable telemetry, turn off automatic online model fetching and keep raw text out of ordinary logs. Run an offline demonstration using a sentinel. Inspect client and server outbound requests and logs, including on an error path.

**Acceptance sequence.** Analyze a prompt, flag a date for review, try to export, resolve the item, then change the original. The first export attempt must be blocked, the resolved preview must be exportable and the edited input must invalidate that preview. Switch to the rules mode after hiding the model files. A correct rules result confirms the non-AI baseline is independent.

### November 17 checkpoint and optional training

**Before the decision.** The evaluation lead arranges an independent review of 100 proposed training decisions spanning REDACT, KEEP and REVIEW, with coverage of the five information categories. The reviewer assigns actions before seeing the proposed labels. Record initial labels, reviewer labels, agreement before correction, corrected spans and actions, class coverage and elapsed review effort. Prepare the sample using source groups excluded from both benchmark splits. The training owner uses a small portion of the training pool to test optimization, checkpoint saving, offline reload and valid typed decisions. Record backend, peak memory, elapsed time and skipped items. Cap the compatibility pilot at six person-hours as proposed in the dataset note.

| Decision evidence | GO condition |
| --- | --- |
| Core preview | All three detectors reach the shared validation and preview path on development examples. |
| Data audit | At least 90 of the 100 proposed action labels agree with independent review before corrections. All detected label and span errors are corrected. |
| Local training pilot | A local run saves a checkpoint, reloads it into the Laya adapter and returns valid actions. The measured device, time and memory support the planned runs. |
| Capacity | Remaining pre-freeze work fits at most 30 additional person-hours by November 24 and leaves the core schedule viable. Estimate curation, run supervision, development checks and documentation from the pilot. |

Record the evidence, decision and owner in the experiment manifest. If any condition fails, record NO-GO and continue with Milestones 5–7 for the core comparison. An accuracy improvement is a study outcome and is unnecessary for GO.

**On GO, before November 24**

- [ ] Export 1,000–3,000 curated candidate decisions to the optional training workspace. Aim for at least 100 reviewed examples per action as proposed in the dataset note, and verify split disjointness again. Make `training.py` consume the adapter's marked-occurrence serializer and produce labeled JSONL with `state`, `questions` and separate `expected` targets. Check that model input excludes source tags and gold labels. Test a repeated literal with two different actions, and reject a source group that appears in another split. [Laya fine-tuning guide](https://nandhakishorm.github.io/laya/finetune/)
- [ ] Verify the pinned trainer's data and device behavior using its input checks and the small local pilot. Use one supervised recipe, starting with `TrainConfig(loss="soft-ce", calib_frac=0.0, seed=seed)`. Verify that the report records zero calibration items. Freeze the recipe and three seed values using development evidence. The adapter uses the explicit action for review and export. [Laya training API](https://nandhakishorm.github.io/laya/reference/train/)
- [ ] Train each seed from the same base revision and curated data. Write the seed, recipe, asset hashes, backend, training records and status to separate run directories. Reload each output in the existing Laya adapter and run a development smoke test. Verify that the baseline and trained variants use the same candidate list, tokenizer, serializer, policy, input limits and preview code.
- [ ] Register eligible checkpoints as `laya-ft-s<seed>` in `config/stretch-frozen.yaml`, separate from the three core configurations in `config/frozen.yaml`. Freeze all three checkpoints before any held-out evaluation. If the extension misses the freeze, archive it as incomplete and exclude it from comparative claims. Protect the core run from any optional task that exceeds the cap or threatens delivery.

<!-- PAGEBREAK -->

### Milestone 5. Verify metrics before opening the test labels

Give the evaluator synthetic fixtures with known answers before any large run. In the following single-prompt fixture, the gold-sensitive birthday is [5,11) and the only required safe detail is the due date [17,23). Input text is “Born May 12. Due June 3.”

| Automated outcome | Expected score |
| --- | --- |
| Mask [5,11) only | Residual exposure 0/1; required-detail damage 0/1. |
| Mask [5,8) and [17,23) | Residual exposure 1/1 from partial masking; required-detail damage 1/1. |
| Leave both visible, mark birthday REVIEW | Preview exposure 1/1; damage 0/1. Export is blocked; count a review request. |
| Fail to ground the model response | Count one ERROR and zero valid previews. For full-test bounds this prompt contributes between 0 and 1 to each error numerator. |
| A separate clean prompt has no sensitive gold span | Display N/A for its sensitive-span rate. Retain the case for false positives, facts, timing and coverage. |

- [ ] Compute raw counts at prompt level, including detector identity, data split, stratum, family and type. Use the union of removed original character positions, never substring searches in masked output. Retain the complete-case intersection across methods for paired comparisons.
- [ ] Implement the HLD primary rates, full-test bounds, secondary workflow rates and per-category tables. Include error and review counts on every detector summary. Ensure a method that blocks all prompts has zero automatic export coverage.
- [ ] Add a blinded manual rubric for 30 test prompts, selected before inspecting outputs (8, 8, 7 and 7 across the four strata). Hide detector name, randomize output order, retain missing outputs as missing, and save both ratings. Prespecify equivalent source-context presentation for all methods, or omit context consistently; derived context is not a model rationale. Report agreement before adjudication.
- [ ] Run an end-to-end development pilot. Inspect scanner misses, wrong actions, grounding failures, conflicting spans and over-redacted safe details. Revise the policy and adapters using development data only. Keep a versioned change log. Freeze the policy, labels, scanner, model versions, settings and evaluation protocol by November 24. Verify that every eligible trained checkpoint matches the frozen baseline's scanner and policy.

### Milestone 6. Execute the comparison

The following are planned CLI entry points to implement. A teammate should be able to run them from the locked environment with locally installed assets.

```text
python -m redact.cli smoke --config config/pilot.yaml
python -m redact.cli validate-data --dataset data/
python -m redact.cli evaluate --split test --config config/frozen.json --inputs data/local/test-inputs.jsonl --run-dir runs/core-quality
python -m redact.cli timing --split test --config config/frozen.json --inputs data/local/test-inputs.jsonl --subset data/local/timing-subset.json --run-dir runs/core-timing
python -m redact.cli archive --run-dir runs/core-quality
python -m redact.cli report --run runs/<run_id>
uv run --locked --offline --no-sync python -m redact.cli ui
```

- [ ] Run the frozen core quality evaluation serially for `rules`, `laya-base` and `qwen`. Check for exactly 600 unique attempted configuration/prompt records, explicit failures, and the expected dataset and model hashes.
- [ ] If the stretch is eligible, run `python -m redact.cli evaluate --split test --config config/stretch-frozen.yaml` as a separate batch on the same 200 prompts. Expect 600 additional attempted records across the three trained seeds.
- [ ] Archive core and eligible stretch predictions before joining test labels.
- [ ] Run timings on 60 prespecified prompts (15 per stratum), three repetitions, three detectors: 540 warm attempts. Rotate order, record initial load separately and include the entire detector pipeline. Prespecify display-context inclusion/exclusion consistently across methods, as required by the HLD; current smoke timing does not isolate its overhead. Report timeouts with a separate count and declared timeout limit.
- [ ] Compute pairwise rate differences with family-clustered bootstrap intervals, as defined in the HLD. Plot privacy exposure against required-detail damage, labeling the number of valid previews and automatically exportable prompts. Attach the CSV underlying each chart.
- [ ] For a completed stretch run, pair each seed with archived base Laya predictions, verify matching frozen inputs and pipeline settings, and report the paired rates, coverage, failure bounds and family-level intervals for every seed. Keep seed replicates separate from the core record count and from the number of independent test prompts.

<!-- PAGEBREAK -->

### Milestone 7. Interpret, reproduce and present

**Report the actual comparison.** Describe the policy, benchmark composition, hardware and each detector's inputs. Give counts as well as percentages. Lead with residual exposure and required-detail damage. Follow with valid-preview coverage, review requests, errors, prompt-level leakage and median/p95 warm latency. Compare the configurations as systems. Use the scanner coverage and conditional action tables to explain which component caused a miss.

**Report the H04 interface and feasibility findings.** Use the [runtime/study handoff](runtime-study-handoff.md) to distinguish runtime execution, JSON/grounding validity and policy quality. Describe context as code-derived review metadata; retain the two known development occurrence failures and the prompt-guidance change. Preserve attempted denominators and frozen configuration identities, and do not present smoke counts as held-out accuracy.

**Report the stretch outcome.** Include the checkpoint decision and any no-go or incomplete status. For a completed extension, report the training effort, source and recipe manifest, checkpoint hashes and before/after results for each seed. Include unchanged results and regressions. Describe conclusions in terms of the tested adaptation and its data, hardware and benchmark.

**Select diagnostic examples.** Choose a privacy miss, a partially masked identifier, a public detail unnecessarily removed, a review request and at least one example where the three detectors differ, if observed. Trace each from the original gold span through the adapter to the final preview. Show examples where the simpler rules perform well alongside model successes. Label task-utility ratings as human judgments on the selected subset.

**Reproduce.** A second teammate installs from the lockfile, checks artifact hashes and runs a fixed synthetic subset offline. Compare metric counts and exact span coordinates. Investigate differences and record backend, package or numerical variation. Never overwrite the archived primary run. If a material evaluator bug is found, preserve the original, document it and rerun all three conditions under a new run ID.

**Hand in.** Deliver the local prototype, README, license/asset manifest, benchmark and annotation guide, experiment configuration, predictions and aggregate tables, report and demonstration. Include the limits of short English synthetic inputs, one machine, explicitly labeled categories, domain transfer and the small blinded sample. Store model download instructions in the README to keep the submission size manageable.

### Technical questions that require project evidence

| Decision date | Question, method and disposition |
| --- | --- |
| Nov 10 | Which Laya backend works offline on this exact software stack? Run the development smoke set on MPS and, if necessary, CPU. Pin the functioning backend and include its measured cost. |
| Nov 17 | Can every benchmark prompt fit the Laya and Qwen token budgets? Audit both serialized forms on inputs only. Establish a common input envelope before freezing. Log oversize operational inputs as errors. |
| Nov 17 | Can the training sample meet the label audit, and can the Mac complete the planned runs? Use the independent audit and measured train/save/reload pilot. Record GO or NO-GO under the four conditions above. |
| Nov 24 | What generation cap and timeout avoid cutting off valid short lists? Inspect development token counts and warm timings. Set cap and timeout with documented headroom. Count later truncations and timeouts in the final results. |
| Dec 1 | Do the primary conclusions change when invalid outputs are included via bounds? Publish complete-case differences, coverage and bounds. If rankings are unstable, report the uncertainty explicitly. |

**Contingencies.** If a detector returns poor but valid decisions, retain the outcome. If the runtime cannot execute locally, change to an identified locally licensed model of the same class during development only, record why, and rerun the pilot. Stop optional fine-tuning or visual polish when feasibility or annotation capacity threatens the core schedule. Any change to dataset size or the three-arm scope requires a revised protocol before testing and a stated limitation in the report.

**Implementation references.** [Laya Python source and examples](https://github.com/NandhaKishorM/laya), [Qwen GGUF model card](https://huggingface.co/Qwen/Qwen3-4B-GGUF), [llama-cpp-python documentation](https://llama-cpp-python.readthedocs.io/en/latest/), [Hugging Face offline settings](https://huggingface.co/docs/huggingface_hub/en/package_reference/environment_variables), and [Streamlit configuration](https://docs.streamlit.io/develop/api-reference/configuration/config.toml).
