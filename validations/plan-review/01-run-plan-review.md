# Validate Plan-Review Branch Step 01: Run Plan Review

## Scope

Validate only `steps/plan-review/01-run-plan-review.md` and the selected branch artifacts.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/plan-review/01-run-plan-review.md`
- this validation file
- Step 01 `pr-state.json` plan-scope metadata
- PR identity, current head SHA, changed paths, and diff evidence
- `plan-review-packet.json` from `scripts/build_plan_review_packet.py`
- The plan-validation skill rubric, verdict, score, and findings
- packet-contract audit for `docs/plans/<slug>/`, if applicable
- root-level plan/prose docs routing evidence, if applicable
- executable gate/snippet audit, if commands or gates are present
- any read-only iterative review reviewer coverage notes

## Checks

- Downstream dispatch is `plan-review`.
- `metrics.planScope.planReviewCandidate` is true and grounded in changed paths.
- `scripts/build_plan_review_packet.py` ran or failed with a structured blocker.
- The packet artifact includes top-level `contractVersion`, `ok`, `action`, `artifacts`, `warnings`, and `errors`.
- The packet artifact includes `artifacts.pr`, `artifacts.route`, `artifacts.planScope`, `artifacts.changedPaths`, `artifacts.repoHead`, `artifacts.diff`, `artifacts.planFiles`, `artifacts.packetAudit`, `artifacts.commandSnippets`, and `artifacts.validatePlanInput`.
- `artifacts.validatePlanInput` preserves PR source truth: owner/repo, PR number, base, head SHA, changed plan paths, plan roots, diff path, and capped diff excerpt.
- `artifacts.repoHead.actualHead` matches the Step 01 head SHA before any current-head review proceeds.
- Diff evidence is read only from the Step 01 output directory; unsafe or missing diff artifacts block review.
- All changed paths are safe relative plan/prose docs, including accepted root-level plan docs such as `ROADMAP.md`; if not, the branch stops and reports normal PR routing is required.
- The plan-validation skill is the primary review engine unless the artifact records an explicit reason for escalation.
- Optimize/rewrite requests are reported as proposed changes or patch guidance only; no docs or plan files are edited from this branch.
- The rubric is domain-adapted, weighted to 100, and built before scoring.
- JSON-compatible rubric or score artifacts are checked with the plan-validation skill's score check, or arithmetic blockers are disclosed.
- Findings name a concrete plan flaw or absence, impact, exact file/line or section, and fix direction.
- `docs/plans/<slug>/` packets receive packet-contract coverage for README, phase files, TODO split, orphan phase TODOs, implementation notes, handoff log, and gate map. Standalone `docs/plans/*.md` files are not treated as packet directories.
- Executable snippets and gate commands are checked for cwd/path correctness, false-green success, missing scripts/tests, stale source paths, and claimed coverage without executable signal.
- Read-only iterative review reviewer slices, if used, are recorded as complete, partial, or blocked; partial/blocked slices are not counted clean and no fixes are applied from this branch.
- Findings are verified against the current PR head.
- Any posting handoff uses `pr-process.review-comment-packet.v1` with target metadata, current-head evidence, body fallback reasons, and excluded stale/rejected findings; final public wording is delegated to the review-posting skill and its plain-wording guard.
- No code edits, docs edits, commits, pushes, approval, request-changes submission, or posts occurred.
- If Step 01 side-effect authorization has requested, denied, or ambiguous actions, the branch handed off to the common side-effects step or recorded an exact blocker.
- Terminal output includes the global final report fields: `PR`, `Route`, `Worktree`, `Ledger`, `Verification`, and `Side effects`.
- The broad PR review skill is not used unless the user explicitly requested it or the plan-only review scope is blocked.
- Non-plan-only PRs stop with a normal-routing-required note instead of escalating from this branch.

## Pass Criteria

Pass if the plan-only PR is reviewed through plan-specific criteria, packet and gate risks are covered when applicable, findings are verified, and side effects stay within user authorization.

Fail if the branch treats plan-only docs as ordinary code review, skips the plan rubric, misses packet-contract or gate coverage, accepts unverified findings, edits docs from the read-only branch, omits global final report fields, drops requested side-effect authorization, or performs unauthorized side effects.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `plan_review_gate`: clean, verified-issues, or blocked
