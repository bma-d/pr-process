# Comment-Review-Only Branch Step 02: Resolve Verified Threads

## Purpose
Resolve only GitHub review threads that the verified ledger shows are no longer actionable.

## Current Context
- Available: temp clone, validated comment ledger, review-thread IDs, duplicate groups, PR metadata, authenticated user login, and explicit thread-resolution request.
- Out of bounds: comment-fix branch files, super-review branch files, code edits, commits, pushes, review posting, approval/request-changes decisions, and unchosen branch files.

## Preconditions
- Step 01 validation passed.
- User explicitly requested resolving review threads.
- Each candidate thread maps to a ledger item marked `fixed`, `stale`, or `rejected`.
- No candidate thread maps only to a `verified` or `blocked` issue.

## Actions
1. Query current review threads with GraphQL and build a resolution plan:
   - thread ID.
   - representative comment URL or file/line.
   - ledger status: `fixed`, `stale`, or `rejected`.
   - evidence summary.
2. Exclude unresolved-action threads:
   - any `verified` issue.
   - any `blocked` issue.
   - any duplicate group where at least one unique claim still applies.
3. Validate the plan via `validations/comment-review-only/02-resolve-verified-threads.md`.
4. If validation fails, repair the plan or record the validation finding.
5. Resolve only validated thread IDs with `scripts/resolve_review_threads.py`:

```bash
python3 "<SKILL_ROOT>/scripts/resolve_review_threads.py" \
  --ledger-json "<VALIDATED_LEDGER_JSON>" \
  --execute \
  --original-head-sha "<STEP_01_ORIGINAL_HEAD_SHA>" \
  --expected-head-sha "<CURRENT_VERIFIED_HEAD_SHA>" \
  --readback-before
```

6. Use `--include-human` only when the user explicitly requested human-thread resolution.
7. Read the script artifact and confirm each targeted thread is resolved.
8. If the script cannot parse the ledger or produces incomplete read-back, read and repair/adapt it before mutating more threads. Report the script defect and proposed fix.
9. Record skipped threads with exact status and reason.

## Exit Criteria
- Every targeted thread was verified safe to resolve before mutation.
- No `verified` or `blocked` thread was resolved.
- GraphQL mutation and read-back result are recorded.

## Allowed Outputs
- Thread-resolution plan.
- Resolved thread IDs.
- Skipped thread IDs and reasons.
- GraphQL command results.
- Blocker record, if any.

## Handoff
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
