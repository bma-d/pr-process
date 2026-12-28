# Closed Branch Step 01: Report Closed

## Purpose
Stop processing when source-truth PR metadata shows the PR is closed or merged.

## Current Context
- Available: Step 01 PR identity, state, merge status if available, and review decision.
- Out of bounds: temp clone creation, code review, code edits, commits, pushes, and unchosen branch files.

## Preconditions
- Step 01 route is `closed`.
- PR `state` is not `OPEN`.

## Actions
1. Report:
   - PR identity.
   - `state`.
   - merged status when available.
   - `Action: stopped`.
   - `Temp clone: none`.
2. Do not run extra review.
3. Do not clone the repository.

## Exit Criteria
- Closed/merged stop report produced.
- No current-checkout or temp-clone side effects occurred.

## Allowed Outputs
- Closed/merged stop report.

## Handoff
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
