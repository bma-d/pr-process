# Comment-Fix Branch Step 05: Push Or Post

## Purpose
Perform requested push, review posting, automated review-thread cleanup, explicit human review-thread resolution, or PR-status side effects after permission and safety checks.

## Current Context
- Available: temp clone, commit hash or no-commit reason, final ledger, verification results, PR metadata, authenticated user login, PR author, head repo/owner, requested side effect, and review-thread IDs for automated fixed/stale/rejected comments.
- Out of bounds: super-review branch files, new fixes, new review passes, unrelated GitHub updates, and unchosen branch files.

## Preconditions
- Step 01 `routePlan.sideEffectAuthorization` marks push, posting, approval, request changes, merge, or review-thread resolution as `requested`; `denied` and `ambiguous` actions are blocked.
- If the original route was requested as bot-comment fix/address work, automated thread cleanup is part of the push side effect for fixed/stale/rejected automated review threads only.
- Step 04 commit/report gate completed.
- Step 03 final review loop is `P0/P1` clean, or a blocker is recorded and the user explicitly approved the exact partial side effect.
- No unresolved blocker exists unless the user explicitly approved the exact partial side effect.

## Actions
1. Verify permissions and target:
   - authenticated user login.
   - PR author login and whether this is a self-owned PR.
   - head repository owner/name and whether it is a fork.
   - current temp-clone branch and commit hash.
   - push permission or exact `gh`/git blocker.
2. Build a terminal side-effect plan before running the push script, posting to GitHub, or resolving review threads:

```bash
python3 "<SKILL_ROOT>/scripts/build_side_effects_plan.py" \
  --state-json "<STEP_01_OUT_DIR>/pr-state.json" \
  --publish-readiness-json "<PUBLISH_READINESS_JSON_IF_AVAILABLE>" \
  --push-json "<PUSH_JSON_IF_AVAILABLE>" \
  --thread-resolution-json "<THREAD_RESOLUTION_JSON_IF_AVAILABLE>" \
  --review-comment-packet-json "<REVIEW_COMMENT_PACKET_JSON_IF_AVAILABLE>" \
  --out "<STEP_01_OUT_DIR>/side-effects-plan.json"
```

   Validate it via `validations/comment-fix/05-push-or-post.md`; any requested action still `blocked` or `ready` must be completed by its owner or reported as a blocker.
3. If validation fails, repair the plan or record the validation finding.
4. Enforce side-effect guards:
   - Do not approve a self-owned PR.
   - Do not request changes on a PR when the only remaining issue is already fixed by the pushed commit.
   - Do not push to a fork unless permissions and remote target are explicit.
   - Do not post duplicate comments for already represented ledger items.
   - Do not resolve review threads mapped to unresolved `verified` or `blocked` ledger items.
   - Do not resolve human-authored threads unless the user explicitly requested human thread resolution.
   - Do not resolve automated fixed-thread IDs until the commit containing the fix is confirmed on the PR head.
5. For explicit push, run `scripts/push_pr_head.py`:

```bash
python3 "<SKILL_ROOT>/scripts/push_pr_head.py" \
  --repo "<TEMP_CLONE_REPO>" \
  --state-json "<STEP_01_OUT_DIR>/pr-state.json" \
  --expected-old-head "<STEP_01_ORIGINAL_HEAD_SHA>" \
  --force-with-lease \
  --out "<STEP_01_OUT_DIR>/push.json"
```

   For fork PRs, pass the explicit non-origin remote and branch from Step 02 `prHeadRemote`, plus `--allow-cross-repo`. The script must push to the PR's actual `headRefName` from Step 01 and confirm the PR head SHA matches the pushed commit before any automated thread cleanup. If it fails, read the artifact and script, repair/adapt only if the contract is wrong, otherwise report the exact push/read-back blocker.
   For smoke testing only, use `--dry-run` and do not treat it as a completed push.
   Over an HTTPS remote, a push whose diff from the current PR head touches `.github/workflows/` is blocked before `git push` unless `gh api --include user` lists the `workflow` scope. GitHub would refuse it with HTTP 403. `push.json` then carries `workflowPaths`, `tokenScopes`, and `remedy`. Report the blocker so the operator can run `gh auth refresh -h github.com -s workflow`, or push over SSH. SSH remotes skip the check.

6. For explicit PR review posting:
   - post only verified unresolved items.
   - use current diff anchors; if anchors drifted, put the issue in the review body.
   - include blocker details in the body when inline anchors are unavailable.
7. For automated review-thread cleanup after a successful push, or for explicit review-thread resolution:
   - resolve only thread IDs mapped to automated ledger items marked `fixed`, `stale`, or `rejected`.
   - resolve duplicate groups only when the whole unique claim is no longer actionable.
   - skip human-authored threads unless explicitly requested.
   - read back review threads after mutation and record `isResolved`.
   - preserve head lineage in the final ledger: original reviewed head from Step 01 and current pushed/read-back PR head after push.
8. Use `scripts/resolve_review_threads.py` for review-thread cleanup:

```bash
python3 "<SKILL_ROOT>/scripts/resolve_review_threads.py" --ledger-json "<FINAL_LEDGER_JSON>" --execute \
  --author-scope automated \
  --reply-mode none \
  --original-head-sha "<STEP_01_ORIGINAL_HEAD_SHA>" \
  --expected-head-sha "<PUSHED_PR_HEAD_SHA>" \
  --readback-before
```

   Use `--author-scope human-explicit` or `--include-human` only when the user explicitly requested human-thread resolution. Do not add bot-thread replies unless the user explicitly requested them. If the script output is incomplete or cannot read the ledger shape, read and repair/adapt it, then rerun or report exact blocker.
9. Record exact command output or blocker.
10. Rerun `build_side_effects_plan.py` after each side-effect artifact is produced so the final report shows every requested action consumed, completed, or blocked.

## Exit Criteria
- Requested side effect completed or blocked with exact reason.
- Self-owned and fork/permission constraints were checked.
- No duplicate comments were posted.
- Inline anchors were current, or fallback body text was used.
- Review-thread cleanup touched only pushed, non-actionable, verified-safe automated threads unless human thread resolution was explicitly requested, and was read back.
- `side-effects-plan.json` records every requested, denied, ambiguous, completed, and blocked action.

## Allowed Outputs
- Push result.
- Posted review/comment summary.
- Resolved thread summary.
- Permission and self-owned guard result.
- Blocker record, if any.

## Handoff
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
