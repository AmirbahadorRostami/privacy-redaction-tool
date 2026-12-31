## Task and result

Task ID and link to the task activity entry in `docs/project-backlog.md` on this branch:

Describe the problem, resulting behavior, and acceptance criteria satisfied.

## Verification

- RED: command and observed failure before implementation (or explain why this is a documentation/configuration-only change).
- GREEN: command and observed result.
- Full available suite: command, result, failures, and skips.
- Other checks, environment limitations, and real-model checks if required:

## Independent agent review

- Reviewer identity and separate worktree/branch:
- Reviewed commit SHA and review comment/report:
- Outstanding requests and disposition:

## Human handoff

- [ ] Backlog state and task activity are current.
- [ ] Acceptance criteria and verification evidence are included.
- [ ] A new agent has reviewed the final substantive diff with no outstanding requests.
- [ ] Shared-file conflicts are resolved and relevant checks rerun.
- [ ] Sensitive data, secrets, model assets, and unrelated changes are absent.

Human final review and merge are required. Keep the branch and worktrees until merge is confirmed. The coordinator then verifies the integrated result, deletes the remote task branch, and completes the required worktree and local branch cleanup under `AGENTS.md`. Chat-attached local worktrees and their checked-out branches may remain. Record the verification and required cleanup in the next task's PR, where the task is marked DONE. Do not open a status-only PR.
