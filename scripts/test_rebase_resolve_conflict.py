import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from rebase_resolve_conflict import build


class RebaseResolveConflictTests(unittest.TestCase):
    def run_git(self, cwd: Path, *args: str) -> str:
        proc = subprocess.run(["git", *args], cwd=cwd, check=True, text=True, capture_output=True)
        return proc.stdout.strip()

    def write_state(self, root: Path, **overrides: object) -> Path:
        state = {
            "ownerRepo": "owner/repo",
            "number": 1,
            "route": "needs-clone",
            "downstreamDispatch": "rebase-resolve-conflict",
            "changedPaths": ["file.txt"],
            "prBodyEvidence": {"present": True},
            "view": {
                "baseRefName": "main",
                "headRefName": "feature",
                "headRefOid": "original-head",
                "mergeable": "CONFLICTING",
                "mergeStateStatus": "DIRTY",
            },
            "metrics": {"mergeable": "CONFLICTING", "mergeStateStatus": "DIRTY"},
        }
        state.update(overrides)
        path = root / "state.json"
        path.write_text(json.dumps(state), encoding="utf-8")
        return path

    def init_repo(self, root: Path) -> tuple[Path, Path]:
        origin = root / "origin.git"
        repo = root / "repo"
        self.run_git(root, "init", "--bare", str(origin))
        self.run_git(root, "clone", str(origin), str(repo))
        self.run_git(repo, "config", "user.email", "test@example.com")
        self.run_git(repo, "config", "user.name", "Test")
        (repo / "file.txt").write_text("base\n", encoding="utf-8")
        self.run_git(repo, "add", "file.txt")
        self.run_git(repo, "commit", "-m", "initial")
        self.run_git(repo, "branch", "-M", "main")
        self.run_git(repo, "push", "origin", "main")
        return origin, repo

    def args(self, repo: Path, state: Path, out: Path, **overrides: object) -> SimpleNamespace:
        data = {
            "repo": str(repo),
            "state_json": str(state),
            "phase": "plan",
            "execute": False,
            "allow_dirty_start": False,
            "previous_artifact": "",
            "verification_json": "",
            "commit_json": "",
            "change_budget_json": "",
            "second_reviewer_json": "",
            "iterative_review_result_json": "",
            "out": str(out),
        }
        data.update(overrides)
        return SimpleNamespace(**data)

    def test_plan_builds_iterative_review_packet_without_github_mutation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            state = self.write_state(root)

            result, code = build(self.args(repo, state, root / "artifact.json"))

            self.assertEqual(0, code)
            self.assertTrue(result["ok"])
            self.assertFalse(result["artifacts"]["githubStateChanged"])
            self.assertEqual("plan-only", result["artifacts"]["verifiedAgainst"])
            self.assertEqual("local rebased/conflict-resolved head versus PR base", result["artifacts"]["iterativeReviewPacket"]["target"])
            identity = result["artifacts"]["iterativeReviewPacket"]["repositoryIdentity"]
            self.assertEqual(str(repo.resolve()), identity["repoPath"])
            self.assertEqual(self.run_git(repo, "rev-parse", "HEAD"), identity["headSha"])
            self.assertEqual(self.run_git(repo, "rev-parse", "origin/main"), identity["baseSha"])
            self.assertEqual(f"origin/main...{identity['headSha']}", identity["diffSpec"])
            self.assertEqual(str(repo.resolve()), identity["verificationCwd"])
            self.assertEqual([], result["artifacts"]["resolvedConflictFiles"])
            self.assertEqual([], result["artifacts"]["iterativeReviewPacket"]["packetInputs"]["resolvedConflictFiles"])

    def test_continue_blocks_docs_only_pr_body_with_runtime_changed_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            self.run_git(repo, "checkout", "-b", "feature")
            (repo / "app.ts").write_text("runtime\n", encoding="utf-8")
            self.run_git(repo, "add", "app.ts")
            self.run_git(repo, "commit", "-m", "runtime change")
            state = self.write_state(
                root,
                prBody="No runtime changes. The diff is docs-only.",
            )

            result, code = build(self.args(repo, state, root / "artifact.json", phase="continue", execute=True))

            self.assertEqual(1, code)
            self.assertFalse(result["ok"])
            self.assertEqual("docs_only_source_truth_mismatch", result["errors"][0]["code"])
            self.assertEqual(["app.ts"], result["artifacts"]["sourceTruthDiffClass"]["nonDocChangedFiles"])
            self.assertTrue(result["artifacts"]["iterativeReviewPacket"]["packetInputs"]["sourceTruthDiffClass"]["mismatch"])

    def test_continue_allows_docs_only_pr_body_with_docs_changed_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            self.run_git(repo, "checkout", "-b", "feature")
            docs = repo / "docs" / "plans"
            docs.mkdir(parents=True)
            (docs / "plan.md").write_text("docs\n", encoding="utf-8")
            self.run_git(repo, "add", "docs/plans/plan.md")
            self.run_git(repo, "commit", "-m", "docs change")
            state = self.write_state(
                root,
                prBody="No runtime changes. The diff is docs-only.",
            )

            result, code = build(self.args(repo, state, root / "artifact.json", phase="continue", execute=True))

            self.assertEqual(0, code, result["errors"])
            self.assertTrue(result["ok"])
            self.assertTrue(result["artifacts"]["sourceTruthDiffClass"]["docsOnlyClaimed"])
            self.assertEqual([], result["artifacts"]["sourceTruthDiffClass"]["nonDocChangedFiles"])

    def test_execute_requires_execute_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            state = self.write_state(root)

            result, code = build(self.args(repo, state, root / "artifact.json", phase="execute"))

            self.assertEqual(1, code)
            self.assertFalse(result["ok"])
            self.assertEqual("execute_flag_required", result["errors"][0]["code"])

    def test_execute_requires_planned_base_artifact(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            state = self.write_state(root)

            result, code = build(self.args(repo, state, root / "artifact.json", phase="execute", execute=True))

            self.assertEqual(1, code)
            self.assertFalse(result["ok"])
            self.assertEqual("missing_planned_base_artifact", result["errors"][0]["code"])
            self.assertNotIn(["git", "rebase", "origin/main"], [item["cmd"] for item in result["commands"]])

    def test_execute_blocks_when_base_drifted_after_plan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            state = self.write_state(root)
            plan_path = root / "plan.json"

            plan_result, code = build(self.args(repo, state, plan_path, phase="plan"))
            plan_path.write_text(json.dumps(plan_result), encoding="utf-8")
            self.assertEqual(0, code, plan_result["errors"])
            planned_base = plan_result["artifacts"]["fetchedBaseSha"]

            self.run_git(repo, "checkout", "main")
            (repo / "base.txt").write_text("new base\n", encoding="utf-8")
            self.run_git(repo, "add", "base.txt")
            self.run_git(repo, "commit", "-m", "advance base")
            self.run_git(repo, "push", "origin", "main")

            result, code = build(
                self.args(
                    repo,
                    state,
                    root / "execute.json",
                    phase="execute",
                    execute=True,
                    previous_artifact=str(plan_path),
                )
            )

            self.assertEqual(1, code)
            self.assertFalse(result["ok"])
            self.assertEqual("stale_planned_base", result["errors"][0]["code"])
            details = result["errors"][0]["details"]
            self.assertEqual(planned_base, details["plannedBaseSha"])
            self.assertNotEqual(planned_base, details["fetchedBaseSha"])
            self.assertEqual(planned_base, result["artifacts"]["plannedBaseSha"])
            self.assertEqual(details["fetchedBaseSha"], result["artifacts"]["fetchedBaseSha"])
            self.assertNotIn(["git", "rebase", "origin/main"], [item["cmd"] for item in result["commands"]])

    def test_wrong_dispatch_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            state = self.write_state(root, downstreamDispatch="super-review")

            result, code = build(self.args(repo, state, root / "artifact.json"))

            self.assertEqual(1, code)
            self.assertFalse(result["ok"])
            self.assertEqual("wrong_dispatch", result["errors"][0]["code"])

    def test_continue_requires_execute_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            state = self.write_state(root)

            result, code = build(self.args(repo, state, root / "artifact.json", phase="continue"))

            self.assertEqual(1, code)
            self.assertFalse(result["ok"])
            self.assertEqual("execute_flag_required", result["errors"][0]["code"])

    def test_continue_stages_resolved_conflicts_before_unmerged_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            self.run_git(repo, "checkout", "-b", "feature")
            (repo / "file.txt").write_text("feature\n", encoding="utf-8")
            self.run_git(repo, "commit", "-am", "feature change")
            (repo / "other.txt").write_text("feature-only\n", encoding="utf-8")
            self.run_git(repo, "add", "other.txt")
            self.run_git(repo, "commit", "-m", "feature extra")
            original_head = self.run_git(repo, "rev-parse", "HEAD")
            self.run_git(repo, "checkout", "main")
            (repo / "file.txt").write_text("main\n", encoding="utf-8")
            self.run_git(repo, "commit", "-am", "main change")
            self.run_git(repo, "push", "origin", "main")
            self.run_git(repo, "checkout", "feature")
            state = self.write_state(root, view={
                "baseRefName": "main",
                "headRefName": "feature",
                "headRefOid": original_head,
                "mergeable": "CONFLICTING",
                "mergeStateStatus": "DIRTY",
            })
            execute_path = root / "execute.json"
            plan_path = root / "plan.json"

            plan_result, code = build(self.args(repo, state, plan_path, phase="plan"))
            plan_path.write_text(json.dumps(plan_result), encoding="utf-8")
            self.assertEqual(0, code, plan_result["errors"])

            execute_result, code = build(
                self.args(repo, state, execute_path, phase="execute", execute=True, previous_artifact=str(plan_path))
            )
            execute_path.write_text(json.dumps(execute_result), encoding="utf-8")

            self.assertEqual(1, code)
            self.assertEqual(["file.txt"], execute_result["artifacts"]["conflictFiles"])

            (repo / "file.txt").write_text("resolved\n", encoding="utf-8")
            continue_result, code = build(
                self.args(repo, state, root / "continue.json", phase="continue", execute=True, previous_artifact=str(execute_path))
            )

            self.assertEqual(0, code, continue_result["errors"])
            self.assertTrue(continue_result["ok"])
            self.assertEqual(["file.txt"], continue_result["artifacts"]["conflictFiles"])
            self.assertEqual([], continue_result["artifacts"]["unresolvedConflictFiles"])
            self.assertEqual(["file.txt"], continue_result["artifacts"]["resolvedConflictFiles"])
            self.assertEqual({"file.txt", "other.txt"}, set(continue_result["artifacts"]["changedFiles"]))
            self.assertEqual(
                ["file.txt"],
                continue_result["artifacts"]["iterativeReviewPacket"]["packetInputs"]["conflictFiles"],
            )
            self.assertEqual(
                ["file.txt"],
                continue_result["artifacts"]["iterativeReviewPacket"]["packetInputs"]["resolvedConflictFiles"],
            )

    def test_continue_preserves_prior_verification_and_iterative_review_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            state = self.write_state(root)
            previous = {
                "artifacts": {
                    "verification": {"ok": True, "commands": [{"cmd": "verify"}]},
                    "commit": {"ok": True, "committed": False, "reason": "no changes"},
                    "changeBudget": {"intent": "resolve conflicts"},
                    "secondReviewerOverlay": {"backend": "local", "findings": []},
                    "secondReviewer": {"backend": "local", "findings": []},
                    "iterativeReviewResult": {"stopDecision": "clean", "materialFindings": []},
                }
            }
            previous_path = root / "previous.json"
            previous_path.write_text(json.dumps(previous), encoding="utf-8")
            commit_path = root / "commit.json"
            commit_path.write_text(json.dumps({"ok": True, "committed": False, "reason": "no changes"}), encoding="utf-8")

            result, code = build(
                self.args(
                    repo,
                    state,
                    root / "artifact.json",
                    phase="continue",
                    execute=True,
                    previous_artifact=str(previous_path),
                    commit_json=str(commit_path),
                )
            )

            self.assertEqual(0, code, result["errors"])
            self.assertEqual("continue", result["phase"])
            self.assertEqual("rebase-resolve-conflict", result["route"])
            self.assertEqual(self.run_git(repo, "rev-parse", "HEAD"), result["finalHead"])
            self.assertTrue(result["verificationOk"])
            self.assertFalse(result["committed"])
            self.assertIsNone(result["commit"])
            self.assertIsNone(result["commitFull"])
            self.assertEqual({"ok": True, "commands": [{"cmd": "verify"}]}, result["artifacts"]["verification"])
            self.assertEqual({"ok": True, "committed": False, "reason": "no changes"}, result["artifacts"]["commit"])
            self.assertEqual({"intent": "resolve conflicts"}, result["artifacts"]["changeBudget"])
            self.assertEqual({"backend": "local", "findings": []}, result["artifacts"]["secondReviewerOverlay"])
            self.assertEqual({"backend": "local", "findings": []}, result["artifacts"]["secondReviewer"])
            self.assertEqual({"stopDecision": "clean", "materialFindings": []}, result["artifacts"]["iterativeReviewResult"])

    def test_continue_accepts_change_budget_and_second_reviewer_inputs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            state = self.write_state(root)
            change_budget_path = root / "change-budget.json"
            change_budget_path.write_text(json.dumps({"intent": "resolve conflicts"}), encoding="utf-8")
            second_reviewer_path = root / "second-reviewer.json"
            second_reviewer_path.write_text(json.dumps({"backend": "subagent", "cadence": "active"}), encoding="utf-8")

            result, code = build(
                self.args(
                    repo,
                    state,
                    root / "artifact.json",
                    phase="continue",
                    execute=True,
                    change_budget_json=str(change_budget_path),
                    second_reviewer_json=str(second_reviewer_path),
                )
            )

            self.assertEqual(0, code, result["errors"])
            self.assertEqual({"intent": "resolve conflicts"}, result["artifacts"]["changeBudget"])
            self.assertEqual({"backend": "subagent", "cadence": "active"}, result["artifacts"]["secondReviewerOverlay"])
            self.assertEqual({"backend": "subagent", "cadence": "active"}, result["artifacts"]["secondReviewer"])

    def test_continue_merges_second_reviewer_phase_evidence_without_losing_baselines(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            state = self.write_state(root)
            previous_path = root / "previous.json"
            previous_path.write_text(
                json.dumps(
                    {
                        "artifacts": {
                            "secondReviewerOverlay": {
                                "backend": "subagent",
                                "preEditEvidence": {
                                    "baseline": "pre-edit-head",
                                    "spawnRecord": "pre.json",
                                },
                                "currentGateEvidence": {
                                    "baseline": "first-gate-head",
                                    "allowed": True,
                                },
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            second_reviewer_path = root / "second-reviewer.json"
            second_reviewer_path.write_text(
                json.dumps(
                    {
                        "cadence": "active",
                        "currentGateEvidence": {
                            "baseline": "latest-gate-head",
                            "gateArtifact": "gate.json",
                        },
                        "postEditEvidence": {"baseline_id": "post-edit-head"},
                    }
                ),
                encoding="utf-8",
            )

            result, code = build(
                self.args(
                    repo,
                    state,
                    root / "artifact.json",
                    phase="continue",
                    execute=True,
                    previous_artifact=str(previous_path),
                    second_reviewer_json=str(second_reviewer_path),
                )
            )

            self.assertEqual(0, code, result["errors"])
            second_reviewer = result["artifacts"]["secondReviewerOverlay"]
            self.assertEqual("pre-edit-head", second_reviewer["preEditEvidence"]["baseline"])
            self.assertEqual("pre.json", second_reviewer["preEditEvidence"]["spawnRecord"])
            self.assertEqual("latest-gate-head", second_reviewer["currentGateEvidence"]["baseline"])
            self.assertTrue(second_reviewer["currentGateEvidence"]["allowed"])
            self.assertEqual("gate.json", second_reviewer["currentGateEvidence"]["gateArtifact"])
            self.assertEqual("post-edit-head", second_reviewer["postEditEvidence"]["baseline_id"])
            self.assertEqual(second_reviewer, result["artifacts"]["secondReviewer"])
            self.assertEqual(
                {
                    "preEdit": {"baseline": "pre-edit-head"},
                    "currentGate": {"baseline": "latest-gate-head"},
                    "postEdit": {"baseline": "post-edit-head"},
                },
                result["artifacts"]["secondReviewerBaselines"],
            )

    def test_continue_accepts_iterative_review_result_input(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            state = self.write_state(root)
            iterative_review_path = root / "iterative-review-result.json"
            iterative_review_path.write_text(
                json.dumps({"stopDecision": "clean", "materialFindings": []}),
                encoding="utf-8",
            )

            result, code = build(
                self.args(
                    repo,
                    state,
                    root / "artifact.json",
                    phase="continue",
                    execute=True,
                    iterative_review_result_json=str(iterative_review_path),
                )
            )

            self.assertEqual(0, code, result["errors"])
            self.assertEqual(
                {"stopDecision": "clean", "materialFindings": []},
                result["artifacts"]["iterativeReviewResult"],
            )

    def test_continue_exposes_commit_summary_at_top_level(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _, repo = self.init_repo(root)
            state = self.write_state(root)
            verification_path = root / "verification.json"
            verification_path.write_text(json.dumps({"ok": True}), encoding="utf-8")
            commit_path = root / "commit.json"
            commit_path.write_text(
                json.dumps(
                    {
                        "ok": True,
                        "committed": True,
                        "commit": "abc12345",
                        "commitFull": "abc123456789",
                    }
                ),
                encoding="utf-8",
            )

            result, code = build(
                self.args(
                    repo,
                    state,
                    root / "artifact.json",
                    phase="continue",
                    execute=True,
                    verification_json=str(verification_path),
                    commit_json=str(commit_path),
                )
            )

            self.assertEqual(0, code, result["errors"])
            self.assertTrue(result["verificationOk"])
            self.assertTrue(result["committed"])
            self.assertEqual("abc12345", result["commit"])
            self.assertEqual("abc123456789", result["commitFull"])
            self.assertFalse(result["githubStateChanged"])


if __name__ == "__main__":
    unittest.main()
