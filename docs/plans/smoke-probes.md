# Local smoke probes implementation plan

> For agentic workers: implement inline using executing-plans and test-driven-development; one fresh independent review at the task boundary.

**Goal:** A03 supplies 20 fictional development prompts, separate proposed labels and commands for inspecting each real local model without the UI.

**Architecture:** standard-library fixture validation and payload builders; separate lazy-import runtime boundary; a standalone probe CLI with explicit local asset and human label-approval prerequisites. Probes capture real raw response shape, token diagnostics and timings without pretending to implement scanner/adapters or the batch evaluator.

**Spec:** ../core-project-backlog.md (A03/H04), ../high-level-design.md, ../privacy-policy.md.

## Global constraints

- Python 3.11, arm64 study Mac; base imports/tests need no model packages or weights.
- Five categories and REDACT/KEEP/REVIEW from A02; exact original Unicode offsets.
- Inputs/predictions never contain expected actions, annotation reasons or gold fields.
- Proposed smoke labels are agent drafts; Rohan must approve before real predictions are inspected. No human task is marked accepted by this task.
- Explicit local assets with immutable revision/license/hash inventory; offline flags set before optional imports. H04 records actual real-model compatibility, resources and offline restart.
- Do not access held-out labels or expand into A06/A07/A08/A10/A14.

## Review focus

Unknown fields or invalid occurrences must be rejected; repeated/emoji spans must stay exact. Candidate-only Laya probing must disclose its discovery limitation and clean/no-candidate skip. Model responses must retain failures/truncation rather than present them as empty success. Missing approval/assets must fail before importing a runtime. Interrupted/output-existing runs must never masquerade as completed or overwrite evidence.

### Step 1: Development fixtures and validation

Files: data/smoke/inputs.json, data/smoke/proposed-labels.json, src/redact/smoke.py, tests/test_smoke.py.

- [x] Write tests for20 unique fictional inputs; five categories/three actions and required case coverage in separate proposed labels; reject malformed/extra fields, duplicates, bad original spans and unencodable text.
- [x] Observe behavioral RED using minimal declared interfaces, then implement `load_inputs(path)` and label validation against those inputs. Labels never enter payload builders.
- [x] Test `laya_payload(prompt,candidate,policy)` marks only the selected occurrence and fixes three options; `qwen_messages(prompt,policy)` passes text as quoted data with constrained-findings instructions and no candidate/expected-action hints.
- [x] Verify targeted GREEN and commit.

### Step 2: Standalone local probes and handoff

Files: src/redact/smoke_probe.py, tests/test_smoke_probe.py, docs/smoke-probes.md, README.md, backlog.

- [x] Test approval/hash validation, local asset verification, model-free validation CLI, lazy loading, real-boundary call arguments using controlled fakes, typed-choice and JSON response validation, truncation/errors and exclusive output creation.
- [x] Observe RED before implementing runtime/CLI behavior; implement minimal probe commands for Laya and Qwen separately with explicit CPU/MPS or GPU-layer settings, no automatic downloads/fallback and fictional-only raw output.
- [x] Capture package versions, settings, source/policy/assets hashes, raw responses, initial load/warm timings and token diagnostics; disclose limitations. Do not score against proposed labels or approve them.
- [x] Run targeted/full suite, lock/whitespace/link checks and model-free CLI. Document real runs as not performed pending human approval/assets.
- [ ] Commit/push, fresh agent review, fix findings with RED/GREEN, then HUMAN_REVIEW and ready PR. Human merges.
