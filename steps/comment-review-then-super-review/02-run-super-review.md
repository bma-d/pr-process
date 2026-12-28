# Comment-Review-Then-Super-Review Step 02: Run Super Review

## Purpose
Run the normal broad PR review after existing comments have been verified and summarized.

## Current Context
- Available: temp clone, comment verification ledger, outstanding comment summary, PR metadata, diff, docs sources, and setup result.
- Out of bounds: code edits, commits, pushes, GitHub posting, thread resolution, and unchosen branch files.

## Preconditions
- Step 01 validation passed.
- Existing comments are not blocked.
- The original request included broad `super-review` or the broad PR review skill.

## Actions
1. Read and follow [../super-review/01-run-super-review.md](../super-review/01-run-super-review.md).
2. Include the verified comment ledger in the reviewer packet so reviewers know which prior comments are outstanding, stale, rejected, or already satisfied.
3. Keep final findings separate:
   - prior-comment verification results
   - new broad-review findings
4. Validate this handoff with `validations/comment-review-then-super-review/02-run-super-review.md`.
5. If Step 01 `routePlan.sideEffectAuthorization` has any requested, denied, or ambiguous actions, hand off to [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md) after validation.

## Exit Criteria
- Broad review completed or blocked under the normal super-review contract.
- Final report distinguishes prior comments from new review findings.
- No GitHub side effect occurred unless explicitly requested later.

## Allowed Outputs
- Super-review artifact path.
- New findings summary.
- Prior-comment ledger summary.
- Blocker record, if any.

## Handoff
- If side-effect authorization has any requested, denied, or ambiguous action, read [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
