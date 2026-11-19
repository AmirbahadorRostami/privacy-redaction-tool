# Base Laya detector adapter

A07 connects the unchanged [shared scanner](scanner-rules.md) to the pinned general-English Laya checkpoint. Rules and Laya discover identical candidates. Qwen's independent discovery, the UI, export controls and scoring remain separate tasks. [H04's runtime findings](runtime-study-handoff.md) describe the feasibility evidence and study limits.

## Local setup and API

Use the [manual model setup](../README.md#manual-local-model-setup). Install the locked optional Laya runtime and retain the seven-file English root and matching local inventory. No package installation or model download occurs in the adapter. Pin `laya==0.4.31`, English revision `e333cb7c823cd1787276228260f56d02fbf5180b` and all seven SHA-256s in `redact.laya_runtime.PINNED_SHA256`. The separate typed-decisions checkpoint is not the baseline. Missing/changed assets or incompatible SDK fail closed.

```python
from redact.contracts import DetectorConfig, validate
from redact.detectors.laya import LAYA_REVISION, detect
from redact.laya_runtime import LocalLayaRuntime
from redact.policy import load_policy
from redact.render import preview

policy = load_policy('config/privacy-policy-v1.0.json')
config = DetectorConfig('laya-base-mps-4096-192', LAYA_REVISION,
                        policy.policy_id, policy.revision)
runtime = LocalLayaRuntime('/absolute/path/to/model-assets/laya-english',
                           '/absolute/path/to/config/local.laya-assets.json', device='mps')
text = 'My birthday is May 12. The deadline is June 3.'
detection = detect(text, policy, config, input_revision='input-1', runtime=runtime,
                   max_len=4096, head_max_len=192)
validated = validate(text, detection, input_revision='input-1', config=config)
automatic_preview = preview(text, validated, input_revision='input-1', config=config)
```

Reuse one runtime instance for serial requests. Construction/import needs no model SDK or files; the first nonempty candidate request loads verified local assets with the eager backend. `device='cpu'` is an explicit alternative. Check the live device before and after every prediction and compare the pinned SDK's CPU-fallback counter across the call. If its internal memory-error handler retries on CPU and restores MPS afterward, discard that result and return RUNTIME_UNAVAILABLE. The adapter does not use such a result under an MPS configuration or reset SDK fallback history. Bind runtime limits/device/assets to a distinct configuration ID and record them in the future A14 run manifest; `LAYA_REVISION` identifies adapter behavior. The v1 adapter supports the approved v1.0 policy identity, instructions and categories. A changed policy requires a new supported configuration/source revision.

## Decisions, offsets and limits

`serialize_candidate(text, candidate, policy)` is reusable for future training export. It retains the H04 payload exactly: original text, candidate start/end/category/exact substring, a marked copy, policy instructions and the fixed REDACT/KEEP/REVIEW question. Original bounds are Python Unicode code points. No normalization, global replacement, evaluation labels, reasons or external candidate lists enter `detect`. The selected occurrence is identified by explicit offsets even when source text contains marker-looking literals. Marker text or embedded instructions can still influence model decisions; this is not a prompt-injection immunity claim.

Every candidate gets the model's validated action, original scanner ID/category/offsets and scanner/adapter origin. Scores are left unset: there is no confidence threshold, abstention repair, rules fallback or category reassignment. Wrong but schema-valid actions remain outcomes. An empty scanner result yields COMPLETE with no findings and no model load; it does not establish that the text contains no sensitive information.

Reject more than 1,200 original characters before runtime access. Before the first model forward, preflight **all** candidate payloads with the real pinned tokenizer/sequence builder. Compare configured and uncapped token sequences to catch lost question instructions, option text or state tokens; reject collapsed/missing choices. This intentionally uses the exact pinned SDK's private `_to_internal` and `_encode_state` APIs; upgrading the SDK requires source review and real integration verification. The response's usage/truncation metadata is independently checked after inference. No truncated prediction is accepted. The 4,096/192 defaults are development settings, not the final H09/H10 common envelope.

## Failure and privacy behavior

| Error code | Meaning |
| --- | --- |
| CONFIGURATION_MISMATCH | Configuration and policy identity differ. |
| UNSUPPORTED_CONFIGURATION / UNSUPPORTED_POLICY | Adapter or approved policy pin/instructions are unsupported. |
| INVALID_LIMITS / INPUT_TOO_LONG | Invalid token settings or original character envelope exceeded. |
| RUNTIME_UNAVAILABLE | Missing/incompatible SDK, assets, local load/token API, changed device or per-request CPU retry. |
| TOKEN_LIMIT | Preflight overflow, option collapse or reported truncation. |
| INVALID_RESPONSE | Missing/malformed usage or an unknown/non-choice action. |
| INFERENCE_ERROR | Other runtime failure, with third-party details discarded. |

Every operational error is a shared ERROR Detection with **zero findings**, including failure after earlier successful decisions. Caller errors that cannot form a valid record (bad types/UTF-8/revision/diagnostic container) raise sanitized ContractError. Shared validation/rendering preserves ERROR gates. A07 does not implement manual correction or export authorization.

The adapter never writes prompts, mappings, raw answers or diagnostics to disk/logs. Serialized SDK scopes discard Python stdout/stderr in memory and temporarily suppress Python logging, restoring the previous logging state afterward. A process-wide reentrant lock serializes those scopes; the application remains single-user/one-active-inference. This scope is not a guarantee about native library output or whole-host behavior; H09 must check the actual interface's traffic and logs.

## Synthetic diagnostics

An explicit `diagnostics={}` argument is for approved synthetic development/batch callers. It is cleared each attempt and receives candidate counts by category, original candidate coordinates/origins, attempted decision count, valid actions or sanitized error codes, and overall status. It contains no quotations, source text, policy prose, labels, raw SDK response or exception text. Coordinate/action metadata can still be sensitive for real inputs: keep it in memory and follow A11/A14 authorization before any persistence. The Detection schema stays unchanged.

Counts report discovery and attempted decisions, **not recall or accuracy**. On a later error, diagnostic earlier actions remain diagnostic evidence only; the ERROR Detection has no partial findings. Candidate recall/conditional decision scoring requires a later evaluator-only label join.

## Verification

The model-free pytest suite uses controlled fakes only at the SDK boundary, including local filesystem inventories, failure paths and exact-budget decisions. Real integration is recorded separately in the [curated synthetic summary](../runs/archive/base-laya-adapter/summary.json); detailed machine-local evidence remains ignored. No benchmark held-out labels are used, and human H06/H09 acceptance is not established by A07 tests.

The pre-review fresh network-denied arm64 Python 3.11.15/MPS run completed all 20 approved development prompts using **25 actual scanner candidates**, covering all five categories. Laya returned 24 KEEP and 1 REVIEW; previews were 19 READY and 1 REVIEW_REQUIRED. These poor-but-valid actions are retained without quality claims. A clean call completed before model load. A 64-token negative request returned TOKEN_LIMIT with zero observed model forwards. The final run took 17.31 seconds including lazy load, with process peak RSS 2,940,977,152 bytes; this is not a controlled warm timing result. Initial and final runs yielded identical findings/preview statuses. Both seven-file inventories passed pre/postflight. Detailed local evidence and verification-script hashes are retained with the curated summary.

Full locked model-free suite after the review fix: **393 passed, no skips**, including 70 adapter/runtime tests. The real checks above are separate from those fake-boundary tests. No human H06/H09 acceptance, held-out result or optional-training feasibility is inferred.

Independent review found that the SDK can restore its MPS flag after an internal CPU retry. The adapter now checks live device and CPU-fallback counter before/after **every** prediction. Six focused regressions cover restored/permanent demotion, invalid observability and a later-candidate retry that discards earlier successful findings. A controlled one-shot memory exception at the real model's second forward is used to verify this failure path; it does not allocate an oversized input or alter model assets. The curated summary records the final ordinary run and actual fallback-negative outcome separately. Agent review and this diagnostic fault are not human hardware/quality acceptance.

After the fix, the real network-denied run again completed all20 prompts/25 scanner decisions with unchanged actions/previews and zero ordinary CPU fallbacks (17.53 seconds including load). The controlled second-candidate fault observed MPS:0 → MPS:0 → CPU, fallback count0→1 and restored MPS, while the adapter returned ERROR/RUNTIME_UNAVAILABLE with zero findings and2 attempted decisions. The first candidate's action remained only in opt-in synthetic diagnostics. Asset pre/postflight passed; source/evidence/script hashes are in the updated summary. Peak process RSS2,938,290,176 bytes includes the diagnostic fault and is not total unified/GPU memory.
