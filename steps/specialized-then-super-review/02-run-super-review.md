# Specialized-Then-Super-Review Step 02: Run Super Review

## Purpose
Run broad PR review after specialist coverage, without losing the specialist findings.

## Current Context
- Available: specialist review artifact, temp clone, PR metadata, diff, docs sources, and sensitive-surface summary.
- Out of bounds: code edits, commits, pushes, GitHub posting, and thread resolution.

## Preconditions
- Step 01 validation passed.

## Actions
1. Run `steps/super-review/01-run-super-review.md`.
2. Include specialist findings and coverage gaps in the reviewer packet.
3. De-duplicate broad-review findings against specialist findings.
4. Validate with `validations/specialized-then-super-review/02-run-super-review.md`.
5. If Step 01 `routePlan.sideEffectAuthorization` has any requested, denied, or ambiguous actions, hand off to [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md) after validation.

## Exit Criteria
- Broad review completed or blocked.
- Final report separates specialist findings, broad findings, duplicates, and blockers.

## Handoff
- If side-effect authorization has any requested, denied, or ambiguous action, read [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
