# Scanner-v2 results

On December 30, 2026 (Toronto) Amir changed the order of the follow-up: measure the rule "redact everything the scanner finds", fix the scanner, then fine-tune Laya only if that rule damages too many needed details. This record covers the first two steps. The [core study](study-error-analysis.md) used scanner-v1 and is unchanged.

## Development prompts

These are the 100 H05 development prompts scored against the accepted development labels. Held-out labels were not opened. "Exposed" means at least one character of a REDACT span stays visible.

| Setup | Exposed spans | Damaged needed details | Prompts with a leak |
| --- | ---: | ---: | ---: |
| Base Laya, scanner-v1 (archived H09 run) | 115 / 135 | 5 / 240 | 67 / 70 |
| Rules, scanner-v1 (archived H09 run) | 110 / 135 | 0 / 240 | 60 / 70 |
| Base Laya, scanner-v2 | 114 / 135 | 5 / 240 | 66 / 70 |
| Rules, scanner-v2 | 100 / 135 | 0 / 240 | 55 / 70 |
| Rules, scanner-v2, items marked REVIEW also hidden | 20 / 135 | 56 / 240 | 15 / 70 |
| Redact everything, scanner-v1 | 50 / 135 | 86 / 240 | 40 / 70 |
| Redact everything, scanner-v2 | 20 / 135 | 86 / 240 | 15 / 70 |

The Rules rows are automatic previews before review. With scanner-v2, 80 of those 100 previews are blocked for review. None of the 10 sensitive prompts that came back READY had an exposed span. Base Laya never chose REVIEW, so hiding its review items changes nothing.

| Exposed after redacting everything | scanner-v1 | scanner-v2 |
| --- | ---: | ---: |
| PERSON | 10 / 40 | 0 / 40 |
| EMAIL | 0 / 15 | 0 / 15 |
| PHONE | 5 / 25 | 0 / 25 |
| HOME_ADDRESS | 20 / 35 | 10 / 35 |
| DOB | 15 / 20 | 10 / 20 |
| Candidates proposed | 250 | 235 |

**What it means.** The scanner now limits any later decision step to 20 of 135 exposed spans, down from 50. Redacting everything still damages about a third of the needed details and removes all 75 spans labeled KEEP. A better scanner does not fix that, because it does not decide what to keep.

## Base Laya and Rules on scanner-v2

Amir approved this rerun on December 30, 2026 (Toronto). It ran both detectors once on the 100 development prompts at `26cbeb3b304378c2238aee4f155ae9b724d075ea`, on the study Mac with network access denied. The settings match the H09 pilot except for power: the Mac was on battery with Low Power Mode on, so its times are not comparable. All 200 attempts gave valid previews. The attempt records have SHA-256 `da0a229b61d6c14efc9066e4ad3d582a1aaa6fc05dac5e9846db6089d1e09c04` and stay on the study Mac.

Base Laya made 208 KEEP and 27 REDACT decisions. It chose KEEP for 103 candidates that overlap a REDACT label, and all 100 previews came back READY, 66 of them with an exposed span. The better scanner barely helped it.

Before the run, the agent proposed a bar for skipping training: at most 27 exposed spans and 24 damaged details. Amir has not adopted it as a study criterion. Neither detector met it. Amir then chose to prepare the fine-tuning data.

## Training-source check

Coverage is the share of source spans whose every character falls inside some candidate. The rows come from the first 12 row groups (12,000 rows) of the pinned [Nemotron-PII training file](nemotron-source-audit.md), limited to documents of at most 1,200 characters. Six rows that [benchmark families adapt](benchmark-allocation.md) are excluded, which leaves 5,857 documents in groups 0–7 and 2,915 in groups 8–11. The patterns were written while looking at misses in groups 0–7. Groups 8–11 were scored but their misses were not used to write patterns, except that a combined list of spans lost since scanner-v1 was read to fix regressions.

| Source label | Groups 0–7: v1 | Groups 0–7: v2 | Groups 8–11: v1 | Groups 8–11: v2 |
| --- | ---: | ---: | ---: | ---: |
| Street address | 921 / 1,341 | 1,298 / 1,341 | 478 / 660 | 640 / 660 |
| First name alone | 486 / 1,610 | 1,451 / 1,610 | 257 / 890 | 768 / 890 |
| Last name alone | 270 / 555 | 539 / 555 | 154 / 281 | 262 / 281 |
| Full name | 2,095 / 2,104 | 2,099 / 2,104 | 1,011 / 1,017 | 1,015 / 1,017 |
| Phone | 1,406 / 1,410 | 1,406 / 1,410 | 721 / 722 | 721 / 722 |
| Email | 2,027 / 2,035 | 2,026 / 2,035 | 963 / 968 | 962 / 968 |
| Date of birth | 766 / 766 | 766 / 766 | 388 / 388 | 388 / 388 |
| PERSON candidates proposed | 31,467 | 13,822 | 15,476 | 7,097 |

Across both parts, 5 of 15,167 source spans that scanner-v1 covered are no longer covered. The source labels are synthetic and were not reviewed under our policy, so this measures format coverage, not redaction quality.

## Limits

- **Few scenarios.** The 100 prompts come from 20 families of five variants. The 20 remaining exposures sit in three families.
- **Not a superset of scanner-v1.** Some shapes that scanner-v1 proposed are now left out: headings and form labels, number pairs such as `2-4` or `1/2` with no birth word nearby, and capitalized words before "Inc" or "Ltd". The same exclusion list also drops or cuts a few real names, mostly when no cue is near, such as "Daniel Service signed" or "My tenant John Still is late". The source sample has few unusual surnames, so its small loss count does not prove that no real name is lost.
- **Development reuse.** The development totals were computed nine times while scanner-v2 was written. The first check already gave 20 of 135, and later pattern changes did not move it. The failing prompts were not opened. One development prompt and the start of the label file were seen while checking file formats, including one address label with an "in <place>" ending, which scanner-v2 supports.
- **Shared source.** The six adapted benchmark rows, four of them for held-out families, sit inside groups 0–7. They were excluded from the table above only after the patterns were written. Replaying the scanner-v1 listings used to find misses shows none of the six rows in them. Listings from intermediate scanner versions cannot be replayed. No benchmark label was used.
- **More phone-like matches.** On the source sample, unmatched PHONE candidates rose from 1,605 to 2,239. Most are identifiers such as medical record numbers.

## Reproduce

The command prints counts only and refuses prompts outside the development split.

```sh
uv run --locked python -m redact.scanner_limit \
  --inputs data/local/h05/candidate/dev-inputs.jsonl \
  --annotations data/local/h07/jointly-accepted/development/H07_Development_Jointly_Accepted_Labels.json
```
