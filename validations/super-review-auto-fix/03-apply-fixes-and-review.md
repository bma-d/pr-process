# Validate Super-Review-Auto-Fix Step 03

## Scope
Validate only changed temp-clone files, verification output, iterative review output, and `steps/super-review-auto-fix/03-apply-fixes-and-review.md`.

## Checks
- The Step 02 auto-fix plan, or a sibling artifact named by that plan, persisted
  the change budget before the first implementation edit. Posthoc chat-only or
  backfilled-after-edit budgets fail this gate.
- Every edit maps to an auto-fix plan item and the recorded change budget.
- A `pr-process.super-review-auto-fix-result.v1` artifact exists, or the final report draft carries the same fields with an exact artifact blocker.
- Result declares `commit_gate=pr-process-step03` or `commit_gate=broad-review-skill`. When it declares `pr-process-step03`, this validation owns commit safety for the branch-local auto-fix result and must not require the broad PR review skill's commit-stage readiness/completion packets. When it declares `broad-review-skill`, the corresponding Step 07 packets and pass records must be present.
- Result records the change-budget artifact path or embedded JSON pointer,
  original intent, smallest behavior change, files in budget, required
  verification, non-goals, over-budget findings, `persisted_before_first_edit`,
  and final diff budget status.
- Second-reviewer overlay ran before implementation edits and recorded mode/backend, cadence, review evidence, and before-first-edit proof:
  - `second_reviewer.initialized_before_first_edit=true`
  - `second_reviewer.initial_state_file` or exact proof/blocker
  - reviewer domains/statuses and gate result
- `postable_findings` is explicit. Empty is valid only with a recorded reason.
- Verification commands ran or blockers are exact.
- Iterative review ran after edits, or missing subagent/tool blocker is recorded. Iterative review follow-up fixes outside the change budget are absent unless verified P0/P1 or explicitly user-authorized.
- No push, PR review submission, approval, request-changes, merge, or thread resolution occurred.
- If Step 01 side-effect authorization has requested, denied, or ambiguous actions, the branch handed off to the common side-effects step or recorded an exact blocker.
- Final report includes postable findings, auto-fix result, publish readiness, and side-effect status.

## Pass Criteria
Pass if scoped fixes used a persisted Step 02 change budget and second-reviewer overlay
before the first edit, the final diff stays within the change budget or records
an authorized exception, the result artifact/final report handoff is complete,
the declared commit gate is coherent, verification ran, and iterative review is
clean or blocked with evidence.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `fix_gate`: ready, blocked, or needs-cleanup
