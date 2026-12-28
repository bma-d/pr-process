# pr-process Downstream Contracts

Use this file when maintaining `pr-process` branch docs, scripts, or validations. Ordinary PR processing should rely on the selected branch step, not load this maintainer reference.

## Artifact Contracts

| Contract | Producer | Consumer | Required fields |
|---|---|---|---|
| `pr-process.side-effect-authorization.v1` | `resolve_pr_state.py` / `pr_process_routing.py` | all branches, `build_publish_readiness.py`, `build_side_effects_plan.py` | `requested`, `denied`, `ambiguous`, per-action status |
| `pr-process.head-lineage.v1` | `resolve_pr_state.py`, `create_temp_clone.py`, `push_pr_head.py` | commit, push, post, thread resolution, final report | original head, checked-out head, current remote head, local post-fix head, pushed head, read-back head |
| `pr-process.comment-ledger.v1` | `build_comment_ledger.py` | comment verification, fixes, thread resolution | stable key, source, author type, path, line, side, commit, thread IDs, status, evidence |
| `pr-process.review-comment-packet.v1` | `build_review_comment_packet.py` | the review-posting skill | target PR, reviewed head, inline/body findings, current-head evidence, excluded findings |
| `pr-process.publish-readiness.v1` | `build_publish_readiness.py` | side-effect terminal router, final report | requested/denied/ambiguous actions, CI status, mergeability, blockers, target, normalized commit SHA, PR head SHA with pushed/read-back head preferred after push |
| `pr-process.side-effects-plan.v1` | `steps/side-effects/01-consume-requested-side-effects.md` / `build_side_effects_plan.py` | final report and side-effect validation | all requested, denied, and ambiguous actions; consumer; status; blockers; evidence |
| `pr-process.auto-fix-plan.v1` | `build_auto_fix_plan.py` plus Step 02 change-budget review | auto-fix branches | fix groups, skipped findings, file allowlist inputs, change budget, report-only scope expansions |
| `pr-process.comment-ledger.v1` test allowlist | comment-fix final ledger plus `commit_temp_changes.py` | comment-fix commit gate | production paths from material comments plus explicit top-level/item `testPaths`; commit artifact preserves test paths separately |
| `pr-process.super-review-auto-fix-result.v1` | `steps/super-review-auto-fix/03-apply-fixes-and-review.md` | auto-fix validation, final report, side-effect terminal router, later review-posting or publish handoffs | `commit_gate`, planned finding dispositions, explicit `postable_findings`, pre-edit change-budget artifact path or embedded JSON pointer plus over-budget findings, second-reviewer before-first-edit proof plus mode/backend/cadence/review evidence/gate result, iterative review status, verification commands, side-effect booleans, publish readiness, changed files, head lineage |
| `pr-process.rebase-resolve-conflict.v1` | `rebase_resolve_conflict.py` | rebase-conflict branch, the iterative review skill, final report | top-level `phase`, `route`, `finalHead`, `verificationOk`, `committed`, `commit`, `commitFull`, `githubStateChanged`; nested original PR head, base/head refs, planned base from prior artifact when present, fetched base, local head, observed `conflictFiles`, current `unresolvedConflictFiles`, `resolvedConflictFiles`, `changedFiles`, `sourceTruthDiffClass`, verification, commit, `changeBudget`, merged `secondReviewerOverlay`/`secondReviewer` phase evidence, separate `secondReviewerBaselines.preEdit/currentGate/postEdit` summaries, `iterativeReviewResult`, and a iterative review packet with exact repository identity/base/head/diff fields |
| `pr-process.batch-super-review-auto-fix.v1` | `steps/batch-super-review-auto-fix/*` | batch final report, per-PR route continuations | target PRs, goal evidence, per-PR original/current/final heads, conflict status, super-review-auto-fix iterations, iterative review sufficiency, pushes/read-backs, validation, blockers |
| `pr-process.stacked-terminal-merge.v1` | `steps/stacked-terminal-merge/01-close-and-merge-stack.md` / `build_stacked_terminal_merge_ledger.py` | stacked terminal merge final report and validation | explicit close targets, merge stack order, route-implied side-effect authorization, per-PR original/rebased/pushed/read-back heads, per-PR broad PR review evidence and decision, retargets, merge commits, validation, denied actions, branch-deletion evidence, blockers, final base read-back |

## Two-axis code-review handoff

Code-review routes that invoke the broad PR review skill or the iterative review skill for a behavior-changing diff must consume a Standards/Spec review contract, owned by the iterative review skill. Standards asks whether the diff follows the repository's documented rules. Spec asks whether it does what the originating issue or spec requested. `pr-process` only routes the evidence. The handoff must prove the fixed point and a non-empty three-dot diff before reviewer work, then preserve independent Standards and Spec reports with separate reviewer IDs, counts, verdicts, and worst-per-axis summaries. Do not rerank findings across axes. When no originating spec exists, preserve retrieval attempts and the explicit `no spec available` result.

Applicability stays narrow by route:

| Route shape | Two-axis handoff |
|---|---|
| Broad code review, auto-fix review, comment-fix final review, conflict-rebase iterative review, batch sufficiency, or code-oriented stacked pre-merge review | Required before the route claims review completion or readiness. |
| Comment-only verification, `recheck-comments`, docs-only `plan-review`/`plan-review-escalated`, or explicit specialist-only review | Not required for the narrow route; preserve its existing contract. |
| Composite comment/specialist routes | Keep the comment or specialist packet separate; require the handoff when entering the broad code-review leg. |

## Downstream Skills

The broad PR review skill findings consumed by `super-review-auto-fix` must be exported as JSON before `build_auto_fix_plan.py` runs. Markdown-only review output is postable/reportable, but not auto-fixable until converted into structured findings with `id`, `status`, `severity`, `file` or `files`, `summary`, `evidence`, and verification hints.

`super-review-auto-fix` has a branch-local commit gate. When the result artifact declares `commit_gate=pr-process-step03`, `validations/super-review-auto-fix/03-apply-fixes-and-review.md` owns commit safety and should not require the broad PR review skill's commit-stage readiness/completion packets. Those heavier packets are required only when mutation is explicitly delegated to the broad PR review skill's commit stage and the result declares `commit_gate=broad-review-skill`.

Stacked terminal merge consumes the broad PR review skill as a pre-merge gate for every listed PR. The reviewed head must match that PR's merge-candidate head after any needed rebase/conflict-resolution/push/read-back/retarget. Missing review evidence, stale reviewed head, unavailable required reviewer, or unresolved material findings block that PR's merge and all higher stack PRs until the user explicitly chooses a fix/review continuation.

The iterative review skill may be used in review-only mode only when the invoking branch states that reviewers are read-only and the final executor owns all triage/fix decisions. If subagents are unavailable, preserve the same domain plan with isolated main-thread passes and record `subagents: none`.

Batch sufficiency checks are terminal gate checks for the current PR head. They decide whether the batch route can mark a PR complete or must repeat `super-review-auto-fix`; they do not replace the normal iterative review required inside fix branches before claiming fixes are ready. They may force another iteration only for in-budget findings, verified P0/P1 regressions, incomplete required slices, or malformed review output; over-budget P2/quality findings remain report-only.

The structural review skill is a structural maintainability slice. It can contribute findings, but it is not sufficient approval evidence by itself; approval planning also needs broad correctness, current-head comments, checks, and head-lineage evidence.

The review-posting skill owns public posting, approval, and request-changes submission. `pr-process` hands off only `pr-process.review-comment-packet.v1`; the review-posting skill applies the plain-wording skill before public text is posted.

The second-reviewer skill and coding-standards evidence are required for implementation/fix branches. Record mode/backend, review cadence, root-cause/surgical-change evidence, change budget, and verification or exact blocker in the branch artifact or final report. Second-reviewer, iterative review, and specialist findings do not expand implementation scope by themselves: classify each follow-up as inside the original change budget, required P0/P1 safety work, or report-only scope expansion.

For `super-review-auto-fix`, Step 03 must consume a persisted Step 02 change
budget before the first implementation edit. The budget may be embedded in
`pr-process.auto-fix-plan.v1` or referenced as a sibling artifact, but it must
not be chat-only or backfilled after edits. Step 03 validation fails closed when
`pr-process.super-review-auto-fix-result.v1` cannot identify that pre-edit
budget evidence.

For `comment-fix`, Step 04 is the local commit gate. When second-reviewer overlay was active for the fix batch, Step 04 must run the second-reviewer skill's gate check and record an allowed gate before `commit_temp_changes.py`; posthoc gate evidence can repair final reporting for future side effects, but it does not make a prior commit gate compliant.

When Step 01 receives explicit auto-fix intent plus unresolved material comments, `comment-fix` is the required first dispatch and `super-review-auto-fix-after-comment-fix` is the required continuation. The route plan must retain `intentFlags.autoFix=true`; comment triage must not silently downgrade the request to read-only review.

When that continuation runs before a push, pass
`--review-head-label post-fix-local-head` to
the broad PR review skill's artifact initializer. The resulting
artifact is `target_kind=local-overlay`, binds the exact clean temp-clone HEAD,
preserves the remote PR head separately, and uses a combined base-to-local
manifest/diff plus remote-to-local overlay digest. A GitHub-head artifact with a
chat-only `post-fix-local-head` label is stale and invalid.

The structural review skill may also identify over-engineering and recommend a smaller patch. When its maintainability findings conflict with the current implementation shape, `pr-process` should first ask whether trimming to the original incident intent is enough before adding more structure, tests, workflow wiring, or adapters.

`steps/side-effects/01-consume-requested-side-effects.md` is the common terminal side-effect branch. All branch-specific terminal steps that see requested, denied, or ambiguous side-effect authorization must either hand off there or record an exact blocker before final report.

`steps/stacked-terminal-merge/01-close-and-merge-stack.md` is a review-before-merge side-effect route for concrete stacked PR processing and explicit close/merge stack requests. Its `pr-process.stacked-terminal-merge.v1` artifact is the guarded merge artifact for that route; build it with `build_stacked_terminal_merge_ledger.py` when possible and validate it with `validate_ledger_schema.py`. The artifact consumes the route-implied rebase/conflict-resolution, push/read-back, retarget, and merge actions directly, consumes close only for explicitly named close targets, records denied actions, records current-head broad PR review evidence before each merge, records current-head read-back evidence, and separates explicit branch deletion from repository auto-delete or other external head-ref removal.
