# How pr-process Evolved

This history is condensed from the maintenance log and git history of the private version. Repository names, PR numbers, and session IDs have been removed.

## Where it started

The skill began on 2 June 2026 as a short request:

> When provided with a PR, split the decision based on whether the PR has ever been reviewed or not. If it has reviews and comments, go through the comments, verify them with clean-context subagents, and address all the ones that are verified. After addressing, run a review loop to verify the implementation, then commit. If it has no reviews, run a broad review.

Two ideas in that request still hold the skill together. The state of the PR decides the work, and a review comment is a claim to verify, not an instruction to follow.

## From one prompt to a router

| | First committed version (4 June 2026) | This release |
|---|---|---|
| Step files | 21 | 45 |
| Validation files | 11 | 38 |
| Scripts, excluding tests | 0 | 20 |
| Automated tests | 0 | 180 |

The private version went through 62 commits between June and December 2026. Most rules came from a real run that went wrong. The maintenance log ties them to more than 30 pull requests.

## Timeline

### Early June: split by route
The skill was written for one repository. Within a day it had separate routes for approved, unreviewed, and commented PRs, and the repository-specific assumptions were gone. Agents were told to open only the files for the chosen route.

### 5 June: scripts take over the mechanical work
Fetching PR state, cloning, committing, pushing, and resolving threads moved from prose into scripts that emit JSON. The agent kept the judgment. The scripts kept the record.

### Mid June: routing becomes a fixed artifact
Step 01 began writing a route plan that later steps consume and may not quietly reinterpret. Requested, denied, and ambiguous side effects became explicit fields.

### Late June: real repositories push back

| What went wrong | Rule that followed |
|---|---|
| Env files from an unrelated checkout were copied into a PR clone. | Copy env files only when the source repository matches the PR's repository. |
| GitHub refused to return a very large diff. | Record the refusal, fall back to the files API, and never claim the full diff was reviewed. |
| A split plan ignored the author's reason for keeping a large PR together. | Always read the PR body first. |
| Merge conflicts ended in a report instead of an attempt. | Rebase locally, then review the rebased head. |
| Conflict fixes were pushed by default. This was reversed the same day. | Pushing needs explicit intent or a named policy. |
| A stack of PRs was merged without a review of each one. | Every PR in a stack is reviewed at the exact head that will merge. |

### July: controlling scope and evidence

| What went wrong | Rule that followed |
|---|---|
| Reviewer findings kept enlarging one fix across repeated runs. | Write a change budget before editing. Findings outside it are reported, not fixed. |
| The budget was once saved only after the first edit. | Stop if the budget was not saved before editing began. |
| A commit hook changed a lockfile after validation. | Check the working tree again after every commit. |
| Two reviewers inspected the wrong checkout. | Every review packet names the exact path, base, and head, and reviewers reject a mismatch. |
| The base branch could move between planning and running a rebase. | Compare the base again and stop if it changed. |

### August to October: refinement
- Broad reviews split into two independent questions: does the change follow the repository's standards, and does it do what the spec asked? This adapts Matt Pocock's two-axis code review approach.
- Every run began ending with a self-check. If the skill misled the agent, the agent backs the skill up, fixes it, and reports the change.
- Pushes that touch GitHub workflow files began failing early, with a remedy, when the token lacks permission.

## What changed for this release

- Companion skills are described by the job they do, not by private names.
- Private repository names, usernames, and paths are gone.
- The exception for one maintainer's own draft PRs now applies to whoever is authenticated with GitHub.
- Side effects need explicit user authorization. The private version's workstation-wide consent policy is not included.
- The private comment classifier is not bundled. That role is optional.
- Any custom GitHub CLI set through `PR_PROCESS_GH_COMMAND` now uses plain `git` for cloning and reading PR heads.
