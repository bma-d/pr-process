# Super-Review Branch Step 01: Run PR Super Review

## Purpose
Run the read-only PR super-review path for PRs without actionable existing review comments.

## Current Context
- Available: temp clone, PR metadata, downstream dispatch, setup result.
- Out of bounds: comment-fix branch files, code edits, commits, pushes, and unchosen branch files.

## Preconditions
- Downstream dispatch is `never-reviewed`, `super-review`, `super-review-auto-fix`, `comment-review-then-super-review`, `specialized-then-super-review`, or a comment-fix continuation whose `routePlan.continuations` includes `super-review-after-comment-fix` or `super-review-auto-fix-after-comment-fix`.
- Temp clone is ready.

## Actions
1. Run the broad PR review skill from the temp clone.
2. Keep it read-only except when dispatch/continuation is the explicitly
   authorized auto-fix mode. Auto-fix permits local edits/commit under that
   skill; it does not authorize a GitHub side effect.
3. Do not edit or commit.
4. Store artifacts under that skill's required cache path.
5. If subagents are unavailable, follow the broad PR review skill's fallback policy: preserve its review domains with isolated main-thread passes and record `subagents: none`; stop only if that fallback cannot preserve clean-context boundaries.
6. Report only validated, non-duplicate findings.
7. Validate with `validations/super-review/01-run-super-review.md`.
8. If Step 01 `routePlan.sideEffectAuthorization` has any requested, denied, or ambiguous actions, build the needed current-head finding packet/readiness artifacts and hand off to [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md). Do not post directly from this branch.

## Exit Criteria
- Super-review completed or blocked with exact reason.
- No code edits or commits occurred.
- Requested, denied, and ambiguous side effects are handed to the common side-effects step or reported blocked with exact reason.

## Allowed Outputs
- Super-review artifact path.
- Validated findings.
- Blocker record, if any.

## Handoff
- If side-effect authorization has any requested, denied, or ambiguous action, read [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
