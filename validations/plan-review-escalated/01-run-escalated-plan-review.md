# Validate Plan-Review-Escalated Step 01

## Scope
Validate only plan-review artifacts and `steps/plan-review-escalated/01-run-escalated-plan-review.md`.

## Checks
- PR is docs-only plan scope.
- Normal plan-review ran first.
- Escalated orthogonal reviewers ran through the iterative review skill in read-only mode, or a subagent/main-thread fallback blocker is recorded.
- Reviewer slices are recorded as complete, partial, or blocked; incomplete slices are not counted clean.
- No docs edits, code edits, pushes, or GitHub mutations occurred.
- If Step 01 side-effect authorization has requested, denied, or ambiguous actions, the branch handed off to the common side-effects step or recorded an exact blocker.
- Findings are reviewer-facing and de-duplicated.

## Pass Criteria
Pass if escalated plan findings are evidence-backed and no mutation occurred.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `plan_gate`: complete, blocked, or needs-cleanup
