# Validate Rebase-Resolve-Conflict Step 03

## Scope
Validate only `steps/rebase-resolve-conflict/03-push-rebased-head.md`, `push.json`, route plan, and selected branch artifacts.

## Packet
Give a validator only:

- `steps/rebase-resolve-conflict/03-push-rebased-head.md`
- this validation file
- Step 01 `pr-state.json`
- route plan `sideEffectAuthorization` and derived side-effect requests
- Step 02 `temp-clone.json` with `headLineage` and `prHeadRemote`
- iterative review clean/blocker summary
- commit/no-change artifact
- `push.json`
- command/read-back evidence

## Checks
- Downstream dispatch is `rebase-resolve-conflict`.
- Route plan includes `push` side effect only from explicit push intent or the named `conflict-auto-push` policy; denied or ambiguous push intent blocks this step.
- Iterative review baseline is `P0/P1` clean before push, or the push is blocked.
- Temp clone worktree was clean before push.
- Push target is the PR head branch/repository from Step 01 source truth.
- `push_pr_head.py` was invoked with Step 01 original head SHA and `--force-with-lease` for rewritten-history protection.
- Same-repository pushes target `origin` plus the Step 01 head branch.
- Cross-repository pushes use Step 02 `prHeadRemote` with explicit non-origin remote, branch, owner/repo, `--allow-cross-repo`, and permission evidence; missing or failed remote setup blocks push.
- `push_pr_head.py` read back `headRefOid`, and `prHeadAfterPush` equals `pushedCommit`.
- `push.json` records head-lineage transition from original head to local post-fix head, pushed head, and read-back head.
- No posting, approval, request-changes, merge, or thread mutation occurred.

## Pass Criteria
Pass if the validated local rebased head was pushed to the PR head and read-back matched, or if push was blocked with exact safe reason.

Fail if push happened before iterative review clean, targeted the wrong branch/repository, skipped read-back, pushed a dirty worktree, or performed any extra GitHub side effect.

## Return Shape

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `push_gate`: pushed, blocked, or invalid
