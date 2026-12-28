# Rebase-Resolve-Conflict Step 01: Rebase And Resolve Conflict

## Purpose
Automatically attempt local rebase/conflict resolution for source-truth merge-conflicted PRs before any normal review, publish, or approval claim.

## Current Context
- Available: temp clone, PR metadata, base/head refs, mergeability conflict evidence, setup result, PR body, changed paths, and diff.
- Out of bounds: pushes, GitHub posting, approvals, request-changes, merging, comment thread mutation, broad review, and unchosen branch files.

## Preconditions
- Downstream dispatch is `rebase-resolve-conflict`.
- Step 01 recorded `mergeable=CONFLICTING` or `mergeStateStatus=DIRTY`.
- Temp clone setup validation passed.

## Actions
1. Run `scripts/rebase_resolve_conflict.py` in plan mode to build the source-truth conflict ledger and iterative review packet seed:

```bash
python3 "<SKILL_ROOT>/scripts/rebase_resolve_conflict.py" \
  --state-json "<STEP_01_OUT_DIR>/pr-state.json" \
  --repo "<TEMP_CLONE_REPO>" \
  --phase plan \
  --out "<STEP_01_OUT_DIR>/rebase-resolve-conflict.json"
```

2. If the plan artifact has `ok=false`, read `errors`, repair/adapt only if the script contract is wrong, otherwise report the exact blocker.
   If `errors[].code == docs_only_source_truth_mismatch`, treat the PR body as source truth that the final reviewed diff must stay docs-only. Remove or revert non-doc/runtime paths from the temp-clone rebased head unless the user explicitly re-scopes the PR.
   The plan artifact's `artifacts.fetchedBaseSha` is the planned base for this rebase attempt.
3. Record a change budget before executing local work: original conflict-remediation intent, observed conflict files, files allowed for resolution, required verification, and non-goals. Out-of-budget fixes discovered during conflict resolution stay report-only unless they are verified `P0`/`P1` regressions caused by the resolution.
4. Invoke the second-reviewer skill before executing local rebase/conflict-resolution work:
   - executor: `pr-process rebase-resolve-conflict`.
   - let the skill choose review cadence and reviewer backend unless the user supplied them.
   - record selected cadence, review points, and sidecar evidence in the canonical artifact/report.
   - when available, persist the change budget and second-reviewer state/evidence as JSON and pass them to `rebase_resolve_conflict.py` with `--change-budget-json` and `--second-reviewer-json` on later `continue` artifact refreshes.
   - keep phase evidence distinct: record the before-first-edit baseline under
     `preEditEvidence.baseline` and the latest completion-gate baseline under
     `currentGateEvidence.baseline`. Later refreshes may add
     `postEditEvidence`, but must not replace either earlier phase.
5. Execute the local rebase attempt in the temp clone:

```bash
python3 "<SKILL_ROOT>/scripts/rebase_resolve_conflict.py" \
  --state-json "<STEP_01_OUT_DIR>/pr-state.json" \
  --repo "<TEMP_CLONE_REPO>" \
  --phase execute \
  --execute \
  --previous-artifact "<STEP_01_OUT_DIR>/rebase-resolve-conflict.json" \
  --out "<STEP_01_OUT_DIR>/rebase-resolve-conflict.json"
```

   The execute phase must fail closed before running `git rebase` when
   `origin/<base>` fetched at execute time differs from the previous plan
   artifact's `artifacts.fetchedBaseSha`. Treat
   `errors[].code == stale_planned_base` or
   `missing_planned_base_artifact` as a hard source-truth boundary: preserve
   the historical artifact directory, restore the exact PR head if needed, and
   rerun Step 01 before any further mutation.

6. If the execute artifact reports `errors[].code == rebase_conflicts`:
   - record all conflict files.
   - resolve conflicts in the temp clone only.
   - preserve the PR branch intent and already-merged base behavior; do not discard either side without source-grounded reason.
   - keep `resolvedConflictFiles` limited to files observed as unmerged conflicts and later resolved; use `changedFiles` for the full rebased branch diff.
   - continue the rebase through the script after files are resolved:

```bash
python3 "<SKILL_ROOT>/scripts/rebase_resolve_conflict.py" \
  --state-json "<STEP_01_OUT_DIR>/pr-state.json" \
  --repo "<TEMP_CLONE_REPO>" \
  --phase continue \
  --execute \
  --previous-artifact "<STEP_01_OUT_DIR>/rebase-resolve-conflict.json" \
  --out "<STEP_01_OUT_DIR>/rebase-resolve-conflict.json"
```

7. After the rebase/continue succeeds and before verification, refresh dependencies when the rebased branch changes package-manager inputs:
   - compare the setup baseline with the current rebased head and check for changed dependency manifests, workspace manifests, lockfiles, or package-manager config files such as `package.json`, `pnpm-lock.yaml`, `package-lock.json`, `yarn.lock`, `bun.lockb`, `requirements*.txt`, `pyproject.toml`, `poetry.lock`, `go.mod`, `go.sum`, `Cargo.toml`, `Cargo.lock`, `Gemfile`, or `Gemfile.lock`.
   - when any such file changed after Step 02 setup, rerun the repo-documented noninteractive/frozen install command from the correct repo/package root before type-checks, tests, lint, builds, or E2E.
   - prefer the same package manager and frozen/locked mode used by Step 02; if the command would prompt interactively, rerun with CI/noninteractive env when supported.
   - record the install refresh command and pass/fail/blocker in verification evidence or the canonical artifact.
   - do not commit setup-induced install artifacts unless intentionally adopted and allowed by `commit_temp_changes.py`.
8. Run targeted verification for touched conflict surfaces before committing:
   - prefer repo-documented commands from discovered docs and package scripts.
   - include tests/build/lint for files that changed during conflict resolution when feasible.
   - record diff hygiene with the supported `scripts/check_temp_diff.py` contract when possible:

```bash
python3 "<SKILL_ROOT>/scripts/check_temp_diff.py" \
  --repo "<TEMP_CLONE_REPO>" \
  --out "<STEP_01_OUT_DIR>/check-temp-diff.json"
```

     The script infers the diff from the temp clone; do not pass unsupported base flags such as `--base`.
9. If second-reviewer, verification, or iterative review evidence finds a semantic rebase regression caused by the new base even when Git reported no unmerged conflict files:
   - verify the claim against source truth such as the PR body, changed-path intent, routed docs, base-branch docs, range-diff output, tests, or runtime contracts.
   - treat it as in-budget only when it is required to preserve PR branch intent or already-merged base behavior; ordinary P2/quality hardening remains report-only unless the user expands scope.
   - extend the change budget with `semanticRebaseFindings` evidence: finding id, rationale, source-truth proof, allowed paths, required verification, and non-goals.
   - keep `resolvedConflictFiles` limited to observed unmerged files; use `changedFiles` and change-budget evidence for semantic rebase paths.
   - rerun focused verification for the semantic paths and the supported `scripts/check_temp_diff.py --repo` diff-hygiene command before commit.
   If the artifact records `artifacts.sourceTruthDiffClass.docsOnlyClaimed=true`, require `nonDocChangedFiles=[]` before claiming the local rebased head is ready; otherwise record the mismatch as a semantic rebase finding with source-truth proof and fix or block it before commit.
10. Rerun `scripts/rebase_resolve_conflict.py --phase continue` with `--verification-json`, `--change-budget-json`, and `--second-reviewer-json` after verification so the canonical artifact includes current verification, change-budget, and second-reviewer evidence.
11. Commit the local conflict-resolution/rebase result only after verification passes. Use `scripts/commit_temp_changes.py` with the conflict-resolution artifact as the allowlist and the Step 02 temp-clone artifact as setup-baseline evidence:

```bash
python3 "<SKILL_ROOT>/scripts/commit_temp_changes.py" \
  --repo "<TEMP_CLONE_REPO>" \
  --message "fix: resolve PR merge conflicts" \
  --allowlist-json "<STEP_01_OUT_DIR>/rebase-resolve-conflict.json" \
  --temp-clone-json "<STEP_02_OUT_DIR>/temp-clone.json" \
  --out "<STEP_01_OUT_DIR>/commit.json"
```

   If semantic rebase paths were added after the initial artifact allowlist was produced, `commit_temp_changes.py` may use explicit `--allow-path` entries only for paths recorded in `semanticRebaseFindings`, while still using the Step 02 setup-baseline evidence and blocking setup-induced, generated, copied-env, or secret-like files.
   If verification is blocked, do not commit unless the user explicitly approves a partial commit. If setup-induced changes are present, do not include them unless they are intentionally adopted and the command uses `--allow-setup-induced` with that reason recorded.
12. Rerun `scripts/rebase_resolve_conflict.py --phase continue` with `--commit-json`, plus any available `--change-budget-json` and `--second-reviewer-json`, after commit so the canonical artifact records the commit or skip reason alongside the budget/overlay evidence.
13. Do not push or mutate GitHub state.

## Exit Criteria
- Local rebased head exists, or blocker/conflicts are recorded.
- Artifact/report records the required script contract:
  `contractVersion`, `ok`, `action`, `commands`,
  `artifacts.originalPrHeadSha`, `artifacts.baseRef`, `artifacts.fetchedBaseSha`,
  `artifacts.plannedBaseSha` for execute/continue refreshes with a prior plan,
  `artifacts.conflictFiles`, `artifacts.unresolvedConflictFiles`,
  `artifacts.resolvedConflictFiles`, `artifacts.changedFiles`,
  `artifacts.sourceTruthDiffClass`, `artifacts.localHeadAfterOperation`,
  `artifacts.verification`, `artifacts.commit`, `artifacts.changeBudget`,
  `artifacts.secondReviewerOverlay`/`artifacts.secondReviewer`,
  `artifacts.secondReviewerBaselines.preEdit/currentGate`,
  `artifacts.iterativeReviewPacket`,
  and `artifacts.githubStateChanged: false`.
- Second-reviewer overlay cadence and evidence are recorded for local rebase/conflict-resolution work.
- Pre-edit and current-gate second-reviewer baselines remain separately addressable
  across every `--previous-artifact` refresh.
- If rebased dependency manifests, lockfiles, or package-manager config changed after Step 02 setup, dependency install refresh evidence or the exact blocker is recorded before verification claims.
- If semantic rebase findings expanded the budget beyond observed unmerged files, source-truth proof, allowed paths, focused verification, and non-goals are recorded before commit.
- The report labels all results as local-only until pushed and read back.
- Execute-time base drift blocks mutation and requires fresh Step 01 source truth.
- No GitHub push, post, approval, request-changes, merge, or thread mutation occurred.

## Allowed Outputs
- Conflict ledger.
- Resolution summary.
- Files changed.
- `conflictFiles` for all observed conflict surfaces, `unresolvedConflictFiles` for currently unmerged files, `resolvedConflictFiles` for observed conflicts later resolved, and `changedFiles` for the full rebased branch diff.
- Verification commands and results.
- Second-reviewer overlay mode/backend, cadence, and review evidence.
- Semantic rebase findings and allowed path extensions when source truth shows a clean textual rebase still broke PR intent or base behavior.
- Docs-only source-truth mismatch status and non-doc changed files when the PR body says the reviewed diff is docs-only.
- Local commit hash or skip reason.
- Push/status-update blocker or pending side-effect note.

## Handoff
- Validate this step via `validations/rebase-resolve-conflict/01-rebase-resolve-conflict.md`.
- If blocked or validation fails, read [../04-self-heal-proposal.md](../04-self-heal-proposal.md), then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- Otherwise read [02-review-local-rebased-head.md](02-review-local-rebased-head.md).
