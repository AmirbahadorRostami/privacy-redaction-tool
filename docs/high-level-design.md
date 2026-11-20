# Three detectors, one local redactor
## High-level design

**Audience**  Implementers and technical reviewers. **Deployment target**  Single-user Python application on an Apple M2 Max with 32 GB unified memory.

This design implements the [proposal](proposal.docx). The [implementation plan](implementation-plan.md) orders the work. The [dataset research note](dataset-research.md) records source selection and conversion guidance.

### System boundary and data flow

The unit under comparison is a complete detector. It accepts the original text and a versioned privacy policy. Candidate discovery belongs inside each adapter. The UI, evidence validation, replacement logic and evaluation harness are shared. This allows different discovery strategies while making their output comparable.

```text
Interactive user --> Local UI ---------+
                                      |
Synthetic inputs --> Batch runner -----+--> select one detector
                                               |
                 +-----------------------------+-------------------+
                 |                             |                   |
            Rules only                     System 1           Generative LLM
         scanner + rule table        scanner + base Laya    Qwen reads prompt
                 |                             |                   |
                 +-----------------------------+-------------------+
                                               |
                                   validate evidence and spans
                                               |
                                   resolve overlaps and redact
                                         /             \
                             preview + review       benchmark records
                                   |                       |
                             user export            join gold labels
```

**Trust boundary.** The local browser connects to a Python process bound to loopback. Model files and software may be downloaded during setup. Runtime reads installed files. A separate evaluator reads labels only after predictions have been produced. The interactive path never receives benchmark labels. The user alone initiates export.

**Storage and lifecycle.** Install immutable model assets in a configured local directory. Load only the selected model and permit one active inference request. Keep input, findings and placeholder mappings in session memory. A synthetic batch may persist per-prompt predictions in its run directory. Tag each record with a run ID and detector configuration ID. Write a new manifest to a temporary file, complete and validate the run, then rename it into place. Mark interrupted runs incomplete. Reject duplicate configuration/prompt records when resuming. Keep optional training data, checkpoints and predictions in a separate research workspace.

**Operating envelope.** Proposed limit of 1,200 input characters and one user. Reject inputs beyond configured token limits with an explicit error before inference. Record the resource limit that was hit. Keep a visible busy state and permit cancellation by discarding the pending result. No throughput target is assumed before measurement.

<!-- PAGEBREAK -->

### Contracts and state transitions

```python
detect(text, policy, config) -> Detection
validate(text, detection) -> ValidatedDetection
preview(text, validated, overrides) -> Preview
score(gold_example, automatic_preview) -> Counts
```

| Record | Fields and invariants |
| --- | --- |
| Detection | Detector ID, configuration ID and revision, input revision, COMPLETE or ERROR, findings, optional error code, timing. A whole-prompt error blocks export. |
| Finding | Original-text start and exclusive end, one of five categories, REDACT/KEEP/REVIEW, origin, optional score. Require integer bounds and a nonempty span. Internal offsets are Python Unicode code points. |
| Preview | Rendered text, union of removed original positions, unresolved IDs, status and input revision. Export requires READY and an exact revision match. |
| Benchmark input | Prompt ID, family ID, source group ID, stratum, split and original text. Keep provenance and annotations outside the payload passed to detector adapters. |
| Gold example | Prompt ID, exact reference spans, policy actions, required safe spans and reasons. Keep original and adjudicated annotations, policy version and provenance in the dataset bundle. Evaluator owns all gold fields. |

**Example.** In “Born May 12. Due June 3.” the birthday occupies [5,11) and the due date [17,23). Hiding [5,11) produces “Born [DOB_1]. Due June 3.” Compute leakage and fact loss against original coordinates even though the placeholder changes the output length. Test the same case after prepending an emoji and again with the same date in both roles.

**States.** Editing input creates a new revision in IDLE. Analyze moves to RUNNING. A successful result with unresolved spans enters REVIEW_REQUIRED. A successful result with all actions resolved enters READY. Missing assets, invalid evidence, timeout or context overflow enters ERROR and clears export. A manual override re-renders from the original source, retaining provenance. Clear returns to IDLE. Drop late results whose revision differs from the active request.

**Validation.** Accept only known categories and actions. Validate all findings before modifying any text. Identical findings can be deduplicated. Merge overlapping REDACT findings into a union. If actions conflict, group the overlapping findings for REVIEW, display the original text and require an explicit resolution. Adjacent independent spans stay separate. Report ambiguous categories with a generic ENTITY placeholder when masking the union.

**Replacement.** Assign placeholders in original left-to-right order, then apply edits right-to-left. Within one prompt, the same category and exact value receive the same index. Skip placeholder strings already present in the input to avoid collisions. Untouched substrings retain their exact characters. Discard mappings at session end.

<!-- PAGEBREAK -->

### Detector implementations and tradeoffs

**Rules only.** Use a deterministic scanner written with Python regular expressions, bounded context windows and a versioned lexicon. Email and phone patterns propose formatted values. Date forms include month names and numeric dates. Address candidates use street-number/suffix patterns and unit extensions. Name candidates use explicit introduction cues and bounded capitalized sequences. Track the rule ID for each proposal. Resolve context within the containing sentence using cues such as “my birthday,” “deadline,” “my address” and “public office.” Conflicting or weak cues yield REVIEW. Deterministic behavior and inspectable misses are central to this baseline. Keep model imports out of its execution path.

**System 1 decision model.** Reuse that scanner to propose locations. Construct a typed choice question about one marked occurrence in context. Supply the original text, mark the candidate using its offsets and provide the policy and action definitions for REDACT, KEEP and REVIEW. Apply the same serialization for inference and optional training. Reject inputs outside the frozen token envelope before inference. Validate the returned choice and use it directly. A sensitive span the scanner misses counts as one exposed span in the end-to-end result. Store candidate coverage and conditional decision errors as separate diagnostics. Confidence may be recorded for synthetic runs. Export depends on the validated actions and review state.

The proposed baseline and starting weights for optional training are the general English checkpoint `convaiinnovations/laya`. Pin its revision and load it explicitly from local files to keep the chosen configuration reproducible. Measure the fully serialized token budget and local runtime in the pilot. [Laya implementation](https://github.com/NandhaKishorM/laya) and [English checkpoint](https://huggingface.co/convaiinnovations/laya).

**Generative LLM.** Use Qwen3-4B Q4_K_M GGUF in llama-cpp-python. Present the privacy policy as instructions and the original prompt as quoted input data. Request a short JSON object containing an array of findings. Each finding has an exact quote, its one-based occurrence among exact matches, a category, and REDACT or REVIEW. Omitted text is implicitly kept. The model does its own discovery. The application performs all replacements. Keep greedy decoding, prompt revision and output limits in the manifest. [Qwen model card](https://huggingface.co/Qwen/Qwen3-4B-GGUF) and [JSON Schema mode in llama-cpp-python](https://llama-cpp-python.readthedocs.io/en/latest/).

**Grounding generated evidence.** Enumerate literal matches left-to-right in the original text using a consistent start-position convention, including overlapping occurrences. Resolve the requested occurrence to an exact offset. Reject unknown fields, empty quotes, out-of-range occurrences, hallucinated quotes and truncated output as ERROR. A structurally valid but semantically wrong occurrence is a measurable detector error. The empty findings list is valid and still scored for missed identifiers. Schema validation enforces shape. Gold labels determine correctness.

**Derived review context.** The H04 development probe adds [code-derived sentence context](finding-context.md) to copied parsed Qwen findings only after every raw quote/occurrence/category/action passes validation. It is source display metadata, not a model explanation, detector input, gold label or redaction span. Model-supplied context is rejected; failed responses have no partial parsed findings. Shared Finding/Detection records, rules/Laya discovery and replacement coordinates are unchanged. Future adapter/UI consumers must carry display metadata separately, tie it to the input revision and support retained parsed archives without it. Sentence-boundary heuristics never determine what is removed. The shared smoke command also displays derived Qwen context alongside the validated preview. Streamlit integration is tracked separately.

**H04 scope decision.** Retain exact-quote/occurrence grounding and independent Qwen discovery. Sentence IDs, shared indexing, scanner-assisted Qwen candidates and automatic occurrence repair are out of scope. The [runtime/study handoff](runtime-study-handoff.md) records development findings and limitations; runtime feasibility does not establish adapter correctness, benchmark accuracy or H09 acceptance.

<!-- PAGEBREAK -->

### Dataset ingestion and split integrity

Use Nemotron-PII first and Gretel PII Masking English v1 as a fallback. Pair suitable synthetic passages with a realistic prompt task and add original cases to cover policy exceptions, harmless lookalikes and ambiguities. Record the dataset revision, file hash, license, upstream split and row ID, source group and transformation for each adapted passage. Measure the actual file counts during ingestion. Record offsets against the final prompt, including any task prefix. [Nemotron-PII dataset card](https://huggingface.co/datasets/nvidia/Nemotron-PII) and [Gretel dataset card](https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1).

1. Group related source documents, shared templates and near-duplicates before generating variants or training decisions. Reserve development and test families first. Keep every derived row and paraphrase in its group's assigned partition. Validate exact and near-duplicate separation across partitions, including when using a fallback source.
2. Check imported spans against their original text and verify the intended occurrence before mapping to a project category. When the source supplies entity strings, resolve repetitions explicitly. Keep source annotations and project actions in separate fields. Source types help find passages. Two independent reviewers apply the project policy to the 300 benchmark prompts, add task-relevant safe spans with reasons, and adjudicate conflicts.
3. Store development and test inputs apart from their gold labels. Give adapters prompt text and the frozen policy. Give the scorer labels after prediction records are archived. Keep optional training records in separate groups and exclude them from both benchmark partitions.

### Optional privacy fine-tuning

**Isolation.** Run training as an offline research job. Use the same Laya adapter, tokenizer and marked-occurrence serialization for base and trained inference. The core evaluator runs the three configurations `rules`, `laya-base` and `qwen`. Store each trained seed as `laya-ft-s<seed>` with its checkpoint hash in a separate experiment manifest. Interactive selection uses the three core choices. Optional checkpoints load through the existing System 1 adapter for evaluation.

**Training contract.** Target 1,000–3,000 curated decisions. Each decision has a training ID, source group ID, prompt, exact candidate span and expected action. Export the inference serializer's state, the fixed three-option choice question and the separate target action. Strip source entity tags, annotator notes and gold actions from the model input. Include realistic scanner false positives and contextually unclear cases. REVIEW is an explicit policy label. Disable the trainer's automatic candidate-level calibration split and verify the setting during the pilot. Use the explicit choice for actions and export.

**Feasibility and freeze.** The November 17 decision requires three core detectors working through validation and preview, independent confirmation of at least 90 of 100 proposed training labels covering all three actions, correction of detected errors, a locally trained checkpoint that saves, reloads and returns valid actions, and no more than 30 additional person-hours of pre-freeze work. Record device, elapsed time and peak memory from the pilot. Record NO-GO if any condition fails. Once approved, use one supervised recipe and three prespecified seeds. Record dataset and base hashes, scanner, policy, input serializer, package versions, device, parameters, checkpoints, skipped items and per-run outcome. Freeze eligible checkpoints by November 24. An extension unfinished at the freeze is documented as incomplete and excluded from comparative claims. See the [training interface](https://nandhakishorm.github.io/laya/finetune/) and [dataset research note](dataset-research.md).

### Evaluation architecture and metrics

Use 60 families of five examples, with 20 families for development and 40 for testing. The primary comparison uses the same 200 held-out prompts and policy for all three core configurations. Run each once for quality, yielding 600 attempted records including errors. Match records by prompt ID before comparing. All automated scores use pre-override previews, including previews with unresolved review items visible. Publish counts of errors and blocked results separately.

| Measure | Numerator / denominator |
| --- | --- |
| Residual sensitive spans | Gold REDACT spans with at least one original position outside the removed union / all gold REDACT spans. A partial match still counts as exposure. |
| Damage to required details | Gold task-relevant safe spans intersecting any removal / all gold task-relevant safe spans. An intact date with its task context destroyed can still fail the separate human check. |
| Prompt leakage | Sensitive prompts with at least one residual span / all sensitive prompts in the scoring set. Report this again for automatically exportable sensitive prompts. |
| Safe-only false positives | Safe-only prompts with any character removed / all safe-only prompts. Report counts by rules, System 1 and LLM. |
| Workflow measures | Valid preview, READY, REVIEW_REQUIRED and ERROR counts / all attempted prompts. Show human corrections only in a separate demonstration. |

**Failure accounting.** Compare primary rates on the common subset with valid previews for all three detectors. Publish its size and exclusions. Also report each detector's own valid-preview rates and full-test lower/upper bounds for each primary rate. For an error prompt, assign none or all of its relevant gold spans to the numerator for the two bounds, preserving full-test denominators. This prevents a detector that fails on hard cases from appearing unconditionally superior. If a denominator is zero, display N/A.

**Analysis unit.** Pool span counts to compute the rates, then subtract paired detector rates in percentage points. Resample whole test families with replacement 2,000 times, retaining membership across methods. Report percentile 95% intervals and the number of evaluable draws. Describe type-specific small samples as exploratory. Treat the two objectives separately. A tradeoff is an acceptable result.

**Context and presentation.** Automated metrics ignore derived display context and continue using original evidence/actions/removal unions. For comparative human assessment, either omit context for all detectors or derive and present it equivalently for all; record that choice before inspecting held-out outputs. Source context is not a model rationale and must not reveal detector identity through method-specific formatting.

**Utility cross-check.** Blind two reviewers to the method for 30 prespecified stratified prompts, with one rendering per valid output. Score the requested task as lost, partly retained or retained using its original instruction. Keep judgments and disagreements before adjudication. Treat these scores as evidence about readability and task intent.

**Timing.** Choose 60 stratified test prompts before inspecting outcomes. Warm each detector, then collect three timed repetitions. Rotate method order in blocks; run serially, with the same power settings and idle background workload. Include scanning, inference, validation and replacement. Prespecify whether display-context derivation is included; apply equivalent derivation to all methods if included, or exclude that display work consistently. Record load time separately, plus median/p95 warm wall time, failures and observed process memory. Never pool repeated timings into the quality sample size.

**Optional paired evaluation.** For a completed extension, run each of the three frozen trained checkpoints on the same 200 held-out inputs, for 600 additional attempted records in a separate run. Archive predictions for both experiments before joining test labels. Pair each seed with the archived base Laya predictions. Hold the scanner, policy, serialization, input limits, action handling, inference settings and preview pipeline fixed. Compute the primary rate differences on the valid-preview intersection for that pair, report its size, and include failure bounds and review/export coverage. Use the same family bootstrap for each pair. Report all three seeds, including unchanged or worse results. Keep seeds separate from independent prompt observations. Interpret the differences as effects of adaptation for this configuration under the study conditions.

<!-- PAGEBREAK -->

### Privacy, failure recovery and pilot decisions

**Threat model.** Address unintended disclosure of explicit identifiers to the future recipient of a copied prompt. The prototype handles mistaken KEEP decisions, partial masking, review bypass and accidental logging. A compromised operating system, re-identification from combinations of safe clues, browser extensions reading the screen, and a user intentionally exporting sensitive data exceed its protection boundary. Synthetic-only testing limits what we can infer about production reliability.

**Implementation controls.** Bind Streamlit to 127.0.0.1 and set browser.gatherUsageStats to false. Disable persistent caching of interactive text. Keep logs free of original quotes, model responses and stack traces containing user data. Package configuration locally. Set HF_HUB_OFFLINE=1 during inference and load model files from pinned local locations. Test a warm restart with outbound access blocked and inspect logs and network requests using a fictional sentinel. These checks substantiate only the exact configuration tested. [Streamlit configuration](https://docs.streamlit.io/develop/api-reference/configuration/config.toml) and [Hugging Face offline settings](https://huggingface.co/docs/huggingface_hub/en/package_reference/environment_variables).

**Failure recovery.** Inference errors preserve the source for user correction and clear exportable output. If a model is unavailable, the UI can offer an explicit switch to rules. Record each benchmark attempt under the detector actually invoked. A failed run may be retried for diagnostics after archiving the original record. Never silently substitute a detector or present a retry as the original result.

| Open technical question | Evidence, owner and decision rule |
| --- | --- |
| Can the pinned English Laya checkpoint complete typed choices offline on this Mac? | Runtime owner tests 20 development prompts by Nov 10 and verifies local files and repeated valid choices. Try CPU if acceleration fails. Preserve poor but valid predictions as data. |
| Which lengths fit without truncation? | Runtime owner measures serialized policy, text, options and output allowance for both tokenizers before Nov 17. Set and record the common envelope on development data. Return an explicit overflow error if exceeded. |
| Does Qwen's pinned template honor constrained JSON and return exact occurrences? | Adapter owner tests repeated dates, emoji, quotes, empty findings and instruction-like input on the development set. Inspect decoded output and finish reason. Freeze the working template, output cap and schema by Nov 24. |
| Is the scanner the limiting factor for names and addresses? | Evaluation owner measures full-span candidate coverage by type on development examples. Revise bounded rules once, record the change, then freeze the scanner used by both affected detectors. |
| How much time or memory does the laptop require? | Runtime owner measures first load, warm latency and memory under the actual pinned versions before scheduling the held-out run. Time estimates and network behavior are accepted only after local verification. |
| Can public data supply valid examples for all three training actions within the cap? | Evaluation owner times the independent 100-decision audit, checks category and action coverage, and extrapolates remaining effort. Use the November 17 gate. |
| Can the local training backend complete three reproducible runs? | Training owner verifies a small train/save/reload cycle and records memory, device, usable outputs and time. Confirm the estimator and pinned trainer behavior before committing to the stretch. |

**Decision if blocked.** If a model remains technically unusable after a documented compatibility attempt, identify another locally licensed checkpoint of the same detector class before opening test labels. Record the rationale and rerun the development pilot. If the team cannot run all three, report incomplete scope to the instructor. A failed or omitted arm cannot support a three-way claim.
