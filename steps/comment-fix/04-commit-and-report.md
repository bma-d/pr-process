# Comment-Fix Branch Step 04: Commit And Report

## Purpose
Commit verified temp-clone fixes and return the process report, or hand off to requested PR side effects.

## Current Context
- Available: temp clone, final ledger, final iterative review result, verification results.
- Out of bounds: super-review branch files, new fixes, new review passes, pushes, GitHub posting or thread resolution before the Step 05 gate, and unchosen branch files.

## Preconditions
- Final review loop is `P0/P1` clean, or a blocker is recorded with no safe fix.
- Step 03 validation passed, or its blocker is recorded.
- Temp clone contains only intended changes, and setup-induced changes from `temp-clone.json` are either absent or explicitly adopted by the fix ledger.
- If the second-reviewer skill was active for the fix batch, current second-reviewer completion gate evidence is available before any commit.

## Actions
1. Decide the commit gate:

| Condition | Action |
|---|---|
| Final loop clean, fixes made | Commit. |
| Final loop clean, no changes | No commit; report `none`. |
| Any unresolved blocker | Do not commit unless the user explicitly approved a partial commit after seeing the blocker. |

2. If the second-reviewer skill was active for the fix batch, run its gate check before committing:
   - `overlay_required=true`.
   - Include the current route artifact, init-state artifact or degraded before-first-edit proof, spawn-record artifact, and current sidecar evidence.
   - Set required gate facts from the final iterative review result, targeted checks after the last fix, side-effect permissions, and the final report/ledger record.
   - Preserve the gate-check JSON path in the final report.
   - If `artifacts.allowed=false`, do not commit; report the exact blocked reasons and the last safe verification.

3. If the commit and second-reviewer gates allow a commit, run `scripts/commit_temp_changes.py`:

```bash
python3 "<SKILL_ROOT>/scripts/commit_temp_changes.py" \
  --repo "<TEMP_CLONE_REPO>" \
  --message "fix: address PR review feedback" \
  --allowlist-json "<FINAL_LEDGER_OR_FIX_PLAN_JSON>" \
  --temp-clone-json "<TEMP_CLONE_ARTIFACT>"
```

When verified fixes require supporting test edits that are not named by source
comments, record those files explicitly in the final ledger's top-level
`testPaths` list before validation. If the ledger must remain immutable, pass
each path as `--allow-test-path <RELATIVE_TEST_PATH>` instead. The commit
artifact must preserve the resulting `testPaths`; do not broaden generic
`allowedPaths` merely to get tests staged.

4. Use a more specific Conventional Commit message when the dominant fix is clear; pass it via `--message`.
5. The script stages only the explicit allowlist when supplied, validates
   declared supporting tests against the test-path contract, blocks common
   generated output directories by default, and blocks setup-induced changes
   unless they are explicitly adopted with `--allow-setup-induced`.
6. If legitimate generated/setup-induced files are part of the verified fix, they must appear in the ledger/fix plan and the final report before rerunning with `--allow-generated` or `--allow-setup-induced`.
7. If the script returns `committed=false` with `reason=no changes`, report no commit. If it fails, read the script and artifact before stopping; repair/adapt when the contract is wrong, or report the exact git blocker.
8. Do not amend.
9. Do not push or post GitHub review comments in this step.
10. Return exactly these sections:
   - `PR`: owner/repo, number, base, head, review decision.
   - `Temp clone`: path, env copy count, setup result.
   - `Dispatch`: comments-fixed or blocked.
   - `Change budget`: verified-comment intent, files in budget, non-goals, and report-only scope expansions.
   - `Ledger`: fixed, stale, rejected, blocked counts plus material items.
   - `Verification`: commands and pass/fail/blocker details.
   - `Second-reviewer commit gate`: artifact path and allowed/blocked result when overlay was active, otherwise `none`.
   - `Commit`: hash or `none`.
   - `Head lineage`: original, checked-out, local post-fix, and commit heads.
   - `Push/Post/Threads`: `not requested`, `pending push`, `completed`, or blocker. If bot comments were fixed but not pushed, report that automated thread resolution is pending until a push is requested and succeeds.

## Exit Criteria
- Commit hash recorded, or commit skipped with reason.
- Second-reviewer gate-check ran and passed before commit when overlay was active, or commit was blocked with exact reasons.
- Blocked partial work is not committed without explicit user approval.
- Push/post status recorded.
- Automated review-thread cleanup status recorded when bot comments were fixed, even if pending.
- Final report uses the required sections.

## Allowed Outputs
- Commit hash.
- Final report.
- Push/post blocker, if applicable.

## Handoff
- If Step 01 `routePlan.continuations` includes `super-review-after-comment-fix` or `super-review-auto-fix-after-comment-fix`, read [06-run-requested-continuations.md](06-run-requested-continuations.md), then return here for any requested side-effect handoff.
- Validate this step via `validations/comment-fix/04-commit-and-report.md` before side effects or final report.
- If Step 01 `routePlan.sideEffectRequests` is non-empty, or the user explicitly requested push, posting, approval, request changes, review-thread resolution, PR status update, or later asks to push a bot-comment fix commit, read [05-push-or-post.md](05-push-or-post.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
