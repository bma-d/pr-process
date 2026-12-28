# Comment-Review-Then-Super-Review Step 01: Verify Existing Review

## Purpose
Verify existing review/issue comments without edits, then continue to broad PR review only when the comment state is known.

## Current Context
- Available: temp clone, Step 01 `routePlan`, material comment ledger, PR metadata, diff, docs sources, and setup result.
- Out of bounds: code edits, commits, pushes, GitHub posting, broad review execution, and unchosen branch files.

## Preconditions
- Downstream dispatch is `comment-review-then-super-review`.
- The user requested comment triage/read-only comment processing and broad `super-review`.
- Temp clone setup validation passed.

## Actions
1. Reuse the comment-review-only verification contract from `steps/comment-review-only/01-verify-and-report-comments.md` without resolving threads or posting to GitHub.
2. Build a material-comment ledger with one row per unique claim:
   - `fixed`
   - `verified`
   - `stale`
   - `rejected`
   - `blocked`
3. Validate this step with `validations/comment-review-then-super-review/01-verify-existing-review.md`.
4. If any comment is `blocked`, stop and report the blocker before broad review.
5. If any comment is verified outstanding and the user did not request fixing comments, keep it in the final report and continue to broad review; do not mutate GitHub.

## Exit Criteria
- Existing comment state is verified, stale/rejected with evidence, or blocked.
- No code edits, commits, pushes, review submissions, or thread resolutions occurred.
- A handoff summary names which comments remain outstanding before broad review.

## Allowed Outputs
- Comment ledger path.
- Comment status counts.
- Outstanding verified comment summary.
- Blocker record, if any.

## Handoff
- If blocked, read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- Otherwise read [02-run-super-review.md](02-run-super-review.md).
