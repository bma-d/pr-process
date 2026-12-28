# Batch Super-Review-Auto-Fix Step 02: Process Current PR

## Purpose
Run the ordinary single-PR route for the current batch PR, including conflict handling before `super-review-auto-fix`.

## Current Context
- Available: batch ledger, current PR target, goal state, side-effect scope, and invocation checkout.
- Out of bounds: processing other PRs, skipping source-truth re-resolution, merging, approvals, request-changes, branch deletion, deployment, and unchosen branch files.

## Preconditions
- Step 01 validation passed.
- Current ledger row is `pending` or `needs-iteration`.
- Push is explicitly requested when this step is expected to update PR heads.

## Actions
1. Call `get_goal` before starting or repeating a PR.
2. Run the normal single-PR `pr-process` entry for the current PR with a per-PR intent string that excludes batch trigger words such as "every PR" or "all PRs" so it cannot recurse back into this batch route. The per-PR intent should include:
   - `super-review auto-fix`
   - `push`, only when the user explicitly requested push for the batch.
   - conflict/update-base wording from the user when present.
3. Let ordinary Step 01 source truth choose higher-priority routes:
   - if the PR is closed, merged, draft, inaccessible, or otherwise terminal, record the terminal state and blocker/status in the batch ledger.
   - if source truth reports merge conflicts, process the existing `rebase-resolve-conflict` branch before any broad review claim.
   - if conflict resolution needs a PR-head push to make the branch reviewable but push is not authorized, mark the current PR blocked instead of claiming `super-review-auto-fix` can run against the still-conflicted remote head.
   - if conflict resolution pushes a rebased/resolved head, re-run ordinary Step 01 for the same PR so `super-review-auto-fix` runs against the current pushed head.
4. Run `super-review-auto-fix` for the current current-head PR unless a higher-priority blocker prevents it.
5. Consume side effects through the common side-effects step when route plan authorization includes requested, denied, or ambiguous actions.
6. After every push:
   - record old remote head.
   - record local post-fix head.
   - record pushed head.
   - read back GitHub `headRefOid`.
   - fail closed if read-back does not match.
7. Update the current ledger row:
   - `originalHead`
   - `currentHead`
   - `conflictStatus`
   - `iterations += 1` when `super-review-auto-fix` ran.
   - pushed commits and read-back heads.
   - verification commands.
   - blockers or terminal status.

## Exit Criteria
- Current PR has either:
  - completed conflict handling when needed, `super-review-auto-fix`, validation, requested push/read-back, and is ready for sufficiency review.
  - a terminal non-processable state.
  - an exact blocker.
- Head lineage is recorded for every mutation.
- Side-effect plan accounts for every requested, denied, and ambiguous action.
- No unauthorized merge, approval, request-changes, close, branch deletion, deployment, or unrelated posting occurred.

## Allowed Outputs
- Updated current PR ledger row.
- Per-PR source-truth artifact paths.
- Conflict-resolution summary.
- Super-review-auto-fix summary.
- Side-effects-plan summary.
- Push/read-back evidence.
- Exact blocker.

## Handoff
- Validate this step via `validations/batch-super-review-auto-fix/02-process-current-pr.md`.
- If blocked or validation fails, read [../04-self-heal-proposal.md](../04-self-heal-proposal.md), then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- Otherwise read [03-review-sufficiency.md](03-review-sufficiency.md).
