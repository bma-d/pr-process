# Validate Comment-Review-Only Branch Step 01: Verify And Report Comments

## Scope

Validate only `steps/comment-review-only/01-verify-and-report-comments.md` and the selected branch artifacts.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/comment-review-only/01-verify-and-report-comments.md`
- this validation file
- deduped comment ledger
- duplicate-group summary
- subagent verification packets
- subagent returns
- evidence excerpts used for ledger statuses

## Checks

- CodeRabbit, Augment, and similar automated comments were treated as potentially relevant.
- Duplicate claims were grouped by normalized file, behavior, and concise claim.
- Unique automated findings were preserved.
- Every unique material claim received a minimal clean-context verification packet.
- Each status has evidence:
  - `fixed` has current-head fix evidence
  - `verified` has current-head evidence
  - `stale` has target-gone or behavior-gone evidence
  - `rejected` has contradicting code/docs/test evidence
  - `blocked` names the missing evidence/tool/context
- No code edits, commits, pushes, GitHub posts, or thread resolutions occurred.

## Pass Criteria

Pass if every unique material claim is evidence-classified and duplicate groups are preserved in a read-only report.

Fail if automated comments are dropped, duplicates hide unique claims, statuses lack evidence, code edits occur, or unchosen branch files were consulted.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `ledger_delta`: statuses or duplicate groups that should change, if any
