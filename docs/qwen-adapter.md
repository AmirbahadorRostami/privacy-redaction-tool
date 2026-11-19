# Local Qwen adapter

A08 runs Qwen3-4B over the entire original prompt. The adapter sends the versioned policy and the JSON-encoded text through the H04 prompt and four-field findings schema. Literal role delimiters and the pinned tool and thinking markers in user text are JSON-escaped so the GGUF tokenizer treats them as data. Decoding the JSON still yields the original text.

## Calling the adapter

Create a `redact.qwen_runtime.LocalQwenRuntime(model_path, assets_path)` using the [manual local model setup](../README.md#manual-local-model-setup). Reuse the runtime for serial requests and call `close()` when finished. Create a `DetectorConfig` with detector configuration ID `qwen`, revision `redact.detectors.qwen.QWEN_REVISION`, and the selected policy's ID and revision. Call `redact.detectors.qwen.detect(text, policy, config, input_revision=revision, runtime=runtime)` and pass its returned `Detection` through shared validation and rendering.

Each quotation is located by its one-based literal occurrence, including overlapping matches, in the exact original text. Offsets are Python Unicode code points with an exclusive end. Invalid evidence anywhere makes the attempt `ERROR` with zero findings. A `COMPLETE` response with an empty array is valid. The Qwen schema represents `REDACT` and `REVIEW` explicitly and represents kept text by omission.

Call `review_context(text, detection, input_revision=revision, config=config)` when context is needed for an active preview. It checks source identity and returns exact sentence slices keyed by finding ID, or `None` for a detector error. Render and score from the finding offsets. Keep the derived text in session memory. Existing H04 parsed records still use their original JSON shape and may omit context.

## Pinned execution

| Setting | Value |
| --- | --- |
| Configuration revision | `qwen-v1` |
| Runtime | `llama-cpp-python 0.3.36` |
| Local model | Qwen3-4B Q4_K_M GGUF, revision `bc640142c66e1fdd12af0bd68f40445458f3869b` |
| Asset SHA-256 | `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5` |
| Embedded template SHA-256 | `57f1fd00f0013a2be96aa79b857391f27e23df5b5f847072b524c897e24d0361` |
| Decoding | Temperature 0, initial seed 0, strict JSON Schema grammar, 512 output tokens |
| Context | 4096 tokens with a maximum of 3584 formatted input tokens |
| GPU request | All layers, with an offload-capable SDK |

The runtime verifies the local inventory before and after loading. It counts tokens for the rendered template with the SDK's generation tokenization. Requests that exceed the budget return `TOKEN_LIMIT` before completion. A response finishing at the output cap returns `OUTPUT_LIMIT`. The application enforces the positive occurrence bound after decoding because the SDK grammar admits signed integers. The retained H04 template includes the `/no_think` instruction. Its rendering uses the pinned SDK's default template variables, so the instruction alone does not establish suppression of internal thinking.

Use `uv run --locked pytest -q tests/test_qwen.py tests/test_qwen_runtime.py tests/test_smoke_probe.py` for model-free tests. The task activity records real local verification. The three-detector preview, common input envelope, and application traffic/log checks belong to A10, H06 and H09.
