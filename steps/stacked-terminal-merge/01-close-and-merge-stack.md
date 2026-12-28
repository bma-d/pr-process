# Stacked Terminal Merge Step 01: Close and Merge Stack

## Purpose
Execute a concrete stacked PR processing request, including closing explicitly superseded PRs when named, running the broad PR review skill for every listed stack PR on the exact merge-candidate head, and landing the supplied stack in dependency order only after review passes or is terminally non-blocking.

## Current Context
- Available: user request, invocation checkout, `gh`, git remote metadata, prior split/review artifacts when named or locally known, the broad PR review skill, and host goal tools when multiple PRs are involved.
- Out of bounds: auto-fix unless explicitly requested, approvals, request-changes, deployment, resolving review threads, deleting branches, and discovering unrelated PRs.

## Preconditions
- The user requested stacked PR processing with concrete PRs, or explicitly requested close and/or merge side effects.
- The PRs to close are concrete when close is requested; the PRs to merge are concrete, or the user explicitly requested open-PR discovery.
- The merge stack order is explicit from the user or can be inferred from PR base/head topology.
- The broad PR review skill is available, or a branch-approved isolated main-thread fallback is available and records the same review domains; otherwise block before merging the affected PR.
- Push, retarget, rebase/conflict resolution, and read-back are implicit route side effects when needed to land the concrete stack. Explicit user denial of any of these actions blocks that action and records the exact stack blocker.

## Actions
1. Resolve repo and target PRs from source truth:
   - use `gh pr view` for every close and merge target.
   - record PR number, state, draft state, base, head, head OID, merge state, URL, and title.
   - if a target is missing, inaccessible, draft, already closed, or already merged, record the terminal state before mutating anything else.
2. If more than one PR is in scope, call `create_goal` or `get_goal` if a goal already exists. If goal tools are unavailable, continue only when the request is a direct terminal side-effect request and record `goal: unavailable`.
3. Initialize a `pr-process.stacked-terminal-merge.v1` ledger:
   - `repo`
   - `closeTargets`
   - `mergeStack`
   - `sideEffectAuthorization` with requested merge, rebase/conflict-resolution, push, retarget, and read-back for the listed stack; requested close only for explicitly named close targets; denied approval/request-changes/deploy/branch-delete unless explicitly requested.
   - per-PR `originalHead`, `currentHead`, `rebasedHead`, `pushedHead`, `readBackHead`, `superReview`, `mergeCommit`, `validation`, and `blockers`.
4. Create a fresh temp clone under `~/.local/cache/pr-process/`. Do not delete existing cache dirs. The invocation checkout stays read-only.
5. Close superseded PRs only when explicitly requested:
   - use `gh pr close --delete-branch=false` unless branch deletion was explicitly requested.
   - read back PR state and closed timestamp.
6. Merge stack bottom-up:
   - fetch the target base and current PR head before each PR.
   - for the first PR, require source-truth mergeability or exact local evidence that the head is already mergeable to the target base.
   - after a lower PR squash merge, fetch the target base again before touching the next PR.
   - when an upper PR still contains already-merged lower stack commits, rebase only the upper delta onto the refreshed target base using the prior base branch head as the upstream boundary.
   - validate the current or rebased head with scoped commands from the prior split/review artifact when available; otherwise run the smallest repo-native checks that cover the changed package or record the exact missing validation.
   - push rebased upper PR heads with `--force-with-lease=<branch>:<oldRemoteHead>` and read back `headRefOid`.
   - retarget each upper PR to the final target base, usually the repository default branch, after push/read-back.
   - wait for GitHub `mergeStateStatus` to become `CLEAN`; if it stays `DIRTY`, attempt local conflict resolution in the temp clone as part of this route, validate the resolved head, push with force-with-lease, and read back the PR head. Block only when the conflict cannot be resolved, validation fails, the remote head moved, or the user explicitly denied a needed side effect.
   - run the broad PR review skill against that PR's exact merge-candidate head after any needed rebase/conflict-resolution/push/read-back/retarget and before merge.
   - record broad PR review artifact/path or isolated fallback notes, reviewed head, review domains, finding counts, and terminal decision in per-PR `superReview`.
   - if the broad PR review skill reports unresolved material findings, stale-head evidence, missing review coverage, or a required-reviewer blocker, do not merge that PR or any higher PR; record the blocker and hand off the findings.
   - merge with the repository-accepted method. If merge commits are rejected and squash is accepted, use squash and record the fallback.
   - never delete branches unless explicitly requested.
7. Build a terminal side-effect artifact:
   - schema `pr-process.stacked-terminal-merge.v1`
   - all requested close, push, retarget, and merge actions.
   - all denied/ambiguous side effects.
   - per-stack PR broad PR review evidence for the exact head that was merged, or exact blockers for unmerged PRs.
   - final read-back for every target.
   - final base commit.
8. If a superseded original PR was replaced by the stack, compare the final target base against the superseded head for the relevant changed paths when feasible, and record empty diff or exact mismatch.

## Exit Criteria
- Every requested close, push, retarget, conflict-resolution/rebase, and merge action is completed, terminal-not-applicable, or blocked with exact evidence.
- Every push has old remote head, local rebased head, pushed head, and GitHub read-back head.
- Every merged PR has broad PR review evidence tied to the merged head and a terminal non-blocking decision before merge.
- Every merge has source-truth read-back with merge commit and timestamp.
- Denied side effects caused no mutation.
- Final report names the temp clone, ledger/artifact path, verification, side effects, head lineage, and blockers.

## Allowed Outputs
- Stacked terminal merge ledger.
- Per-PR broad PR review artifacts or blocker evidence.
- Push/read-back evidence.
- Retarget evidence.
- Merge read-back evidence.
- Final base/tree comparison evidence.
- Exact blocker.

## Handoff
- Validate this step via `validations/stacked-terminal-merge/01-close-and-merge-stack.md`.
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
