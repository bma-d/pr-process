# Validate Large-PR Branch Step 01: Plan Split

## Scope

Validate only `steps/large-pr/01-plan-split.md` and the large-PR split-plan artifact.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/large-pr/01-plan-split.md`
- this validation file
- PR identity
- PR body/rationale from Step 01
- changed-file list
- size metrics and threshold evidence
- diff summary
- sensitive-surface labels
- existing-comment mapping, if any
- proposed split plan and review strategy

## Checks

- Size evidence satisfies at least one large-PR threshold or clearly shows generated/bulk volume.
- The report explicitly avoids serious normal code review at current size.
- The report reflects author-stated PR body rationale, especially any explicit decision not to split.
- Split plan covers every major changed-file cluster.
- If the PR body argues against splitting, the report evaluates the fewest defensible splits and checks whether fewer than five splits can preserve reviewability.
- Proposed stack order is explicit and dependency-aware.
- Generated/mechanical changes are separated from behavior changes where possible.
- High-risk surfaces are isolated or called out with an unsplittable reason.
- Each proposed split includes purpose, path globs, acceptance criteria, validation gates, and reviewer specialty when needed.
- Existing material comments are mapped to proposed splits when possible.
- CodeRabbit, Augment, and similar automated comments are deduped but not discarded when unique.
- If Step 01 side-effect authorization has requested, denied, or ambiguous actions, the branch handed off to the common side-effects step or recorded an exact blocker; approval and merge are blocked without later broad correctness evidence.

## Pass Criteria

Pass if the artifact gives a defensible split-first or split-minimizing review strategy that covers the broad PR surface, accounts for PR body rationale, and does not pretend to perform deep review.

Fail if it performs serious review anyway, misses major file clusters, ignores explicit PR body split rationale, uses too-small thresholds, drops unique automated findings, lacks a concrete split stack, or drops requested side-effect authorization.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `split_plan_gate`: usable, incomplete, or blocked
