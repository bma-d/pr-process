# Rebase-Resolve-Conflict Step 03: Push Rebased Head

## Purpose
Opt-in push of the validated local rebased/conflict-resolved head to the PR branch, guarded by expected-head evidence and PR head read-back.

## Current Context
- Available: clean local iterative review result, canonical rebase-resolve-conflict artifact, temp clone, commit artifact, Step 01 PR metadata, head branch, and route plan with `push` from explicit push intent or named `conflict-auto-push` policy.
- Out of bounds: GitHub posting, approvals, request-changes, merging, thread mutation, unrelated pushes, and unchosen branch files.

## Preconditions
- Downstream dispatch is `rebase-resolve-conflict`.
- Step 02 validation passed with latest local iterative review baseline `P0/P1` clean.
- Local conflict-resolution/iterative review changes are committed in the temp clone, or no changes were needed and the current local head is the intended PR head.
- The route plan contains `push` in `sideEffectRequests` because the user explicitly asked to push or named `conflict-auto-push`.

## Actions
1. Confirm the temp clone worktree is clean and the local head is the reviewed/rebased head.
2. Run `scripts/push_pr_head.py`:

```bash
python3 "<SKILL_ROOT>/scripts/push_pr_head.py" \
  --repo "<TEMP_CLONE_REPO>" \
  --state-json "<STEP_01_OUT_DIR>/pr-state.json" \
  --expected-old-head "<STEP_01_HEAD_SHA>" \
  --force-with-lease \
  --out "<STEP_01_OUT_DIR>/push.json"
```

   For fork PRs, add `--allow-cross-repo --remote "<STEP_02_PR_HEAD_REMOTE>" --branch "<STEP_02_PR_HEAD_BRANCH>"`; use only the Step 02 `prHeadRemote` target.
3. Read `push.json`.
4. If `ok=false`, report the exact blocker and do not post, approve, request changes, merge, or resolve threads. A rebase onto a base that changed `.github/workflows/*` makes the push write those files. Over HTTPS without the gh token's `workflow` scope, `push_pr_head.py` blocks before pushing and records `workflowPaths`, `tokenScopes`, and `remedy` (`gh auth refresh -h github.com -s workflow`, or push over SSH).
5. If `ok=true`, record `pushedCommit`, `prHeadAfterPush`, `headLineage`, and the read-back command evidence.
6. Treat CI/mergeability as pending after push unless a later explicit publish/merge path rechecks it.

## Exit Criteria
- Push either completed with PR-head read-back matching the pushed commit, or blocked with exact reason.
- Push target is the PR head branch from Step 01 source truth.
- Push is guarded by Step 01 original head SHA and `--force-with-lease` so a moved PR head blocks instead of being overwritten.
- No posting, approval, request-changes, merge, or thread mutation occurred.

## Allowed Outputs
- Push artifact path.
- Pushed commit and PR head read-back.
- Push blocker, if any.
- CI/mergeability pending note.

## Handoff
- Validate this step via `validations/rebase-resolve-conflict/03-push-rebased-head.md`.
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
