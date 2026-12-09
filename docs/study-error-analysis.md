# Frozen core study results and error analysis

Draft for H14. Rohan leads this analysis with Amir. Amir confirmed that he and Rohan handled the scoring work and that Rohan has the verification evidence. The workflow and timing results below come from the accepted H11 archives. The utility ratings come from H13. The H12 aggregate scoring tables and evaluator-verified study examples are still needed for the exposure and required-detail conclusions.

## Preview availability and review burden

Rules and base Laya produced a valid preview for all 200 attempts each. Rules required review in 170/200 attempts (85%), with 345 unresolved findings. Its original REVIEW findings all carried the weak-cues decision rule, led by PERSON (155 of 345) and DOB (70 of 345). Base Laya required review in 4/200 attempts (2%). Review burden measures how often the workflow needs a person. Assess residual exposure and safe-detail damage separately using H12. [Scoring protocol](evaluation-protocol.md#scoring-and-failure-accounting)

| Configuration | Valid previews / attempts | READY / attempts | REVIEW_REQUIRED / attempts | Unresolved findings | ERROR / attempts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rules | 200/200 | 30/200 | 170/200 | 345 | 0/200 |
| Base Laya | 200/200 | 196/200 | 4/200 | 5 | 0/200 |
| Qwen3-4B | 109/200 | 91/200 | 18/200 | 33 | 91/200 |

READY is the automatic export-eligible state for an unchanged preview. Errors and unresolved reviews blocked automatic export in 170/200 Rules attempts, 4/200 base Laya attempts, and 109/200 Qwen attempts. Qwen's 18 reviews represent 9% of attempted prompts and 16.5% of valid previews. Its 91 errors were all `INVALID_RESPONSE`. [Frozen archive handoff](reproduction-guide.md#artifact-manifest) · [Preview and export rules](high-level-design.md#contracts-and-state-transitions)

The common valid-preview set covered 109/200 prompts (54.5%). Its composition follows Qwen's coverage because the other two configurations produced a valid preview for every prompt. Coverage differed across the equally sized strata. In particular, the harmless-lookalike stratum contributed 37 common prompts and the formatting/embedded-instruction stratum contributed 23. Treat stratum comparisons as descriptive. [Benchmark allocation](benchmark-allocation.md) · [Scoring sign-off](project-backlog.md#h12--prediction-archive-acceptance-and-scoring-validation)

| Frozen stratum | Common valid / scheduled prompts | Qwen validation errors |
| --- | ---: | ---: |
| Sensitive | 25/50 | 25 |
| Harmless lookalike | 37/50 | 13 |
| Mixed or ambiguous | 24/50 | 26 |
| Difficult formatting or embedded instructions | 23/50 | 27 |

## Warm latency on the study Mac

Rules had the shortest observed warm latency. On valid timed attempts, the median was 0.26 ms for Rules, 1.18 s for base Laya, and 2.18 s for Qwen. Qwen's p95 was 7.39 s across 102 valid measured attempts. Its other 78 attempts ended in validation errors. The valid-attempt latency comparison therefore covers different sets of repetitions. The accepted timing run used AC power, and the original mixed-power archive was retained separately. [Timing protocol](evaluation-protocol.md#timing) · [H11 power and archive evidence](project-backlog.md#h11--frozen-core-study)

| Configuration | Valid measured / attempts | Median (ms) | p95 (ms) | Initial load (ms) | Peak observed worker RSS (bytes) | Validation failures | Timeouts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Rules | 180/180 | 0.26 | 0.47 | <0.01 | 29,687,808 | 0 | 0 |
| Base Laya | 180/180 | 1,184.30 | 3,256.95 | 3,753.12 | 2,924,052,480 | 0 | 0 |
| Qwen3-4B | 102/180 | 2,176.36 | 7,385.38 | 3,022.50 | 3,466,035,200 | 78 | 0 |

Warm wall time covers the worker pipeline through preview generation and excludes startup, display-context derivation, and archive I/O. Peak RSS measures the worker process. Use these timings for these configurations and settings on the M2 Max. [Timing protocol](evaluation-protocol.md#timing)

## Blinded utility

Of 30 scheduled outputs per configuration, Rules had 29 retained and one partly retained, and base Laya had 30 retained. Qwen had eight retained, five partly retained, four lost, and 13 missing. Its fully retained fraction was 8/17 among rated renderings, with 8 fully retained renderings across 30 scheduled attempts. Keep both denominators visible. [Utility review results](utility-review-results.md)

H13 used one human-checked, AI-assisted rating pass on the 77 available renderings. Amir accepted the ratings before unblinding. Inter-reviewer agreement is unavailable. Task meaning in the preserved rendering and protection of sensitive spans are distinct outcomes. Use H12 to assess exposure and damage. [Approved H13 deviation](utility-review-results.md#review-procedure-and-deviation)

## Error traces

These fictional development checks illustrate three distinct stages. Rohan still needs to verify representative frozen-study cases against the accepted evaluation records.

- **Candidate discovery.** The shared scanner produced no EMAIL candidate for the fictional spelling `ava [at] example [dot] invalid`. It produced an EMAIL candidate for `ava@example.invalid` in the same sentence. Rules and base Laya both depend on that candidate before they can choose an action. For a frozen case, verify the original scanner offsets against the adjudicated span first. A partial candidate requires checking how much of the labeled span the renderer removed. [Scanner format limits](scanner-rules.md#supported-discovery)
- **Action selection.** The shared scanner found the EMAIL at Unicode offsets [21, 37) in development fixture `smoke-02`. In the recorded local integration, Rules redacted it and base Laya returned a valid KEEP. The marked occurrence was available to both detectors, so the observed difference arose at action selection. For a study case, confirm the gold action, the archived decision on the same occurrence, and the final removal offsets. [Recorded model replay](project-backlog.md#h06--core-preview-acceptance) · [Base Laya adapter](base-laya-adapter.md)
- **Response validation.** A controlled Qwen response that requests occurrence 2 of a quotation present once is rejected. Occurrence 1 grounds the same quotation. The H04 development probes also recorded out-of-range occurrences. The H11 archive stores `INVALID_RESPONSE` without the raw response, which locates the archived failures at response validation. The specific schema or quotation check remains unknown for the archived errors. If a subtype is needed, use preserved diagnostic evidence or a separately identified reproduction approved by the evaluation owner. [Qwen validator](qwen-adapter.md) · [Recorded occurrence probes](local-runtime-verification.md#occurrence-guidance-follow-up)

For the report, use evaluator-verified fictional exhibits. Retain the underlying case reference, configuration, accepted gold category/action and original offsets, scanner candidates where applicable, archived finding or failure, and final removal intersection in the evaluation workspace. Include a partial masking case or a removed required detail when the accepted evaluator evidence establishes one. [Technical report template](technical-report-template.md#error-analysis)

## Evidence needed for the privacy and required-detail conclusions

Use the accepted H12 aggregate exports from Amir and Rohan's scoring work for the exposed REDACT spans and damaged required safe spans, per-category counts, and each configuration's full-split failure bounds. The `metrics.csv` and `paired.csv` exports contain the counts, bounds, and paired family-bootstrap intervals. Report raw numerators and denominators on the 109 common valid prompts, then each configuration's valid-preview results and the full-split bounds. The bounds assign zero affected spans or all relevant spans on failed attempts while keeping the same full-test denominator. They quantify how conclusions could change with missing outcomes. [Evaluation protocol](evaluation-protocol.md#scoring-and-failure-accounting)

Use the paired intervals and their evaluable draw counts to describe uncertainty. Small category denominators and the four descriptive stratum slices can make apparent differences unstable. The short English fictional prompts, five categories, one machine, validation failures, and H13 rating procedure limit what can generalize beyond this study. [Evaluation protocol](evaluation-protocol.md#scoring-and-failure-accounting) · [Technical report template](technical-report-template.md#reproduction-and-limitations)

## Provenance

The quality run is `h11-20261208.c2PRx9EE-quality` and the accepted AC-only timing run is `h11-timing-ac-20261208.hPMcVINM-timing`. The H14 calculation verified both manifests and attempt files against the published digests, matched the input-only export fingerprint, and used the archive reader to verify 600 quality and 540 timing records. Workflow and stratum counts were grouped from archived statuses and input metadata. Timing was calculated with the project's report aggregation and percentile implementation. The development controls use the scanner and quotation validator from the frozen source revision. [Published verification procedure and digests](reproduction-guide.md#prepare-the-frozen-checkout)
