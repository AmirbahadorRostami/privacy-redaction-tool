# Fictional development smoke fixtures

`inputs.json` contains 20 development-only fictional prompts and hand-selected neutral candidate spans. `proposed-labels.json` contains separate agent-drafted actions/reasons and coverage tags, not human-approved benchmark labels. No test labels, model outputs or approval record are stored here.

Rohan must review/correct the labels before predictions are inspected. A separate local approval assertion binds exact input, proposed-label and policy hashes. See [probe instructions](../../docs/smoke-probes.md). Preserve these examples and their related variants in development; H05 must approve final scenario grouping and allocation before the benchmark is frozen.
