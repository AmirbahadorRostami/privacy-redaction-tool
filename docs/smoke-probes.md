# Development smoke probes

A03 prepares commands for H04 to inspect real local model behavior without the UI, scanner or production adapters. A03 does not establish model compatibility, detector accuracy, offline network isolation or human approval.

## What is supplied

`data/smoke/inputs.json` has 20 fictional English development prompts. Candidate coordinates are Python Unicode code points against the exact original text. They are hand-selected probe locations, not scanner output. The cases cover all five categories, REDACT/KEEP/REVIEW proposals, public/private contrasts, clean text, full and noncontiguous partial addresses, country codes/extensions, same-looking dates in different roles, repeated names, emoji, combining characters and embedded instructions.

`data/smoke/proposed-labels.json` contains agent-proposed actions, case tags and reasons separately. Its DRAFT status is deliberate. Rohan must independently approve or correct it before real predictions are inspected. These fixtures are development-only; the data team must reconcile scenario families, near-duplicates and inclusion in the eventual 100 development prompts under A05/H05. They are neither independently annotated benchmark gold nor a finalized family allocation. Never move their variants into held-out test data.

Validate without model packages or assets:

```sh
uv sync --locked
uv run --locked python -m redact.smoke_probe validate
uv run --locked pytest
```

The validator checks structure, alignment and source bounds. It does not approve policy judgments. The input model payload is built from text, neutral candidate information for Laya and the approved policy. The probe never sends case tags, proposed actions, annotation reasons, approval metadata or asset provenance to a model. Qwen receives only the policy instructions and JSON-quoted original text; it does its own discovery.

## Human approval before predictions

First have Rohan review the input and proposed-label files against `config/privacy-policy-v1.0.json`. Correct proposals as needed while retaining the DRAFT marker; record the human decision separately. After actual approval, create the ignored `config/local.smoke-approval.json` with these fields:

```json
{
  "schema_version": "1",
  "reviewer": "Rohan",
  "approved_at": "REPLACE_WITH_ACTUAL_TIME_AND_TIMEZONE",
  "inputs_sha256": "REPLACE_WITH_EXACT_INPUT_FILE_HASH",
  "labels_sha256": "REPLACE_WITH_EXACT_PROPOSED_LABEL_FILE_HASH",
  "policy_sha256": "REPLACE_WITH_EXACT_POLICY_FILE_HASH"
}
```

This is a local assertion of a real human decision, not an authentication/signature mechanism. Do not create it to bypass review. No approval file is shipped. Compute the exact hashes after corrections:

```sh
shasum -a 256 data/smoke/inputs.json data/smoke/proposed-labels.json config/privacy-policy-v1.0.json
```

Changing any of those files invalidates the approval record. The CLI checks the record before loading a model or creating an output. It does not score against the labels.

## Acquire and inventory local assets during H04 setup

Follow the [manual local model setup in README](../README.md#manual-local-model-setup) for the selected immutable revisions, explicit download filenames, dedicated runtime directory and local inventory commands. Downloads are a manual setup step; no weights belong in Git or the Python distribution.

Use the general English checkpoint `convaiinnovations/laya` and Qwen3-4B Q4_K_M GGUF. Select immutable upstream revisions, check applicable licenses and download them explicitly during setup. No checkpoint revision, license or model hash is invented by A03. Network setup and model downloads are separate from inference. Follow the project's asset inventory schema.

Give each probe a separate inventory file using schema version `1`, e.g. ignored `config/local.laya-assets.json` or `config/local.qwen-assets.json`. Every entry must contain `asset_id`, `kind`=`model`, HTTPS `source`, immutable 40- or 64-character lowercase hex `revision`, `filename`, `license`, and actual file `sha256`. Filenames are relative to the Laya checkpoint directory or to the GGUF's parent directory. The Laya inventory must cover **every file** in its dedicated local checkpoint directory, including tokenizer/configuration files; keep the inventory itself outside that directory. Qwen's inventory contains exactly its single GGUF filename. Duplicate paths, symlinks, escaping paths, mutable revision names and hash mismatches fail preflight. Source/license strings remain human-verified provenance, not an automated license audit.

The model paths below are placeholders; replace them with actual local paths. The CLI never accepts a Hub ID in place of a model directory. It forces `HF_HUB_OFFLINE=1`, `TRANSFORMERS_OFFLINE=1` and telemetry-off before optional model imports. It verifies asset hashes before and after inference. H04 must separately verify actual network isolation/offline restart and inspect any third-party runtime behavior.

## Probe Laya independently

Install only the selected optional runtime before an offline run:

```sh
uv sync --locked --extra laya
mkdir -p runs/local-smoke
uv run --locked --no-sync python -m redact.smoke_probe run \
  --detector laya --model /absolute/path/to/laya-checkpoint \
  --assets config/local.laya-assets.json \
  --approval config/local.smoke-approval.json \
  --device mps --max-len 4096 --head-max-len 192 \
  --output runs/local-smoke/laya-mps.jsonl
```

For a separate CPU comparison, use `--device cpu` and a new output filename. No wrapper automatically substitutes a detector or device. The probe uses the lockfile's Laya 0.4.31 API: `laya.load(local_directory, device=..., backend="eager")`, then `predict(state, questions, max_len=..., head_max_len=...)`. Its `choice` question offers the fixed three actions. One request marks one original occurrence; the same string in another role is a separate request. Full policy text is included, so the default limit is a proposed probe budget, not a proven supported envelope.

This is a **candidate-decision** probe. The clean prompt has no candidates and records SKIPPED_NO_CANDIDATES. It does not prove clean-prompt behavior, scanner coverage or end-to-end Laya detection. Returned choice/type, reported truncation and option-collapse diagnostics are validated. Invalid/missing action output, missing truncation evidence or truncated state is an ERROR. Raw usage/tokens and the runtime's `device` attribute are retained. That attribute alone cannot prove which hardware performed every operation; inspect SDK fallback behavior in H04.

## Probe Qwen independently

```sh
CMAKE_ARGS="-DGGML_METAL=on" uv sync --locked --extra qwen
uv run --locked --no-sync python -m redact.smoke_probe run \
  --detector qwen --model /absolute/path/to/Qwen3-4B-Q4_K_M.gguf \
  --assets config/local.qwen-assets.json \
  --approval config/local.smoke-approval.json \
  --n-gpu-layers -1 --n-ctx 4096 --max-tokens 512 \
  --output runs/local-smoke/qwen-metal.jsonl
```

For explicit CPU execution use `--n-gpu-layers 0` and a new filename. The pinned llama-cpp-python 0.3.36 path loads `Llama(model_path=..., n_ctx=..., n_gpu_layers=..., seed=0, verbose=False)` and uses `create_chat_completion` with greedy temperature zero and a JSON findings schema. It uses the GGUF's chat template; the system instruction requests `/no_think`. Whether that template/version actually disables thinking and supports constrained output is evidence H04 must collect, not an A03 guarantee. Template/context errors are retained as failed attempts. The probe does not silently substitute another chat format or strip reasoning text to make malformed output look successful.

All 20 prompts are sent independently, including the clean one. Exact quotes, one-based literal occurrences (including overlapping starts), categories and REDACT/REVIEW actions are checked. Empty findings are structurally valid; semantically wrong findings remain measured model decisions rather than execution failures. This probe does not implement shared A08/A09 detector validation, overlap resolution, rendering or export.

## Evidence and exit statuses

Qwen raw responses keep their four-field findings schema. After complete grounding/validation, parsed findings additionally include [code-derived sentence context](finding-context.md); context is review metadata, not a redaction span or model-generated explanation. Invalid attempts still have no parsed result. The source fingerprint includes the context helper.

Only use these commands with the fictional fixture bundle. They intentionally save raw model responses for H04 inspection. Never point them at interactive/private prompts. Output is ignored under `runs/local-smoke/`, created exclusively and flushed after each record; an existing file is never overwritten.

Each JSONL file starts with a RUNNING header: exact input/label/policy hashes, approval assertion, verified model asset inventory, package versions, Python/platform, probe-code hash and requested settings. Attempts contain prompt/candidate IDs, raw responses, parsed predictions, reported token usage, elapsed seconds and explicit errors. Unserializable SDK objects are rejected with null raw output rather than stringified. No exception messages or tracebacks are persisted. The footer records COMPLETE, COMPLETE_WITH_ERRORS or INCOMPLETE, counts, initial load and total wall time, plus process peak RSS with its platform-dependent unit. Process RSS is not a complete measurement of unified/GPU memory. Per-request time includes first-inference warmup; it is not the later warm timing experiment.

Exit `0` means all attempted responses passed structural checks; it is not model accuracy or H04 acceptance. Exit `1` means runtime/response failure, `2` preflight/output failure, and `130` user interruption. Ctrl-C writes an INCOMPLETE footer where Python can handle it. A native crash, forced kill or truncated file may have no footer; treat every file without a terminal footer as incomplete. No automatic timeout is implemented in this preliminary probe; interrupt a hung run and preserve its partial evidence. A14 owns atomic run manifests, resumable batches and full experiment archival.

For H04, inspect typed-choice fields, full serialized token budgets/truncation, real raw response shape, constrained JSON/finish reasons, backend, initial load, memory and errors. Repeat after an offline restart. Have Rohan approve labels before looking at predictions; keep human approval/runtime evidence separate from agent unit tests. Models/weights were not run as part of A03; optional-runtime tests use controlled fakes at the loading boundary only.

## H04 results and retained scope

Actual pinned runtime results and limitations are in the [runtime record](local-runtime-verification.md); the [study handoff](runtime-study-handoff.md) consolidates downstream requirements after PR #17 merge. The instruction clarification changed Qwen validity from 10/20 to 18/20 on these development inputs. The two remaining occurrence errors stay whole-response errors; no output repair or sentence-ID/shared-indexing protocol is added. The derived context field is post-validation metadata and does not change raw predictions, redaction spans or automated scoring. These commands remain development probes, not completed model adapters or the frozen evaluation runner.

## Implementation references

- Laya 0.4.31 package source inspected during A03; [upstream agent API](https://github.com/NandhaKishorM/laya/blob/main/laya/agent.py). Runtime compatibility still requires the pinned package and real checkpoint in H04.
- [llama-cpp-python local loading and JSON Schema mode](https://llama-cpp-python.readthedocs.io/en/latest/).
- [Approved privacy policy](privacy-policy.md), [shared contracts](shared-contracts.md), [task backlog](core-project-backlog.md).
