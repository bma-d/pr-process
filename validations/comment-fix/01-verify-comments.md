# Validate Comment-Fix Branch Step 01: Verify Comments

## Scope

Validate only `steps/comment-fix/01-verify-comments.md` and the selected branch artifacts.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/comment-fix/01-verify-comments.md`
- this validation file
- ledger skeleton
- duplicate-group summary
- subagent verification packets
- subagent returns
- `merge_comment_verification_results.py` output or exact blocker
- evidence excerpts used for ledger statuses

## Checks

- CodeRabbit, Augment, and similar automated comments were treated as potentially relevant.
- Duplicate claims were grouped by normalized file, behavior, and concise claim without dropping unique automated findings.
- Automated review comments preserved review-thread IDs, or recorded exact missing API evidence.
- Every unique material claim received a minimal clean-context verification packet.
- Duplicate groups preserve representative and duplicate comment links plus review-thread IDs where available.
- Each packet included current PR head context, relevant comment text, relevant code/diff/docs evidence, and the applicability question.
- Required subagent verification ran, or execution stopped with an exact blocker.
- Subagent returns were strict JSON and were merged through `scripts/merge_comment_verification_results.py`, or the malformed/missing result artifact was repaired/rerun before any fix step.
- Ledger statuses are supported:
  - `verified` has current-head evidence
  - `stale` has target-gone or behavior-gone evidence
  - `rejected` has contradicting code/docs/test evidence
  - `blocked` names the missing evidence/tool/context
- No code edits were made during verification.

## Pass Criteria

Pass if every unique material claim has an evidence-backed status, duplicate groups are preserved, and no fixes occurred.

Fail if comments were fixed before verification, automated comments were discarded instead of deduped, bot review-thread IDs were dropped, subagents were skipped silently, statuses lack evidence, or unchosen branch files were consulted.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `ledger_delta`: statuses that should change, if any
