# Local runtime feasibility verification

This H04 record covers the real pinned runtimes on November 17, 2026. It accompanies the [manual setup](../README.md#manual-local-model-setup), [probe procedure](smoke-probes.md), and [curated summary](../runs/archive/local-runtime-feasibility/summary.json). Human H04 acceptance is outstanding. These are development probes, not a detector-accuracy comparison or a frozen experiment.

## Environment and provenance

- Apple M2 Max, 32 GB unified memory; macOS 26.6.2, arm64 CPython 3.11.15.
- Installed versions match `uv.lock`: Laya 0.4.31, llama-cpp-python 0.3.36, torch 2.15.0, transformers 5.22.2, huggingface-hub 2.4.0.
- General English Laya root revision: `e333cb7c823cd1787276228260f56d02fbf5180b`. Weight SHA-256: `891102d372688fc2a094dac56a384bc537b87c63f21f9f3dac0be2b7cbc8d86c`.
- Qwen3-4B Q4_K_M GGUF revision: `bc640142c66e1fdd12af0bd68f40445458f3869b`. Weight SHA-256: `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5`.
- Both models remain local. The seven English Laya files were verified against their pinned download metadata before copying into a dedicated runtime directory. Qwen's actual SHA-256 matches its pinned download metadata. Probe preflight and postflight rechecked the local inventories; model files were not modified.
- Amir's earlier smoke-label approval confirmation is represented by the local hash-bound approval assertion. Inputs, labels and policy match that assertion. No model outputs were inspected before approval. No held-out examples or labels were used, and no label-based accuracy scoring was performed.

The previous chat download command used a single-valued `--exclude` option incorrectly and fetched sibling files instead of the English root. Amir manually ran the corrected explicit-filename command; those downloaded files were then verified and copied locally. Existing sibling downloads and staging files were retained.

## Execution and network control

The existing `redact.smoke_probe` CLI was executed from the isolated H04 checkout with the existing locked Python environment. No production source, serializer, policy, schema or model settings were changed to turn an invalid response into a success.

Every full probe and backend diagnostic ran in a new process under this macOS profile:

```sh
/usr/bin/sandbox-exec -p '(version 1)(allow default)(deny network*)' <python> -m redact.smoke_probe run <probe arguments>
```

This line describes the execution envelope; replace the placeholders with the interpreter and arguments from the [probe commands](../README.md#manual-local-model-setup). A loopback connection attempt under the profile failed with EPERM; both backend diagnostics repeated that check inside their own processes. The runtime also sets offline/telemetry environment flags before optional imports. `USE_TF=0` was supplied for Laya.

The first probes already had networking denied. Each model then loaded again and repeated the same set in another fresh network-denied process. This demonstrates local process restart with direct socket access blocked; it is not a whole-host traffic capture, Wi-Fi disconnect or OS reboot. The later H09 client/server traffic and UI privacy checks remain separate.

## Results

| Model and run | Attempted decisions | Passed response validation | Validation errors | Initial load (s) | Total (s) | Peak process RSS (bytes) |
| --- | --- | --- | --- | --- | --- | --- |
| Laya, first | 25 | 25 | 0 | 17.989 | 37.390 | 2,938,175,488 |
| Laya, fresh restart | 25 | 25 | 0 | 6.917 | 24.988 | 2,935,046,144 |
| Qwen, first | 20 | 10 | 10 | 8.579 | 63.689 | 3,427,581,952 |
| Qwen, fresh restart | 20 | 10 | 10 | 0.791 | 55.703 | 3,456,385,024 |

Laya operates on 25 hand-selected candidates across the 19 nonempty-candidate prompts. Its clean prompt is explicitly `SKIPPED_NO_CANDIDATES`; this probe does not establish the later adapter's clean-input behavior or scanner coverage. Qwen receives all 20 original prompts and discovers its own quotations. These different attempt counts follow the two preliminary probe designs.

Timing includes prefill/inference and first-inference warmup; OS file caches were not cleared between processes. These are not the later controlled warm latency measurements. Peak process RSS is not total unified/GPU memory.

### Laya

- Both probes ended COMPLETE with exit 0. All 25 decisions were typed `choice` answers with known actions; both runs returned 24 KEEP and one REVIEW. Identical actions repeated for all 25 candidates. These frequencies are model outcomes, not accepted labels or evidence of useful redaction accuracy.
- Actual reported input usage was 2,513–2,569 tokens, with 2,460–2,516 state tokens. Every decision reported `truncated=false`, zero dropped state tokens and no truncated questions. The explicit probe budgets were `max_len=4096`, `head_max_len=192`.
- The checkpoint's configuration default is 512 tokens and its tokenizer reports 8,192. The successful 4,096-budget smoke run does not establish a universal input envelope; retain the measured usage and establish final limits on development data in H09.
- All full-run records reported `mps`. A separate real representative prediction confirmed model parameters on `mps:0`, an installed eager backend, and available/built MPS. CPU fallback counters were zero before and after that representative call; no fallback reason was recorded. That diagnostic measured 1,688,613,632 current allocated MPS bytes and 2,156,527,616 driver allocated bytes. It did not instrument fallback counters for every full-run request.
- The runtime warned that the checkpoint's `choice:11+` temperature, approximately 0.10058, was clamped to 0.5 in memory. The probes use three choices; no confidence-calibration claims or confidence-based action gates are made. Asset postflight hashes still matched.

### Qwen

- Both probes ended COMPLETE_WITH_ERRORS with exit 1. Every response was a JSON object with finish reason `stop`; none reached the 512-token output limit. One valid empty-findings response was produced for the clean prompt.
- Ten prompts per run failed original-text grounding. Inspection of the retained raw responses found reported occurrence numbers greater than the actual literal-match count for those quotations. The error records remain INVALID_RESPONSE, with no partial findings substituted into the successful set. This is a model-output failure, not an asset-load or JSON-truncation failure.
- Actual prompt usage was 2,196–2,219 tokens and completion usage was 6–130 tokens, and the prompt plus the full 512-token output allowance fits within the requested 4,096-token context. All 20 response contents, including invalid outputs, repeated exactly after the fresh restart.
- A separate native diagnostic confirmed the Apple M2 Max Metal device, 37/37 layers offloaded, a 2,375.92 MiB Metal weight buffer and a 576 MiB Metal KV buffer. Some CPU-side work/buffers remain; this is evidence of Metal offload, not a claim that every operation executes on the GPU.
- The embedded GGUF template SHA-256 is `57f1fd00f0013a2be96aa79b857391f27e23df5b5f847072b524c897e24d0361`. The native runtime selected `chat_template.default`. Rendering that template for the supplied messages ends with `<|im_start|>assistant\n`; the system message includes `/no_think`. The stock probe does not explicitly pass the template's `enable_thinking=False` variable, so its empty-think generation suffix is absent. No thinking tags appeared in the recorded responses; full internal thinking suppression is not established. Freeze the actual template behavior during A08/H09 rather than assuming the instruction changes it.

## Evidence and handoff

The [curated JSON summary](../runs/archive/local-runtime-feasibility/summary.json) contains exact model-file hashes, fixture/policy/probe-code hashes, settings, measurements and hashes of the raw run files. Full raw responses, console logs, rendered-prompt hashes, approval and machine-local inventories stay in ignored local files. No model bytes, private prompts, credentials or machine hardware identifiers are in this record.

Local evidence filenames are `laya-mps-netblocked-first.jsonl`, `laya-mps-netblocked-restart.jsonl`, `qwen-metal-netblocked-first.jsonl`, and `qwen-metal-netblocked-restart.jsonl`, under `runs/local-smoke/`. Backend/rendering diagnostics are retained beside them. These are feasibility records, not the A14 frozen archive format.

Amir must review and accept the actual runtime evidence. A07 can use the observed Laya response shape and usage fields; A08 must preserve Qwen grounding errors and make occurrence semantics clear in its development serializer. Shared preview/export acceptance, scanner coverage, benchmark accuracy, final token limits and H09 traffic checks remain outstanding. Do not silently switch checkpoints, repair model quotations, replace failures with rules, or mark H04 DONE from unit tests alone.
