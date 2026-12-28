# Comment-Fix Branch Step 03: Final Review Loop

## Purpose
Run the independent final review loop on the temp-clone implementation diff after all comment fixes.

## Current Context
- Available: temp clone diff, closed ledger, targeted check results.
- Out of bounds: super-review branch files, commits, pushes, final response, and unchosen branch files.

## Preconditions
- Comment fixes are complete or blocked with no safe immediate fix.
- Temp-clone diff is available.
- No push, post, or review-thread resolution has happened for this fix batch.

## Actions
1. Run the iterative review skill on the temp-clone implementation diff.
2. Scope the review loop to the files and behavior changed while addressing PR comments.
3. Completion bar:
   - latest baseline is `P0/P1` clean, or
   - exact blocker is documented.
4. If the loop finds verified issues, fix only P0/P1 regressions caused by the comment-fix batch or issues still inside the verified-comment change budget. Keep other findings as report-only handoff.
5. After each fix batch, rerun the smallest targeted check and repeat the review loop until clean or blocked.
6. Do not outsource the final sufficiency decision to subagents.
7. Do not commit, push, post, or resolve review threads until this final loop is `P0/P1` clean or a blocker is recorded.

## Exit Criteria
- Latest review baseline is `P0/P1` clean, or blocker is recorded.
- Any additional fixes have targeted check results and stay within the change budget or a recorded P0/P1 exception.
- Ledger and iterative review findings are reconciled.
- No GitHub thread cleanup has run before the final clean review baseline.

## Allowed Outputs
- Iterative review result.
- Additional fixes, if any.
- Verification commands and results.
- Blocker record, if any.

## Handoff
- Validate this step via `validations/comment-fix/03-final-review.md` before commit/report.
- If validation fails, rerun or repair the iterative review artifact before continuing.
- Read [04-commit-and-report.md](04-commit-and-report.md).
