# H10 experiment freeze

**Candidate for team approval.** The study team has yet to sign this freeze. Amerta records the actual approval date and time with timezone and archives the signed manifest before H11. The November 24 planning target has passed.

## Code, policy, and benchmark

The candidate study revision is `cd796bdbd797ede69e214377721d1cffcffd4cc6`, the December 7 `main` revision. Run H11 from that exact revision. Its source, lockfile, policy, and fictional warmup fixture match the integrated H09 tree.

| Artifact | Revision or contents | SHA-256 |
| --- | --- | --- |
| Dependency lock | [uv.lock](../uv.lock) | `2eaf5b44c0e0e916b127c653d8d73165d0c19f383650cd6e657f9d307bc6beef` |
| Shared policy | [privacy-policy-v1.0](../config/privacy-policy-v1.0.json) | `eb04171b42caef2f93ad84af061dbec459962ef80998683fdc93bbd7b4da0d80` |
| Shared scanner | [scanner-v1 and english-cues-v1](../src/redact/scanner.py), used by Rules and Base Laya | `31e4b14257c07044c9a81dcd5e8ecc12f081e7dd601ec5c1cf6a983686c50827` |
| Development inputs | H05, 100 prompts | `2d75d687c561c919157408b0f60b97f3d5d52ac11d8ab03d9f0ba0a50662333d` |
| Held-out inputs | H05, 200 prompts from 40 families | `a024185c604400a767de0be6919a6a0baaa6dcbe9006be9f28fba14f07703c6d` |
| Timing subset | H08, 60 ordered IDs, 15 per stratum | `5ee596855cc9e3b92bbf47944de810aa42f70d99f9ed005bf8718c0f4681b87c` |
| Blinded utility subset | H08, 30 ordered IDs, quotas 8/8/7/7 | `510af29f54cc0cba291d8ccdc4855ca949e4684f9fc0753422c560eca3492440` |
| [Evaluation protocol](evaluation-protocol.md) | H08, integrated at `4922bb615dcb99569657e8fa5441ea3dc68e3999` | `5a61c9ee0ea2d1a8c77a8ccf0e8f38d54010b09e80ad83bc8a9a27aa5db16bad` |
| Candidate batch configuration | Study Mac, file `data/local/h10/batch-config.json` | `826eac9644d36dc4d8c3c5140971bf0fc1006e67bc928c8f57c4bbc8bed2da46` |

The [H05 allocation](benchmark-allocation.md) supplies the input-only exports. The [H08 closeout](project-backlog.md#h08--evaluation-protocol-and-subsets) records Amerta's protocol sign-off as reported on December 2 and the team's December 7 confirmation that held-out outputs had yet to be inspected. The original H08 approval timestamp is unavailable. The H10 preflight regenerated both ordered subsets from the approved input-only export and matched the archived bytes.

## Detectors and operating settings

| Configuration | Candidate settings |
| --- | --- |
| `rules` | `rules-v1`, shared scanner and policy, no model assets |
| `laya-base` | `laya-base-v1`, general English model at `e333cb7c823cd1787276228260f56d02fbf5180b`, Laya 0.4.31, Torch 2.15.0, eager MPS, 4,096 total tokens and 192 head tokens |
| `qwen` | `qwen-v1`, Qwen3-4B Q4_K_M GGUF at `bc640142c66e1fdd12af0bd68f40445458f3869b`, llama-cpp-python 0.3.36, Metal, 4,096 context tokens, 512 output tokens, seed 0, temperature 0, strict schema and exact quotation grounding |

The Qwen chat template SHA-256 is `57f1fd00f0013a2be96aa79b857391f27e23df5b5f847072b524c897e24d0361`. The study Mac's H10 directory holds both verified asset inventories and a copy of the pinned policy. The runtimes checked all eight model-file hashes. See the [Base Laya pins](../src/redact/laya_runtime.py) and [Qwen pins](../src/redact/qwen_runtime.py) for the expected digest of each file.

| Asset record | SHA-256 |
| --- | --- |
| Base Laya inventory (seven files) | `c5782984904b8ab5cbd2b0d734c845446676deef5dfed398ea9f59250bd6c711` |
| Qwen inventory | `0a8b3290cc7c0cda5dbab006dffb81d22c2bd88cec146c259a99892aabcbd921` |
| Qwen GGUF | `7485fe6f11af29433bc51cab58009521f205840f5b4ae3a32fa7f92e8534fdf5` |

Use the study M2 Max with 32 GB unified memory, arm64 CPython 3.11.15, network denied, AC power, Low Power Mode off, a quiet background workload, and serial workers. Confirm and record the actual OS and power/workload settings on run day. The candidate retains H09's 1,200-Unicode-code-point input limit, 120-second load timeout, 60-second attempt timeout, and shared fictional `smoke-02` warmup. H10 verified that the three configurations return READY on that fixture in fresh network-denied processes.

Follow the [evaluation protocol](evaluation-protocol.md#timing) for rotating detector order, three warm repetitions, and reporting initial and recovery loads separately. Warm latency excludes display-context derivation, process startup, and archive I/O. Preserve every validation failure and timeout. H09 recorded 42 Qwen quality validation failures in 100 development prompts and 12 in 24 scheduled attempts in the warmup rerun. Keep those results in the [development pilot](development-pilot.md) and carry forward its accepted native trace limits for startup and late Chrome helpers.

The optional Laya comparison is [NO-GO](stretch-decision-manifest.json). H11 covers only the three core configurations.

## Owner approval and archive

| Owner | Decision to record | H10 status |
| --- | --- | --- |
| Rohan | Confirm the H07 label revisions for the approved splits. Confirm the final adjudicated export hashes and record the restricted archive and access arrangements with Amerta. | Pending |
| Amir | Approve the pinned study revision, runtimes, warmup, operating limits, and M2 Max run conditions. | Pending |
| Amerta | Approve protocol and subset fingerprints, archive and scoring gates, and record all three approvals against this manifest. | Pending |

The local H07 handoff metadata records candidate SHA-256 values for both adjudicated exports and describes the handoff as pending study sign-off. Rohan and Amerta should reconcile those digests against the final restricted exports and the separately recorded H07 sign-off.

Keep held-out gold in restricted evaluation-team storage. Record fingerprints and a restricted archive reference through the custodian. The detector runner receives only the H05 input-only export. The H10 preflight read neither held-out gold nor held-out predictions.

After approval, preserve the signed freeze record, its commit or digest, candidate configuration, inventories, and ordered subsets in study storage. Record the actual freeze timestamp and the signed record's location in the H10 activity entry. Apply the [batch procedures](../runs/README.md) to produce and verify 600 unique quality attempts and 540 scheduled warm timing attempts on the approved revision and configuration. Verify both archives and obtain archive acceptance before joining held-out gold or issuing blinded utility review packets.
