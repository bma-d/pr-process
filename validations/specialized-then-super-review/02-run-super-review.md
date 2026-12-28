# Validate Specialized-Then-Super-Review Step 02

## Scope
Validate only specialist summary, super-review artifact, and `steps/specialized-then-super-review/02-run-super-review.md`.

## Checks
- Broad review packet included specialist findings and coverage gaps.
- Duplicate findings are de-duplicated.
- Final report separates specialist findings, broad findings, duplicates, and blockers.
- No implicit side effect occurred.
- If Step 01 side-effect authorization has requested, denied, or ambiguous actions, the branch handed off to the common side-effects step or recorded an exact blocker.

## Pass Criteria
Pass if specialist and broad review coverage are both represented cleanly.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `review_gate`: complete, blocked, or needs-cleanup
