# Plan-Review Branch Step 01: Run Plan Review

## Purpose
Run the docs-only plan PR path for PRs whose changed files are plan packets or plan-like documentation.

## Current Context
- Available: temp clone, PR metadata, changed-file list, plan-scope classification, docs sources, setup result.
- Out of bounds: comment-fix branch files, recheck-comments branch files, super-review branch files, code edits, commits, pushes, posting, approval, request changes, and unchosen branch files.

## Preconditions
- Downstream dispatch is `plan-review` or `plan-review-escalated` when invoked as that composite branch's read-only plan-review sub-contract.
- Temp clone is ready.
- Step 01 recorded `metrics.planScope.planReviewCandidate=true`.

## Actions
1. Build the deterministic plan-review packet:

```bash
python3 "<SKILL_ROOT>/scripts/build_plan_review_packet.py" --state-json "<STEP_01_OUT_DIR>/pr-state.json" --repo "<TEMP_CLONE_REPO>"
```

2. Read the emitted `plan-review-packet.json`. Required top-level fields:
   - `contractVersion`, `ok`, `action`, `artifacts`, `warnings`, `errors`.
   - `artifacts.pr`, `artifacts.route`, `artifacts.planScope`, `artifacts.changedPaths`, `artifacts.repoHead`, `artifacts.diff`.
   - `artifacts.planFiles`, `artifacts.packetAudit`, `artifacts.commandSnippets`, `artifacts.validatePlanInput`.
3. If `ok` is false, read the error and artifact. During a normal PR review run, do not repair scripts from this branch; record the exact blocker and report any skill-maintenance fix needed.
4. Use the plan-validation skill as the primary review engine in `validate` mode, using `artifacts.validatePlanInput` and `artifacts.planFiles`.
   - Treat `artifacts.validatePlanInput.diffPath` and `diffExcerpt` as PR diff evidence; use `artifacts.diff` for the full capped diff artifact.
   - Treat `artifacts.repoHead` as current-head evidence; `repo_head_mismatch` blocks this branch until Step 01 and the temp clone agree.
   - If the user asked to optimize, improve, harden, or rewrite the plan, keep this branch read-only and report proposed changes or patch guidance instead of mutating files.
   - Do not edit docs or plan files from this branch. A later explicit fix request must choose a safe edit path and keep changes in the temp clone.
5. Use `artifacts.packetAudit` for `docs/plans/<slug>/` packet-contract coverage: required packet files, phase files, phase TODOs, orphan phase TODOs, notes/handoff files, and gate-map headers. Standalone `docs/plans/*.md` files do not receive packet-directory requirements.
6. Use `artifacts.commandSnippets` as the executable-gate/snippet evidence:
   - verify path/cwd correctness and false-green risk in judgment.
   - flag missing tests, impossible scripts, stale source paths, and gates that claim coverage without an executable signal.
   - if the packet script reports unsafe or non-prose changed paths, record that normal PR routing is required.
7. If the plan is high-stakes, external-facing, irreversible, or spans multiple independent risk slices, optionally use the iterative review skill in read-only mode for orthogonal reviewers over the plan packet:
   - plan viability reviewer.
   - packet/handoff structure reviewer.
   - executable-gate reviewer.
   Record reviewer coverage, subagent/main-thread fallback, and incomplete slices. Do not let the iterative review skill perform fixes from this read-only branch.
8. Convert findings to normal reviewer language only after validation:
   - concrete issue.
   - impact on plan execution.
   - exact file/line or section.
   - concrete fix direction.
9. When the plan-validation skill produces JSON-compatible rubric or score artifacts, run the plan-validation skill's score check; if it fails, repair the artifact or disclose the arithmetic blocker before reporting.
10. Do not invoke the broad PR review skill unless the user explicitly requested formal super-review, or the plan-only review is blocked by scope breadth. If the PR is not plan-only, record that normal PR routing is required.
11. Do not post comments unless the user explicitly asks. If posting is requested, build a `pr-process.review-comment-packet.v1` handoff with current-head evidence, fallback-body reasons, and excluded stale/rejected findings; the common side-effects step hands it to the review-posting skill, which applies the plain-wording skill before reviewer-facing text is posted.
12. If Step 01 `routePlan.sideEffectAuthorization` has any requested, denied, or ambiguous actions, hand off to [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md) after validation. The side-effects step owns final action accounting.

## Exit Criteria
- Plan-review packet script succeeded or produced an exact blocker.
- Plan source, mode, stakes, assumptions, and rubric are recorded.
- Weighted plan verdict or explicit blocker is recorded.
- Score arithmetic is checked when JSON-compatible artifacts exist, or the arithmetic blocker is disclosed.
- Packet-contract audit is recorded for `docs/plans/<slug>/` packets.
- Executable gate/snippet audit is recorded when the plan contains commands or gate claims.
- Findings are validated against current PR head.
- No current-checkout files were changed.
- No code edits, docs edits, commits, pushes, approval, request-changes submission, or posts occurred.
- Requested, denied, and ambiguous side effects are handed to the common side-effects step or reported blocked with exact reason.

## Allowed Outputs
- Plan-review artifact summary.
- Plan verdict and score, when available.
- Validated findings with concrete fixes.
- Packet-contract notes.
- Gate/snippet validation notes.
- Blocker record, if any.
- Final report fields required by `SKILL.md`: `PR`, `Route`, `Worktree`, `Ledger`, `Verification`, and `Side effects`.

## Handoff
- Validate this step via `validations/plan-review/01-run-plan-review.md`.
- If validation fails, repair the plan-review artifact or record the validation finding.
- If side-effect authorization has any requested, denied, or ambiguous action, read [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
