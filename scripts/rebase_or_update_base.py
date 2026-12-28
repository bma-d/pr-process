#!/usr/bin/env python3
"""Plan or perform local rebase/update-base work in a temp clone."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any


def run(cmd: list[str], cwd: Path) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True)
    return {"cmd": cmd, "cwd": str(cwd), "returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr, "ok": proc.returncode == 0}


def current_sha(repo: Path) -> str:
    item = run(["git", "rev-parse", "HEAD"], repo)
    return item["stdout"].strip() if item["ok"] else ""


def conflict_files(repo: Path) -> list[str]:
    item = run(["git", "diff", "--name-only", "--diff-filter=U"], repo)
    return [line for line in item["stdout"].splitlines() if line.strip()] if item["ok"] else []


def rev_parse(repo: Path, ref: str) -> str:
    item = run(["git", "rev-parse", ref], repo)
    return item["stdout"].strip() if item["ok"] else ""


def build_artifact(repo: Path, operation: str, base_ref: str, execute: bool, original_pr_head_sha: str = "") -> dict[str, Any]:
    commands: list[dict[str, Any]] = []
    before = current_sha(repo)
    commands.append(run(["git", "fetch", "origin", base_ref], repo))
    fetched_base = rev_parse(repo, f"origin/{base_ref}")
    if execute:
        if operation == "rebase":
            commands.append(run(["git", "rebase", f"origin/{base_ref}"], repo))
        else:
            commands.append(run(["git", "merge", "--no-ff", "--no-commit", f"origin/{base_ref}"], repo))
    after = current_sha(repo)
    conflicts = conflict_files(repo)
    merge_worktree = execute and operation == "merge-base-update" and after == before and not conflicts
    return {
        "schemaVersion": "pr-process.rebase-update.v1",
        "ok": not conflicts and all(item.get("ok") for item in commands),
        "execute": execute,
        "operation": operation,
        "githubStateChanged": False,
        "originalPrHeadSha": original_pr_head_sha or before,
        "baseRef": base_ref,
        "fetchedBaseSha": fetched_base,
        "beforeHead": before,
        "localHeadAfterOperation": after,
        "localHead": after,
        "verifiedAgainst": "local-merge-worktree" if merge_worktree else "local-rebased-head" if execute else "plan-only",
        "conflictFiles": conflicts,
        "commands": commands,
        "sideEffectsExecuted": [],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--operation", choices=["rebase", "merge-base-update"], required=True)
    parser.add_argument("--base-ref", required=True)
    parser.add_argument("--original-pr-head-sha", default="")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    artifact = build_artifact(Path(args.repo).resolve(), args.operation, args.base_ref, args.execute, args.original_pr_head_sha)
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(artifact, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"ok: {artifact['ok']}")
    print(f"conflicts: {len(artifact['conflictFiles'])}")
    return 0 if artifact["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
