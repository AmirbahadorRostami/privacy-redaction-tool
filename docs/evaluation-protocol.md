# Evaluation protocol and subset selection

**H08 draft for Amerta’s approval.** Use this protocol for Rules, Base Laya and Qwen on the same 200 held-out prompts. Approve the scoring plan, the two ordered subset files and the utility rubric before inspecting held-out outputs. H10 freezes the accepted files and the operational settings after H09.

## Scoring and failure accounting

Run each frozen configuration once per prompt for 600 unique quality attempts. Verify the complete archive, input and configuration fingerprints, and attempt counts before joining the separately held adjudicated annotations. Keep every error under its attempted configuration and preserve the original archive. A diagnostic replay uses a new run ID. Follow the [batch and report procedures](../runs/README.md).

| Measure | Definition |
| --- | --- |
| Residual exposure | Count a gold REDACT span as exposed when any of its original Unicode code points remain outside the union of removals. Divide by all gold REDACT spans in the scoring set. |
| Required-detail damage | Count a gold required safe span as damaged when any of its original code points are removed. Divide by all required safe spans in the scoring set. |
| Prompt leakage | Among prompts with a REDACT span, count those with at least one exposed span. Report the same measure for the READY subset of sensitive prompts. |
| Safe-only false positives | Among prompts with neither gold REDACT nor gold REVIEW spans, count those with any original code point removed. |
| Workflow | Divide READY, REVIEW_REQUIRED, ERROR, valid previews and blocked exports by all attempted prompts. Report unresolved finding counts and errors by code. |

Use automatic previews before any human overrides. READY and REVIEW_REQUIRED are valid previews. A REVIEW_REQUIRED preview still blocks export. For each primary rate, publish the all-three valid-preview intersection first, with the included and excluded prompt counts, then each configuration’s own valid-preview rate. Publish full-test lower and upper bounds per configuration and primary measure. Keep the full-test gold denominator for each bound. Add zero affected spans for failed prompts at the lower bound, and all relevant gold spans for those prompts at the upper bound. Display N/A where the denominator is zero.

Pool the numerator and denominator across prompts. For each configuration pair, subtract the right rate from the left rate in percentage points on the all-three valid-preview intersection. Use the [report command](../runs/README.md#report-a-verified-run) with bootstrap seed 0. Draw 40 held-out families with replacement 2,000 times, with shared draws across configurations. Within each drawn family, count only prompts in the intersection. Use the 2.5th and 97.5th percentiles of evaluable draws and report how many draws contribute. Report privacy exposure and detail damage separately. If rankings depend on excluded prompts or failure bounds, describe that uncertainty.

| Report slice | Contents |
| --- | --- |
| Main comparison | Raw numerators, denominators and rates for both primary outcomes, three paired differences with intervals for each outcome, and per-configuration failure bounds and workflow counts. |
| Category and stratum | Report exposure by PERSON, EMAIL, PHONE, HOME_ADDRESS and DOB using the report’s category counts. For each of the four strata, pool the primary counts in `attempts.csv` on the all-three valid-preview intersection and show its size and workflow counts across all attempts in that stratum. Treat these slices as exploratory. |
| Efficiency | Initial loads, median and p95 warm wall time with valid measured counts, error and timeout counts, and peak observed worker RSS by configuration. |
| Blinded utility | Counts of the three ratings, missing outputs and paired exact agreement before adjudication. After unblinding, report available and missing outputs and the rating counts by configuration, preserving each reviewer’s ratings. |

## Selecting the timing and utility prompts

Use the H05 approved input-only JSONL with SHA-256 `a024185c604400a767de0be6919a6a0baaa6dcbe9006be9f28fba14f07703c6d`. It contains 40 test families of five prompts, ten families in each stratum. Selection uses only prompt IDs, family IDs, split and stratum. [Benchmark allocation](benchmark-allocation.md#candidate-identity-and-handoff)

| Stratum | Timing prompts | Utility prompts |
| --- | ---: | ---: |
| Sensitive | 15 | 8 |
| Harmless lookalike | 15 | 8 |
| Mixed or ambiguous | 15 | 7 |
| Difficult formatting or embedded instructions | 15 | 7 |
| **Total** | **60** | **30** |

Rank IDs by SHA-256 of the UTF-8 string `H08-v1|purpose|identifier` in ascending hex order. Break any digest ties by ascending ID.

1. For timing, rank family IDs within each stratum using `timing-extra-family`. Take two prompt IDs from each of the first five families and one from each remaining family, ranking within each family using `timing-prompt`. Sort the 60 selected IDs using `timing-order` to set the run order.
2. For utility, rank family IDs within each stratum using `utility-family`. Take the quota of families shown above and choose the first prompt in each using `utility-prompt`. Sort the 30 selected IDs using `utility-order` to set packet case order.
3. Keep any overlap between the independently selected timing and utility subsets. Keep IDs with later failures in their original subsets.

From the task checkout, use the approved export on the study machine and a fresh output directory under ignored local data.

```sh
uv run --locked --offline --no-sync python -m redact.study_subsets \
  --inputs data/local/test-inputs.jsonl --output-dir data/local/h08
```

The selector verifies the approved input fingerprint and family layout, then writes `timing-subset.json`, `utility-subset.json` and `subset-fingerprints.json`. Supply the ordered subset files directly to the timing and utility-packets commands. Amerta should archive the subset files, record their SHA-256 digests, and record the approver, approval time with timezone and confirmation that the protocol and selections preceded inspection of held-out outputs. H10 should identify the exact accepted protocol revision and fingerprints.

## Timing

Collect three serial warm attempts per detector and selected prompt, for 540 scheduled attempts. Use the timing runner’s rotation across prompts and repetitions. Run on the study M2 Max on AC power with a fixed power mode and quiet background workload. Time scanning, inference, validation and rendering in the worker. Exclude display-context derivation, process startup and archive I/O. Report initial and recovery loads separately. Compute median and p95 from valid attempts with measured wall time. Keep warmup and attempt failures in the archive and report timeout counts and limits separately. Worker RSS measures process memory. H09 establishes the warmup and limits that H10 records.

## Blinded utility ratings

After the quality archive is verified and accepted, issue the same case set to Rohan and Amir with independently shuffled detector outputs. Show the original task instruction and the automatic rendered output, including valid previews that require review. Omit derived context, detector identity and workflow metadata. Reviewers judge whether the task can be completed from the rendering without reconstructing masked content. [Packet and ratings procedure](../runs/README.md#prepare-and-collect-blinded-utility-reviews)

| Rating | Apply when |
| --- | --- |
| Retained (`retained`) | The rendering preserves all task-essential meaning and supports the requested task. Wording, formatting and identifiers unrelated to that task may change. |
| Partly retained (`partly_retained`) | The rendering supports a meaningful part of the requested task, and a missing or ambiguous detail prevents full completion. |
| Lost (`lost`) | The rendering does not support the essential requested task because the required meaning is missing or unusable. |

For a fictional request to summarize an appointment and access instructions, a rendering with the date, time window and access instructions is retained. A rendering with the appointment details but no access instructions is partly retained. A rendering with no usable appointment or access information is lost.

An ERROR has no rendering and receives no rating. Preserve it as missing. Keep the two original submissions and compute paired exact agreement on available outputs while still blinded. Preserve disagreements before any adjudication or unblinding. Use the decode key only after the independent judgments are recorded.
