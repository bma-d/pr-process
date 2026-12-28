# Super-Review-Auto-Fix Step 02: Build Auto-Fix Plan

## Purpose
Convert validated super-review findings into a scoped fix plan before editing.

## Current Context
- Available: super-review artifact, temp clone, PR metadata, docs sources, and verification context.
- Out of bounds: edits, commits, pushes, GitHub posting, and unrelated refactors.

## Preconditions
- Step 01 validation passed.
- Step 01 produced structured `broad-review.findings.v1`-compatible JSON, or Markdown-only output was converted into structured findings with evidence.
- At least one fixable finding exists, or the branch can report no fixable work.

## Actions
1. Write the change budget before planning:
   - original user/PR intent in one sentence
   - smallest behavior change that satisfies it
   - files expected to change
   - required verification
   - non-goals and reviewer findings that stay report-only unless the user expands scope
2. Run `scripts/build_auto_fix_plan.py`:

```bash
python3 "<SKILL_ROOT>/scripts/build_auto_fix_plan.py" \
  --findings-json "<SUPER_REVIEW_FINDINGS_JSON>" \
  --change-budget-json "<CHANGE_BUDGET_JSON>" \
  --out "<AUTO_FIX_PLAN_JSON>"
```

3. Keep the plan minimal:
   - fix only validated findings
   - remove or mark report-only any fix group outside the change budget unless it is required P0/P1 safety work
   - preserve report-only findings for handoff
   - list required tests per fix group
4. If the super-review output is Markdown-only, do not guess fixes from prose. First create a structured findings artifact with `id`, `status`, `severity`, `file` or `files`, `summary`, `evidence`, change-budget disposition, and verification hints; if that cannot be done faithfully, block auto-fix and report findings only.
5. Validate with `validations/super-review-auto-fix/02-build-auto-fix-plan.md`.

## Exit Criteria
- Auto-fix plan exists or reports no fixable findings.
- Change budget, risk, files, tests, skipped findings, and report-only scope expansions are explicit.

## Handoff
- If no fixable findings exist, read [../04-self-heal-proposal.md](../04-self-heal-proposal.md), then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- Otherwise read [03-apply-fixes-and-review.md](03-apply-fixes-and-review.md).
