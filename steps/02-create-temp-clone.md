# Step 02: Create Temp Clone

## Purpose
Create an isolated clone of the PR branch and prepare it with target-repo-scoped env files and dependencies.

## Current Context
- Available: Step 01 PR identity, downstream dispatch decision, PR metadata, invocation root, invocation docs sources, size/health/sensitive-surface summary.
- Out of bounds: branch internals, comment verification, review loops, code edits, commits, pushes, and future step files.
- Current checkout remains read-only for PR work.

## Preconditions
- Step 01 route is `needs-clone`.
- `OWNER`, `REPO`, `NUM`, and downstream dispatch are known.
- Downstream dispatch is `health-fix`, `rebase-and-reverify-fixes`, `rebase-resolve-conflict`, `recheck-comments`, `comment-review-only`, `comment-review-then-super-review`, `never-reviewed`, `comment-fix`, `plan-review`, `plan-review-escalated`, `specialized-review`, `specialized-then-super-review`, `super-review`, `super-review-auto-fix`, or `publish`.

## Actions
1. Run `scripts/create_temp_clone.py` with the Step 01 artifact:

```bash
python3 "<SKILL_ROOT>/scripts/create_temp_clone.py" --state-json "<STEP_01_OUT_DIR>/pr-state.json"
```

2. Read `<STEP_01_OUT_DIR>/temp-clone.json`. The script also writes the canonical copy in the unique temp root; the Step 01 output directory mirror is the downstream handoff path. Required top-level fields:
   - `ok`, `root`, `clone`, `artifactPath`, `artifactMirrorPath`, `envCopyCount`, `envCopiedFiles`, `envCopiedListPath`, `envCopiedList`, `envSkipped`, `trustedPrCheckout`, `trustedPrCheckoutPolicy`, `install`.
   - `headLineage.schemaVersion`, `originalHeadSha`, `checkedOutHeadSha`, and `currentRemoteHeadSha`.
   - `prHeadRemote.remote`, `ownerRepo`, `branch`, `url`, `isCrossRepository`, and `maintainerCanModify`.
   - `setupBaseline.statusAfterCheckout`, `statusAfterEnvCopy`, `statusAfterInstall`, `setupInducedChanges`, and `warnings` (known-benign setup warnings, e.g. git submodule-mapping notices; treat as non-blocking in gate validation, not as head-lineage or state-manifest blockers).
   - `layout.cloneRoot`, `layout.targetRepoRoot`, `layout.realEditRoot`, `layout.installRoot`, `layout.singleNestedPackageRoot`, `layout.nestedGitTargetRepo`, `layout.envTargetMappings`, `layout.targetDocsSources`, and `layout.skippedAmbiguousPackageRoots`.
   - `invokingCheckoutBefore`, `invokingCheckoutAfter`.
   - `commands` with clone, checkout, fallback, env-copy, install, and status evidence.
3. The script owns deterministic setup:
   - create the unique `~/.local/cache/pr-process/` temp directory.
   - mirror `temp-clone.json` into the Step 01 artifact directory beside `pr-state.json`.
   - clone `OWNER/REPO`, fetch `pull/NUM/head`, checkout `pr-NUM`.
   - retry checkout from the Step 01 head repo/ref when needed.
   - verify the checked-out head and current remote PR head still match the Step 01 `headRefOid`; if not, block and rerun Step 01.
   - for fork PRs, add and record an explicit non-origin `pr-head` remote for the PR head repository.
   - copy only gitignored, non-symlink `.env*` files from invocation or nested git roots whose GitHub origin matches target `OWNER/REPO`; record nonmatching and unsafe env files as skipped.
   - expose copied env targets directly in `envCopiedFiles`; keep `envCopiedListPath` and legacy `envCopiedList` as the newline-file path for audit/debugging only.
   - discover target repo docs from the temp clone, including root agent docs, `.agents`, `docs/`, and `README*`.
   - capture a clean checkout baseline before env copy/install.
   - install dependencies using the clone's detected lockfile/runtime; PR checkout code is trusted for this skill, so dependency setup may execute repository lifecycle scripts in the temp clone.
   - record setup-induced working-tree changes separately so later commits can block or explicitly adopt them.
   - record known-benign submodule-config warnings (e.g. `no submodule mapping found in .gitmodules ...`) in `setupBaseline.warnings` so they stay out of head-lineage and state-manifest blocker evidence.
   - record whether setup used the clone root, a single nested package root, or skipped install due to ambiguous package roots.
   - record env target mappings, including whether each source root matches target `OWNER/REPO`, whether env files may be copied, and why mismatches were skipped.
4. If the script fails, read the script and command log before stopping. If the failure is a deterministic script gap, patch or create a local replacement and rerun. If it is a real auth/network/install blocker, quote the exact failing command and classify the blocker. Include a short script-overview and script-fix proposal when the script had to be repaired.

## Exit Criteria
- Temp clone path exists.
- `<STEP_01_OUT_DIR>/temp-clone.json` exists and points back to the canonical temp-root artifact.
- PR branch is checked out or checkout is blocked with exact reason.
- Env copy count recorded, including `0`.
- Copied env targets recorded as typed JSON in `envCopiedFiles`, with `envCopiedListPath` pointing to the audit file.
- Skipped env files recorded, including nonmatching source repos, source symlinks, or destinations escaping the clone.
- Layout evidence records the actual edit/install root, target docs sources, and any ambiguous nested package roots.
- Head lineage proves Step 01 head, checked-out head, and current remote head match, or the branch is blocked pending source-truth refresh.
- Fork PRs have explicit head remote metadata, or exact blocker.
- Setup-induced changes are recorded separately from later fix changes.
- Trusted-checkout policy is recorded, and copied env/secret-like files are not staged for commit.
- Dependency setup result recorded.
- No current-checkout files were changed.

## Allowed Outputs
- Temp clone path.
- Checkout result.
- Env file copy count.
- Target docs source list.
- Setup command and result.
- Head-lineage and setup-baseline summaries.
- Blocker record, if any.

## Handoff
- Validate this step via `validations/02-create-temp-clone.md` before routing.
- If blocked or validation fails, read [04-self-heal-proposal.md](04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- Otherwise read [03-route-processing.md](03-route-processing.md).
