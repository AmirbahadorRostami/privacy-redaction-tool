# Privacy redaction tool

A local Python tool for comparing three privacy detectors while preserving useful prompt details: deterministic rules, a Laya decision model, and Qwen3-4B. The repository supplies the Python foundation, shared validated records, a versioned policy loader, a deterministic scanner/rules baseline and shared automatic preview rendering. Model adapters and interface implementation follow in later backlog tasks.

## Project documents

- [Proposal](docs/proposal.docx): research question, scope, and deliverables.
- [High-level design](docs/high-level-design.md): detector contracts, privacy controls, rendering, and evaluation.
- [Implementation plan](docs/implementation-plan.md): milestones, planned package layout, and acceptance checks.
- [Project backlog](docs/project-backlog.md): task dependencies, ownership, progress, and evidence.
- [Privacy policy](docs/privacy-policy.md): detector and annotation rules, version 1.0 approved by Rohan and Amir and merged in PR #5.
- [Dataset research](docs/dataset-research.md): source selection, annotations, split integrity, and optional training.

Documents use descriptive filenames without numeric prefixes.

## Development

Read [AGENTS.md](AGENTS.md) before taking a task. Each implementation agent owns a task-specific branch and worktree, updates the backlog throughout the task, develops with test-first cycles, and opens a PR against `main`. A new agent reviews in a separate worktree. Changes return to the implementer until no review requests remain; a human then reviews and merges. Worktrees and branches are cleaned up after confirmed merge, with a status-only closeout PR recording completion.

The target is arm64 Python 3.11 on an M2 Max. Confirmed leads: Amir (runtime), Rohan (data and policy), and Amerta (evaluation).

### Set up and test

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run from the repository root:

```sh
uv python install 3.11
uv sync --locked
uv run --locked python -c "import platform, sys; print(sys.version); print(platform.machine())"
uv run --locked pytest
```

The interpreter must report Python 3.11 and `arm64` on the study Mac. `.python-version` selects the 3.11 series; record its exact patch version in study manifests. The dev group installs pytest, build and jsonschema. Tests currently check the asset inventory schema, including missing provenance and malformed hashes. Shared record and policy-loader checks also cover Unicode offsets, repeated occurrences and stale revisions. No redaction command or UI exists yet; A10–A12 supply the workflow and interface.

### Minimal installation and optional dependencies

```sh
# Base package only: no model/UI packages or development tools.
uv sync --locked --no-default-groups
uv run --locked --no-default-groups python -c "import redact, redact.detectors"

# Restore development tools (the default dev group).
uv sync --locked

# Optional UI dependencies, when working on the interface.
uv sync --locked --extra ui

# Optional model runtimes, when working on their adapters.
uv sync --locked --extra laya
CMAKE_ARGS="-DGGML_METAL=on" uv sync --locked --extra qwen
```

Extras are opt-in and each sync selects the requested set; use repeated `--extra` flags to keep several installed together. The base distribution has no third-party runtime dependencies. No model packages are imported by the scaffold. The [upstream Laya package](https://github.com/NandhaKishorM/laya/blob/main/pyproject.toml) and llama-cpp-python are resolved in the lockfile but **not installed or runtime-validated by A01**. Qwen installation may compile native code and requires Apple's command-line developer tools; Metal and CPU behavior must be measured in H04. See the [llama-cpp-python installation guide](https://github.com/abetlen/llama-cpp-python#installation).

Package installation may use the network. A01 does not download model weights or establish offline inference; H04 and A11 verify that separately. Do not run the optional install commands during an offline acceptance check.

### Reproducible dependencies and distributions

`uv.lock` pins resolved dependencies, including optional extras. Use `--locked` for normal work so a stale lock fails rather than silently updating. This scaffold was tested with uv 0.11.11 and arm64 CPython 3.11.15.

```sh
uv lock --check
uv run --locked python -m build
```

Commit `pyproject.toml` and `uv.lock` together after intentional changes. To update one package, use `uv lock --upgrade-package PACKAGE`, then sync the intended extras, rerun tests, and repeat applicable runtime checks. To regenerate from declared constraints, use `uv lock`. A lockfile records package resolution; hardware/runtime acceptance still requires the actual model probes.

### Layout and assets

- `src/redact/`: shared records, policy loading, smoke probes and deterministic scanner; `detectors/rules.py` supplies the model-free baseline.
- `config/`: tracked asset inventory, JSON schema and approved versioned policy JSON.
- `tests/`: pytest acceptance checks using fictional metadata.
- `data/` and `data/training/`: documented benchmark and optional training boundaries.
- `runs/`: ignored local run folders; `runs/archive/` allows reviewed synthetic evidence.

See [configuration guidance](config/README.md) for asset revision, license and SHA-256 fields. `config/assets.json` is empty until assets are acquired and verified. Keep large files in ignored `model-assets/` or outside the repository. A01 adds namespaces and directories only; module implementations follow the [repository map](docs/implementation-plan.md#repository-map).

Keep model weights, real private data, secrets, and local run output outside version control. Reviewed fictional fixtures and curated synthetic evidence belong in Git. `.gitignore` permits intentionally archived synthetic results under `runs/archive/`.

The workflow is repository guidance. GitHub branch protection and required human reviews must also be configured in repository settings to enforce them server-side.

See [shared contracts](docs/shared-contracts.md) for record fields, validation APIs and policy revision pinning. The loader and contracts require no third-party runtime packages.

### Development smoke probes

A03 supplies 20 fictional prompts, separate proposed labels and standalone local Laya/Qwen probe commands. Validate without models using `uv run --locked python -m redact.smoke_probe validate`. Follow [smoke probe instructions](docs/smoke-probes.md) for Rohan label review, local asset inventory and H04 runtime checks. Model compatibility and human label approval are not established by agent tests.

### Scanner and rules baseline

See [scanner and rules API](docs/scanner-rules.md) for candidate discovery, occurrence-specific decisions, supported formats, exact policy/configuration pins and error boundaries. Run `uv run --locked pytest -q tests/test_scanner.py tests/test_rules.py` for its fictional behavior checks. The rules path needs no model assets or optional dependencies. It produces findings for the shared renderer; review controls and export remain separate backlog tasks.

### Span resolution and automatic previews

See [rendering API](docs/span-rendering.md) for validated overlap groups, review conflicts, stable placeholders and original-position removal unions. Run `uv run --locked pytest -q tests/test_render.py` for fictional rendering checks, including actual rules-to-preview integration. Rendering requires no model assets or optional packages. A READY automatic preview still needs the future session/export gates.
