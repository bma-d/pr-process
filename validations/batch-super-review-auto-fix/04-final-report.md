# Validate Batch Super-Review-Auto-Fix Step 04

## Scope
Validate only `steps/batch-super-review-auto-fix/04-final-report.md`, the final batch ledger, side-effect artifacts, and goal evidence.

## Checks
- Every target PR appears exactly once with terminal status.
- Every pushed PR has old head, local head, pushed head, and read-back head.
- Every insufficient sufficiency result caused another `super-review-auto-fix` iteration or has an exact blocker.
- Every requested, denied, or ambiguous side effect is represented by a side-effects plan.
- `get_goal` and terminal `update_goal` were called.
- `update_goal(status="complete")` is used only when all PRs are terminal and no required work remains.
- `update_goal(status="blocked")` is used only with repeated blocker evidence and no useful progress remaining.
- Final report includes per-PR ledger, validation evidence, side effects, blockers, and unauthorized side effects not performed.
- No new GitHub mutation occurred in the final report step.

## Pass Criteria
Pass if the final report and goal status match the ledger and no side effect is dropped or invented.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `final_gate`: complete, blocked, or invalid
