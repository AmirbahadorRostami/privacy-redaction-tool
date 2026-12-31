# Privacy-specific Laya training workspace

Follow the [active backlog](../../docs/project-backlog.md) and [feasibility decision](../../docs/implementation-plan.md#feasibility-decision). The [original NO-GO](../../docs/stretch-decision-manifest.json) applies to the frozen core comparison. The follow-up allows a small compatibility pilot on fictional examples before the blind label audit. Scaling requires a separate human GO.

Keep source groups disjoint from both benchmark splits. Store local rows, linkage manifests and blind audit packets in ignored `data/training/local/`. Use ignored `checkpoints/` for derived weights and distinct ignored `runs/` directories for pilot, training and evaluation outputs. Keep the original model inventory unchanged. Commit only deliberately reviewed, sanitized documentation and reproducibility metadata. Never use interactive prompts or held-out labels as training data.
