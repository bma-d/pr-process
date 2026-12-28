# Batch Super-Review-Auto-Fix Step 01: Resolve Target Set

## Purpose
Resolve the PR batch, start goal tracking, and prepare a per-PR ledger before any clone, review, fix, commit, or push.

## Current Context
- Available: user request, invocation checkout, `gh`, git remote metadata, and host goal tools.
- Out of bounds: cloning, branch internals, review, fixes, commits, pushes, posting, approvals, merging, and unchosen route files.

## Preconditions
- The user requested a batch route such as "every PR", "all supplied PRs", "auto-fix and push every PR", or "run each PR until sufficiently reviewed".
- The request is not a plain "stacked PRs" request with a concrete ordered PR list. That belongs to `steps/stacked-terminal-merge/01-close-and-merge-stack.md` unless the user explicitly asks for review/auto-fix/sufficiency instead of landing the stack.
- Target PRs are explicitly supplied, or the user explicitly requested open-PR discovery.

## Actions
1. Verify the host exposes the goal feature:
   - `create_goal`
   - `get_goal`
   - `update_goal`
   If unavailable, stop before PR mutation and report the exact missing tool.
2. Resolve the target PR set:
   - use PR URLs, `owner/repo#N`, `pull/N`, `PR N`, or `#N` supplied by the user.
   - if no concrete PRs are supplied, ask one short question unless the user explicitly asked to process/discover all open PRs.
   - if open-PR discovery was explicitly requested, use `gh pr list` against the inferred repo and record the command output.
3. Call `create_goal` with an objective that names the PR set and defines completion as:
   - conflicts resolved when present.
   - `super-review-auto-fix` run and validated.
   - requested pushes completed and read back.
   - iterative review sufficiency reached, or an exact blocker recorded.
4. Initialize a `pr-process.batch-super-review-auto-fix.v1` ledger with one row per PR:
   - `target`
   - `status: pending`
   - `iterations: 0`
   - `conflictStatus: unknown`
   - `originalHead: unknown`
   - `finalHead: unknown`
   - `pushes: []`
   - `validation: []`
   - `blockers: []`
5. Record side-effect scope:
   - the batch route may push only if the user explicitly requested push, such as "auto-fix and push".
   - push authorization covers only validated conflict-resolution commits and validated `super-review-auto-fix` commits on each target PR head.
   - merge, approval, request-changes, branch deletion, deployment, and unrelated posting remain unauthorized unless separately requested.

## Exit Criteria
- Goal exists, or the route is blocked because goal tools are unavailable.
- Target PR set is concrete, or one clarification was asked.
- Batch ledger exists with one row per PR.
- Side-effect scope is explicit.
- No clone, review, edit, commit, push, post, approval, merge, or thread mutation occurred.

## Allowed Outputs
- Target PR list.
- Goal objective/status.
- Initial batch ledger.
- Open-PR discovery evidence, if requested.
- Exact blocker for missing goal tools, missing target PRs, inaccessible repo, or `gh` auth failure.

## Handoff
- Validate this step via `validations/batch-super-review-auto-fix/01-resolve-target-set.md`.
- If blocked or validation fails, read [../04-self-heal-proposal.md](../04-self-heal-proposal.md), then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- Otherwise read [02-process-current-pr.md](02-process-current-pr.md).
