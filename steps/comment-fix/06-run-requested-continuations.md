# Comment-Fix Branch Step 06: Run Requested Continuations

## Purpose
Run only the continuation explicitly recorded by Step 01 after comment fixes are verified and locally committed or reported.

## Current Context
- Available: route plan, temp clone, comment-fix ledger, final iterative review result, commit artifact or no-commit reason, and verification output.
- Out of bounds: pushes, GitHub posting, approvals, request-changes, thread resolution, merge, unrelated review branches, and unrequested continuations.

## Preconditions
- `routePlan.continuations` includes exactly one supported continuation:
  `super-review-after-comment-fix` or
  `super-review-auto-fix-after-comment-fix`.
- Comment-fix ledger is closed: every item is fixed, stale, rejected, or blocked.
- Final iterative review is `P0/P1` clean or has an exact blocker.
- If fixes were committed locally but not pushed, broad review must be labeled `post-fix-local-head`.

## Actions
1. Validate this continuation with `validations/comment-fix/06-run-requested-continuations.md`.
2. If validation passes, run the normal read-only `super-review` contract for
   `super-review-after-comment-fix`; run its `auto-fix` mode for
   `super-review-auto-fix-after-comment-fix`. The latter preserves local commit
   authorization from explicit auto-fix but grants no push or posting permission.
3. Label the reviewed head:
   - `github-pr-head` when no local fix commit exists.
   - `post-fix-local-head` when local fixes exist but have not been pushed/read back.
   - `github-pr-head` only after pushed commit readback confirms the PR head equals the local fix commit.
   For `post-fix-local-head`, invoke the broad PR review skill's
   artifact initializer with the `post-fix-local-head` label and its default
   output path.
   Capture the initializer's JSON result, including its emitted `artifact` path
   and `snapshotId12`, and consume that canonical snapshot-scoped Markdown
   path. Do not create a `.json` alias, rename the emitted artifact, initialize
   from the stale GitHub head, or repair the label by hand.
4. Record initialization and review as separate states:
   - `artifact_initialization`: the initializer returned `ok=true`, emitted a
     canonical artifact path, and recorded the target/head identity; for
     `post-fix-local-head`, it also bound the exact local overlay head.
   - `broad_review`: the requested broad PR review continuation reached
     the contract's terminal `complete`/final-gate `pass` state or an exact
     `blocked` state, with its result/artifact evidence.
   Initializer success or a Pass 0 target-resolution note proves only artifact
   initialization; it does not prove that broad review ran or completed.
5. De-duplicate broad-review findings against the comment-fix ledger.
6. Do not push, post, or resolve threads here.

## Exit Criteria
- Requested continuation completed or blocked.
- Reviewed head label is explicit.
- Artifact initialization and broad-review terminal status are reported
  independently; initialization alone is not reported as review completion.
- Comment-fix ledger and broad-review findings are separated.
- No GitHub mutation occurred.

## Handoff
- If Step 01 `routePlan.sideEffectRequests` is non-empty, return to [04-commit-and-report.md](04-commit-and-report.md) and continue to [05-push-or-post.md](05-push-or-post.md).
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
