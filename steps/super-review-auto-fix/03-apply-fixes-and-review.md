# Super-Review-Auto-Fix Step 03: Apply Fixes And Review Loop

## Purpose
Apply scoped fixes in the temp clone and verify them with tests plus a clean review loop.

## Current Context
- Available: auto-fix plan, temp clone, docs sources, and verification commands.
- Out of bounds: pushes, GitHub posting, approvals, request-changes, merging, and unrelated refactors.

## Preconditions
- Step 02 validation passed.
- Auto-fix plan has at least one fix group.
- The Step 02 auto-fix plan, or a sibling artifact named by that plan, persists
  the change budget before any implementation edit. If the budget exists only
  in chat text or is reconstructed after edits begin, stop and return to Step
  02; do not backfill it and continue.

## Actions
1. Read the Step 02 auto-fix plan and record the exact change-budget artifact
   path or embedded JSON pointer in the branch result before invoking mutation
   work. Confirm it includes original intent, smallest behavior change, files in
   budget, required verification, and non-goals. Treat a missing, empty, or
   posthoc-only change budget as a gate blocker before the first edit.
2. Invoke the second-reviewer skill before the first edit:
   - executor: `pr-process super-review-auto-fix`.
   - let the skill choose review cadence and reviewer backend unless the user supplied them.
   - record before-first-edit proof, selected cadence, review points, and sidecar evidence in the auto-fix result.
3. Restate the persisted Step 02 change budget and apply only planned fixes inside it.
4. Run the plan's verification commands.
5. Run the iterative review skill on the changed temp clone before claiming the fix is ready. Fix follow-up findings only when they are inside the change budget or are verified P0/P1 regressions caused by the fix; otherwise record them as report-only scope expansions.
6. Write or update a `pr-process.super-review-auto-fix-result.v1` artifact in the branch artifact directory before validation. If artifact writing is blocked, put the same fields in the final report draft and record the blocker. Required fields:
   - `commit_gate`: `pr-process-step03` for this branch-local auto-fix gate, or `broad-review-skill` only when the run explicitly entered the broad PR review skill's commit stage as the mutation executor. This branch does not require the broad PR review skill's commit-stage readiness/completion packets when it consumes structured findings from a completed review and stays inside the `pr-process` auto-fix path.
   - `findings`: each planned finding id, severity, disposition, edited files, and concise fix summary.
   - `postable_findings`: reviewer-facing handoff entries for fixed, rejected, or blocked findings, or an explicit empty array with a reason when nothing is postable.
   - `change_budget`: artifact path or embedded JSON pointer, original intent, smallest behavior change, files in budget, required verification, non-goals, over-budget findings, whether the budget was persisted before first edit, and whether the final diff stayed inside budget.
   - `second_reviewer`: executor, mode, backend, cadence, `initialized_before_first_edit`, `initial_state_file` or exact proof/blocker, review points, domains, reviewer statuses, and gate result.
   - `iterative_review`: stop bar, final status, reviewer/domain statuses, fixed follow-up findings, and unresolved findings.
   - `verification`: command, cwd, and status for every required command or exact blocker.
   - `side_effects`: push/post/merge/thread-resolution requested/performed booleans.
   - `publish_readiness`: local commit, push, post, merge, and thread-resolution readiness or blockers.
   - `changed_files` and head lineage fields for original, checked-out, current remote, local post-fix, pushed, and read-back heads when available.
7. Before committing, compare the final diff to the change budget. Trim any over-budget edit unless it is required P0/P1 safety work or the user explicitly expanded scope.
8. Commit only in the temp clone when the user requested a commit or the branch contract needs a local handoff commit.
9. Validate with `validations/super-review-auto-fix/03-apply-fixes-and-review.md`. Use this validation as the commit-safety gate for `commit_gate=pr-process-step03`; do not fail solely because the broad PR review skill's commit-stage packets are absent unless this run actually selected `commit_gate=broad-review-skill`.
10. If Step 01 `routePlan.sideEffectAuthorization` has any requested, denied, or ambiguous actions, hand off to [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md) after validation.

## Exit Criteria
- Planned findings are fixed, rejected with evidence, or blocked.
- Step 02 change-budget evidence is persisted before the first implementation
  edit and is referenced by path or embedded JSON pointer in the result.
- Final diff stays within the change budget, or every over-budget edit has explicit user expansion or verified P0/P1 rationale.
- Second-reviewer overlay before-first-edit proof, cadence, and evidence are recorded.
- Verification and iterative review results are recorded.
- `pr-process.super-review-auto-fix-result.v1` exists, or the final report draft carries the same fields with an exact artifact blocker.
- The result records which commit gate was used and does not ambiguously mix `pr-process` Step 03 and the broad PR review skill's commit-gate requirements.
- Final report includes postable findings, auto-fix result, publish readiness, and side-effect status.
- Requested, denied, and ambiguous side effects are handed to the common side-effects step or reported blocked with exact reason.

## Handoff
- If side-effect authorization has any requested, denied, or ambiguous action, read [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
