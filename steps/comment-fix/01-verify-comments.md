# Comment-Fix Branch Step 01: Verify Comments

## Purpose
Build and verify the deduped comment ledger before any code edits.

## Current Context
- Available: temp clone, PR metadata, deduped material-comment summary, collected review comments, qualifying issue comments, current-head diff, docs sources if discovered.
- Out of bounds: super-review branch files, code edits, commits, pushes, and unchosen branch files.

## Preconditions
- Downstream dispatch is `comment-fix`.
- Temp clone is ready.
- Clean-context subagents are available.

## Actions
1. Build a deduped ledger skeleton with `scripts/build_comment_ledger.py`:

```bash
python3 "<SKILL_ROOT>/scripts/build_comment_ledger.py" \
  --state-json "<STEP_01_OUT_DIR>/pr-state.json" \
  --mode all-material \
  --out "<COMMENT_LEDGER_JSON>"
```

2. Validate the skeleton shape before assigning verification packets:

```bash
python3 "<SKILL_ROOT>/scripts/validate_ledger_schema.py" \
  --ledger-json "<COMMENT_LEDGER_JSON>"
```

The ledger must include:

| Field | Required |
|---|---|
| schemaVersion | `pr-process.comment-ledger.v1` on the ledger artifact |
| pr | object with `ownerRepo`, `number`, `baseRef`, `headRef`, and `headSha` |
| generatedAt | timestamp or run label for this verification pass |
| id/url | representative GitHub API id or html_url |
| reviewThreadId | GitHub review thread ID when source is a review thread |
| duplicate ids/urls | equivalent comments, if any |
| duplicate thread IDs | equivalent review-thread IDs, if any |
| source | review, review comment, or issue comment |
| author | GitHub login |
| author type | automated bot, human, or unknown |
| claim | concise actionable claim |
| file/line | if available |
| commit/path context | if available |
| verification | `pending` |
| resolution | blank |

The artifact must be a single object with `schemaVersion`, `pr`, and `items`; `pr` must use the stable keys above, and every row in `items` must include the fields above using stable camelCase keys (`reviewThreadId`, `duplicateThreadIds`, `authorType`, `threadResolution`, `verification`, `resolution`, `evidence`). Keep the artifact path for later push/thread cleanup.

3. Treat CodeRabbit, Augment, and similar automated comments as potentially relevant. Group duplicates by normalized file, behavior, and concise claim; do not discard unique automated findings. Reuse duplicate groups from the optional comment-classification skill when Step 01 recorded them.
4. Preserve review-thread IDs for every automated review comment so addressed bot comments can be resolved after the fix commit is pushed. If an automated comment has no thread ID, mark `threadResolution=unavailable` with the missing API evidence.
5. For each unique material claim, prepare the smallest verification packet:
   - PR number, base ref, head ref, head SHA.
   - Representative comment text or short quoted excerpt.
   - Duplicate comment links when present.
   - Relevant diff hunk or file excerpt from the temp clone.
   - Relevant runtime-discovered docs sources when acceptance context matters.
   - Question: "Does this comment still apply to current PR head? Return verified/stale/rejected/blocked with evidence."
6. Send packets to clean-context subagents. Keep packets independent when possible. Send a packet for every material item, unless the optional comment-classification skill marked it as decidable from the cited line (check that line with git, never trust the label alone) or from the comment text alone (close it in the ledger).
7. If subagents are unavailable, run isolated main-thread verification passes over the same packets only when you can preserve packet independence and record `subagents: none`; otherwise record the blocker and stop.
8. Require each subagent return to be strict JSON in this shape:

```json
{"results":[{"key":"<ledger key>","id":123,"status":"verified|stale|rejected|blocked","evidence":"current-head evidence","fix_hint":"short fix hint when verified"}]}
```

Merge the returns into the canonical ledger with `scripts/merge_comment_verification_results.py`:

```bash
python3 "<SKILL_ROOT>/scripts/merge_comment_verification_results.py" \
  --ledger-json "<COMMENT_LEDGER_JSON>" \
  --result-json "<SUBAGENT_RESULT_1_JSON>" \
  --result-json "<SUBAGENT_RESULT_2_JSON>"
```

The merge script must pass before fixes. If a result file is malformed, missing evidence, missing a ledger key, or contains an extra/duplicate key, treat that as a verification artifact failure: repair the result artifact from the subagent answer or rerun the packet. Do not hand-merge with ad hoc parsing.
9. Mark each ledger item:
   - `verified`: evidence confirms the issue still applies.
   - `stale`: target file/line/behavior no longer exists on current head.
   - `rejected`: code/docs/test evidence disproves the claim.
   - `blocked`: evidence is insufficient and cannot be retrieved.
10. Do not fix verified comments in this step.

## Exit Criteria
- Every unique material comment has a ledger row.
- Duplicate groups preserve all source comment links and review-thread IDs.
- Automated comment rows identify whether thread resolution is available.
- Every ledger item has verification status.
- Canonical ledger JSON artifact path is recorded and validated.
- Every `stale`, `rejected`, or `blocked` item has evidence.
- No code edits were made.

## Allowed Outputs
- Verified ledger.
- Canonical ledger JSON artifact path.
- Duplicate-group summary.
- Subagent packet summary.
- Evidence notes.
- Blocker record, if any.

## Handoff
- If blocked before verification can complete, read [../04-self-heal-proposal.md](../04-self-heal-proposal.md) before the final response, then run the Terminal Self-Heal block; apply skill fixes; notify; stop.
- Validate this step via `validations/comment-fix/01-verify-comments.md` before any fix step.
- If validation fails, fix the verification ledger or record the validation finding.
- Otherwise read [02-fix-verified-comments.md](02-fix-verified-comments.md).
