# Local prompt redaction
## Product requirements document

**Audience**  Student team, instructor and prototype reviewers. **Status**  Proposed scope for the December 2026 demonstration.

**Source of truth**  [Project proposal](01-proposal.docx), the version before paraphrasing. The [high-level design](03-high-level-design.md) specifies the contracts, and the [implementation plan](04-implementation-plan.md) specifies delivery and verification.

### Product purpose

A person who wants help drafting a message should be able to see what personal information would leave their computer. A researcher using the same tool should be able to change the detector and trace each change to a passage in the original text. The product has two entry points: an interactive preview for one prompt and a batch evaluator for the team's synthetic benchmark.

**Research question:** On the same set of labeled prompts, how do a local System 1 decision model, a local generative LLM, and a rules-only detector compare in the personal information they leave exposed and the task-relevant details they unnecessarily remove?

### Users and decisions

| User | Decision the product supports |
| --- | --- |
| Prompt author | Is the draft suitable for me to copy? Which specific words will be hidden? Can I keep a public deadline or mask a name the tool missed? |
| Student researcher | Which complete detector leaked an identifier, removed a needed fact, or deferred the prompt? Can I reproduce that result with the frozen configuration? |
| Instructor or reviewer | Does the evidence support the comparison? Can I trace a reported error from the source annotation to the final preview? |

### Worked acceptance scenario

Use the proposal’s landlord email as a mixed-case fixture. The tenant asks for a summary of the repair arrangements. The expected redaction replaces “Maya Chen” with `[PERSON_1]` and the entire “18 Willow Street, unit 4B” with `[HOME_ADDRESS_1]`. June 3, 2 to 4 p.m. and the instruction to make sure someone is home stay visible. The evaluator counts any surviving part of the private address as exposure and any removal that touches a required detail as damage. The demo shows actual detector outputs and user corrections separately.

**Core scope.** One user, one short English text at a time, one local computer. Support plain text and a small synthetic example library. Start with a 1,200 Python-character input limit and enforce each model's actual token budget separately. Benchmark prompts must fit all frozen budgets. The team will verify the limit in the pilot. File uploads, external LLM submission, user accounts, cloud storage, undo across sessions, other languages and identity-inference attacks are outside the first release.

**Detector configurations.** Rules only uses a deterministic scanner and handwritten context rules. System 1 uses the same scanner with the general English Laya checkpoint (`convaiinnovations/laya`). The generative detector uses Qwen3-4B Q4_K_M GGUF and discovers candidates from the original prompt. The optional offline fine-tuning experiment adds trained configurations of the same System 1 detector after the November 17 decision. The product exposes three detector choices and the training workflow is a separate research activity.

<!-- PAGEBREAK -->

### Policy and annotation requirements

| Category | Example treatment in the study |
| --- | --- |
| Private person's name | REDACT “Mira Chen” in a student's personal note. KEEP “Jordan” in “summarize tourism in Jordan.” REVIEW a mention with insufficient context. |
| Email address | REDACT an individual's contact address. KEEP a mailbox explicitly described as public organizational support. A domain alone does not establish its status. |
| Phone number | REDACT a personal callback number. KEEP an explicitly public office switchboard. Include extensions when part of the sensitive value. |
| Address | REDACT a private residence including its unit. KEEP an explicitly public venue needed for directions. REVIEW an address of unclear ownership. |
| Date of birth | REDACT the full stated birthday. KEEP deadlines, appointment dates and ordinary event dates under this study policy. |

A prompt may contain someone's private details, public facts and ambiguous material at once. Apply the policy to individual mentions, including repetitions. Mark exactly the characters that identify the value. Exclude introductory labels and punctuation unless they are part of the value. Tag a safe fact as task-relevant only if the annotator can explain what the request loses when it is removed. Store that reason before looking at detector output.

### Interactive workflow and acceptance criteria

| ID | Required behavior and acceptance evidence |
| --- | --- |
| P01 Input and selection | Paste text, choose Rules only, System 1 decision model or Generative LLM, then Analyze. Empty or over-limit text receives an actionable message. Rules mode works with both checkpoints absent. |
| P02 Inspect | Display original and proposed text, marked passages with category and action, detector identity and elapsed time. “No matches found” invites inspection. Never describe a result as guaranteed anonymous. |
| P03 Resolve | Mark uncertain passages REVIEW. Block export until the user chooses keep or redact for each. Allow a user to add a removal for a missed passage by exact quote and occurrence, and reverse a proposed removal. |
| P04 Export | Offer an explicit copy/download action for the current reviewed text. Changing input, detector or policy invalidates the previous result and its export control. Preserve whitespace and all unselected text. |
| P05 Clear and recover | Clear resets prompt, preview and review state. Missing weights identify the selected unavailable detector. Failed analysis offers a manual retry or an explicit choice of another detector. |

<!-- PAGEBREAK -->

### Research requirements

**P06 Reproducible comparison.** The core batch runner accepts a fixed dataset, policy and three detector configurations. It emits one record per configuration per prompt, including failures. A valid core held-out run has 600 attempted records for 200 prompts. Include dataset and model revisions, hashes, detector settings and the scanner and policy versions. Isolate manual corrections from automated outputs. Archive any approved training comparison separately, keyed by checkpoint and seed.

**P07 Ground truth.** Assemble 60 scenario families with five fictional prompts per family, adapting suitable public examples and adding original scenarios. Use Nemotron-PII first and Gretel PII Masking English v1 as the fallback. Record source revision, license, row ID and modifications for adapted passages. Allocate 20 families to development (100 prompts) and 40 to held-out testing (200 prompts). Keep related documents, templates and paraphrases in one partition and keep optional training groups separate from both. Two reviewers independently mark sensitive spans, KEEP lookalikes, REVIEW cases and task-relevant safe details with reasons. Audit imported entity spans against the project policy and add the required safe labels. Record agreement and resolve disagreements before freezing. Keep gold labels out of detector input. See the [dataset research note](05-dataset-research.md).

**P08 Report both costs.** A sensitive span is exposed if any part survives in the automatic preview. A required safe detail is damaged if a removal intersects its labeled evidence. Publish both rates, counts, sample sizes and family-level paired uncertainty intervals. Include prompt-level leakage, safe-only false positives and results by category. Report valid previews, automatic export coverage, review requests and technical failures for each mode.

**P09 Reliability and privacy.** After local model setup, analyzing a prompt works with outbound networking disabled. Routine logs contain event codes, durations and sizes only. Deleting a session removes its in-memory review state. Persistent benchmark records are restricted to fictional examples. The system runs locally, but people can still disclose private data by copying a missed identifier.

**P10 Accessibility and usability.** Each action has a text label. Use category names and REDACT/REVIEW labels as well as color. A keyboard user must be able to select a detector, inspect a finding, resolve it and export. Read Unicode names consistently and display typed placeholders in a copyable plain-text preview.

**P11 Optional privacy fine-tuning.** On November 17, 2026, proceed only when the three core detectors run through validation and preview, independent review confirms at least 90 of 100 proposed training decisions across REDACT, KEEP and REVIEW and all detected errors are corrected, a local pilot saves and reloads a checkpoint that returns valid actions, and the remaining pre-freeze work fits 30 additional person-hours without delaying the core study. The optional pool targets 1,000–3,000 curated candidate decisions, using the same scanner, input format and policy as the base model. Run one supervised recipe with three prespecified seeds, then compare each result against the base checkpoint on the same held-out prompts. REVIEW is an explicit learned choice. Record NO-GO when a gate fails. Record unfinished work at the November 24 freeze as incomplete and exclude it from comparative claims.

### Definition of done

- Run the same mixed example through all three modes and explain each resulting edit. Demonstrate a public detail incorrectly flagged or a genuine miss from the pilot, provided one occurs.
- Demonstrate blocked export for uncertainty, invalid model output and a stale preview. Demonstrate that the rules-only path runs with the model directories unavailable.
- Verify offline operation after setup, inspect application logs for a synthetic sentinel and rerun a frozen synthetic subset. Publish the raw counts behind every reported rate.
- Deliver the prototype, benchmark and annotation guide, configuration manifest, evaluation report and class demonstration. Success requires an interpretable comparison. A model beating the rules baseline is an empirical outcome.
- For a completed stretch experiment, add the checkpoints, training provenance and recipe, and the paired before/after report for every seed. Report unchanged or worse results as well as improvements. A NO-GO decision or incomplete extension leaves the core acceptance criteria in force.

### Questions for the pilot and team

**Can users spot a miss without relying on color?** The UI owner will have a teammate complete three scripted tasks with the keyboard before November 24. Record the point of failure and revise the controls.

**How often will review interrupt an ordinary prompt?** Literature cannot establish this for the team's policy and prompt mix. The evaluation owner will report the review rate with the test distribution and document review-heavy cases. Avoid generalizing that rate to everyday use.

**Which dates govern the work?** Use November 17 for the stretch decision, November 24 for the experiment freeze, and December 2–9 for analysis and presentation. Use the course's official instructions for submission dates.

**Design sources.** [Privacy and utility evaluation in TAB](https://aclanthology.org/2022.cl-4.19/) and [Streamlit local configuration](https://docs.streamlit.io/develop/api-reference/configuration/config.toml).
