# Validate Specialized-Review Branch Step 01: Run Surface Review

## Scope

Validate only `steps/specialized-review/01-run-surface-review.md` and the selected branch artifacts.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/specialized-review/01-run-surface-review.md`
- this validation file
- sensitive-surface labels and representative paths
- selected review packets
- specialist or fallback review outputs
- evidence excerpts for findings

## Checks

- Each sensitive-surface label has a matching narrow packet.
- Packets include only relevant changed paths, diff excerpts, docs, and exact review questions.
- Specialist review path or fallback is recorded.
- Findings are verified against current PR head.
- No unrelated surfaces were reviewed.
- No code edits, commits, pushes, approval, request-changes submission, or posts occurred.
- If Step 01 side-effect authorization has requested, denied, or ambiguous actions, the branch handed off to the common side-effects step or recorded an exact blocker.

## Pass Criteria

Pass if every sensitive surface is reviewed or blocked with exact reason and findings are verified.

Fail if sensitive surfaces are skipped, packets are broad/noisy, findings are unverified, side effects occur in this branch, or requested side-effect authorization is dropped.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `surface_review_gate`: clean, verified-issues, or blocked
