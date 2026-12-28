# Rebase-And-Reverify-Fixes Step 01: Rebase Or Update Base

## Purpose
Perform explicitly requested local rebase/update-base/conflict work before verifying or fixing comments.

## Current Context
- Available: temp clone, PR metadata, base/head refs, mergeability/check blockers, and explicit rebase/update-base intent.
- Out of bounds: pushes, GitHub posting, approvals, request-changes, merging, broad review, and unchosen branch files.

## Preconditions
- Downstream dispatch is `rebase-and-reverify-fixes`.
- User explicitly requested rebase, update-base, conflict resolution, or equivalent merge-readiness work.
- Temp clone setup validation passed.

## Actions
1. Run `scripts/rebase_or_update_base.py` in dry-run/plan mode first.
2. Record a change budget for the explicit operation: rebase/update-base intent, conflict files if known, files allowed for conflict resolution, required verification, and non-goals.
3. Invoke the second-reviewer skill before executing local rebase/update or resolving conflicts:
   - executor: `pr-process rebase-and-reverify-fixes`.
   - let the skill choose review cadence and reviewer backend unless the user supplied them.
   - record selected cadence, review points, and sidecar evidence in the rebase/update artifact/report.
4. Execute only the explicit operation: `rebase` or `merge-base-update`.
5. Resolve conflicts only when requested, scoped to the PR branch, and inside the change budget.
6. Do not push.
7. Validate with `validations/rebase-and-reverify-fixes/01-rebase-or-update-base.md`.

## Exit Criteria
- Local rebased/updated head exists, or blocker/conflicts are recorded.
- Artifact/report records the change budget plus `originalPrHeadSha`, `fetchedBaseSha`, `baseRef`, `operation`, `verifiedAgainst`, `conflictFiles`, `localHeadAfterOperation`, `commands`, and `githubStateChanged: false`.
- Second-reviewer overlay cadence and evidence are recorded for the local rebase/update operation.
- No push or PR mutation occurred.

## Handoff
- If blocked, read [../04-self-heal-proposal.md](../04-self-heal-proposal.md), then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- Otherwise read [02-reverify-fixes.md](02-reverify-fixes.md).
