# Super-Review-Auto-Fix Step 01: Run PR Super Review

## Purpose
Run broad PR review first, then continue only validated actionable findings into an auto-fix plan.

## Current Context
- Available: temp clone, PR metadata, diff, docs sources, setup result, and explicit auto-fix intent.
- Out of bounds: code edits, commits, pushes, GitHub posting, and unchosen branch files.

## Preconditions
- Downstream dispatch is `super-review-auto-fix`.
- User explicitly requested broad review plus auto-fix.
- Temp clone setup validation passed.

## Actions
1. Run the normal `steps/super-review/01-run-super-review.md` contract.
2. Preserve review findings as structured input for auto-fix:
   - severity
   - file/line or body-only location
   - repro or evidence
   - confidence
   - fixability
3. Classify every fixable-looking finding against the coding-standards skill before handing it to Step 02:
   - within the original user/PR intent and smallest useful behavior change
   - required P0/P1 safety correction for the edited surface
   - report-only scope expansion
4. Validate with `validations/super-review-auto-fix/01-run-super-review.md`.

## Exit Criteria
- Broad review completed or blocked.
- Findings are separated into fixable, report-only, blocked, and rejected with change-budget disposition.
- No code edit, commit, push, review submission, or thread resolution occurred.

## Handoff
- If blocked, read [../04-self-heal-proposal.md](../04-self-heal-proposal.md), then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- Otherwise read [02-build-auto-fix-plan.md](02-build-auto-fix-plan.md).
