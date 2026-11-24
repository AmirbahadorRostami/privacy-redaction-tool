# Batch runs

Use the locked environment and an input-only JSONL export from
`redact.benchmark_validation export-inputs`. Use development fixtures to test
the commands. After the study is frozen, run the held-out inputs locally under
the agreed protocol. None of these commands accepts gold labels.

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
