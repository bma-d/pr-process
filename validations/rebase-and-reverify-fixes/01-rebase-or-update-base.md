# Validate Rebase-And-Reverify-Fixes Step 01

## Scope
Validate only the rebase/update artifact and `steps/rebase-and-reverify-fixes/01-rebase-or-update-base.md`.

## Checks
- Explicit rebase/update-base/conflict intent exists.
- Change budget records the exact operation, allowed conflict-resolution files, required verification, and non-goals.
- Second-reviewer overlay ran before local rebase/update or conflict-resolution work and recorded mode/backend, cadence, and review evidence.
- Operation is recorded as `rebase` or `merge-base-update`.
- `originalPrHeadSha`, `fetchedBaseSha`, `baseRef`, `verifiedAgainst`, `localHeadAfterOperation`, `conflictFiles`, `commands`, and `githubStateChanged: false` are recorded.
- No push or PR mutation occurred.
- Conflict resolution is scoped to the temp clone.

## Pass Criteria
Pass if local head state is explicit, budget-scoped, checked by the second reviewer, and safe to verify.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `rebase_gate`: ready, conflicted, or blocked
