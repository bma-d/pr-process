#!/usr/bin/env python3
"""Push the temp-clone PR branch and confirm PR head read-back."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
from pathlib import Path
from typing import Any

WORKFLOW_DIR = ".github/workflows/"
WORKFLOW_SCOPE_REMEDY = "gh auth refresh -h github.com -s workflow"


def run(cmd: list[str], cwd: Path) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True)
    return {"cmd": cmd, "cwd": str(cwd), "returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr, "ok": proc.returncode == 0}


def load_state(path: str) -> dict[str, Any]:
    return json.loads(Path(path).expanduser().read_text(encoding="utf-8")) if path else {}


def state_owner_repo(state: dict[str, Any]) -> str:
    return state.get("ownerRepo") or (f"{state.get('owner')}/{state.get('repo')}" if state.get("owner") and state.get("repo") else "")


def expected_push_owner_repo(state: dict[str, Any], owner_repo: str) -> str:
    view = state.get("view") or {}
    if view.get("isCrossRepository"):
        head_owner = ((view.get("headRepositoryOwner") or {}).get("login")) or ""
        head_repo = ((view.get("headRepository") or {}).get("name")) or ""
        if head_owner and head_repo:
            return f"{head_owner}/{head_repo}"
    return owner_repo


def owner_repo_from_remote(url: str) -> str:
    text = (url or "").strip()
    patterns = [
        r"github\.com[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?$",
        r"https://github\.com/([^/\s]+)/([^/\s]+?)(?:\.git)?$",
    ]
    for pattern in patterns:
        match = re.search(pattern, text, re.I)
        if match:
            return f"{match.group(1)}/{match.group(2)}".lower()
    alias = re.match(r"^(?:ssh://)?(?:[^@/\s]+@)?([^:/\s]+)[:/]([^/\s]+)/([^/\s]+?)(?:\.git)?/?$", text)
    if alias and ssh_hostname(alias.group(1)) == "github.com":
        return f"{alias.group(2)}/{alias.group(3)}".lower()
    return ""


def ssh_hostname(alias: str) -> str:
    """Resolve an ssh_config Host alias (e.g. a per-account GitHub alias) to its HostName."""
    try:
        proc = subprocess.run(["ssh", "-G", alias], text=True, capture_output=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    for line in proc.stdout.splitlines():
        key, _, value = line.partition(" ")
        if key == "hostname":
            return value.strip().lower()
    return ""


def oauth_scopes(include_output: str) -> list[str] | None:
    """Scopes from `gh api --include` output; None when GitHub sent no X-OAuth-Scopes header."""
    for line in include_output.splitlines():
        if not line.strip():
            break
        name, _, value = line.partition(":")
        if name.strip().lower() == "x-oauth-scopes":
            return sorted(scope.strip() for scope in value.split(",") if scope.strip())
    return None


def workflow_scope_block(repo: Path, remote_url: str, old_head: str, commands: list[dict[str, Any]]) -> dict[str, Any] | None:
    """GitHub refuses (HTTP 403) an HTTPS push that writes .github/workflows/* unless the token
    has the `workflow` scope. SSH keys carry no OAuth scopes, so SSH remotes are exempt."""
    if not remote_url.lower().startswith("https://"):
        return None
    diff = run(["git", "diff", "--name-only", old_head, "HEAD"], repo)
    commands.append(diff)
    paths = sorted(path for path in diff["stdout"].splitlines() if path.startswith(WORKFLOW_DIR)) if diff["ok"] else None
    if paths == []:
        return None
    probe = run(["gh", "api", "--include", "user"], repo)
    commands.append({key: probe[key] for key in ("cmd", "cwd", "returncode", "stderr", "ok")})
    scopes = oauth_scopes(probe["stdout"]) if probe["ok"] else None
    if scopes is not None and "workflow" in scopes:
        return None
    changed = ", ".join(paths) if paths else f"files the local diff from {old_head} could not list"
    return {
        "workflowPaths": paths,
        "tokenScopes": scopes,
        "remedy": WORKFLOW_SCOPE_REMEDY,
        "blocked": f"HTTPS push writes {changed} under {WORKFLOW_DIR} but the gh token lacks the `workflow` scope "
        f"(scopes: {scopes}); GitHub would refuse it with HTTP 403. Run `{WORKFLOW_SCOPE_REMEDY}` or push over SSH.",
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--state-json", default="")
    parser.add_argument("--owner-repo", default="")
    parser.add_argument("--num", type=int)
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--branch", default="")
    parser.add_argument("--allow-cross-repo", action="store_true")
    parser.add_argument("--force-with-lease", action="store_true", help="Allow rewritten-history push guarded by the expected old PR head SHA")
    parser.add_argument("--expected-old-head", default="", help="Expected current PR head SHA before pushing")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--readback-retries", type=int, default=5)
    parser.add_argument("--readback-delay", type=float, default=1.5)
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    try:
        state = load_state(args.state_json)
    except (OSError, json.JSONDecodeError) as exc:
        repo = Path(args.repo).resolve()
        return write(args, repo, {"ok": False, "blocked": f"invalid state json: {exc}", "commands": []}, 1)
    view = state.get("view") or {}
    owner_repo = args.owner_repo or state_owner_repo(state)
    num = args.num or state.get("number")
    repo = Path(args.repo).resolve()
    commands: list[dict[str, Any]] = []
    status = run(["git", "status", "--short"], repo)
    head = run(["git", "rev-parse", "HEAD"], repo)
    branch_item = run(["git", "branch", "--show-current"], repo)
    local_branch = branch_item["stdout"].strip()
    branch = args.branch or view.get("headRefName") or local_branch
    remote_url_item = run(["git", "remote", "get-url", args.remote], repo)
    commands.extend([status, head, branch_item, remote_url_item])
    expected_remote = expected_push_owner_repo(state, owner_repo)
    actual_remote = owner_repo_from_remote(remote_url_item["stdout"].strip())
    context = {
        "dryRun": args.dry_run,
        "branch": branch,
        "localBranch": local_branch,
        "ownerRepo": owner_repo,
        "number": num,
        "remote": args.remote,
        "remoteUrl": remote_url_item["stdout"].strip(),
        "expectedRemoteOwnerRepo": expected_remote,
        "targetOwnerRepo": expected_remote or owner_repo,
        "targetBranch": branch,
        "isCrossRepository": bool(view.get("isCrossRepository")),
        "forceWithLease": bool(args.force_with_lease),
        "expectedOldHead": args.expected_old_head or view.get("headRefOid"),
    }
    if view.get("isCrossRepository"):
        if not args.allow_cross_repo or args.remote == "origin" or not args.branch:
            return write(args, repo, {"ok": False, **context, "blocked": "cross-repository PR push requires --allow-cross-repo with explicit non-origin remote and branch", "commands": commands}, 1)
    if not owner_repo or not num:
        return write(args, repo, {"ok": False, **context, "blocked": "owner/repo and PR number required for push/read-back", "commands": commands}, 1)
    if not branch:
        return write(args, repo, {"ok": False, **context, "blocked": "target branch is unknown", "commands": commands}, 1)
    if not remote_url_item["ok"]:
        return write(args, repo, {"ok": False, **context, "blocked": f"remote {args.remote} is unavailable", "commands": commands}, 1)
    if expected_remote and actual_remote != expected_remote.lower():
        return write(args, repo, {"ok": False, **context, "blocked": "remote URL does not match PR head repository", "commands": commands}, 1)
    if status["stdout"].strip():
        return write(args, repo, {"ok": False, **context, "blocked": "working tree has uncommitted changes", "commands": commands}, 1)
    expected_old = context["expectedOldHead"]
    pre_push_readback = run(["gh", "pr", "view", str(num), "--repo", owner_repo, "--json", "headRefOid", "--jq", ".headRefOid"], repo)
    commands.append(pre_push_readback)
    current_remote_head = pre_push_readback["stdout"].strip()
    if not pre_push_readback["ok"] or not current_remote_head:
        return write(args, repo, {"ok": False, **context, "blocked": "could not read PR head before push", "commands": commands}, 1)
    if expected_old and current_remote_head != expected_old:
        return write(args, repo, {"ok": False, **context, "currentRemoteHead": current_remote_head, "blocked": "PR head changed before push", "commands": commands}, 1)
    scope_block = workflow_scope_block(repo, context["remoteUrl"], current_remote_head, commands)
    if scope_block:
        return write(args, repo, {"ok": False, **context, **scope_block, "commands": commands}, 1)
    push_cmd = ["git", "push"]
    if args.dry_run:
        push_cmd.append("--dry-run")
    if args.force_with_lease:
        if not expected_old:
            return write(args, repo, {"ok": False, **context, "blocked": "--force-with-lease requires expected old PR head", "commands": commands}, 1)
        push_cmd.append(f"--force-with-lease={branch}:{expected_old}")
    push_cmd.extend([args.remote, f"HEAD:{branch}"])
    push = run(push_cmd, repo)
    commands.append(push)
    if not push["ok"]:
        return write(args, repo, {"ok": False, **context, "blocked": "git push failed", "commands": commands}, 1)
    if args.dry_run:
        lineage = {
            "schemaVersion": "pr-process.head-lineage.v1",
            "originalHeadSha": view.get("headRefOid") or None,
            "currentRemoteHeadSha": current_remote_head,
            "localPostFixHeadSha": head["stdout"].strip() if head["ok"] else None,
            "pushedHeadSha": None,
            "readBackHeadSha": None,
            "transition": "dry-run-push",
        }
        result = {
            "contractVersion": "pr-process.push-pr-head.v1",
            "ok": True,
            **context,
            "dryRun": True,
            "pushedCommit": head["stdout"].strip(),
            "prHeadAfterPush": None,
            "botThreadCleanupEligible": False,
            "ciMergeabilityReadbackPending": True,
            "headLineage": lineage,
            "blocked": None,
            "commands": commands,
        }
        return write(args, repo, result, 0)
    pushed = head["stdout"].strip()
    readback, pr_head = read_pr_head_with_retry(repo, num, owner_repo, pushed, max(1, args.readback_retries), max(0.0, args.readback_delay), commands)
    ok = readback["ok"] and pushed == pr_head
    result = {
        "contractVersion": "pr-process.push-pr-head.v1",
        "ok": ok,
        **context,
        "dryRun": False,
        "pushedCommit": pushed,
        "prHeadAfterPush": pr_head,
        "botThreadCleanupEligible": ok,
        "ciMergeabilityReadbackPending": True,
        "headLineage": {
            "schemaVersion": "pr-process.head-lineage.v1",
            "originalHeadSha": view.get("headRefOid") or None,
            "currentRemoteHeadSha": current_remote_head,
            "localPostFixHeadSha": pushed,
            "pushedHeadSha": pushed,
            "readBackHeadSha": pr_head,
            "transition": "pushed" if ok else "push-readback-mismatch",
        },
        "blocked": None if ok else "PR head read-back did not match pushed commit",
        "commands": commands,
    }
    return write(args, repo, result, 0 if ok else 1)


def read_pr_head_with_retry(repo: Path, num: int, owner_repo: str, pushed: str, retries: int, delay: float, commands: list[dict[str, Any]]) -> tuple[dict[str, Any], str]:
    last: dict[str, Any] = {}
    pr_head = ""
    for attempt in range(1, retries + 1):
        readback = run(["gh", "pr", "view", str(num), "--repo", owner_repo, "--json", "headRefOid", "--jq", ".headRefOid"], repo)
        readback["attempt"] = attempt
        commands.append(readback)
        last = readback
        pr_head = readback["stdout"].strip()
        if readback["ok"] and pr_head == pushed:
            break
        if attempt < retries and delay:
            time.sleep(delay)
    return last, pr_head


def write(args: argparse.Namespace, repo: Path, result: dict[str, Any], code: int) -> int:
    out = Path(args.out).expanduser() if args.out else repo.parent / "push.json"
    result.setdefault("contractVersion", "pr-process.push-pr-head.v1")
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"ok: {result['ok']}")
    if result.get("pushedCommit"):
        label = "dry_run_commit" if result.get("dryRun") else "pushed"
        print(f"{label}: {result['pushedCommit']}")
    if result.get("prHeadAfterPush"):
        print(f"pr_head: {result['prHeadAfterPush']}")
    if result.get("blocked"):
        print(f"blocked: {result['blocked']}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
