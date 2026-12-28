# Rebase-Resolve-Conflict Step 02: Review Local Rebased Head

## Purpose
Run the iterative review skill on the locally rebased/conflict-resolved head so the rebase does not break branch functionality or previously merged base behavior.

## Current Context
- Available: local rebased head, conflict-resolution artifact, verification results, PR metadata, PR body, changed paths, and docs sources.
- Out of bounds: pushes unless explicitly requested or named by `conflict-auto-push`, GitHub posting, approvals, request-changes, merging, thread mutation, and unchosen branch files.

## Preconditions
- Step 01 validation passed.
- Artifact says the target is a local rebased/conflict-resolved head.
- No unresolved conflict markers remain.

## Actions
1. Read `artifacts.iterativeReviewPacket` from `<STEP_01_OUT_DIR>/rebase-resolve-conflict.json`.
2. Invoke the iterative review skill with that packet:
   - target: `local rebased/conflict-resolved head versus PR base`.
   - acceptance: use the packet's branch-intent and base-behavior preservation criteria.
   - include the conflict ledger, touched files, PR body evidence, and verification state named by the packet.
3. Use at least these review domains unless the change is demonstrably trivial:
   - conflict-resolution correctness.
   - branch-intent preservation.
   - base-behavior regression risk.
   - verification adequacy for touched surfaces.
4. If changed or conflict paths include schema, database migration, generated
   contract, or deployment-state files, discover and run the repo's focused
   consistency check for that surface before a clean Step 02 gate, or record an
   exact blocker. Examples include migration prefix/order checks, schema
   generated-code checks, or deploy manifest validators named by repo scripts.
5. Verify every material `P0` or `P1` iterative review finding before fixing.
6. Before fixing verified `P0`/`P1` findings, invoke the second-reviewer skill:
   - executor: `pr-process rebase-resolve-conflict iterative review fixes`.
   - let the skill choose review cadence and reviewer backend unless the user supplied them.
   - record selected cadence, review points, and sidecar evidence in the canonical artifact/report.
7. Fix verified `P0`/`P1` findings in the temp clone, rerun the smallest relevant verification, and commit only when the latest local review baseline is `P0/P1` clean or explicitly blocked.
8. If Step 01 route plan records `intentFlags.autoFix=true` but the source-truth conflict route preempted `super-review-auto-fix`, resolve that intent explicitly before the Step 02 report:
   - do not jump into unchosen `super-review-auto-fix` branch files from this step.
   - classify every remaining iterative review, second-reviewer, or specialist finding as one of: `fixed_in_budget`, `required_p0_p1_safety`, `blocked`, or `report_only_scope_expansion`.
   - fix only findings needed to preserve PR branch intent, already-merged base behavior, or verified `P0`/`P1` safety. Ordinary `P2`/quality hardening outside the conflict/rebase budget remains report-only unless the user expands scope.
   - record any stricter second-reviewer completion gate separately from the `pr-process` Step 02 gate. A second-reviewer gate that remains blocked only by explicitly report-only `P2+` findings does not fail this step, but it must be disclosed as a blocked stricter gate.
   - include a `Post-review auto-fix handoff` entry for report-only findings that could be handled by a later explicit fix route.
9. Rerun `scripts/rebase_resolve_conflict.py --phase continue` with current `--verification-json`, `--commit-json`, and `--iterative-review-result-json` so the canonical artifact reflects any iterative review fixes and the final loop decision. When supplying refreshed `--second-reviewer-json`, retain `preEditEvidence.baseline` and `currentGateEvidence.baseline`; add or update `postEditEvidence` without flattening or replacing earlier phase evidence.
10. Do not post, approve, request changes, merge, or mutate review threads.
11. Do not push from this step. Only hand off to the push step when Step 01 route plan `sideEffectRequests` contains `push` because the user explicitly asked to push or named the `conflict-auto-push` policy.

## Exit Criteria
- Latest local iterative review baseline is `P0/P1` clean or blocked with exact reason.
- Material findings are fixed, rejected, or blocked with evidence.
- Second-reviewer overlay cadence and evidence are recorded for any post-review fix batch.
- Pre-edit, current-gate, and any post-edit second-reviewer baselines remain separately
  addressable in the canonical artifact.
- When explicit auto-fix intent was preempted by the conflict route, every remaining finding is dispositioned as fixed, required safety work, blocked, or report-only scope expansion.
- Any stricter second-reviewer completion gate is reported separately from the `P0/P1` Step 02 gate.
- Final verification after the last fix batch is recorded.
- Focused schema/migration/contract/deploy consistency checks are recorded when
  the reviewed paths touch those surfaces, or an exact blocker is recorded.
- Canonical artifact records the latest iterative review result when a result JSON exists.
- Local commit hashes are recorded, or commit is skipped with reason.
- No GitHub post, approval, request-changes, merge, or thread mutation occurred.

## Allowed Outputs
- Review target and baseline.
- Review domains and reviewer/subagent count.
- Material findings ledger.
- Fix summary.
- Final verification commands and results.
- Second-reviewer overlay mode/backend, cadence, and review evidence.
- Explicit auto-fix intent disposition when the conflict route preempted `super-review-auto-fix`.
- Commit hashes or skip reasons.
- Push readiness note, including whether the named `conflict-auto-push` policy or explicit push intent is present.

## Handoff
- Validate this step via `validations/rebase-resolve-conflict/02-review-local-rebased-head.md`.
- If validation passes, the local iterative review baseline is `P0/P1` clean, and Step 01 route plan contains `push` in `sideEffectRequests`, read [03-push-rebased-head.md](03-push-rebased-head.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
