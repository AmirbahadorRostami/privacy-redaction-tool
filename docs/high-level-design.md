# Local redaction with rules, Laya and Qwen
## High-level design

**Audience**  Implementers and technical reviewers. **Deployment target**  Single-user Python application on an Apple M2 Max with 32 GB unified memory.

This design implements the [proposal](proposal.docx). The [implementation plan](implementation-plan.md) orders the work. The [dataset research note](dataset-research.md) records source selection and conversion guidance.

The [core study](experiment-freeze.md) compared three configurations. The [active backlog](project-backlog.md) adds a [privacy-specific Laya experiment](#privacy-specific-laya) using the same System 1 adapter. The trained weights are planned. The three existing interactive choices stay available as shipped.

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
         scanner + rule table        scanner + Laya         Qwen reads prompt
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

**Storage and lifecycle.** Install immutable model assets in a configured local directory. Load only the selected model and permit one active inference request. Keep input, findings and placeholder mappings in session memory. A synthetic batch may persist per-prompt predictions in its run directory. Tag each record with a run ID and detector configuration ID. Write a new manifest to a temporary file, complete and validate the run, then rename it into place. Mark interrupted runs incomplete. Reject duplicate configuration/prompt records when resuming. Keep training data, checkpoints and predictions in a separate research workspace.

**Operating envelope.** Core limit of 1,200 Unicode code points and one user. Reject inputs beyond configured token limits with an explicit error before inference. Record the resource limit that was hit. Keep a visible busy state and permit cancellation by discarding the pending result. No throughput target is assumed before measurement.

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

**System 1 decision model.** Reuse that scanner to propose locations. Construct a typed choice question about one marked occurrence in context. Supply the original text, mark the candidate using its offsets and provide the policy and action definitions for REDACT, KEEP and REVIEW. Apply the same serialization for inference and training. Reject inputs outside the frozen token envelope before inference. Validate the returned choice and use it directly. A sensitive span the scanner misses counts as one exposed span in the end-to-end result. Store candidate coverage and conditional decision errors as separate diagnostics. Confidence may be recorded for synthetic runs. Export depends on the validated actions and review state.

Use the [base adapter](base-laya-adapter.md) and [H10 pins](experiment-freeze.md#detectors-and-operating-settings) for both the control and the starting weights. The English checkpoint is `convaiinnovations/laya` at `e333cb7c823cd1787276228260f56d02fbf5180b`. Keep its seven-file inventory immutable.

**Generative LLM.** Use Qwen3-4B Q4_K_M GGUF in llama-cpp-python. Present the privacy policy as instructions and the original prompt as quoted input data. Request a short JSON object containing an array of findings. Each finding has an exact quote, its one-based occurrence among exact matches, a category, and REDACT or REVIEW. Omitted text is implicitly kept. The model does its own discovery. The application performs all replacements. Keep greedy decoding, prompt revision and output limits in the manifest. [Qwen model card](https://huggingface.co/Qwen/Qwen3-4B-GGUF) and [JSON Schema mode in llama-cpp-python](https://llama-cpp-python.readthedocs.io/en/latest/).

**Grounding generated evidence.** Enumerate literal matches left-to-right in the original text using a consistent start-position convention, including overlapping occurrences. Resolve the requested occurrence to an exact offset. Reject unknown fields, empty quotes, out-of-range occurrences, hallucinated quotes and truncated output as ERROR. A structurally valid but semantically wrong occurrence is a measurable detector error. The empty findings list is valid and still scored for missed identifiers. Schema validation enforces shape. Gold labels determine correctness.

**Derived review context.** The H04 development probe adds [code-derived sentence context](finding-context.md) to copied parsed Qwen findings only after every raw quote/occurrence/category/action passes validation. It is source display metadata, not a model explanation, detector input, gold label or redaction span. Model-supplied context is rejected; failed responses have no partial parsed findings. Shared Finding/Detection records, rules/Laya discovery and replacement coordinates are unchanged. Future adapter/UI consumers must carry display metadata separately, tie it to the input revision and support retained parsed archives without it. Sentence-boundary heuristics never determine what is removed. The shared smoke command also displays derived Qwen context alongside the validated preview. Streamlit integration is tracked separately.

**H04 scope decision.** Retain exact-quote/occurrence grounding and independent Qwen discovery. Sentence IDs, shared indexing, scanner-assisted Qwen candidates and automatic occurrence repair are out of scope. The [runtime/study handoff](runtime-study-handoff.md) records development findings and limitations; runtime feasibility does not establish adapter correctness, benchmark accuracy or H09 acceptance.

<!-- PAGEBREAK -->

### Dataset ingestion and split integrity

Use Nemotron-PII first and Gretel PII Masking English v1 as a fallback. Pair suitable synthetic passages with a realistic prompt task and add original cases to cover policy exceptions, harmless lookalikes and ambiguities. Record the dataset revision, file hash, license, upstream split and row ID, source group and transformation for each adapted passage. Measure the actual file counts during ingestion. Record offsets against the final prompt, including any task prefix. [Nemotron-PII dataset card](https://huggingface.co/datasets/nvidia/Nemotron-PII) and [Gretel dataset card](https://huggingface.co/datasets/gretelai/gretel-pii-masking-en-v1).

1. Group related source documents, shared templates and near-duplicates before generating variants or training decisions. Reserve development and test families first. Keep every derived row and paraphrase in its group's assigned partition. Validate exact and near-duplicate separation across partitions, including when using a fallback source.
2. Check imported spans against their original text and verify the intended occurrence before mapping to a project category. When the source supplies entity strings, resolve repetitions explicitly. Keep source annotations and project actions in separate fields. Source types help find passages. Two independent reviewers apply the project policy to the 300 benchmark prompts, add task-relevant safe spans with reasons, and adjudicate conflicts.
3. Store development and test inputs apart from their gold labels. Give adapters prompt text and the frozen policy. Give the scorer labels after prediction records are archived. Keep training records in separate groups and exclude them from both benchmark partitions.

### Privacy-specific Laya

**Question.** How much does supervised training change the actions on the same scanner candidates? The [core results](study-error-analysis.md) motivate measuring both exposure and damage. Weights can change the decision for a detected name. They cannot recover a name the scanner never proposed. Report discovery coverage and conditional action errors separately from end-to-end results.

**Scope.** The [November NO-GO](stretch-decision-manifest.json) closed the stretch goal for the original study. A new [feasibility decision](implementation-plan.md#feasibility-decision) governs the follow-up. Train locally in a separate research workspace. Load trained variants only for development checks and batch comparison. Keep the Streamlit selector, core configuration allowlist, frozen archives and rules-only installation unchanged. Any interactive rollout requires a separate decision.

| Boundary | Contract |
| --- | --- |
| Source → candidates | Use reviewed fictional passages from disjoint groups. Exclude both benchmark splits, related documents, template variants and near-duplicates before generating decisions. Keep IDs, attribution, source offsets, transformations, audit history and exclusion reasons in the data manifest. Never mine interactive text, test outputs or evaluation labels for training. |
| Candidate → example | One actual scanner occurrence per decision. Check the category and exact original Python Unicode slice `[start,end)`. Use `redact.detectors.laya.serialize_candidate` for the full `state` and `questions`. Only the trainer receives the separate `expected.action` target. Source tags, IDs, reviewer notes and labels stay outside the model input. |
| Example → checkpoint | Use 1,000–3,000 curated decisions, including scanner false positives and genuinely ambiguous cases. Cover all five categories and at least 100 Amir-reviewed examples per action. Two agent passes, blind to each other, propose labels. Amir reviews disagreements, every REVIEW and a stratified sample of the rest. Learn REVIEW explicitly. Disable automatic item-level calibration. Record the same data digest, English base digest and recipe for all three independent seed runs. |
| Checkpoint → preview | Identify the trained variant as `laya-ft-s<seed>` and bind its configuration revision to the run manifest and checkpoint inventory. Verify every local file against the frozen inventory before loading. Preserve the base tokenizer, scanner, policy, choice order, token preflight, inference settings, validation and rendering. Reject an unknown variant or changed asset. Never relabel an attempt as base or substitute another detector. |

For example, in “Born May 12. Due May 12.” the scanner can offer two DOB candidates with the same literal. The first example marks only `[5,11)` and has target REDACT. The second marks only `[17,23)` and has target KEEP. Both stay in the same source group. At inference neither target is present.

#### Scanner limit

Training can only change decisions about candidates the scanner proposes. With scanner-v1, 50 of 135 REDACT spans (37%) on the 100 development prompts would keep at least one visible character even if every candidate were redacted. With [scanner-v2](scanner-v2-results.md) that falls to 20 of 135 (15%): 10 of 20 DOB, 10 of 35 HOME_ADDRESS and none in the other categories. Redacting every candidate damages 85 of 240 needed details, so the scanner alone cannot replace a decision step. Base Laya exposed [115 of 135](development-pilot.md#archive-and-scoring). The prompts come from 20 families, so treat the split as rough. This is a development estimate and does not bound results on the test set. After LH06 joins the labels, compute the same figure on the 200 test prompts and report trained results next to that one. The follow-up uses scanner-v2. The archived H11 base predictions used scanner-v1, so a paired comparison first needs a new base Laya run on scanner-v2 under its own name.

**Failure and privacy.** The pilot must prove offline reload into the shared decision path. Missing assets, silent device fallback, truncation and invalid choices invalidate the entire attempt with no partial findings. Preserve the existing empty-scan behavior. An unresolved REVIEW blocks export. Keep prompts and checkpoint bytes out of logs and Git. Store sanitized counts, digests, versions, seed, device, elapsed time, peak memory, exclusions and status for each run.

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

### Paired follow-up evaluation

The original three-way analysis above remains fixed. The 200 prompts have already been scored and aggregate results are known. Reuse supports a **retrospective comparison** on this benchmark. A fresh generalization claim would need a new independently held-out set. Do not use the prior test errors, labels or predictions to design training examples, tune the recipe or select a seed.

1. Freeze the analysis, recipe, three seeds and their resulting inventories before any new test inference. Match the input digest, base identity, pipeline and policy to H10. Validate the archived H11 base predictions against their accepted digest. If compatibility fails, stop the comparison and record the mismatch.
2. Run each seed once on the same 200 input-only records. Archive **600 additional attempts** separately, including explicit errors. Verify unique configuration/prompt pairs and completeness before the evaluation custodian joins labels. Keep test labels out of the trainer, adapter and prediction runner.
3. Pair each seed with base by prompt ID and verify family and input identity. Use their shared valid pre-override previews, independent of Qwen and rules coverage. Compute trained minus base in percentage points for exposure and required-detail damage. Publish counts, denominators, pair sizes, exclusions, own-valid rates, full-test bounds, review burden, READY coverage and errors. Apply the [family bootstrap](evaluation-protocol.md#scoring-and-failure-accounting) to each pair with seed 0, 2,000 draws of 40 families and 95% intervals. Report evaluable draws and N/A for zero denominators.
4. Report all three seeds separately, including ties and regressions. The sample remains 200 prompts in 40 families. Record training effort and limitations. If a seed or archive is incomplete, retain the evidence and exclude the unfinished experiment from comparative claims.

<!-- PAGEBREAK -->

### Privacy, failure recovery and pilot decisions

**Threat model.** Address unintended disclosure of explicit identifiers to the future recipient of a copied prompt. The prototype handles mistaken KEEP decisions, partial masking, review bypass and accidental logging. A compromised operating system, re-identification from combinations of safe clues, browser extensions reading the screen, and a user intentionally exporting sensitive data exceed its protection boundary. Synthetic-only testing limits what we can infer about production reliability.

**Implementation controls.** Bind Streamlit to 127.0.0.1 and set browser.gatherUsageStats to false. Disable persistent caching of interactive text. Keep logs free of original quotes, model responses and stack traces containing user data. Package configuration locally. Set HF_HUB_OFFLINE=1 during inference and load model files from pinned local locations. Test a warm restart with outbound access blocked and inspect logs and network requests using a fictional sentinel. These checks substantiate only the exact configuration tested. [Streamlit configuration](https://docs.streamlit.io/develop/api-reference/configuration/config.toml) and [Hugging Face offline settings](https://huggingface.co/docs/huggingface_hub/en/package_reference/environment_variables).

**Failure recovery.** Inference errors preserve the source for user correction and clear exportable output. If a model is unavailable, the UI can offer an explicit switch to rules. Record each benchmark attempt under the detector actually invoked. A failed run may be retried for diagnostics after archiving the original record. Never silently substitute a detector or present a retry as the original result.

### Original pilot questions

The dates and contingencies below describe the original core planning window. See the [development pilot](development-pilot.md) for measured outcomes and the [current plan](implementation-plan.md#privacy-specific-laya-delivery) for follow-up decisions.

| Original technical question | Evidence, owner and decision rule |
| --- | --- |
| Can the pinned English Laya checkpoint complete typed choices offline on this Mac? | Runtime owner tests 20 development prompts by Nov 10 and verifies local files and repeated valid choices. Try CPU if acceleration fails. Preserve poor but valid predictions as data. |
| Which lengths fit without truncation? | Runtime owner measures serialized policy, text, options and output allowance for both tokenizers before Nov 17. Set and record the common envelope on development data. Return an explicit overflow error if exceeded. |
| Does Qwen's pinned template honor constrained JSON and return exact occurrences? | Adapter owner tests repeated dates, emoji, quotes, empty findings and instruction-like input on the development set. Inspect decoded output and finish reason. Freeze the working template, output cap and schema by Nov 24. |
| Is the scanner the limiting factor for names and addresses? | Evaluation owner measures full-span candidate coverage by type on development examples. Revise bounded rules once, record the change, then freeze the scanner used by both affected detectors. |
| How much time or memory does the laptop require? | Runtime owner measures first load, warm latency and memory under the actual pinned versions before scheduling the held-out run. Time estimates and network behavior are accepted only after local verification. |

**Decision if blocked.** If a model remains technically unusable after a documented compatibility attempt, identify another locally licensed checkpoint of the same detector class before opening test labels. Record the rationale and rerun the development pilot. If the team cannot run all three, report incomplete scope to the instructor. A failed or omitted arm cannot support a three-way claim.
