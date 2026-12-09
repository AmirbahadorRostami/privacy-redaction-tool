# Demonstration checklist

## Prepare

- Install the locked UI and both local model runtimes using the [README](../README.md#manual-local-model-setup). Include `--extra ui --extra laya --extra qwen` in the same `uv sync --locked` invocation so all three extras stay installed.
- Verify the pinned asset inventories and use a local browser. Launch with `uv run --locked --offline --no-sync python -m redact.cli ui`, then open `http://127.0.0.1:8501`. Verify loopback operation before the rehearsal.
- Use the same fictional text for each detector. This script combines the repeated-date development example with an ambiguous email so the Rules run can demonstrate a review gate.

> My birthday is May 12. The application deadline is May 12. Contact maya@example.com to discuss the plan. Summarize the deadline.

## Rehearse the workflow

1. Run **Rules**, **Base Laya** and **Qwen3-4B** one at a time on that text. Capture each automatic outcome before changing it. Point out the two identical dates and the policy reason to protect the birthday while keeping the application deadline. Show any detector errors as observed.
2. In Rules, show the unresolved contact finding and unavailable download. Resolve the finding using **Keep finding** or **Redact finding**. If a detector misses a span, demonstrate **Add redaction** using the exact quote and its one-based occurrence.
3. Download the current redacted text once the preview is ready. Check the downloaded UTF-8 file contains the intended placeholder and preserves the deadline.
4. Edit the prompt or switch detectors and show that the previous export is unavailable. Select **Clear** at the end.
5. Use the report's aggregate tables for study conclusions. Keep the demo input and any captured output fictional. Confirm the actual course submission requirements with H16.
