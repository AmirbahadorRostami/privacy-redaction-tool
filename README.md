# Privacy redaction tool

A local Python tool for comparing three privacy detectors while preserving useful prompt details: deterministic rules, a Laya decision model, and Qwen3-4B. The repository supplies the Python foundation, shared validated records, a versioned policy loader, a deterministic scanner/rules baseline and shared automatic preview rendering. The [base Laya adapter](docs/base-laya-adapter.md) uses shared-scanner candidates. The [Qwen adapter](docs/qwen-adapter.md) discovers passages independently and grounds exact quotations in the original input. Both use pinned local models.

The next phase is a [privacy-specific Laya experiment](docs/high-level-design.md#privacy-specific-laya). It will compare the same checkpoint before and after training on scanner candidates. The [three-detector study](docs/study-error-analysis.md) stays frozen. Trained checkpoints are planned for offline comparison only.

**For instructors** · [Run the local demo](docs/instructor-quickstart.md) from a clean checkout, compare all three detectors and verify the downloaded text. You can try Rules before downloading any models.

## Project documents

- [Proposal](docs/proposal.docx): research question, scope, and deliverables.
- [High-level design](docs/high-level-design.md): detector contracts, privacy controls, rendering, and evaluation.
- [Implementation plan](docs/implementation-plan.md) for data preparation, training, verification and evaluation.
- [Active backlog](docs/project-backlog.md) for Laya tasks, human decisions and the H16 handoff.
- [Archived core backlog](docs/core-project-backlog.md) for the original tasks, decisions and evidence.
- [Privacy policy](docs/privacy-policy.md): detector and annotation rules, version 1.0 approved by Rohan and Amir and merged in PR #5.
- [Dataset research](docs/dataset-research.md): source selection, annotations, split integrity, and optional training.

Documents use descriptive filenames without numeric prefixes.

See the [base Laya adapter API](docs/base-laya-adapter.md) for lazy local loading, token limits, shared preview integration and synthetic diagnostics.

## Development

Read [AGENTS.md](AGENTS.md) before taking a task. Each implementation agent owns a task-specific branch and worktree, updates the backlog throughout the task, develops with test-first cycles, and opens a PR against `main`. A new agent reviews in a separate worktree. Changes return to the implementer until no review requests remain; a human then reviews and merges. After a confirmed merge, remove the task's remote branch and clean up worktrees and local branches according to AGENTS.md. Chat-attached local worktrees and their checked-out branches may remain. A status-only closeout PR records completion.

The target is arm64 Python 3.11 on an M2 Max. Confirmed leads: Amir (runtime), Rohan (data and policy), and Amerta (evaluation).

### Set up and test

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run from the repository root:

```sh
uv python install 3.11
uv sync --locked
uv run --locked python -c "import platform, sys; print(sys.version); print(platform.machine())"
uv run --locked pytest
```

The interpreter must report Python 3.11 and `arm64` on the study Mac. `.python-version` selects the 3.11 series; record its exact patch version in study manifests. The dev group installs pytest, build and jsonschema. Tests currently check the asset inventory schema, including missing provenance and malformed hashes. Shared record and policy-loader checks also cover Unicode offsets, repeated occurrences and stale revisions. Use the [shared smoke command](#shared-smoke-preview) to see automatic previews on the fictional development set.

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

### Manual local model setup

Each person running a model must install the optional runtime and download the model files on their own machine. Model weights stay under the ignored `model-assets/` directory (or outside the checkout). They are not distributed through GitHub, Git LFS, the Python package, or an automatic application-startup download. The rules-only path needs neither model.

Only source code, instructions, the dependency lockfile, and deliberately reviewed provenance/configuration belong in Git. Machine-specific inventories and approval records use ignored `config/local.*` files; local probe output uses ignored `runs/local-smoke/`. Never use `git add -f` to include model assets.

1. **Install the locked runtimes while online.** From the repository root, on arm64 Python 3.11:

   ```sh
   uv python install 3.11
   CMAKE_ARGS="-DGGML_METAL=on" uv sync --locked --extra laya --extra qwen
   uv run --locked --no-sync python -c "import platform, sys; print(sys.version); print(platform.machine())"
   ```

   The architecture must be `arm64` on the study Mac. If compilation reports missing Apple developer tools, install them with `xcode-select --install`, finish installation, then retry. Request both extras together so a later sync does not remove the other runtime. These commands install software; runtime compatibility and actual acceleration remain H04 checks.

2. **Download the pinned files explicitly.** These are the H04 setup candidates; they are not yet frozen or accepted runtime configurations. Both upstream model cards declare Apache-2.0 licensing. Retain the downloaded model cards and Qwen license notice locally.

   | Detector | Upstream model | Immutable revision | Local runtime path |
   | --- | --- | --- | --- |
   | Base Laya | [convaiinnovations/laya](https://huggingface.co/convaiinnovations/laya) — English checkpoint at the repository root | `e333cb7c823cd1787276228260f56d02fbf5180b` | `model-assets/laya-english/` |
   | Qwen | [Qwen/Qwen3-4B-GGUF](https://huggingface.co/Qwen/Qwen3-4B-GGUF) — Q4_K_M | `bc640142c66e1fdd12af0bd68f40445458f3869b` | `model-assets/qwen/Qwen3-4B-Q4_K_M.gguf` |

   The `hf` executable is supplied by the locked Laya dependencies. Explicit filenames avoid downloading sibling checkpoints or relying on CLI glob-option syntax. Download Laya into a staging folder first:

   ```sh
   .venv/bin/hf download convaiinnovations/laya \
     model.safetensors rl_agent_config.json config.json \
     encoder/config.json tokenizer/tokenizer.json tokenizer/tokenizer_config.json README.md \
     --revision e333cb7c823cd1787276228260f56d02fbf5180b \
     --local-dir model-assets/downloads/laya

   .venv/bin/hf download Qwen/Qwen3-4B-GGUF \
     Qwen3-4B-Q4_K_M.gguf LICENSE README.md \
     --revision bc640142c66e1fdd12af0bd68f40445458f3869b \
     --local-dir model-assets/qwen
   ```

   The Laya root checkpoint already supports typed `choice` questions. The bundled `typed-decisions/` folder is a separate fine-tuned checkpoint and is not the selected baseline. Downloading only that folder does not install the English root checkpoint.

3. **Prepare a dedicated Laya runtime directory.** Use a new directory for a different revision; preserve existing downloads. For this setup, `model-assets/laya-english/` must not already exist. This copy step keeps Hugging Face download metadata out of the runtime directory, where the probe inventories every file.

   ```sh
   mkdir model-assets/laya-english && \
     mkdir model-assets/laya-english/encoder model-assets/laya-english/tokenizer && \
     cp model-assets/downloads/laya/model.safetensors \
        model-assets/downloads/laya/rl_agent_config.json \
        model-assets/downloads/laya/config.json \
        model-assets/downloads/laya/README.md model-assets/laya-english/ && \
     cp model-assets/downloads/laya/encoder/config.json model-assets/laya-english/encoder/ && \
     cp model-assets/downloads/laya/tokenizer/tokenizer.json \
        model-assets/downloads/laya/tokenizer/tokenizer_config.json model-assets/laya-english/tokenizer/
   ```

4. **Hash and inventory the local files.** Run this explicitly after the copies complete. It creates two local inventories, refuses to overwrite existing inventories, and runs the probe's existing asset preflight. It does not download or load a model. On repeat setup, inspect the existing inventories rather than overwriting evidence from earlier runs.

   ```sh
   uv run --locked --no-sync python - <<'PY'
   import hashlib
   import json
   from pathlib import Path
   from redact.smoke_probe import verify_assets

   setups = [
       ("laya", "convaiinnovations/laya", "e333cb7c823cd1787276228260f56d02fbf5180b",
        Path("model-assets/laya-english"), Path("config/local.laya-assets.json")),
       ("qwen", "Qwen/Qwen3-4B-GGUF", "bc640142c66e1fdd12af0bd68f40445458f3869b",
        Path("model-assets/qwen/Qwen3-4B-Q4_K_M.gguf"), Path("config/local.qwen-assets.json")),
   ]
   for detector, repo, revision, model, output in setups:
       root = model if detector == "laya" else model.parent
       files = sorted(root.rglob("*")) if detector == "laya" else [model]
       assets = []
       for path in files:
           if path.is_symlink():
               raise ValueError("Use regular local files, not symlinks")
           if not path.is_file():
               continue
           relative = path.relative_to(root).as_posix()
           with path.open("rb") as stream:
               digest = hashlib.file_digest(stream, "sha256").hexdigest()
           assets.append({
               "asset_id": f"{detector}:{relative}", "kind": "model",
               "source": f"https://huggingface.co/{repo}/resolve/{revision}/{relative}",
               "revision": revision, "filename": relative,
               "license": "Apache-2.0", "sha256": digest,
           })
       with output.open("x", encoding="utf-8") as stream:
           json.dump({"schema_version": "1", "assets": assets}, stream, indent=2)
           stream.write("\n")
       verify_assets(output, model, detector)
       print(f"{detector}: verified {len(assets)} inventoried files")
   PY
   ```

   The inventory records the selected upstream revision and hashes of your actual local bytes. Preflight detects later local changes; it does not independently authenticate the recorded source/license. Preserve setup provenance and verify hashes again before a frozen run. Laya runtime changes to tokenizer/configuration files will fail the post-run hash check; investigate and document them rather than silently regenerating the inventory.

5. **Run the fictional development probes.** First obtain and record the required human smoke-label approval, bound to the exact input, labels and policy hashes, following [the approval procedure](docs/smoke-probes.md#human-approval-before-predictions). Approval is a separate local assertion; do not change the tracked label bundle's DRAFT metadata to bypass it. An approval record is not supplied to new collaborators automatically.

   ```sh
   mkdir -p runs/local-smoke
   uv run --locked --no-sync python -m redact.smoke_probe run \
     --detector laya --model "$(pwd)/model-assets/laya-english" \
     --assets config/local.laya-assets.json --approval config/local.smoke-approval.json \
     --device mps --max-len 4096 --head-max-len 192 \
     --output runs/local-smoke/laya-mps.jsonl

   uv run --locked --no-sync python -m redact.smoke_probe run \
     --detector qwen --model "$(pwd)/model-assets/qwen/Qwen3-4B-Q4_K_M.gguf" \
     --assets config/local.qwen-assets.json --approval config/local.smoke-approval.json \
     --n-gpu-layers -1 --n-ctx 4096 --max-tokens 512 \
     --output runs/local-smoke/qwen-metal.jsonl
   ```

   These token limits are proposed probe settings, not a measured supported envelope. Output files are never overwritten: choose a new filename for every rerun. Inspect response shape, token budgets/truncation, errors, actual backend, load time and memory; a zero exit status establishes structural checks, not accuracy or H04 acceptance. CPU retries must be explicit (`--device cpu` or `--n-gpu-layers 0`) and use separate output names. See [probe evidence and exit statuses](docs/smoke-probes.md#evidence-and-exit-statuses).

6. **Verify the offline restart and Git boundary.** After setup, stop the model processes, block outbound networking, start fresh processes, and repeat both probes with new output filenames. Do not run dependency installation or download commands during this check. Record the actual networking control used, backend/fallback, measurements and failures for Amir's H04 acceptance. Probe offline environment flags alone do not prove network isolation.

   Before committing any setup-related documentation or configuration, check:

   ```sh
   git check-ignore model-assets/laya-english/model.safetensors \
     model-assets/qwen/Qwen3-4B-Q4_K_M.gguf \
     config/local.laya-assets.json config/local.qwen-assets.json
   git ls-files '*.gguf' '*.safetensors' '*.pt' '*.pth' model-assets/ models/ checkpoints/
   git diff --cached --stat
   ```

   The first command should list all four ignored paths; the second should print nothing. Inspect the staged diff and commit only intended source/documentation/configuration. Ignore rules do not remove files already tracked by Git. Missing assets are a setup error; do not add automatic downloads or silently replace a requested model with rules.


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

See [configuration guidance](config/README.md) for asset revision, license and SHA-256 fields. `config/assets.json` is empty until assets are acquired and verified. Keep large files in ignored `model-assets/` or outside the repository. The [repository map](docs/implementation-plan.md#repository-map) identifies existing modules and planned additions.

Keep model weights, real private data, secrets, and local run output outside version control. Reviewed fictional fixtures and curated synthetic evidence belong in Git. `.gitignore` permits intentionally archived synthetic results under `runs/archive/`.

The workflow is repository guidance. GitHub branch protection and required human reviews must also be configured in repository settings to enforce them server-side.

See [shared contracts](docs/shared-contracts.md) for record fields, validation APIs and policy revision pinning. The loader and contracts require no third-party runtime packages.

### Development smoke probes

A03 supplies 20 fictional prompts, separate proposed labels and standalone local Laya/Qwen probe commands. Validate without models using `uv run --locked python -m redact.smoke_probe validate`. Follow [smoke probe instructions](docs/smoke-probes.md) for Rohan label review, local asset inventory and H04 runtime checks. Model compatibility and human label approval are not established by agent tests.

The [local runtime feasibility record](docs/local-runtime-verification.md) reports actual H04 probes and their limitations; it does not establish detector accuracy or human acceptance. Validated Qwen findings also include [code-derived per-finding sentence context](docs/finding-context.md) for review. The [runtime/study handoff](docs/runtime-study-handoff.md) records the merged H04 findings, retained architecture, two unresolved Qwen occurrence errors and boundaries for later adapters, human presentation and evaluation.

### Scanner and rules baseline

See [scanner and rules API](docs/scanner-rules.md) for candidate discovery, occurrence-specific decisions, supported formats, exact policy/configuration pins and error boundaries. Run `uv run --locked pytest -q tests/test_scanner.py tests/test_rules.py` for its fictional behavior checks. The rules path needs no model assets or optional dependencies. It produces findings for the shared renderer.

### Span resolution and automatic previews

See [rendering API](docs/span-rendering.md) for validated overlap groups, review conflicts, stable placeholders and original-position removal unions. Run `uv run --locked pytest -q tests/test_render.py` for fictional rendering checks, including actual rules-to-preview integration. Rendering requires no model assets or optional packages. The interactive session checks the current preview before export.

### Local Streamlit preview

Install the locked UI extra while online, then launch from the repository root. The prompt-field safeguard uses the locked Streamlit 1.67 release.

```sh
uv sync --locked --extra ui
uv run --locked --offline --no-sync python -m redact.cli ui
```

Open `http://127.0.0.1:8501`. Paste a prompt, choose a detector, and select **Analyze**. The launcher binds Streamlit to loopback, disables usage reporting, and sets the model libraries to offline mode before startup. The app stores the prompt and preview in browser and server session memory. The prompt and exact quotation fields disable native spellcheck. For private text, use a browser profile with cloud input aids and extensions disabled. [Chrome spell check settings](https://support.google.com/chrome/answer/12027911?hl=en-GB).

Use **Keep finding** or **Redact finding** to resolve or change the proposed action for a highlighted span. Overlapping findings share one decision. To mask a missed span, enter its exact text, its one-based occurrence from the start of the original prompt, and its category, then select **Add redaction**. Exact matches are case-sensitive and can overlap.

Select **Download redacted text** to save the current preview as a UTF-8 text file. The download is available after all findings are resolved. Changing the prompt or detector invalidates the preview. **Clear** removes the prompt, findings, corrections, and preview from the session.

Rules run with the UI extra alone. To use the models, follow [manual local model setup](#manual-local-model-setup) and include `--extra ui` when syncing the selected model extras. The app reads the pinned files and local inventories from the paths in those instructions. Missing or invalid assets give an error for the selected detector.

#### H09 offline privacy check

1. Finish dependency and model setup and stop the app. Configure an outbound network control to block non-loopback connections, permit loopback, and record allowed and denied attempts by process. If the control lacks event logs, use a process-aware connection trace alongside it. Start recording before launch. Use a fresh browser profile with extensions and cloud input aids disabled, and open its Network panel before navigating.
2. Restart with the launch command above and capture server stdout and stderr to an ignored local log, for example `python -m redact.cli ui > runs/a11-privacy.log 2>&1` with the prepared environment active. Use `lsof -nP -iTCP:8501 -sTCP:LISTEN` to check that the listener is `127.0.0.1:8501`. Verify that page requests and the WebSocket target loopback. Inspect the prompt field in Elements and verify `spellcheck="false"` before typing and after reload. Review allowed and denied outbound connection events for both the server and browser processes, including any model subprocesses.
3. Paste the [fictional sentinel](data/smoke/privacy-sentinel.txt). Run Rules and confirm the private email is masked and the workshop code survives. Repeat with each installed model and record the preview or sanitized failure for that detector. Use an ambiguous date such as “The date is May 12.” to check that unresolved review blocks download. Resolve the finding using the keyboard, download the current preview, then edit the prompt and verify the previous result and export are unavailable. Check that **Clear** empties the prompt and corrections.
4. In a separate checkout with the UI dependencies installed and the local model inventory absent, repeat the launch and submit the same sentinel using **Base Laya**. Confirm the app shows a local model error, preserves the entered prompt, and clears the proposed text. Check browser Network and Console and the server logs on both paths for `PRIVACY_A11_FICTIONAL` and `ava.private@example.invalid`. The loopback WebSocket carries the prompt as part of normal app operation. Check for either string in diagnostic output or in requests to other origins.
5. Stop both processes. Record the exact revision, runtime pins, listener address, network control and its logging coverage, preview outcomes, and log-check results with H09 evidence. Record browser-page requests and process-level connection attempts separately. Include any limits of the connection evidence.

### Shared smoke preview

From the repository root, preview one of the fictional development prompts with the rules baseline:

```sh
uv run --locked python -m redact.cli smoke --detector rules --prompt-id smoke-17
```

After [setting up the pinned local models and inventories](#manual-local-model-setup), run the same prompt through either model:

```sh
uv run --locked --no-sync python -m redact.cli smoke --detector laya-base --prompt-id smoke-17 \
  --model model-assets/laya-english --assets config/local.laya-assets.json
uv run --locked --no-sync python -m redact.cli smoke --detector qwen --prompt-id smoke-17 \
  --model model-assets/qwen/Qwen3-4B-Q4_K_M.gguf --assets config/local.qwen-assets.json
```

The smoke command prints the fictional original and proposed text, detector and configuration, original Unicode span offsets, and review or error status. Qwen's derived context is keyed separately by finding ID. To test Laya on CPU, pass `--device cpu`. That run is recorded as `laya-base-cpu`. Use fictional fixtures for this console output. An attempt with status `ERROR` has null proposed text and exits 1. Invalid command arguments or unreadable fixture or policy files exit 2. A preview that needs review is displayed with its unresolved IDs and exits 0.

Other callers can use `redact.pipeline.make_config(detector_id, policy)` with `redact.pipeline.analyze(text, policy, config, detector_id=detector_id, input_revision=revision, runtime=runtime)`. The latter returns the shared `Detection` and `Preview` records, including the removed original positions for scoring. Pass a pinned local runtime for the selected model and reuse it for serial requests. The shared entry point enforces the scanner's 1,200-character limit across all three detectors. Model runtimes also enforce their own token budgets.

### Reproduce the frozen comparison and prepare the hand-in

Use the [offline reproduction guide](docs/reproduction-guide.md) to prepare the
frozen checkout, verify the accepted archives and replay the H15 subset on the
study Mac. The guide includes the asset manifest, attribution and the
[completed H15 scoring comparison](docs/reproduction-guide.md#recorded-h15-result). Use the
[technical report template](docs/technical-report-template.md) and
[demonstration checklist](docs/demonstration-checklist.md) for the submission.

### Batch evaluation and timing

The [batch run guide](runs/README.md) covers input-only evaluation, serial timing,
archive verification, and the shared records used for scoring.
