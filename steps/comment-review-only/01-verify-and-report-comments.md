# Comment-Review-Only Branch Step 01: Verify And Report Comments

## Purpose
Verify existing PR comments without fixing, committing, pushing, posting, or resolving GitHub threads by default.

## Current Context
- Available: temp clone, PR metadata, deduped material-comment summary, collected review comments, qualifying issue comments, current-head diff, docs sources if discovered.
- Out of bounds: comment-fix branch files, super-review branch files, code edits, commits, pushes, posting, resolving GitHub threads, and unchosen branch files.

## Preconditions
- Downstream dispatch is `comment-review-only` or `comment-review-then-super-review` when invoked as that composite branch's read-only comment-triage sub-contract.
- Temp clone is ready.
- User requested read-only comment triage, comments-only processing, or review-thread resolution.

## Actions
1. Build a deduped comment ledger:

```bash
python3 "<SKILL_ROOT>/scripts/build_comment_ledger.py" \
  --state-json "<STEP_01_OUT_DIR>/pr-state.json" \
  --mode all-material \
  --out "<COMMENT_LEDGER_JSON>"
python3 "<SKILL_ROOT>/scripts/validate_ledger_schema.py" \
  --ledger-json "<COMMENT_LEDGER_JSON>"
```

   - Treat CodeRabbit, Augment, and similar automated comments as potentially relevant.
   - Group duplicate claims by normalized file, behavior, and concise claim.
   - Keep one representative claim plus duplicate links/authors.
   - Preserve unique automated findings.
2. For each unique material claim, prepare the smallest verification packet:
   - PR number, base ref, head ref, head SHA.
   - Representative comment text or short quoted excerpt.
   - Duplicate comment links when present.
   - Relevant diff hunk or file excerpt from the temp clone.
   - Relevant runtime-discovered docs sources when acceptance context matters.
   - Question: "Does this claim still apply to current PR head? Return fixed/verified/stale/rejected/blocked with evidence."
3. Send packets to clean-context subagents. Keep packets independent when possible.
4. If subagents are unavailable, run isolated main-thread verification passes over the same packets only when packet boundaries remain clean and `subagents: none` is recorded; otherwise record the blocker and stop.
5. Mark each unique claim:
   - `fixed`: evidence shows the claim was valid but current head now addresses it.
   - `verified`: evidence confirms the issue still applies.
   - `stale`: target file/line/behavior no longer exists on current head.
   - `rejected`: code/docs/test evidence disproves the claim.
   - `blocked`: evidence is insufficient and cannot be retrieved.
6. Report only:
   - verified comments that should be fixed later.
   - fixed/stale/rejected duplicate groups with evidence.
   - blockers with exact missing context/tool/env.
7. Do not edit code, post a GitHub review, or resolve GitHub review threads in this step.

## Exit Criteria
- Every unique material claim has a ledger row.
- Duplicate automated and human claims are grouped without dropping unique claims.
- Every ledger item has verification status and evidence.
- No code edits, commits, pushes, GitHub posts, or thread resolutions occurred.

## Allowed Outputs
- Read-only comment ledger.
- Duplicate-group summary.
- Subagent packet summary.
- Evidence notes.
- Blocker record, if any.

## Handoff
- Validate this step via `validations/comment-review-only/01-verify-and-report-comments.md`.
- If blocked before verification can complete, read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- If validation fails, fix the ledger/report or record the validation finding.
- If the user explicitly requested resolving review threads after verification, read [02-resolve-verified-threads.md](02-resolve-verified-threads.md).
- Otherwise read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
