# Validate Comment-Fix Branch Step 03: Final Review Loop

## Scope

Validate only `steps/comment-fix/03-final-review.md` and the selected branch artifacts.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/comment-fix/03-final-review.md`
- this validation file
- temp-clone diff after comment fixes
- final ledger summary
- verified-comment change budget
- second-reviewer overlay mode/backend, cadence, and review evidence for the fix batch
- targeted check results
- iterative review output

## Checks

- The review loop was scoped to the implementation diff from comment fixes.
- The implementation diff stays within the verified-comment change budget, or every exception is verified P0/P1 caused by the fix or explicitly user-authorized.
- Second-reviewer overlay ran before comment-fix edits, or no edit batch occurred.
- Latest baseline is `P0/P1` clean, or a precise blocker is documented.
- Verified loop findings outside the change budget are report-only unless they are P0/P1 regressions caused by the fix.
- Verified in-budget findings from the loop were fixed in small batches or blocked with exact reason.
- Targeted checks were rerun after any additional fix batch.
- The final sufficiency decision was made by the executor, not delegated to subagents.

## Pass Criteria

Pass if the final loop gives a defensible `P0/P1` clean or blocked state for the changed surface.

Fail if required loop output is missing, second-reviewer evidence is absent for an edit batch, unresolved `P0/P1` findings remain without blocker, over-budget P2/quality findings were fixed without user expansion, checks are skipped without explanation, or unchosen branch files were consulted.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `final_gate`: clean or blocked
