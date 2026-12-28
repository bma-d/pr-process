# Validate Comment-Review-Then-Super-Review Step 02: Run Super Review

## Scope

Validate only `steps/comment-review-then-super-review/02-run-super-review.md`, the prior-comment ledger summary, and the super-review artifact.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/comment-review-then-super-review/02-run-super-review.md`
- this validation file
- prior-comment ledger summary
- super-review packet and artifact summary
- reviewer/subagent outputs
- verification/blocker evidence

## Checks

- Step 01 comment verification passed or produced a recorded blocker.
- Broad review did not run when comment verification was blocked.
- Temp clone `HEAD` still equals the verified comment ledger `pr.headSha`; if it differs, broad review is blocked until the comment ledger is regenerated.
- The super-review packet included the prior-comment ledger summary.
- New broad-review findings are separated from prior-comment verification results.
- No code edit, push, PR review submission, or thread resolution occurred in this branch.
- If Step 01 side-effect authorization has requested, denied, or ambiguous actions, the branch handed off to the common side-effects step or recorded an exact blocker.
- Final report preserves postable findings without internal temp paths or process labels.

## Pass Criteria

Pass if broad review used the verified comment context and the final report cleanly separates prior-comment state from new findings.

Fail if broad review ignored outstanding prior comments, mixed old and new findings without labels, performed an implicit side effect, or dropped requested side-effect authorization.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `review_gate`: complete, blocked, or needs-cleanup
