# Step 04: Terminal Self-Heal

## Purpose
Make autonomous self-healing the absolute final execution point for every `pr-process` route.

## Current Context
- Available: the whole run, selected route, downstream dispatch, PR source-truth artifacts, temp clone path if any, command/script/validation/artifact results, user-visible report draft, and any blocker records.
- In bounds: backing up and then editing this skill's own files (`SKILL.md`, `steps/`, `scripts/`, `validations/`, `docs/`).
- Out of bounds: editing the user's project or any other skill, running PR mutation commands, opening new branch workflow files, pushing, posting, approving, or resolving threads.

## Run review - where this skill's runs go wrong
Map these `pr-process` failure modes onto the canonical check list in the terminal block:
- route choice versus user intent, changed-file class, plan-only detection, comment ledger state, PR health, and side-effect permissions.
- head lineage gaps: unexplained transitions between original, checked-out, current remote, local post-fix, pushed, and read-back heads.
- side-effect authorization that was consumed without a terminal `side-effects-plan.json` status for every requested, denied, or ambiguous action.
- `Final Report Contract` fields missing from the user-visible report.
- script contracts that returned narrow, missing, or unexpected JSON, or that did not fit the PR goal.
- change-budget drift: reviewer findings adopted as scope expansion without user approval.
- whether a skill edit also needs a matching update to `docs/maintenance-intent.md`; when it does, make that update inside the same self-heal edit.

Prefer edits that make route classification, script contracts, branch handoffs, validation gates, and final report/read-back behavior more deterministic.


## Terminal Self-Heal

Before the final response, review the entire run against this skill's intended workflow, not just the final message.

Check:
- expected vs actual user-visible outputs
- command, script, validation, and artifact results
- missed coverage or skipped workflow steps
- stale instructions or brittle wording
- unexpected script/output mismatches
- verification gaps
- fallback or impromptu behavior

If improvements are needed, back up this skill under `~/.skill-backups/<skill-name>-<UTC-timestamp>/` first, then apply the concrete skill edits now, with file paths, rationale, and evidence. Do not ask the user for permission before applying. Scope edits to this skill's own workflow, docs, scripts, and templates. Preserve unrelated worktree changes. Do not change what this skill is for, only how reliably it does it.

Then, in the final response, tell the user what changed in this skill and why (paths and evidence). If nothing needed changing, say so in one line.

This section is the absolute final execution point. Stop after applying fixes (or confirming none) and notifying the user.
