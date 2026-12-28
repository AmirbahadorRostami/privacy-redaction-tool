# Frozen core study results and error analysis

On the 109 prompts with valid previews from all three configurations, Qwen3-4B left the fewest sensitive spans exposed and damaged the most required details. Rules had the shortest warm latency and the highest review burden. Base Laya required the least review and left the most sensitive spans exposed. Amir confirmed that he and Rohan handled the original scoring and that Rohan has the verification evidence. The results below were regenerated from the frozen inputs and the accepted predictions and labels.

## Sensitive-span exposure and required-detail damage

The common set contains 152 gold REDACT spans and 272 required safe details. Exposure means at least one original code point in a REDACT span remained visible. Damage means at least one code point in a required safe detail was removed. READY and REVIEW_REQUIRED previews both contribute before human corrections. [Scoring protocol](evaluation-protocol.md#scoring-and-failure-accounting)

| Configuration | Common-set exposure | Common-set damage | Exposure on own valid previews | Damage on own valid previews |
| --- | ---: | ---: | ---: | ---: |
| Rules | 85/152 (55.9%) | 1/272 (0.4%) | 170/300 (56.7%) | 5/473 (1.1%) |
| Base Laya | 134/152 (88.2%) | 0/272 (0.0%) | 254/300 (84.7%) | 3/473 (0.6%) |
| Qwen3-4B | 13/152 (8.6%) | 71/272 (26.1%) | 13/152 (8.6%) | 71/272 (26.1%) |

The paired differences below are left minus right in percentage points. The intervals use 2,000 evaluable bootstrap draws of the 40 test families with seed 0 and scores from common valid previews. The damage difference between base Laya and Rules includes zero. The observed difference is one damaged detail on this set. [Paired analysis protocol](evaluation-protocol.md#scoring-and-failure-accounting)

| Comparison | Exposure difference (95% interval) | Damage difference (95% interval) |
| --- | ---: | ---: |
| Base Laya minus Qwen | +79.61 [+69.67, +89.66] | −26.10 [−41.33, −13.01] |
| Base Laya minus Rules | +32.24 [+16.59, +50.00] | −0.37 [−1.38, 0.00] |
| Qwen minus Rules | −47.37 [−59.60, −32.79] | +25.74 [+12.54, +40.79] |

### Full-test failure bounds

The lower endpoint counts zero affected spans on failed prompts. The upper endpoint counts every relevant gold span on those prompts. For Qwen, 148 REDACT spans and 201 required details were on prompts without valid previews. Its exposure upper bound was 53.7%, below the Rules point rate of 56.7%, and its damage lower bound was 15.0%, above the other two rates. The ordering on these two full-test metrics therefore survives the failure bounds for this benchmark, while the magnitude of Qwen's results varies widely across the endpoints. Each Qwen validation failure blocked export. [Failure accounting protocol](evaluation-protocol.md#scoring-and-failure-accounting)

| Configuration | Exposure bounds (300 sensitive spans) | Damage bounds (473 required details) |
| --- | ---: | ---: |
| Rules | 170–170 (56.7%–56.7%) | 5–5 (1.1%–1.1%) |
| Base Laya | 254–254 (84.7%–84.7%) | 3–3 (0.6%–0.6%) |
| Qwen3-4B | 13–161 (4.3%–53.7%) | 71–272 (15.0%–57.5%) |

### Category, stratum, and prompt-level findings

| Category | Rules exposed | Base Laya exposed | Qwen exposed |
| --- | ---: | ---: | ---: |
| PERSON | 41/44 | 39/44 | 9/44 |
| EMAIL | 15/28 | 20/28 | 3/28 |
| PHONE | 9/25 | 21/25 | 1/25 |
| HOME_ADDRESS | 16/18 | 18/18 | 0/18 |
| DOB | 4/37 | 36/37 | 0/37 |

On the common set, Qwen damaged 30/128 required details in harmless lookalikes and 27/55 in mixed or ambiguous prompts. Base Laya exposed all 43 sensitive spans in the mixed stratum. Counts in some slices are small, including 18 home-address spans, and there are no sensitive spans in the harmless-lookalike stratum. Treat the category and stratum observations as descriptive.

Across each detector's valid previews, 115/135 sensitive Rules prompts, 123/135 sensitive base Laya prompts, and 12/69 sensitive Qwen prompts still contained at least one exposed span. Even among sensitive READY prompts, exposure remained in 10/25 for Rules, 120/132 for base Laya, and 8/52 for Qwen. Qwen removed content on 9/37 valid safe-only prompts. Rules and base Laya removed content on 0/50 valid safe-only prompts each. READY indicates workflow eligibility. These leakage counts measure what remained visible at that point. [Secondary metric definitions](evaluation-protocol.md#scoring-and-failure-accounting)

## Preview availability and review burden

Rules and base Laya produced a valid preview for all 200 attempts each. Rules required review in 170/200 attempts (85%), with 345 unresolved findings. Its original REVIEW findings all carried the weak-cues decision rule, led by PERSON (155 of 345) and DOB (70 of 345). Base Laya required review in 4/200 attempts (2%). Review burden measures how often the workflow needs a person. Assess residual exposure and safe-detail damage separately using H12. [Scoring protocol](evaluation-protocol.md#scoring-and-failure-accounting)

| Configuration | Valid previews / attempts | READY / attempts | REVIEW_REQUIRED / attempts | Unresolved findings | ERROR / attempts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rules | 200/200 | 30/200 | 170/200 | 345 | 0/200 |
| Base Laya | 200/200 | 196/200 | 4/200 | 5 | 0/200 |
| Qwen3-4B | 109/200 | 91/200 | 18/200 | 33 | 91/200 |

READY is the automatic export-eligible state for an unchanged preview. Errors and unresolved reviews blocked automatic export in 170/200 Rules attempts, 4/200 base Laya attempts, and 109/200 Qwen attempts. Qwen's 18 reviews represent 9% of attempted prompts and 16.5% of valid previews. Its 91 errors were all `INVALID_RESPONSE`. [Frozen archive handoff](reproduction-guide.md#artifact-manifest) · [Preview and export rules](high-level-design.md#contracts-and-state-transitions)

The common valid-preview set covered 109/200 prompts (54.5%). Its composition follows Qwen's coverage because the other two configurations produced a valid preview for every prompt. Coverage differed across the equally sized strata. In particular, the harmless-lookalike stratum contributed 37 common prompts and the formatting/embedded-instruction stratum contributed 23. Treat stratum comparisons as descriptive. [Benchmark allocation](benchmark-allocation.md) · [Scoring sign-off](core-project-backlog.md#h12--prediction-archive-acceptance-and-scoring-validation)

| Frozen stratum | Common valid / scheduled prompts | Qwen validation errors |
| --- | ---: | ---: |
| Sensitive | 25/50 | 25 |
| Harmless lookalike | 37/50 | 13 |
| Mixed or ambiguous | 24/50 | 26 |
| Difficult formatting or embedded instructions | 23/50 | 27 |

## Warm latency on the study Mac

Rules had the shortest observed warm latency. On valid timed attempts, the median was 0.26 ms for Rules, 1.18 s for base Laya, and 2.18 s for Qwen. Qwen's p95 was 7.39 s across 102 valid measured attempts. Its other 78 attempts ended in validation errors. The valid-attempt latency comparison therefore covers different sets of repetitions. The accepted timing run used AC power, and the original mixed-power archive was retained separately. [Timing protocol](evaluation-protocol.md#timing) · [H11 power and archive evidence](core-project-backlog.md#h11--frozen-core-study)

| Configuration | Valid measured / attempts | Median (ms) | p95 (ms) | Initial load (ms) | Peak observed worker RSS (bytes) | Validation failures | Timeouts |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Rules | 180/180 | 0.26 | 0.47 | <0.01 | 29,687,808 | 0 | 0 |
| Base Laya | 180/180 | 1,184.30 | 3,256.95 | 3,753.12 | 2,924,052,480 | 0 | 0 |
| Qwen3-4B | 102/180 | 2,176.36 | 7,385.38 | 3,022.50 | 3,466,035,200 | 78 | 0 |

Warm wall time covers the worker pipeline through preview generation and excludes startup, display-context derivation, and archive I/O. Peak RSS measures the worker process. Use these timings for these configurations and settings on the M2 Max. [Timing protocol](evaluation-protocol.md#timing)

## Blinded utility

Of 30 scheduled outputs per configuration, Rules had 29 retained and one partly retained, and base Laya had 30 retained. Qwen had eight retained, five partly retained, four lost, and 13 missing. Its fully retained fraction was 8/17 among rated renderings, with 8 fully retained renderings across 30 scheduled attempts. Keep both denominators visible. [Utility review results](utility-review-results.md)

H13 used one human-checked, AI-assisted rating pass on the 77 available renderings. Amir accepted the ratings before unblinding. Inter-reviewer agreement is unavailable. Task meaning in the preserved rendering and protection of sensitive spans are distinct outcomes. Use H12 to assess exposure and damage. [Approved H13 deviation](utility-review-results.md#review-procedure-and-deviation)

## Error traces from the frozen study

The examples below compare the archived findings and removal offsets with the jointly accepted labels. Case identifiers, exact offsets, and row-level evidence remain in the restricted study workspace.

- **Candidate discovery.** In one case the adjudicated birthday occupied 10 code points. No shared scanner candidate overlapped the labeled span. Rules and base Laya each left all 10 code points visible. Qwen independently discovered and fully masked it. This error occurred before the two configurations' action decisions. [Scanner format limits](scanner-rules.md#supported-discovery)
- **Action selection.** In a different case both configurations received the exact 14-code-point DOB candidate. Base Laya assigned KEEP, produced READY, and left the whole span visible. Rules fully masked it. The candidate boundaries matched the adjudication, locating base Laya's error at action selection. [Base Laya adapter](base-laya-adapter.md)
- **Required-detail removal.** In one valid Qwen preview, an exact six-code-point span labeled as required safe detail was assigned DOB/REDACT and fully removed. Rules and base Laya preserved the detail. The validator accepted the exact quotation and the renderer applied the requested removal. The policy error was the REDACT decision on a required detail. [Qwen evidence grounding](qwen-adapter.md)
- **Response validation.** Each of Qwen's 91 failed quality attempts had `INVALID_RESPONSE`, zero findings, and no preview. Both other configurations produced a valid preview for those same inputs. The frozen archive locates the failure at response validation. Archived error codes do not identify the specific rejected field. A fictional control confirmed that occurrence 2 of a quotation present once is rejected, while occurrence 1 grounds. The earlier H04 probes observed out-of-range occurrences on development fixtures. [Qwen validator](qwen-adapter.md) · [Development occurrence probes](local-runtime-verification.md#occurrence-guidance-follow-up)

## Limitations

The paired results apply to the common valid subset, which underrepresents strata with more Qwen validation failures. Full-test failure bounds express uncertainty about hypothetical outcomes for those attempts. Category and stratum counts are exploratory, and the utility ratings came from a single human-checked, AI-assisted pass. Interpret the results in the context of short fictional English prompts, five categories, the frozen configurations, and warm timing on one machine. [Evaluation protocol](evaluation-protocol.md) · [Utility review deviation](utility-review-results.md#review-procedure-and-deviation)

## Provenance

The quality run is `h11-20261208.c2PRx9EE-quality` and the accepted AC-only timing run is `h11-timing-ac-20261208.hPMcVINM-timing`. The H14 calculation verified both manifests and attempt files against the published digests, matched the input-only export fingerprint, and used the archive reader to verify 600 quality and 540 timing records. Workflow and stratum counts were grouped from archived statuses and input metadata. Timing was calculated with the project's report aggregation and percentile implementation. The original H12 report remained in the evaluation workspace. This local regeneration used the same frozen scoring source and lockfile, verified the exact H10 input and adjudicated-export digests, and joined labels only after re-verifying the accepted archive fingerprints. It reproduced the 600 attempts and 109-prompt intersection from the H12 sign-off. The regenerated aggregate tables and case evidence are retained in owner-only storage. [Published verification procedure and digests](reproduction-guide.md#prepare-the-frozen-checkout)


| Regenerated aggregate | SHA-256 |
| --- | --- |
| `metrics.csv` | `b455dda1a5b7ce50c3e60748b5ee38433c63bb1a36380ba837b8a1dc80bf38aa` |
| `paired.csv` | `9f634d1b5a7df94c7e57b945c53957493c1cd982c1dc339181d4b663c076ca96` |
| `bootstrap.csv` | `650349c6edc02a0144aeb7f864ba48f83ab24045ec15a2bae94f42ca52c9a920` |
