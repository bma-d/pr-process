import subprocess
import tempfile
import unittest
from pathlib import Path

from rebase_or_update_base import build_artifact


class RebaseOrUpdateBaseTests(unittest.TestCase):
    def run_git(self, cwd: Path, *args: str) -> str:
        proc = subprocess.run(["git", *args], cwd=cwd, check=True, text=True, capture_output=True)
        return proc.stdout.strip()

    def test_plan_mode_fetches_base_and_never_pushes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            origin = root / "origin.git"
            repo = root / "repo"
            self.run_git(root, "init", "--bare", str(origin))
            self.run_git(root, "clone", str(origin), str(repo))
            self.run_git(repo, "config", "user.email", "test@example.com")
            self.run_git(repo, "config", "user.name", "Test")
            (repo / "README.md").write_text("base\n", encoding="utf-8")
            self.run_git(repo, "add", "README.md")
            self.run_git(repo, "commit", "-m", "initial")
            self.run_git(repo, "branch", "-M", "main")
            self.run_git(repo, "push", "origin", "main")

            artifact = build_artifact(repo, "rebase", "main", False, "original-head")

            self.assertTrue(artifact["ok"])
            self.assertFalse(artifact["execute"])
            self.assertFalse(artifact["githubStateChanged"])
            self.assertEqual("original-head", artifact["originalPrHeadSha"])
            self.assertTrue(artifact["fetchedBaseSha"])
            self.assertEqual("plan-only", artifact["verifiedAgainst"])
            self.assertFalse(any(command["cmd"][:2] == ["git", "push"] for command in artifact["commands"]))


if __name__ == "__main__":
    unittest.main()
