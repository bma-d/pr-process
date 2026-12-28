# Draft Branch Step 01: Report Draft

## Purpose
Stop normal processing for draft PRs unless the user explicitly asked to review a draft, requested auto-fix, or the PR is self-authored.

## Current Context
- Available: Step 01 PR identity, draft state, size summary, health summary, and docs sources.
- Out of bounds: temp clone creation, code review, code edits, commits, pushes, and unchosen branch files.

## Preconditions
- Step 01 route is `draft`.
- `isDraft == true`.
- No explicit draft-review or auto-fix intent was provided.
- The PR is not self-authored.

## Actions
1. Report:
   - PR identity.
   - `isDraft: true`.
   - `Action: stopped`.
   - Draft-review hint: ask for explicit draft-review intent if review should proceed for another author's draft PR.
   - `Temp clone: none`.
2. Do not run extra review.
3. Do not clone the repository.

## Exit Criteria
- Draft stop report produced.
- No current-checkout or temp-clone side effects occurred.

## Allowed Outputs
- Draft stop report.

## Handoff
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
