# Specialized-Review Branch Step 01: Run Surface Review

## Purpose
Run a read-only review path tailored to sensitive PR surfaces.

## Current Context
- Available: temp clone, PR metadata, changed-file list, sensitive-surface labels and representative paths, docs sources, setup result.
- Out of bounds: comment-fix branch files, recheck-comments branch files, code edits, commits, pushes, posting, approval, request changes, and unchosen branch files.

## Preconditions
- Downstream dispatch is `specialized-review` or `specialized-then-super-review` when invoked as the specialist sub-contract of the composite branch.
- Temp clone is ready.
- Step 01 recorded one or more sensitive-surface labels.

## Actions
1. Choose review packets by recorded surface label:
   - auth/session/permission/token/secret/crypto/webhook/payment: security-focused packet.
   - migration/database/schema/query: database-focused packet.
   - deployment/infrastructure/CI/production config: release-safety packet.
2. Keep each packet narrow:
   - PR identity and head SHA.
   - only relevant changed paths and diff excerpts.
   - relevant docs sources.
   - exact review question for that surface.
3. Use the most relevant available skill or subagent:
   - security review for security-sensitive surfaces.
   - database or Postgres review for schema/query surfaces.
   - iterative review for release-safety surfaces.
4. If a required specialist path is unavailable, use the narrow packet in the main thread and record the fallback.
5. Verify all findings against the current PR diff before reporting.
6. Do not edit code, commit, push, approve, request changes, or post comments unless the user explicitly asked for posting and a later selected path permits it.
7. If Step 01 `routePlan.sideEffectAuthorization` has any requested, denied, or ambiguous actions, build current-head findings/readiness artifacts as applicable and hand off to [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md) after validation.

## Exit Criteria
- Each sensitive-surface label has a completed review packet or exact blocker.
- Findings are verified against current PR head.
- No unrelated surfaces were reviewed.
- No current-checkout files were changed.

## Allowed Outputs
- Surface-review artifact summary.
- Verified findings.
- Clean-surface notes.
- Blocker record, if any.

## Handoff
- Validate this step via `validations/specialized-review/01-run-surface-review.md`.
- If validation fails, repair the review artifact or record the validation finding.
- If side-effect authorization has any requested, denied, or ambiguous action, read [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
