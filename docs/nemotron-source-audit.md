# H03 — Pinned Nemotron-PII source acceptance and sample audit

**Decision:** **ACCEPT WITH LIMITATIONS** — Rohan approved NVIDIA Nemotron-PII as the primary *source candidate* on November 16, 2026. This is a human suitability decision for H03, **not** acceptance of the dataset's individual labels, a completed 300-prompt benchmark, a final trained model, or the H03 PR merge.

**Policy:** [Privacy Redaction Policy v1.0](privacy-policy.md) (H02 approved and merged). **Fallback:** Gretel PII Masking English v1 if conversion proves unworkable. **Audit date:** November 16, 2026, America/Toronto.

## 1. Immutable source and inventory

- Repository: [`nvidia/Nemotron-PII`](https://huggingface.co/datasets/nvidia/Nemotron-PII), pinned at Git revision `b70ffaf5ff39e079776134c5bf4381f00a9fd1ed`.
- In A04, the previously recorded revision failed to resolve. The corrected revision above resolves on Hugging Face, and both downloaded Parquet files match the SHA-256 hashes below.
- Published dataset-card license indicated in the existing [dataset research](dataset-research.md): **CC BY 4.0**. Preserve attribution, the license notice, source link, revision, and modification notes for any redistributed derivative. This audit did not independently reverify the full license text at the pinned commit.
- `data/train-00000-of-00001.parquet`: **156,334,329 bytes**, SHA-256 `9cb1a88c339ab84ddbc35ccdde4f6bb713300f5585881f9e02b8db1e0dfdbece`; **100,000 rows**, 100 row groups (row counts/schema from user's Mac `pyarrow` report).
- `data/test-00000-of-00001.parquet`: **150,968,398 bytes**, SHA-256 `1a4b0512ecb5370f0992d29d0f9c07351e6de13f0d7ea33bb18cecb984780247`; **100,000 rows**, 100 row groups (row counts/schema from user's Mac `pyarrow` report).
- **Total: 200,000 rows** across the pinned source files; reconciles the conflicting published row totals noted in `dataset-research.md`.
- Both files exposed the fields `uid`, `domain`, `document_type`, `document_description`, `document_format`, `locale`, `text`, `spans` and `text_tagged`. `spans` is a string-valued field requiring safe parsing.
- The two uploaded Parquet files were **independently SHA-256 hashed** in the assistant's isolated container, with values matching the metadata from Rohan's Hugging Face inspection. Row counts and Parquet schemas were checked on Rohan's Mac but not rerun in the assistant's environment, which lacked `pyarrow`.

**Source file storage:** Raw Parquet files were used only for the audit and are **not committed** to the project repository. No raw passages, source contact details, synthetic identity strings, or project held-out labels are included in this record.

## 2. Deterministic 100-row samples by split

Rohan ran a Python `random.Random(seed).sample(range(100000),100)` selection, retaining file row-index identity, followed by `pyarrow` batch-based inspection of `text` and `spans`. Files and samples use the exact pinned source revision above. The sample scripts and JSON results were furnished in the H03 working conversation; this document records reproducible parameters and aggregate evidence, not an assertion that the full scripts were independently executed by a reviewer.

| Audit measure | Train sample | Test sample | Combined |
| --- | ---: | ---: | ---: |
| Seed | `20261117` | `20261116` | — |
| Sampled source rows | 100 | 100 | 200 |
| Inspected source annotations | 762 | 794 | 1,556 |
| Exact `text[start:end] == reference` | 753 | 785 | 1,538 |
| Source string mismatches | 9 | 9 | 18 |
| Exact-string match percentage | 98.82% | 98.87% | 98.84% |
| Documents within 1,200 characters | 72 | 85 | 157 |
| Average characters/document | 1,006.0 | 812.6 | — |
| Shortest–longest (characters) | 66–4,193 | 171–3,139 | — |

**Interpretation:** This measures **source-substring agreement in selected examples**, *not* semantic annotation correctness, recall of unannotated identifiers, task-policy accuracy, a population error rate, or benchmark coverage. The 43 over-limit sampled documents need exclusion or carefully contextualized shortening with recalculated original offsets, not silent truncation.

### Required in-scope source-label presence

| Project category | Source label(s) | Train annotations | Test annotations | Total |
| --- | --- | ---: | ---: | ---: |
| PERSON | `first_name`, `last_name` | 109 | 157 | 266 |
| EMAIL | `email` | 50 | 55 | 105 |
| PHONE | `phone_number` | 22 | 34 | 56 |
| HOME_ADDRESS | `street_address` | 22 | 17 | 39 |
| DOB | `date_of_birth` | 9 | 26 | 35 |
| **Total** | — | **212** | **289** | **501** |

Counts are **annotations**, not distinct people, complete person-name spans, valid residential addresses, or usable policy decisions. All five source-label groups appeared in each sampled split; adequacy after contextual filtering and family separation is *not yet known*.

## 3. Annotation-quality findings

- **Test:** nine source-string differences. The row-index-resolved mismatch audit found differences attributable to casing (`occupation`, `education_level`, `last_name`, `employment_status`) or numeric-to-string representation (`age`, `cvv`), rather than demonstrated out-of-bounds offsets. Only one mismatch was in a project target source label: `last_name`, test row index **31990**.
- **Semantic counterexample:** In the row-31990 synthetic property-transfer text, a person has a surname "White", but a separate lowercase `white` appears as an ethnicity descriptor. The `last_name` span with lowercase `white` was checked against that context and **must be flagged as an incorrect surname occurrence** for our policy. Case-insensitive agreement cannot establish an accurate entity label; the complete name and private/public role still require policy review.
- **Train:** nine reported source-string differences in `employment_status`, `race_ethnicity`, `age`, `user_name` and `occupation`. None was tagged with an in-scope source label in the 100-row sample. Their reference-value causes and semantic correctness have **not** been individually verified. Do not classify them as all harmless or infer a zero error rate.
- Source annotations outside the five categories (e.g., account details, general dates, job titles and ethnicity) are **not** automatically converted to either REDACT or KEEP. The source does not provide our contextual REDACT/KEEP/REVIEW actions or task-required safe-detail spans. Those need additional human annotation.

**Validation rule for A04:** retain original text and original Python Unicode code-point offsets; parse annotations with JSON or `ast.literal_eval` only (no executable `eval`); check span bounds and source reference equality; distinguish case and typed-value differences from offset errors, but **never auto-approve based on case-insensitive agreement**. Manually review contextual ambiguity, merge full names, validate residential context and complete address boundaries, and record corrections/exclusions with reasons.

## 4. Split and duplicated-UID analysis

Rohan ran exhaustive exact-hash and case/whitespace-normalized hash checks across the pinned files and a follow-up per-UID grouping report:

| Measure | Train | Test |
| --- | ---: | ---: |
| Source rows | 100,000 | 100,000 |
| Missing `uid` / missing text | 0 / 0 | 0 / 0 |
| Distinct UIDs | 50,000 | 50,000 |
| UID frequency | Exactly 2 per UID | Exactly 2 per UID |
| Repeated-UID groups with different text | 49,999 | 50,000 |
| Repeated-UID groups with identical text | 1 | 0 |
| Within-split additional exact-text duplicate occurrences | 1 | 0 |

**Cross-source-split intersection:** 0 shared UIDs; 0 exactly identical text hashes; 0 normalized-text hashes. This only excludes those **specific** duplicate forms. It does **not** establish no related templates, paraphrases, near-duplicates, or model-training exposure.

The per-UID audit found a systematic pair layout (sample UIDs at row indices `0` and `50000`, `1` and `50001`, etc.). The reason for paired UIDs is **not confirmed**; treat them conservatively as a source family.

**A04/A05 requirements:** generate a unique record key from source repository, pinned revision, split and **row index** (not `uid` alone), preserve original `uid` as a source-group key, and ensure every original/derived/paraphrased example in the same group remains in one project split. Investigate and remove/handle the one exact-text training duplicate. Before benchmark partition, detect exact and approximate cross-family/template similarity, including shared template structures across upstream train/test.

## 5. Decision, exclusions, and downstream handoff

**Human source decision: ACCEPT WITH LIMITATIONS.** Nemotron-PII is suitable as the primary synthetic English **source pool**, given the pinned provenance, visible PII-type coverage, manageable passage-length selection, and transparent quality caveats. Gretel remains a fallback, **not** an equally validated replacement.

Required A04/A05 controls before project benchmark acceptance:

1. Import only source records with recorded revision/hash/split/row index, original UID and license attribution; validate text, spans, duplicates and context; preserve an audit trail of transformations.
2. Exclude or manually repair invalid/ambiguous source spans. **Flag test row 31990's surname-label error** for correction/exclusion. Review general dates versus DOB, public organizational contacts versus personal contacts, private homes versus other locations, and repeated words with different roles.
3. Assign **REDACT, KEEP or REVIEW** under `privacy-policy-v1.0` with human judgment. A raw dataset PII label is **not** an authoritative privacy action.
4. Add fictional task prompts and separately mark task-essential safe facts; include examples where source data is weak (KEEP, REVIEW, public names/contacts, incomplete/noncontiguous home addresses and lookalike dates).
5. Group repeated UIDs, derived passages and possible template variants **before** splitting into core development (100 prompts), held-out test (200 prompts), and any disjoint optional training set. Do not expose held-out gold labels during model development.
6. Report usable documents and target-category/action counts **after** filtering, annotations and group deduplication; perform independent human annotation/adjudication for the entire 300-prompt benchmark in H07.

**Known limitations:** The 200-record sample is a convenience-size, deterministic source audit, not a representative semantic error estimate. The per-UID link semantics are not established; no near-duplicate/template analysis is claimed. No test annotations have been converted into accepted gold labels. Model performance and optional fine-tuning feasibility remain untested by H03.

## 6. Verification, approval, and status

- Reported Mac checks: metadata count/schema reads; two 100-record audits; a test mismatch drilldown matched by original row index; exhaustive split hash-intersection and repeated-UID summaries.
- Independent verification in this session: both uploaded raw Parquet SHA-256 hashes verified; arithmetic and source summary consistency checked. Could **not** independently execute the Parquet-reading commands or the project's full pytest suite in this connector environment.
- **Rohan's human decision:** accepted the recommended primary dataset *with the listed limitations* in the H03 ChatGPT exchange on November 16, 2026. This does not authorize PR merge or constitute independent agent review.
- **Current workflow (post-merge):** [H03 PR #15](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/15) was approved on GitHub by Amir and **merged on November 17, 2026** (merge `7e7f712ffca3aeb5f7deec0e83f3a555cabb5981`). Rohan relayed Amir's direction to skip that PR's independent agent review; this is a historical workflow exception, not a completed review. On November 18, the coordinator verified integrated code (323 tests passed), deleted the merged original remote task branch and confirmed no original H03 task/review workspaces or local branches in the coordinator checkout; the original author reported creating none. [Status-only closeout PR #19](https://github.com/AmirbahadorRostami/privacy-redaction-tool/pull/19) was independently reviewed with no outstanding requests at `b070cceeb4c2d3d30347c786c6dd8eaff2c06999` and merged on November 18, 2026 at `23475000a9b0ce74555b4e74cb7acfd759d9b357`. Its own post-merge integrated verification and administrative cleanup have no published completion record; those remain to be verified and recorded in its conversation. Source-quality items remain for A04/A05/H07; no source audit, model-quality or annotation acceptance is inferred from repository tests. See the [H03 activity](core-project-backlog.md#h03--dataset-source-approval-and-audit) for evidence and inventory limits.

### References

- [Pinned Nemotron-PII dataset](https://huggingface.co/datasets/nvidia/Nemotron-PII/tree/b70ffaf5ff39e079776134c5bf4381f00a9fd1ed)
- [Dataset selection and alternatives](dataset-research.md)
- [Privacy Redaction Policy v1.0](privacy-policy.md)
- [Project backlog](core-project-backlog.md)
- [Repository agent/review/closeout rules](../AGENTS.md)
