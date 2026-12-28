# Specialized-Then-Super-Review Step 01: Run Surface Review

## Purpose
Run the requested specialist review first, then carry its findings into broad PR review.

## Current Context
- Available: temp clone, PR metadata, sensitive-surface labels, diff, docs sources, and explicit specialized plus super-review intent.
- Out of bounds: code edits, commits, pushes, GitHub posting, broad review execution, and unchosen branch files.

## Preconditions
- Downstream dispatch is `specialized-then-super-review`.
- Sensitive surfaces are present and grounded in changed paths.

## Actions
1. Run `steps/specialized-review/01-run-surface-review.md`.
2. Preserve specialist findings and coverage gaps.
3. Validate with `validations/specialized-then-super-review/01-run-surface-review.md`.

## Exit Criteria
- Specialist review completed or blocked.
- Findings are ready for broad-review context.
- No code edit or GitHub side effect occurred.

## Handoff
- If blocked, read [../04-self-heal-proposal.md](../04-self-heal-proposal.md), then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- Otherwise read [02-run-super-review.md](02-run-super-review.md).
