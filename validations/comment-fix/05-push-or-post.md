# Validate Comment-Fix Branch Step 05: Push Or Post

## Scope

Validate only `steps/comment-fix/05-push-or-post.md` and the selected branch side-effect plan.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/comment-fix/05-push-or-post.md`
- this validation file
- route-plan `sideEffectAuthorization`
- canonical `side-effects-plan.json`
- requested side effect
- original route/request text when it was bot-comment fix/address work
- commit hash or no-commit reason
- final iterative review result
- final ledger summary
- canonical ledger JSON path and parsed schema summary
- verification results
- authenticated user login and PR author login
- head repository and fork/permission evidence
- planned push target, planned review body/inline comments, or planned review-thread resolutions

## Checks

- Route-plan `sideEffectAuthorization` explicitly requests every planned side effect; denied and ambiguous actions are absent from planned mutations.
- Canonical `side-effects-plan.json` exists, parses, and records completed, ready, blocked, denied, or not-applicable status for every requested, denied, and ambiguous action.
- User explicitly requested the side effect, or the action is a documented validated thread-resolution default allowed by this branch.
- Canonical ledger JSON exists, parses, and has `schemaVersion`, `pr`, and `items`.
- Ledger records original reviewed head and current pushed/read-back PR head; `resolve_review_threads.py` is given both `--original-head-sha` and `--expected-head-sha`.
- Head-lineage evidence records original, local post-fix, pushed, and read-back heads for any push-dependent mutation.
- For bot-comment fix/address work, automated thread cleanup is included only after a successful push/read-back of the fix commit.
- Final review loop is `P0/P1` clean, unless the exact partial-side-effect blocker was explicitly approved.
- Push target is the PR head branch and is permission-safe.
- Fork pushes are blocked unless permission and target are explicit.
- Self-owned PR approval is blocked.
- Request-changes posting includes only verified unresolved issues.
- Inline comments use current diff anchors; drifted anchors fall back to the review body.
- Duplicate comments are not planned.
- Review-thread resolutions are planned only for automated `fixed`, `stale`, or `rejected` ledger items, unless human thread resolution was explicitly requested.
- Automated cleanup eligibility uses GitHub actor metadata or exact known bot/login markers; unknown actors are not auto-resolved.
- Every planned review-thread resolution maps to a ledger row with a stable `reviewThreadId` or `duplicateThreadIds`, a safe status, and current-head evidence.
- No `verified` or `blocked` ledger item has a planned thread resolution.
- No fixed-thread resolution is planned before PR head read-back confirms the pushed commit.
- Automated thread cleanup uses `resolve_review_threads.py` with `--author-scope automated`, `--reply-mode none`, original-head lineage, pushed-head evidence, and before/after read-back.
- Human thread resolution is absent unless explicitly requested; if requested, it uses human scope and does not reuse the automated cleanup path.
- Thread-resolution plans include read-back verification.
- Partial side effects are blocked unless the user explicitly approved the exact blocker context.

## Pass Criteria

Pass if the side-effect plan is authorized, permission-safe, non-duplicative, and grounded in the final ledger.

Fail if side effects are implicit outside the bot-comment cleanup rule, final review is not clean, self-approval is possible, fork/permission state is unknown, duplicate comments are planned, anchors are stale, fixed threads could be resolved before push confirmation, human threads could be resolved without explicit request, actionable threads could be resolved, or blockers are hidden.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `side_effect_gate`: safe, blocked, or needs-user-approval
