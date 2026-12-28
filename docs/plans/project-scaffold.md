# A01 project scaffold implementation plan

**Goal:** Supply the arm64 Python 3.11 foundation from A01 without implementing A02–A17.
**Spec:** [Backlog](../core-project-backlog.md), [design](../high-level-design.md), [implementation plan](../implementation-plan.md).
**Execution:** The user authorized A01 on November 11, 2026; implement inline and obtain a fresh independent reviewer before human handoff.

## Constraints and interfaces

- Python >=3.11,<3.12, src/redact package and detectors namespace. No runtime dependencies in the base distribution.
- Optional ui, laya and qwen extras; dev group supplies pytest, build and JSON Schema validation. uv.lock pins resolution; real model compatibility is H04.
- Preserve config, data, data/training, tests, runs and runs/archive directories with descriptive documentation. Do not create detector stubs that imply working redaction.
- Asset JSON schema records asset ID, kind, source, immutable revision, filename, license and SHA-256; initial manifest has no acquired assets. Loading and runtime enforcement remain later tasks.
- Packaging imports must work outside the checkout with no UI/model extras installed; importing redact must do no inference, I/O or model loading.

## Steps

- [x] Establish pyproject.toml, .python-version, empty package namespaces and directory guidance. This is configuration-only; verify install/build directly rather than invent behavioral RED evidence.
- [x] Write asset schema acceptance tests first, run and record missing-schema RED, then add schema and empty asset manifest. Reject absent revision/license/hash and malformed SHA-256.
- [x] Generate uv.lock, sync the minimal dev environment on arm64 Python 3.11 and run pytest.
- [x] Build wheel/sdist; install wheel into a separate base-only environment; check imports from outside the checkout, no runtime dependencies and no model assets required.
- [x] Document exact setup, optional extras, lock regeneration and offline boundaries; record confirmed roles and H01 evidence.
- [x] Verify full suite, lock consistency, links and diff; publish evidence, independent review and final human-review handoff.

## Review focus

- Base install accidentally pulling model/UI packages: inspect installed metadata and use an isolated base environment.
- Optional extras resolving but not running on this Mac: label resolution separately from H04 hardware validation.
- Empty manifests implying downloaded assets: explicitly document no assets acquired and test valid empty inventories.
- Wheel imports depending on the current directory: install and import from a temporary outside directory.
- Lock generation changing project constraints: run uv lock --check and uv sync --locked.

## Progress

- Pre-flight: no application suite exists; H01 accepted; A01 not claimed elsewhere. Shared interface is the src/redact package and documented asset schema.

- Configuration acceptance RED: missing `assets.schema.json` produced one expected failed assertion before the schema was added. No production functions were introduced; packaging is configuration-only.

- Verification: 19 schema tests passed; locked base/dev syncs and source/wheel builds passed; isolated wheel import on arm64 CPython 3.11.15 succeeded without model/UI packages. No implementation-plan deviations or deferred findings. Independent review passed with no outstanding findings at `4a15d06`; final bookkeeping verification is recorded in the PR conversation.

- Independent review: no requested fixes, deferred minors or plan deviations. Implementation is ready for human review; A01 remains HUMAN_REVIEW until merge and verified cleanup.
