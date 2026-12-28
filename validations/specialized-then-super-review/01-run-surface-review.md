# Validate Specialized-Then-Super-Review Step 01

## Scope
Validate only specialist review artifacts and `steps/specialized-then-super-review/01-run-surface-review.md`.

## Checks
- Sensitive surfaces are grounded in changed paths.
- Specialist review completed or blocker is exact.
- Findings and coverage gaps are preserved for broad review.
- No code edit, commit, push, review submission, or thread resolution occurred.

## Pass Criteria
Pass if specialist context is ready for broad review.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `specialist_gate`: ready, blocked, or needs-cleanup
