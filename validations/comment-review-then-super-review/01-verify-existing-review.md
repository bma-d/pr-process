# Validate Comment-Review-Then-Super-Review Step 01: Verify Existing Review

## Scope

Validate only `steps/comment-review-then-super-review/01-verify-existing-review.md` and the comment verification artifacts.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/comment-review-then-super-review/01-verify-existing-review.md`
- this validation file
- Step 01 `routePlan`
- material-comment ledger and source comment evidence
- verification command outputs
- blocker evidence, if any

## Checks

- The route plan contains comment triage/read-only intent plus `super-review`.
- Every unique material comment has one status: `fixed`, `verified`, `stale`, `rejected`, or `blocked`.
- Duplicate comments are grouped without dropping unique automated findings.
- `stale` and `rejected` statuses include current-head evidence.
- `blocked` statuses include exact missing context/tool/env.
- No code edits, commits, pushes, review submissions, or thread resolutions occurred.
- Outstanding verified comments remain visible for the broad-review handoff.

## Pass Criteria

Pass if existing comments are completely classified and no side effect occurred.

Fail if material comments are skipped, automated comments are discarded, blockers are hidden, or broad review starts before the comment state is known.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `comment_gate`: clean, outstanding, or blocked
