# Validate Batch Super-Review-Auto-Fix Step 01

## Scope
Validate only `steps/batch-super-review-auto-fix/01-resolve-target-set.md` and the Step 01 batch artifacts.

## Checks
- Batch route was explicitly requested by wording such as "every PR", "all supplied PRs", "auto-fix and push every PR", or "run until sufficiently reviewed".
- Plain "stacked PRs" requests with a concrete ordered PR list are rejected from this batch route and routed to stacked terminal merge unless the user explicitly asked for review/auto-fix/sufficiency.
- Goal feature availability was checked before PR mutation.
- `create_goal` was called before PR work, or the route blocked because goal tools were unavailable.
- Target PRs came from explicit user input, or open-PR discovery was explicitly requested and command evidence was recorded.
- Missing PR identifiers caused one short clarification instead of ad hoc open-PR discovery.
- Batch ledger uses `pr-process.batch-super-review-auto-fix.v1` semantics with one row per target PR.
- Side-effect scope is explicit: only validated conflict-resolution and auto-fix pushes are authorized when push was requested; merge/approve/request-changes/close/deploy/unrelated posting remain unauthorized.
- No clone, review, edit, commit, push, post, approval, merge, or thread mutation occurred.

## Pass Criteria
Pass if the target set, goal, ledger, and side-effect scope are explicit before mutation.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `batch_gate`: ready, needs-targets, or blocked
