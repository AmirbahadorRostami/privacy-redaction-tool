# Runtime findings and study handoff

This document consolidates H04 decisions after Amir merged [PR #17](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/17) on November 18, 2026. The [runtime verification record](local-runtime-verification.md) and its linked curated summaries remain the detailed evidence source. The [backlog](core-project-backlog.md#h04--local-model-setup-and-runtime-verification) records integrated verification and actual cleanup. These are fictional development probes, not held-out quality results or a frozen experiment.

## Retained architecture and scope

Rules and base Laya share scanner discovery. Qwen discovers passages independently from the full original prompt, using exact quotes and one-based literal occurrences. All three retain original-coordinate validation, rendering, review and evaluation. Models stay local and are installed manually using the [README setup](../README.md#manual-local-model-setup); model binaries and local approval/configuration/raw evidence stay out of Git.

Amir decided to retain code-derived per-finding context and the current grounding protocol. Sentence IDs, shared text indexing, scanner-supplied Qwen candidates, automatic occurrence repair and a different grounding protocol were considered and declined as out of scope. They are not implemented or planned by this closeout. This preserves the proposal's comparison of complete detector configurations; it does not isolate an intrinsic model-class failure rate independently of the scanner, prompt, quantization and runtime.

## Findings to carry forward

| Observation | Interpretation and downstream action |
| --- | --- |
| The original manual download command misused a single-valued exclusion option and fetched sibling files. | The corrected README uses explicit filenames and verifies the pinned English root. Existing downloads were preserved. Setup remains manual; no automatic fetch or checkpoint substitution. |
| Real general English Laya and Qwen GGUF loaded locally with pinned packages/assets and accelerator evidence. | A07/A08 may build against the observed response shapes. Runtime execution is established for these fixtures/settings, not universal input capacity, final adapter behavior or useful redaction quality. |
| Laya returned 25 valid typed choices: 24 KEEP, 1 REVIEW; no truncation/dropped tokens. Its clean input had no supplied candidates and was explicitly skipped. | Preserve the model outcomes. Scanner coverage, the adapter's clean-input path and end-to-end quality remain to be tested. The temperature-clamping warning is disclosed; confidence calibration is not established. |
| Original Qwen runs each passed grounding on 10/20 prompts despite 20 valid JSON/stop responses. Clarified per-quote instructions produced 18/20, with eight improved and no newly invalid prompts. | Output structure does not establish correct locations. Preserve the baseline and prompt revision separately; this is development-guided validity improvement, not held-out accuracy. |
| smoke-17 and smoke-20 still assign finding/sentence-order numbers to unique full-sentence quotes. | Keep both whole-response INVALID_RESPONSE errors and parsed:null. Do not renumber, substitute rules, drop invalid findings or silently convert the failed response into a successful prediction. |
| Inspection also showed questionable DOB decisions for deadline/appointment text and broad sentence quotations. | Wrong but valid categories/actions/spans remain study outcomes; exact grounding alone does not establish policy correctness. No gold scoring was performed in H04. |
| All 20 Qwen raw response texts repeat across the recorded clarified runs and the context integration run. Laya actions repeat across its runs. | Reproducibility is observed for these fixtures/settings; it does not prove general determinism, calibration or generalization. |
| New processes load/run with direct network access denied; representative Laya MPS and native Qwen Metal diagnostics succeed. | This is process-scoped evidence, not OS reboot, whole-host traffic capture, every-request fallback instrumentation or H09 UI/client/server privacy acceptance. |
| Qwen's instruction includes /no_think, but the probe does not explicitly pass enable_thinking=False to the template. | Recorded outputs lack thinking tags; complete thinking suppression is not established. Freeze and verify actual template behavior in A08/H09. |
| Token usage fits the explicit smoke budgets; load/elapsed/RSS observations are recorded. | Establish the final common input envelope on development data. OS caches were not cleared; warm timing is a later controlled experiment. Process RSS is not total unified/GPU memory. |

The local approval assertion binds fictional inputs/labels/policy to Amir's supplied approval confirmation. It is not independently authenticated Rohan evidence. Merging the runtime work does not accept benchmark labels, preview/export behavior, H09 or held-out performance on anyone's behalf.

## What the context field means

The [context contract](finding-context.md) defines context as source-derived display metadata. After every raw Qwen finding passes validation, Python extracts original sentences intersecting the selected occurrence and appends context to copied parsed findings. Raw model output, model input, generation settings, quote/category/action and evidence spans are preserved. Shared Finding/Detection contracts, rules and Laya are unchanged. Model-supplied context remains an unexpected raw field; error responses have no partial parsed findings.

The integration run retained the same 18 valid/2 invalid responses and all 20 raw response texts. Its 20 valid findings gained 21 exact-source context sentences. Context cannot correct an invalid location, supply a model rationale or become a redaction span. English sentence-boundary heuristics affect display only; downstream scoring must ignore them.

The field currently exists in the development probe, not a completed A08 adapter or UI. Parsed-output consumers must accommodate the added field while accepting older retained archives without it. Original archives are not rewritten. The probe source fingerprint includes smoke_probe.py, smoke.py and context.py.

## Study and report boundaries

- Keep original evidence/actions and original-coordinate removal unions as the automated scoring inputs. Context is neither a gold label nor a model prediction. Retain poor valid decisions, explicit errors, full attempted denominators, valid-preview coverage and the HLD failure bounds.
- Explain the original versus clarified prompt protocol and record the frozen serializer/schema/template/settings. Select/freeze using development evidence only. Do not interpret these 20 smoke examples as an unbiased real-world failure-rate estimate or a replacement for the planned benchmark.
- For comparative human assessment, either omit context for every detector or derive/present it consistently for all. Keep detector identity hidden as prescribed; context is source text, not a model explanation. Record this presentation choice before inspecting held-out outputs.
- Define whether display-context extraction belongs in the timed pipeline before the timing study. If included, provide equivalent derivation for all methods and account for its cost; if excluded, time the detector/validation/rendering path consistently. Current probe elapsed time includes validation/context work and first-call warmup; it does not isolate context overhead.
- Preserve interactive source/context in session memory under the existing no-log/export rules. Persist raw/context evidence only for approved fictional development or properly authorized benchmark runs. Surrounding context can contain additional sensitive text.
- Continue the planned human annotations and independent adjudication. Extracted context does not replace review, alter spans or justify automatically accepting labels.

## Remaining implementation and acceptance

A07 must integrate the real typed-choice runtime with actual scanner candidates and shared result/error validation. A08 must implement full-prompt Qwen grounding without relaxed error handling and freeze the actual template/token envelope. A10/A12 own session/review/export behavior; any context display remains separate metadata tied to the active input revision. A13/A14/A16 own validated scoring, manifests, timing and report tables. H06/H09 and human protocol/data approvals remain their own tasks. H04 did not establish optional training feasibility or a stretch GO decision.

The HLD and implementation plan link these constraints at their relevant integration points. The proposal's research question, dataset allocation, detector count and core scope are unchanged, so its source document is retained.
