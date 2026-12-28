# Validate Rebase-Resolve-Conflict Step 02

## Scope
Validate only `steps/rebase-resolve-conflict/02-review-local-rebased-head.md`, iterative review artifacts, selected branch artifacts, and final verification output.

## Packet
Give a validator only:

- `steps/rebase-resolve-conflict/02-review-local-rebased-head.md`
- this validation file
- conflict-resolution artifact
- canonical `rebase_resolve_conflict.py` iterative review packet
- iterative review domain plan and outputs
- material findings ledger
- second-reviewer overlay mode/backend, cadence, and review evidence for post-review fix batches
- fixes and verification results
- explicit auto-fix intent disposition when conflict routing preempted
  `super-review-auto-fix`
- commit hashes or skip reasons
- canonical `artifacts.iterativeReviewResult` when iterative review result JSON exists
- post-commit E2E evidence when the local temp commit touches `<e2e-specs>/**`
  specs that carry `@p0`, `@p1`, `PRIORITY.P0`, or `PRIORITY.P1`
- side-effect status
- push readiness note

## Checks
- Review target is the local rebased/conflict-resolved head versus PR base.
- Iterative review packet comes from `artifacts.iterativeReviewPacket` in the canonical rebase-resolve-conflict artifact.
- Reviewers used the packet's exact repository identity and recorded
  `git -C <repoPath> rev-parse HEAD == headSha` before inspection; no reviewer
  inferred the invoking checkout from ambient cwd.
- Iterative review covered branch-intent preservation and already-merged base behavior regression risk.
- Latest local iterative review baseline is `P0/P1` clean or blocked with exact reason.
- Second-reviewer overlay ran before any post-review fix batch, or no post-review fix batch occurred.
- Second-reviewer phase evidence remains distinct: pre-edit and current-gate baseline IDs
  survive the final artifact refresh, with post-edit evidence additive when a
  fix batch occurred.
- Every material `P0`/`P1` finding is fixed, rejected with evidence, or blocked with exact reason.
- If Step 01 route plan has `intentFlags.autoFix=true` but selected
  `rebase-resolve-conflict`, every remaining iterative review, second-reviewer, or specialist
  finding is classified as `fixed_in_budget`, `required_p0_p1_safety`,
  `blocked`, or `report_only_scope_expansion`.
- A stricter second-reviewer completion gate is reported separately from the `pr-process`
  Step 02 `P0/P1` gate; a second-reviewer gate blocked only by explicitly report-only
  `P2+` findings does not fail Step 02.
- Final verification after the last fix batch ran, or blocker is exact.
- If changed or conflict paths include schema, database migration, generated
  contract, or deployment-state files, the repo-discoverable focused
  consistency check for that surface ran, or blocker is exact.
- Canonical artifact records `artifacts.iterativeReviewResult` when a iterative review
  result JSON exists.
- If the temp-clone commit modifies `<e2e-specs>/**` P0/P1 specs, final verification includes
  post-commit evidence from the affected specs, an equal-or-broader E2E command, or an exact
  blocker. Pre-commit E2E output is not sufficient for committed-head readiness.
- Report labels all results as local-only until pushed and read back.
- No GitHub post, approval, request-changes, merge, or thread mutation occurred.
- Clean iterative review results hand off to `steps/rebase-resolve-conflict/03-push-rebased-head.md` only when route plan `sideEffectRequests` includes `push` from explicit push intent or the named `conflict-auto-push` policy.

## Pass Criteria
Pass if local rebase/conflict resolution has iterative review evidence, required
surface-specific consistency checks are recorded or exactly blocked, and no
unresolved `P0`/`P1` remains without a blocker.

Fail if iterative review did not run, second-reviewer evidence is absent for a post-review fix batch, skipped base/branch preservation coverage, has malformed or suspiciously narrow output without retry, claims committed-head readiness for touched P0/P1 E2E specs using only pre-commit E2E evidence, claims GitHub PR head verification before push/read-back, or hands off to push without explicit push intent or `conflict-auto-push`.

Also fail if explicit auto-fix intent was preempted by conflict routing and the
report leaves remaining `P2+` findings unclassified, claims auto-fix completion
without the disposition ledger, or says all completion gates passed while a
stricter second-reviewer gate is blocked.

## Return Shape

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `iterative_review_gate`: clean, blocked, or needs-fix
