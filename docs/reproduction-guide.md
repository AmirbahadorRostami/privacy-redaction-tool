# Reproduce the frozen comparison

This guide prepares H15 for Rohan or another teammate who did not run H11. Use the study Mac and the approved [experiment freeze](experiment-freeze.md). Record the H15 run and any discrepancies in a new local evidence folder, using the [evidence template](reproduction-evidence-template.md).

## Prepare the frozen checkout

1. With network access available, create a separate checkout at `cd796bdbd797ede69e214377721d1cffcffd4cc6`. Run all commands below from its root. Confirm the revision with `git rev-parse HEAD`.
2. On the Apple M2 Max, install the locked arm64 Python 3.11.15 environment. Use the [model setup instructions](../README.md#manual-local-model-setup) to acquire the pinned assets in `model-assets/`.

   ```sh
   uv python install 3.11.15
   CMAKE_ARGS="-DGGML_METAL=on" uv sync --locked --python 3.11.15 --extra laya --extra qwen
   uv run --locked --offline --no-sync python -c 'import platform, sys; print(platform.machine(), sys.version)'
   ```

3. Obtain the H10 configuration, policy and inventories, the H05 input-only test export and H08 timing subset, and read access to the accepted quality and AC-only timing archives from the study custodian. Keep the original directory layout for `data/local/h10/` and `model-assets/` so the batch configuration's relative paths resolve. In the examples, set `study_root` to the absolute path of the study archive checkout. The input export and original quality archive can be read from that checkout directly. Keep gold with the evaluation team.
4. Run `uv lock --check --offline` and verify the input and configuration digests against the [H10 freeze manifest](experiment-freeze.md#code-policy-and-benchmark). Check both accepted archives against the H11 fingerprints below. Stop if any digest differs or either archive is incomplete. The batch workers check model-file pins during startup.

   ```sh
   inputs="$study_root/data/local/h05/candidate/test-inputs.jsonl"
   timing_ids="$study_root/data/local/h10/timing-subset.json"
   batch="data/local/h10/batch-config.json"
   quality="$study_root/runs/h11-20261208.c2PRx9EE/h11-20261208.c2PRx9EE-quality"
   timing="$study_root/runs/h11-timing-ac-20261208.hPMcVINM/h11-timing-ac-20261208.hPMcVINM-timing"

   shasum -a 256 uv.lock "$inputs" "$timing_ids" "$batch" \
     data/local/h10/privacy-policy-v1.0.json \
     data/local/h10/local.laya-assets.json data/local/h10/local.qwen-assets.json
   printf '%s  %s\n' \
     7ee4fa9dac650f974d20c6dcd29ff18e27e017295be4f01e6394e7fadfabf072 "$quality/manifest.json" \
     7f75a1cdee9305d45470eb54b446c92adc42696e07e26dad822b3995ccdbc889 "$quality/attempts.jsonl" \
     6dc511e06253341b1a45164b87d5f4402f9b341a42bdaf80642b840e5a1315e8 "$timing/manifest.json" \
     0df9d6e7cb642aa42f0ec12bd994a07840c5c879131a31f5c3e443b07b6012b2 "$timing/attempts.jsonl" |
     shasum -a 256 -c
   uv run --locked --offline --no-sync python -m redact.cli archive --run-dir "$quality"
   uv run --locked --offline --no-sync python -m redact.cli archive --run-dir "$timing"
   ```

## Replay a fixed subset offline

Use the first ID from each stratum in the ordered, frozen H08 timing subset. The four-prompt selection uses only metadata, independently of outcomes, and gives 12 quality attempts across the three configurations. It checks reproducibility across the four strata.

On the study Mac use AC power, turn off Low Power Mode, close other workloads and verify outbound network denial before starting. The profile below denies network access for this batch process and its children. Record the actual OS, backend, package versions and power settings. Use a new directory for each replay.

```sh
umask 077
replay=$(mktemp -d "$PWD/runs/h15-XXXXXX")
uv run --locked --offline --no-sync python - "$inputs" "$timing_ids" "$replay/inputs.jsonl" <<'PY'
import json
from pathlib import Path
import sys

with Path(sys.argv[1]).open("rb") as source:
    rows = {json.loads(line)["prompt_id"]: line for line in source}
ids = json.loads(Path(sys.argv[2]).read_text())["prompt_ids"]
selected = {}
for prompt_id in ids:
    line = rows[prompt_id]
    selected.setdefault(json.loads(line)["stratum"], line)
assert set(selected) == {"sensitive", "lookalike", "mixed", "formatting"}
with Path(sys.argv[3]).open("xb") as output:
    output.writelines(selected.values())
PY

/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' \
  uv run --locked --offline --no-sync python -m redact.cli evaluate --split test \
  --config "$batch" --inputs "$replay/inputs.jsonl" --run-dir "$replay/quality"
uv run --locked --offline --no-sync python -m redact.cli archive --run-dir "$replay/quality"
```

Require 12 complete attempts, including explicit errors. The comparison checks the exact four-prompt input fingerprint and validates both archives. Compare by frozen configuration and prompt ID. The check prints counts and differing attempt keys. It compares original offsets, category/action, status, exact rendering, removed positions and pending review count. Elapsed time and memory measurements are excluded.

```sh
uv run --locked --offline --no-sync python - "$quality" "$replay/quality" "$replay/inputs.jsonl" <<'PY'
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from redact.batch_archive import load_quality_records

def signature(row):
    detection = row.detection
    spans = sorted((f.start, f.end, f.category, f.action) for f in detection.findings)
    preview = row.preview
    rendered = None if preview is None else (
        preview.status, preview.rendered_text, preview.removed_positions, len(preview.unresolved_ids)
    )
    return detection.input_sha256, detection.status, detection.error_code, spans, rendered

original, baseline = load_quality_records(Path(sys.argv[1]))
replay, rerun = load_quality_records(Path(sys.argv[2]))
for field in ("software", "config_sha256", "configurations", "detector_order", "split"):
    assert replay[field] == original[field], field
input_bytes = Path(sys.argv[3]).read_bytes()
expected = "7ab5ff8d3b1df4168c88b28fb405a58a6e962f0dd2017e6bea94ae0952929c5d"
assert sha256(input_bytes).hexdigest() == replay["inputs_sha256"] == expected
selected_ids = sorted(json.loads(line)["prompt_id"] for line in input_bytes.splitlines())
assert replay["prompt_ids"] == selected_ids and len(selected_ids) == 4 and len(rerun) == 12
reference = {(row.detection.config.config_id, row.prompt_id): row for row in baseline}
counts = Counter()
for row in rerun:
    key = row.detection.config.config_id, row.prompt_id
    matches = signature(reference[key]) == signature(row)
    counts["matched" if matches else "different"] += 1
    if not matches:
        print("Difference:", *key)
print(dict(counts))
raise SystemExit(bool(counts["different"]))
PY
```

After the replay archive is verified, an authorized evaluator checks the original H07 annotation fingerprint against the restricted H10 record and extracts exactly these four adjudicated examples, preserving bundle metadata. Give the evaluator read-only access to the verified replay archive and its input-only export. In the restricted evaluation workspace, run `report` and compare `attempts.csv` with the matching H12 rows by configuration and prompt ID. Check sensitive and safe-detail denominators, exposed and damaged counts, review counts and error codes. Keep missing scores blank and retain the original archives. Record the subset input digest, archive digests, exact comparison counts and any backend or decision differences. Use the H15 evidence for the report's reproduction section.

```sh
uv run --locked --offline --no-sync python -m redact.cli report \
  --run "$replay_archive" --inputs "$replay_inputs" \
  --annotations "$subset_annotations" --output-dir "$report_dir"
```

Set `replay_archive` and `replay_inputs` to the absolute paths of the read-only replay archive and its matching input export. Set `subset_annotations` to the approved four-example adjudicated bundle and `report_dir` to an unused absolute path, both in restricted evaluation storage. Keep the resulting per-prompt scores there. The full-study bootstrap and timing estimates come from H12.

## Recorded H15 result

Amir replayed the four frozen prompts on an Apple M5. All 12 detector attempts matched the accepted H11 archive on findings, status, error code, rendering, removed positions and pending reviews. Amir also operated the H11 run. The Apple M2 Max was the hardware for the original study, and H15 did not compare timing or memory.

On December 9, 2026, the scoring follow-up verified the saved M5 archive and the accepted H07 label fingerprint against the H10 record. It ran the frozen scorer on only the four replayed examples. All 12 rows matched the H12 reference across 25 fields, including the sensitive-span and required-detail denominators, exposure and damage counts, review counts, and error codes. The comparison excluded `run_id`, which identifies the archive. Both Qwen `INVALID_RESPONSE` rows matched, with exposure and damage scores blank in both reports. The four-prompt comparison supports cross-machine reproduction on this subset. [H15 task activity](core-project-backlog.md#h15--offline-frozen-subset-reproduction)

## Artifact manifest

| Artifact | Identity and location |
| --- | --- |
| Frozen code, policy, scanner, settings and splits | [H10 freeze manifest](experiment-freeze.md), with the original machine-local bundle in `data/local/h10/`. |
| Benchmark and annotations | [H05 allocation and input digests](benchmark-allocation.md), [annotation guide](../data/README.md#prepare-and-export-annotations), and [H07 custody record](core-project-backlog.md#h07--independent-benchmark-annotation-and-adjudication). The 100 development and 200 test prompts have separate input-only exports. The evaluation team controls original and adjudicated annotations. |
| Accepted quality | `runs/h11-20261208.c2PRx9EE/h11-20261208.c2PRx9EE-quality/`, 600 attempts. Attempts SHA-256 `7f75a1cdee9305d45470eb54b446c92adc42696e07e26dad822b3995ccdbc889`. |
| Accepted AC-only timing | `runs/h11-timing-ac-20261208.hPMcVINM/h11-timing-ac-20261208.hPMcVINM-timing/`, 540 attempts. Attempts SHA-256 `0df9d6e7cb642aa42f0ec12bd994a07840c5c879131a31f5c3e443b07b6012b2`. |
| Timing deviation evidence | `runs/h11-20261208.c2PRx9EE/h11-20261208.c2PRx9EE-timing/`. The original mixed-power run is retained for provenance. [H11 archive record](core-project-backlog.md#h11--frozen-core-study) |
| Scoring and aggregate tables | H12 outputs in the evaluation workspace. The custodian can regenerate them with [the reporting command](../runs/README.md#report-a-verified-run) and the accepted quality and AC-only timing archives. [H12 sign-off](core-project-backlog.md#h12--prediction-archive-acceptance-and-scoring-validation) |
| Utility evidence | [H13 aggregate results](utility-review-results.md). The ratings, packet, decode key and rendered previews remain in owner-only study storage. |

### Data and model attribution

| Asset | Revision and fingerprint | Attribution and notice |
| --- | --- | --- |
| Nemotron-PII Parquet files | `b70ffaf5ff39e079776134c5bf4381f00a9fd1ed`. File names, both SHA-256 digests and ingestion notes are in the [source audit](nemotron-source-audit.md#1-immutable-source-and-inventory). | NVIDIA Corporation, *Nemotron-PII: Synthesized Data for Privacy-Preserving AI*, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit the [pinned dataset card](https://huggingface.co/datasets/nvidia/Nemotron-PII/blob/b70ffaf5ff39e079776134c5bf4381f00a9fd1ed/README.md). Six benchmark families adapt selected passages by prefixing tasks, sometimes excerpting text, and relabeling under the project policy. |
| Base Laya general English model | `e333cb7c823cd1787276228260f56d02fbf5180b`. Seven file hashes are in the [runtime pins](../src/redact/laya_runtime.py). | Convai Innovations, Apache-2.0 per the [pinned model card](https://huggingface.co/convaiinnovations/laya/blob/e333cb7c823cd1787276228260f56d02fbf5180b/README.md). Retain the downloaded card and associated notices. |
| Qwen3-4B Q4_K_M GGUF | `bc640142c66e1fdd12af0bd68f40445458f3869b`. GGUF SHA-256 `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5`. | Qwen Team, [Apache-2.0 license at the pinned revision](https://huggingface.co/Qwen/Qwen3-4B-GGUF/blob/bc640142c66e1fdd12af0bd68f40445458f3869b/LICENSE). Retain the license and model card. |

Retain the dataset attribution and modification notes with any approved derivative. Supply model download instructions and inventories with the hand-in. Keep model binaries and restricted study records in their controlled storage locations.
