# H15 replay evidence template

The replay operator copies this template into the new local evidence folder and fills it in while following the [reproduction guide](reproduction-guide.md). The operator is Rohan or another teammate who did not run H11. Record observed values only. Leave a field blank and explain why if a step was not run. Keep gold-derived rows, prompt text and model outputs out of Git and PR evidence. Store aggregate counts and digests only.

## Operator and environment

| Field | Value |
| --- | --- |
| Operator and date/time with timezone | |
| Confirmed they did not run H11 | yes / no |
| Checkout revision (`git rev-parse HEAD`), expected `cd796bdbd797ede69e214377721d1cffcffd4cc6` | |
| macOS version and build, chip, memory | |
| Python (`platform.machine()` and version), expected arm64 3.11.15 | |
| Torch, Laya and llama-cpp-python versions, backends (MPS, Metal) and any CPU fallback | |
| Power source and Low Power Mode before and after the replay | |
| Background workload and how network denial was verified | |

## Input and archive verification

| Check | Expected | Observed |
| --- | --- | --- |
| `uv lock --check --offline` | passes | |
| `uv.lock`, test inputs, timing subset, batch config, policy and both inventories | digests in the [freeze manifest](experiment-freeze.md#code-policy-and-benchmark) | |
| H11 quality manifest and attempts | `7ee4fa9dac650f974d20c6dcd29ff18e27e017295be4f01e6394e7fadfabf072`, `7f75a1cdee9305d45470eb54b446c92adc42696e07e26dad822b3995ccdbc889` | |
| H11 AC-only timing manifest and attempts | `6dc511e06253341b1a45164b87d5f4402f9b341a42bdaf80642b840e5a1315e8`, `0df9d6e7cb642aa42f0ec12bd994a07840c5c879131a31f5c3e443b07b6012b2` | |
| `redact.cli archive` on both original runs | COMPLETE, 600 and 540 attempts | |
| Model-file pin check at worker startup | passes | |

## Replay and comparison

| Field | Expected | Observed |
| --- | --- | --- |
| Replay directory (a new one per attempt) | | |
| Subset input SHA-256 | `7ab5ff8d3b1df4168c88b28fb405a58a6e962f0dd2017e6bea94ae0952929c5d` | |
| Prompt count and strata | 4, one per stratum | |
| Replay archive status and attempt count | COMPLETE, 12, errors retained | |
| Comparator `matched` / `different` counts | 12 / 0 | |
| Differing `config_id prompt_id` keys | none | |
| Archive manifest and attempts digests of the replay | record | |

For each differing key, record the configuration, the field that differs (spans, category/action, status, rendering, removed positions or pending reviews) and the suspected cause. Distinguish backend or numerical variation, nondeterministic model decisions and an actual defect. Do not overwrite or edit the original H11 archives. If a material evaluator bug appears, preserve the original run and follow the [rerun rule](implementation-plan.md#milestone-7-interpret-reproduce-and-present).

## Scored comparison by an authorized evaluator

Run in restricted evaluation storage only, after the replay archive is verified. Compare against the matching H12 rows by configuration and prompt ID.

| Check | Observed |
| --- | --- |
| H07 annotation fingerprint matches the restricted H10 record | |
| Sensitive and safe-detail denominators | |
| Exposed and damaged counts | |
| Review counts and error codes | |
| Rows that differ from H12 | |

## Result

| Field | Value |
| --- | --- |
| Outcome | reproduced exactly / reproduced with documented differences / not reproduced |
| Backend or decision differences | |
| Unresolved issues and next action | |
| Evidence retained at (path in study storage) | |

The replay does not establish held-out accuracy. It checks that frozen inputs, assets and settings reproduce the archived behavior on a four-prompt subset.
