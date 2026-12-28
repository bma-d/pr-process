# Validate Publish Step 01

## Scope
Validate only the publish-readiness artifact and `steps/publish/01-build-publish-readiness.md`.

## Checks
- Route-plan `sideEffectAuthorization` is present and was consumed; branch-local parsing did not reintroduce denied or ambiguous actions.
- Explicit side-effect intent is present for every requested action.
- Artifact records PR head ref/SHA, base ref, author, authenticated user, fork/cross-repo state, mergeability, check rollup, approval freshness, review decision, requested actions, denied actions, ambiguous actions, and side-effect authorization.
- Ambiguous side-effect actions are blocked with a clarification requirement.
- Denied side-effect actions remain denied and absent from planned mutations.
- Self-owned approval is blocked.
- Fork/cross-repo push requires explicit target and permission evidence.
- Merge requires explicit merge intent.
- Bot-thread cleanup requires pushed commit read-back before eligibility.
- Push requests are blocked until pushed commit read-back matches the PR head.
- When push read-back matches the pushed commit, `pr.headSha` reflects that read-back head and preserves the original Step 01 head separately as `pr.sourceHeadSha`.
- If a commit artifact is supplied, it must expose a recognizable commit SHA (`commitFull`, `afterHead`, `commit`, or `pushedCommit`) and readiness must normalize it under `commit.commitFull`.
- Merge and approval requests are blocked on dirty/conflicting/unknown mergeability, stale approvals, failing checks, pending checks, or unknown requiredness until current branch-protection evidence is known.
- A canonical `side-effects-plan.json` is produced or a blocker records why it could not be produced; the plan accounts for every requested, denied, and ambiguous action.
- No push, posting, approval, request-changes, merge, or thread resolution occurred in this branch.

## Pass Criteria
Pass if readiness is complete, all requested side effects are explicitly authorized, denied/ambiguous side effects remain gated, and current-head/check evidence supports any ready action.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise issues
- `publish_gate`: ready, needs-user-approval, or blocked
