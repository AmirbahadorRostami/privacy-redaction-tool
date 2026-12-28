# A06 scanner and rules baseline implementation plan

> **For agentic workers:** Execute inline with superpowers:executing-plans and test-driven-development; obtain a fresh independent reviewer under AGENTS.md.

**Goal:** Discover bounded, inspectable candidates and classify each occurrence under approved policy v1.0 without models.
**Architecture:** A standard-library scanner returns immutable candidates using exact source coordinates. A rules adapter consumes the same scanner for future Laya reuse and produces A02 Detection/Finding records; ambiguous cues return REVIEW, technical failures return ERROR.
**Tech Stack:** arm64 Python 3.11, standard library, pytest; locked environment.
**Spec:** docs/high-level-design.md (Rules only), docs/privacy-policy.md, A06 in docs/core-project-backlog.md.

## Global constraints
- Five categories: PERSON, EMAIL, PHONE, HOME_ADDRESS, DOB. Actions: REDACT, KEEP, REVIEW.
- Original Python Unicode code-point offsets; do not normalize source or read labels.
- Proposed operating envelope: 1,200 input characters; enforce it explicitly and expose the revision.
- Deterministic scanner/rule/lexicon versions and occurrence IDs; no model imports/assets/network/logging or persistence.
- Human review/merge required; leave A06 in HUMAN_REVIEW after independent review, never DONE.

## Review focus
- Public cues must not escape their occurrence or sentence and exempt unrelated private contacts.
- Address matching must retain full unit/locality/postal components without swallowing task text.
- Repeated values and combining marks must preserve exact spans and independent actions.
- Unsupported formats/missing cues must remain visible as limitations/REVIEW, never a safety guarantee.
- Policy/config changes and oversized input must fail closed with sanitized errors and no partial findings.

### Task 1: Shared deterministic scanner
**Files:** src/redact/scanner.py; tests/test_scanner.py.
**Interfaces:** scan(text: str) -> tuple[Candidate, ...]; frozen Candidate(candidate_id, start, end, category, rule_id); SCANNER_REVISION and MAX_INPUT_CHARS. Bounds, UTF-8 and input length are validated. Candidate discovery is independent of actions and labels.
- [x] Write tests for exact email/phone/date/name/address spans, country code and extension, complete unit/locality/postal address, partial/noncontiguous residential components, repeated values, emoji/combining marks and stable IDs.
- [x] Observe meaningful RED against callable no-op scanner; import errors alone do not establish RED.
- [x] Implement bounded patterns/lexicon, deterministic ordering and contained-duplicate filtering while preserving adjacent independent spans.
- [x] Verify unsupported/ambiguous boundaries, zero matches, maximum length, malformed text, no model dependencies; run targeted and full suite, then commit.

### Task 2: Rules decisions and A02 adapter
**Files:** src/redact/detectors/rules.py; tests/test_rules.py.
**Interfaces:** detect(text, policy, config, *, input_revision) -> Detection; RULES_REVISION='rules-v1'. Findings retain scanner IDs/offsets and include scanner/decision-rule versions in origin. Config/policy pins identify the implemented approved policy; no gold input parameter.
- [x] Write parameterized action tests for personal/public/unknown contacts, private/public-reference names, birthday/deadline, residential/public/unknown addresses, same-value mixed roles, conflicting cues, explicit order numbers and embedded instructions.
- [x] Observe behavioral RED with a callable empty Detection implementation.
- [x] Implement sentence/clause-local bounded cues, category decisions and strict A02 validation; missing/conflicting evidence yields REVIEW.
- [x] Add and observe RED for policy mismatch, unsupported policy/config revision, input limit, Unicode and sanitized failures, then implement fail-closed behavior.
- [x] Run targeted and complete locked suite; record RED/GREEN evidence and commit.

### Task 3: Consumer documentation and independent verification
**Files:** docs/scanner-rules.md, README.md, docs/core-project-backlog.md; tests for model-free fresh-process execution.
**Interfaces:** Document public APIs, revision pins, support/limitations and safe consumer validation. A07 reuses scan(); A09 owns rendering, A12 export.
- [x] Prove fresh subprocess execution with absent model assets and runtime imports blocked, using fictional input without reading labels or writing prompt data.
- [x] Run full locked suite, offline lock consistency, whitespace, documentation link checks and model-free example.
- [x] Update A06 activity only, publish PR, request fresh independent exact-head review in another worktree. Resolve findings with RED/GREEN and rerun checks.
- [x] Record final review evidence and HUMAN_REVIEW; mark PR ready and provide concrete handoff without merging.
