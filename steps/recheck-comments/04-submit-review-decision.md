# Recheck-Comments Branch Step 04: Submit Review Decision

## Purpose
Submit the validated GitHub review decision.

## Current Context
- Available: validated planned review action, draft inline comments, draft review body, thread-resolution candidate list, PR metadata, authenticated user login, PR author, head repo/owner, fork status, and permission evidence.
- Out of bounds: super-review branch files, comment-fix branch files, new code review passes, code edits, commits, pushes, and unchosen branch files.

## Preconditions
- Step 03 validation passed, or its blocker is recorded.
- The user explicitly requested updating PR status, approving, requesting changes, posting comments, or submitting a GitHub review; or the recheck path has validated addressed/stale authenticated-user review-thread candidates.
- The recheck path authorizes only posting resolution context replies and resolving those validated addressed/stale authenticated-user review threads by default. It does not authorize approval, request-changes review submission, push, or other PR status updates.

## Actions
1. Verify side-effect safety before submitting:
   - authenticated user login and PR author login.
   - whether this is a self-owned PR.
   - head repository owner/name and whether it is a fork.
   - whether current credentials can submit the requested review.
2. Enforce review guards:
   - Do not approve a self-owned PR.
   - Do not submit duplicate comments.
   - Use current diff anchors; if anchors drifted, move the issue into the review body.
   - Do not submit a review if explicit posting approval is missing or ambiguous.
   - Do not resolve review threads unless they are validated addressed/stale authenticated-user recheck candidates, or explicit thread-resolution/status-update intent is present.
3. Submit the validated review decision only when approval, request-changes, posting, GitHub review submission, or PR-status update was explicitly requested:
   - `APPROVE` only for a validated approved plan.
   - `REQUEST_CHANGES` only for a validated changes-requested plan.
4. Include validated inline comments and review body only when submitting a review.
5. Resolve validated addressed/stale authenticated-user recheck candidate review threads by default. Before each resolution, post the candidate's `resolutionComment` as a review-thread reply. Then read back `isResolved`.
6. If only thread resolution was requested, do not submit an approval or request-changes review.
7. If the validated plan is blocked, do not submit a review or resolve threads; report the blocker.
8. Use `scripts/resolve_review_threads.py` for any thread resolution:

```bash
python3 "<SKILL_ROOT>/scripts/resolve_review_threads.py" \
  --ledger-json "<VALIDATED_THREAD_CANDIDATES_JSON>" \
  --execute \
  --allow-addressed \
  --author-scope authenticated-user \
  --authenticated-user "<AUTHENTICATED_USER>" \
  --reply-mode required \
  --require-resolution-comment \
  --original-head-sha "<STEP_01_ORIGINAL_HEAD_SHA>" \
  --expected-head-sha "<CURRENT_VERIFIED_HEAD_SHA>" \
  --readback-before
```

   Use authenticated-user scope because recheck candidates are prior comments by the current reviewer. Do not use fallback/synthetic resolution comments; the validated candidate artifact must contain the exact `resolutionComment`. If the script does not match the candidate artifact, repair/adapt it or report the exact mismatch before mutating GitHub.

## Exit Criteria
- Requested review decision and/or thread resolution completed, or blocked with exact reason.
- No PR status update occurred unless explicitly requested.
- Approved state is used only after validated clean plan.
- Changes-requested state is used when validated outstanding prior issues, blockers, or structural issues exist.
- Self-owned, fork, permission, duplicate-comment, and anchor-drift guards were checked.
- Any resolved review threads were validated addressed/stale candidates and were read back after mutation.

## Allowed Outputs
- Review action: approved, changes-requested, or blocked.
- Inline comment summary.
- Review body summary.
- Side-effect guard result.
- Blocker record, if any.

## Handoff
- Read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
