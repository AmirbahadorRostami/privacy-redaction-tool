# Privacy-specific Laya training workspace

Follow the [active backlog](../../docs/project-backlog.md) and [feasibility decision](../../docs/implementation-plan.md#feasibility-decision). The [original NO-GO](../../docs/stretch-decision-manifest.json) applies to the frozen core comparison. The follow-up allows a small compatibility pilot on fictional examples before the blind label audit. Scaling requires a separate human GO.

Keep source groups disjoint from both benchmark splits. Store local rows, linkage manifests and blind audit packets in ignored `data/training/local/`. Use ignored `checkpoints/` for derived weights and distinct ignored `runs/` directories for pilot, training and evaluation outputs. Keep the original model inventory unchanged. Commit only deliberately reviewed, sanitized documentation and reproducibility metadata. Never use interactive prompts or held-out labels as training data.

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
