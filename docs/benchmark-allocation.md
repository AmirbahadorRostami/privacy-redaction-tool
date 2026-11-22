# Benchmark allocation

H05 candidate for Rohan’s approval and Amerta’s independent verification. The candidate uses the approved `privacy-policy-v1.0` and follows the [implementation plan](implementation-plan.md) and [data workflow](../data/README.md).

| Stratum | Development families / prompts | Held-out families / prompts |
| --- | ---: | ---: |
| Sensitive | 5 / 25 | 10 / 50 |
| Harmless lookalike | 5 / 25 | 10 / 50 |
| Mixed or ambiguous | 5 / 25 | 10 / 50 |
| Difficult formatting or embedded instructions | 5 / 25 | 10 / 50 |
| **Core total** | **20 / 100** | **40 / 200** |

The core contains 54 original fictional families and six adapted from the pinned [Nemotron-PII source](nemotron-source-audit.md#1-immutable-source-and-inventory), with five distinct prompts per family. The adapted examples are in the sensitive stratum. Development has two adapted families and held-out test has four. Each adaptation preserves a complete source passage or a contiguous excerpt, with the task instruction prefixed and its transformation recorded. Original variants change instructions, ordering, or layout while retaining scenario cues. Four additional original families, one per stratum, are reserved outside both core splits. The [recorded NO-GO](stretch-decision-manifest.json) applies to training.

The repository’s validator grouped all candidates before split assignment. It returned 64 connected groups of five, each confined to a single scenario family, with no cross-split links after assignment. The seed was `20261120`. Within each stratum, sorted family IDs were sampled without replacement, allocating two of the six adapted families to development and filling the development quota from original families. Prompt lengths span 180–465 Unicode code points, including the task instruction.

| Planned category representation | Development families | Held-out families |
| --- | ---: | ---: |
| PERSON | 9 | 17 |
| EMAIL | 4 | 15 |
| PHONE | 8 | 15 |
| HOME_ADDRESS | 8 | 14 |
| DOB | 6 | 18 |

These counts use provisional scenario coverage cues. Human action and required-safe annotations belong to H07.

## Candidate identity and handoff

| Artifact | SHA-256 |
| --- | --- |
| Curation manifest | `f76501752f2771dc22e530e07ab01d88f6054a9b2207feafbd160c4cf0f5c6ff` |
| Development inputs | `2d75d687c561c919157408b0f60b97f3d5d52ac11d8ab03d9f0ba0a50662333d` |
| Held-out inputs | `a024185c604400a767de0be6919a6a0baaa6dcbe9006be9f28fba14f07703c6d` |

The local packet under ignored `data/local/h05/candidate/` contains the grouped prompt review, input-only exports, source provenance and aggregate validation. The preparer reran the allocation byte for byte, verified both exports, and confirmed that the validator rejected a deliberately split family. The pinned Nemotron file and candidate prompt text stay local.

Rohan reviews the scenario contexts, the policy coverage and the proposed grouping. Amerta independently checks the manifest hash, quotas, disjoint source groups, and category representation, and reviews any template or semantic similarity the automated checks may have missed. Record both decisions against the manifest hash before handing the approved inputs to H07 for independent annotation.
