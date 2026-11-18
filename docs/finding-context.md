# Code-derived finding context

The Qwen development probe adds `context: list[str]` to each validated finding in its `parsed` result. The strings are sentences extracted from the exact original input at the selected quotation occurrence. Qwen is not asked to generate them.

For this original input:

```text
My birthday is May 12. Her birthday is May 12.
```

The raw model finding still has the existing four fields:

```json
{"findings":[{"quote":"May 12","occurrence":2,"category":"DOB","action":"REDACT"}]}
```

After validation, the parsed output is:

```json
{"findings":[{"quote":"May 12","occurrence":2,"category":"DOB","action":"REDACT","context":["Her birthday is May 12."]}]}
```

Occurrence 1 would receive `My birthday is May 12.` instead. A quotation crossing multiple sentence boundaries receives every intersecting sentence in original order.

## Validation and consumer boundary

- Ground every raw quote/occurrence and validate every finding before returning any enriched result. The strict raw JSON schema is unchanged. Unexpected model-supplied context is rejected.
- Context never repairs an invalid occurrence, changes the quote/category/action, widens a redaction or establishes a correct policy decision. An invalid response still has `parsed: null` in its ERROR attempt; no partial context is returned.
- `raw_response` remains the untouched model response. Empty findings remain `{"findings":[]}`. Laya's typed-choice probe output and the shared immutable Finding/Detection contracts are unchanged.
- This is probe review metadata, ready for later A08/A10 integration; it does not implement the UI or export gates. Consumers must continue using validated original evidence spans for redaction and evaluation.
- Context can contain surrounding private text. Apply the existing in-memory/session and export restrictions, and keep interactive source out of logs. The persisted development evidence uses approved fictional inputs only.

## Sentence helper

`redact.context.sentence_context(text, start, end) -> list[str]` is standard-library-only. Bounds are a nonempty `[start, end)` range of original Python Unicode code points; invalid source/bounds raise sanitized ContractError messages. It performs no candidate discovery, model call, logging or file/network access.

Sentence boundaries use a deterministic English display heuristic: `.?!` with closing quotes/brackets followed by whitespace/end, or line breaks including CRLF and Unicode line/paragraph separators. Internal email/decimal/phone dots do not create boundaries. Common abbreviations and initials are protected. Semicolons remain within the sentence.

Only outer separator whitespace is trimmed. Interior characters, combining marks and punctuation are sliced directly from the original text without normalization. A grounded span consisting solely of inter-sentence separator whitespace can have an empty context array. Ambiguous abbreviations, initials and ellipses can be segmented differently from a human; the helper is not a linguistic or privacy classifier. Its boundaries affect display metadata only.

## Study, review and timing

Automated scoring ignores context and uses original evidence/actions/removal unions. Comparative human assessment must omit context consistently or derive/present it equivalently for all methods while retaining blinding. Source sentences are not a model rationale. Freeze that presentation choice before held-out inspection.

Prespecify whether display derivation belongs in timing; include equivalent work for every detector or exclude display work consistently. Current probe elapsed time includes validation/context and warmup; no isolated context-overhead measurement is claimed. See the [runtime/study handoff](runtime-study-handoff.md) for the retained architecture, failure accounting and downstream tasks. Sentence-ID/shared-indexing and repair alternatives were declined; this field does not implement them.

## Evidence and compatibility

Existing raw runs and curated summaries retain their original parsed formats. New probe source fingerprints concatenate `smoke_probe.py`, `smoke.py` and `context.py` in that order, so changes to extraction are reproducible. No model assets or inference settings change for this feature.

Run `uv run --locked pytest -q tests/test_context.py tests/test_smoke.py tests/test_smoke_probe.py`, then the full suite. The tests cover repeated/overlapping occurrences, multiple sentences, abbreviations, closing quotes, exact Unicode, invalid spans, raw-field rejection, raw-response immutability and inclusion of context code in the probe fingerprint. See the [runtime record](local-runtime-verification.md#derived-finding-context-integration) for the real-model integration evidence.
