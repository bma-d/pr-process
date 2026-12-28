#!/usr/bin/env python3
"""Commit temp-clone changes with a Conventional Commit message."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path
from typing import Any


def run(cmd: list[str], cwd: Path) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True)
    return {"cmd": cmd, "cwd": str(cwd), "returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr, "ok": proc.returncode == 0}


CONVENTIONAL_RE = re.compile(r"^(feat|fix|refactor|build|ci|chore|docs|style|perf|test)(\([^)]+\))?: .+")
GENERATED_PATH_RE = re.compile(r"(^|/)(node_modules|coverage|dist|build|\.next|out)/")
SECRET_PATH_RE = re.compile(
    r"(^|/)(\.env[^/]*|.*\.(?:pem|key|p12|pfx)$|id_rsa$|id_ed25519$|credentials?(?:\.[^/]+)?$|secrets?(?:\.[^/]+)?$)",
    re.I,
)
TEST_PATH_RE = re.compile(
    r"(^|/)(tests?|specs?|__tests__)(/|$)|(^|/)(test_[^/]+|[^/]+_(test|spec))\.[^/]+$|\.(test|spec)\.[^/]+$",
    re.I,
)


def status_paths(status_output: str) -> list[str]:
    paths: list[str] = []
    for line in status_output.splitlines():
        value = line[3:].strip() if len(line) > 3 else line.strip()
        if " -> " in value:
            value = value.split(" -> ", 1)[1]
        if value:
            paths.append(value)
    return paths


def load_json(path: str) -> dict[str, Any]:
    return json.loads(Path(path).expanduser().read_text(encoding="utf-8")) if path else {}


def allowed_paths_from_json(path: str) -> list[str]:
    data = load_json(path)
    values: list[str] = []
    candidates = [data]
    if isinstance(data.get("artifacts"), dict):
        candidates.append(data["artifacts"])
    for candidate in candidates:
        for field in ("allowedPaths", "testPaths"):
            if isinstance(candidate.get(field), list):
                values.extend(str(item) for item in candidate[field] if item)
        for key in ("changedFiles", "resolvedConflictFiles"):
            for item in candidate.get(key) or []:
                if isinstance(item, str):
                    values.append(item)
                elif isinstance(item, dict):
                    value = item.get("path") or item.get("file")
                    if value:
                        values.append(str(value))
    for key in ("items", "fixGroups", "findings"):
        for item in data.get(key) or []:
            if isinstance(item, dict):
                value = item.get("path") or item.get("file")
                if value:
                    values.append(str(value))
                for file_value in item.get("files") or []:
                    if file_value:
                        values.append(str(file_value))
                for test_value in item.get("testPaths") or []:
                    if test_value:
                        values.append(str(test_value))
    return sorted(set(values))


def test_paths_from_json(path: str) -> list[str]:
    data = load_json(path)
    values: list[str] = []
    candidates = [data]
    if isinstance(data.get("artifacts"), dict):
        candidates.append(data["artifacts"])
    for candidate in candidates:
        if isinstance(candidate.get("testPaths"), list):
            values.extend(str(item) for item in candidate["testPaths"] if item)
    for key in ("items", "fixGroups", "findings"):
        for item in data.get(key) or []:
            if isinstance(item, dict):
                values.extend(str(value) for value in item.get("testPaths") or [] if value)
    return sorted(set(values))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--message", default="fix: address PR review feedback")
    parser.add_argument("--message-file", default="")
    parser.add_argument("--allow-generated", action="store_true")
    parser.add_argument("--allow-path", action="append", default=[], help="Relative path that may be staged for this commit; repeatable")
    parser.add_argument(
        "--allow-test-path",
        action="append",
        default=[],
        help="Supporting test path in the verified fix budget; repeatable and recorded separately",
    )
    parser.add_argument("--allowlist-json", default="", help="JSON artifact with allowedPaths/items/fixGroups/findings paths")
    parser.add_argument("--temp-clone-json", default="", help="temp-clone.json with setupBaseline.setupInducedChanges")
    parser.add_argument("--allow-setup-induced", action="store_true", help="Allow setup-induced paths only when explicitly adopted by the fix plan")
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    commands: list[dict[str, Any]] = []
    if args.message_file:
        args.message = Path(args.message_file).expanduser().read_text(encoding="utf-8").strip()
    before = run(["git", "rev-parse", "HEAD"], repo)
    commands.append(before)
    if not CONVENTIONAL_RE.match(args.message):
        result = {"contractVersion": "pr-process.commit-temp-changes.v1", "ok": False, "committed": False, "blocked": "commit message is not Conventional Commits format", "commands": commands}
        return write(result, args.out, repo, 1)
    status = run(["git", "status", "--short", "--untracked-files=all"], repo)
    commands.append(status)
    if not status["stdout"].strip():
        result = {"contractVersion": "pr-process.commit-temp-changes.v1", "ok": True, "committed": False, "reason": "no changes", "commands": commands}
        return write(result, args.out, repo, 0)
    generated_paths = [path for path in status_paths(status["stdout"]) if GENERATED_PATH_RE.search(path)]
    if generated_paths and not args.allow_generated:
        result = {"contractVersion": "pr-process.commit-temp-changes.v1", "ok": False, "committed": False, "blocked": "generated output present; rerun with --allow-generated only if intentional", "generatedPaths": generated_paths, "commands": commands}
        return write(result, args.out, repo, 1)
    secret_paths = [path for path in status_paths(status["stdout"]) if SECRET_PATH_RE.search(path)]
    if secret_paths:
        result = {
            "contractVersion": "pr-process.commit-temp-changes.v1",
            "ok": False,
            "committed": False,
            "blocked": "secret-like or copied environment files are present; remove them before committing",
            "secretLikePaths": secret_paths,
            "commands": commands,
        }
        return write(result, args.out, repo, 1)
    setup = load_json(args.temp_clone_json) if args.temp_clone_json else {}
    setup_induced = set(((setup.get("setupBaseline") or {}).get("setupInducedChanges") or []))
    current_paths = set(status_paths(status["stdout"]))
    setup_induced_present = sorted(setup_induced & current_paths)
    if setup_induced_present and not args.allow_setup_induced:
        result = {
            "contractVersion": "pr-process.commit-temp-changes.v1",
            "ok": False,
            "committed": False,
            "blocked": "setup-induced changes are present; adopt them explicitly before committing",
            "setupInducedPaths": setup_induced_present,
            "commands": commands,
        }
        return write(result, args.out, repo, 1)
    declared_test_paths = sorted(
        set(args.allow_test_path or [])
        | set(test_paths_from_json(args.allowlist_json) if args.allowlist_json else [])
    )
    invalid_test_paths = [path for path in declared_test_paths if not TEST_PATH_RE.search(path)]
    if invalid_test_paths:
        result = {
            "contractVersion": "pr-process.commit-temp-changes.v1",
            "ok": False,
            "committed": False,
            "blocked": "declared test paths do not match the test-path contract",
            "invalidTestPaths": invalid_test_paths,
            "testPaths": declared_test_paths,
            "commands": commands,
        }
        return write(result, args.out, repo, 1)
    allowed = sorted(
        set(args.allow_path or [])
        | set(allowed_paths_from_json(args.allowlist_json) if args.allowlist_json else [])
        | set(declared_test_paths)
    )
    if allowed:
        unexpected = sorted(path for path in current_paths if path not in allowed)
        if unexpected:
            result = {
                "contractVersion": "pr-process.commit-temp-changes.v1",
                "ok": False,
                "committed": False,
                "blocked": "working tree contains paths outside the commit allowlist",
                "unexpectedPaths": unexpected,
                "allowedPaths": allowed,
                "commands": commands,
            }
            return write(result, args.out, repo, 1)
        stage_paths = sorted(path for path in current_paths if path in allowed)
        if not stage_paths:
            result = {
                "contractVersion": "pr-process.commit-temp-changes.v1",
                "ok": True,
                "committed": False,
                "reason": "no allowlisted changes",
                "allowedPaths": allowed,
                "commands": commands,
            }
            return write(result, args.out, repo, 0)
        add = run(["git", "add", "--", *stage_paths], repo)
    else:
        add = run(["git", "add", "-A"], repo)
    if not add["ok"]:
        commands.append(add)
        result = {
            "contractVersion": "pr-process.commit-temp-changes.v1",
            "ok": False,
            "committed": False,
            "blocked": "git add failed",
            "commands": commands,
        }
        return write(result, args.out, repo, 1)
    staged_secret_scan = run(["git", "diff", "--cached", "--name-only"], repo)
    staged_secret_paths = [path for path in staged_secret_scan["stdout"].splitlines() if SECRET_PATH_RE.search(path)]
    if staged_secret_paths:
        reset_index = run(["git", "reset", "--"], repo)
        commands.extend([add, staged_secret_scan, reset_index])
        result = {
            "contractVersion": "pr-process.commit-temp-changes.v1",
            "ok": False,
            "committed": False,
            "blocked": "secret-like or copied environment files reached the index; remove them before committing",
            "secretLikePaths": staged_secret_paths,
            "commands": commands,
        }
        return write(result, args.out, repo, 1)
    diff_check = run(["git", "diff", "--cached", "--check"], repo)
    commands.extend([add, staged_secret_scan, diff_check])
    if not diff_check["ok"]:
        result = {"contractVersion": "pr-process.commit-temp-changes.v1", "ok": False, "committed": False, "blocked": "git diff --cached --check failed", "commands": commands}
        return write(result, args.out, repo, 1)
    staged = run(["git", "diff", "--cached", "--name-only"], repo)
    commit = run(["git", "commit", "-m", args.message], repo)
    rev = run(["git", "rev-parse", "HEAD"], repo)
    short_rev = run(["git", "rev-parse", "--short", "HEAD"], repo)
    post_commit_status = run(["git", "status", "--short", "--untracked-files=all"], repo)
    commands.extend([staged, commit, rev, short_rev, post_commit_status])
    post_commit_dirty_paths = status_paths(post_commit_status["stdout"]) if post_commit_status["ok"] else []
    commit_created = commit["ok"] and rev["ok"] and before["stdout"].strip() != rev["stdout"].strip()
    ok = add["ok"] and commit["ok"] and rev["ok"] and not post_commit_dirty_paths
    blocked = None
    if post_commit_dirty_paths:
        blocked = "post-commit hook left uncommitted changes; adopt and commit them or report exact paths"
    elif not ok:
        blocked = "commit failed"
    result = {
        "contractVersion": "pr-process.commit-temp-changes.v1",
        "ok": ok,
        "committed": commit_created,
        "beforeHead": before["stdout"].strip() if before["ok"] else None,
        "afterHead": rev["stdout"].strip() if commit_created else None,
        "commit": short_rev["stdout"].strip() if commit_created and short_rev["ok"] else None,
        "commitFull": rev["stdout"].strip() if commit_created else None,
        "stagedFiles": [line for line in staged["stdout"].splitlines() if line.strip()] if staged["ok"] else [],
        "postCommitClean": not post_commit_dirty_paths,
        "postCommitDirtyPaths": post_commit_dirty_paths,
        "allowlistMode": "explicit" if allowed else "all-status-paths",
        "allowedPaths": allowed,
        "testPaths": declared_test_paths,
        "blocked": blocked,
        "commands": commands,
    }
    return write(result, args.out, repo, 0 if ok else 1)


def write(result: dict[str, Any], out_arg: str, repo: Path, code: int) -> int:
    out = Path(out_arg).expanduser() if out_arg else repo.parent / "commit.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"ok: {result['ok']}")
    print(f"committed: {result.get('committed')}")
    if result.get("commit"):
        print(f"commit: {result['commit']}")
    if result.get("blocked"):
        print(f"blocked: {result['blocked']}")
    return code


if __name__ == "__main__":
    raise SystemExit(main())
