# Repository instructions

These rules apply to every agent working in this repository. Amir's explicit instructions win where they differ.

## Project

A local Python tool that redacts personal information from prompts, and a reproducible comparison of rules, Laya and Qwen3-4B. Work targets arm64 Python 3.11. Study runs use the 32 GB M2 Max.

Before a task, read this file, the task's row in `docs/project-backlog.md` and the documents that row links to. For Laya tasks (L and LH IDs), also read the task's entry in `docs/implementation-plan.md` and the Privacy-specific Laya and Paired follow-up evaluation sections of `docs/high-level-design.md`. `docs/core-project-backlog.md` is an archive. Open it only to look up past evidence.

## Rules that protect the study and people's data

Do not relax these to save time. If a task seems to need an exception, stop and ask Amir.

1. **Held-out labels stay closed.** Never open, print or search the restricted test labels under `data/local/h07`, or any copy of them, during development or training. The accepted development labels may be used for development measurements only. Test labels may be joined only after every prediction archive for the new evaluation is complete and verified. Never pass labels to a detector.
2. **Test data stays out of training.** Keep all benchmark prompts, development and test, and their near-duplicates out of gradient updates. Never use test labels, errors or predictions, including those from the finished core study, to design training examples, tune the recipe or choose a seed.
3. **Human judgments are human.** Never replace a person's labels, ratings, acceptance or decision with an agent's, or record one they have not given. This covers Amir, Rohan and Amerta. In a blind step, keep the agent's proposals hidden until Amir's labels are saved.
4. **Frozen evidence stays frozen.** Do not change or overwrite core archives, manifests, base model pins or the approved privacy policy. New work gets new names. Fix the recipe, seeds and analysis before a run, and report failed or worse runs too.
5. **Nothing private in Git.** This repository is public. Never commit or paste into a PR real personal information, credentials, interactive prompts, raw or unreviewed source data, restricted labels or model files. Do not loosen `.gitignore` protections without review. Use fictional examples. Keep interactive text in memory and out of logs.
6. **Product guarantees hold.** Load pinned models from local files and never send prompt text to a remote service. Preserve original Unicode offsets and the review and export gates. The rules detector and its tests must run without model packages, model files or network access.
7. **Amir merges.** Agents never bypass checks, push to `main` or force-push. They merge or enable auto-merge only when Amir explicitly authorizes it for that PR.

## Workflow

1. **Start.** Take only a task that Amir or the coordinator assigned, once everything in its Needs column is met on `origin/main`. Where the row names an outcome, DONE is not enough: "LH03 GO" needs Amir's recorded GO. A documented blocker counts where the row allows one. Fetch, check open PRs for overlap, and branch from current `origin/main` as `task/<id>-<slug>`. Use a separate worktree if anyone else is working in the same checkout. Leave other people's branches, worktrees and uncommitted changes alone. Push the branch early so the work is visible.
2. **Build.** For new behavior or a bug fix, write a failing test first, then make it pass. Documentation and configuration need a suitable check instead, such as links or a diff read.
3. **Check.** Run the full test suite and read your own diff for scope, secrets and stray files. Say what you could not check. Never describe a fake-model test as a real-model run.
4. **Review.** Get an independent review where the next section requires one, and fix what it finds.
5. **Hand off.** In the same PR, set the task's backlog row to DONE and link the PR, but only if the PR meets all of the row's acceptance evidence. For LH tasks, that includes Amir's recorded labels, decision or sign-off. Otherwise leave it IN_PROGRESS. DONE takes effect when Amir merges. Do not open a separate status PR.
6. **After the merge.** Once GitHub confirms the merge, delete the task's branch and worktree. First run `git status --ignored` and move any needed labels, packets, runs or checkpoints to safe storage, because `git worktree remove` deletes ignored files without warning. Never force removal. Keep worktrees attached to a chat. If `main` is broken, tell Amir and open a fix.

One PR can cover several small related tasks. Split it when a later step must not start until the earlier one is merged, such as a freeze before evaluation.

## Independent review

A fresh agent that did not write the change reviews any PR that touches:

- code, tests, dependencies or configuration
- data, labels, training, scoring or reported results
- documents that set study rules: the privacy policy, evaluation protocol, experiment freeze, dataset research, high-level design, implementation plan, backlog acceptance evidence or this file

Other documentation and status changes go straight to Amir. If unsure, get the review.

The reviewer works from a separate checkout of the PR head, runs the tests and tries to break the change. It checks behavior, privacy, leakage and whether the claims match the evidence. It posts one PR comment naming the reviewed commit, the findings and what it could not check. After fixes, it rechecks the new changes. A later change to anything on the list above needs another look. An agent review is not Amir's approval.

## Records

- **Backlog row:** TODO, IN_PROGRESS, BLOCKED (with the reason) or DONE, plus a PR link. The PR itself shows whether work is in draft, in review or merged. Edit only your own task's row.
- **Pull request:** what changed, how it was checked, the review result and known limits. This replaces the task activity log.
- **Study evidence:** decisions, sign-offs, run manifests, hashes, counts and deviations stay in the repository, in the document or manifest the task names. A PR description is not enough for these.
