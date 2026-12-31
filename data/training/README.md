# Privacy-specific Laya training workspace

Follow the [active backlog](../../docs/project-backlog.md) and [feasibility decision](../../docs/implementation-plan.md#feasibility-decision). The [original NO-GO](../../docs/stretch-decision-manifest.json) applies to the frozen core comparison. The follow-up allows a small compatibility pilot on fictional examples before the blind label audit. Scaling requires a separate human GO.

Keep source groups disjoint from both benchmark splits. Store local rows, linkage manifests and blind audit packets in ignored `data/training/local/`. Use ignored `checkpoints/` for derived weights and distinct ignored `runs/` directories for pilot, training and evaluation outputs. Keep the original model inventory unchanged. Commit only deliberately reviewed, sanitized documentation and reproducibility metadata. Never use interactive prompts or held-out labels as training data.

## Build the blind audit packet

L01 prepares the 100 decisions that Amir labels for LH01. [`audit-001.json`](audit-001.json) selects them: 60 from 36 documents of the pinned Nemotron training split, and 40 from 27 new fictional passages an agent wrote. Each category has 20. Source passages stay out of Git, so the file holds only their row numbers, text hashes and candidate IDs.

```sh
uv run --locked --offline --no-sync python -m redact.audit_packet build \
  --selection data/training/audit-001.json \
  --source data/raw/train-00000-of-00001.parquet \
  --benchmark-inputs data/local/h05/candidate/dev-inputs.jsonl data/local/h05/candidate/test-inputs.jsonl \
  --output-dir data/training/local/audit-001
```

The command accepts only the two published H05 input exports and never opens labels. It stops if a document shares a source group, normalized text or near-duplicate passage with either split. Near-duplicates share at least 80% of the shorter text's four-character sequences, so an excerpt with its task instruction in front is caught. An excerpt mixed with other new text, or a paraphrase, can pass. Template links are not in the input exports, so they are not checked.

**Labeling rule.** The policy covers partial addresses. On December 30, 2026 (Toronto) Amir extended that to every category for training labels by choosing this option in the project thread: "Redact any private part. 'Maya' from 'Maya Chen', or a private street without its city, is REDACT. Partly public and partly private is REVIEW." `privacy-policy-v1.0` is unchanged.

| Fixed before any label | SHA-256 |
| --- | --- |
| `packet.json` | `237c30264da2bb8c01c0dfef854b75fb8da08fb759239366ec9d3f4bcc72e86a` |
| Agent proposals, one pass, kept out of Git until Amir has labeled | `445631c92662fb7fc3ea738b6c8a597646bc9fe3e16e963e1a237a5dc3e00241` |

The output is `packet.json` and `label.html`. Open the page in a browser, label every decision and save `audit-labels.json`. It works offline and holds no proposed actions. Record the hash of the saved labels before the agent proposals are copied to the Mac. The command can't prove that the labels were blind, so that order matters. Then compare:

```sh
uv run --locked --offline --no-sync python -m redact.audit_packet compare \
  --packet data/training/local/audit-001/packet.json \
  --labels data/training/local/audit-001/audit-labels.json \
  --proposals data/training/local/audit-001/proposals.json \
  --proposals-sha256 445631c92662fb7fc3ea738b6c8a597646bc9fe3e16e963e1a237a5dc3e00241
```

## Export trainer examples

L02 turns labeled scanner decisions into Laya trainer rows. Each row holds the exact inference `state` and `questions` plus `expected: {"action": ...}`. Install the `laya` extra and [set up the pinned model](../../docs/instructor-quickstart.md) first, because the export checks every row against the real tokenizer and never truncates.

```sh
uv run --locked --offline --no-sync python -m redact.training_export \
  --decisions data/training/local/decisions.json \
  --model model-assets/laya-english \
  --assets config/local.laya-assets.json \
  --output-dir data/training/local/export-001
```

The input is one JSON object:

- `schema_version` (1), `policy_id`, `policy_revision` and `scanner_revision`, which must match the current policy and scanner.
- `groups`, keyed by group ID. Each is `{"status": "accepted"}` or `{"status": "rejected", "reason": "..."}`.
- `documents`, each with `document_id`, `group_id`, `text`, `provenance` and `decisions`. Provenance needs `source` and may add `source_revision`, `source_split`, `source_row`, `license` and `transformation`. IDs, group reasons and provenance are copied to the manifest, so never put source text in them.
- `decisions`, each with `row_id`, `candidate_id`, `start`, `end`, `category`, `quote` and `action`. The offsets and category must equal a current scanner candidate.

The new output directory holds `examples.jsonl` for the trainer and `manifest.json`, which lists every decision once as accepted or rejected.

| Reason | Meaning |
| --- | --- |
| `GROUP_REJECTED` | The source group was excluded. |
| `INVALID_TEXT` | Inference would refuse the text, for length or malformed Unicode. |
| `INVALID_FIELDS` | A field is missing or unknown. |
| `NOT_A_SCANNER_CANDIDATE` | The ID, offsets or category match no candidate. |
| `SLICE_MISMATCH` | The quote differs from the text at those offsets. |
| `INVALID_ACTION` | The action is not REDACT, KEEP or REVIEW. |
| `DUPLICATE_DECISION` | Several decisions name one occurrence. All are rejected. |
| `TOKEN_LIMIT` | The row exceeds 4,096 tokens, or 192 for the question. |

Duplicate IDs, stale pins or an unavailable tokenizer stop the export and publish nothing. `undecided_candidates` counts scanner candidates in accepted groups that no decision matched. The exporter trusts the group status it is given. L01 must exclude benchmark sources and near-duplicates first.

## Train and reload one checkpoint

L03 wraps the pinned Laya 0.4.31 trainer. [`pilot-decisions.json`](pilot-decisions.json) holds 18 fictional decisions for proving the path. They were written by an agent and are not evidence of label quality. Before GO at LH03, train only on examples like these.

```sh
uv run --locked --offline --no-sync python -m redact.training_export \
  --decisions data/training/pilot-decisions.json \
  --model model-assets/laya-english --assets config/local.laya-assets.json \
  --output-dir data/training/local/pilot-export

uv run --locked --offline --no-sync python -m redact.laya_training \
  --export-dir data/training/local/pilot-export \
  --model model-assets/laya-english --assets config/local.laya-assets.json \
  --seed 1 --output-dir runs/pilot-s1

uv run --locked --offline --no-sync python -m redact.laya_trained \
  --run-dir runs/pilot-s1 --inventory-sha256 <printed by the previous command>
```

Training uses soft cross-entropy, token limits of 4,096 and 192, no calibration items and gradient checkpointing. `--epochs`, `--micro-batch`, `--grad-accum` and `--freeze-encoder` vary the rest. Learning rates stay at the package defaults until L04 freezes a recipe.

A run is published only when all of these hold. Otherwise the output directory is not created.

- The export hash, count and pins match this checkout.
- The base files match their pins before and after training.
- Every example was trained on, with none skipped or held out for calibration.
- The optimizer took the planned number of steps, with all trained parameters on the requested device. `PYTORCH_ENABLE_MPS_FALLBACK` must be off.
- Losses and saved weights are finite and the weights differ from the base.

The run directory holds:

| Path | Content |
| --- | --- |
| `checkpoint/` | New weights and Laya configuration, plus byte-identical copies of the base tokenizer and encoder configuration |
| `inventory.json` | Variant `laya-ft-s<seed>`, base revision, example digest and a SHA-256 for each checkpoint file |
| `run.json` | Recipe, device, package versions, item and update counts, loss, time and peak memory, with no source text |

The last command reloads the checkpoint in a fresh process and runs three fictional prompts through the shared scanner, decision path and preview, including one with no candidates. The inventory hash is required, so a changed file, a swapped run or a mismatched `run.json` is rejected. Trained results carry their own detector ID and revision and are never labeled as base Laya. The app and batch commands do not load trained checkpoints. L05 adds batch support.

`peak_device_bytes` is sampled after each optimizer step on MPS, so treat it as a lower bound.
