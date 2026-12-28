# Recheck-Comments Branch Step 01: Audit Own Comments

## Purpose
Verify whether the authenticated user's unresolved actionable PR comments were addressed by later commits, and prepare any safe thread-resolution plan without mutating GitHub by default.

## Current Context
- Available: temp clone, PR metadata, authenticated user login, own actionable-comment recheck ledger, PR commits, current-head diff.
- Out of bounds: super-review branch files, comment-fix branch files, structural review, review submission, code edits, commits, pushes, and unchosen branch files.

## Preconditions
- Downstream dispatch is `recheck-comments`.
- Temp clone is ready.
- The PR has at least one prior actionable comment/thread by the authenticated user with later-commit evidence.

## Actions
1. Build an own-actionable-comment ledger with `scripts/init_own_recheck_ledger.py`:

```bash
python3 "<SKILL_ROOT>/scripts/init_own_recheck_ledger.py" \
  --state-json "<STEP_01_OUT_DIR>/pr-state.json" \
  --out "<OWN_RECHECK_LEDGER_JSON>"
python3 "<SKILL_ROOT>/scripts/validate_ledger_schema.py" \
  --ledger-json "<OWN_RECHECK_LEDGER_JSON>"
```

The ledger must include:

| Field | Required |
|---|---|
| schemaVersion | `pr-process.own-recheck-ledger.v1` on the ledger artifact |
| pr | object with `ownerRepo`, `number`, `baseRef`, `headRef`, and `headSha` |
| generatedAt | timestamp or run label for this verification pass |
| id/url | GitHub API id or html_url |
| source | review comment, review thread, or qualifying issue comment |
| author | authenticated user login |
| claim | concise actionable claim |
| file/line | if available |
| comment time / commit id | when available |
| later commit evidence | specific PR commit(s) after this comment or head-SHA mismatch |
| latest-head evidence | relevant current code/diff evidence |
| status | `addressed`, `outstanding`, `stale`, or `blocked` |
| resolution action | `candidate-resolve-thread`, `leave-open`, `no-thread`, or `blocked` |
| resolution comment | concise maintainer-facing explanation for any `candidate-resolve-thread` row |

Write the ledger to JSON before validation. The artifact must be a single object with `schemaVersion`, `pr`, and `items`; `pr` must use the stable keys above, and every row in `items` must include stable camelCase keys (`reviewThreadId`, `laterCommitEvidence`, `latestHeadEvidence`, `resolutionAction`, `status`, `evidence`). Any `candidate-resolve-thread` row must include `resolutionComment`, summarizing how current head addressed or obsoleted the original comment for maintainer context. Keep thread-resolution candidates in the same artifact or a sibling artifact with the same `pr.headSha`.

2. Include only material actionable comments/threads:
   - Include original findings, review comments, or issue comments that ask for a code/docs/test/behavior change.
   - Include only unresolved review threads; exclude review comments whose GitHub review thread is already resolved/addressed.
   - Exclude status-only or resolution-confirmation comments such as "resolved", "fixed in", "addressed in", "done", or "Resolved at <sha>" unless they contain a new actionable claim.
   - Do not let a later own status comment hide an older actionable comment that has later PR commits.
3. Verify every included own actionable comment against current PR head:
   - `addressed`: current code/docs/tests satisfy the prior comment.
   - `outstanding`: prior issue still applies.
   - `stale`: target no longer exists and no equivalent issue remains.
   - `blocked`: evidence is insufficient and cannot be retrieved.
4. Mark review threads that are verified `addressed` or `stale` as `candidate-resolve-thread` only when they are safe to resolve, and draft a maintainer-facing `resolutionComment` for each.
5. Do not resolve review threads in this step; the submit side-effect gate resolves validated candidates by default after posting the resolution comments.
6. Do not resolve issue comments that are not review threads; mark them `no-thread`.
7. Do not edit code.

## Exit Criteria
- Every unresolved own prior actionable material comment with later-commit evidence has ledger status.
- Canonical own-recheck ledger JSON artifact path is recorded and validated.
- Resolution/status-only comments are excluded or explicitly classified as non-actionable metadata.
- Every resolvable addressed/stale review thread is recorded as a resolution candidate or blocked with exact reason.
- Outstanding comments are recorded with file/line-ready evidence when available.
- No code edits, commits, GitHub posts, or thread resolutions occurred.

## Allowed Outputs
- Own-actionable-comment ledger.
- Canonical own-recheck ledger JSON artifact path.
- Thread-resolution candidate list.
- Outstanding-comment list.
- Blocker record, if any.

## Handoff
- Validate this step via `validations/recheck-comments/01-audit-own-comments.md` before structural review.
- If validation fails, fix the ledger or record the validation finding.
- Otherwise read [02-run-structural-review.md](02-run-structural-review.md).
