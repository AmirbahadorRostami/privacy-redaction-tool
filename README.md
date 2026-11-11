# Privacy redaction tool

A local Python tool for comparing three privacy detectors while preserving useful prompt details: deterministic rules, a Laya decision model, and Qwen3-4B. The application is planned; this repository currently contains its design and development workflow.

## Project documents

- [Proposal](docs/proposal.docx): research question, scope, and deliverables.
- [High-level design](docs/high-level-design.md): detector contracts, privacy controls, rendering, and evaluation.
- [Implementation plan](docs/implementation-plan.md): milestones, planned package layout, and acceptance checks.
- [Project backlog](docs/project-backlog.md): task dependencies, ownership, progress, and evidence.
- [Dataset research](docs/dataset-research.md): source selection, annotations, split integrity, and optional training.

Documents use descriptive filenames without numeric prefixes.

## Development

Read [AGENTS.md](AGENTS.md) before taking a task. Each implementation agent owns a task-specific branch and worktree, updates the backlog throughout the task, develops with test-first cycles, and opens a PR against `main`. A new agent reviews in a separate worktree. Changes return to the implementer until no review requests remain; a human then reviews and merges. Worktrees and branches are cleaned up after confirmed merge, with a status-only closeout PR recording completion.

The target is arm64 Python 3.11 with pytest and Streamlit on an M2 Max. Task A01 will supply the application scaffold, installation instructions, optional model dependencies, and actual test commands. No application test suite or runnable redaction command exists yet.

Keep model weights, real private data, secrets, and local run output outside version control. Reviewed fictional fixtures and curated synthetic evidence belong in Git. `.gitignore` permits intentionally archived synthetic results under `runs/archive/`.

The workflow is repository guidance. GitHub branch protection and required human reviews must also be configured in repository settings to enforce them server-side.
