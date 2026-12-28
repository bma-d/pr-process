# pr-process Maintenance Intent

Purpose: keep the rules that future edits must not break. Read this only when changing, reviewing, or self-healing the skill. Do not load it for ordinary PR processing.

How each rule came about is in [evolution.md](evolution.md).

## Current Intent Model

Keep these invariants stable unless the user explicitly changes them:

- Source truth first: `gh pr view` including PR body, `gh pr diff`, and `gh api` outrank local branch assumptions.
- Temp clone only: all PR checkout, review, tests, fixes, commits, and PR-head mutation happen outside the invoking checkout.
- Common first stage: resolve PR state, docs, env, comments, size, health, and route before reading branch files.
- Branch-local execution: after routing, load only selected branch instructions and matching validation.
- Verify before mutate: comments, fixes, thread cleanup, and review decisions need current-head evidence.
- Report by default: GitHub status-changing side effects require explicit intent, except the documented validated thread-resolution defaults.
- Code PR default: if behavior code/schema/config/dependency/CI/release/generated paths changed and no higher-priority route applies, run broad `super-review`.
- Auto-fix default: if the user explicitly asks for auto-fix and no higher-priority route applies, route directly to `super-review-auto-fix`; do not require a separate `super-review` token.
- Merge-conflict default: if source truth reports `mergeable=CONFLICTING` or `mergeStateStatus=DIRTY`, create a temp clone, attempt local rebase/conflict resolution, and run the iterative review skill against the local rebased head before any review/publish claims. Pushing the rebased head is a separate side effect that requires explicit push intent or the named `conflict-auto-push` policy.
- Plan docs default: plan-only docs route to `plan-review` unless the user explicitly asks for `super-review`.
- Bot comment priority: unresolved automated comments are material until deduped, verified, fixed, rejected, stale, or blocked.
- Generated no-op automation notices: exact AWS CloudFormation GitSync issue comments that report "change set contains no changes" are informational and should be excluded before material-comment routing; they must not block explicit auto-fix or broad review routes by themselves.
- Review body priority: top-level review bodies are source truth for material findings even when no inline comment exists; dismissed reviews stay non-actionable.
- Side-effect authorization contract: Step 01 emits structured requested, denied, and ambiguous side-effect actions; every branch consumes that artifact instead of reparsing prompt text, and terminal side-effect plans account for every requested/denied/ambiguous action through the common side-effects step.
- Head freshness contract: Step 02 and side-effect branches carry `headLineage` from original Step 01 head through checked-out, local, pushed, and read-back heads; stale checkout, stale approval, or stale read-back blocks publish/approval/merge claims.
- Commit staging contract: temp-clone commits use route/artifact allowlists when
  available. Supporting tests absent from source-comment paths use explicit
  ledger `testPaths` or `--allow-test-path` evidence. Commits block
  secret-like/copied-env files and setup-induced changes unless explicitly
  adopted.
- Post-commit cleanliness contract: after every temp-clone commit, read back
  `git status --short`. If commit hooks, repo checks, or generated lock updates
  leave tracked changes, terminal readiness must not claim a clean local head
  until the paths are explicitly adopted in a follow-up commit or reported as a
  dirty post-commit blocker.
- Downstream contract: `docs/downstream-contracts.md` is the handoff source for the broad PR review skill, the iterative review skill, the review-posting skill, the second-reviewer skill, the coding-standards skill, and side-effect packet expectations.
- Implementation overlay default: any route that edits code, docs, tests, config, generated artifacts, dependencies, conflict resolutions, or otherwise implements a fix invokes the second-reviewer skill before first edit with auto mode/backend unless the user supplied cadence/backend. `pr-process` remains executor and owner of validation and side-effect permissions; the overlay adds non-editing review evidence only.
- Second-reviewer subagent authorization default: invoking `pr-process` with
  the second-reviewer skill, or entering a branch that invokes the overlay by
  default, authorizes read-only second-reviewer/iterative review reviewer subagents. Agents
  must assume subagent tooling exists; if no spawn tool is visible, they must
  discover it before any fallback. This does not authorize implementation
  delegation, push, post, merge, deploy, or other side effects.
- Trusted checkout default: PR checkout code is trusted for this skill, so dependency setup and verification may execute target repo scripts in the temp clone. Copied `.env*`, credential, key, and secret-like files must still be blocked from commits.
- Implementation quality default: temp-clone edits follow the coding-standards skill for root-cause, surgical changes, and concrete verification.
- Change-budget default: before any implementation route edits, record original intent, smallest behavior change, expected files, required verification, and non-goals. Downstream reviewer, second-reviewer, structural review, and iterative review findings do not expand fix scope by themselves; keep P2/quality hardening outside that budget report-only unless the user explicitly expands scope.
- Public review text default: `pr-process` produces validated current-head findings packets; the review-posting skill owns posting and applies the plain-wording skill's wording guards before public text is submitted.
- Super-review auto-fix result default: Step 03 must consume persisted Step 02
  change-budget evidence before the first implementation edit and must emit a
  `pr-process.super-review-auto-fix-result.v1` artifact or equivalent
  final-report draft that explicitly records the change-budget artifact path or
  embedded JSON pointer, `postable_findings`, before-first-edit second-reviewer proof,
  iterative review status, verification, side-effect status, publish readiness,
  changed files, and head lineage.
- Self-heal: every terminal path ends in the autonomous Terminal Self-Heal block. When the run reveals route, script, validation, or side-effect drift, the executing agent backs the skill up under `~/.skill-backups/<skill-name>-<UTC-timestamp>/`, applies the skill fixes itself without asking, and reports what changed.
- Batch super-review auto-fix default: requests to process every supplied PR with conflict resolution, `super-review-auto-fix`, push, and sufficiency checking are orchestration routes inside `pr-process`; they must use goal tracking, process PRs one at a time through the ordinary single-PR route, preserve temp-clone/head-lineage/side-effect contracts per PR, and use the iterative review skill as the terminal sufficiency gate before moving on.
- Stacked terminal merge default: concrete stacked PR processing requests and explicit requests to close a superseded PR and merge replacement stacked PRs are review-before-merge side-effect routes, not auto-fix/batch-auto-fix routes; they preserve source truth, temp clone isolation, bottom-up stack order, route-implied conflict resolution/rebase/push/read-back/retarget/merge, mandatory broad PR review for every listed PR on the exact current/rebased merge-candidate head before merge, no branch deletion unless explicit, and a `pr-process.stacked-terminal-merge.v1` artifact.

## Maintainer Update Protocol

When changing `pr-process` itself:

1. Read this file before editing if the change affects route selection, side effects, script artifacts, validation gates, branch topology, final reports, or self-heal behavior.
2. Preserve normal PR-run progressive disclosure. Do not make ordinary PR processing load maintainer files.
3. Update this file in the same change when new user intent changes a durable rule or adds a new route/default.
4. Add a short entry to [evolution.md](evolution.md) with:
   - date
   - user intent
   - files or contracts changed
   - new durable rule, if any
5. If a Terminal Self-Heal edit changes durable intent, update this file in the same self-heal edit.

Do not update this file for typo-only edits, formatting-only edits, test-only changes that do not alter behavior, or one-off PR execution notes.
