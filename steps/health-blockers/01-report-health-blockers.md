# Health-Blockers Branch Step 01: Report Health Blockers

## Purpose
Report source-truth non-conflict PR health blockers that make approval or normal review unsafe.

## Current Context
- Available: Step 01 PR identity, mergeability, check status, size summary, and retrieval command output.
- Out of bounds: temp clone creation, code review, code edits, commits, pushes, and unchosen branch files.

## Preconditions
- Step 01 route is `health-blockers`.
- At least one non-conflict health blocker was recorded from unknown mergeability, behind-base state, or status checks.
- Source-truth merge conflicts route to `rebase-resolve-conflict` instead of this terminal report branch.

## Actions
1. Report each blocker with source-truth evidence:
   - merge conflict, unknown mergeability after retry, behind-base blocker, or blocking check failure.
   - exact `gh` command or API field that produced the state.
   - whether the blocker prevents approval, review, or only final merge readiness.
2. Distinguish blockers from warnings:
   - failed or pending required checks are blockers.
   - unrelated optional checks are warnings.
   - unknown mergeability after one retry is a blocker.
3. Recommend the next safe action:
   - fix merge conflict or update base.
   - rerun or inspect failing checks.
   - request explicit override only for report-only review.
4. Do not clone the repository unless the user explicitly asks for a follow-up fix path.

## Exit Criteria
- Every health blocker is listed with source-truth evidence.
- Non-blocking warnings are separated from blockers.
- No current-checkout or temp-clone side effects occurred.

## Allowed Outputs
- Health-blocker report.
- Exact command/error evidence.
- Recommended next action.

## Handoff
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
