# Span resolution and automatic previews

A09 adds `redact.render`, a standard-library-only layer shared by all detectors. It consumes the original source and an A02 validated detection. It reads no files, calls no models, logs no content and keeps placeholder mappings local to each call. It does not discover identifiers or assess detector correctness.

## Consumer API

```python
from redact.contracts import DetectorConfig, validate
from redact.detectors.rules import detect, RULES_REVISION, SUPPORTED_POLICY_REVISION
from redact.policy import load_policy
from redact.render import resolve, preview

policy = load_policy("config/privacy-policy-v1.0.json",
                     expected_revision=SUPPORTED_POLICY_REVISION)
config = DetectorConfig("rules", RULES_REVISION, policy.policy_id, policy.revision)
text = "My birthday is May 12. The deadline is May 12."
detection = detect(text, policy, config, input_revision="input-1")
validated = validate(text, detection, input_revision="input-1", config=config)
groups = resolve(text, validated, input_revision="input-1", config=config)
result = preview(text, validated, input_revision="input-1", config=config)
assert result.rendered_text == "My birthday is [DOB_1]. The deadline is May 12."
assert result.removed_positions == frozenset(range(15, 21))
assert result.status == "READY"
```

Both functions require the explicit active `input_revision` and `config`. They revalidate the wrapped detection against the exact source SHA-256, revision, configuration and all span bounds before returning anything. A publicly constructed `ValidatedDetection` is not proof of validation. Invalid wrapper types, changed identity or malformed bounds raise sanitized `ContractError` messages without source content.

`resolve(text, validated, *, input_revision, config)` returns a tuple of frozen `ResolvedSpan(start, end, category, action, finding_ids)` records. `preview(text, validated, *, input_revision, config)` returns the existing immutable `Preview` contract. Consumers can call `preview` directly; they need not call `resolve` first. No source text is copied into resolved records.

## Overlaps and review provenance

Findings are sorted by original start, exclusive end and finding ID. Strict overlaps form connected components; touching endpoints stay separate. This includes containment and transitive overlaps.

| Component | Result |
| --- | --- |
| Equivalent evidence at the same span | One resolved span/replacement, with every contributing finding ID retained. |
| Only REDACT findings | Mask the full component union once. |
| Only KEEP findings | Leave the original text intact. |
| Any REVIEW, or different actions | Leave the entire component visible and require review. |
| One category | Use that category. |
| Multiple categories | Use generic ENTITY for the component; source Finding categories remain unchanged. |

For a conflict, `finding_ids` includes all members, including REDACT/KEEP findings promoted into the unresolved component. `Preview.unresolved_ids` flattens these IDs in component/evidence order. A future correction must resolve the entire component's conflicting evidence; resolving only its originally REVIEW-labeled member is insufficient. IDs are tied to the detection's source/configuration identity.

A KEEP or REVIEW interval bridging two removals makes the whole connected component REVIEW. Independent removals elsewhere still render. There is no automatic choice of a winning action or silent partial removal inside a conflict.

## Placeholders and original coordinates

Allocate tokens to REDACT components in original left-to-right order. Each effective category has its own one-based sequence, for example `[PERSON_1]`, `[DOB_1]` or `[ENTITY_1]`. Within a preview, the same effective category and exact component substring reuse a token. Case variants and differently normalized Unicode strings remain distinct. KEEP/REVIEW components allocate no tokens.

Skip every prospective token already present anywhere in the original source, including inside a span that will be removed. For example, `[PERSON_1] Maya [PERSON_3] Noah Maya` renders as `[PERSON_1] [PERSON_2] [PERSON_3] [PERSON_4] [PERSON_2]` when the three names are REDACT. Mappings and counters reset for every call.

Apply replacements right to left using original Python Unicode code-point offsets. Do not normalize, encode to byte offsets or convert to browser UTF-16 positions. Untouched text, including emoji, combining marks, whitespace and CRLF, stays exact. `removed_positions` is the frozen union of removed original coordinates; it never indexes placeholder text. Evaluation must use these original positions.

## Status and downstream boundaries

- COMPLETE with no unresolved components produces READY, including empty input/findings.
- Unresolved components produce REVIEW_REQUIRED; their source text remains visible and unremoved.
- An ERROR detection produces an ERROR preview with the same error code/identity, empty rendered text, no removals and no unresolved IDs. Errors are never converted into successful empty previews. `resolve` rejects ERROR detections with `ContractError` because an empty component tuple would hide the failure.

READY only describes the automatic preview's review state. A10 owns dispatch/presentation; A12 owns revision-bound corrections, stale-result handling, explicit export and its gates. This A09 API accepts no override payload; A12 will extend the workflow. Automatic scoring remains separate from manual corrections. Source preservation in an unresolved preview is intentional and must be reflected in exposure metrics.

## Verification

Run `uv run --locked pytest -q tests/test_render.py`, then `uv run --locked pytest -q`. Fictional cases cover strict and transitive overlaps, duplicate provenance, category/action conflicts, adjacency, exact repeated occurrences, collision-safe numbering, Unicode boundaries, stale wrappers, ERROR records and real rules-to-preview integration. Fresh-process tests block optional model/UI imports, network sockets and runtime file access after explicit policy loading/import setup and verify no console output or files. These tests do not establish real-model compatibility, benchmark accuracy or human export/UI acceptance.
