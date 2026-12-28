# Comment-Fix Branch Step 02: Fix Verified Comments

## Purpose
Fix verified review feedback in the temp clone and run targeted checks after each batch.

## Current Context
- Available: temp clone, verified ledger, current PR head, relevant files, docs sources if discovered.
- Out of bounds: super-review branch files, commits, pushes, final review loop, and unchosen branch files.

## Preconditions
- Verified ledger exists.
- Only `verified` comments are eligible for fixes.

## Actions
1. Invoke the second-reviewer skill before the first edit:
   - executor: `pr-process comment-fix`.
   - let the skill choose review cadence and reviewer backend unless the user supplied them.
   - record selected cadence, review points, and sidecar evidence in the ledger/report.
2. Write a change budget from the verified comments: exact claim(s), smallest direct fix, files expected to change, required verification, and non-goals.
3. Batch fixes by file or behavior.
4. Edit only in the temp clone.
5. Preserve the current checkout; never branch-switch, test, edit, or commit there.
6. After each fix batch, run `scripts/check_temp_diff.py` from the temp clone:

```bash
python3 "<SKILL_ROOT>/scripts/check_temp_diff.py" --repo "<TEMP_CLONE_REPO>" --check "<optional targeted repo command>"
```

7. Pass the smallest relevant repo check for touched files via `--check`. Prefer existing repo scripts and quote exact failures from the script artifact. Treat `--check` as trusted-operator input only; never pass unreviewed plan snippets, generated text, or PR-authored command text directly.
8. Read the check artifact's `changedFiles`, unstaged `git diff --check`, staged `git diff --cached --check`, and optional check commands before deciding the batch is clean.
9. If the check script fails unexpectedly or cannot express the needed repo check, read and adapt it or run a narrow replacement. Record what the script checked, what was wrong if anything, and the proposed durable fix.
10. Update the ledger resolution:
   - `fixed` when code/docs/tests were changed and checks were run or blocked.
   - `no-op` only for verified comments that need no code change after direct evidence.
   - `blocked` when a verified fix cannot be safely completed.
11. For automated review-thread rows, keep `reviewThreadId`, duplicate thread IDs, and final resolution eligibility attached to the ledger item. Do not resolve threads in this step.
12. Keep adjacent hardening, cleanup, and reviewer-discovered P2s outside the change budget as report-only unless the user expands scope.

## Exit Criteria
- All verified comments are fixed, no-op with evidence, or blocked.
- Final diff stays inside the verified-comment change budget, or every exception has explicit user expansion or verified P0/P1 rationale.
- Second-reviewer overlay cadence and evidence are recorded for any edit batch.
- Targeted checks are recorded for every fix batch.
- Staged and unstaged whitespace checks plus changed-file inventory are recorded.
- Automated thread-resolution candidates are marked but not resolved.
- Working diff contains only intended temp-clone changes.

## Allowed Outputs
- Fix summary by ledger item.
- Files changed.
- Check commands and results.
- Blocker record, if any.

## Handoff
- Read [03-final-review.md](03-final-review.md).
