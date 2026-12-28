# Rebase-And-Reverify-Fixes Step 02: Reverify Fixes

## Purpose
Verify health and comment/fix state against the local rebased head.

## Current Context
- Available: rebase/update artifact, temp clone, PR metadata, material comments, and verification commands.
- Out of bounds: pushes, GitHub posting, approvals, request-changes, merging, and broad review unless explicitly requested.

## Preconditions
- Step 01 validation passed.
- Artifact says `verifiedAgainst=local-rebased-head` or equivalent local updated head marker.

## Actions
1. Run relevant build/test/check commands for the changed surfaces.
2. Before any fix or implementation edit, invoke the second-reviewer skill:
   - executor: `pr-process rebase-and-reverify-fixes`.
   - let the skill choose review cadence and reviewer backend unless the user supplied them.
   - record selected cadence, review points, and sidecar evidence in the local reverify artifact/report.
3. If material comments exist, verify/fix through the comment-fix ledger contract against the local rebased head.
4. Record any remaining blocker and whether it is caused by conflicts, test failures, or missing context.
5. Validate with `validations/rebase-and-reverify-fixes/02-reverify-fixes.md`.

## Exit Criteria
- Local rebased head is verified, blocked, or has scoped remaining fixes.
- Second-reviewer overlay cadence and evidence are recorded for any fix work.
- Final report labels results as local-only until pushed/read back.

## Handoff
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
