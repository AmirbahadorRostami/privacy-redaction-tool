# Blinded utility review results

The H13 review covered 30 prespecified prompts from the frozen core study. One human-checked, AI-assisted review rated all 77 available automatic renderings. The other 13 attempts had no rendering and were left unrated.

| Detector | Attempted | Rated | Retained | Partly retained | Lost | Missing |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Rules | 30 | 30 | 29 | 1 | 0 | 0 |
| Base Laya | 30 | 30 | 30 | 0 | 0 | 0 |
| Qwen3-4B | 30 | 17 | 8 | 5 | 4 | 13 |
| **Total** | **90** | **77** | **67** | **6** | **4** | **13** |

Rules and base Laya produced a rendering for every selected prompt. Qwen produced 17 renderings in 30 attempts. Eight of those 17 retained the full task meaning. The 13 missing Qwen outputs were validation errors, so its utility ratings describe only the available renderings. Keep those errors visible when presenting the comparison.

## Review procedure and deviation

The [frozen protocol](evaluation-protocol.md#blinded-utility-ratings) specified two independent human ratings and an agreement calculation before unblinding. On December 9, 2026, Amir confirmed team approval to use a single AI-assisted review because of time constraints. Codex drafted ratings while detector identities were masked. Amir reviewed all 77 draft ratings and accepted them without edits before the decode key was opened. Inter-reviewer agreement is unavailable.

The ratings judge whether the automatic rendering supports the stated task. They describe this 30-prompt subset and depend on one assisted review. Use the H12 scoring results for the main estimates of sensitive-span exposure and required-detail loss. [H12 scoring validation](core-project-backlog.md#h12--prediction-archive-acceptance-and-scoring-validation)

## Provenance

- Quality run `h11-20261208.c2PRx9EE-quality`, with attempt-file SHA-256 `7f75a1cdee9305d45470eb54b446c92adc42696e07e26dad822b3995ccdbc889`. [H11 archive evidence](core-project-backlog.md#h11--frozen-core-study)
- The ordered H08 utility subset includes 8, 8, 7, and 7 prompts across the four strata. Its SHA-256 is `510af29f54cc0cba291d8ccdc4855ca949e4684f9fc0753422c560eca3492440`. [Experiment freeze](experiment-freeze.md#code-policy-and-benchmark)
- Packet preparation matched the frozen input, subset, and archive fingerprints. After Amir's acceptance and confirmation of the deviation, the accepted item IDs were joined to the release's private decode key. All 90 prompt and configuration pairs matched the frozen subset, and all rating and availability totals reconciled. Per-output records, the key, and rendered text remain in owner-only local storage.
