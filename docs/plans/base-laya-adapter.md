# Base Laya adapter implementation plan

> **For agentic workers:** Use superpowers:executing-plans inline, then fresh independent review under AGENTS.md. The task activity is the execution ledger.

**Goal:** Complete A07 by feeding actual shared-scanner candidates to pinned local general-English Laya and returning validated Detection records.

**Architecture:** Keep scanner, shared contracts, rules, smoke payload and pinned dependencies unchanged. A model-free adapter serializes each exact candidate with the H04 payload and validates every typed action. A lazy optional runtime verifies the local seven-file English inventory and package version, then uses the pinned eager runtime's tokenization to preflight every candidate before any inference.

**Tech stack:** arm64 Python 3.11, standard-library adapter, pytest, locally installed laya 0.4.31/eager/MPS (explicit CPU also permitted).

**Spec:** [A07 acceptance and activity](../core-project-backlog.md#a07--base-laya-adapter), [approved HLD](../high-level-design.md), [runtime handoff](../runtime-study-handoff.md). The user's instruction to start A07 authorizes executing the existing approved design; no new product decision or architecture is proposed.

## Global constraints

- Five categories: PERSON, EMAIL, PHONE, HOME_ADDRESS, DOB. Fixed choices in order: REDACT, KEEP, REVIEW.
- Preserve exact original Python Unicode offsets; maximum 1,200 characters, plus actual serialized-token budgets.
- Share discovery with rules; no gold labels, supplied evaluation candidates, output repair, confidence threshold or automatic fallback.
- Pin English revision e333cb7c823cd1787276228260f56d02fbf5180b and local asset hashes. Never download models at runtime.
- Keep input and decisions in memory; diagnostic objects are opt-in for synthetic callers and never automatically logged or persisted.
- Publish branch transitions, independent review and human handoff; retain task/review worktrees. No agent merge.

## Design choices

Reuse the verified smoke serializer without changing it or rewriting H04 evidence. Expose `serialize_candidate(text, candidate, policy)` for A07 and future optional training. `detect(text, policy, config, *, input_revision, runtime, max_len=4096, head_max_len=192, diagnostics=None)` follows the rules adapter's shared result contract. Caller identity/type failures raise sanitized ContractError; operational/configuration/response failures return empty ERROR detections. Empty scanner output returns COMPLETE without loading a model. A diagnostic dict, if explicitly supplied, contains counts, candidate coordinates/origins, attempted decisions/actions and sanitized errors; no text, labels or raw model answers.

Use a `LocalLayaRuntime(model_dir, assets_path, *, device='mps')` boundary with `check_budget` and `predict` methods. Token preflight uses the installed pinned runtime's exact sequence builder/tokenizer, including head-option and state budgets. All candidates are preflighted before the first model forward. Response usage is checked again to reject runtime truncation or collapsed options. Bad choices, model exceptions and later candidate failures discard every finding for that attempt. Failed load is sanitized and does not silently change checkpoint/backend. Reuse the existing pure local inventory verifier; add A07-specific English/source/file/package pins before optional import.

## Review focus

- Unicode/repeated and overlapping candidates retain original positions and scanner IDs; marker-looking source text cannot change which occurrence coordinates are supplied.
- A later candidate error discards earlier successful findings; empty input requires no model or assets.
- Input/option overflow is detected before the first forward, with no partial or repaired success.
- Changed checkpoint bytes/provenance, missing files, unavailable dependencies and mismatched policy/configuration fail closed without network access.
- Neither exceptional runtime output nor opt-in synthetic diagnostics expose text in logs or ordinary Detection records.

### Task 1: Shared-scanner typed decision path

**Files:** create `src/redact/detectors/laya.py`, `tests/test_laya.py`.
**Interfaces:** `serialize_candidate(text, Candidate, Policy) -> dict`; `detect(...) -> Detection`; `LAYA_REVISION = 'laya-base-v1'`. Runtime boundary: `check_budget(state, questions, *, max_len, head_max_len)` and `predict(state, questions, *, max_len, head_max_len)`.

- [x] Write focused tests for unchanged payload, all actions/categories, repeated Unicode occurrences, scanner equality, no gold/supplied candidates, validated preview and clean path.
- [x] Run tests against callable empty baselines; observe missing-behavior failures.
- [x] Implement minimal serializer/detection path; run targeted/full suite and record RED/GREEN.
- [x] Add tests first for invalid response/usage, late failure, preflight-all ordering, invalid pins/limits/caller identities and silent runtime failures; observe RED, implement guards, verify GREEN and commit.

### Task 2: Pinned optional runtime

**Files:** create `src/redact/laya_runtime.py`, `tests/test_laya_runtime.py`.
**Interfaces:** `LocalLayaRuntime`, `TokenOverflow`, `RuntimeFailure`; supports Task 1 runtime protocol, lazy load and exact token preflight.

- [x] Write boundary tests with fake installed SDK for lazy/one-time local load, fixed pins, strict inventory, offline flags, package mismatch, token overflow, head collapse, changed files and no content logs.
- [x] Observe intended behavioral RED with callable baselines; implement minimum boundary, verify tests/full suite and commit.
- [x] Run real pinned MPS integration in fresh process with network denied, actual shared scanner/validation/preview, including clean text, repeated occurrences, all categories and deliberately small token budget. Verify source/asset hashes and sanitized diagnostic summary; preserve raw fictional evidence locally.

### Task 3: Documentation and review

**Files:** create `docs/base-laya-adapter.md`; update README and only A07 backlog row/activity; curated synthetic integration summary under `runs/archive/base-laya-adapter/`.

- [x] Document configuration, runtime API, errors, diagnostic limitations and real verification; update this plan.
- [x] Run full locked available suite, offline lock, links, scope/privacy/whitespace checks and fresh-main reconciliation. Distinguish fakes from actual model checks and disclose limitations.
- [x] Publish AGENT_REVIEW and request fresh exact-head review in separate review branch/worktree, including independent full suite and model integration.
- [ ] Resolve findings with RED/GREEN and re-review as required by AGENTS.md. Publish HUMAN_REVIEW, mark PR ready, retain workspaces and hand off; do not merge.
