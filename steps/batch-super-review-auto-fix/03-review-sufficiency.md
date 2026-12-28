# Batch Super-Review-Auto-Fix Step 03: Review Sufficiency

## Purpose
Use the iterative review skill to decide whether the current PR has been sufficiently reviewed, and iterate `super-review-auto-fix` when it has not.

## Current Context
- Available: current PR ledger row, latest GitHub head read-back, super-review artifacts, fix artifacts, validation output, and side-effects plan.
- Out of bounds: unreviewed fixes, unguarded pushes, public review submission, approvals, request-changes, merging, and processing another PR before the current PR is terminal.

## Preconditions
- Step 02 validation passed, or Step 02 recorded a terminal non-processable state/blocker for the current PR.
- If the PR was mutated, GitHub head read-back matches the pushed/local current head.

## Actions
1. If the current PR is terminal or blocked before sufficiency review, mark the ledger row accordingly and skip to handoff.
2. Invoke the iterative review skill for the current PR head:
   - target: exact current PR head versus base.
   - acceptance: whether the PR has been sufficiently reviewed after conflict handling and `super-review-auto-fix`.
   - include super-review artifacts, fix plan/result, validation state, side-effects plan, PR body evidence, changed paths, and current head lineage.
3. Map the iterative review skill's native result into the batch ledger:
   - latest baseline `P0/P1 clean` -> `sufficient`.
   - in-budget unresolved `P0`/`P1` findings, verified `P0`/`P1` regressions caused by the fix, in-budget missing fixes, incomplete required review slices, or malformed/suspicious review output after retry -> `insufficient`.
   - P2/quality findings outside the PR's change budget -> `report-only`, not another auto-fix iteration.
   - out-of-budget `P0`/`P1` findings not caused by the fix -> `blocked` pending explicit user expansion.
   - exact environment, permission, missing-context, or repeated-attempt blocker -> `blocked`.
4. If `sufficient`, mark the current PR ledger row `complete`.
5. If `insufficient`, record the in-budget missing domains/findings or verified fix-caused `P0`/`P1` regression, mark the current PR row `needs-iteration`, and return to [02-process-current-pr.md](02-process-current-pr.md) for another `super-review-auto-fix` run on the current head.
6. If `report-only`, preserve the findings handoff without iterating and mark the current PR row `complete` unless another status blocks it.
7. If `blocked`, record the exact blocker and whether user input or external state is required.
8. Call `get_goal` before moving to the next PR or starting another iteration.

## Exit Criteria
- Current PR is `complete`, `blocked`, or `needs-iteration`.
- If `needs-iteration`, the next step is another current-PR processing pass, not the final report.
- If `complete`, iterative review sufficiency evidence is recorded.
- Report-only over-budget findings are preserved without triggering another iteration.
- If `blocked`, blocker evidence is exact.

## Allowed Outputs
- Iterative review sufficiency summary.
- Missing review domains/findings.
- Iteration decision.
- Updated ledger row.
- Goal status snapshot.

## Handoff
- Validate this step via `validations/batch-super-review-auto-fix/03-review-sufficiency.md`.
- If validation fails, read [../04-self-heal-proposal.md](../04-self-heal-proposal.md), then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- If the current PR is `needs-iteration`, read [02-process-current-pr.md](02-process-current-pr.md).
- If more PRs remain, select the next pending PR and read [02-process-current-pr.md](02-process-current-pr.md).
- Otherwise read [04-final-report.md](04-final-report.md).
