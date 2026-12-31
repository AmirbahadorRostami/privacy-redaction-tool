# Repository instructions

These instructions apply to every implementing, reviewing, and coordinating agent in this repository. Read them before changing files. Follow the user's explicit instructions when they differ. Use `AGENTS.md` with this capitalization so agents discover it automatically.

## Project context

Build a local Python privacy-redaction tool and a reproducible comparison of rules, base Laya, and Qwen3-4B. Read `docs/proposal.docx`, `docs/high-level-design.md`, `docs/implementation-plan.md`, `docs/project-backlog.md`, and `docs/dataset-research.md` before taking a task. The proposal establishes scope, the design defines behavior, the implementation plan orders delivery, and the backlog tracks work.

- Target arm64 Python 3.11 on an Apple M2 Max with 32 GB memory; use Streamlit and pytest when the application is scaffolded.
- The five categories are PERSON, EMAIL, PHONE, HOME_ADDRESS, and DOB; actions are REDACT, KEEP, and REVIEW.
- Rules and Laya share candidate discovery. Qwen discovers passages independently. All share validation, rendering, review, and evaluation.
- Keep the rules path independent of model packages and assets. Load pinned models locally; keep interactive text in memory and out of logs.
- Preserve exact original Unicode offsets, review/export gates, and the separation of detector inputs from evaluation labels.
- Use fictional development fixtures. Do not open held-out gold labels during development or training, replace independent human annotations with agent judgments, or mark human tasks accepted on someone's behalf.
- Keep descriptive document filenames without numeric or date prefixes. Update references when renaming documents.

## Roles and task ownership

The coordinator assigns task IDs from `docs/project-backlog.md`, checks dependencies, and coordinates shared-file changes. Each implementation task has one owner, one branch, one worktree, and one PR. Parallelize only independent tasks with agreed interfaces. Do not start all backlog items automatically.

Before claiming a task, inspect the latest `main`, open PRs, and the coordinator's assignments. The coordinator serializes claims; if a task is already owned, coordinate instead of duplicating it. Do not edit another agent's worktree, checkout, branch, or task record.

Every agent must update the backlog for the task they are implementing or reviewing. Record the actual state as work progresses, including blockers and handoffs. Commit and push each material state transition to the task branch. The backlog on `main` is the last merged snapshot; for an active task, its PR branch contains the current record. The task PR links to that record. Report the state locally if publishing is blocked; never claim it is synchronized when it is not.

## Backlog states and evidence

Use these values in each task table's State column:

| State | Meaning |
| --- | --- |
| TODO | Unclaimed. |
| IN_PROGRESS | Assigned owner has started in an isolated branch/worktree. |
| BLOCKED | Progress requires a named dependency or decision; record previous state and next action. |
| AGENT_REVIEW | Implementation is verified, a PR exists, and an independent agent is reviewing it. |
| CHANGES_REQUESTED | Reviewer identified unresolved changes; implementation owner is addressing them. |
| HUMAN_REVIEW | Independent review has no outstanding requests; awaiting a human's final approval. |
| MERGED | PR is confirmed merged into `main`; cleanup remains. |
| CLEANUP_PENDING | A specific cleanup or closeout action is blocked or still outstanding. |
| DONE | The merge, required cleanup, and completion record are verified. Chat-attached local worktrees and their checked-out branches may remain. |

For every active task, add a Task activity entry in the backlog with: task ID, owner, current state, date/time with timezone, branch, absolute worktree path, base revision, PR URL, scope and dependencies, verification commands/results, reviewer identity and reviewed commit, unresolved findings, next action, and ultimately merge revision and cleanup results. Update only your task's row and activity entry, plus the previous task's completion record (see [final bookkeeping](#merge-cleanup-and-final-bookkeeping)). Never replace the backlog from a stale copy or reset another task's state. Human tasks use these states where applicable, but require the accountable human's evidence and acceptance.

## Implementation workflow

1. **Prepare isolation.** Inspect repository status and preserve pre-existing changes. Fetch `origin` and branch from current `origin/main` after dependencies have merged. Use the platform's managed worktree tool when available, then create a named branch if it starts detached. Otherwise use an ignored `.worktrees/<task-id>-<slug>` directory with `git worktree add`. Branch names: `task/<task-id>-<slug>` or `chore/<task-id>-<slug>`. Never implement directly on `main` or share a writable worktree.
2. **Claim and publish.** Set IN_PROGRESS and create/update the task activity entry. Commit the claim, push the task branch, and open a draft PR against `main` early to make ownership visible. If the remote cannot be reached, record the blocker and keep local evidence; PR publication is still required before review can be completed.
3. **Build test first.** Follow the TDD rules below, satisfy the task's acceptance criteria, and keep scope bounded. Update progress and blockers in the backlog. Commit coherent changes with the task ID in the message.
4. **Verify.** Run the relevant checks and the entire available test suite. Inspect the diff for scope, accidental files, secrets, and sensitive data. Reconcile shared-file changes against current `main`, resolve conflicts, and rerun affected verification. Record the commands, results, environment limitations, and commit being submitted.
5. **Request independent review.** Set AGENT_REVIEW, push, and hand the PR to a new reviewer agent. Supply the task ID, acceptance criteria, base/head SHAs, PR URL, and test evidence. The implementing agent cannot approve its own work.
6. **Resolve findings.** For change requests, set CHANGES_REQUESTED and address them using TDD. Push the fixes, rerun checks, and return to AGENT_REVIEW. Repeat with the independent reviewer until no requests remain. Do not dismiss findings without evidence and reviewer agreement.
7. **Hand off to a human.** Record the independent review result, set HUMAN_REVIEW, push, and mark the draft PR ready. Give the human the PR, verification evidence, and material limitations. Retain the worktrees and branches for feedback. Agents must not merge, enable auto-merge, bypass checks, or treat agent approval as human approval. A human performs the final review and merge; an agent may merge only after explicit human authorization for that PR.
8. **Close after confirmed merge.** Follow the closeout procedure below. Do not mark DONE merely because implementation or agent review is finished.

## Test-driven development

For each new behavior or bug fix, write a focused pytest test first and run it. Observe a failure for the intended missing behavior, then write the smallest implementation that makes it pass. Refactor with tests green and repeat. A broken import or environment problem alone is not behavioral RED evidence. For refactoring, establish the necessary behavioral coverage before changing production code.

- Record RED and GREEN commands/results in the task activity entry and PR. Do not invent evidence or silently write tests after implementation.
- Test real behavior and acceptance criteria, including errors and boundary cases. Use controlled fakes only at external boundaries; model integration checks must also exercise the real pinned runtime when required by the task.
- Model assets and network access must not be required by the rules-only unit suite. Distinguish stub tests from actual local-model verification.
- Before review, run the full available suite as well as targeted tests. Report existing failures and skipped checks explicitly. A suite with no collected tests is not a passing application suite.
- Documentation-only, file-renaming, and repository-configuration changes use appropriate validation such as link checks, ignore-rule checks, and diff inspection; do not invent product tests for prose. Any executable behavior introduced in such a task still requires TDD.
- The A01 scaffold acceptance suite runs with `uv run --locked pytest`. Follow README.md for Python 3.11 setup. Schema tests do not establish detector correctness or real-model compatibility; run the relevant behavior tests as later tasks add them.

## Independent reviewer workflow

The reviewer must be a fresh agent who did not implement the change. It creates a separate worktree and branch at the PR's exact head, using `review/<task-id>-<short-head-sha>`; never review inside the author's writable worktree. Read these instructions, the task, acceptance criteria, and diff, then independently run the relevant verification and full available suite. Check behavior, regressions, privacy boundaries, TDD evidence, scope, and backlog accuracy. Do not merely accept the author's reported results or simulate unavailable hardware checks.

Publish actionable findings against the reviewed commit in the PR and update that task's backlog activity. Coordinate bookkeeping changes through the implementation owner so unrelated work is not overwritten; the reviewer supplies the exact record and verifies that it was committed. Record CHANGES_REQUESTED or a no-outstanding-requests result, commands/results, limitations, and reviewer identity. If the available account cannot submit a formal approval (for example, author and reviewer share a GitHub account), use a clearly labeled PR review comment; it is agent evidence, not human approval. Review-only branches must not contain product fixes; return fixes to the implementation owner.

Approval applies only to the reviewed product/configuration diff. Subsequent behavioral, configuration, dependency, or merge-conflict changes require another review. After a bookkeeping-only commit recording the review, verify that only the agreed backlog or PR metadata changed and record the final head in the PR comment. Review is complete only when no change requests remain and verification limitations are disclosed to the human.

## Merge, cleanup, and final bookkeeping

After a human merges, confirm the PR reports merged and record its merge/squash revision; branch ancestry alone is insufficient for squash merges. Fetch `origin`, verify the integrated result with appropriate checks, and record MERGED. If the merge result fails verification, preserve the workspaces, report the problem, and open a separate corrective task; do not report DONE.

Keep local worktrees attached to Codex chats and their checked-out branches. These can remain after task completion.

Inventory the other task-owned implementation and reviewer worktrees for uncommitted, unpushed, untracked, and needed ignored files. Preserve anything required before cleanup. Remove those worktrees using the platform archive tool for managed worktrees or `git worktree remove` for manual ones. Never use force removal to discard unrecorded work. Delete the remote task branch and the remaining task-owned local branches after confirming their changes are merged or otherwise safely recorded. For squash merges, verify the PR head and merge result explicitly before deleting a branch that Git does not recognize as merged. If required cleanup fails, record CLEANUP_PENDING with what remains.

The merged PR cannot contain facts learned after its merge. Therefore the coordinator records the merge revision, integrated verification, and actual cleanup outcomes in the **next task's PR**, as a separate commit covering only the finished task's row and activity entry. Do not open a status-only PR. Until the next PR opens, or if none is planned, post the same facts as a comment on the merged PR. The backlog may show HUMAN_REVIEW until then, and dependent tasks can start once GitHub confirms the merge. Set DONE when required cleanup is complete. If required cleanup remains, record CLEANUP_PENDING. The next PR's independent review covers this record. Never push status changes directly to `main`.

## Repository hygiene

- Keep `.gitignore` exclusions for worktrees, Python environments/caches, secrets, model assets/checkpoints, raw/private data, and local runs. Ignore rules do not untrack existing files.
- Commit reviewed synthetic fixtures, policy/configuration, lockfiles, dataset provenance, and deliberately curated synthetic result archives. Do not blanket-ignore JSON, CSV, JSONL, or all data.
- No real personal information, credentials, interactive prompts, or model binaries in Git or PR evidence. Keep evidence fictional or sanitized.
- Preserve unrelated user work. Do not rewrite shared history, force-push, or delete unrelated branches. Resolve backlog conflicts one task at a time while retaining all records.
- PRs use `.github/pull_request_template.md`. Server-side review/branch protection is separate from these instructions; do not claim enforcement without checking the repository settings.
