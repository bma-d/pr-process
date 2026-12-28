# Batch Super-Review-Auto-Fix Step 04: Final Report

## Purpose
Close the batch goal and report every PR's terminal state, validation, side effects, and blockers.

## Current Context
- Available: complete batch ledger, per-PR source-truth artifacts, push/read-back artifacts, iterative review sufficiency outputs, validation outputs, and goal state.
- Out of bounds: new PR processing, fixes, commits, pushes, posting, approvals, request-changes, merging, thread mutation, and unchosen route files.

## Preconditions
- Every target PR ledger row is `complete`, `blocked`, or terminal non-processable.
- Every mutation has head-lineage and read-back evidence, or is blocked with exact reason.

## Actions
1. Verify ledger consistency:
   - every target PR appears exactly once.
   - every pushed PR has old head, local head, pushed head, and read-back head.
   - every insufficient sufficiency result caused another `super-review-auto-fix` iteration or has an exact blocker.
   - every requested, denied, or ambiguous side effect is represented by a side-effects plan.
2. Call `get_goal`.
3. Call `update_goal(status="complete")` only when all PRs are terminal and no required work remains.
4. Call `update_goal(status="blocked")` only when the same blocker has repeated for at least three consecutive attempts and no meaningful progress remains without user input or external state change.
5. Report:
   - target PRs.
   - goal status.
   - per-PR initial and final head.
   - conflict status.
   - `super-review-auto-fix` iterations.
   - iterative review sufficiency decision.
   - validation commands/checks.
   - pushes and read-backs.
   - side effects performed or blocked.
   - unauthorized side effects not performed.
   - remaining blockers.

## Exit Criteria
- Goal status matches ledger evidence.
- Final report accounts for every PR and every side effect.
- No new GitHub mutation occurs in this step.

## Allowed Outputs
- Final batch report.
- Goal status.
- Per-PR ledger.
- Side-effect summary.
- Remaining blockers.

## Handoff
- Validate this step via `validations/batch-super-review-auto-fix/04-final-report.md`.
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
