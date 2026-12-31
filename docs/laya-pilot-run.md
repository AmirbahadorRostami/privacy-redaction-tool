# Laya training check on the study Mac

L03 trained the real pinned English checkpoint once on December 30, 2026 (Toronto), with Amir's permission. It shows that training, saving, offline reload and preview work on this Mac. It says nothing about accuracy. Amir accepted it as the LH02 pilot on December 30, 2026 (Toronto). Person-hours were not recorded and supervision was not estimated, so LH03 still needs that estimate.

**Setup.** M2 Max, 32 GB, macOS 27.2.1, Python 3.11.15, Laya 0.4.31, torch 2.15.0 and transformers 5.22.2 from the lockfile. Code at `28b88fb6f08e2a02ea257d13fa15546c47fa5426`, in a fresh clone. The commands are in the [training workspace](../data/training/README.md#train-and-reload-one-checkpoint). Input was the 18 fictional decisions in `data/training/pilot-decisions.json`: 8 REDACT, 7 KEEP and 3 REVIEW.

| Measure | Result |
| --- | --- |
| Export | 18 accepted, 0 rejected |
| Recipe | Seed 1, 1 epoch, micro-batch 1, accumulation 8, full encoder |
| Training items | 18, with 0 skipped and 0 calibration items |
| Optimizer updates | 3 of 3 planned |
| Mean loss | 1.289 |
| Device | MPS, with CPU fallback off |
| Training time | 155.6 s, including model loading and hash checks |
| Peak memory | 10.8 GB allocated on MPS (sampled after each step) and 2.9 GB process memory. These may overlap |
| Swap in use, whole system | 4.4 GB before and 10.0 GB after, with other apps open |
| Offline reload | New process, 12.9 s, valid choices for all 4 candidates and a preview for all 3 prompts, 1 with no candidates |
| Base model | All seven file hashes unchanged |
| Tests on the Mac | 718 passed, 0 skipped |

Example digest `a3d38eccdb974438e26f7aab1496e38faa36edfb36c028fc93294109422f5077`. Inventory digest `6af1252e750470dcfcb3164ad2d9896ae2279c5564176c6371cf3d17bbe4ea62` for `laya-ft-s1`.

**Decisions.** The reload check returned REDACT for all four candidates. One was the date in “Due May 12.”, which the policy would keep. Three updates on 18 examples cannot support a quality claim, and base Laya was not run on the same prompts.

**Estimate.** The run took about 8.6 seconds per decision. That includes loading, but these prompts are short, so longer examples may take more time. At that rate one epoch takes about 2.4 hours for 1,000 decisions and 7.2 hours for 3,000. Three seeds at one epoch would take about 7 to 22 hours, and more epochs multiply that. The rate comes from one short run under memory pressure, so close other apps and time a longer run before fixing the recipe.
