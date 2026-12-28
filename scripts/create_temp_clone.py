#!/usr/bin/env python3
"""Create a temp PR clone, copy gitignored env files, install dependencies."""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

ENV_SKIP_REPO_MISMATCH = "source repo does not match target owner/repo"
PNPM_IGNORED_BUILDS_ERROR = "[ERR_PNPM_IGNORED_BUILDS]"
PNPM_WORKSPACE_FILE = "pnpm-workspace.yaml"


def run(cmd: list[str], cwd: Path | None = None) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, text=True, capture_output=True)
    return {
        "cmd": cmd,
        "cwd": str(cwd) if cwd else None,
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "ok": proc.returncode == 0,
    }


def gh_base_command() -> list[str]:
    return shlex.split(os.environ.get("PR_PROCESS_GH_COMMAND", "gh"))


def github_backend() -> str:
    return "gh" if Path(gh_base_command()[-1]).name == "gh" else "custom"


def gh_cmd(*args: str) -> list[str]:
    return [*gh_base_command(), *args]


def safe_name(value: str) -> str:
    return "".join(c if c.isalnum() or c in "._-" else "-" for c in value)


def load_state(path: str) -> dict[str, Any]:
    return json.loads(Path(path).expanduser().read_text(encoding="utf-8")) if path else {}


def current_status(root: Path) -> dict[str, Any]:
    top = run(["git", "rev-parse", "--show-toplevel"], root)
    if not top["ok"]:
        return {"git": False}
    status = run(["git", "status", "--short"], Path(top["stdout"].strip()))
    return {"git": True, "root": top["stdout"].strip(), "status": status["stdout"]}


def status_paths(status_output: str) -> list[str]:
    paths: list[str] = []
    for line in status_output.splitlines():
        value = line[3:].strip() if len(line) > 3 else line.strip()
        if " -> " in value:
            value = value.split(" -> ", 1)[1]
        if value:
            paths.append(value)
    return sorted(set(paths))


def command_text(result: dict[str, Any]) -> str:
    return "\n".join([str(result.get("stdout") or ""), str(result.get("stderr") or "")])


def git_head(repo: Path) -> str:
    item = run(["git", "rev-parse", "HEAD"], repo)
    return item["stdout"].strip() if item["ok"] else ""


def pr_head_remote(view: dict[str, Any], owner: str, repo: str) -> dict[str, Any]:
    head_owner = ((view.get("headRepositoryOwner") or {}).get("login")) or owner
    head_repo = ((view.get("headRepository") or {}).get("name")) or repo
    head_ref = view.get("headRefName") or ""
    owner_repo = f"{head_owner}/{head_repo}" if head_owner and head_repo else ""
    return {
        "remote": "pr-head" if view.get("isCrossRepository") else "origin",
        "ownerRepo": owner_repo,
        "branch": head_ref,
        "url": f"https://github.com/{owner_repo}.git" if owner_repo else "",
        "isCrossRepository": bool(view.get("isCrossRepository")),
        "maintainerCanModify": view.get("maintainerCanModify"),
    }


def read_pr_head(owner: str, repo: str, num: int, cwd: Path, commands: list[dict[str, Any]]) -> str:
    if github_backend() == "custom":
        item = run(["git", "ls-remote", "origin", f"refs/pull/{num}/head"], cwd)
        commands.append(item)
        if item["ok"] and item["stdout"].strip():
            return item["stdout"].split()[0]
        return ""
    item = run(gh_cmd("pr", "view", str(num), "--repo", f"{owner}/{repo}", "--json", "headRefOid", "--jq", ".headRefOid"), cwd)
    commands.append(item)
    return item["stdout"].strip() if item["ok"] else ""


def env_scan_root(root: Path) -> Path | None:
    top = run(["git", "rev-parse", "--show-toplevel"], root)
    if not top["ok"] or not top["stdout"].strip():
        return None
    return Path(top["stdout"].strip()).resolve()


def find_nested_git_roots(root: Path) -> list[Path]:
    scan_root = env_scan_root(root)
    if scan_root is None:
        return []
    roots = [scan_root]
    for dirpath, dirnames, _ in os.walk(scan_root):
        rel_depth = len(Path(dirpath).relative_to(scan_root).parts)
        if rel_depth > 3:
            dirnames[:] = []
            continue
        if ".git" in dirnames and Path(dirpath) != scan_root:
            roots.append(Path(dirpath))
            dirnames[:] = [d for d in dirnames if d != ".git"]
    return roots


def is_gitignored(repo_root: Path, rel: Path) -> bool:
    return run(["git", "check-ignore", "-q", rel.as_posix()], repo_root)["ok"]


def remote_owner_repo(repo_root: Path) -> str | None:
    remote = run(["git", "remote", "get-url", "origin"], repo_root)
    if not remote["ok"]:
        return None
    value = remote["stdout"].strip()
    if not value:
        return None
    if value.startswith("git@github.com:"):
        value = value.removeprefix("git@github.com:")
    elif "github.com/" in value:
        value = value.split("github.com/", 1)[1]
    else:
        return None
    value = value.removesuffix(".git").strip("/")
    return value or None


def expected_owner_repo(owner: str | None, repo: str | None) -> str | None:
    return f"{owner}/{repo}" if owner and repo else None


def matches_owner_repo(remote: str | None, expected: str | None) -> bool:
    return bool(remote and expected and remote.casefold() == expected.casefold())


def path_is_inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def env_target_prefix(source_root: Path, repo_root: Path, owner: str | None, repo: str | None) -> Path:
    expected = expected_owner_repo(owner, repo)
    if matches_owner_repo(remote_owner_repo(repo_root), expected):
        return Path(".")
    if repo_root == source_root:
        return Path(".")
    return repo_root.relative_to(source_root)


def env_target_mappings(source_root: Path, owner: str | None, repo: str | None) -> list[dict[str, Any]]:
    mappings: list[dict[str, Any]] = []
    expected = expected_owner_repo(owner, repo)
    scan_root = env_scan_root(source_root)
    if scan_root is None:
        return mappings
    for repo_root in find_nested_git_roots(scan_root):
        remote = remote_owner_repo(repo_root)
        prefix = env_target_prefix(scan_root, repo_root, owner, repo)
        matches_target = matches_owner_repo(remote, expected)
        copy_env = expected is None or matches_target
        mapping: dict[str, Any] = {
            "sourceRoot": str(repo_root),
            "remoteOwnerRepo": remote,
            "targetPrefix": "." if prefix == Path(".") else prefix.as_posix(),
            "matchesTargetRepo": matches_target,
            "copyEnv": copy_env,
        }
        if not copy_env:
            mapping["skipReason"] = ENV_SKIP_REPO_MISMATCH
        mappings.append(mapping)
    return mappings


def copy_env_files(
    source_root: Path,
    clone: Path,
    copied_path: Path,
    owner: str | None = None,
    repo: str | None = None,
) -> tuple[list[str], list[dict[str, str]]]:
    copied: list[str] = []
    copied_targets: set[str] = set()
    skipped: list[dict[str, str]] = []
    scan_root = env_scan_root(source_root)
    if scan_root is None:
        copied_path.write_text("", encoding="utf-8")
        return copied, skipped
    roots = find_nested_git_roots(scan_root)
    mappings_by_root = {
        Path(mapping["sourceRoot"]): mapping
        for mapping in env_target_mappings(scan_root, owner, repo)
    }
    for repo_root in roots:
        mapping = mappings_by_root[repo_root]
        prefix_value = mapping["targetPrefix"]
        prefix = Path(".") if prefix_value == "." else Path(prefix_value)
        copy_env = bool(mapping.get("copyEnv", True))
        skip_reason = str(mapping.get("skipReason") or ENV_SKIP_REPO_MISMATCH)
        for dirpath, dirnames, filenames in os.walk(repo_root):
            dirpath_path = Path(dirpath)
            if dirpath_path != repo_root and ".git" in dirnames:
                dirnames[:] = []
                continue
            if ".git" in dirnames:
                dirnames.remove(".git")
            for filename in filenames:
                if not fnmatch.fnmatch(filename, ".env*"):
                    continue
                src = Path(dirpath) / filename
                rel_in_repo = src.relative_to(repo_root)
                if not is_gitignored(repo_root, rel_in_repo):
                    continue
                target_rel = rel_in_repo if prefix == Path(".") else prefix / rel_in_repo
                if not copy_env:
                    skipped.append({"path": target_rel.as_posix(), "reason": skip_reason})
                    continue
                dest = clone / target_rel
                if src.is_symlink():
                    skipped.append({"path": target_rel.as_posix(), "reason": "source is symlink"})
                    continue
                try:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    if not path_is_inside(dest.parent, clone) or dest.is_symlink():
                        skipped.append({"path": target_rel.as_posix(), "reason": "destination escapes clone or is symlink"})
                        continue
                    shutil.copy2(src, dest)
                    target_key = target_rel.as_posix()
                    if target_key not in copied_targets:
                        copied.append(target_key)
                        copied_targets.add(target_key)
                except OSError as exc:
                    skipped.append({"path": target_rel.as_posix(), "reason": f"copy failed: {exc}"})
    copied_path.write_text("\n".join(copied) + ("\n" if copied else ""), encoding="utf-8")
    return copied, skipped


def install_command_for_root(root: Path) -> list[str] | None:
    if (root / "bun.lock").exists() or (root / "bun.lockb").exists():
        return ["bun", "install", "--frozen-lockfile"]
    if (root / "pnpm-lock.yaml").exists():
        return ["pnpm", "install", "--frozen-lockfile"]
    if (root / "yarn.lock").exists():
        return ["yarn", "install", "--frozen-lockfile"]
    if (root / "package-lock.json").exists():
        return ["npm", "ci"]
    if (root / "package.json").exists():
        return ["npm", "install", "--no-package-lock"]
    return None


def is_pnpm_ignored_builds_failure(cmd: list[str], result: dict[str, Any]) -> bool:
    if not cmd or cmd[0] != "pnpm" or "install" not in cmd:
        return False
    if result.get("ok"):
        return False
    text = command_text(result)
    return PNPM_IGNORED_BUILDS_ERROR in text and "pnpm approve-builds" in text


def pnpm_ignore_scripts_command(cmd: list[str]) -> list[str]:
    if "--ignore-scripts" in cmd:
        return cmd
    return [*cmd, "--ignore-scripts"]


def restore_pnpm_workspace_file(
    clone: Path,
    install_root: Path,
    commands: list[dict[str, Any]],
) -> dict[str, Any]:
    workspace = install_root / PNPM_WORKSPACE_FILE
    recovery: dict[str, Any] = {
        "workspaceFile": None,
        "workspaceSafe": False,
        "workspaceRestored": False,
        "workspaceRestoreReason": None,
    }
    try:
        rel = workspace.relative_to(clone).as_posix()
    except ValueError:
        recovery["workspaceRestoreReason"] = "workspace file is outside clone"
        return recovery

    recovery["workspaceFile"] = rel
    status_before = run(["git", "status", "--short", "--untracked-files=all", "--", rel], clone)
    commands.append(status_before)
    paths = status_paths(status_before.get("stdout") or "")
    if not paths:
        recovery["workspaceSafe"] = True
        recovery["workspaceRestoreReason"] = "workspace file had no visible mutation"
        return recovery
    if paths != [rel]:
        recovery["workspaceRestoreReason"] = "workspace file was not the only visible mutation"
        return recovery

    show = run(["git", "show", f"HEAD:{rel}"], clone)
    commands.append(show)
    if not show["ok"]:
        recovery["workspaceRestoreReason"] = "workspace file is not tracked at HEAD"
        return recovery

    try:
        workspace.write_text(show["stdout"], encoding="utf-8")
    except OSError as exc:
        recovery["workspaceRestoreReason"] = f"workspace restore failed: {exc}"
        return recovery

    status_after = run(["git", "status", "--short", "--untracked-files=all", "--", rel], clone)
    commands.append(status_after)
    if (status_after.get("stdout") or "").strip():
        recovery["workspaceRestoreReason"] = "workspace file remained modified after restore"
        return recovery

    recovery["workspaceRestored"] = True
    recovery["workspaceSafe"] = True
    return recovery


def recover_pnpm_ignored_builds_install(
    clone: Path,
    install_root: Path,
    cmd: list[str],
    failed_install: dict[str, Any],
    commands: list[dict[str, Any]],
) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    recovery: dict[str, Any] = {
        "schemaVersion": "pr-process.install-recovery.v1",
        "strategy": "pnpm-ignore-scripts-after-ignored-builds",
        "attempted": False,
        "ok": False,
        "reason": None,
    }
    if not is_pnpm_ignored_builds_failure(cmd, failed_install):
        recovery["reason"] = "install failure is not pnpm ignored-builds"
        return None, recovery

    recovery["attempted"] = True
    workspace_recovery = restore_pnpm_workspace_file(clone, install_root, commands)
    recovery.update(workspace_recovery)
    if not workspace_recovery.get("workspaceSafe"):
        recovery["reason"] = (
            workspace_recovery.get("workspaceRestoreReason")
            or "workspace restore failed"
        )
        return None, recovery

    retry_cmd = pnpm_ignore_scripts_command(cmd)
    retry = run(retry_cmd, install_root)
    commands.append(retry)
    recovery["retryCommand"] = retry_cmd
    recovery["ok"] = retry["ok"]
    if not retry["ok"]:
        recovery["reason"] = "pnpm install --ignore-scripts retry failed"
        return retry, recovery

    return retry, recovery


SKIP_PACKAGE_DIRS = {"node_modules", "dist", "coverage", ".git", ".turbo", ".next", "build", "tmp", "vendor"}


def find_package_roots(repo: Path, max_depth: int = 3) -> list[Path]:
    roots: list[Path] = []
    for dirpath, dirnames, _ in os.walk(repo):
        path = Path(dirpath)
        rel_parts = path.relative_to(repo).parts
        if len(rel_parts) > max_depth:
            dirnames[:] = []
            continue
        dirnames[:] = [name for name in dirnames if name not in SKIP_PACKAGE_DIRS and not name.startswith(".")]
        if path != repo and install_command_for_root(path):
            roots.append(path)
            dirnames[:] = []
    return sorted(roots)


def install_command(repo: Path) -> tuple[list[str], Path] | None:
    root_cmd = install_command_for_root(repo)
    if root_cmd:
        return root_cmd, repo

    nested = [(install_command_for_root(root), root) for root in find_package_roots(repo)]
    nested = [(cmd, root) for cmd, root in nested if cmd]

    if len(nested) == 1:
        return nested[0]
    return None


def nested_package_roots(repo: Path) -> list[Path]:
    return find_package_roots(repo)


def layout_evidence(root: Path, clone: Path, install_root: Path | None, source_root: Path, owner: str | None, repo: str | None) -> dict[str, Any]:
    nested_roots = nested_package_roots(clone)
    single_nested = nested_roots[0] if len(nested_roots) == 1 and not install_command_for_root(clone) else None
    skipped_ambiguous = [str(path) for path in nested_roots] if len(nested_roots) > 1 and not install_command_for_root(clone) else []
    mappings = env_target_mappings(source_root, owner, repo)
    nested_target = next((item for item in mappings if item.get("matchesTargetRepo") and Path(item["sourceRoot"]) != source_root), None)
    return {
        "cloneRoot": str(clone),
        "tempRoot": str(root),
        "targetRepoRoot": str(clone),
        "realEditRoot": str(clone),
        "installRoot": str(install_root) if install_root else None,
        "singleNestedPackageRoot": str(single_nested) if single_nested else None,
        "nestedGitTargetRepo": nested_target,
        "envTargetMappings": mappings,
        "targetDocsSources": docs_sources(clone),
        "skippedAmbiguousPackageRoots": skipped_ambiguous,
    }


def docs_sources(root: Path) -> list[str]:
    candidates = [
        root / "AGENTS.md",
        root / "CLAUDE.md",
        root / ".agents",
        root / "docs",
        root / "README.md",
        root / "README",
    ]
    return sorted({str(path) for path in candidates if path.exists()})


def clone_filter_args(state: dict[str, Any], force_full: bool = False) -> tuple[list[str], str]:
    if force_full or state.get("downstreamDispatch") in {"health-fix", "rebase-resolve-conflict"}:
        return [], "full"
    return ["--filter=blob:none"], "partial"


def repo_clone_command(owner: str, repo: str, clone: Path, filter_args: list[str]) -> list[str]:
    if github_backend() == "custom":
        return git_clone_command(owner, repo, clone, filter_args)
    cmd = gh_cmd("repo", "clone", f"{owner}/{repo}", str(clone))
    if filter_args:
        cmd.extend(["--", *filter_args])
    return cmd


def git_clone_command(owner: str, repo: str, clone: Path, filter_args: list[str]) -> list[str]:
    cmd = ["git", "clone", *filter_args, f"https://github.com/{owner}/{repo}.git", str(clone)]
    return cmd


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-json", default="", help="Step 01 pr-state.json")
    parser.add_argument("--owner")
    parser.add_argument("--repo")
    parser.add_argument("--num", type=int)
    parser.add_argument("--invoke-root", default="")
    parser.add_argument("--cache", default=str(Path.home() / ".local/cache/pr-process"))
    parser.add_argument("--no-install", action="store_true")
    parser.add_argument("--full-clone", action="store_true", help="Clone all blobs instead of using a blobless partial clone")
    args = parser.parse_args()

    commands: list[dict[str, Any]] = []
    artifact_dir = Path(args.state_json).expanduser().resolve().parent if args.state_json else None
    try:
        state = load_state(args.state_json)
    except (OSError, json.JSONDecodeError) as exc:
        cache = Path(args.cache).expanduser()
        cache.mkdir(parents=True, exist_ok=True)
        root = Path(tempfile.mkdtemp(prefix="invalid-state-", dir=str(cache)))
        return write_result(root, False, f"invalid state json: {exc}", root / "repo", commands, current_status(Path.cwd()), current_status(Path.cwd()), artifact_dir=artifact_dir)
    owner = args.owner or state.get("owner")
    repo = args.repo or state.get("repo")
    num = args.num or state.get("number")
    invoke_root = Path(args.invoke_root or state.get("invokeRoot") or os.getcwd()).resolve()
    before = current_status(invoke_root)

    if not owner or not repo or not num:
        cache = Path(args.cache).expanduser()
        cache.mkdir(parents=True, exist_ok=True)
        root = Path(tempfile.mkdtemp(prefix="missing-pr-identity-", dir=str(cache)))
        return write_result(root, False, "owner, repo, and num are required", root / "repo", commands, before, current_status(invoke_root), artifact_dir=artifact_dir)

    cache = Path(args.cache).expanduser()
    cache.mkdir(parents=True, exist_ok=True)
    root = Path(tempfile.mkdtemp(prefix=f"{safe_name(owner)}-{safe_name(repo)}-pr-{num}-", dir=str(cache)))
    clone = root / "repo"
    filter_args, clone_mode = clone_filter_args(state, args.full_clone)

    clone_cmd = repo_clone_command(owner, repo, clone, filter_args)
    item = run(clone_cmd)
    commands.append(item)
    if not item["ok"]:
        fallback = run(git_clone_command(owner, repo, clone, filter_args))
        commands.append(fallback)
        if not fallback["ok"]:
            return write_result(root, False, "clone failed", clone, commands, before, current_status(invoke_root), clone_mode=clone_mode, artifact_dir=artifact_dir)

    fetch = run(["git", "fetch", "origin", f"pull/{num}/head:pr-{num}"], clone)
    commands.append(fetch)
    checkout = run(["git", "checkout", f"pr-{num}"], clone)
    commands.append(checkout)
    if not checkout["ok"]:
        view = state.get("view") or {}
        head_owner = ((view.get("headRepositoryOwner") or {}).get("login")) or owner
        head_repo = ((view.get("headRepository") or {}).get("name")) or repo
        head_ref = view.get("headRefName")
        if head_ref:
            retry_fetch = run(["git", "fetch", f"https://github.com/{head_owner}/{head_repo}.git", f"{head_ref}:pr-{num}"], clone)
            retry_checkout = run(["git", "checkout", f"pr-{num}"], clone)
            commands.extend([retry_fetch, retry_checkout])
            checkout = retry_checkout
    if not checkout["ok"]:
        return write_result(root, False, "checkout failed", clone, commands, before, current_status(invoke_root), clone_mode=clone_mode, artifact_dir=artifact_dir)

    view = state.get("view") or {}
    expected_head = view.get("headRefOid") or ""
    checked_out_head = git_head(clone)
    current_remote_head = read_pr_head(owner, repo, int(num), clone, commands)
    lineage = {
        "schemaVersion": "pr-process.head-lineage.v1",
        "originalHeadSha": expected_head or None,
        "checkedOutHeadSha": checked_out_head or None,
        "currentRemoteHeadSha": current_remote_head or None,
        "localPostFixHeadSha": None,
        "pushedHeadSha": None,
        "readBackHeadSha": None,
        "transition": "checkout",
    }
    if expected_head and checked_out_head and checked_out_head != expected_head:
        return write_result(root, False, "checked-out PR head does not match Step 01 head", clone, commands, before, current_status(invoke_root), clone_mode=clone_mode, head_lineage=lineage, artifact_dir=artifact_dir)
    if expected_head and current_remote_head and current_remote_head != expected_head:
        return write_result(root, False, "remote PR head changed after Step 01; rerun state resolution", clone, commands, before, current_status(invoke_root), clone_mode=clone_mode, head_lineage=lineage, artifact_dir=artifact_dir)

    head_remote = pr_head_remote(view, owner, repo)
    baseline_status = run(["git", "status", "--short", "--untracked-files=all"], clone)
    commands.append(baseline_status)
    if head_remote["isCrossRepository"] and head_remote["url"]:
        remote_add = run(["git", "remote", "add", head_remote["remote"], head_remote["url"]], clone)
        commands.append(remote_add)
        if not remote_add["ok"]:
            layout = layout_evidence(root, clone, None, invoke_root, owner, repo)
            setup = setup_evidence(baseline_status, baseline_status, baseline_status, commands)
            return write_result(root, False, "failed to add PR head remote", clone, commands, before, current_status(invoke_root), clone_mode=clone_mode, layout=layout, head_lineage=lineage, head_remote=head_remote, setup=setup, artifact_dir=artifact_dir)

    copied_list = root / "env-files-copied.txt"
    copied, env_skipped = copy_env_files(invoke_root, clone, copied_list, owner, repo)
    env_status = run(["git", "status", "--short", "--untracked-files=all"], clone)
    commands.append(env_status)

    install = None
    install_recovery = None
    install_root = None
    if not args.no_install:
        install_plan = install_command(clone)
        if install_plan:
            cmd, install_root = install_plan
            install = run(cmd, install_root)
            commands.append(install)
            if not install["ok"]:
                recovered_install, install_recovery = recover_pnpm_ignored_builds_install(
                    clone,
                    install_root,
                    cmd,
                    install,
                    commands,
                )
                if recovered_install and recovered_install["ok"]:
                    install = recovered_install
                else:
                    layout = layout_evidence(root, clone, install_root, invoke_root, owner, repo)
                    install_status = run(["git", "status", "--short", "--untracked-files=all"], clone)
                    commands.append(install_status)
                    setup = setup_evidence(baseline_status, env_status, install_status, commands)
                    return write_result(
                        root,
                        False,
                        "dependency install failed",
                        clone,
                        commands,
                        before,
                        current_status(invoke_root),
                        copied,
                        copied_list,
                        install,
                        env_skipped,
                        clone_mode=clone_mode,
                        layout=layout,
                        head_lineage=lineage,
                        head_remote=head_remote,
                        setup=setup,
                        install_recovery=install_recovery,
                        artifact_dir=artifact_dir,
                    )
            if install_recovery and install_recovery.get("ok"):
                install_status_after_recovery = run(["git", "status", "--short", "--untracked-files=all"], clone)
                commands.append(install_status_after_recovery)
                setup_after_recovery = setup_evidence(baseline_status, env_status, install_status_after_recovery, commands)
                if setup_after_recovery["setupInducedChanges"]:
                    layout = layout_evidence(root, clone, install_root, invoke_root, owner, repo)
                    return write_result(
                        root,
                        False,
                        "dependency install recovery left setup-induced changes",
                        clone,
                        commands,
                        before,
                        current_status(invoke_root),
                        copied,
                        copied_list,
                        install,
                        env_skipped,
                        clone_mode=clone_mode,
                        layout=layout,
                        head_lineage=lineage,
                        head_remote=head_remote,
                        setup=setup_after_recovery,
                        install_recovery=install_recovery,
                        artifact_dir=artifact_dir,
                    )

    status = run(["git", "status", "--short", "--branch"], clone)
    commands.append(status)
    final_setup_status = run(["git", "status", "--short", "--untracked-files=all"], clone)
    commands.append(final_setup_status)
    setup = setup_evidence(baseline_status, env_status, final_setup_status, commands)
    layout = layout_evidence(root, clone, install_root, invoke_root, owner, repo)
    return write_result(
        root,
        True,
        "",
        clone,
        commands,
        before,
        current_status(invoke_root),
        copied,
        copied_list,
        install,
        env_skipped,
        clone_mode=clone_mode,
        layout=layout,
        head_lineage=lineage,
        head_remote=head_remote,
        setup=setup,
        install_recovery=install_recovery,
        artifact_dir=artifact_dir,
    )


BENIGN_SETUP_WARNING_PATTERNS = (
    "no submodule mapping found in .gitmodules",
)


def benign_setup_warnings(commands: list[dict[str, Any]] | None) -> list[str]:
    found: list[str] = []
    for item in commands or []:
        for line in str(item.get("stderr") or "").splitlines():
            line = line.strip()
            if line and line not in found and any(pattern in line for pattern in BENIGN_SETUP_WARNING_PATTERNS):
                found.append(line)
    return found


def setup_evidence(
    baseline: dict[str, Any],
    env_status: dict[str, Any],
    final_status: dict[str, Any],
    commands: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    baseline_paths = set(status_paths(baseline.get("stdout") or ""))
    final_paths = set(status_paths(final_status.get("stdout") or ""))
    env_paths = set(status_paths(env_status.get("stdout") or ""))
    return {
        "schemaVersion": "pr-process.setup-baseline.v1",
        "statusAfterCheckout": baseline.get("stdout") or "",
        "statusAfterEnvCopy": env_status.get("stdout") or "",
        "statusAfterInstall": final_status.get("stdout") or "",
        "setupInducedChanges": sorted(final_paths - baseline_paths),
        "envCopyVisibleChanges": sorted(env_paths - baseline_paths),
        "warnings": benign_setup_warnings(commands),
    }


def write_result(
    root: Path,
    ok: bool,
    blocker: str,
    clone: Path,
    commands: list[dict[str, Any]],
    invoking_before: dict[str, Any],
    invoking_after: dict[str, Any],
    copied: list[str] | None = None,
    copied_list: Path | None = None,
    install: dict[str, Any] | None = None,
    env_skipped: list[dict[str, str]] | None = None,
    clone_mode: str = "partial",
    layout: dict[str, Any] | None = None,
    head_lineage: dict[str, Any] | None = None,
    head_remote: dict[str, Any] | None = None,
    setup: dict[str, Any] | None = None,
    install_recovery: dict[str, Any] | None = None,
    artifact_dir: Path | None = None,
) -> int:
    path = root / "temp-clone.json"
    mirror_path = artifact_dir / "temp-clone.json" if artifact_dir else None
    result = {
        "contractVersion": "pr-process.create-temp-clone.v1",
        "ok": ok,
        "blocked": blocker or None,
        "root": str(root),
        "clone": str(clone),
        "artifactPath": str(path),
        "artifactMirrorPath": str(mirror_path) if mirror_path else None,
        "cloneMode": clone_mode,
        "layout": layout
        or {
            "cloneRoot": str(clone),
            "tempRoot": str(root),
            "targetRepoRoot": str(clone),
            "realEditRoot": str(clone),
            "installRoot": None,
            "singleNestedPackageRoot": None,
            "nestedGitTargetRepo": None,
            "envTargetMappings": [],
            "targetDocsSources": [],
            "skippedAmbiguousPackageRoots": [],
        },
        "envCopyCount": len(copied or []),
        "headLineage": head_lineage,
        "prHeadRemote": head_remote,
        "setupBaseline": setup,
        "envCopiedFiles": copied or [],
        "envCopiedListPath": str(copied_list) if copied_list else None,
        "envCopiedList": str(copied_list) if copied_list else None,
        "envSkipped": env_skipped or [],
        "trustedPrCheckout": True,
        "trustedPrCheckoutPolicy": "PR checkout code is treated as trusted for dependency setup; copied env files remain forbidden in temp-clone commits.",
        "install": install,
        "installRecovery": install_recovery,
        "invokingCheckoutBefore": invoking_before,
        "invokingCheckoutAfter": invoking_after,
        "commands": commands,
    }
    path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    if mirror_path and mirror_path.resolve() != path.resolve():
        mirror_path.parent.mkdir(parents=True, exist_ok=True)
        mirror_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"artifact: {path}")
    if mirror_path and mirror_path.resolve() != path.resolve():
        print(f"artifact_mirror: {mirror_path}")
    print(f"clone: {clone}")
    print(f"ok: {ok}")
    print(f"env_files: {len(copied or [])}")
    if blocker:
        print(f"blocked: {blocker}")
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
