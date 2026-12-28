---
name: pr-process
description: Process GitHub PRs in isolated temporary clones; use for PR URLs or numbers, comments, risky reviews, stacked PRs, or scoped batch fixes, not local cleanup.
metadata:
  disable-model-invocation: true
  version: 2.4.3
  date: 2026-07-13
  tags: [pull-request, review-comments, temp-clone, subagents, github]

---

# PR Process

Axiom: process every PR in a fresh clone under `~/.local/cache/`; the invoking checkout is source-truth for repo inference and target-repo-scoped env copying, while the temp clone is source-truth for PR checkout docs and mutations.

## Before You Start

`<SKILL_ROOT>` in every command means the directory that contains this `SKILL.md`. Resolve it to an absolute path once.

This skill is an orchestrator. It decides what happens to a PR and in what order, and hands specialist work to the companion skills listed under [Companion Skills](#companion-skills). Map each one to a skill you have installed before processing a PR.

## Entry

- For a stacked-PR request with concrete ordered PRs, such as "stacked PRs #11 #12 #13", or an explicit terminal request such as "close PR X and merge these stacked PRs in order", start with [steps/stacked-terminal-merge/01-close-and-merge-stack.md](steps/stacked-terminal-merge/01-close-and-merge-stack.md). This route runs the broad PR review skill for every listed stack PR on the exact current/rebased head before that PR can merge, and implicitly authorizes the mechanical conflict resolution, rebase, force-with-lease push, retarget, read-back, and merge work needed to land the listed stack unless the user explicitly denies an action.
- For a single PR, start with [steps/01-resolve-pr-state.md](steps/01-resolve-pr-state.md).
- For a batch request such as "every PR", "all supplied PRs", "auto-fix and push every PR", or "run each PR until sufficiently reviewed", start with [steps/batch-super-review-auto-fix/01-resolve-target-set.md](steps/batch-super-review-auto-fix/01-resolve-target-set.md).
- Do not open future step files before the current step hands off.
- Use only the exact validation file named by the current step.
- Do not create a `steps/index.md` or preload the full workflow.
- After a branch route is selected, do not open unchosen branch files.

## Maintainer Docs

- When the task is to modify, review, refactor, or self-heal this skill itself, read [docs/maintenance-intent.md](docs/maintenance-intent.md) before editing.
- When the edit touches downstream skill adapters, side-effect artifacts, or publish/review handoffs, also read [docs/downstream-contracts.md](docs/downstream-contracts.md).
- For the history behind the rules, read [docs/evolution.md](docs/evolution.md).
- Do not load maintainer docs during ordinary PR processing.
- If a skill edit changes route selection, side effects, script artifacts, validation gates, branch topology, final reports, or self-heal behavior, update the maintainer intent doc in the same change.

## Invocation

| Input | Resolve |
|---|---|
| `owner/repo#42` | owner/repo + PR number |
| `https://github.com/owner/repo/pull/42` | owner/repo + PR number |
| `pull/42`, `PR 42`, `#42` | infer owner/repo from the current checkout |
| `stacked PRs #11 #12 #13` | stacked terminal merge route; order from the list or PR base/head topology; run the broad PR review skill for each listed PR before merge; resolve conflicts/rebase/push/retarget/merge listed stack by default |
| `close #10 and merge #11 #12 #13 in stack order` | stacked terminal merge route; close only explicitly named superseded PRs, run the broad PR review skill for each merge target before merge, merge only explicitly named stack PRs |
| `every PR`, `all supplied PRs`, `auto-fix and push every PR` | batch route; resolve the explicit PR set from the request, or ask one short question unless open-PR discovery was explicitly requested |

If owner/repo cannot be inferred from input, `gh repo view`, or git remote, ask one short question before cloning.

## Global Rules

| Rule | Contract |
|---|---|
| Current checkout | Read-only for PR work. Use it only to infer repo, docs, and env files. No PR checkout, review, tests, fixes, commits, or branch switches here. |
| Temp location | Use `~/.local/cache/pr-process/`. Prefer unique temp dirs; do not delete existing cache dirs unless user asks. |
| Source truth | Use `gh pr view`, including the PR body, `gh pr diff`, top-level review bodies, review commit IDs, review threads, check state, and `gh api` for PR data. |
| Repo docs | Infer docs at runtime from the invocation root. Prefer explicit agent/project docs, then `docs/`, then `README*`; otherwise record `docs: none`. |
| Trusted PR checkout | Treat every PR checkout as trusted code for this skill. Dependency setup and local verification may execute repository scripts in the temp clone. Preserve existing mutation routes, but never allow copied `.env*`, credential, key, or secret-like files to be committed. |
| Env files | Copy gitignored `.env*` only from invoking or nested git roots whose GitHub origin matches target `OWNER/REPO`; record nonmatching roots as skipped. Step 02 artifacts expose copied targets as typed `envCopiedFiles`; path fields are audit evidence. Re-discover target repo docs from the temp clone after checkout; use invocation docs only when origin evidence matches or target docs are unavailable. |
| Default review | Code-changing PRs default to the broad PR review skill unless a higher-priority state/comment/health route applies; explicit auto-fix routes to `super-review-auto-fix` after those higher-priority gates. Failed or pending required/unknown checks block publish/approval/merge readiness and failed checks route to health blockers before normal review unless the branch records why review remains safe. Merge-conflicted PRs route through local rebase/conflict resolution plus the iterative review skill before review or publish claims, unless the PR is very large and conflict resolution is not required to produce a split plan. Pushing the validated rebased head is not default; it requires explicit push intent or the named `conflict-auto-push` policy. Sensitive code surfaces expand the super-review scope; they do not replace it. |
| Two-axis code review | Every route that invokes the broad PR review skill or the iterative review skill for a behavior-changing diff must consume the axis-complete handoff in the iterative review skill's Standards/Spec contract, summarized in [docs/downstream-contracts.md](docs/downstream-contracts.md). First select one target mode: `committed`, `working-tree`, or `mixed`. For `committed`, resolve the fixed point and prove a non-empty three-dot diff. For `working-tree`, pin `HEAD` and capture staged and unstaged diffs plus the exact bytes of every in-scope untracked path, or record each path's explicit exclusion reason; a three-dot diff is not required. For `mixed`, capture both committed and working-tree parts under one identity, with separate part digests and one combined digest; both intended parts must be non-empty. Before reviewer work, dispatch independent Standards and Spec passes in parallel only when an authoritative Spec exists. When no Spec exists, do not dispatch a Spec reviewer or assign a Spec reviewer ID; record retrieval attempts in a separate unavailable artifact with `no spec available`, zero findings, `NOT_ASSESSED`, and `worst=unavailable`. Preserve separate reports, reviewer IDs, counts, verdicts, and worst-per-axis summaries without reranking. The iterative review skill owns the full mechanics; this router only requires and forwards its evidence. |
| Two-axis applicability | Apply the axis contract to `never-reviewed`, `super-review`, `super-review-auto-fix`, the broad leg of `comment-review-then-super-review` and `specialized-then-super-review`, `comment-fix` final review, conflict-rebase iterative review, batch sufficiency review, and code-oriented stacked pre-merge review. Keep comment-only/comment verification, `recheck-comments`, docs-only `plan-review`/`plan-review-escalated`, and explicit specialist-only `specialized-review` on their existing narrow contracts; any broad code-review continuation inherits the axes. |
| Implementation quality | For any temp-clone edit, apply the coding-standards skill: fix root cause, keep the change surgical, avoid speculative rewrites, and verify the behavior or exact blocker. Before the first edit, record a change budget with the original user/PR intent, smallest behavior change, expected file set, required verification, and explicit non-goals. Reviewer, second-reviewer, and iterative review findings are inputs to that budget, not automatic permission to expand it; P2/quality hardening outside the budget is report-only unless the user expands scope. |
| Bot-review priority | When latest or bottom PR activity includes unresolved automated review comments, or the user names bot reviews/comments to verify or address, route to `comment-fix` verification before broad review. Broad review can run only after verified bot comments are fixed, rejected, stale, or blocked. |
| Implementation overlay | Any route that edits code, docs, tests, config, generated artifacts, dependencies, conflict resolutions, or otherwise implements a fix runs by default through the second-reviewer skill before the first edit. Let that skill choose review cadence and reviewer backend unless the user supplied them. A user request that names `pr-process` with the second-reviewer skill, or any branch that invokes the overlay by this default, authorizes read-only second-reviewer/iterative review reviewer subagents. The selected `pr-process` branch remains executor and owns lifecycle, validation, commits, side-effect permissions, and change-budget decisions; the overlay adds non-editing review evidence and grants no push/post/merge/deploy/scope-expansion permission. Applies to `comment-fix`, `health-fix`, `rebase-and-reverify-fixes`, `rebase-resolve-conflict`, `super-review-auto-fix`, and any future fix/implementation route. |
| Subagents | Prefer clean-context subagents and assume subagent tooling exists. Invoking `pr-process` with the second-reviewer skill, or entering a branch that invokes that overlay by default, is authorization for read-only reviewer subagents; it is not authorization for implementation delegation or side effects. If no subagent spawn tool is visible, use tool discovery such as `tool_search` for `subagent` or `multi-agent` before any fallback. If discovered spawn is blocked by a concrete higher-priority runtime/policy error and the downstream skill supports isolated main-thread fallback (the broad PR review skill or the iterative review skill), preserve the same review domains and record the exact blocker plus `subagents: blocked`; otherwise stop with the exact blocker. Comment verification may use isolated main-thread packets only when each packet remains independent and the final ledger records the fallback; otherwise stop with the exact blocker. |
| Side effects | Default final output is a report. Commit only in the temp clone. Push, approve, request changes, merge, post, or otherwise update PR status only when a structured `sideEffectAuthorization` marks that action `requested`; `denied` and `ambiguous` actions fail closed. The stacked terminal merge ledger is structured authorization for its route: concrete stacked PR processing requests mark needed rebase/conflict-resolution, push/read-back, retarget, and merge actions as requested without a second permission prompt, while explicit denials still block. Every other branch with requested, denied, or ambiguous side effects must hand off to `steps/side-effects/01-consume-requested-side-effects.md`; the terminal `side-effects-plan.json` records each action as completed, delegated-ready, blocked, denied, or not applicable with evidence. Rechecked authenticated-user review threads in `recheck-comments` are resolved by default once validated `addressed`/`stale`; before resolving, add a thread reply explaining the current-head evidence. A user request to verify/address/fix bot comments authorizes resolving only addressed automated review threads after the implementation is pushed to the PR head and read-back passes. |
| Head lineage | Preserve `pr-process.head-lineage.v1`: original Step 01 head, checked-out temp-clone head, current remote head, local post-fix head, pushed head, and read-back head. Clone setup, comments, commits, pushes, posting packets, and thread resolution must fail closed or rerun Step 01 when head transitions are unexplained. After every temp-clone commit, read `git status --short`; if hooks or repo checks leave tracked changes, record exact paths and either adopt them in a separate justified commit or report the dirty post-commit blocker before any push/readiness claim. |
| Comment handling | Treat CodeRabbit, Augment, and similar automated comments and top-level review bodies as potentially relevant. Exclude exact generated no-op automation notices such as AWS CloudFormation GitSync "change set contains no changes" issue comments before material-comment routing. Dedupe only equivalent claims with the same path, line/side, commit context, and behavior; verify before any fix. |
| Automated thread cleanup | In `comment-fix`, preserve review-thread IDs for automated comments. Actor metadata, not username substrings, controls automated cleanup eligibility; unknown actors are not auto-resolvable. After final review is clean and the fix commit is pushed, resolve bot review threads mapped to `fixed`, `stale`, or `rejected`; never resolve `verified`/unfixed, `blocked`, human, unknown, or unmapped threads. |
| Public review text | `pr-process` only hands off validated current-head findings. The review-posting skill owns posting and applies the plain-wording skill to strip generic AI phrasing while preserving technical meaning. |
| Completeness | Every unique material comment becomes `fixed`, `verified/outstanding`, `stale`, `rejected`, or `blocked`; every blocker includes exact missing context/tool/env. |
| Large PRs | For very large PRs, prioritize a split plan and review strategy over serious code review. |
| Validation gates | When a step names a validation file, do not advance until that current-step validation passes or is blocked. Branch-local terminal reports must disclose unconsumed side-effect authorization, stale head lineage, setup-induced commit blockers, dirty post-commit hook output, and downstream adapter gaps. |
| Batch super-review auto-fix | Batch requests are orchestration-only: use the goal feature (`create_goal`, `get_goal`, `update_goal`) to track the batch, process one PR at a time through the ordinary single-PR route, resolve base conflicts before review, run `super-review-auto-fix` with the same change-budget gate as a single PR, push only validated conflict-resolution or in-budget auto-fix commits when push is explicitly requested, then use the iterative review skill as the sufficiency gate before moving to the next PR. Sufficiency can request another iteration only for in-budget findings or verified P0/P1 regressions; over-budget P2/quality findings remain handoff. Do not use this route for plain "stacked PRs" plus a concrete ordered list unless the user asks for review/auto-fix/sufficiency instead of stack landing. If goal tools are unavailable, stop before PR mutation with the exact blocker. |
| Stacked terminal merge | Concrete stacked PR processing and explicit close/merge stack requests are review-before-merge side-effect routes. Use source-truth PR metadata, a fresh temp clone, head-lineage/read-back evidence, bottom-up stack order, conflict resolution/rebase as needed, force-with-lease only for rebasing upper PRs after lower squash merges, the broad PR review skill on each listed PR's exact merge candidate head before merge, no branch deletion unless explicit, and a terminal `pr-process.stacked-terminal-merge.v1` side-effects plan. Do not merge a stack PR when its current/rebased head has not been through the broad PR review skill, when the review produces unresolved material findings, or when required clean-context reviewer spawn is blocked after discovery. |

## Script Protocol

Use `scripts/` for deterministic command-heavy work. Treat script JSON as the first artifact, not as unquestionable truth.

| Script result | Agent duty |
|---|---|
| passes with expected JSON | Use the artifact, summarize script purpose/output, continue. |
| fails with exact blocker | Read the script and command log, decide whether the failure is repo/auth/env reality or script weakness, then report exact blocker. |
| missing fields / narrow output / bad contract | Read and repair the script or write a local temp replacement in the run artifact area, rerun, then report what was wrong and propose a durable skill/script fix. Edit installed skill scripts mid-run only when the user asked to maintain this skill; otherwise record the durable fix and apply it in the Terminal Self-Heal step, which edits this skill without asking. |
| script does not fit the PR goal | Adapt. Use source truth manually if needed, but explain the script mismatch and the safer route. |

No strict obedience to script internals: the PR goal controls. Scripts exist to make common paths reliable and auditable.

## Final Report Contract

Every terminal path reports:

- `PR`: owner/repo, number, base, head, PR state, review decision.
- `Route`: selected route, downstream dispatch if any, and why.
- `Worktree`: temp clone path or `none`, plus setup result when applicable.
- `Change budget`: original intent, smallest accepted behavior change, files in budget, non-goals, and any reviewer findings kept report-only as scope expansion.
- `Ledger`: material comment counts by status when comments were in scope.
- `Verification`: commands/checks run, pass/fail/blocker.
- `Two-axis review`, when applicable: target mode plus the matching immutable identity proof (`committed` fixed point/non-empty three-dot diff, `working-tree` pinned `HEAD`/staged-unstaged-exact-byte capture, or `mixed` proof of both parts); separate Standards and Spec reports, reviewer IDs only for dispatched axes, counts, verdicts, and no-reranking summary; explicit Spec-unavailable artifact with `no spec available`, zero findings, `NOT_ASSESSED`, and `worst=unavailable` when needed.
- `Second-reviewer overlay`: mode/backend, review cadence, review evidence, or `none` for read-only/report-only routes.
- `Side effects`: `none requested`, `pending push`, completed push/post/thread actions, or blocked actions with exact reason.
- `Postable findings handoff`: reviewer-facing findings ready for the review-posting skill, or `none`.
- `Post-review auto-fix handoff`: validated findings that can be fixed in a later explicit fix path, or `none`.
- `Publish readiness`: push/merge/post/thread-resolution readiness, required explicit approvals, and blockers.
- `Head lineage`: original, checked-out, current remote, local post-fix, pushed, and read-back heads when any clone/mutation path ran.
- `Side-effect consumption`: every requested/denied/ambiguous action and its terminal status from `pr-process.side-effects-plan.v1`.
- `Batch ledger`, for batch routes only: goal status, per-PR original/final heads, conflict status, super-review-auto-fix iterations, iterative review sufficiency result, pushes/read-backs, validation, and blockers.
- `Stacked terminal merge ledger`, for stacked merge routes only: superseded PR close read-back, per-stack PR original/rebased/merged heads, per-PR broad PR review evidence and terminal decision, retargeting, pushes/read-backs, merge commits, validation, denied side effects, and final base read-back.

## Companion Skills

These are roles, not bundled files. Any skill that does the job described can fill the role. If a selected route needs a role that nothing fills, use that step's documented fallback; if it has none, report the missing role as the blocker.

| Role | What it does | Used by |
|---|---|---|
| Broad PR review skill | Reviews the whole PR across several domains with independent reviewers and returns validated findings, as structured JSON when fixes will follow. | `super-review` routes, stacked merges, post-fix continuations |
| Iterative review skill | Reviews a diff with clean-context reviewers, repeats after each fix batch, and stops when no `P0`/`P1` finding remains. Reports Standards and Spec findings separately. | every fix route, conflict resolution, batch sufficiency, escalated plan review |
| Second-reviewer skill | Runs a read-only reviewer alongside the implementer from before the first edit, and provides a gate check before commit. | every route that edits files |
| Structural review skill | Looks only at maintainability: needless complexity, poor boundaries, over-engineering. | `recheck-comments` |
| Coding-standards skill | Keeps edits root-cause, small, and verified. | every route that edits files |
| Plan-validation skill | Scores a written plan against a rubric and checks its commands and gates. | `plan-review` routes |
| Review-posting skill | Owns every public review: anchors, duplicate checks, approve, and request changes. | side-effects step |
| Plain-wording skill | Removes generic AI phrasing from public text without changing its technical meaning. | review-posting skill |
| Comment-classification skill (optional) | Labels comments by materiality, topic, and whether the claim can be settled without reading code. | Step 01, `comment-fix` |

## Stop Conditions

- Approved PR: stop after source-truth metadata confirms approval.
- Closed or merged PR: stop or report the exact state. Draft PRs stop unless explicit draft-review/auto-fix intent or self-authorship selects a clone/review path.
- Very large PR: stop after a split-plan report unless the user explicitly asks for a scoped follow-up.
- Planning-docs-only PR: use `plan-review` unless the user explicitly asks for `super-review`.
- Clearly trivial non-code PR: report the lightweight route only when the evidence shows no code, schema, config, dependency, CI, release, or generated behavior change.
- Missing PR identity or inaccessible PR: stop with exact missing input or `gh` error.
- Required clean-context reviewer spawn blocked after discovery and no branch-approved isolated fallback exists: stop before the affected review path.
- Unsafe GitHub side effect requested implicitly: stop and ask for explicit approval. Local temp-clone rebase/conflict resolution is allowed by default for source-truth merge conflicts; the follow-up push/read-back runs only when the user explicitly asks for push or names the `conflict-auto-push` policy.
