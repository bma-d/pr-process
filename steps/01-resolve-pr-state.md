# Step 01: Resolve PR State

## Purpose
Resolve the PR identity, collect GitHub source-truth metadata, apply early PR-state gates, and choose the initial route.

## Current Context
- Available: user PR reference, invocation checkout path, `gh`, git remote metadata.
- Out of bounds: cloning, dependency setup, branch internals, code review, code edits, commits, pushes, and future step files.
- Current checkout is read-only for PR work.

## Preconditions
- A PR number, URL, or `owner/repo#number` was provided.
- If owner/repo is missing, infer it from the current checkout with `gh repo view --json nameWithOwner` or git remote parsing; ask one short question only if inference is impossible.

## Actions
1. Run `scripts/resolve_pr_state.py` from the invocation checkout:

```bash
python3 "<SKILL_ROOT>/scripts/resolve_pr_state.py" --pr "<PR_REF>" --invoke-root "<INVOCATION_CHECKOUT>" --intent "<route-intent>" --out-dir "$HOME/.local/cache/pr-process/<artifact-dir>"
```

2. Read the emitted `pr-state.json`. Required top-level fields:
   - `ok`, `ownerRepo`, `number`, `authenticatedUser`, `invokeRoot`, `docsSources`.
   - `route`, `downstreamDispatch`, `routeReason`, `routePlan`.
   - `view`, `prBody`, `prBodyEvidence`, `changedFilesApi`, `changedPaths`, `metrics`, `materialComments`, `ownRecheckLedger`.
   - `commands` with exact command output and failures.
3. The script owns deterministic collection and first-pass classification:
   - parse `OWNER`, `REPO`, `NUM`.
   - infer owner/repo from PR input, `gh repo view`, or git remote.
   - collect PR metadata, PR body, paginated PR files API metadata, file list, full diff, top-level review bodies, review comments, issue comments, review threads, commits, checks, approval freshness, and mergeability.
   - resolve invocation root and invocation docs sources; target-clone docs are re-discovered after checkout in Step 02.
   - write the full diff to `diffPath`, unless GitHub returns the documented `PullRequest.diff too_large` / 300-file cap.
   - record complete paginated PR files API rows in `changedFilesApi` on every successful route, not only when the full diff is unavailable.
   - when the diff cap is hit, use the already-collected PR files API metadata, record `metrics.diffRetrievalBlocked`, write `pr-diff-unavailable.json`, keep `diffPath: null`, and continue route selection from file-list, size, comment, health, and review metadata.
   - emit the PR body as `prBody` and compact `prBodyEvidence` so downstream branches can account for author rationale without rerunning source-truth collection.
   - compute size, health, fork/permission, author/self-owned, check status, approval freshness, sensitive-surface, material-comment, and own-recheck summaries.
   - emit `routePlan.schemaVersion`, `initialDispatch`, `legacyDownstreamDispatch`, boolean `intentFlags`, `sideEffectAuthorization`, `sideEffectRequests`, `continuations`, route-specific `headPolicy`, and `commentSignals`.
4. If the script exits non-zero, emits invalid JSON, or returns suspiciously narrow data, do not assume the PR is broken. Read the script, inspect `commands`, repair/adapt the script or run a narrower replacement, then rerun. If blocked by auth/access, report the exact command/error. In the report, include a short "script issue" note and proposed fix when the script contract was wrong.
5. Confirm or adjust the route from script evidence and explicit user intent. The route thresholds remain:
   - `changedFiles >= 150`
   - `additions + deletions >= 8000`
   - full diff output is at least 20000 lines
   - generated/vendor/bulk-file evidence means normal review would be dominated by volume rather than behavior
6. Confirm plan-only docs scope before selecting normal review:
   - `docs/plans/**` plan packets route to `plan-review` unless a higher-priority state/comment route applies or the user explicitly requests `super-review`.
   - Other docs-only prose paths, including root-level docs, route to `plan-review` only when path names indicate a plan, rollout, roadmap, migration, strategy, or handoff.
   - Record `metrics.planScope` with docs-only status, packet status, reason, and representative paths.
7. Confirm sensitive surfaces from changed paths before selecting normal review:
   - auth, session, permission, token, secret, crypto, webhook, payment, migration, database schema, deployment, infrastructure, CI, or production config paths.
   - record only the matched surface labels and representative paths.
   - route plan-only PRs to `plan-review` before normal code review; plan text may mention deployment, schema, or crypto without changing code.
   - do not route code-changing PRs to `specialized-review` by default. Sensitive code surfaces must be carried into `super-review` coverage unless the user explicitly requests a narrower specialist-only review.
8. Confirm material-comment dedupe before route selection:
   - Treat CodeRabbit, Augment, and similar automated comments as potentially relevant.
   - Group REST review-comment and GraphQL review-thread copies by shared GitHub database ID before claim-key fallback.
   - Treat top-level review bodies as `review-body` material when they contain actionable feedback, including body-only `CHANGES_REQUESTED`.
   - Group duplicate claims only when normalized claim, path, line/side, and commit context match.
   - Actor metadata controls automated cleanup eligibility; unknown actor type is not auto-resolvable.
   - If a comment-classification skill is available, let it label comments and group duplicates. Its labels may only add comments to the material ledger; they never drop one the rules above admit. Without it, apply the rules above and group duplicates by reading the comments.
9. Confirm the per-comment own-review recheck ledger before route selection:
   - Include only unresolved material actionable comments by the authenticated user.
   - Exclude any review comment/thread whose resolvable GitHub review thread is already resolved/addressed.
   - Exclude status-only or resolution-confirmation comments such as "resolved", "fixed in", "addressed in", "done", or "Resolved at <sha>" unless they contain a new actionable claim.
   - For each included comment or review thread, compare that comment's timestamp and review-comment commit id to the PR commit list.
   - Mark `needs_recheck` when any later PR commit exists after that specific comment, or when current PR head SHA differs from that comment's review-comment commit id.
   - Do not use the latest own comment across the whole PR as the cutoff; later resolution/status comments must not suppress rechecking older actionable comments.
10. Classify using current PR data and explicit user intent:

| Condition | Dispatch |
|---|---|
| `state != OPEN` | `closed` |
| `isDraft == true`, the PR is not self-authored, and user did not explicitly request draft review or auto-fix | `draft` |
| `reviewDecision == APPROVED`, approval freshness targets the current head, and no explicit follow-up review/fix/publish intent exists | `approved` |
| user explicitly requested rebase/update-base/conflict work plus comment verification/fixing or auto-fix/reverify work | `needs-clone` with downstream `rebase-and-reverify-fixes` |
| user explicitly requested rebase/update-base/conflict work without comment/fix intent, and source truth is not merge-conflicted | `needs-clone` with downstream `health-fix` |
| user explicitly requested rebase/update-base/conflict work without comment/fix intent, and source truth is merge-conflicted | `needs-clone` with downstream `rebase-resolve-conflict` |
| failed required/unknown checks or unknown mergeability after retry make approval/review unsafe, and user explicitly requested fixing health blockers, failing checks, or merge-readiness work | `needs-clone` with downstream `health-fix` |
| user requested read-only comment triage and broad `super-review` | `needs-clone` with downstream `comment-review-then-super-review` |
| user requested read-only comment triage, comments-only processing, or review-thread resolution | `needs-clone` with downstream `comment-review-only` |
| user explicitly requested fixing or addressing material review/issue comments, and material review/issue comments exist | `needs-clone` with downstream `comment-fix` |
| latest/bottom unresolved automated review comments exist, and the request is not read-only/report-only | `needs-clone` with downstream `comment-fix` |
| any unresolved own actionable comment/thread is marked `needs_recheck` and no explicit comment-fix intent applies | `needs-clone` with downstream `recheck-comments` |
| source-truth merge conflict (`mergeable=CONFLICTING` or `mergeStateStatus=DIRTY`) requires local resolution before review | `needs-clone` with downstream `rebase-resolve-conflict`; push only with explicit push intent or named `conflict-auto-push` policy |
| very large PR, and no targeted remediation/comment/merge-conflict route applies | `large-pr-split` |
| failed checks or unknown mergeability after retry make approval/review unsafe | `health-blockers` |
| own material comments or unresolved material review threads/issues exist and no higher-priority route applies | `needs-clone` with downstream `comment-review-only` |
| explicit auto-fix plus unresolved material comments | `needs-clone` with downstream `comment-fix`, retaining `autoFix=true` and continuation `super-review-auto-fix-after-comment-fix` |
| material comments exist but none are by the authenticated user and all resolvable review threads are resolved | continue to review route selection |
| user explicitly requested auto-fix and no higher-priority route applies | `needs-clone` with downstream `super-review-auto-fix` |
| user explicitly requested `specialized-review`, sensitive surfaces are present, and did not say narrow-only/specialist-only | `needs-clone` with downstream `specialized-then-super-review` |
| docs-only plan packet or plan-oriented docs-only prose with explicit `super-review` or plan escalation intent, and no higher-priority route applies | `needs-clone` with downstream `plan-review-escalated` |
| user explicitly requested `super-review` and no higher-priority state/comment route applies | `needs-clone` with downstream `super-review` |
| docs-only plan packet or plan-oriented docs-only prose, and no higher-priority route applies | `needs-clone` with downstream `plan-review` |
| user explicitly requested `specialized-review` with narrow-only/specialist-only intent, and sensitive surfaces are present, and no higher-priority route applies | `needs-clone` with downstream `specialized-review` |
| user explicitly requested publish/push/post/merge readiness work, and no higher-priority work applies | `needs-clone` with downstream `publish` |
| code, schema, config, dependency, CI, release, generated, or app behavior paths changed, and no higher-priority route applies | `needs-clone` with downstream `super-review` |
| `reviews` empty | `needs-clone` with downstream `never-reviewed` |
| `reviews` non-empty, comments empty, not approved | `needs-clone` with downstream `super-review` unless user requested comments-only |

11. Treat dismissed reviews as "reviewed", but do not treat dismissed/stale comments as actionable without current-head verification.
12. Include issue comments in the ledger only when they reference code, behavior, tests, docs, or acceptance criteria.
13. Detect `recheck-comments` before generic comment triage, but not before explicit comment-fix intent:
   - authenticated user login is known
   - at least one unresolved material actionable PR review comment, review thread, or qualifying issue comment by that user exists
   - at least one included comment/thread has a later PR commit after its own timestamp, or PR head SHA differs from that comment's review-comment commit id
   - status-only or resolution-confirmation comments do not reset the later-commit comparison for older actionable comments

## Exit Criteria
- PR identity resolved.
- PR metadata, complete paginated PR files API metadata, file list, review bodies, review comments, issue comments, commits, checks, approval freshness, and mergeability collected or blocked with exact command/error.
- PR body collected by default and recorded in `prBody` with `prBodyEvidence`.
- Full diff collected, or GitHub diff cap recorded with PR files API fallback evidence.
- `changedFilesApi` contains the paginated `pulls/{num}/files` rows for the PR; downstream consumers must not rerun GitHub file-list discovery just to reconstruct the manifest.
- Invocation root resolved.
- Docs sources resolved to one or more paths, or `none`.
- Route is `approved`, `closed`, `draft`, `large-pr-split`, `health-blockers`, `needs-clone`, or `blocked`.
- If route is `needs-clone`, downstream dispatch is `health-fix`, `rebase-and-reverify-fixes`, `rebase-resolve-conflict`, `recheck-comments`, `comment-review-only`, `comment-review-then-super-review`, `never-reviewed`, `comment-fix`, `plan-review`, `plan-review-escalated`, `specialized-review`, `specialized-then-super-review`, `super-review`, `super-review-auto-fix`, or `publish`.
- If `approved`, route to the approved branch without creating a temp clone.
- If `closed`, `draft`, `large-pr-split`, or `health-blockers`, route to that branch without creating a temp clone.

## Allowed Outputs
- PR identity.
- PR metadata summary.
- PR body evidence and author rationale when it materially affects routing or reporting.
- Changed-file API metadata when downstream routing, review snapshots, or manifest hashing need exact PR file rows.
- Authenticated user login.
- Invocation root and docs sources.
- Route and downstream dispatch decision.
- Route plan with initial dispatch, legacy dispatch, intent flags, side-effect authorization, side-effect requests, continuations, and comment signals.
- Side-effect authorization with explicit negations and coordinated denials respected; `request changes` is distinct from generic "request a review"; ambiguous side-effect intent is blocked.
- PR size, health, fork/permission, author/self-owned, and sensitive-surface summary.
- Plan-scope summary when changed paths are docs/prose.
- Deduped material-comment summary.
- Own actionable-comment recheck ledger and per-comment later-commit evidence, if applicable.
- Retrieval commands and exact failures, if any.

## Handoff
- Validate this step via [validations/01-resolve-pr-state.md](../validations/01-resolve-pr-state.md) before acting on the route. This validation path is relative to the skill root, not `steps/validations/`.
- If validation fails, fix the Step 01 artifact or record the validation finding, then read [04-self-heal-proposal.md](04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- If route is `approved`, read [approved/01-report-approved.md](approved/01-report-approved.md).
- If route is `closed`, read [closed/01-report-closed.md](closed/01-report-closed.md).
- If route is `draft`, read [draft/01-report-draft.md](draft/01-report-draft.md).
- If route is `large-pr-split`, read [steps/large-pr/01-plan-split.md](./large-pr/01-plan-split.md) relative to this Step 01 file.
- If route is `health-blockers`, read [health-blockers/01-report-health-blockers.md](health-blockers/01-report-health-blockers.md).
- If route is `blocked`, read [04-self-heal-proposal.md](04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- Otherwise read [02-create-temp-clone.md](02-create-temp-clone.md).
