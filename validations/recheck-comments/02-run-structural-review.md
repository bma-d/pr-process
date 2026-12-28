# Validate Recheck-Comments Branch Step 02: Run Structural Review

## Scope

Validate only `steps/recheck-comments/02-run-structural-review.md` and selected branch artifacts.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/recheck-comments/02-run-structural-review.md`
- this validation file
- structural review artifact or summary
- PR diff/file evidence used by structural review
- retry evidence if structural review output was empty or malformed

## Checks

- Structural review targeted the PR, not local unrelated work.
- Step 01 `pr-state.json` and `diffPath` were used for PR source truth, or `scripts/resolve_pr_state.py` was rerun with exact reason.
- Review stayed read-only.
- Empty or malformed structural review output got one retry before clean conclusion.
- Findings are verified structural issues suitable for inline review, or the clean result is evidence-backed.

## Pass Criteria

Pass if structural review is grounded, read-only, and classified as clean, verified-issues, or blocked.

Fail if structural review did not run, reviewed the wrong target, skipped required source-truth lookup, or returned unverified issues.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `structural_result`: clean, verified-issues, or blocked
