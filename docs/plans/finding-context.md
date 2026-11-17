# Finding context implementation plan

> Implementation uses the executing-plans workflow, with focused RED/GREEN tests and independent review before human handoff.

**Goal:** Add code-derived `context: list[str]` to each validated Qwen probe finding.

**Architecture:** Ground all quotations against the exact original text first. A model-free sentence helper extracts intersecting source sentences for the selected occurrence. Raw model JSON, generation instructions/schema, shared Finding records and redaction spans remain unchanged; only the probe's validated `parsed` result is enriched.

**Tech stack:** Python 3.11 standard library and pytest; existing pinned Qwen for an integration check.

**Spec:** User approved “Per-finding context extracted by code”; preserve the Unicode offsets and validation boundaries in [the high-level design](../high-level-design.md).

## Global constraints

- Context is review metadata, never a replacement/redaction span or a policy judgment.
- Validate the entire response before returning any enriched findings; errors remain errors with no partial parsed result.
- Select the requested literal occurrence, including overlapping starts, without normalizing source characters.
- Model-generated context remains an unexpected raw field and must be rejected; Qwen is not asked to generate it.
- Source context follows the existing in-memory/no-log privacy boundary; persisted probes use only the approved fictional fixtures.
- Keep raw baseline files and curated summaries unchanged. No model bytes or private/local results in Git.

## Review focus

- Repeated equal quotations in sentences with different roles must receive different occurrence-specific context.
- Email/decimal dots, common abbreviations, closing quotes, CRLF and combining Unicode must not corrupt source slices.
- A quotation spanning sentence boundaries needs every intersecting sentence in original order.
- Heuristic sentence boundaries are informational; they cannot change evidence validity or widen a redaction.
- Invalid bounds/types/Unicode and fabricated raw context must fail with sanitized errors.

## Steps

1. [x] Write and run failing tests for `sentence_context(text, start, end) -> list[str]` in `src/redact/context.py`. Use a callable empty baseline to demonstrate missing behavior, not an import failure. Cover repeated sentences, punctuation, abbreviations, multiline/multiple sentences, exact Unicode and invalid bounds.
2. [x] Implement deterministic English sentence spans with `.?!`/closing punctuation and line boundaries, preserving internal source characters. Protect common abbreviations and initials. Trim only outer separator whitespace; a span lying solely in separator whitespace may have no sentence context. Document the heuristic's linguistic limits.
3. [x] Write and run failing response-enrichment tests in `tests/test_smoke_probe.py`. Keep raw finding keys and strict schema unchanged. Update existing response equality expectations to the explicitly enriched result; preserve the prompt-example test's raw protocol checks.
4. [x] Ground all raw findings first in `check_response`, then return copied finding dictionaries with derived context. Empty findings and Laya results remain unchanged; no source text is printed or logged.
5. [x] Add a failing probe-fingerprint test after the helper exists, then include `context.py` in the recorded source fingerprint. Run focused tests and the complete model-free suite.
6. [x] Replay retained real Qwen responses through the new validator, then run one real pinned network-denied Qwen probe with the same approved inputs/model/settings. Record unchanged raw-response validity and exact context slices in a separate curated summary; preserve raw results locally.
7. Document raw-versus-parsed output and sentence-boundary limits; request independent source/evidence review, resolve findings, and return to human H04 review. Retain worktrees/evidence and do not merge or accept H04 on the human's behalf.
