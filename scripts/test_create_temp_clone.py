import io
import json
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from create_temp_clone import (
    clone_filter_args,
    copy_env_files,
    docs_sources,
    env_target_mappings,
    git_clone_command,
    install_command,
    is_pnpm_ignored_builds_failure,
    layout_evidence,
    pnpm_ignore_scripts_command,
    pr_head_remote,
    read_pr_head,
    repo_clone_command,
    restore_pnpm_workspace_file,
    setup_evidence,
    write_result,
)


class CloneModeTests(unittest.TestCase):
    def test_health_fix_uses_full_clone(self) -> None:
        filter_args, clone_mode = clone_filter_args({"downstreamDispatch": "health-fix"})

        self.assertEqual([], filter_args)
        self.assertEqual("full", clone_mode)

    def test_rebase_resolve_conflict_uses_full_clone(self) -> None:
        filter_args, clone_mode = clone_filter_args({"downstreamDispatch": "rebase-resolve-conflict"})

        self.assertEqual([], filter_args)
        self.assertEqual("full", clone_mode)

    def test_other_routes_use_partial_clone(self) -> None:
        filter_args, clone_mode = clone_filter_args({"downstreamDispatch": "super-review"})

        self.assertEqual(["--filter=blob:none"], filter_args)
        self.assertEqual("partial", clone_mode)

    def test_full_clone_commands_omit_filter_separator(self) -> None:
        clone = Path("/tmp/repo")

        self.assertEqual(
            ["gh", "repo", "clone", "owner/repo", str(clone)],
            repo_clone_command("owner", "repo", clone, []),
        )
        self.assertEqual(
            ["git", "clone", "https://github.com/owner/repo.git", str(clone)],
            git_clone_command("owner", "repo", clone, []),
        )

    def test_custom_cli_clone_backend_uses_git_clone(self) -> None:
        clone = Path("/tmp/repo")

        with patch.dict("os.environ", {"PR_PROCESS_GH_COMMAND": "npx -y custom-gh"}):
            self.assertEqual(
                ["git", "clone", "--filter=blob:none", "https://github.com/owner/repo.git", str(clone)],
                repo_clone_command("owner", "repo", clone, ["--filter=blob:none"]),
            )

    def test_custom_cli_head_readback_uses_git_ls_remote(self) -> None:
        commands = []

        def fake_run(cmd, cwd=None):
            self.assertEqual(["git", "ls-remote", "origin", "refs/pull/7/head"], cmd)
            return {
                "cmd": cmd,
                "cwd": str(cwd) if cwd else None,
                "returncode": 0,
                "stdout": "abc123\trefs/pull/7/head\n",
                "stderr": "",
                "ok": True,
            }

        with patch.dict("os.environ", {"PR_PROCESS_GH_COMMAND": "npx -y custom-gh"}), patch("create_temp_clone.run", fake_run):
            self.assertEqual("abc123", read_pr_head("owner", "repo", 7, Path("/tmp/repo"), commands))
        self.assertEqual(1, len(commands))


class EnvCopyTests(unittest.TestCase):
    def run_git(self, cwd: Path, *args: str) -> None:
        subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)

    def test_matching_invocation_root_env_copies_to_clone_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "source"
            clone = Path(tmp) / "clone"
            root.mkdir()
            clone.mkdir()

            self.run_git(root, "init")
            self.run_git(root, "remote", "add", "origin", "git@github.com:acme/widgets.git")
            (root / ".gitignore").write_text(".env\n", encoding="utf-8")
            (root / ".env").write_text("ROOT=1\n", encoding="utf-8")

            copied, skipped = copy_env_files(root, clone, Path(tmp) / "copied.txt", "acme", "widgets")

            self.assertEqual([], skipped)
            self.assertEqual([".env"], copied)
            self.assertEqual("ROOT=1\n", (clone / ".env").read_text(encoding="utf-8"))

    def test_unrelated_invocation_root_env_is_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "outer"
            clone = Path(tmp) / "clone"
            root.mkdir()
            clone.mkdir()

            self.run_git(root, "init")
            (root / ".gitignore").write_text(".env\n", encoding="utf-8")
            (root / ".env").write_text("OUTER=1\n", encoding="utf-8")

            copied, skipped = copy_env_files(root, clone, Path(tmp) / "copied.txt", "acme", "widgets")

            self.assertEqual([], copied)
            self.assertEqual(
                [{"path": ".env", "reason": "source repo does not match target owner/repo"}],
                skipped,
            )
            self.assertFalse((clone / ".env").exists())

    def test_non_git_invocation_root_does_not_scan_for_env_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "home-like"
            nested = root / "nested"
            clone = Path(tmp) / "clone"
            nested.mkdir(parents=True)
            clone.mkdir()

            self.run_git(nested, "init")
            self.run_git(nested, "remote", "add", "origin", "git@github.com:acme/widgets.git")
            (nested / ".gitignore").write_text(".env\n", encoding="utf-8")
            (nested / ".env").write_text("INNER=1\n", encoding="utf-8")

            copied, skipped = copy_env_files(root, clone, Path(tmp) / "copied.txt", "acme", "widgets")

            self.assertEqual([], copied)
            self.assertEqual([], skipped)
            self.assertEqual([], env_target_mappings(root, "acme", "widgets"))
            self.assertFalse((clone / ".env").exists())

    def test_matching_nested_repo_env_copies_to_clone_root_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "outer"
            source = root / "source"
            clone = Path(tmp) / "clone"
            root.mkdir()
            source.mkdir()
            clone.mkdir()

            self.run_git(root, "init")
            (root / ".gitignore").write_text(".env\nsource/.env\n", encoding="utf-8")
            (root / ".env").write_text("OUTER=1\n", encoding="utf-8")

            self.run_git(source, "init")
            self.run_git(source, "remote", "add", "origin", "git@github.com:acme/widgets.git")
            (source / ".gitignore").write_text(".env\n", encoding="utf-8")
            (source / ".env").write_text("INNER=1\n", encoding="utf-8")

            copied, skipped = copy_env_files(root, clone, Path(tmp) / "copied.txt", "acme", "widgets")

            self.assertEqual(
                [{"path": ".env", "reason": "source repo does not match target owner/repo"}],
                skipped,
            )
            self.assertEqual([".env"], copied)
            self.assertEqual("INNER=1\n", (clone / ".env").read_text(encoding="utf-8"))
            self.assertFalse((clone / "source/.env").exists())

    def test_non_matching_nested_repo_env_is_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "outer"
            other = root / "other"
            clone = Path(tmp) / "clone"
            root.mkdir()
            other.mkdir()
            clone.mkdir()

            self.run_git(root, "init")
            (root / ".gitignore").write_text("other/.env\n", encoding="utf-8")

            self.run_git(other, "init")
            self.run_git(other, "remote", "add", "origin", "git@github.com:acme/other.git")
            (other / ".gitignore").write_text(".env\n", encoding="utf-8")
            (other / ".env").write_text("OTHER=1\n", encoding="utf-8")

            copied, skipped = copy_env_files(root, clone, Path(tmp) / "copied.txt", "acme", "widgets")

            self.assertEqual([], copied)
            self.assertEqual(
                [{"path": "other/.env", "reason": "source repo does not match target owner/repo"}],
                skipped,
            )
            self.assertFalse((clone / "other/.env").exists())

    def test_env_target_mappings_record_matching_nested_repo(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "outer"
            source = root / "source"
            clone = Path(tmp) / "clone"
            root.mkdir()
            source.mkdir()
            clone.mkdir()
            self.run_git(root, "init")
            self.run_git(source, "init")
            self.run_git(source, "remote", "add", "origin", "git@github.com:acme/widgets.git")

            mappings = env_target_mappings(root, "acme", "widgets")
            layout = layout_evidence(Path(tmp) / "temp", clone, None, root, "acme", "widgets")

            self.assertIn(
                {
                    "sourceRoot": str(source.resolve()),
                    "remoteOwnerRepo": "acme/widgets",
                    "targetPrefix": ".",
                    "matchesTargetRepo": True,
                    "copyEnv": True,
                },
                mappings,
            )
            self.assertEqual(str(source.resolve()), layout["nestedGitTargetRepo"]["sourceRoot"])

    def test_result_artifact_exposes_typed_env_copy_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "temp"
            clone = root / "repo"
            root.mkdir()
            clone.mkdir()
            copied_list = root / "env-files-copied.txt"

            with redirect_stdout(io.StringIO()):
                code = write_result(
                    root,
                    True,
                    "",
                    clone,
                    [],
                    {"git": False},
                    {"git": False},
                    [".env", "app/.env.local"],
                    copied_list,
                    env_skipped=[
                        {"path": "other/.env", "reason": "source repo does not match target owner/repo"}
                    ],
                )

            artifact = json.loads((root / "temp-clone.json").read_text(encoding="utf-8"))
            self.assertEqual(0, code)
            self.assertEqual(str(root / "temp-clone.json"), artifact["artifactPath"])
            self.assertIsNone(artifact["artifactMirrorPath"])
            self.assertEqual(2, artifact["envCopyCount"])
            self.assertEqual([".env", "app/.env.local"], artifact["envCopiedFiles"])
            self.assertEqual(str(copied_list), artifact["envCopiedListPath"])
            self.assertEqual(str(copied_list), artifact["envCopiedList"])
            self.assertEqual(
                [{"path": "other/.env", "reason": "source repo does not match target owner/repo"}],
                artifact["envSkipped"],
            )

    def test_result_artifact_mirrors_to_step_state_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "temp"
            artifact_dir = Path(tmp) / "step"
            clone = root / "repo"
            root.mkdir()
            clone.mkdir()

            with redirect_stdout(io.StringIO()):
                code = write_result(
                    root,
                    True,
                    "",
                    clone,
                    [],
                    {"git": False},
                    {"git": False},
                    artifact_dir=artifact_dir,
                )

            canonical = json.loads((root / "temp-clone.json").read_text(encoding="utf-8"))
            mirror = json.loads((artifact_dir / "temp-clone.json").read_text(encoding="utf-8"))
            self.assertEqual(0, code)
            self.assertEqual(canonical, mirror)
            self.assertEqual(str(root / "temp-clone.json"), canonical["artifactPath"])
            self.assertEqual(str(artifact_dir / "temp-clone.json"), canonical["artifactMirrorPath"])


class LayoutEvidenceTests(unittest.TestCase):
    def test_bun_lock_uses_frozen_install(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clone = Path(tmp) / "repo"
            clone.mkdir()
            (clone / "bun.lock").write_text("{}\n", encoding="utf-8")

            plan = install_command(clone)

            self.assertIsNotNone(plan)
            cmd, install_root = plan
            self.assertEqual(["bun", "install", "--frozen-lockfile"], cmd)
            self.assertEqual(clone, install_root)

    def test_single_nested_package_root_becomes_install_root(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "temp"
            clone = root / "repo"
            package = clone / "frontend"
            package.mkdir(parents=True)
            (package / "pnpm-lock.yaml").write_text("lockfileVersion: '9.0'\n", encoding="utf-8")

            plan = install_command(clone)
            self.assertIsNotNone(plan)
            _, install_root = plan
            layout = layout_evidence(root, clone, install_root, clone, "acme", "widgets")

            self.assertEqual(str(package), layout["installRoot"])
            self.assertEqual(str(clone), layout["realEditRoot"])
            self.assertEqual(str(package), layout["singleNestedPackageRoot"])

    def test_bounded_nested_package_root_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "temp"
            clone = root / "repo"
            package = clone / "apps" / "web"
            package.mkdir(parents=True)
            (package / "package-lock.json").write_text("{}\n", encoding="utf-8")

            plan = install_command(clone)

            self.assertIsNotNone(plan)
            _, install_root = plan
            self.assertEqual(package, install_root)

    def test_multiple_nested_package_roots_record_ambiguity(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "temp"
            clone = root / "repo"
            (clone / "a").mkdir(parents=True)
            (clone / "b").mkdir()
            (clone / "a/package.json").write_text("{}\n", encoding="utf-8")
            (clone / "b/package.json").write_text("{}\n", encoding="utf-8")

            self.assertIsNone(install_command(clone))
            layout = layout_evidence(root, clone, None, clone, "owner", "repo")

            self.assertEqual([str(clone / "a"), str(clone / "b")], layout["skippedAmbiguousPackageRoots"])

    def test_layout_records_target_docs_sources_from_clone(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "temp"
            clone = root / "repo"
            clone.mkdir(parents=True)
            (clone / "AGENTS.md").write_text("instructions\n", encoding="utf-8")
            (clone / "README.md").write_text("readme\n", encoding="utf-8")

            layout = layout_evidence(root, clone, None, clone, "owner", "repo")

            self.assertEqual(docs_sources(clone), layout["targetDocsSources"])
            self.assertIn(str(clone / "AGENTS.md"), layout["targetDocsSources"])

    def test_cross_repo_head_remote_records_explicit_target(self) -> None:
        remote = pr_head_remote(
            {
                "isCrossRepository": True,
                "headRepositoryOwner": {"login": "contributor"},
                "headRepository": {"name": "repo-fork"},
                "headRefName": "feature",
                "maintainerCanModify": True,
            },
            "owner",
            "repo",
        )

        self.assertEqual("pr-head", remote["remote"])
        self.assertEqual("contributor/repo-fork", remote["ownerRepo"])
        self.assertEqual("feature", remote["branch"])

    def test_setup_evidence_separates_lifecycle_changes(self) -> None:
        setup = setup_evidence(
            {"stdout": ""},
            {"stdout": ""},
            {"stdout": " M package-lock.json\n?? generated.txt\n"},
        )

        self.assertEqual(["generated.txt", "package-lock.json"], setup["setupInducedChanges"])


class InstallRecoveryTests(unittest.TestCase):
    def run_git(self, cwd: Path, *args: str) -> None:
        subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)

    def test_detects_pnpm_ignored_builds_failure(self) -> None:
        failed = {
            "ok": False,
            "stdout": (
                "[ERR_PNPM_IGNORED_BUILDS] Ignored build scripts\n"
                'Run "pnpm approve-builds" to pick which dependencies should be allowed to run scripts.\n'
            ),
            "stderr": "",
        }

        self.assertTrue(
            is_pnpm_ignored_builds_failure(["pnpm", "install", "--frozen-lockfile"], failed)
        )
        self.assertFalse(
            is_pnpm_ignored_builds_failure(
                ["pnpm", "install"],
                {"ok": True, "stdout": failed["stdout"]},
            )
        )
        self.assertFalse(is_pnpm_ignored_builds_failure(["npm", "install"], failed))

    def test_pnpm_ignore_scripts_command_is_idempotent(self) -> None:
        cmd = ["pnpm", "install", "--frozen-lockfile"]

        self.assertEqual(
            ["pnpm", "install", "--frozen-lockfile", "--ignore-scripts"],
            pnpm_ignore_scripts_command(cmd),
        )
        self.assertEqual(
            ["pnpm", "install", "--ignore-scripts"],
            pnpm_ignore_scripts_command(["pnpm", "install", "--ignore-scripts"]),
        )

    def test_restore_pnpm_workspace_file_removes_setup_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clone = Path(tmp) / "repo"
            install_root = clone / "frontend"
            install_root.mkdir(parents=True)
            workspace = install_root / "pnpm-workspace.yaml"
            workspace.write_text('packages:\n  - "apps/*"\n', encoding="utf-8")

            self.run_git(clone, "init")
            self.run_git(clone, "config", "user.email", "test@example.com")
            self.run_git(clone, "config", "user.name", "Test User")
            self.run_git(clone, "add", "frontend/pnpm-workspace.yaml")
            self.run_git(clone, "commit", "-m", "test fixture")
            workspace.write_text('packages:\n  - "apps/*"\nallowBuilds: []\n', encoding="utf-8")

            commands: list[dict[str, object]] = []
            recovery = restore_pnpm_workspace_file(clone, install_root, commands)

            self.assertTrue(recovery["workspaceRestored"])
            self.assertEqual("frontend/pnpm-workspace.yaml", recovery["workspaceFile"])
            self.assertEqual('packages:\n  - "apps/*"\n', workspace.read_text(encoding="utf-8"))
            self.assertEqual(
                "",
                subprocess.run(
                    ["git", "status", "--short"],
                    cwd=clone,
                    check=True,
                    capture_output=True,
                    text=True,
                ).stdout,
            )

    def test_restore_pnpm_workspace_file_allows_clean_workspace_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            clone = Path(tmp) / "repo"
            install_root = clone / "frontend"
            install_root.mkdir(parents=True)
            workspace = install_root / "pnpm-workspace.yaml"
            workspace.write_text('packages:\n  - "apps/*"\n', encoding="utf-8")

            self.run_git(clone, "init")
            self.run_git(clone, "config", "user.email", "test@example.com")
            self.run_git(clone, "config", "user.name", "Test User")
            self.run_git(clone, "add", "frontend/pnpm-workspace.yaml")
            self.run_git(clone, "commit", "-m", "test fixture")

            recovery = restore_pnpm_workspace_file(clone, install_root, [])

            self.assertTrue(recovery["workspaceSafe"])
            self.assertFalse(recovery["workspaceRestored"])


if __name__ == "__main__":
    unittest.main()
