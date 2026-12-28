# Validate Step 01: Resolve PR State

## Scope

Validate only `steps/01-resolve-pr-state.md` and the Step 01 artifacts.

Do not read future step files, branch-local step files, or future validation files.

## Packet

Give a validator only:

- `steps/01-resolve-pr-state.md`
- this validation file
- PR input
- command outputs from Step 01
- PR body and `prBodyEvidence`
- `changedFilesApi` evidence from the paginated PR files API
- invocation root and docs source evidence
- PR size, health, fork/permission, author/self-owned, and sensitive-surface evidence
- plan-scope evidence from changed paths
- deduped material-comment summary, including top-level review bodies
- review approval freshness and check-rollup evidence
- authenticated user login and own actionable-comment/later-commit evidence, if any
- route and downstream dispatch decision
- route plan with initial dispatch, legacy dispatch, boolean intent flags, structured side-effect authorization, continuations, route-specific head policy, and comment signals

## Checks

- PR input resolves to an owner, repo, and number.
- Owner/repo inference uses PR input, `gh repo view`, or git remote evidence.
- Invocation root is recorded.
- Invocation docs sources are recorded as discovered paths or `none`; target clone docs must be discovered by Step 02 before review/fix work uses repository instructions.
- `scripts/resolve_pr_state.py` produced `pr-state.json`, or failed with exact errors.
- The artifact shows `gh pr view` requested `body`, and records `prBody` plus `prBodyEvidence`.
- `routePlan` is present, backward-compatible with `downstreamDispatch`, and records boolean `intentFlags`, structured `sideEffectAuthorization`, derived `sideEffectRequests`, route-specific `headPolicy`, and any planned continuation such as comment triage followed by super-review.
- The artifact shows `gh pr view`, diff retrieval, review/comment/thread API calls, commit retrieval, checks, and mergeability retrieval were run or blocked with exact errors.
- The artifact records complete paginated PR files API rows in `changedFilesApi` on normal successful routes, including filenames and GitHub file metadata such as status/additions/deletions/changes when GitHub provides them.
- `changedFilesApi` count matches `metrics.filesApiCount`, and changed-path evidence is grounded in those rows when they are present.
- The artifact includes review body source truth, including top-level review bodies that contain material findings even when they have no inline comments.
- Current-head approval freshness is computed from review commit IDs and PR head SHA; approved routes require fresh approval on the current head.
- Check rollup records pending, failing, required, and unknown-requiredness states; publish, approval, and merge side effects treat failing or pending checks as blockers until requiredness is known.
- If GitHub diff retrieval hit the 300-file `too_large` cap, the artifact records the exact diff error, already-collected PR files API metadata, `metrics.diffRetrievalBlocked`, and a route that does not require pretending a full diff was reviewed.
- Empty or suspicious retrieval got one fallback attempt.
- Closed/merged PRs route to closed.
- Draft PRs route to draft unless draft review or auto-fix was explicitly requested, or the PR is self-authored.
- Approved PRs route to approved only when no explicit follow-up review/fix/publish intent exists and the approval is current-head fresh.
- Very large PRs route to large-pr-split before normal review unless source-truth merge conflict handling must run first.
- Source-truth merge conflicts route to `needs-clone` with downstream `rebase-resolve-conflict` unless a higher-priority targeted route applies.
- Unknown mergeability routes to health-blockers only when it makes review/approval unsafe and no explicit health-fix intent exists. Failing or pending checks are recorded as health evidence and block publish/approval/merge side effects until requiredness is known.
- Intent parsing emits `sideEffectAuthorization` that respects explicit negations such as "do not push", coordinated denials such as "do not push or merge", ambiguous action wording, and distinguishes `request changes` from generic requests for review.
- Denied or ambiguous side effects are never reintroduced by branch-specific defaults; the named `conflict-auto-push` policy is the only merge-conflict auto-push opt-in besides explicit push intent.
- Comment dedupe preserves CodeRabbit, Augment, and similar automated comments as relevant unique claims while grouping REST/GraphQL copies by shared GitHub database ID, then falling back to stable behavioral claim plus path, line, side, and commit.
- Bot cleanup classification uses GitHub actor metadata and exact known bot/login markers; a human username containing "bot" does not become automated cleanup.
- Own-comment recheck detection is per actionable comment/thread, not based on the latest own comment across the whole PR.
- Own-comment recheck ledger has one row per stable actionable comment ID, even when the same review comment is returned by both REST review-comments and GraphQL review-thread APIs.
- Own-comment recheck excludes review comments whose GitHub review thread is already resolved/addressed; only unresolved own review threads can trigger `recheck-comments`.
- Status-only or resolution-confirmation comments such as "Resolved at <sha>" are excluded from the recheck cutoff unless they include a new actionable claim.
- Sensitive-surface labels are grounded in changed paths.
- Code-changing PRs with sensitive surfaces route to `super-review` by default; `specialized-review` is valid only when explicitly requested or when the validated scope is non-code and specialist-only.
- Plan-scope metadata is grounded in changed paths.
- Docs-only plan packets, including root-level plan prose such as `ROADMAP.md`, route to `plan-review` before sensitive-surface review unless a higher-priority state/comment route applies or explicit `super-review` intent exists.
- Route follows the current metadata:
  - approved PR routes to approved only when no explicit follow-up review/fix/publish intent exists and the approval is current-head fresh
  - closed or merged PR routes to closed
  - draft PR routes to draft unless explicit draft-review/auto-fix intent exists or the PR is self-authored
  - explicit rebase/update-base/conflict intent plus comment/fix/reverify work routes to needs-clone with downstream rebase-and-reverify-fixes
  - explicit rebase/update-base/conflict intent without comment/fix intent routes to needs-clone with downstream health-fix when source truth is not merge-conflicted
  - explicit rebase/update-base/conflict intent without comment/fix intent routes to needs-clone with downstream rebase-resolve-conflict when source truth is merge-conflicted
  - source-truth merge conflicts route to needs-clone with downstream rebase-resolve-conflict unless a higher-priority targeted route applies; push is present only with explicit push intent or named `conflict-auto-push`
  - unsafe non-conflict unknown mergeability routes to health-blockers unless explicit health-fix intent exists
  - explicit health-fix intent with unsafe non-conflict health blockers routes to needs-clone with downstream health-fix
  - comments-only or read-only comment triage plus explicit super-review routes to needs-clone with downstream comment-review-then-super-review
  - comments-only or read-only comment triage routes to needs-clone with downstream comment-review-only
  - explicit fix/address-comment intent plus material review/issue comments routes to needs-clone with downstream comment-fix
  - latest/bottom unresolved automated review comments route to needs-clone with downstream comment-fix unless read-only/report-only intent exists
  - any unresolved own actionable comment/thread with later commit evidence routes to needs-clone with downstream recheck-comments when explicit comment-fix intent is absent
  - very large PR routes to large-pr-split only when no targeted remediation/comment/merge-conflict route applies
  - own material comments, unresolved material review threads, or material issue comments without explicit fix intent route to needs-clone with downstream comment-review-only
  - explicit auto-fix plus unresolved material comments routes to comment-fix first, preserves `intentFlags.autoFix=true`, and records `super-review-auto-fix-after-comment-fix`
  - material comments without authenticated-user comments and without unresolved review threads fall through to review route selection
  - explicit auto-fix intent routes to needs-clone with downstream super-review-auto-fix unless report-only intent exists
  - explicit specialized-review intent with sensitive surfaces routes to needs-clone with downstream specialized-then-super-review unless narrow-only/specialist-only intent exists
  - plan packet plus explicit super-review or plan escalation intent routes to needs-clone with downstream plan-review-escalated
  - explicit super-review intent without higher-priority state/comment work routes to needs-clone with downstream super-review
  - docs-only plan packet or plan-oriented docs-only prose, including root-level plan docs, without higher-priority state/comment work routes to needs-clone with downstream plan-review
  - explicit specialized-review intent plus narrow-only/specialist-only intent plus sensitive surfaces routes to needs-clone with downstream specialized-review
  - explicit publish/push/post/merge readiness intent routes to needs-clone with downstream publish only when no higher-priority work applies
  - code, schema, config, dependency, CI, release, generated, or app behavior changes without higher-priority work route to needs-clone with downstream super-review
  - no reviews routes to needs-clone with downstream never-reviewed
  - reviewed with no comments routes to needs-clone with downstream super-review unless comments-only was requested
- Explicit comment-fix intent is considered before own-comment recheck so a fix request does not stop at recheck-only.
- Later-commit evidence uses PR commit data and each included own-comment timestamp or review-comment commit id.
- Dismissed/stale reviews are handled as reviewed but not automatically actionable; dismissed review bodies do not create material fix claims.
- No clone, edit, test, commit, push, or future-step work occurred.
- No branch-local instructions were loaded or executed.

## Pass Criteria

Pass if PR state is grounded in current `gh` outputs and the route/downstream dispatch is defensible.

Fail if route is inferred without source-truth metadata, skips required comment/review retrieval, mutates the current checkout, or opens branch-local files before routing.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `route`: validated route or corrected route
- `downstream_dispatch`: validated downstream dispatch, corrected downstream dispatch, or none
