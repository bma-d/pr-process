#!/usr/bin/env python3
"""Resolve GitHub PR state for the pr-process skill.

Output contract:
- writes <out-dir>/pr-state.json
- writes <out-dir>/pr-diff.patch when available
- prints a compact human summary
- exits non-zero only when PR identity/source-truth retrieval is blocked
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from pr_process_common import collect_comments, dedupe_comments, own_recheck
from pr_process_routing import (
    SENSITIVE_PATTERNS,
    build_route_plan,
    classify_plan_paths,
    classify_review_scope,
    classify_route,
    is_health_blocked,
    normalize_intent,
)


VIEW_FIELDS = ",".join(
    [
        "number",
        "title",
        "body",
        "url",
        "updatedAt",
        "state",
        "isDraft",
        "baseRefName",
        "baseRefOid",
        "headRefName",
        "headRefOid",
        "headRepository",
        "headRepositoryOwner",
        "isCrossRepository",
        "maintainerCanModify",
        "author",
        "reviewDecision",
        "reviews",
        "comments",
        "changedFiles",
        "additions",
        "deletions",
        "mergeable",
        "mergeStateStatus",
        "statusCheckRollup",
    ]
)


def pr_body_evidence(view: dict[str, Any]) -> dict[str, Any]:
    body = str(view.get("body") or "")
    return {
        "present": bool(body.strip()),
        "length": len(body),
        "lineCount": len(body.splitlines()) if body else 0,
    }


def normalize_check_rollup(checks: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    failing: list[dict[str, Any]] = []
    pending: list[dict[str, Any]] = []
    required: list[dict[str, Any]] = []
    for check in checks:
        if not isinstance(check, dict):
            continue
        state = str(check.get("status") or check.get("state") or "").upper()
        conclusion = str(check.get("conclusion") or "").upper()
        required_flag = bool(check.get("isRequired") or check.get("required") or check.get("requiredByBranchProtection"))
        if required_flag:
            required.append(check)
        if conclusion in {"FAILURE", "FAILED", "ERROR", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED"}:
            failing.append(check)
        elif state in {"PENDING", "QUEUED", "IN_PROGRESS", "WAITING", "EXPECTED", "REQUESTED"} or not conclusion:
            pending.append(check)
    return {"failing": failing, "pending": pending, "required": required}


def approval_freshness(reviews: list[dict[str, Any]], commits: list[dict[str, Any]], head_sha: str | None) -> dict[str, Any]:
    approvals = [
        review
        for review in reviews
        if isinstance(review, dict)
        and str(review.get("state") or "").upper() == "APPROVED"
        and not (review.get("dismissedAt") or review.get("dismissed_at"))
    ]
    if not approvals:
        return {"approved": False, "fresh": False, "latestApprovalCommit": None, "commitsAfterApproval": []}

    def submitted_at(review: dict[str, Any]) -> str:
        return str(review.get("submitted_at") or review.get("submittedAt") or "")

    latest = sorted(approvals, key=submitted_at)[-1]
    approval_commit = latest.get("commit_id") or latest.get("commitId")
    commit_shas = [row.get("sha") for row in commits if isinstance(row, dict) and row.get("sha")]
    commits_after: list[str] = []
    if approval_commit in commit_shas:
        idx = commit_shas.index(approval_commit)
        commits_after = [str(sha) for sha in commit_shas[idx + 1 :]]
    fresh = bool(head_sha and approval_commit == head_sha and not commits_after)
    return {
        "approved": True,
        "fresh": fresh,
        "latestApprovalCommit": approval_commit,
        "latestApprovalSubmittedAt": submitted_at(latest),
        "commitsAfterApproval": commits_after,
    }


def run(cmd: list[str], cwd: Path, required: bool = False) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True)
    item = {
        "cmd": cmd,
        "cwd": str(cwd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "ok": proc.returncode == 0,
    }
    if required and proc.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)} failed: {proc.stderr.strip() or proc.stdout.strip()}")
    return item


def gh_base_command() -> list[str]:
    return shlex.split(os.environ.get("PR_PROCESS_GH_COMMAND", "gh"))


def gh_cmd(*args: str) -> list[str]:
    return [*gh_base_command(), *args]


def run_gh(args: list[str], cwd: Path, required: bool = False) -> dict[str, Any]:
    return run(gh_cmd(*args), cwd, required)


def command_contains(item: dict[str, Any], tokens: list[str]) -> bool:
    cmd = item.get("cmd") or []
    return any(cmd[idx : idx + len(tokens)] == tokens for idx in range(0, len(cmd) - len(tokens) + 1))


def json_contract_blocker(action: str, item: dict[str, Any]) -> str:
    configured = " ".join(gh_base_command())
    sample = (item.get("stdout") or item.get("stderr") or "").strip().replace("\n", " ")[:240]
    suffix = f"; output starts with: {sample!r}" if sample else ""
    return (
        f"{action} did not return JSON via PR_PROCESS_GH_COMMAND={configured!r}. "
        "Use a JSON-compatible GitHub command for Step 01 source-truth retrieval"
        f"{suffix}"
    )


def parse_json_command(item: dict[str, Any], fallback: Any) -> Any:
    if not item["ok"] or not item["stdout"].strip():
        return fallback
    try:
        return json.loads(item["stdout"])
    except json.JSONDecodeError:
        return fallback


def parse_pr_ref(raw: str) -> tuple[str | None, str | None, int | None]:
    raw = raw.strip()
    patterns = [
        r"github\.com/(?P<owner>[^/\s]+)/(?P<repo>[^/\s]+)/pull/(?P<num>\d+)",
        r"(?P<owner>[^/\s#]+)/(?P<repo>[^/\s#]+)#(?P<num>\d+)",
        r"(?:pull/|PR\s*|#)(?P<num>\d+)$",
        r"^(?P<num>\d+)$",
    ]
    for pat in patterns:
        m = re.search(pat, raw, re.I)
        if not m:
            continue
        owner = m.groupdict().get("owner")
        repo = m.groupdict().get("repo")
        if repo:
            repo = repo.removesuffix(".git")
        return owner, repo, int(m.group("num"))
    return None, None, None


def infer_owner_repo(cwd: Path, commands: list[dict[str, Any]]) -> tuple[str | None, str | None]:
    item = run_gh(["repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner"], cwd)
    commands.append(item)
    if item["ok"] and "/" in item["stdout"].strip():
        owner, repo = item["stdout"].strip().split("/", 1)
        return owner, repo

    item = run(["git", "remote", "get-url", "origin"], cwd)
    commands.append(item)
    remote = item["stdout"].strip()
    patterns = [
        r"github\.com[:/](?P<owner>[^/\s]+)/(?P<repo>[^/\s]+?)(?:\.git)?$",
        r"^(?P<owner>[^/\s]+)/(?P<repo>[^/\s]+?)(?:\.git)?$",
    ]
    for pat in patterns:
        m = re.search(pat, remote)
        if m:
            return m.group("owner"), m.group("repo")
    return None, None


def invoke_root(cwd: Path, commands: list[dict[str, Any]]) -> Path:
    item = run(["git", "rev-parse", "--show-toplevel"], cwd)
    commands.append(item)
    if item["ok"] and item["stdout"].strip():
        return Path(item["stdout"].strip())
    return cwd.resolve()


def docs_sources(root: Path) -> list[str]:
    candidates = [
        root / "AGENTS.md",
        root / "CLAUDE.md",
        root / ".agents",
        root / "docs",
        root / "README.md",
        root / "README",
    ]
    return sorted({str(p) for p in candidates if p.exists()})


def _flatten_paginated_json(data: Any) -> Any:
    if not isinstance(data, list):
        return data
    if all(isinstance(item, list) for item in data):
        flattened: list[Any] = []
        for page in data:
            flattened.extend(page)
        return flattened
    return data


def gh_api_json(path: str, cwd: Path, commands: list[dict[str, Any]]) -> Any:
    item = run_gh(["api", path, "--paginate", "--slurp"], cwd)
    commands.append(item)
    if not item["ok"] or not item["stdout"].strip():
        return None
    try:
        return _flatten_paginated_json(json.loads(item["stdout"]))
    except json.JSONDecodeError:
        return None


def is_diff_too_large(item: dict[str, Any]) -> bool:
    if item.get("ok"):
        return False
    text = f"{item.get('stderr') or ''}\n{item.get('stdout') or ''}".lower()
    return "pullrequest.diff too_large" in text or "diff exceeded the maximum number of files" in text


def gh_pr_files(owner: str, repo: str, num: int, cwd: Path, commands: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    files: list[dict[str, Any]] = []
    page = 1
    per_page = 100
    while True:
        item = run_gh(["api", f"repos/{owner}/{repo}/pulls/{num}/files?per_page={per_page}&page={page}"], cwd)
        commands.append(item)
        if not item["ok"] or not item["stdout"].strip():
            return None
        try:
            rows = json.loads(item["stdout"])
        except json.JSONDecodeError:
            return None
        if not isinstance(rows, list):
            return None
        files.extend([row for row in rows if isinstance(row, dict)])
        if len(rows) < per_page:
            break
        page += 1
    return files


def filenames_from_files_api(files: list[dict[str, Any]]) -> list[str]:
    return [str(row["filename"]) for row in files if row.get("filename")]


def changed_paths_from_sources(name_item: dict[str, Any], files_api_rows: list[dict[str, Any]]) -> list[str]:
    api_paths = filenames_from_files_api(files_api_rows)
    if api_paths:
        return api_paths
    if name_item["ok"]:
        return [p for p in name_item["stdout"].splitlines() if p.strip()]
    return []


def mergeability_unknown(view: dict[str, Any]) -> bool:
    return str(view.get("mergeable") or "").upper() == "UNKNOWN" or str(view.get("mergeStateStatus") or "").upper() == "UNKNOWN"


def gh_thread_comments(thread_id: str, cursor: str, cwd: Path, commands: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    query = """
query($id:ID!, $cursor:String) {
  node(id:$id) {
    ... on PullRequestReviewThread {
      comments(first:100, after:$cursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id
          databaseId
          url
          body
          createdAt
          author { __typename login }
          diffHunk
          path
          line
          originalLine
          commit { oid }
        }
      }
    }
  }
}
""".strip()
    comments: list[dict[str, Any]] = []
    next_cursor = cursor
    while True:
        cmd = [
            *gh_base_command(),
            "api",
            "graphql",
            "-F",
            f"id={thread_id}",
            "-f",
            f"cursor={next_cursor}",
            "-f",
            f"query={query}",
        ]
        item = run(cmd, cwd)
        commands.append(item)
        if not item["ok"] or not item["stdout"].strip():
            return None
        try:
            data = json.loads(item["stdout"])
        except json.JSONDecodeError:
            return None
        page = ((((data.get("data") or {}).get("node") or {}).get("comments") or {}))
        comments.extend([row for row in page.get("nodes") or [] if isinstance(row, dict)])
        info = page.get("pageInfo") or {}
        if not info.get("hasNextPage"):
            break
        next_cursor = info.get("endCursor") or ""
    return comments


def gh_review_threads(owner: str, repo: str, num: int, cwd: Path, commands: list[dict[str, Any]]) -> list[dict[str, Any]] | None:
    query = """
query($owner:String!, $repo:String!, $number:Int!, $cursor:String) {
  repository(owner:$owner, name:$repo) {
    pullRequest(number:$number) {
      reviewThreads(first:100, after:$cursor) {
        pageInfo { hasNextPage endCursor }
        nodes {
          id
          isResolved
          path
          line
          startLine
          originalLine
          comments(first:100) {
            pageInfo { hasNextPage endCursor }
            nodes {
              id
              databaseId
              url
              body
              createdAt
              author { __typename login }
              diffHunk
              path
              line
              originalLine
              commit { oid }
            }
          }
        }
      }
    }
  }
}
""".strip()
    threads: list[dict[str, Any]] = []
    cursor = ""
    while True:
        cmd = [
            *gh_base_command(),
            "api",
            "graphql",
            "-f",
            f"owner={owner}",
            "-f",
            f"repo={repo}",
            "-F",
            f"number={num}",
            "-f",
            f"cursor={cursor}",
            "-f",
            f"query={query}",
        ]
        item = run(cmd, cwd)
        commands.append(item)
        if not item["ok"] or not item["stdout"].strip():
            return None
        try:
            data = json.loads(item["stdout"])
        except json.JSONDecodeError:
            return None
        pr = (((data.get("data") or {}).get("repository") or {}).get("pullRequest") or {})
        page = pr.get("reviewThreads") or {}
        if not page:
            return None
        nodes = page.get("nodes") or []
        for thread in nodes:
            comments_page = thread.get("comments") or {}
            info = comments_page.get("pageInfo") or {}
            if info.get("hasNextPage") and thread.get("id"):
                extra = gh_thread_comments(str(thread["id"]), info.get("endCursor") or "", cwd, commands)
                if extra is None:
                    return None
                comments_page.setdefault("nodes", [])
                comments_page["nodes"].extend(extra)
        threads.extend(nodes)
        info = page.get("pageInfo") or {}
        if not item["ok"] or not info.get("hasNextPage"):
            break
        cursor = info.get("endCursor") or ""
    return threads


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pr", required=True, help="PR ref: owner/repo#1, URL, PR 1, pull/1, #1")
    parser.add_argument("--invoke-root", default=os.getcwd())
    parser.add_argument(
        "--intent",
        default="",
        help="Routing hints: comment-fix, comment-review-only, health-fix, rebase-resolve-conflict, resolve-threads, draft-review, super-review",
    )
    parser.add_argument("--out-dir", default="")
    args = parser.parse_args()

    cwd = Path(args.invoke_root).resolve()
    commands: list[dict[str, Any]] = []
    root = invoke_root(cwd, commands)
    out_dir = Path(args.out_dir).expanduser() if args.out_dir else Path(tempfile.mkdtemp(prefix="state-", dir=str(Path.home() / ".local/cache/pr-process")))
    out_dir.mkdir(parents=True, exist_ok=True)

    owner, repo, num = parse_pr_ref(args.pr)
    if not num:
        print(f"blocked: cannot parse PR ref {args.pr!r}", file=sys.stderr)
        return 2
    if not owner or not repo:
        owner, repo = infer_owner_repo(root, commands)
    if not owner or not repo:
        print("blocked: owner/repo not in input and inference failed", file=sys.stderr)
        return 2

    me_item = run_gh(["api", "user", "--jq", ".login"], root)
    commands.append(me_item)
    me = me_item["stdout"].strip() if me_item["ok"] else ""

    view_item = run_gh(["pr", "view", str(num), "--repo", f"{owner}/{repo}", "--json", VIEW_FIELDS], root, required=False)
    commands.append(view_item)
    view = parse_json_command(view_item, {})
    if not view:
        blocked = (
            json_contract_blocker("gh pr view source-truth retrieval", view_item)
            if view_item["ok"]
            else f"gh pr view failed for {owner}/{repo}#{num}"
        )
        state = {"ok": False, "blocked": blocked, "commands": commands}
        (out_dir / "pr-state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
        print(state["blocked"], file=sys.stderr)
        return 2
    mergeability_retried = False
    if mergeability_unknown(view):
        retry_item = run_gh(["pr", "view", str(num), "--repo", f"{owner}/{repo}", "--json", VIEW_FIELDS], root, required=False)
        commands.append(retry_item)
        retry_view = parse_json_command(retry_item, {})
        if retry_view:
            view = retry_view
            mergeability_retried = True

    files_api_rows = gh_pr_files(owner, repo, num, root, commands)
    if files_api_rows is None:
        state = {
            "contractVersion": "pr-process.resolve-state.v1",
            "ok": False,
            "blocked": "gh api PR files retrieval failed",
            "owner": owner,
            "repo": repo,
            "number": num,
            "ownerRepo": f"{owner}/{repo}",
            "commands": commands,
        }
        (out_dir / "pr-state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
        print(state["blocked"], file=sys.stderr)
        return 2

    name_item = run_gh(["pr", "diff", str(num), "--repo", f"{owner}/{repo}", "--name-only"], root)
    commands.append(name_item)
    diff_item = run_gh(["pr", "diff", str(num), "--repo", f"{owner}/{repo}"], root)
    commands.append(diff_item)
    diff_retrieval_blocked: dict[str, Any] | None = None
    if not name_item["ok"] or not diff_item["ok"]:
        if is_diff_too_large(name_item) or is_diff_too_large(diff_item):
            diff_retrieval_blocked = {
                "reason": "GitHub PR diff exceeded maximum file count; using already-collected pulls files API metadata",
                "nameOnlyError": name_item["stderr"].strip() or name_item["stdout"].strip(),
                "diffError": diff_item["stderr"].strip() or diff_item["stdout"].strip(),
                "filesApiCount": len(files_api_rows),
            }
        else:
            state = {
                "contractVersion": "pr-process.resolve-state.v1",
                "ok": False,
                "blocked": "gh pr diff source-truth retrieval failed",
                "owner": owner,
                "repo": repo,
                "number": num,
                "ownerRepo": f"{owner}/{repo}",
                "commands": commands,
            }
            (out_dir / "pr-state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
            print(state["blocked"], file=sys.stderr)
            return 2
    diff_path: Path | None = None
    if diff_item["ok"]:
        diff_path = out_dir / "pr-diff.patch"
        diff_path.write_text(diff_item["stdout"], encoding="utf-8")
    elif diff_retrieval_blocked:
        (out_dir / "pr-diff-unavailable.json").write_text(json.dumps(diff_retrieval_blocked, indent=2), encoding="utf-8")
    else:
        state = {
            "contractVersion": "pr-process.resolve-state.v1",
            "ok": False,
            "blocked": "gh pr diff source-truth retrieval failed",
            "owner": owner,
            "repo": repo,
            "number": num,
            "ownerRepo": f"{owner}/{repo}",
            "commands": commands,
        }
        (out_dir / "pr-state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
        print(state["blocked"], file=sys.stderr)
        return 2

    reviews = gh_api_json(f"repos/{owner}/{repo}/pulls/{num}/reviews", root, commands)
    review_comments = gh_api_json(f"repos/{owner}/{repo}/pulls/{num}/comments", root, commands)
    issue_comments = gh_api_json(f"repos/{owner}/{repo}/issues/{num}/comments", root, commands)
    commits = gh_api_json(f"repos/{owner}/{repo}/pulls/{num}/commits", root, commands)
    review_threads = gh_review_threads(owner, repo, num, root, commands)
    source_truth_failures = [
        item
        for item in commands
        if command_contains(item, ["api"]) and item is not me_item and not item.get("ok")
    ]
    if any(value is None for value in [reviews, review_comments, issue_comments, commits, review_threads]) or source_truth_failures:
        state = {
            "contractVersion": "pr-process.resolve-state.v1",
            "ok": False,
            "blocked": "gh api source-truth retrieval failed",
            "owner": owner,
            "repo": repo,
            "number": num,
            "ownerRepo": f"{owner}/{repo}",
            "commands": commands,
        }
        (out_dir / "pr-state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
        print(state["blocked"], file=sys.stderr)
        return 2

    changed_paths = changed_paths_from_sources(name_item, files_api_rows)
    changed_files = view.get("changedFiles") or len(changed_paths)
    additions = view.get("additions") or 0
    deletions = view.get("deletions") or 0
    sensitive = []
    for label, pattern in SENSITIVE_PATTERNS.items():
        matches = [p for p in changed_paths if pattern.search(p)]
        if matches:
            sensitive.append({"label": label, "paths": matches[:8], "count": len(matches)})
    merge_state = view.get("mergeStateStatus")
    mergeable = view.get("mergeable")
    checks = view.get("statusCheckRollup") or []
    check_rollup = normalize_check_rollup(checks)
    failing_checks = check_rollup["failing"]
    pending_checks = check_rollup["pending"]
    diff_lines = len(diff_item["stdout"].splitlines()) if diff_item["ok"] else 0
    review_blocked = bool(failing_checks) or str(mergeable or "").upper() in {"CONFLICTING", "UNKNOWN"} or str(merge_state or "").upper() in {"DIRTY", "UNKNOWN"}
    approval = approval_freshness(reviews, commits, view.get("headRefOid"))
    metrics = {
        "changedFiles": changed_files,
        "additions": additions,
        "deletions": deletions,
        "diffLineCount": diff_lines,
        "diffRetrievalBlocked": diff_retrieval_blocked,
        "filesApiCount": len(files_api_rows) if files_api_rows else None,
        "veryLarge": changed_files >= 150 or additions + deletions >= 8000 or diff_lines >= 20000,
        "mergeable": mergeable,
        "mergeStateStatus": merge_state,
        "mergeabilityRetried": mergeability_retried,
        "healthBlocked": is_health_blocked(mergeable, merge_state, failing_checks),
        "reviewBlocked": review_blocked,
        "failingChecks": failing_checks,
        "pendingChecks": pending_checks,
        "requiredChecks": check_rollup["required"],
        "checkStatus": check_rollup,
        "approvalFreshness": approval,
        "sensitiveSurfaces": sensitive,
        "planScope": classify_plan_paths(changed_paths),
        "reviewScope": classify_review_scope(changed_paths),
    }

    comments = collect_comments(review_comments, issue_comments, review_threads, reviews)
    deduped = dedupe_comments(comments)
    recheck = own_recheck(comments, me, commits, view.get("headRefOid"))
    route, downstream, reason = classify_route(view, metrics, deduped, recheck, args.intent, me)
    route_plan = build_route_plan(downstream, reason, normalize_intent(args.intent), deduped, me)
    dispatch = route_plan["initialDispatch"]

    state = {
        "contractVersion": "pr-process.resolve-state.v1",
        "ok": True,
        "owner": owner,
        "repo": repo,
        "number": num,
        "ownerRepo": f"{owner}/{repo}",
        "authenticatedUser": me,
        "invokeRoot": str(root),
        "docsSources": docs_sources(root),
        "outDir": str(out_dir),
        "diffPath": str(diff_path) if diff_path else None,
        "prBody": view.get("body") or "",
        "prBodyEvidence": pr_body_evidence(view),
        "changedFilesApi": files_api_rows,
        "route": route,
        "downstreamDispatch": dispatch,
        "routePlan": route_plan,
        "routeReason": reason,
        "view": view,
        "reviews": reviews,
        "reviewComments": review_comments,
        "issueComments": issue_comments,
        "reviewThreads": review_threads,
        "commits": commits,
        "changedPaths": changed_paths,
        "metrics": metrics,
        "materialComments": deduped,
        "ownRecheckLedger": recheck,
        "commands": commands,
    }
    state_path = out_dir / "pr-state.json"
    state_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    print(f"ok: {owner}/{repo}#{num}")
    print(f"artifact: {state_path}")
    print(f"route: {route}" + (f" -> {dispatch}" if dispatch else ""))
    print(f"reason: {reason}")
    print(f"size: files={changed_files} lines={additions + deletions} diff_lines={diff_lines}")
    print(f"comments: material={len(deduped)} own_recheck={len(recheck)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
