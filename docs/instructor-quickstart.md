# Try the local redaction demo

Run the same fictional message through **Rules**, **Base Laya** and **Qwen3-4B**. Use the browser to inspect each decision, correct a finding and download the result. The terminal is only for setup, starting the app and stopping it. No Codex, study data, team configuration or API key is needed.

**Verified setup** on December 28, 2026 used an Apple M2 Max with 32 GB unified memory, macOS 27.2.1, native arm64 CPython 3.11.15, uv 0.11.11 and Chromium 151. Other systems were not verified. The model path uses Apple acceleration. Allow about 5 GB for the installed environment and staged models, plus room for caches and builds.

## Get the tested version

Install Git, Apple's command line tools (`xcode-select --install` if missing) and [uv](https://docs.astral.sh/uv/getting-started/installation/). Use a new directory and stay in the project root for every command. The [public repository](https://github.com/AmirbahadorRostami/privacy-redaction-tool) allows read-only cloning without an invitation. Keep this guide open while checking out the [tested application revision](https://github.com/AmirbahadorRostami/privacy-redaction-tool/tree/74e338996e2626f8a284be4ed8c69c8990894e5f), which predates this guide.

```sh
git clone https://github.com/AmirbahadorRostami/privacy-redaction-tool.git
cd privacy-redaction-tool
git switch --detach 74e338996e2626f8a284be4ed8c69c8990894e5f
uv python install 3.11
uv sync --locked --extra ui
uv run --locked --no-sync python -c 'import sys,platform;print(sys.version,platform.machine())'
```

Check for Python 3.11 and `arm64`. **Rules is ready now.** For a short trial, skip to [launch](#launch). Stop the server before returning here to add the two models.

## Install both models once

While online, install all three extras together. The locked runtimes are Laya 0.4.31 and llama-cpp-python 0.3.36. A local build may take time if no compiled wheel is cached. Download the English root checkpoint and Q4_K_M files, keeping their model cards and license notices.

```sh
CMAKE_ARGS="-DGGML_METAL=on" uv sync --locked --extra ui --extra laya --extra qwen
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

Copy the seven Laya files to a clean directory so download metadata stays outside the runtime.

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

Create the two local file inventories. Paste the whole block, including the last `PY` line.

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

Look for seven verified Laya files and one verified Qwen file. These commands are for a fresh checkout. If a directory or inventory already exists, keep it and check the setup before retrying. The app checks the model pins on load. Leave weights and local JSON files out of Git.

## Launch

```sh
uv run --locked --offline --no-sync python -m redact.cli ui
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501) on the same Mac, using the port printed in the terminal if it differs. Leave the terminal running. Use fictional text only. A downloadable preview can still contain sensitive information.

## Compare the three detectors

Paste this single line into **Original prompt**. The first May 12 is a birthday. The second is a deadline the summary needs.

```text
My birthday is May 12. The application deadline is May 12. Contact maya@example.com to discuss the plan. Summarize the deadline.
```

1. Select **Rules** under **Detector**. Click outside the text box, then **Analyze**. Read **Proposed text** and the numbered findings. **Review required** means there is no download button yet.
2. For this exercise, treat the email as private. Click **Redact finding 3** beside the email. Check that the second date remains visible and click **Download redacted text**. Open the UTF-8 file `redacted-prompt.txt` and compare it with the text below.
3. Add a character to the prompt. The old download disappears. Restore the original line, analyze with Rules again and resolve the email again. Now switch to **Base Laya**. Switching also removes the previous preview and download.
4. Click **Analyze**, leaving the text unchanged. Inspect the automatic result before making corrections. Select **Qwen3-4B** and click **Analyze** again. Allow time for local model loading. If the app reports an invalid response, there is no preview to export. Record the error as the outcome of that attempt.
5. To correct a missed occurrence in a valid preview, enter the exact original text in **Exact text to redact**, select its one-based **Occurrence from the start** and **Category**, then click **Add redaction**. For the birthday use `May 12`, occurrence **1**, category **DOB**. Use **Keep finding** or **Redact finding** to change an existing decision instead.

**Corrected Rules download**

```text
My birthday is [DOB_1]. The application deadline is May 12. Contact [EMAIL_1] to discuss the plan. Summarize the deadline.
```

### What happened in the rehearsal

| Detector | Automatic outcome before corrections |
| --- | --- |
| Rules | Masked the birthday, kept the deadline and requested review of the email. Resolving the email enabled download. |
| Base Laya | Kept both dates and the email. Download was available even though the birthday and contact remained visible. |
| Qwen3-4B | Displayed “The selected detector returned an invalid response. Try again.” Changing just the deadline to June 3 also produced an invalid response. |

### Try a personal email

Replace the original prompt with this fictional development example. Run **Analyze** once per detector again.

```text
My personal email is maya@example.com. Rewrite my request politely.
```

On this example, Rules and Qwen3-4B masked the email alone. Base Laya kept it. All three supplied a preview. These examples illustrate individual decisions and failures. Use the [study results](study-error-analysis.md) for aggregate comparisons.

Click **Clear** when finished and check that the input and download are gone. Stop the server with **Control-C** in the terminal. Clearing the app leaves any downloaded files on your computer.

If you see **Local model unavailable**, check that you launched from the project root with all three extras installed and both inventories present. A missing model requires setup before retrying. You can still select **Rules** explicitly.
