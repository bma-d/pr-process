# Validate Recheck-Comments Branch Step 04: Submit Review Decision

## Scope

Validate only `steps/recheck-comments/04-submit-review-decision.md` and the selected recheck side-effect plan.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/recheck-comments/04-submit-review-decision.md`
- this validation file
- validated review action, if any
- validated thread-resolution candidate JSON
- original reviewed head SHA and expected current head SHA
- authenticated user login and PR author login
- head repository and fork/permission evidence
- draft review body and inline comments, if posting was explicitly requested
- thread-resolution script command and planned read-back evidence

## Checks

- No approval, request-changes review, push, merge, or PR-status update is planned unless explicitly requested.
- Self-owned PR approval is blocked.
- Duplicate comments are not planned.
- Inline comments use current diff anchors; drifted anchors fall back to the review body.
- Thread resolution is limited to validated addressed/stale authenticated-user recheck candidates.
- Each thread-resolution candidate has a `reviewThreadId` or `duplicateThreadIds`, safe status, current-head evidence, and exact `resolutionComment`.
- The resolution command uses `--author-scope authenticated-user`, `--authenticated-user <login>`, `--reply-mode required`, `--require-resolution-comment`, `--allow-addressed`, and `--readback-before`.
- The resolution command uses `--original-head-sha` and `--expected-head-sha` from validated head-lineage evidence.
- No fallback or synthetic resolution comment is planned.
- `verified`, unresolved, blocked, unmapped, human-other, and stale-unknown threads are not resolved.
- Read-back after mutation records `isResolved`.

## Pass Criteria

Pass if the side-effect plan is explicit, permission-safe, non-duplicative, and limited to validated authenticated-user recheck candidates.

Fail if review status changes are implicit, self-approval is possible, candidate evidence is missing, resolution comments are synthesized, or any non-recheck thread could be resolved.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `side_effect_gate`: safe, blocked, or needs-user-approval
