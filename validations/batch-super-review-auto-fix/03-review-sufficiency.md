# Validate Batch Super-Review-Auto-Fix Step 03

## Scope
Validate only `steps/batch-super-review-auto-fix/03-review-sufficiency.md`, the current PR ledger row, and iterative review sufficiency artifacts.

## Checks
- The iterative review skill was invoked against the exact current PR head unless the PR was terminal or blocked before sufficiency review.
- The sufficiency packet included super-review artifacts, fix result, validation state, side-effects plan, PR body evidence, changed paths, and current head lineage.
- The iterative review skill native output was mapped into `sufficient`, `insufficient`, `report-only`, or `blocked`.
- `P0/P1 clean` maps to `sufficient`; in-budget unresolved `P0`/`P1`, verified fix-caused `P0`/`P1` regressions, in-budget missing fixes, incomplete required slices, or malformed/suspicious output after retry maps to `insufficient`; over-budget P2/quality findings map to `report-only`; out-of-budget `P0`/`P1` findings not caused by the fix and exact environment/permission/context blockers map to `blocked`.
- `sufficient` rows include review domains and baseline evidence.
- `insufficient` rows record missing domains/findings and hand off to another `super-review-auto-fix` iteration only when the finding is inside the PR change budget or is a verified P0/P1 regression.
- `report-only` rows preserve over-budget findings and do not force another iteration.
- `blocked` rows record exact blocker and whether user input or external state is needed.
- `get_goal` was called before moving to another PR or iteration.

## Pass Criteria
Pass if iterative review, not a stale prior conclusion, controls whether the current PR is complete or must iterate.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `sufficiency_gate`: sufficient, iterate, report-only, blocked, or invalid
