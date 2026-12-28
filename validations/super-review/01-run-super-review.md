# Validate Super-Review Branch Step 01

## Scope
Validate only `steps/super-review/01-run-super-review.md`, the super-review artifact, and side-effect handoff evidence.

## Packet
Give a validator only:

- `steps/super-review/01-run-super-review.md`
- this validation file
- Step 01 route plan and nested `routePlan.sideEffectAuthorization`
- super-review packet and artifact summary
- reviewer/subagent or isolated fallback evidence
- validated findings and blocker summary
- side-effects handoff evidence, if any nested side-effect authorization was requested, denied, or ambiguous

## Checks
- Broad review completed under the broad PR review skill's contract or is blocked with exact reason.
- Subagent fallback follows the broad PR review skill's policy and records `subagents: none` when used.
- Findings are validated against current PR head and de-duplicated.
- No code edit, commit, push, PR review submission, approval, request-changes, merge, or thread resolution occurred in this branch.
- Public review posting, approval, and request-changes are delegated to the common side-effects step and the review-posting skill; this branch does not post directly.
- If Step 01 `routePlan.sideEffectAuthorization` has requested, denied, or ambiguous actions, the branch handed off to the common side-effects step or recorded an exact blocker. Do not rely on a top-level `sideEffectAuthorization` field; it may be absent or null when the structured authorization lives under `routePlan`.

## Pass Criteria
Pass if broad review evidence is current-head grounded, read-only, and any nested side-effect authorization is handed off safely.

Fail if review findings are ungrounded, fallback collapses review domains, GitHub state mutates in this branch, public text bypasses the review-posting skill, or requested side-effect authorization is dropped.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `review_gate`: complete, blocked, or needs-cleanup
