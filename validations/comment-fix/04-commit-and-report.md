# Validate Comment-Fix Branch Step 04: Commit And Report

## Scope

Validate only `steps/comment-fix/04-commit-and-report.md` and the selected branch commit/report artifacts.

Do not read future step files, unchosen branch files, or future validation files.

## Packet

Give a validator only:

- `steps/comment-fix/04-commit-and-report.md`
- this validation file
- final ledger or fix plan
- final iterative review result
- targeted check results after the last fix
- second-reviewer overlay mode/backend/cadence plus gate-check artifact when overlay was active
- commit artifact or no-commit reason
- temp-clone setup baseline and setup-induced changes evidence
- final report draft sections

## Checks

- Final review loop is `P0/P1` clean, or a precise blocker is recorded.
- Targeted checks ran after the last fix batch, or an exact blocker is recorded.
- Temp-clone diff stays inside the verified-comment change budget, or every exception is required P0/P1 safety work or explicitly authorized.
- If the second-reviewer skill was active for the fix batch, the second-reviewer skill's gate check ran before `commit_temp_changes.py`.
- Active second-reviewer gate evidence records `overlay_required=true`, current route artifact, init-state artifact or degraded before-first-edit proof, spawn-record artifact, current sidecar evidence, and `artifacts.allowed=true`.
- If the active second-reviewer gate is missing or blocked, no commit occurred unless the user explicitly approved that exact partial blocker.
- Commit staging used `commit_temp_changes.py` with the final ledger or fix plan allowlist and the Step 02 temp-clone artifact.
- Supporting tests not anchored by source comments are explicitly recorded in
  ledger `testPaths` or repeated `--allow-test-path` arguments, are inside the
  verified-comment change budget, and appear as `testPaths` in the commit
  artifact. Generic allowlist expansion is not equivalent evidence.
- Setup-induced, generated, copied-env, credential, key, or secret-like paths were not committed unless explicitly adopted with evidence and the appropriate script flags.
- Post-commit `git status --short` is clean, or dirty paths are recorded as a blocker.
- Final report includes `Second-reviewer commit gate`, `Commit`, `Head lineage`, and `Push/Post/Threads` sections.
- No push, post, approval, request-changes submission, merge, or thread resolution occurred in this step.

## Pass Criteria

Pass if commit/no-commit handling is gated by final review, focused checks, setup-baseline safety, and current second-reviewer gate evidence when overlay was active.

Fail if an overlay-backed fix branch commits before a passing second-reviewer gate-check, if commit staging is not allowlisted, if setup-induced or secret-like paths can be staged silently, if post-commit dirt is hidden, or if GitHub side effects occur before Step 05.

## Return Shape

Return:

- `status`: pass, warn, or fail
- `findings`: concise evidence-backed issues
- `commit_gate`: clean, blocked, or skipped
