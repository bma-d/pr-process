# Approved Branch Step 01: Report Approved

## Purpose
Stop processing when source-truth PR metadata confirms approval.

## Current Context
- Available: Step 01 PR identity and approved review decision.
- Out of bounds: temp clone creation, code review, code edits, commits, pushes, and unchosen branch files.

## Preconditions
- Step 01 route is `approved`.
- `reviewDecision == APPROVED` was confirmed by `gh pr view`.

## Actions
1. Report:
   - PR identity.
   - `reviewDecision: APPROVED`.
   - `Action: stopped`.
   - `Temp clone: none`.
2. Do not run extra review.
3. Do not clone the repository.

## Exit Criteria
- Approved stop report produced.
- No current-checkout or temp-clone side effects occurred.

## Allowed Outputs
- Approved stop report.

## Handoff
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
