# Step 03: Route Processing

## Purpose
Route the ready temp clone into the selected branch without exposing unchosen branch instructions.

## Current Context
- Available: Step 01 downstream dispatch, temp clone path, setup result.
- Out of bounds: branch internals, code edits, commits, pushes, future step files, and unchosen branch files.

## Preconditions
- Temp clone is ready.
- Downstream dispatch is `health-fix`, `rebase-and-reverify-fixes`, `rebase-resolve-conflict`, `recheck-comments`, `comment-review-only`, `comment-review-then-super-review`, `never-reviewed`, `super-review`, `super-review-auto-fix`, `comment-fix`, `plan-review`, `plan-review-escalated`, `specialized-review`, `specialized-then-super-review`, or `publish`.

## Actions
1. Confirm the downstream dispatch from Step 01.
2. Select exactly one branch. Branch-entry paths below are relative to this `steps/` directory, not to the skill root:

| Downstream dispatch | Branch-entry file |
|---|---|
| `health-fix` | [health-fix/01-fix-health-blockers.md](health-fix/01-fix-health-blockers.md) |
| `rebase-and-reverify-fixes` | [rebase-and-reverify-fixes/01-rebase-or-update-base.md](rebase-and-reverify-fixes/01-rebase-or-update-base.md) |
| `rebase-resolve-conflict` | [rebase-resolve-conflict/01-rebase-resolve-conflict.md](rebase-resolve-conflict/01-rebase-resolve-conflict.md) |
| `recheck-comments` | [recheck-comments/01-audit-own-comments.md](recheck-comments/01-audit-own-comments.md) |
| `comment-review-only` | [comment-review-only/01-verify-and-report-comments.md](comment-review-only/01-verify-and-report-comments.md) |
| `comment-review-then-super-review` | [comment-review-then-super-review/01-verify-existing-review.md](comment-review-then-super-review/01-verify-existing-review.md) |
| `never-reviewed` | [super-review/01-run-super-review.md](super-review/01-run-super-review.md) |
| `super-review` | [super-review/01-run-super-review.md](super-review/01-run-super-review.md) |
| `super-review-auto-fix` | [super-review-auto-fix/01-run-super-review.md](super-review-auto-fix/01-run-super-review.md) |
| `comment-fix` | [comment-fix/01-verify-comments.md](comment-fix/01-verify-comments.md) |
| `plan-review` | [plan-review/01-run-plan-review.md](plan-review/01-run-plan-review.md) |
| `plan-review-escalated` | [plan-review-escalated/01-run-escalated-plan-review.md](plan-review-escalated/01-run-escalated-plan-review.md) |
| `specialized-review` | [specialized-review/01-run-surface-review.md](specialized-review/01-run-surface-review.md) |
| `specialized-then-super-review` | [specialized-then-super-review/01-run-surface-review.md](specialized-then-super-review/01-run-surface-review.md) |
| `publish` | [publish/01-build-publish-readiness.md](publish/01-build-publish-readiness.md) |

3. Do not open unchosen branch files.
4. For a broad code-review dispatch, carry `two-axis handoff required` to the selected branch. The branch must consume the canonical Standards/Spec contract before claiming review completion; this router does not run either axis. Keep comment-only, docs-only, and explicit specialist-only dispatches on their existing narrow contracts until a broad code-review continuation is selected.
5. Do not run review, verification, fixes, commits, or pushes in this router.

## Exit Criteria
- Exactly one branch-entry file selected.
- No branch-local instructions executed in this step.

## Allowed Outputs
- Selected branch label.
- Selected branch-entry file.

## Handoff
- Read only the selected branch-entry file under `<SKILL_ROOT>/steps/<branch-entry file>`.
