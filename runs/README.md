# Batch runs

Use the locked environment and an input-only JSONL export from
`redact.benchmark_validation export-inputs`. Use development fixtures to test
the commands. After the study is frozen, run the held-out inputs locally under
the agreed protocol. The batch and archive commands use input-only exports.

Create an ignored `config/local.batch.json` with schema version 1. Paths are
relative to the configuration file unless absolute. A Rules-only example needs
no optional SDK or model assets:

```json
{
  "schema_version": 1,
  "policy": "privacy-policy-v1.0.json",
  "power_settings": "record the active power mode and workload here",
  "load_timeout_seconds": 120,
  "attempt_timeout_seconds": 30,
  "detectors": [{"id": "rules"}]
}
```

These timeout values illustrate the syntax. Use the development pilot to select
the study limits. For the core comparison, use the following
`detectors` array using [verified local assets](../README.md#manual-local-model-setup):

```json
[
  {"id": "rules"},
  {"id": "laya-base", "model": "../model-assets/laya-english", "assets": "local.laya-assets.json", "device": "mps"},
  {"id": "qwen", "model": "../model-assets/qwen/Qwen3-4B-Q4_K_M.gguf", "assets": "local.qwen-assets.json"}
]
```

Laya defaults to MPS. Explicit `"device": "cpu"` uses configuration
`laya-base-cpu`. Qwen uses Metal. A worker load or inference failure is recorded
under its selected configuration.

```sh
uv run --locked --offline --no-sync python -m redact.cli evaluate --split dev \
  --config config/local.batch.json --inputs data/local/dev-inputs.jsonl --run-dir runs/dev-quality
uv run --locked --offline --no-sync python -m redact.cli timing --split dev \
  --config config/local.batch.json --inputs data/local/dev-inputs.jsonl \
  --subset data/local/dev-timing-subset.json --run-dir runs/dev-timing
uv run --locked --offline --no-sync python -m redact.cli archive --run-dir runs/dev-quality
```

The timing subset is a JSON object with `schema_version` 1 and a
`prompt_ids` array of unique IDs in prespecified order. Timing runs a fictional
warmup per loaded configuration, then three serial repetitions with detector
order rotated across prompts and repetitions. Warm wall time covers scanning,
inference, validation, and rendering inside the worker. Display context, process
startup, and archival I/O are excluded. Initial loads and any recovery loads
are recorded separately. A failed warmup is recorded as an error and its
scheduled timing rows have no warm wall time. The timeout starts at dispatch. A worker that times
out is stopped before another attempt. Peak RSS is per worker process and
does not measure aggregate GPU allocation.

The new run directory contains `manifest.json` and `attempts.jsonl`. Each
quality attempt is keyed by configuration and prompt ID. It stores the shared
detection, automatic preview and original removed positions, or an explicit
error with a null preview. Timing rows add a repetition ID and omit text.
The manifest records the schedule, cold loads, timeouts, configurations, input,
configuration and subset hashes, source and lockfile fingerprints, pinned asset
hashes, and the final attempt count and digest. Installed copies without Git
metadata or a lockfile record those fields as null and still hash Python sources. Model pin verification is reflected in the load outcome.
The verifier checks archive structure, attempt counts, and the attempt digest
without opening the source export or labels. Compare the manifest fingerprints
with the original frozen inputs and configuration as part of study verification.
For scoring, `redact.batch_archive.load_quality_records` verifies a complete
quality archive and reconstructs the shared records for
`redact.evaluate.score_previews`.

A completed schedule can contain errors. Commands exit 0 for a complete run,
1 when archive inspection finds an incomplete run, 2 for invalid input or
archive integrity errors, and 130 on Ctrl+C. Ctrl+C preserves completed attempts
and finalizes the manifest as incomplete. An abrupt process exit can leave a
RUNNING marker, which the archive command treats as incomplete. Existing
directories are preserved. To retry, choose a new run directory.

Write runs under ignored `runs/<run_id>/`. Quality previews may still contain
fictional identifiers. Only deliberately curated fictional evidence belongs
under `archive/`. Keep interactive prompts, model weights, secrets, and gold
labels out of these run archives. Join gold only after prediction archives
have been verified and accepted.

## Report a verified run

After prediction archives are accepted, generate the report locally using the
exact input export that produced the quality archive and separate, adjudicated
labels. For development, use fictional inputs and development labels.

```sh
uv run --locked --offline --no-sync python -m redact.cli report \
  --run runs/dev-quality --inputs data/local/dev-inputs.jsonl \
  --annotations data/local/dev-adjudicated.json --timing-run runs/dev-timing \
  --output-dir runs/dev-report
```

Use a new output directory. Omit `--timing-run` for a quality-only report. If
provided, the timing archive must be complete and match the quality split,
input, software, and configuration fingerprints. The report includes:

- `summary.json`, `metrics.csv`, and `attempts.csv` with fingerprints, workflow
  counts, valid-preview coverage, per-category exposure, and full-split bounds.
- `paired.csv` and `bootstrap.csv` with pooled differences in percentage points
  (left minus right) and 2,000 paired family draws. The bootstrap draws whole
  families from the archived split with replacement. Each draw counts prompts
  in the all-detector valid-preview intersection. It uses seed 0 by default.
  Draws with zero relevant spans are unevaluable for that metric. The interval
  uses the 2.5th and 97.5th percentiles of the evaluable draws.
- `privacy-utility.svg` and its CSV with common-set rates and coverage counts.
- With timing, `timing-attempts.csv` and `warm-latency.svg` with its CSV. Median
  and p95 use valid warm attempts with a measured wall time. Initial loads,
  errors, timeouts and observed peak process RSS are reported separately.

CSV cells with undefined rates are blank and JSON uses null. The exports carry
prompt and family IDs and aggregate counts without source text, quotes, or
rendered previews.
