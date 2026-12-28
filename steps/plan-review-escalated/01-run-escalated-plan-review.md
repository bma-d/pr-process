# Plan-Review-Escalated Step 01: Run Escalated Plan Review

## Purpose
Review docs-only plan PRs with orthogonal reviewers when the request asks for broad/escalated plan scrutiny.

## Current Context
- Available: temp clone, PR metadata, plan files, docs sources, and explicit plan escalation or super-review intent.
- Out of bounds: editing plan docs, code fixes, pushes, GitHub posting, and unchosen branch files.

## Preconditions
- Downstream dispatch is `plan-review-escalated`.
- Step 01 plan scope identifies a docs-only plan packet or plan-oriented docs.

## Actions
1. Run the normal `plan-review` contract first.
2. Run the iterative review skill in read-only mode with at least two orthogonal plan-review roles. If subagents are unavailable, preserve the same domains as isolated main-thread passes and record `subagents: none`.
3. Do not invoke the code-oriented broad PR review skill unless the user explicitly requested formal PR super-review for the plan.
4. Validate with `validations/plan-review-escalated/01-run-escalated-plan-review.md`.
5. If Step 01 `routePlan.sideEffectAuthorization` has any requested, denied, or ambiguous actions, hand off to [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md) after validation.

## Exit Criteria
- Plan findings are validated, de-duplicated, and reviewer-facing.
- No docs edits or GitHub mutations occurred.
- Final report includes postable findings handoff and auto-fix handoff as `none`.

## Handoff
- If side-effect authorization has any requested, denied, or ambiguous action, read [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
