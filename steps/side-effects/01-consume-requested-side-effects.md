# Side-Effects Step 01: Consume Requested Side Effects

## Purpose
Consume every structured side-effect authorization after the selected processing branch has produced validated current-head artifacts.

## Current Context
- Available: Step 01 `routePlan.sideEffectAuthorization`, head lineage, selected-branch artifacts, validated findings, commit/push/readiness/thread artifacts when present.
- Out of bounds: inventing new review findings, editing code, bypassing the review-posting skill, merging without readiness, resolving human threads by default, or mutating GitHub for denied/ambiguous actions.

## Preconditions
- The selected processing branch completed or blocked with exact artifacts.
- Step 01 route plan records `sideEffectAuthorization`.
- Requested actions, denied actions, and ambiguous actions are known.

## Actions
1. Read `routePlan.sideEffectAuthorization`. Denied and ambiguous actions fail closed and must be recorded in the side-effects plan.
2. For `publish-readiness`, `push`, `approve`, `request-changes`, or `merge`, build or refresh publish readiness:

```bash
python3 "<SKILL_ROOT>/scripts/build_publish_readiness.py" \
  --state-json "<STEP_01_OUT_DIR>/pr-state.json" \
  --commit-json "<COMMIT_JSON_IF_ANY>" \
  --push-json "<PUSH_JSON_IF_ANY>" \
  --ledger-json "<LEDGER_JSON_IF_ANY>" \
  --out "<STEP_01_OUT_DIR>/publish-readiness.json"
```

3. For `post`, `approve`, or `request-changes`, build a `pr-process.review-comment-packet.v1` from validated current-head findings. Then hand off to the review-posting skill; the review-posting skill owns public posting, approval, request-changes submission, duplicate guards, and the plain-wording skill.
4. For `push`, use only `scripts/push_pr_head.py` with Step 01 original head, `--force-with-lease`, and PR-head read-back. Fork PRs must use Step 02 `prHeadRemote` plus `--allow-cross-repo`.
5. For `resolve-threads`, use only `scripts/resolve_review_threads.py` with `--original-head-sha`, `--expected-head-sha`, and read-back flags. Automated cleanup is limited to fixed/stale/rejected automated rows; authenticated-user recheck cleanup requires resolution comments.
6. For `merge`, proceed only after publish readiness is clean, checks/head lineage are current, merge intent is explicit, and branch-protection requiredness is known. If no guarded merge artifact exists, mark merge blocked; do not ad hoc merge.
7. Build or refresh the terminal plan after every artifact-producing action:

```bash
python3 "<SKILL_ROOT>/scripts/build_side_effects_plan.py" \
  --state-json "<STEP_01_OUT_DIR>/pr-state.json" \
  --publish-readiness-json "<STEP_01_OUT_DIR>/publish-readiness.json" \
  --push-json "<PUSH_JSON_IF_ANY>" \
  --thread-resolution-json "<THREAD_RESOLUTION_JSON_IF_ANY>" \
  --review-comment-packet-json "<REVIEW_COMMENT_PACKET_JSON_IF_ANY>" \
  --out "<STEP_01_OUT_DIR>/side-effects-plan.json"
```

8. Stop and report any requested action whose status is `blocked` or whose consumer artifact is missing. Do not substitute a different side effect.

## Exit Criteria
- `side-effects-plan.json` records every requested, denied, and ambiguous action.
- Every requested action is completed, delegated-ready to its owner, blocked with exact reason, denied, or not applicable.
- No denied or ambiguous action mutated GitHub.
- Push/thread/merge paths have current head-lineage evidence or are blocked.
- Final report includes side-effect consumption status.

## Allowed Outputs
- Publish-readiness artifact.
- Review-comment packet and review-posting handoff result, when applicable.
- Push artifact.
- Thread-resolution artifact.
- Merge blocker or guarded merge artifact.
- Terminal side-effects plan.

## Handoff
- Validate this step via `validations/side-effects/01-consume-requested-side-effects.md`.
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
