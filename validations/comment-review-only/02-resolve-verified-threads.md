# Validate Comment-Review-Only Branch Step 02: Resolve Verified Threads

## Scope

Validate only `steps/comment-review-only/02-resolve-verified-threads.md` and the selected branch thread-resolution plan.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/comment-review-only/02-resolve-verified-threads.md`
- this validation file
- explicit thread-resolution request
- validated comment ledger
- candidate review-thread IDs and comment URLs
- duplicate-group summary
- evidence for each candidate status
- planned GraphQL mutations

## Checks

- User explicitly requested review-thread resolution.
- Every candidate maps to `fixed`, `stale`, or `rejected`.
- No candidate maps to `verified` or `blocked`.
- Duplicate groups are resolved only when the whole unique claim is no longer actionable.
- Planned mutations include exact review-thread IDs.
- A read-back check is planned after mutation.

## Pass Criteria

Pass if the plan resolves only explicitly requested, non-actionable, evidence-backed review threads and includes read-back verification.

Fail if resolution is implicit, thread IDs are missing, any actionable or blocked issue could be resolved, duplicate groups are unsafe, or read-back is omitted.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `thread_resolution_gate`: safe, blocked, or needs-user-approval
