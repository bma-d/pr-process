# Publish Step 01: Build Publish Readiness

## Purpose
Build a guarded publish-readiness artifact for explicit push/post/merge/publish requests.

## Current Context
- Available: temp clone, PR metadata, route plan, side-effect request text, verification artifacts, and ledger summaries.
- Out of bounds: actual push, posting, approval, request-changes, merge, or thread resolution until explicitly approved and validated.

## Preconditions
- Downstream dispatch is `publish`.
- Step 01 `routePlan.sideEffectAuthorization` marks publish-readiness, push, post, approve, request-changes, resolve-threads, or merge as `requested`.

## Actions
1. Run `scripts/build_publish_readiness.py`:

```bash
python3 "<SKILL_ROOT>/scripts/build_publish_readiness.py" \
  --state-json "<STEP_01_OUT_DIR>/pr-state.json" \
  --request "<ORIGINAL_REQUEST_OR_SIDE_EFFECT_TEXT>" \
  --commit-json "<COMMIT_JSON_IF_AVAILABLE>" \
  --push-json "<PUSH_JSON_IF_AVAILABLE>" \
  --ledger-json "<LEDGER_JSON_IF_AVAILABLE>" \
  --out "<PUBLISH_READINESS_JSON>"
```

2. Confirm the artifact consumed `routePlan.sideEffectAuthorization`; do not re-interpret raw prose when the route plan is present.
3. Validate target branch, self-owned approval risk, fork permissions, pending/failing checks, mergeability, required verification, and required explicit approvals.
4. Build a terminal side-effect plan with `scripts/build_side_effects_plan.py` so requested actions are either ready, completed, blocked, denied, or not applicable.
5. Do not mutate GitHub in this branch.
6. Validate with `validations/publish/01-build-publish-readiness.md`.

## Exit Criteria
- Publish-readiness artifact exists.
- Side-effect plan records every requested and denied action.
- Required approvals and blockers are explicit.
- No side effect occurred.

## Handoff
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
