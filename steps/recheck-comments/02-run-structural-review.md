# Recheck-Comments Branch Step 02: Run Structural Review

## Purpose
Run an additional strict maintainability review after checking whether prior comments were addressed.

## Current Context
- Available: temp clone, PR metadata, own-comment ledger, thread-resolution candidate/outstanding lists.
- Out of bounds: super-review branch files, comment-fix branch files, review submission, code edits, commits, pushes, and unchosen branch files.

## Preconditions
- Own-comment audit is complete.
- Temp clone is ready.

## Actions
1. Run the structural review skill for the PR from the temp clone.
2. Use the Step 01 `pr-state.json` and `diffPath` as source truth for the PR target. If stale or incomplete, rerun `scripts/resolve_pr_state.py` and record why.
3. Keep the review read-only.
4. Capture only verified structural findings suitable for inline review comments.
5. Treat empty or malformed structural review output as incomplete; retry once with a narrower PR diff packet before concluding no issues.

## Exit Criteria
- Structural review completed or blocked with exact reason.
- Findings are classified as `none`, `verified-issues`, or `blocked`.
- No code edits or commits occurred.

## Allowed Outputs
- Structural review artifact or summary.
- Verified structural findings.
- Blocker record, if any.

## Handoff
- Validate this step via `validations/recheck-comments/02-run-structural-review.md` before review decision.
- If validation fails, rerun or repair the structural review artifact before continuing.
- Read [03-plan-review-decision.md](03-plan-review-decision.md).
