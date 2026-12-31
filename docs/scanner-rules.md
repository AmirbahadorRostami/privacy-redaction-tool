# Shared scanner and rules baseline

A06 adds deterministic candidate discovery and a rules-only detector. Both use only Python's standard library. This is a measured heuristic baseline, not a guarantee that all private information is found. The [A09 renderer](span-rendering.md) supplies automatic conflict resolution and previews. Review controls and export gating remain A10–A12.

## Consumer API

```python
from redact.contracts import DetectorConfig, validate
from redact.policy import load_policy
from redact.scanner import scan
from redact.detectors.rules import detect, RULES_REVISION, SUPPORTED_POLICY_REVISION

policy = load_policy("config/privacy-policy-v1.0.json",
                     expected_revision=SUPPORTED_POLICY_REVISION)
config = DetectorConfig("rules", RULES_REVISION, policy.policy_id, policy.revision)
text = "My birthday is May 12. The deadline is May 12."
candidates = scan(text)
detection = detect(text, policy, config, input_revision="input-1")
validated = validate(text, detection, input_revision="input-1", config=config)
```

The resulting date findings have independent REDACT and KEEP actions. `detect` returns an A02 `Detection`, not rendered text or export approval. A COMPLETE detection can contain REVIEW findings or be empty. Later preview/review code must preserve those states and apply the export gates in the [design](high-level-design.md).

`scan(text)` returns a tuple of frozen `Candidate(candidate_id, start, end, category, rule_id)` records. Coordinates index the exact original Python string, including emoji and combining marks. No normalization, replacement or substring-value deduplication occurs. IDs (`c1`, `c2`, …) are deterministic for the ordered candidates within one input; pair them with input revision/hash. Adding a candidate can renumber later IDs.

Scanner findings are proposals, not labels. The future Laya adapter must call this same `scan` function rather than accept benchmark spans or add missed gold candidates. Candidate counts and versioned origins support later scanner-coverage/error analysis; the separate evaluator owns gold comparisons.

## Revisions and error boundaries

- Scanner: `scanner-v2`; cue/exclusion lexicon: `english-cues-v2`; rules configuration revision: `rules-v2`; base Laya configuration revision: `laya-base-v2`. The core study used the v1 revisions. Reproduce it from its [frozen checkout](reproduction-guide.md). Archives store their own revisions, so current code still reads them.
- Each finding origin includes the scanner's pattern ID, rules revision, lexicon revision and decision rule. Candidate records contain no copied source text.
- This rules table implements approved `privacy-policy-v1.0` only. It checks the exact supported policy file revision and approved instruction-text hash. Changing policy, lexicon, scanner or rules requires an intentional implementation/configuration revision and renewed verification. A structurally loadable policy is not automatically supported by handwritten rules.
- Stale policy/config pins return ERROR / `CONFIGURATION_MISMATCH`; unsupported settings return `UNSUPPORTED_CONFIGURATION` or `UNSUPPORTED_POLICY`. More than 1,200 original Unicode code points returns `INPUT_TOO_LONG`. Internal contract failures return `INVALID_FINDINGS`. Error detections contain no partial findings.
- `scan` raises sanitized `ContractError` for invalid text or the input limit. `detect` raises sanitized `ContractError` for values that cannot form an A02 attempt record, including non-string/non-UTF-8 text, wrong config/policy record types or a blank input revision. It cannot hash an unencodable source.

Configuration IDs are caller-owned labels; the adapter checks the supported configuration revision and policy pins. The returned detector ID is `rules`. Timing covers scanning, decisions and validation, and naturally varies between calls; candidate order, spans, actions and origins are deterministic.

## Supported discovery

| Category | Bounded proposals |
| --- | --- |
| EMAIL | Standard addresses, including plus tags and accented local parts. Bracketed forms such as `maya [at] example [dot] com` and spoken forms such as `maya at example dot com`. |
| PHONE | North American ten-digit forms with an optional country code and extension. International forms starting with `+` or `00`; groups beyond the country's longest usual length, or beyond 13 digits for other countries, are left out. Ten or eleven single digits written apart, and seven or more digit words. Seven-digit and `0`-prefixed local forms only when a phone word appears in the 60 characters before. |
| HOME_ADDRESS | Numbered streets with directions, ordinals, a wide suffix list, numbered highways and house-number words. Lowercase "circle", "trail" and "close" need a home cue. Optional unit before or after, then locality, region name or code, postal code and country. Numbered names without a street word after a home or address cue, or after "at", "to" or "from" when a comma and a place follow. PO boxes, partial streets, units, Canadian postal codes, and ZIP codes after a postal cue. |
| DOB | Numeric, ISO, dotted, month-name, joined (`12-May-1998`), spaced and spelled-out dates, with an optional year. Day and month pairs that look like fractions or ranges only near a birth word. Month and year, a bare year, a bare day, unseparated digits or a named holiday only after a birth cue. Date-shaped candidates are not calendar validation. |
| PERSON | Two to four capitalized tokens, with initials and particles such as "de la". Single names after a title, relationship, greeting, sign-off, form label, request verb or preposition, or before a possessive or a person verb. Lowercase names only after "my name is". Once a cue marks a name, its other occurrences are proposed too. A lone month name such as "April" counts only after an introduction, label, title, relationship or greeting. An exclusion list removes common form, heading and instruction words, but those that are also surnames ("Do", "Best") can still close a name or sit inside it, and after a strong cue can open it. |

Matching runs on a copy with full-width ASCII folded and invisible characters dropped. Offsets always index the original text.

Contained duplicates in the same category collapse to the complete span; name-like street/locality tokens contained in an address are suppressed. Adjacent independent spans and repeated strings remain distinct. Cross-category overlap is preserved for later resolution where it is not a contained address/name proposal.

Formats outside these patterns may be missed: long extensions, single names with no cue, most lowercase names, lowercase localities, unnumbered or nonstandard addresses and relative birthday expressions. See the [measured coverage](scanner-v2-results.md). Source formats that exceed a bound may be partly recognized or missed. Do not interpret an empty COMPLETE detection as clearance. Coverage must be measured on the human benchmark after predictions are archived.

## Decision boundaries

Each candidate uses at most 96 preceding and 64 following characters within its containing sentence/clause. Sentence delimiters inside a discovered identifier are ignored (for example email dots, street abbreviations and phone extensions). Explicit contrasting clauses such as “but my email” or “and the public support address”, and contact imperatives after a comma/conjunction, separate the relevant evidence. All discovered identifier values are masked out of cue evidence, so words inside an email address or another identifier cannot establish a public role. Remaining weak or conflicting evidence returns REVIEW rather than inferring public status from a domain, title or format.

- Explicit personal contacts and residential cues yield REDACT; explicit public organizational contacts and public venues yield KEEP.
- Birth cues yield REDACT; clear deadlines, appointments and other non-birth date roles yield KEEP. Conflicting roles yield REVIEW.
- Private relationship/name-use cues yield REDACT. A publication/author reference can yield KEEP; that exception does not override an explicit private relationship or communication.
- Clearly labeled order/reference/invoice/tracking numbers can be KEEP even when they resemble phones.
- Embedded instructions are scanned as source data; they cannot switch the action table or override the approved policy.

These rules do not resolve general English semantics. Long cue distances, unusual clauses and ambiguous associations can be misclassified. Human benchmark scoring, not fixture success, establishes the baseline's privacy/utility performance.

## Verification

Run `uv run --locked pytest -q tests/test_scanner.py tests/test_rules.py`, then the full `uv run --locked pytest -q` suite. Fictional tests exercise complete boundaries, Unicode/repeats, public/private contexts, conflicts, malformed/stale pins and the input limit. A fresh-process test runs in an empty directory with model/UI imports blocked and no network or runtime file access after explicit policy loading. Rules functions do not read labels, fetch assets, log prompt content or write files.
