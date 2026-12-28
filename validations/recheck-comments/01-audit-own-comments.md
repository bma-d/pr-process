# Validate Recheck-Comments Branch Step 01: Audit Own Comments

## Scope

Validate only `steps/recheck-comments/01-audit-own-comments.md` and selected branch artifacts.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/recheck-comments/01-audit-own-comments.md`
- this validation file
- authenticated user login
- own-actionable-comment ledger
- PR commit list
- current-head evidence excerpts
- thread-resolution candidate list

## Checks

- Only authenticated user's unresolved prior actionable material comments are included.
- Resolved/addressed GitHub review threads are excluded from the audit ledger.
- Status-only or resolution-confirmation comments are excluded unless they include a new actionable claim.
- Later-commit evidence is grounded in PR commit data per included comment/thread, not a single latest-own-comment cutoff.
- Each comment status has current-head evidence.
- Review threads marked addressed/stale are listed as resolution candidates or blocked with exact reason.
- Each addressed/stale resolution candidate has a maintainer-facing resolution comment explaining how current head addressed or obsoleted the prior comment.
- Non-thread comments are not falsely marked resolved.
- No code edits, commits, GitHub posts, thread resolutions, or unchosen branch files were used.

## Pass Criteria

Pass if every unresolved own actionable prior comment with later-commit evidence is correctly classified and safe thread-resolution candidates are grounded with resolution comments, without mutation in this audit step.

Fail if comments from other users are included, resolved/addressed review threads are rechecked, status-only resolution comments suppress older actionable comments, outstanding issues are marked addressed without evidence, any GitHub thread was resolved before the submit side-effect step, or unchosen branch files were consulted.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `ledger_delta`: statuses or resolution actions that should change, if any
