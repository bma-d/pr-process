# Validate Recheck-Comments Branch Step 03: Plan Review Decision

## Scope

Validate only `steps/recheck-comments/03-plan-review-decision.md` and selected branch artifacts.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/recheck-comments/03-plan-review-decision.md`
- this validation file
- own-comment ledger summary
- thread-resolution candidate/outstanding lists
- structural review result
- broad current-head correctness evidence from the broad PR review skill, the iterative review skill, or an equivalent scoped review packet
- head-lineage, approval freshness, and check status evidence
- planned review action and inline comment anchors
- PR author/authenticated-user evidence when available
- whether explicit PR-status update/review posting was requested

## Checks

- Approval is planned only when all previous own comments are addressed or stale, broad current-head correctness evidence is clean, head-lineage/check evidence is current, and self-approval is impossible.
- Structural review can support approval evidence but cannot by itself justify approval for implementation PRs.
- Changes requested is planned when any previous own comment is outstanding, any blocker remains, broad current-head review has verified issues, checks/head evidence is unsafe, or structural review has verified issues.
- Inline comments are anchored when line evidence exists.
- Drifted or unavailable anchors fall back to the review body.
- Review body covers blockers and unanchored issues.
- Duplicate comments are avoided.
- Self-owned PR approval is not planned.
- No GitHub review was posted before validation.
- Default review-submission output is report-only unless explicit posting/status-update intent is present.
- Validated addressed/stale authenticated-user recheck candidates are routed to the submit side-effect step for default reply-and-resolve cleanup.
- Thread-resolution candidates are reported separately and are not mutated before the submit side-effect step.

## Pass Criteria

Pass if the planned review action exactly follows the ledger plus broad current-head review, head/check evidence, and structural review result.

Fail if approval is possible with outstanding issues, stale/missing head evidence, missing broad correctness evidence, self-owned approval is possible, changes-requested omits verified issues, duplicate/unanchored comments are mishandled, the review was posted or threads were resolved before validation, or review-submission report-only default is bypassed without explicit posting/status-update intent.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `review_action`: approved, changes-requested, or blocked
