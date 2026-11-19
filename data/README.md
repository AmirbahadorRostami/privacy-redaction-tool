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
