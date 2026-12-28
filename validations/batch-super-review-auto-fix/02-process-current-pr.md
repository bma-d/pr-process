# Validate Batch Super-Review-Auto-Fix Step 02

## Scope
Validate only `steps/batch-super-review-auto-fix/02-process-current-pr.md`, the current PR ledger row, and selected per-PR artifacts.

## Checks
- `get_goal` was called before processing or iterating the current PR.
- The current PR was re-resolved through ordinary single-PR `pr-process` source truth.
- The per-PR intent excludes batch trigger words so it cannot recursively select the batch route.
- Conflict handling, when required by source truth, used the existing `rebase-resolve-conflict` branch before broad review claims.
- If conflict resolution needs a PR-head push before review and push is not authorized, the PR is blocked instead of reviewed against the still-conflicted remote head.
- If a conflict-resolution push occurred, the PR was read back and ordinary Step 01 was rerun before `super-review-auto-fix`.
- `super-review-auto-fix` ran against the exact current PR head unless a higher-priority terminal state or blocker prevented it.
- Side effects were consumed through the common side-effects step whenever requested, denied, or ambiguous authorization existed.
- Every push records old remote head, local post-fix head, pushed head, and GitHub read-back head.
- Ledger fields are updated for original/current head, conflict status, iteration count, validation, pushes, and blockers.
- No unauthorized merge, approval, request-changes, close, branch deletion, deployment, or unrelated posting occurred.

## Pass Criteria
Pass if the current PR was processed through existing single-PR routes, with conflict-before-review ordering and guarded push/read-back evidence.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `current_pr_gate`: ready-for-sufficiency, terminal, blocked, or invalid
