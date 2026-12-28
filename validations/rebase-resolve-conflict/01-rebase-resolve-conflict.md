# Validate Rebase-Resolve-Conflict Step 01

## Scope
Validate only `steps/rebase-resolve-conflict/01-rebase-resolve-conflict.md` and selected branch artifacts.

Do not read future step files, unchosen branch files, or future validation files.

## Packet
Give a validator only:

- `steps/rebase-resolve-conflict/01-rebase-resolve-conflict.md`
- this validation file
- Step 01 PR conflict evidence
- conflict ledger
- change budget
- second-reviewer overlay mode/backend, cadence, and review evidence for local rebase/conflict-resolution work
- changed files
- `scripts/rebase_resolve_conflict.py` artifact
- Step 02 temp-clone setup baseline
- verification results
- commit hash or skip reason
- side-effect status

## Checks
- Downstream dispatch is `rebase-resolve-conflict`.
- Source-truth merge conflict exists: `mergeable=CONFLICTING` or `mergeStateStatus=DIRTY`.
- The canonical artifact has `contractVersion: pr-process.rebase-resolve-conflict.v1`, `ok`, `action`, `artifacts`, `warnings`, `errors`, and `commands`.
- The canonical artifact records `artifacts.originalPrHeadSha`, `artifacts.baseRef`, `artifacts.fetchedBaseSha`, `artifacts.localHeadAfterOperation`, `artifacts.conflictFiles`, `artifacts.unresolvedConflictFiles`, `artifacts.resolvedConflictFiles`, `artifacts.changedFiles`, `artifacts.sourceTruthDiffClass`, `artifacts.verification`, `artifacts.commit`, and `artifacts.iterativeReviewPacket`.
- For execute phase artifacts, `artifacts.plannedBaseSha` matches the prior plan artifact's `artifacts.fetchedBaseSha`; if execute-time fetch sees a different base, the artifact fails closed with `stale_planned_base` before any `git rebase` command.
- If execute phase lacks a prior plan artifact with `artifacts.fetchedBaseSha`, the artifact fails closed with `missing_planned_base_artifact` before any `git rebase` command.
- Change-budget evidence records conflict-remediation intent, files allowed for conflict resolution, required verification, and non-goals.
- If semantic rebase findings expanded the budget beyond observed unmerged files, the change budget records finding id, source-truth proof, allowed paths, required verification, and non-goals.
- When change-budget or second-reviewer evidence exists as JSON, the canonical artifact records it under `artifacts.changeBudget` and `artifacts.secondReviewerOverlay`/`artifacts.secondReviewer` rather than only in the final narrative.
- Canonical second-reviewer evidence keeps distinct `preEditEvidence.baseline` and
  `currentGateEvidence.baseline` values plus matching
  `artifacts.secondReviewerBaselines.preEdit/currentGate` summaries; later refreshes do
  not discard either phase.
- `artifacts.iterativeReviewPacket` names local rebased/conflict-resolved head versus PR base and includes branch-intent and base-behavior preservation acceptance.
- `artifacts.iterativeReviewPacket.repositoryIdentity` records the canonical temp-clone
  path, base/head refs and exact SHAs, diff spec, and verification cwd; its
  `headSha` matches `artifacts.localHeadAfterOperation`.
- If `artifacts.sourceTruthDiffClass.docsOnlyClaimed=true`, then `nonDocChangedFiles` is empty before a clean Step 01 pass, or the artifact is blocked with `docs_only_source_truth_mismatch` and exact non-doc paths.
- `artifacts.conflictFiles` persists all files observed as unmerged conflicts across later successful `continue` artifact rewrites.
- `artifacts.unresolvedConflictFiles` is empty after a clean successful continue.
- `artifacts.resolvedConflictFiles` is limited to files observed as unmerged conflicts and later resolved; broad branch diff files appear in `artifacts.changedFiles` instead.
- Rebase/update work happened only in the temp clone.
- Second-reviewer overlay ran before local rebase/conflict-resolution work.
- Conflict resolution preserves both PR intent and already-merged base behavior, or records source-grounded reason for choosing one side.
- Verification covers touched conflict surfaces, or records the exact blocker.
- If verification records `scripts/check_temp_diff.py`, the evidence uses the supported CLI contract with `--repo` and optional `--out`; unsupported base flags such as `--base` are absent because the temp clone supplies diff context.
- Commit is skipped when unresolved blockers remain unless the user explicitly approved partial work.
- Commit uses `commit_temp_changes.py` with a rebase-artifact allowlist and Step 02 setup-baseline evidence. Explicit `--allow-path` entries are valid only for paths recorded as semantic rebase findings in the change budget. Setup-induced paths are excluded unless explicitly adopted with `--allow-setup-induced`.
- No GitHub push, post, approval, request-changes, merge, or thread mutation occurred.
- Unchosen branch files were not used.

## Pass Criteria
Pass if local conflict resolution is source-grounded, budget-scoped, verified or exactly blocked, and side-effect-free except for allowed temp-clone commits. Semantic rebase fixes pass only when their source-truth proof and allowlist expansion are recorded before commit.

Fail if conflict evidence is missing, the canonical script artifact is missing/malformed, change-budget evidence is missing, execute phase silently rebased against a base SHA different from the prior plan artifact, rebase/resolution happened outside the temp clone, second-reviewer evidence is absent for local rebase/conflict-resolution work, pre-edit/current-gate second-reviewer baseline evidence is lost or conflated during refresh, verification is absent without blocker detail, unresolved conflicts remain, docs-only PR body source truth still has non-doc changed files without `docs_only_source_truth_mismatch`, or GitHub state was mutated.

## Return Shape

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `rebase_resolve_gate`: ready-for-iterative-review, conflicted, blocked, or needs-user-approval
