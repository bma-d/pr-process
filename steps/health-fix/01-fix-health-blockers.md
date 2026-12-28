# Health-Fix Branch Step 01: Fix Health Blockers

## Purpose
Fix explicitly requested PR health blockers in the temp clone without bypassing side-effect gates.

## Current Context
- Available: temp clone, PR metadata, mergeability/check blocker evidence, setup result, user-requested health-fix intent.
- Out of bounds: comment-fix branch files, review branches, unrelated code review, pushes, posting, approval, request changes, and unchosen branch files.

## Preconditions
- Downstream dispatch is `health-fix`.
- Temp clone is ready.
- Step 01 recorded mergeability, status-check, conflict, behind-base, or merge-readiness blocker evidence.
- User explicitly requested health-blocker remediation, such as fixing failing checks, resolving conflicts, rebasing/updating base, or making the PR merge-ready.

## Actions
1. Build a health-blocker ledger:
   - blocker source: mergeability, status check, conflict, behind-base, or unknown mergeability.
   - exact `gh` field, check name, or command output.
   - requested remediation.
   - whether remediation requires code edits, dependency/setup repair, base update/rebase, or GitHub-side action.
   - change budget: smallest remediation for the exact blocker, files expected to change, verification, and non-goals.
2. Before the first remediation edit, invoke the second-reviewer skill:
   - executor: `pr-process health-fix`.
   - let the skill choose review cadence and reviewer backend unless the user supplied them.
   - record selected cadence, review points, and sidecar evidence in the health-fix artifact/report.
3. For failing checks:
   - inspect the failing check names and local reproduction commands when available.
   - fix only root-cause issues connected to the failing check or requested merge-readiness blocker.
   - keep unrelated test hardening, refactors, and reviewer-discovered P2s report-only unless the user expands scope.
   - run the smallest local verification that reproduces or covers the failing check.
4. For merge conflicts or update-base/rebase work:
   - fetch the PR base ref.
   - use the repository's normal merge/rebase direction only when the user explicitly requested that operation.
   - record conflict files and resolutions.
   - run targeted checks for resolved conflict surfaces.
5. For unknown mergeability:
   - retry source-truth retrieval once.
   - if still unknown, stop blocked unless the user explicitly requested local merge simulation.
6. Commit only when the blocker fix is complete and verification passed. If verification is blocked, commit only after the user explicitly approves the exact partial-work blocker.
7. Do not push or mutate GitHub state in this step. Push requires an explicit follow-up side-effect request and a permission/read-back gate.
8. If Step 01 `routePlan.sideEffectAuthorization` has any requested, denied, or ambiguous actions, hand off to [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md) after validation.

## Exit Criteria
- Every health blocker is fixed, rejected as not locally actionable, or blocked with exact reason.
- Fixes stay limited to the requested health-blocker change budget.
- Second-reviewer overlay cadence and evidence are recorded for any implementation work.
- Verification commands and results are recorded.
- Commit hash is recorded, or commit is skipped with reason.
- No GitHub push, post, approval, request-changes, or thread mutation occurred.
- Requested, denied, and ambiguous side effects are handed to the common side-effects step or reported blocked with exact reason.

## Allowed Outputs
- Health-blocker ledger.
- Fix summary.
- Files changed.
- Verification commands and results.
- Second-reviewer overlay mode/backend, cadence, and review evidence.
- Commit hash or skip reason.
- Push/status-update blocker or pending side-effect note.

## Handoff
- Validate this step via `validations/health-fix/01-fix-health-blockers.md`.
- If validation fails, repair the health-fix artifact or record the validation finding.
- If side-effect authorization has any requested, denied, or ambiguous action, read [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
