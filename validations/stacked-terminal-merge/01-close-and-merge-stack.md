# Validate Stacked Terminal Merge Step 01

## Scope
Validate only `steps/stacked-terminal-merge/01-close-and-merge-stack.md`, the stacked terminal merge ledger, selected source-truth readbacks, and the terminal side-effect artifact.

## Checks
- The user requested stacked PR processing with concrete PRs, or explicitly requested close and/or merge side effects.
- Close targets and merge stack targets are concrete, or open-PR discovery was explicitly requested.
- The route treated rebase/conflict-resolution, push/read-back, retarget, and merge as requested side effects for the concrete stack unless the user explicitly denied them.
- Source truth was read with `gh pr view` before mutation for every target.
- A fresh temp clone under `~/.local/cache/pr-process/` was used for branch rebases and validation; the invocation checkout stayed read-only.
- Close actions affected only explicitly named superseded PRs.
- Branch deletion was not requested or initiated unless explicitly requested. If final source-truth read-back shows stack head refs absent after merge, distinguish repository auto-delete/external deletion from an agent-initiated `--delete-branch` action and record the evidence.
- Merge order was bottom-up by stack dependency.
- After every lower squash merge, the next upper PR was rebased/retargeted onto the refreshed target base when required.
- Every force push used `--force-with-lease` against the old remote head and read back `headRefOid`.
- Every pushed PR records old remote head, local rebased head, pushed head, and read-back head.
- Dirty/conflicted stack PRs were locally resolved, validated, pushed, and read back when feasible; otherwise the blocker records the exact unresolved conflict, validation failure, moved remote head, or explicit user denial.
- Every listed stack PR ran the broad PR review skill on the exact current/rebased merge-candidate head before merge, including docs-only and otherwise trivial PRs.
- Every merged PR records `superReview.reviewedHead` equal to the merged/read-back head, review artifact/path or isolated fallback evidence, finding counts, terminal decision, and no unresolved material findings.
- Any PR with missing the broad PR review skill, stale review head, unavailable required reviewer, or unresolved material findings was not merged, and higher stack PRs were not merged past that blocker.
- Every merged PR records source-truth merged state, merge commit, merged timestamp, base, and head.
- Validation commands are scoped to the changed surface or an exact validation gap is recorded.
- Denied and ambiguous side effects are recorded and caused no GitHub mutation.
- A `pr-process.stacked-terminal-merge.v1` side-effect artifact exists, validates with `scripts/validate_ledger_schema.py`, and accounts for close, push, retarget, merge, denied actions, branch-deletion evidence, final base read-back, and blockers.

## Pass Criteria
Pass if every terminal stack side effect is completed or blocked with current-head evidence, every merged PR has current-head broad PR review evidence with no unresolved material findings, no denied side effect occurred, any absent final head refs are attributed to source-truth auto-delete/external evidence rather than an agent branch-delete command, and the final report can be generated from the validated ledger. Fail if any PR was merged without current-head broad PR review, or if the only blocker is lack of separately explicit push, retarget, conflict-resolution, or merge permission for a concrete stacked PR request.

## Return Shape
- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `stacked_merge_gate`: complete, blocked, or invalid
