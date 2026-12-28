# Large-PR Branch Step 01: Plan Split

## Purpose
For a very large PR, avoid serious code review and produce an extensive split plan plus review strategy.

## Current Context
- Available: Step 01 PR identity, PR body/rationale, changed-file list, full diff summary, size metrics, docs sources, sensitive-surface labels, reviews/comments summary, and health summary.
- Out of bounds: temp clone creation, deep code review, code edits, commits, pushes, approval, request-changes submission, and unchosen branch files.

## Preconditions
- Step 01 route is `large-pr-split`.
- Very-large threshold evidence is recorded.

## Actions
1. Confirm why the PR is too large for reliable normal review:
   - changed-file count.
   - additions plus deletions.
   - approximate diff line count.
   - dominant path clusters or generated/vendor/bulk-file clusters.
2. Read the Step 01 `prBody` before recommending splits:
   - summarize any author-stated reason the PR is intentionally broad.
   - put the large-PR heuristic in perspective against the stated coupling, validation, and reviewer guide.
   - if the PR body argues against splitting, prefer the fewest defensible splits; explicitly evaluate whether fewer than five splits can preserve reviewability without creating fixture/setup drift.
3. Build a split plan from the PR body, changed-file list, and diff summary:
   - group files by feature, subsystem, migration/schema, tests, generated assets, docs, and infrastructure.
   - identify dependency order between groups.
   - separate mechanical/generated changes from behavior changes.
   - isolate high-risk surfaces into their own PRs when feasible.
   - keep migrations, schema changes, and production config in small auditable units.
4. Produce a recommended PR stack:
   - PR title or slug for each proposed split.
   - files/path globs for each split.
   - purpose and acceptance criteria for each split.
   - validation commands or gates each split should run.
   - reviewer specialty needed, if any.
5. Produce a review strategy for the current PR:
   - state that serious review is not recommended at current size.
   - identify only obvious stop-ship blockers visible from metadata or broad diff shape.
   - when author rationale makes splitting costly, state the smallest acceptable split count or the conditions under which one coupled PR is reviewable.
6. Preserve useful current comments:
   - map existing material comments to the proposed split when possible.
   - dedupe equivalent comments without dropping CodeRabbit, Augment, or other automated unique claims.
7. If Step 01 `routePlan.sideEffectAuthorization` has any requested, denied, or ambiguous actions, build a current-head postable split-plan packet when posting/request-changes was requested, then hand off to [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md). Approval and merge are blocked for large PRs unless a later explicit scoped review produces broad correctness evidence.

## Exit Criteria
- Split plan covers every major changed-file cluster.
- Author split rationale from the PR body is represented, including any fewer-than-five split recommendation when applicable.
- Recommended stack order is explicit.
- Generated/mechanical changes are separated from behavior changes where possible.
- High-risk surfaces are isolated or called out as unsplittable with reason.
- Report clearly says normal serious review was intentionally not performed.
- Requested, denied, and ambiguous side effects are handed to the common side-effects step or reported blocked with exact reason.

## Allowed Outputs
- Large-PR size evidence.
- PR body rationale perspective.
- Split plan.
- Review strategy.
- Existing-comment mapping.
- Blocker record, if any.

## Handoff
- Validate this step via `validations/large-pr/01-plan-split.md`.
- If validation fails, repair the split plan or record the validation finding.
- If side-effect authorization has any requested, denied, or ambiguous action, read [../side-effects/01-consume-requested-side-effects.md](../side-effects/01-consume-requested-side-effects.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
