# Validate Super-Review-Auto-Fix Step 01

## Scope
Validate only the super-review artifact and `steps/super-review-auto-fix/01-run-super-review.md`.

## Checks
- Explicit auto-fix intent is present.
- Broad review completed under the normal super-review contract or is blocked with exact reason.
- Findings are classified as fixable, report-only, blocked, or rejected.
- Fixable-looking findings include change-budget disposition: original-intent fix, required P0/P1 safety work, or report-only scope expansion.
- No code edits, commits, pushes, reviews, or thread resolutions occurred.

## Pass Criteria
Pass if validated findings can safely feed an auto-fix plan without expanding beyond the coding-standards skill's scope.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `auto_fix_gate`: ready, none, or blocked
