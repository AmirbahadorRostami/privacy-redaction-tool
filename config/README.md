# Versioned configuration

`assets.schema.json` defines the asset inventory format. `assets.json` starts empty: no weights or dataset files have been acquired or verified by A01.

For each acquired file record `asset_id`, `kind` (`model` or `dataset`), `source` (upstream URL), `revision` (immutable upstream commit or release identifier), `filename` (relative local asset path), `license` (SPDX identifier or a reference to retained terms) and its actual 64-character lowercase `sha256`. Use one record per file; retain upstream notices and attribution with the asset inventory. Verify hashes again before a frozen run. Do not use mutable branch names as revisions.

The schema checks structure; it cannot establish licensing rights, revision immutability or agreement with actual file bytes. Local verification belongs to H03/H04 and the later manifest tooling. Policy loading is A02; no approved policy is invented here.

Keep model bytes under ignored `model-assets/` or outside the repository. Keep machine-specific settings in ignored `config/local.*` files. Never put interactive text or credentials in tracked configuration.

## Privacy policy

`privacy-policy-v1.0.json` contains approved policy sections 1–8 and schema version 1. Load it from an explicit local path with `redact.policy.load_policy`; freeze the returned SHA-256 revision alongside the policy ID. See [shared contracts](../docs/shared-contracts.md).
