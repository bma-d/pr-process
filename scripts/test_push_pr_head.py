import json
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from push_pr_head import main, owner_repo_from_remote, read_pr_head_with_retry, write


class PushReadbackTests(unittest.TestCase):
    def test_write_labels_dry_run_commit_without_claiming_push(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            args = type("Args", (), {"out": str(root / "push.json")})()
            stdout = io.StringIO()

            with redirect_stdout(stdout):
                code = write(args, root, {"ok": True, "dryRun": True, "pushedCommit": "abc123"}, 0)

            self.assertEqual(0, code)
            self.assertIn("dry_run_commit: abc123", stdout.getvalue())
            self.assertNotIn("pushed:", stdout.getvalue())

    def test_readback_retries_until_pr_head_matches_pushed_commit(self) -> None:
        responses = [
            {"ok": True, "stdout": "old\n", "stderr": "", "returncode": 0, "cmd": []},
            {"ok": True, "stdout": "target\n", "stderr": "", "returncode": 0, "cmd": []},
        ]

        def fake_run(cmd, cwd):
            item = responses.pop(0)
            item["cmd"] = cmd
            item["cwd"] = str(cwd)
            return item

        commands = []
        with patch("push_pr_head.run", fake_run), patch("push_pr_head.time.sleep") as sleep:
            readback, pr_head = read_pr_head_with_retry(Path("/tmp/repo"), 12, "owner/repo", "target", 3, 0.01, commands)

        self.assertEqual("target", pr_head)
        self.assertTrue(readback["ok"])
        self.assertEqual(2, len(commands))
        self.assertEqual([1, 2], [item["attempt"] for item in commands])
        sleep.assert_called_once_with(0.01)

    def test_force_with_lease_push_uses_expected_old_head(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state.json"
            out = root / "push.json"
            state.write_text(
                json.dumps({"ownerRepo": "owner/repo", "number": 7, "view": {"headRefName": "feature", "headRefOid": "old"}}),
                encoding="utf-8",
            )
            calls = []

            def fake_run(cmd, cwd):
                calls.append(cmd)
                if cmd[:3] == ["git", "status", "--short"]:
                    return {"ok": True, "stdout": "", "stderr": "", "returncode": 0, "cmd": cmd}
                if cmd[:3] == ["git", "rev-parse", "HEAD"]:
                    return {"ok": True, "stdout": "new\n", "stderr": "", "returncode": 0, "cmd": cmd}
                if cmd[:3] == ["git", "branch", "--show-current"]:
                    return {"ok": True, "stdout": "feature\n", "stderr": "", "returncode": 0, "cmd": cmd}
                if cmd[:3] == ["git", "remote", "get-url"]:
                    return {"ok": True, "stdout": "https://github.com/owner/repo.git\n", "stderr": "", "returncode": 0, "cmd": cmd}
                if cmd[:4] == ["gh", "pr", "view", "7"] and len([c for c in calls if c[:4] == ["gh", "pr", "view", "7"]]) == 1:
                    return {"ok": True, "stdout": "old\n", "stderr": "", "returncode": 0, "cmd": cmd}
                if cmd[:2] == ["git", "push"]:
                    return {"ok": True, "stdout": "", "stderr": "", "returncode": 0, "cmd": cmd}
                return {"ok": True, "stdout": "new\n", "stderr": "", "returncode": 0, "cmd": cmd}

            argv = [
                "push_pr_head.py",
                "--repo",
                str(root),
                "--state-json",
                str(state),
                "--force-with-lease",
                "--expected-old-head",
                "old",
                "--readback-delay",
                "0",
                "--out",
                str(out),
            ]
            with patch.object(sys, "argv", argv), patch("push_pr_head.run", fake_run):
                code = main()

            self.assertEqual(0, code)
            self.assertIn(["git", "push", "--force-with-lease=feature:old", "origin", "HEAD:feature"], calls)
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual("new", result["prHeadAfterPush"])

    def test_push_blocks_when_remote_head_moved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state.json"
            out = root / "push.json"
            state.write_text(
                json.dumps({"ownerRepo": "owner/repo", "number": 7, "view": {"headRefName": "feature", "headRefOid": "old"}}),
                encoding="utf-8",
            )

            def fake_run(cmd, cwd):
                if cmd[:3] == ["git", "status", "--short"]:
                    return {"ok": True, "stdout": "", "stderr": "", "returncode": 0, "cmd": cmd}
                if cmd[:3] == ["git", "rev-parse", "HEAD"]:
                    return {"ok": True, "stdout": "new\n", "stderr": "", "returncode": 0, "cmd": cmd}
                if cmd[:3] == ["git", "branch", "--show-current"]:
                    return {"ok": True, "stdout": "feature\n", "stderr": "", "returncode": 0, "cmd": cmd}
                if cmd[:3] == ["git", "remote", "get-url"]:
                    return {"ok": True, "stdout": "https://github.com/owner/repo.git\n", "stderr": "", "returncode": 0, "cmd": cmd}
                return {"ok": True, "stdout": "moved\n", "stderr": "", "returncode": 0, "cmd": cmd}

            argv = [
                "push_pr_head.py",
                "--repo",
                str(root),
                "--state-json",
                str(state),
                "--expected-old-head",
                "old",
                "--out",
                str(out),
            ]
            with patch.object(sys, "argv", argv), patch("push_pr_head.run", fake_run):
                code = main()

            self.assertEqual(1, code)
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual("PR head changed before push", result["blocked"])
            self.assertEqual("moved", result["currentRemoteHead"])


RECORDED_SCOPES = "gist, read:org, repo, write:packages"


class WorkflowScopeTests(unittest.TestCase):
    @staticmethod
    def _push(remote_url: str, changed: str, scopes: str) -> tuple[int, dict, list[list[str]]]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state = root / "state.json"
            out = root / "push.json"
            state.write_text(
                json.dumps({"ownerRepo": "owner/repo", "number": 7, "view": {"headRefName": "feature", "headRefOid": "old"}}),
                encoding="utf-8",
            )
            calls: list[list[str]] = []
            replies = {
                ("git", "status"): "",
                ("git", "rev-parse"): "new\n",
                ("git", "branch"): "feature\n",
                ("git", "remote"): remote_url + "\n",
                ("git", "diff"): changed,
                ("gh", "api"): f"HTTP/2.0 200 OK\nX-Accepted-Oauth-Scopes: \nX-Oauth-Scopes: {scopes}\n\n{{\"login\": \"octocat\"}}",
                ("git", "push"): "",
            }
            pr_views = iter(["old\n", "new\n"])

            def fake_run(cmd, cwd):
                calls.append(cmd)
                stdout = next(pr_views) if cmd[:3] == ["gh", "pr", "view"] else replies[(cmd[0], cmd[1])]
                return {"ok": True, "stdout": stdout, "stderr": "", "returncode": 0, "cmd": cmd, "cwd": str(cwd)}

            argv = ["push_pr_head.py", "--repo", str(root), "--state-json", str(state), "--readback-delay", "0", "--out", str(out)]
            with patch.object(sys, "argv", argv), patch("push_pr_head.run", fake_run), patch("push_pr_head.ssh_hostname", return_value="github.com"):
                code = main()
            return code, json.loads(out.read_text(encoding="utf-8")), calls

    def test_https_push_of_workflow_file_without_scope_is_blocked_before_push(self) -> None:
        code, result, calls = self._push("https://github.com/owner/repo.git", ".github/workflows/ci.yml\nsrc/a.py\n", RECORDED_SCOPES)
        self.assertEqual(1, code)
        self.assertEqual([".github/workflows/ci.yml"], result["workflowPaths"])
        self.assertEqual(["gist", "read:org", "repo", "write:packages"], result["tokenScopes"])
        self.assertIn("gh auth refresh -h github.com -s workflow", result["blocked"])
        self.assertNotIn("push", [cmd[1] for cmd in calls if cmd[0] == "git"])

    def test_https_push_of_workflow_file_with_scope_pushes(self) -> None:
        code, result, calls = self._push("https://github.com/owner/repo.git", ".github/workflows/ci.yml\n", f"{RECORDED_SCOPES}, workflow")
        self.assertEqual(0, code, result)
        self.assertIn(["git", "push", "origin", "HEAD:feature"], calls)
        self.assertEqual("new", result["prHeadAfterPush"])

    def test_ssh_push_of_workflow_file_skips_scope_probe(self) -> None:
        code, result, calls = self._push("git@github.com:owner/repo.git", ".github/workflows/ci.yml\n", RECORDED_SCOPES)
        self.assertEqual(0, code, result)
        self.assertNotIn(["gh", "api", "--include", "user"], calls)

    def test_https_push_without_workflow_files_skips_scope_probe(self) -> None:
        code, result, calls = self._push("https://github.com/owner/repo.git", "src/a.py\n", RECORDED_SCOPES)
        self.assertEqual(0, code, result)
        self.assertNotIn(["gh", "api", "--include", "user"], calls)



class RemoteIdentityTests(unittest.TestCase):
    def test_ssh_alias_resolving_to_github_matches_owner_repo(self) -> None:
        with patch("push_pr_head.ssh_hostname", return_value="github.com"):
            self.assertEqual("acme/widgets", owner_repo_from_remote("git@personal-github:Acme/Widgets.git"))

    def test_ssh_alias_resolving_elsewhere_is_rejected(self) -> None:
        with patch("push_pr_head.ssh_hostname", return_value="gitlab.example.com"):
            self.assertEqual("", owner_repo_from_remote("git@work-git:Acme/Widgets.git"))



if __name__ == "__main__":
    unittest.main()
