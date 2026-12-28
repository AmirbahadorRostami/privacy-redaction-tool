# Span resolution and rendering implementation plan

> **For agentic workers:** Use superpowers:executing-plans inline, then a fresh independent reviewer under AGENTS.md.

**Goal:** Implement A09 automatic previews shared by detectors and future evaluation.

**Architecture:** A standard-library-only `redact.render` module revalidates the wrapped Detection against the explicit active source/configuration identity, resolves strict overlap components into immutable spans, and renders only unambiguous REDACT components. Existing contracts remain unchanged.

**Tech stack:** Python 3.11, frozen dataclasses, pytest; no model/UI dependencies.

**Spec:** [Approved high-level design](../high-level-design.md#contracts-and-state-transitions), [A09 backlog](../core-project-backlog.md), [shared contracts](../shared-contracts.md). The user's instruction to start A09 authorizes implementing this existing design.

## Global constraints

- Coordinates index the exact original Python string in Unicode code points, with exclusive ends.
- Validate every finding before modifying text; preserve all untouched characters.
- Actions are REDACT, KEEP and REVIEW; source categories remain PERSON, EMAIL, PHONE, HOME_ADDRESS and DOB.
- Keep interactive input and mappings in memory; never log, persist or fetch assets.
- Use fictional fixtures; do not access held-out gold labels or claim human acceptance.
- Preserve unrelated backlog activity; retain branches/worktrees for human review.

## Design choices

Follow the approved HLD's interval grouping rather than character-by-character decisions: transitive overlaps form one component; adjacency stays separate. Any REVIEW or conflicting actions makes the entire component REVIEW and leaves it visible. Same-action REDACT overlaps mask the union, using ENTITY for mixed categories. Preserve all contributing finding IDs, including equivalent duplicate evidence, so future review controls can resolve the whole group.

Placeholders are assigned to REDACT groups in original order, independently numbered by effective category, and reused for the same category and exact original value. Skip every token already present anywhere in the source; apply replacements right to left. No normalization, case folding or cross-call mapping.

A09 provides automatic preview only. A12 will add revision-bound corrections and explicit export authorization. Caller identity is required explicitly; a ValidatedDetection wrapper is revalidated because it is publicly constructible. ERROR detections yield empty ERROR previews with the original code; resolution itself rejects ERROR detections.

## Review focus

- A KEEP/REVIEW finding bridging two REDACT findings must prevent silent partial rendering.
- Identical quotations at different offsets can have different actions.
- Placeholder-looking literals anywhere in source must never collide with generated tokens.
- Unicode combining marks, emoji and CRLF must retain their exact coordinates and characters.
- A forged wrapper, stale input or changed configuration must fail before returning a preview.

### Task 1: Resolve validated overlaps

**Files:** create `src/redact/render.py` and `tests/test_render.py`.

**Interfaces:** consumes `ValidatedDetection`, `validate`, `DetectorConfig`, `Finding` from contracts. Produces `ResolvedSpan(start, end, category, action, finding_ids)` and `resolve(text, validated, *, input_revision, config) -> tuple[ResolvedSpan, ...]`.

- [x] Write focused tests for isolated/adjacent intervals, equivalent duplicates with retained IDs, nested/transitive overlaps, mixed-category union, conflicting actions and REVIEW, order independence and no input mutation. Use literal spans/IDs and hand-derived expectations.
- [x] Add a callable empty resolver, run `uv run --locked pytest -q tests/test_render.py`; observe behavioral failures rather than import failures.
- [x] Implement strict overlap grouping and sanitized validation; rerun targeted and full suites.
- [x] Record exact RED/GREEN evidence and commit with A09 in the message.

### Task 2: Render stable automatic previews

**Files:** extend `src/redact/render.py` and `tests/test_render.py`.

**Interfaces:** consumes Task 1 resolution and `Preview`; produces `preview(text, validated, *, input_revision, config) -> Preview`.

- [x] Write tests for exact output/removal union, all five categories, repeated values, skipped literal tokens, per-category numbering, right-to-left replacement, generic ENTITY, unchanged KEEP/REVIEW components and READY/REVIEW_REQUIRED.
- [x] Add a callable pass-through preview, run targeted tests and observe missing-rendering failures.
- [x] Implement local token allocation and original-position rendering; rerun targeted and full suites.
- [x] Add boundary tests before guards: stale revision/source/configuration, out-of-bounds wrapper, wrong wrapper type, ERROR clearing and empty source. Include an actual rules-to-validation-to-preview example and fresh-process no-model/no-output checks. Observe behavioral RED before each guard/fix.
- [x] Record exact RED/GREEN evidence and commit.

### Task 3: Document, verify and hand off

**Files:** create `docs/span-rendering.md`; update README, A09 backlog row/activity and this plan.

- [x] Document API, conflict provenance, exact Unicode semantics, collision handling, errors and A12 boundary; link from README.
- [x] Run full locked pytest suite, targeted rendering tests, offline lock check, local changed-document links, whitespace and diff/privacy/scope inspection. Record environment and limitations.
- [x] Reconcile against fetched origin/main without changing unrelated task records.
- [ ] Commit/push AGENT_REVIEW and request a fresh independent reviewer at exact head/base in its own review branch/worktree.
- [ ] Resolve findings with behavioral RED/GREEN and repeat review until no requests remain.
- [ ] Record reviewed/final heads; push HUMAN_REVIEW, mark draft PR ready, retain worktrees/branches and hand off to the human. Do not merge.
