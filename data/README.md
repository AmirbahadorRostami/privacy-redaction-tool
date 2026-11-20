# Data boundary

Only reviewed fictional fixtures and deliberate synthetic dataset artifacts belong in Git. Keep raw downloads in ignored `raw/`, private inputs in ignored `private/`, and local scratch data in ignored `local/`.

A03 supplies the development smoke fixture. A04 supplies the source importer below. A05 owns split validation and annotation tooling. Keep detector inputs separate from gold labels. Keep held-out labels closed during development.

## Import Nemotron-PII locally

Use the two [pinned files from the source audit](../docs/nemotron-source-audit.md#1-immutable-source-and-inventory). Save them in `data/raw/`. The dataset is from NVIDIA under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Retain the [pinned dataset card](https://huggingface.co/datasets/nvidia/Nemotron-PII/blob/b70ffaf5ff39e079776134c5bf4381f00a9fd1ed/README.md), revision, license link, and modification notes with redistributed derivatives.

From the repository root, install the optional Parquet reader and import each upstream split explicitly.

```sh
uv sync --locked --extra dataset
mkdir -p data/local
uv run --locked --extra dataset python -m redact.benchmark \
  --split train --source data/raw/train-00000-of-00001.parquet \
  --output data/local/nemotron-train.jsonl
uv run --locked --extra dataset python -m redact.benchmark \
  --split test --source data/raw/test-00000-of-00001.parquet \
  --output data/local/nemotron-test.jsonl
```

The importer verifies the selected file's SHA-256 before reading Parquet and checks the number of rows read against the file metadata. It aborts if the open source changes during import. It writes one UTF-8 JSON line per source row and prints aggregate counts. The output requires a new filename. The JSONL contains passage text and stays local under `data/local/`. Upstream `train` and `test` are source metadata. Project development and held-out assignments happen after family grouping.

Each record contains source row identity, a UID-based group ID, exact text SHA-256, provenance, verified spans, and any review flags. A source category hint is provisional and requires human policy judgment. Offsets count Python Unicode code points with an exclusive end. A declared source location must match exactly. For a quote without offsets, repeated text requires an explicit one-based occurrence. Review flags refer to zero-based annotation positions in the original Parquet row.

Two findings from the audit are traceable in these records. Upstream test row `31990` has a flagged surname annotation at index `8`. Upstream train rows `13621` and `63621` share a source group and exact text digest. The latter carries a duplicate flag. Preserve both source identities for tracing and count the passage once when selecting benchmark material.

## Prepare a prompt draft

Use `iter_nemotron(path, split)` to read verified source records from Python. Pass a selected record and a task instruction to `adapt_prompt(record, instruction)`. An explicit `start` and exclusive `end` select a source passage when the draft needs a shorter excerpt. The draft carries the source digest and provenance, the instruction and window, and adjusted prompt offsets. Excluded annotations are recorded, and annotations that cross a window boundary are flagged for review.

Use `draft.text` as the detector input. Source spans, review flags, and transformation history stay with the benchmark preparation records. Apply the approved policy and add task-essential safe details during independent annotation.

## Group and validate benchmark prompts

Prepare a private UTF-8 `data/local/curation.json` with `schema_version` set to `1` and a `prompts` array.

| Fields | Value |
| --- | --- |
| `prompt_id`, `family_id`, `source_group_id` | Stable opaque identifiers. For A04 drafts, use `draft.provenance.source_group_id`. Use a stable authored-source ID for original scenarios. |
| `text`, `task_instruction` | The exact detector text and the task instruction. For A04 drafts, use `draft.text` and `draft.transformation.instruction`. |
| `policy_id`, `policy_revision` | The ID and SHA-256 revision returned by `redact.policy.load_policy`. |
| `stratum` | `sensitive`, `lookalike`, `mixed`, or `formatting`. All variants in one family share a stratum. |
| `split` | `dev`, `test`, or `train` for a project assignment. Leave it absent while grouping candidates. |
| `template_ids`, `related_prompt_ids` | Optional arrays of known shared template IDs or links to other prompt IDs in this manifest. Add links for known paraphrases, variants, or near-duplicates. |
| `source_text_sha256` | Optional exact original passage digest. Use `draft.source_text_sha256` for an A04 draft, including a clipped draft. |

Use alphanumerics and the characters `_.:/@-` in identifiers. Group the curated candidates together before assigning a split.

```sh
uv run --locked python -m redact.benchmark_validation groups --prompts data/local/curation.json
```

Each returned list is a connected group. Keep it in one split. Grouping combines family, source group, source hash, template, and explicit links with exact and normalized text matches. Near-duplicate grouping compares sets of four-character shingles after removing the exact A04 task prefix where present, normalizing Unicode, folding case, and collapsing whitespace. The Jaccard threshold is 0.8. Use explicit links for known paraphrases and template relationships that surface similarity may miss.

After assigning project splits, validate and export the inputs for each required split.

```sh
uv run --locked python -m redact.benchmark_validation validate --prompts data/local/curation.json
uv run --locked python -m redact.benchmark_validation export-inputs \
  --prompts data/local/curation.json --split dev --output data/local/dev-inputs.jsonl
```

The validator checks the whole manifest for cross-split groups before export. The report includes prompt counts by family, split, and stratum, and family counts for each split and stratum. Exports require fresh filenames and publish after validation. The JSONL carries the required prompt fields in the table. Pass the row's `text` and selected policy through the detector API.

## Prepare and export annotations

Generate a blank file for each reviewer and split. Store draft and reviewed label files under private or ignored paths with split-specific access.

```sh
uv run --locked python -m redact.benchmark_validation annotation-template \
  --prompts data/local/curation.json --split dev --reviewer reviewer-one \
  --output data/local/dev-reviewer-one-draft.json
```

The template records hashes of the input text and task instruction, and the policy pin. Complete each example using the exact original prompt. Spans use inclusive `start` and exclusive `end` in Python Unicode code points. In `spans`, use `start`, `end`, `quote`, `category`, and `action`. The allowed categories and actions come from the approved policy. In `safe_details`, use `start`, `end`, `quote`, and a nonblank `rationale` explaining why the task needs the detail. Keep safe details clear of REDACT and REVIEW spans. Set `reviewed` to `true` after completing the prompt, including explicitly reviewed clean prompts with empty arrays. File validation accepts completed subsets for batch work.

Preserve original independent files. In a separate adjudicated file, use kind `adjudicated` and a `reviewer_ids` array of the two distinct original reviewer IDs in place of `reviewer_id`. Resolve overlapping spans with different actions before export. Add a nonblank `rationale` to each example for the final decision. Keep each version as its own artifact.

```sh
uv run --locked python -m redact.benchmark_validation validate \
  --prompts data/local/curation.json --labels data/local/dev-reviewer-one-reviewed.json
uv run --locked python -m redact.benchmark_validation export-labels \
  --prompts data/local/curation.json --split dev \
  --labels data/local/dev-reviewer-one-reviewed.json --output data/local/dev-reviewer-one.json
```

Pass each file explicitly to validate it. The report counts annotation categories and actions per supplied file, including category counts by split. Input-only validation and export use the curation manifest. Keep held-out labels in their own files with the evaluation team until the predictions are archived.
