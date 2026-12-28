# Recheck-Comments Branch Step 03: Plan Review Decision

## Purpose
Plan the GitHub review outcome from prior-comment status and structural review results, then report it without posting by default.

## Current Context
- Available: own-comment ledger, thread-resolution candidate list, outstanding-comment list, structural review findings, broad correctness/current-head evidence, PR metadata.
- Out of bounds: super-review branch files, comment-fix branch files, new code review passes, code edits, commits, pushes, GitHub posting unless explicitly requested, and unchosen branch files.

## Preconditions
- Own-comment audit is complete.
- Structural review is complete or blocked.
- Approval planning has broad correctness evidence beyond structural maintainability review, or approval is blocked/report-only.

## Actions
1. Decide the planned review outcome:

| Condition | Planned review action |
|---|---|
| All previous own comments are addressed or stale, no outstanding blockers, structural review found no issues, approval is fresh/current-head safe, checks do not block, and broad correctness evidence is clean | Approve PR. |
| Any previous own comment still outstanding, any blocker remains, or structural review found verified issues | Request changes with inline comments. |

2. For planned approval:
   - Prepare a concise approving review body.
   - Include the addressed/stale thread-resolution candidates that will be resolved by default in the submit side-effect step after their resolution comments are posted.
   - Cite broad correctness/current-head evidence; do not use structural review alone as approval proof.
   - Do not prepare new inline comments.
3. For planned changes requested:
   - Prepare inline comments for outstanding previous issues where line anchors are available.
   - Prepare inline comments for verified structural findings where line anchors are available.
   - Prepare a concise review body for blockers or unanchored issues.
4. Do not prepare duplicate comments for findings already represented in the review body or inline comments.
5. Do not post the review in this step.
6. Default to report-only output for review submission unless the user explicitly requested PR status update, approval, changes-requested review, posting, or GitHub review submission. Do not treat default resolution of validated rechecked own comments as review submission.

## Exit Criteria
- Planned review action is `approved`, `changes-requested`, or `blocked`.
- Planned action is grounded in own-comment ledger, structural review result, head lineage, check state, and broad correctness evidence.
- Any thread-resolution candidates are separated from review submission and require the submit side-effect step.
- Inline comment anchors and review body are drafted when changes are requested.
- No GitHub review was posted and no review threads were resolved.

## Allowed Outputs
- Planned review action.
- Draft inline comment summary.
- Draft review body summary.
- Report-only recommendation.
- Blocker record, if any.

## Handoff
- Validate this step via `validations/recheck-comments/03-plan-review-decision.md` before final report or posting.
- If validation fails, repair the planned decision or record the validation finding.
- If there are validated addressed/stale recheck candidates, or the user explicitly requested updating PR status, posting, GitHub review submission, or addressed/stale thread resolution, read [04-submit-review-decision.md](04-submit-review-decision.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
