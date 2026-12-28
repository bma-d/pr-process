# Validate Rebase-And-Reverify-Fixes Step 02

## Scope
Validate only verification output, comment/fix ledger if any, and `steps/rebase-and-reverify-fixes/02-reverify-fixes.md`.

## Checks
- Verification is labeled against the local rebased/updated head, not GitHub PR head.
- Relevant build/test/check commands ran or blockers are exact.
- Second-reviewer overlay ran before any fix/implementation edits and recorded mode/backend, cadence, and review evidence, or no fix/implementation edits occurred.
- Material comments are verified/fixed/rejected/stale/blocked when in scope.
- No push or PR mutation occurred.

## Pass Criteria
Pass if local rebase/update health is known, any fix work used second-reviewer overlay, and the final report does not claim GitHub head verification.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `verification_gate`: pass, blocked, or needs-fix
