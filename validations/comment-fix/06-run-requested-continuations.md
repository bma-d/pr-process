# Validate Comment-Fix Branch Step 06: Run Requested Continuations

## Scope
Validate only `steps/comment-fix/06-run-requested-continuations.md`, the route plan, the closed comment-fix ledger, and the continuation review artifact.

## Checks
- Exactly one supported continuation is explicitly present in Step 01
  `routePlan.continuations`: `super-review-after-comment-fix` or
  `super-review-auto-fix-after-comment-fix`.
- The auto-fix continuation invokes the broad PR review skill in auto-fix mode while
  preserving push/post as unauthorized unless separately requested.
- Comment-fix ledger is closed or blockers are exact.
- Final iterative review is `P0/P1` clean or blocked with evidence.
- Initializer evidence is recorded separately: its result has `ok=true`, an
  emitted `artifact` path, and `snapshotId12`; the consumed path is that
  canonical emitted path rather than a caller-created extension alias.
- Broad-review evidence is recorded separately: the requested
  broad PR review continuation reaches the contract's terminal
  `complete`/final-gate `pass` state or is `blocked` with an exact reason and
  result/artifact evidence. Initializer success, `Pass 0`, or an
  `initialized-empty` artifact alone does not satisfy this check.
- Broad review labels the reviewed head as `github-pr-head`, `post-fix-local-head`, or pushed/readback-confirmed head.
- A `post-fix-local-head` continuation uses the initializer's explicit
  post-fix label, emits `target_kind=local-overlay`, and binds
  `exact_head_sha` to the clean temp-clone HEAD while preserving the recorded
  GitHub PR head separately.
- Findings already represented by the comment-fix ledger are de-duplicated.
- No push, post, approval, request-changes, merge, or thread resolution occurred.

## Pass Criteria
Pass if the continuation was explicitly requested, initialization and
broad-review terminal evidence are both independently represented, and the
review head is not misrepresented. Warn or fail when only artifact
initialization is evidenced.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `artifact_initialization`: initialized, blocked, or not-run
- `broad_review`: complete, blocked, or not-run
- `continuation_gate`: ready, blocked, or needs-cleanup
