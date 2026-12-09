# Technical report template

## Research question and scope

State how deterministic Rules, base Laya and Qwen3-4B compare on sensitive spans left exposed and task-essential safe details damaged. Describe the five policy categories, short English fictional prompts and automatic previews before human corrections.

## Methods

- Describe the shared scanner for Rules and base Laya, independent quote discovery for Qwen, and shared validation and rendering.
- Identify the frozen study revision, model revisions, benchmark allocation and study Mac. Document independent annotation and adjudication. Cite the [freeze manifest](experiment-freeze.md) and [evaluation protocol](evaluation-protocol.md).
- Describe the common valid-preview population, separate full-split bounds, paired family bootstrap and warm timing protocol. Identify the accepted quality and AC-only timing archives and retain the original mixed-power run as deviation evidence. [Artifact manifest](reproduction-guide.md#artifact-manifest)

## Results

- From H12 `metrics.csv`, present exposed sensitive spans and damaged required details as counts, denominators and rates on the common valid set. Include per-category counts, valid preview coverage, full-split bounds, prompt-level leakage, review burden and automatic export coverage.
- From `paired.csv` and `bootstrap.csv`, give paired percentage-point differences and 95% family-bootstrap intervals. Attach the CSV underlying the privacy–utility chart.
- Present median and p95 valid warm latency, measured-attempt denominators, initial load, validation errors and timeouts. Include the warm latency chart and source CSV.
- Summarize H13 using the attempted, rated and missing denominators. Describe the approved single human-checked, AI-assisted review and unavailable inter-reviewer agreement. [Utility results](utility-review-results.md)

## Error analysis

Use H14 to select representative scanner misses, wrong actions, partial masking, unnecessary removal of useful details and validation failures where observed. Show the exact stage where each issue arose. Use approved fictional examples for public exhibits and keep detailed trace evidence in the evaluation workspace.

## Reproduction and limitations

Summarize the H15 replay operator, input and archive hashes, backend, exact span and count matches, and differences. Discuss synthetic inputs, short English prompts, one machine, limited information types, sample sizes, output failures and the utility-review deviation. Include the [fine-tuning NO-GO](stretch-decision-manifest.json).

## Conclusion and attachments

Answer the research question using results for these particular configurations. Attach the aggregate tables and chart data, artifact manifest and attribution, benchmark/annotation guide, and [demonstration checklist](demonstration-checklist.md). Check the course hand-in requirements before submission.
