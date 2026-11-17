# Shared records and policy loading

A02 defines the boundaries used by later detectors, rendering, sessions and run tooling. The implementation uses only Python's standard library. It does not scan, infer, resolve overlaps, render placeholders, manage session transitions or authorize export.

## Loading the approved policy

```python
from redact.policy import load_policy
from redact.contracts import DetectorConfig

policy = load_policy("config/privacy-policy-v1.0.json",
                     expected_policy_id="privacy-policy-v1.0")
config = DetectorConfig("rules", "rules-v1", policy.policy_id, policy.revision)
policy.validate_config(config)
```

The JSON contains approved policy sections 1–8 verbatim as `instruction_text`, with the five categories and three actions available separately. Its schema version is `1`; `version` and `policy_id` must agree. Unknown or duplicate fields, unsupported schema versions and malformed definitions fail closed. The loader reads an explicit local path and does no network access. It supports later policy versions with the same schema; loading a structurally valid new file does not record human approval.

`Policy.revision` is SHA-256 of exact UTF-8 file bytes, including whitespace. Freeze that value and pass `expected_revision` when replaying a configuration. The human-readable version ID alone cannot detect edits to the same file. Changes to policy, scanner, serializer or inference settings require a new detector configuration revision. Caller-owned configuration revisions must identify the complete settings used; this module does not derive them from future adapter settings.

## Immutable records

| Record | Meaning and checks |
| --- | --- |
| `DetectorConfig` | Nonblank configuration ID/revision and policy ID, exact lowercase SHA-256 policy revision. |
| `Finding` | Unique-within-detection ID, integer start/exclusive end, known category/action, nonblank origin, optional finite score in [0,1]. Booleans are not coordinates. |
| `Detection` | Detector ID, configuration, input revision and UTF-8 source SHA-256, COMPLETE/ERROR, findings, optional error code and finite nonnegative milliseconds. ERROR has an uppercase machine code and no partial findings. Empty COMPLETE is valid. |
| `ValidatedDetection` | Returned by `validate`; downstream callers use that function rather than constructing a wrapper directly. |
| `Preview` | Configuration/source identity, rendered text, frozen union of removed original positions, unresolved IDs and READY/REVIEW_REQUIRED/ERROR. READY has no unresolved IDs. REVIEW_REQUIRED has at least one. ERROR has an error code and clears rendered text/removals. |
| `RunManifest` | Run/configuration identity, code and dataset revisions, timezone-aware ISO start timestamp, RUNNING/COMPLETE/INCOMPLETE and unique asset ID/hash pairs. |
| `RunRecord` | Run/prompt IDs, detection and optional preview, with matching source/configuration identity and consistent error status. Missing preview preserves attempts interrupted before rendering. |

`validate(text, detection, input_revision=..., config=...)` checks every finding's bounds before returning a wrapper. `validate_preview` similarly checks source-position bounds and active identity. Both reject late input revisions, changed source text (even if a caller accidentally reuses its revision), and changed detector or policy configuration. Error detections remain valid records of failed attempts; they are never converted to successful empty detections.

Coordinates index the exact original Python string in Unicode code points, with exclusive ends. Do not normalize text, count UTF-8 bytes or use browser UTF-16 positions. Repeated substrings have independent spans and actions. A02 deliberately preserves duplicates with different IDs and overlapping spans for A09's resolution step; duplicate finding IDs are rejected.

Collections are defensively copied to tuples/frozensets. Contract errors expose field names without original text, quotations, model responses or local policy paths. These records validate structure and identity; they cannot establish detector correctness, rendering correctness or absence of missed private information. The [A09 renderer](span-rendering.md) resolves conflicts and renders automatic previews. A12 must implement review overrides, reject stale session responses and gate explicit user export.

`RunManifest` stores reproducibility metadata, not benchmark gold labels. `RunRecord` contains predictions only. Do not pass annotations or provenance into detector payloads. A14 owns manifest persistence, duplicate run/prompt prevention and atomic archival; A02 performs no file writes.
