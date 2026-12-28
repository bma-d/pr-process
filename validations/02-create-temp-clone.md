# Validate Step 02: Create Temp Clone

## Scope

Validate only `steps/02-create-temp-clone.md` and the Step 02 artifacts.

Do not read future step files, branch-local files, or future validation files.

## Packet

Give a validator only:

- `steps/02-create-temp-clone.md`
- this validation file
- Step 01 `pr-state.json`
- Step 02 `<STEP_01_OUT_DIR>/temp-clone.json` and, when different, its canonical temp-root artifact path
- Step 01 `headRefOid`, head repository, head branch, and fork/permission metadata
- command outputs from clone, checkout, env-copy, install, and status
- invoking checkout before/after status evidence

## Checks

- `<STEP_01_OUT_DIR>/temp-clone.json` exists and has `contractVersion`, `ok`, `root`, `clone`, `artifactPath`, `artifactMirrorPath`, `cloneMode`, `envCopyCount`, `envCopiedFiles`, `envCopiedListPath`, `envCopiedList`, `envSkipped`, `trustedPrCheckout`, `trustedPrCheckoutPolicy`, `install`, `commands`, `invokingCheckoutBefore`, `invokingCheckoutAfter`, `headLineage`, `prHeadRemote`, and `setupBaseline`.
- `artifactPath` points at the canonical temp-root `temp-clone.json`; `artifactMirrorPath` points at `<STEP_01_OUT_DIR>/temp-clone.json` when Step 01 produced a state artifact.
- `envCopiedFiles` is a JSON array of copied target-relative env paths; its length equals `envCopyCount`, including `0`.
- `envCopiedListPath` points to the newline audit file. `envCopiedList` is legacy path-compatible evidence only and must not be treated as the typed copied-file list.
- `trustedPrCheckout` is true and the policy states that dependency setup may execute trusted PR checkout scripts but copied env, credential, key, and secret-like files cannot be committed.
- `headLineage` records the Step 01 original PR head SHA, checked-out SHA, current remote PR head SHA, and transition; checkout blocks if either checked-out head or current remote head differs from Step 01.
- Cross-repository PRs record `prHeadRemote` with non-origin remote, owner/repo, branch, URL, and maintainer permission evidence; setup blocks if that explicit remote cannot be configured.
- Same-repository PRs record `prHeadRemote.remote=origin` and target the head ref from source truth.
- `setupBaseline` records status after checkout, after env copy, and after install, plus `setupInducedChanges` and `envCopyVisibleChanges`.
- Setup-induced files remain in the artifact as blockers for later commit staging unless the later step explicitly adopts them with allowlist evidence.
- `layout` exists with `cloneRoot`, `targetRepoRoot`, `realEditRoot`, `installRoot`, `singleNestedPackageRoot`, `nestedGitTargetRepo`, `envTargetMappings`, `targetDocsSources`, and `skippedAmbiguousPackageRoots`.
- `cloneRoot` and `targetRepoRoot` point at the temp clone, not the invoking checkout.
- `realEditRoot` is recorded independently from `installRoot`; a nested install root alone does not prove edits belong there.
- `targetDocsSources` records docs discovered from the temp clone after checkout; invocation-root docs alone do not satisfy target docs discovery unless target docs are absent and the artifact says so.
- A single nested package root is recorded when it is the only detected install root.
- Multiple nested package roots block automatic install and are recorded in `skippedAmbiguousPackageRoots`.
- Env copies include only gitignored, non-symlink `.env*` files from git roots whose GitHub origin matches target `OWNER/REPO`.
- Env target mappings record nested git repos, whether they match target `OWNER/REPO`, whether env copy is allowed, and any skip reason.
- Git roots matching target `OWNER/REPO` map env files to the clone root.
- Non-matching invocation or nested git roots skip env files with exact skip evidence; they are not copied into the temp clone under root or relative prefixes.
- Unsafe symlink or clone-escaping env destinations are skipped and recorded.
- The invoking checkout status did not change.
- Dependency install failure is reported as a blocker with exact command output.
- Dependency install failure includes final setup status evidence in `commands` and `setupBaseline`.
- `rebase-resolve-conflict` and `health-fix` use a full clone; blobless partial clone is acceptable for read-only review routes.

## Pass Criteria

Pass if the temp clone is isolated, checked out the exact Step 01 head, setup evidence is complete, fork push target evidence is explicit, layout fields are explicit, env copying is safe, and the invoking checkout stayed unchanged.

Fail if the artifact hides the real edit/install root, silently chooses among ambiguous nested package roots, copies unsafe or nonmatching-repo env files, mutates the invoking checkout, checks out a stale/mismatched head, omits cross-repo PR-head remote evidence, or routes forward after clone/setup failure without an exact blocker.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `clone`: temp clone path or none
- `layout`: validated, ambiguous, or blocked
