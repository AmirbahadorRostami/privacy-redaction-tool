# H09 development pilot

The November 28, 2026 pilot used the 100 approved development prompts from 20 families and the separate, jointly accepted H07 development labels. It ran on the Apple M2 Max with 32 GB unified memory, macOS 27.2.1, and arm64 CPython 3.11.15. The Mac was on AC power with Low Power Mode off. Ambient desktop workload was uncontrolled. Laya 0.4.31 used MPS and llama-cpp-python 0.3.36 used Metal with the pinned Qwen GGUF. The [H04 runtime record](local-runtime-verification.md) identifies the model assets.

## Archive and scoring

The pilot used code at `6d58019a373ab3536fa7640839b43117de5b48b3` and the [approved H05 development input fingerprint](benchmark-allocation.md#candidate-identity-and-handoff). The [batch procedure](../runs/README.md) ran all three detectors with a macOS sandbox profile that denied network access. It assigned eight development prompts to timing by taking the first prompt of each of the first two sorted families per stratum. The pilot subset is separate from H08's prespecified study subset.

Both archives passed the CLI verifier before the report command read the adjudicated development labels. A separate offset calculation agreed with the report on the two primary counts for all 300 attempted previews, including missing scores on failed attempts. The paired comparison has 58 prompts with valid previews for all three configurations. The following counts use each detector's own valid previews.

| Detector | Valid previews | Review required | Automatic export | Sensitive spans exposed | Required details damaged |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rules | 100/100 | 85 | 15 | 110/135 | 0/240 |
| Base Laya | 100/100 | 0 | 100 | 115/135 | 5/240 |
| Qwen | 58/100 | 14 | 44 | 16/69 | 46/143 |

Qwen returned 42 `INVALID_RESPONSE` errors in the quality run. The lower Qwen denominators reflect those explicit failures. The figures describe development behavior and are intended to inform freeze decisions.

| Local archive | Scheduled attempts | SHA-256 of attempt records |
| --- | ---: | --- |
| `h09-dev-quality` | 300 | `1be002990ca657391e9e52b0415a52371e031bfec67a79b87c58cd78731aa519` |
| `h09-dev-timing` | 72 | `deba12801fe6e9c2deb5836fffc65ecc9c8fd3fb59ae35d1cfbf8d258faf96c0` |

## Limits and timing

Development inputs ranged from 186 to 428 Unicode code points within the shared 1,200-code-point limit. All 250 Laya candidate encodings fit the pinned preflight at 2,604–2,705 total tokens with a 4,096 total and 192 head-token limit. Qwen's actual chat template produced 2,553–2,604 input tokens across all 100 prompts. An eight-prompt diagnostic replay produced 65–145 completion tokens under its 512-token generation cap and 4,096-token context. Four of those eight responses failed validation after stopping normally.

The pilot set a 120-second load timeout and a 60-second attempt timeout. The longest quality attempts were 3.27 ms for Rules, 3.73 s for Laya, and 12.34 s for Qwen. Peak worker RSS in the quality run was approximately 28 MB, 2.92 GB, and 3.50 GB, respectively. RSS reflects the worker processes and excludes total GPU and system allocation.

In the original timing run, Rules and Laya each recorded 24 warm measurements. Rules had a 0.30 ms median and 0.42 ms p95. Laya had a 1.13 s median and 2.25 s p95. Qwen loaded in 6.35 s, then failed its fixed warmup with `INVALID_RESPONSE`. The runner retained all 24 scheduled Qwen errors with null wall times. An offline replay identified invalid quotation occurrence after a normal stop at 69 completion tokens.

### November 30 timing rerun

The timing runner uses the existing fictional `smoke-02` prompt as the common warmup. The local rerun at `1ac609aa24d6f9a78e278aade6856c01c5dd875c` used the same eight development prompts, run configuration, and network-denied M2 Max setup. All three warmups returned `READY`. A fresh offline Qwen smoke run rendered “My personal email is [EMAIL_1]. Rewrite my request politely.”

| Detector | Dispatched | Valid timed previews | Validation errors | Median warm time | p95 warm time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rules | 24 | 24 | 0 | 0.40 ms | 1.33 ms |
| Base Laya | 24 | 24 | 0 | 1.90 s | 3.61 s |
| Qwen | 24 | 12 | 12 | 5.00 s | 6.08 s |

The medians and p95 times use valid previews. Both the original timing archive and the verified rerun `h09-dev-timing-smoke-02` are retained. The rerun attempt-record SHA-256 is `2837865d9459548edfa9f7878f55cfc206bdfbe6c6b506f898e41db2b8a6ffa7`.

## Browser privacy and export

The [local Streamlit launcher and privacy procedure](../README.md#h09-offline-privacy-check) were exercised in two fresh Streamlit and Chrome sessions. The model-free checkout contained neither model runtimes nor assets. Rules masked the fictional private email and preserved the workshop code. Keyboard interaction verified that unresolved review blocked download, a resolved finding exported the exact expected UTF-8 bytes, editing the prompt immediately hid the previous preview and download, and Clear reset the session. Selecting Base Laya with the inventory absent produced the fixed local-model error, kept the entered prompt, and cleared the preview and download.

In the fresh model-enabled session Base Laya produced a valid preview that retained the email and workshop code. Qwen displayed the fixed invalid-response error. Rules again masked the email and kept the code. Both sessions verified disabled spellcheck before input and after reload, a listener bound to `127.0.0.1:8501`, and 196 page HTTP requests and two WebSockets to loopback. Neither sentinel string appeared in browser console diagnostics, server or browser stdout/stderr, or the captured Chrome NetLogs.

The macOS process profile allowed loopback IP and local Unix sockets. A controlled non-loopback connection failed with a permissions error. A disposable Chrome profile used the external process restriction because Chrome's nested sandbox could not initialize under it. Chrome NetLog separately recorded non-loopback socket attempt starts and access-denied outcomes. The original rules-only NetLog ended without its closing delimiter and was counted through its last complete event. The server's Python socket audit recorded its loopback bind.

### November 30 native network replay

With System Integrity Protection enabled, DTrace exposed no matching connection probes. Instruments System Trace could not connect to its recording service from this session. An administrator-enabled `fs_usage` control recorded a successful loopback connection and a deliberately blocked connection with errno 1 (`EPERM`). The native replay used `fs_usage` filtered to the disposable Chrome and Streamlit process IDs. Both workflows made a controlled browser request to a reserved test address before entering the sentinel. Chrome NetLog recorded access denied, and native Chrome helper calls returned `EPERM` in each control window. The Streamlit process recorded successful accepts.

| Replay | Process IDs in filter | Late Chrome process IDs | Native trace rows | Streamlit accepts | Chrome helper `EPERM` connects |
| --- | ---: | ---: | ---: | ---: | ---: |
| Rules and missing model | 13 | 2 | 7,158 | 2 | 181 |
| Model-enabled | 12 | 3 | 7,301 | 8 | 156 |

The rules-only replay verified keyboard review, UTF-8 export, stale export blocking, Clear, and the missing-model error. The model-enabled replay exercised Rules, Base Laya, and Qwen and reproduced the sanitized Qwen validation error. Each browser capture recorded 292 HTTP requests, including the deliberately blocked HTTP control, and three WebSockets. All sentinel workflow requests and WebSockets targeted loopback. Neither sentinel string appeared in the native traces, Chrome NetLogs, browser diagnostics, or server and browser stdout/stderr. The full traces and process IDs remain local.

The native capture began after application and browser startup and before sentinel entry. Its PID list was fixed at capture start, so it did not observe native calls from Chrome helpers created later. The recorded Python launcher and Streamlit process were within the PID filter, and sampling observed no late Python process or model worker. Startup and the late Chrome processes remain outside the verified native coverage. Browser NetLog and the loopback-only enforcement provide separate evidence for the test configuration.

On November 30, 2026 (Toronto), Amir confirmed that he and Amerta accept the documented native trace limits for H09. Use these coverage limits when citing the replay in H10 and the report.

## H10 handoff

- Record the verified common warmup, settings, and development timing evidence in the H10 freeze.
- Carry the accepted native startup and late-helper coverage limits into the freeze record.
- Keep the pilot archives separate from the frozen study. The pilot used the existing adapter token caps and provisional timeouts.

The full locked offline suite passed all 610 tests on arm64 CPython 3.11.15 with the UI and dataset extras. The focused scoring, report, UI and review suite passed all 41 tests. The offline lock check passed.
