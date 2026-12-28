# pr-process

An agent skill that takes a GitHub pull request from "someone should look at this" to a verified outcome: a review, a fix, a split plan, a resolved conflict, or a merged stack.

> **This skill is not meant to be used by itself.** It is the orchestrator in a larger set of skills. It decides what a PR needs and in what order, then calls other skills to review code, fix it, and post the result. Those skills are not in this repository. Each is described by the job it does, so you can plug in your own.

## Why this skill is awesome

Ask an agent to "handle this PR" and it will usually skim the diff, believe every comment, fix more than you asked for, and tell you it is done. This skill is built to prevent each of those.

| A typical agent | With pr-process |
|---|---|
| Treats every PR the same way | Reads the PR's real state from GitHub and picks one of 21 routes |
| Does whatever a review comment says | Checks each comment against the current code first, then fixes only the ones that hold up |
| Turns a small fix into a rewrite | Writes a change budget before the first edit and reports anything outside it |
| Works in your checkout | Works in a separate clone and leaves your checkout alone |
| Reviews one version and pushes over another | Tracks the exact commit from first read to final push, and stops if it moves unexpectedly |
| Says "done" | Shows what it checked, what it changed, and what is still blocked |

Three things make that possible:

- **The agent only sees the steps it needs.** It opens one route, one step at a time, so instructions for other situations never compete for its attention.
- **Scripts handle facts and the agent handles judgment.** GitHub state, commits, and pushes go through 20 scripts, backed by 180 automated tests, that leave a JSON record.
- **It gets better from its own mistakes.** Most rules trace back to a real run that went wrong, and every run ends by checking whether the skill itself needs a fix.

It is also careful about what other people see. Pushing, posting, and merging need your authorization. Two cleanups are built in: rechecking your own comments can reply to and resolve your addressed threads, and asking to land a stack covers the pushes and merges that requires.

These strengths come from the design and from use on real PRs. We have not run a controlled benchmark against other approaches.

## The steps are the point

Most review prompts treat every PR the same way. This one first works out what state the PR is in, then follows only the path for that state.

```mermaid
flowchart TD
    A[Resolve PR state from GitHub] --> B{Which route?}
    B -->|approved, closed, someone else's draft| R[Report and stop]
    B -->|too large to review well| S[Plan a split]
    B -->|needs work| C[Create isolated clone]
    C --> D{Open only one branch}
    D --> E[Verify and fix comments]
    D --> F[Rebase and resolve conflicts]
    D --> G[Broad, specialist, or plan review]
    D --> H[Review, then auto-fix in scope]
    E --> V[Validate]
    F --> V
    G --> V
    H --> V
    V --> P[Do only the authorized side effects]
    P --> Z[Report and self-check]
```

Each step states what it may use, what is off limits, what it must produce, and which file comes next. Many steps also have a validation file that must pass before the agent moves on. Batches and stacks of PRs have their own entry points.

## Skills it works with

| It uses a skill that... | When |
|---|---|
| reviews a whole PR with several independent reviewers | the PR needs a broad review, or is about to merge in a stack |
| reviews a diff repeatedly until no serious finding remains | after any fix or conflict resolution |
| watches the implementer as a read-only second reviewer | before and during any edit |
| reviews only structure and maintainability | rechecking your own earlier comments |
| keeps edits small and aimed at the root cause | any edit |
| validates a written plan | the PR contains only planning documents |
| posts reviews, approvals, and change requests | you asked for something to be posted |
| rewrites public text in plain language | before posting |
| classifies review comments (optional) | sorting a long comment list |

[SKILL.md](SKILL.md#companion-skills) lists what each one must provide. [docs/downstream-contracts.md](docs/downstream-contracts.md) defines the data passed between them.

## How it came to be

It started in June 2026 as a one-paragraph request: if a PR has review comments, verify and fix the valid ones; if it has none, review it. Real PRs then exposed what that missed, including oversized diffs, moving branches, noisy bots, growing fixes, and stacks merged too early. Each failure became a route, a check, or a script.

Read the full story in [docs/evolution.md](docs/evolution.md).

## Try it

You need Python 3, Git, an authenticated [GitHub CLI](https://cli.github.com/), and an agent that supports `SKILL.md` skills and subagents.

1. Copy this folder into your agent's skills directory.
2. Match the roles in [SKILL.md](SKILL.md#companion-skills) to skills you have installed.
3. Ask for it by name, for example: `Use pr-process on owner/repo#42`.

Run the tests, which need no extra packages:

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
```

**Before you run it:** the skill treats PR code as trusted. It may install dependencies and run the repository's scripts, and it copies matching `.env*` files into the clone. Do not use it on PRs from people you do not trust. It may also edit its own files at the end of a run, after making a backup. To turn that off, change [steps/04-self-heal-proposal.md](steps/04-self-heal-proposal.md).

## What is in here

| Path | Contents |
|---|---|
| `SKILL.md` | Entry point, global rules, companion roles |
| `steps/` | The workflow, one folder per route |
| `validations/` | Checks that must pass between steps |
| `scripts/` | GitHub and Git helpers, with tests |
| `docs/` | History, maintainer rules, and data contracts |

## License

[MIT](LICENSE)
