# Validate Health-Fix Branch Step 01: Fix Health Blockers

## Scope

Validate only `steps/health-fix/01-fix-health-blockers.md` and selected branch artifacts.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/health-fix/01-fix-health-blockers.md`
- this validation file
- user-requested health-fix intent
- health-blocker ledger
- health-fix change budget
- second-reviewer overlay mode/backend, cadence, and review evidence for implementation work
- changed files
- verification results
- commit hash or skip reason
- side-effect status

## Checks

- Health-fix intent was explicit.
- Every remediated blocker maps to source-truth PR health evidence.
- Fixes are limited to the health-fix change budget for failing checks, conflict/update-base work, or merge-readiness blockers in scope.
- Unrelated test hardening, refactors, and reviewer-discovered P2s are report-only unless the user expanded scope.
- Second-reviewer overlay ran before implementation edits, or the route produced no edits.
- Merge/rebase/update-base work was only performed when explicitly requested.
- Verification covers the touched blocker surface, or records the exact blocker and user-approved partial-work context.
- Commit is skipped when unresolved blockers remain unless the user explicitly approved partial work.
- No GitHub push, post, approval, request-changes, or thread mutation occurred in this step.
- If Step 01 side-effect authorization has requested, denied, or ambiguous actions, the branch handed off to the common side-effects step or recorded an exact blocker.
- Unchosen branch files were not used.

## Pass Criteria

Pass if the health blocker remediation is authorized, scoped, verified, and side-effect-free except for an allowed temp-clone commit.

Fail if health-fix intent is implicit, source-truth health evidence is missing, second-reviewer evidence is absent for implementation edits, change budget is missing, unrelated review/fix work was performed, merge/rebase was implicit, verification is missing without blocker detail, GitHub state was mutated in this step, or requested side-effect authorization is dropped.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `health_fix_gate`: clean, blocked, or needs-user-approval
