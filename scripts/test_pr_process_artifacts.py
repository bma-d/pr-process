import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from build_auto_fix_plan import build_plan
from build_comment_ledger import build_ledger
from build_review_comment_packet import build_packet
from build_stacked_terminal_merge_ledger import build_ledger as build_stacked_merge_ledger
from build_plan_review_packet import is_prose_path, plan_root
from build_publish_readiness import build_readiness
from build_side_effects_plan import build_plan as build_side_effects_plan
from commit_temp_changes import SECRET_PATH_RE, TEST_PATH_RE, allowed_paths_from_json
from init_own_recheck_ledger import build_ledger as build_own_recheck_ledger
from merge_comment_verification_results import merge_results
from validate_ledger_schema import validate


class ArtifactScriptTests(unittest.TestCase):
    def test_build_comment_ledger_preserves_thread_ids(self) -> None:
        state = {
            "ownerRepo": "owner/repo",
            "number": 1,
            "view": {"headRefOid": "head", "baseRefName": "main", "headRefName": "feature"},
            "materialComments": [
                {
                    "claimKey": "src/a.ts:abc",
                    "author": "coderabbitai[bot]",
                    "authorType": "automated bot",
                    "source": "review-thread",
                    "body": "This should handle null.",
                    "path": "src/a.ts",
                    "line": 10,
                    "reviewThreadId": "thread-1",
                    "duplicateThreadIds": ["thread-1", "thread-2"],
                }
            ],
        }

        ledger = build_ledger(state, "all-material")

        self.assertEqual("pr-process.comment-ledger.v1", ledger["schemaVersion"])
        self.assertEqual("thread-1", ledger["items"][0]["reviewThreadId"])
        self.assertEqual(["thread-1", "thread-2"], ledger["items"][0]["duplicateThreadIds"])
        self.assertTrue(validate(ledger)[0])

    def test_build_comment_ledger_dedupes_review_comment_thread_aliases(self) -> None:
        state = {
            "ownerRepo": "owner/repo",
            "number": 1,
            "view": {"headRefOid": "head", "baseRefName": "main", "headRefName": "feature"},
            "materialComments": [
                {
                    "id": 123,
                    "claimKey": "src/a.ts:10:RIGHT:head:abc",
                    "author": "reviewer",
                    "authorType": "human",
                    "source": "review-comment",
                    "body": "Rename this method.",
                    "path": "src/a.ts",
                    "line": 10,
                    "side": "RIGHT",
                    "commitId": "head",
                    "url": "https://github.test/comment",
                },
                {
                    "id": 123,
                    "claimKey": "src/a.ts:10:no-side:head:abc",
                    "author": "reviewer",
                    "authorType": "human",
                    "source": "review-thread",
                    "body": "Rename this method.",
                    "path": "src/a.ts",
                    "line": 10,
                    "commitId": "head",
                    "url": "https://github.test/comment",
                    "reviewThreadId": "thread-123",
                    "threadResolved": False,
                },
            ],
        }

        ledger = build_ledger(state, "all-material")

        self.assertEqual(1, len(ledger["items"]))
        item = ledger["items"][0]
        self.assertEqual(123, item["id"])
        self.assertEqual("review-comment", item["source"])
        self.assertEqual("src/a.ts", item["path"])
        self.assertEqual("RIGHT", item["side"])
        self.assertEqual("thread-123", item["reviewThreadId"])
        self.assertEqual(["thread-123"], item["duplicateThreadIds"])
        self.assertTrue(validate(ledger)[0])

    def test_latest_bot_ledger_keeps_only_latest_bot_claim(self) -> None:
        state = {
            "materialComments": [
                {
                    "claimKey": "old",
                    "author": "coderabbitai[bot]",
                    "authorType": "automated bot",
                    "source": "review-thread",
                    "body": "old",
                    "createdAt": "2026-01-01T00:00:00Z",
                    "duplicateThreadResolved": [False],
                },
                {
                    "claimKey": "new",
                    "author": "augmentcode[bot]",
                    "authorType": "automated bot",
                    "source": "review-thread",
                    "body": "new",
                    "createdAt": "2026-01-02T00:00:00Z",
                    "duplicateThreadResolved": [False],
                },
            ]
        }

        ledger = build_ledger(state, "latest-bot")

        self.assertEqual(1, len(ledger["items"]))
        self.assertEqual("augmentcode[bot]", ledger["items"][0]["author"])

    def test_latest_bot_ledger_preserves_review_thread_alias(self) -> None:
        state = {
            "materialComments": [
                {
                    "id": 123,
                    "claimKey": "src/a.ts:10:RIGHT:head:abc",
                    "author": "coderabbitai[bot]",
                    "authorType": "automated bot",
                    "source": "review-comment",
                    "body": "Rename this method.",
                    "path": "src/a.ts",
                    "line": 10,
                    "side": "RIGHT",
                    "createdAt": "2026-01-02T00:00:00Z",
                    "duplicateThreadResolved": [False],
                },
                {
                    "id": 123,
                    "claimKey": "src/a.ts:10:no-side:head:abc",
                    "author": "coderabbitai[bot]",
                    "authorType": "automated bot",
                    "source": "review-thread",
                    "body": "Rename this method.",
                    "path": "src/a.ts",
                    "line": 10,
                    "createdAt": "2026-01-02T00:00:01Z",
                    "reviewThreadId": "thread-123",
                    "threadResolved": False,
                    "duplicateThreadResolved": [False],
                },
            ],
        }

        ledger = build_ledger(state, "latest-bot")

        self.assertEqual(1, len(ledger["items"]))
        self.assertEqual("RIGHT", ledger["items"][0]["side"])
        self.assertEqual("thread-123", ledger["items"][0]["reviewThreadId"])
        self.assertEqual(["thread-123"], ledger["items"][0]["duplicateThreadIds"])
        self.assertTrue(validate(ledger)[0])

    def test_merge_comment_verification_results_updates_all_ledger_items(self) -> None:
        ledger = build_ledger(
            {
                "ownerRepo": "owner/repo",
                "number": 1,
                "view": {"headRefOid": "head", "baseRefName": "main", "headRefName": "feature"},
                "materialComments": [
                    {"claimKey": "a", "body": "fix a", "path": "a.py"},
                    {"claimKey": "b", "body": "fix b", "path": "b.py"},
                ],
            },
            "all-material",
        )
        keys = [item["key"] for item in ledger["items"]]

        merged = merge_results(
            ledger,
            [
                [
                    {"key": keys[0], "status": "verified", "evidence": "a.py still has the issue", "fix_hint": "fix a"},
                    {"key": keys[1], "status": "stale", "evidence": "b.py behavior is gone"},
                ]
            ],
        )

        self.assertEqual("verified", merged["items"][0]["verification"])
        self.assertEqual("", merged["items"][0]["resolution"])
        self.assertEqual("fix a", merged["items"][0]["fixHint"])
        self.assertEqual("stale", merged["items"][1]["resolution"])
        self.assertTrue(validate(merged)[0])

    def test_merge_comment_verification_results_requires_exact_key_coverage(self) -> None:
        ledger = {"schemaVersion": "pr-process.comment-ledger.v1", "pr": {}, "items": [{"key": "a"}]}

        with self.assertRaisesRegex(ValueError, "missing verification results"):
            merge_results(ledger, [[{"key": "b", "status": "stale", "evidence": "gone"}]])

    def test_own_recheck_ledger_requires_resolution_comment_field(self) -> None:
        ledger = build_own_recheck_ledger(
            {
                "ownerRepo": "owner/repo",
                "number": 1,
                "ownRecheckLedger": [{"id": 7, "reviewThreadId": "thread-7"}],
            }
        )

        self.assertEqual("", ledger["items"][0]["resolutionComment"])
        self.assertTrue(validate(ledger)[0])

    def test_own_recheck_candidate_resolution_requires_comment(self) -> None:
        ok, errors = validate(
            {
                "schemaVersion": "pr-process.own-recheck-ledger.v1",
                "pr": {},
                "items": [
                    {
                        "id": 7,
                        "status": "addressed",
                        "laterCommitEvidence": ["abc"],
                        "latestHeadEvidence": "head contains fix",
                        "resolutionAction": "candidate-resolve-thread",
                        "resolutionComment": "",
                    }
                ],
            }
        )

        self.assertFalse(ok)
        self.assertIn("items[0].resolutionComment required for candidate-resolve-thread", errors)

    def test_stacked_terminal_merge_ledger_validates_auto_deleted_heads(self) -> None:
        ledger = build_stacked_merge_ledger(
            {
                "repo": "owner/repo",
                "tempClone": "/tmp/pr-process/repo",
                "prs": [
                    {
                        "number": 1,
                        "title": "docs: bottom",
                        "headRefName": "feature/bottom",
                        "originalHead": "aaa",
                        "readBackHead": "aaa",
                        "superReview": {
                            "reviewedHead": "aaa",
                            "artifact": "/tmp/pr-process/review-1.json",
                            "decision": "clean",
                            "unresolvedMaterialFindings": [],
                        },
                        "retargetedBase": "main",
                        "state": "MERGED",
                        "mergeCommit": "merge-a",
                        "mergedAt": "2026-06-25T10:00:00Z",
                    },
                    {
                        "number": 2,
                        "title": "feat: top",
                        "headRefName": "feature/top",
                        "originalHead": "bbb",
                        "rebasedHead": "ccc",
                        "pushedHead": "ccc",
                        "readBackHead": "ccc",
                        "superReview": {
                            "reviewedHead": "ccc",
                            "artifact": "/tmp/pr-process/review-2.json",
                            "decision": "clean",
                            "unresolvedMaterialFindings": [],
                        },
                        "retargetedBase": "main",
                        "state": "MERGED",
                        "mergeCommit": "merge-b",
                        "mergedAt": "2026-06-25T10:01:00Z",
                    },
                ],
                "branchDeletion": {
                    "explicitlyRequested": False,
                    "ghDeleteBranchFlagUsed": False,
                    "remoteHeadsPresentAfterMerge": [],
                },
                "finalBase": {"branch": "main", "head": "merge-b"},
            }
        )

        ok, errors = validate(ledger)

        self.assertTrue(ok, errors)
        self.assertEqual([1, 2], ledger["mergeStack"])
        self.assertEqual(["feature/bottom", "feature/top"], ledger["branchDeletion"]["autoDeletedOrExternallyDeletedHeads"])
        self.assertEqual([], ledger["branchDeletion"]["unexpectedDeletedHeads"])

    def test_stacked_terminal_merge_ledger_rejects_agent_branch_delete_without_authorization(self) -> None:
        ledger = build_stacked_merge_ledger(
            {
                "repo": "owner/repo",
                "tempClone": "/tmp/pr-process/repo",
                "prs": [
                    {
                        "number": 1,
                        "title": "docs: bottom",
                        "headRefName": "feature/bottom",
                        "originalHead": "aaa",
                        "readBackHead": "aaa",
                        "superReview": {
                            "reviewedHead": "aaa",
                            "artifact": "/tmp/pr-process/review-1.json",
                            "decision": "clean",
                            "unresolvedMaterialFindings": [],
                        },
                        "retargetedBase": "main",
                        "state": "MERGED",
                        "mergeCommit": "merge-a",
                        "mergedAt": "2026-06-25T10:00:00Z",
                    }
                ],
                "branchDeletion": {
                    "explicitlyRequested": False,
                    "ghDeleteBranchFlagUsed": True,
                    "remoteHeadsPresentAfterMerge": [],
                },
                "finalBase": {"branch": "main", "head": "merge-a"},
            }
        )

        ok, errors = validate(ledger)

        self.assertFalse(ok)
        self.assertIn("branchDeletion.unexpectedDeletedHeads must be empty unless branch deletion was explicitly requested", errors)

    def test_stacked_terminal_merge_ledger_rejects_merge_without_super_review(self) -> None:
        ledger = build_stacked_merge_ledger(
            {
                "repo": "owner/repo",
                "tempClone": "/tmp/pr-process/repo",
                "prs": [
                    {
                        "number": 1,
                        "title": "feat: missing review",
                        "headRefName": "feature/missing-review",
                        "originalHead": "aaa",
                        "readBackHead": "aaa",
                        "retargetedBase": "main",
                        "state": "MERGED",
                        "mergeCommit": "merge-a",
                        "mergedAt": "2026-06-25T10:00:00Z",
                    }
                ],
                "branchDeletion": {
                    "explicitlyRequested": False,
                    "ghDeleteBranchFlagUsed": False,
                    "remoteHeadsPresentAfterMerge": ["feature/missing-review"],
                },
                "finalBase": {"branch": "main", "head": "merge-a"},
            }
        )

        ok, errors = validate(ledger)

        self.assertFalse(ok)
        self.assertIn("prs[0].superReview missing for merged PR", errors)

    def test_stacked_terminal_merge_ledger_rejects_stale_super_review_head(self) -> None:
        ledger = build_stacked_merge_ledger(
            {
                "repo": "owner/repo",
                "tempClone": "/tmp/pr-process/repo",
                "prs": [
                    {
                        "number": 1,
                        "title": "feat: stale review",
                        "headRefName": "feature/stale-review",
                        "originalHead": "aaa",
                        "readBackHead": "bbb",
                        "superReview": {
                            "reviewedHead": "aaa",
                            "artifact": "/tmp/pr-process/review-1.json",
                            "decision": "clean",
                            "unresolvedMaterialFindings": [],
                        },
                        "retargetedBase": "main",
                        "state": "MERGED",
                        "mergeCommit": "merge-a",
                        "mergedAt": "2026-06-25T10:00:00Z",
                    }
                ],
                "branchDeletion": {
                    "explicitlyRequested": False,
                    "ghDeleteBranchFlagUsed": False,
                    "remoteHeadsPresentAfterMerge": ["feature/stale-review"],
                },
                "finalBase": {"branch": "main", "head": "merge-a"},
            }
        )

        ok, errors = validate(ledger)

        self.assertFalse(ok)
        self.assertIn("prs[0].superReview.reviewedHead must match readBackHead", errors)

    def test_build_auto_fix_plan_skips_report_only(self) -> None:
        plan = build_plan(
            [
                {"id": "A", "status": "valid", "file": "src/a.ts", "title": "Fix A"},
                {"id": "B", "status": "valid", "reportOnly": True, "title": "Report B"},
                {
                    "id": "C",
                    "status": "valid",
                    "changeBudgetDisposition": "reportOnlyScopeExpansion",
                    "title": "Report C",
                },
            ],
            {"originalIntent": "Fix the reported regression."},
        )

        self.assertEqual(["A"], [row["id"] for row in plan["fixGroups"]])
        self.assertEqual(["B", "C"], [row["id"] for row in plan["skipped"]])
        self.assertEqual(["B", "C"], [row["id"] for row in plan["reportOnlyScopeExpansions"]])
        self.assertEqual({"originalIntent": "Fix the reported regression."}, plan["changeBudget"])

    def test_build_auto_fix_plan_skips_ask_user_actions(self) -> None:
        plan = build_plan(
            [
                {"id": "A", "status": "valid", "action": "ask-user", "file": "src/a.ts"},
                {"id": "B", "status": "validated-caveated", "finalAction": "askUser"},
            ],
            {"originalIntent": "Fix only authorized findings."},
        )

        self.assertFalse(plan["ok"])
        self.assertEqual([], plan["fixGroups"])
        self.assertEqual(["A", "B"], [row["id"] for row in plan["skipped"]])
        self.assertEqual(
            ["ask-user authorization needed", "ask-user authorization needed"],
            [row["reason"] for row in plan["skipped"]],
        )

    def test_plan_review_packet_accepts_root_plan_docs(self) -> None:
        self.assertTrue(is_prose_path("ROADMAP.md"))
        self.assertEqual("ROADMAP.md", plan_root("ROADMAP.md"))

    def test_build_review_comment_packet_dedupes_and_preserves_anchors(self) -> None:
        packet = build_packet(
            [
                {"title": "Bug", "body": "Bug", "file": "src/a.ts", "line": 4},
                {"title": "Bug", "body": "Bug", "file": "src/a.ts", "line": 4},
                {"title": "Body only"},
            ]
        )

        self.assertEqual(1, len(packet["inlineComments"]))
        self.assertEqual(1, len(packet["bodyFindings"]))
        self.assertEqual(4, packet["inlineComments"][0]["line"])

    def test_build_review_comment_packet_has_intake_contract(self) -> None:
        packet = build_packet(
            [{"title": "Bug", "body": "Bug", "file": "src/a.ts", "line": 4, "evidence": "current head still fails"}],
            {
                "ownerRepo": "owner/repo",
                "number": 7,
                "contractVersion": "pr-process.state.v1",
                "outDir": "/tmp/out",
                "view": {"headRefOid": "abc123", "baseRefName": "main", "headRefName": "feature"},
            },
        )

        ok, errors = validate(packet)
        self.assertTrue(ok, errors)
        self.assertEqual("owner/repo", packet["ownerRepo"])
        self.assertEqual(7, packet["number"])
        self.assertEqual("abc123", packet["reviewedHeadSha"])

    def test_review_comment_packet_validation_rejects_missing_identity_and_evidence(self) -> None:
        ok, errors = validate(
            {
                "schemaVersion": "pr-process.review-comment-packet.v1",
                "target": {"owner": "", "repo": "", "ownerRepo": "", "number": None, "reviewedHeadSha": ""},
                "ownerRepo": "",
                "number": None,
                "reviewedHeadSha": "",
                "inlineComments": [{"status": "validated", "currentHeadEvidence": "", "anchorRisk": "line-anchor"}],
                "bodyFindings": [],
                "excludedFindings": [],
                "body": "",
            }
        )

        self.assertFalse(ok)
        self.assertIn("ownerRepo empty", errors)
        self.assertIn("inlineComments[0].currentHeadEvidence empty", errors)

    def test_secret_like_paths_are_commit_blockers(self) -> None:
        for path in [".env", ".env.local", ".envrc", ".envrc.local", "dir/.envrc", "certs/prod.pem", "keys/id_ed25519", "config/secrets.json"]:
            with self.subTest(path=path):
                self.assertRegex(path, SECRET_PATH_RE)

    def test_secret_like_path_filter_allows_source_parser_names(self) -> None:
        for path in ["src/credentials_parser.py", "src/secrets_manager.ts", "docs/secrets-handling.md"]:
            with self.subTest(path=path):
                self.assertNotRegex(path, SECRET_PATH_RE)

    def test_commit_temp_changes_blocks_envrc_before_staging(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            (repo / "README.md").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "chore: base"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
            (repo / ".envrc").write_text("SECRET=1\n", encoding="utf-8")
            out = Path(tmp) / "commit.json"

            proc = subprocess.run(
                ["python3", "commit_temp_changes.py", "--repo", str(repo), "--message", "fix: test", "--out", str(out)],
                cwd=Path(__file__).resolve().parent,
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(0, proc.returncode)
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertFalse(result["ok"])
            self.assertIn(".envrc", result["secretLikePaths"])
            staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=repo, text=True, capture_output=True, check=True)
            self.assertEqual("", staged.stdout)

    def test_commit_temp_changes_blocks_nested_env_before_staging(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            (repo / "README.md").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "add", "README.md"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "chore: base"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
            (repo / "dir").mkdir()
            (repo / "dir" / ".env").write_text("SECRET=1\n", encoding="utf-8")
            out = Path(tmp) / "commit.json"

            proc = subprocess.run(
                ["python3", "commit_temp_changes.py", "--repo", str(repo), "--message", "fix: test", "--out", str(out)],
                cwd=Path(__file__).resolve().parent,
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(0, proc.returncode)
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertFalse(result["ok"])
            self.assertIn("dir/.env", result["secretLikePaths"])
            staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=repo, text=True, capture_output=True, check=True)
            self.assertEqual("", staged.stdout)

    def test_commit_temp_changes_blocks_setup_induced_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            (repo / "package-lock.json").write_text("{}\n", encoding="utf-8")
            subprocess.run(["git", "add", "package-lock.json"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "chore: base"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
            (repo / "package-lock.json").write_text('{"changed":true}\n', encoding="utf-8")
            temp_clone = Path(tmp) / "temp-clone.json"
            temp_clone.write_text(json.dumps({"setupBaseline": {"setupInducedChanges": ["package-lock.json"]}}), encoding="utf-8")
            out = Path(tmp) / "commit.json"

            proc = subprocess.run(
                ["python3", "commit_temp_changes.py", "--repo", str(repo), "--message", "fix: test", "--temp-clone-json", str(temp_clone), "--out", str(out)],
                cwd=Path(__file__).resolve().parent,
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(0, proc.returncode)
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual("setup-induced changes are present; adopt them explicitly before committing", result["blocked"])

    def test_commit_allowlist_reads_rebase_artifact_changed_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "rebase.json"
            artifact.write_text(
                json.dumps(
                    {
                        "artifacts": {
                            "changedFiles": ["src/a.ts", {"path": "src/b.ts"}],
                            "resolvedConflictFiles": ["src/conflict.ts"],
                        }
                    }
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                ["src/a.ts", "src/b.ts", "src/conflict.ts"],
                allowed_paths_from_json(str(artifact)),
            )

    def test_commit_allowlist_reads_auto_fix_group_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "auto-fix.json"
            artifact.write_text(
                json.dumps({"fixGroups": [{"id": "fix-1", "files": ["src/a.ts", "src/b.ts"]}]}),
                encoding="utf-8",
            )

            self.assertEqual(["src/a.ts", "src/b.ts"], allowed_paths_from_json(str(artifact)))

    def test_comment_ledger_allowlist_includes_explicit_supporting_tests(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            artifact = Path(tmp) / "comment-ledger.json"
            artifact.write_text(
                json.dumps(
                    {
                        "schemaVersion": "pr-process.comment-ledger.v1",
                        "testPaths": ["tests/test_service.py"],
                        "items": [
                            {
                                "path": "src/service.py",
                                "testPaths": ["src/service.test.ts"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                ["src/service.py", "src/service.test.ts", "tests/test_service.py"],
                allowed_paths_from_json(str(artifact)),
            )

    def test_explicit_test_path_contract_accepts_common_conventions(self) -> None:
        for path in [
            "tests/test_service.py",
            "src/service.test.ts",
            "pkg/service_test.go",
            "spec/service_spec.rb",
        ]:
            with self.subTest(path=path):
                self.assertRegex(path, TEST_PATH_RE)
        self.assertNotRegex("src/service.py", TEST_PATH_RE)

    def test_commit_temp_changes_stages_comment_fix_with_explicit_test_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root / "repo"
            (repo / "src").mkdir(parents=True)
            (repo / "tests").mkdir()
            subprocess.run(["git", "init"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            (repo / "src" / "service.py").write_text("base\n", encoding="utf-8")
            (repo / "tests" / "test_service.py").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "add", "src/service.py", "tests/test_service.py"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "chore: base"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
            (repo / "src" / "service.py").write_text("fixed\n", encoding="utf-8")
            (repo / "tests" / "test_service.py").write_text("covered\n", encoding="utf-8")
            ledger = root / "comment-ledger.json"
            ledger.write_text(
                json.dumps(
                    {
                        "schemaVersion": "pr-process.comment-ledger.v1",
                        "testPaths": ["tests/test_service.py"],
                        "items": [{"path": "src/service.py"}],
                    }
                ),
                encoding="utf-8",
            )
            out = root / "commit.json"

            proc = subprocess.run(
                [
                    "python3",
                    "commit_temp_changes.py",
                    "--repo",
                    str(repo),
                    "--message",
                    "fix: test explicit test paths",
                    "--allowlist-json",
                    str(ledger),
                    "--out",
                    str(out),
                ],
                cwd=Path(__file__).resolve().parent,
                text=True,
                capture_output=True,
            )

            self.assertEqual(0, proc.returncode, proc.stdout + proc.stderr)
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(["src/service.py", "tests/test_service.py"], result["stagedFiles"])
            self.assertEqual(["tests/test_service.py"], result["testPaths"])

    def test_commit_temp_changes_ignores_stale_allowlist_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            (repo / "src").mkdir()
            (repo / "src" / "a.ts").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "add", "src/a.ts"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "chore: base"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
            (repo / "src" / "a.ts").write_text("changed\n", encoding="utf-8")
            artifact = Path(tmp) / "allowlist.json"
            artifact.write_text(
                json.dumps({"artifacts": {"changedFiles": ["src/a.ts", "src/deleted-earlier.ts"]}}),
                encoding="utf-8",
            )
            out = Path(tmp) / "commit.json"

            proc = subprocess.run(
                [
                    "python3",
                    "commit_temp_changes.py",
                    "--repo",
                    str(repo),
                    "--message",
                    "fix: test",
                    "--allowlist-json",
                    str(artifact),
                    "--out",
                    str(out),
                ],
                cwd=Path(__file__).resolve().parent,
                text=True,
                capture_output=True,
            )

            self.assertEqual(0, proc.returncode, proc.stderr)
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertTrue(result["ok"])
            self.assertTrue(result["committed"])
            self.assertEqual(["src/a.ts"], result["stagedFiles"])
            self.assertIn("src/deleted-earlier.ts", result["allowedPaths"])

    def test_commit_temp_changes_reports_hook_dirty_after_commit(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            subprocess.run(["git", "init"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
            subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=repo, check=True)
            subprocess.run(["git", "config", "user.name", "Test"], cwd=repo, check=True)
            (repo / "deno.lock").write_text("{}\n", encoding="utf-8")
            (repo / "src.txt").write_text("base\n", encoding="utf-8")
            subprocess.run(["git", "add", "deno.lock", "src.txt"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "chore: base"], cwd=repo, check=True, stdout=subprocess.DEVNULL)
            hook = repo / ".git" / "hooks" / "pre-commit"
            hook.write_text("#!/bin/sh\nprintf '{\"hook\":true}\\n' > deno.lock\nexit 0\n", encoding="utf-8")
            hook.chmod(0o755)
            (repo / "src.txt").write_text("changed\n", encoding="utf-8")
            out = Path(tmp) / "commit.json"

            proc = subprocess.run(
                ["python3", "commit_temp_changes.py", "--repo", str(repo), "--message", "fix: test", "--out", str(out)],
                cwd=Path(__file__).resolve().parent,
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(0, proc.returncode)
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertFalse(result["ok"])
            self.assertTrue(result["committed"])
            self.assertFalse(result["postCommitClean"])
            self.assertEqual(["deno.lock"], result["postCommitDirtyPaths"])
            self.assertEqual(
                "post-commit hook left uncommitted changes; adopt and commit them or report exact paths",
                result["blocked"],
            )

    def test_build_review_comment_packet_cli_requires_valid_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            findings = root / "findings.json"
            state = root / "state.json"
            out = root / "packet.json"
            findings.write_text(json.dumps([{"title": "Bug", "file": "src/a.ts", "line": 4, "evidence": "head fails"}]), encoding="utf-8")
            state.write_text(json.dumps({"contractVersion": "pr-process.state.v1"}), encoding="utf-8")

            proc = subprocess.run(
                ["python3", "build_review_comment_packet.py", "--findings-json", str(findings), "--state-json", str(state), "--out", str(out)],
                cwd=Path(__file__).resolve().parent,
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(0, proc.returncode)
            self.assertIn("ownerRepo empty", proc.stdout)
            self.assertFalse(out.exists())

    def test_publish_readiness_blocks_self_approval(self) -> None:
        readiness = build_readiness(
            {
                "ownerRepo": "owner/repo",
                "number": 1,
                "authenticatedUser": "me",
                "view": {"author": {"login": "me"}, "headRefOid": "head"},
            },
            "approve",
        )

        self.assertFalse(readiness["ok"])
        self.assertEqual(["self-owned approval is blocked"], readiness["blockers"])

    def test_publish_readiness_blocks_unsafe_merge_and_missing_push_readback(self) -> None:
        readiness = build_readiness(
            {
                "ownerRepo": "owner/repo",
                "number": 1,
                "authenticatedUser": "reviewer",
                "view": {
                    "author": {"login": "author"},
                    "headRefName": "feature",
                    "mergeable": "CONFLICTING",
                    "mergeStateStatus": "DIRTY",
                    "statusCheckRollup": [{"conclusion": "FAILURE", "name": "ci"}],
                },
            },
            "push and merge",
        )

        self.assertFalse(readiness["ok"])
        self.assertIn("mergeability blocks merge", readiness["blockers"])
        self.assertIn("push readback is missing or does not match pushed commit", readiness["blockers"])

    def test_publish_readiness_uses_route_plan_denials(self) -> None:
        readiness = build_readiness(
            {
                "ownerRepo": "owner/repo",
                "number": 1,
                "routePlan": {
                    "sideEffectAuthorization": {
                        "requested": [],
                        "denied": ["push", "merge"],
                        "ambiguous": [],
                    }
                },
                "view": {"headRefName": "feature"},
            },
            "do not push or merge",
        )

        self.assertEqual([], readiness["requestedActions"])
        self.assertEqual(["merge", "push"], readiness["deniedActions"])
        self.assertNotIn("push readback is missing or does not match pushed commit", readiness["blockers"])

    def test_publish_readiness_blocks_pending_merge_checks(self) -> None:
        readiness = build_readiness(
            {
                "ownerRepo": "owner/repo",
                "number": 1,
                "routePlan": {"sideEffectAuthorization": {"requested": ["merge"], "denied": [], "ambiguous": []}},
                "view": {"headRefName": "feature", "statusCheckRollup": [{"name": "ci", "status": "IN_PROGRESS", "conclusion": None}]},
            },
            "",
        )

        self.assertFalse(readiness["ok"])
        self.assertIn("pending checks block requested merge/approval side effect", readiness["blockers"])

    def test_publish_readiness_uses_push_readback_as_current_head(self) -> None:
        readiness = build_readiness(
            {
                "ownerRepo": "owner/repo",
                "number": 1,
                "routePlan": {"sideEffectAuthorization": {"requested": ["push"], "denied": [], "ambiguous": []}},
                "view": {"headRefName": "feature", "headRefOid": "old-head"},
            },
            "",
            commit={"commit": "new-head"},
            push={"pushedCommit": "new-head", "prHeadAfterPush": "new-head"},
        )

        self.assertTrue(readiness["ok"])
        self.assertEqual("new-head", readiness["pr"]["headSha"])
        self.assertEqual("old-head", readiness["pr"]["sourceHeadSha"])
        self.assertEqual("new-head", readiness["commit"]["commitFull"])

    def test_publish_readiness_blocks_malformed_commit_artifact(self) -> None:
        readiness = build_readiness(
            {
                "ownerRepo": "owner/repo",
                "number": 1,
                "routePlan": {"sideEffectAuthorization": {"requested": ["publish-readiness"], "denied": [], "ambiguous": []}},
                "view": {"headRefName": "feature", "headRefOid": "head"},
            },
            "",
            commit={"message": "fix: missing sha"},
        )

        self.assertFalse(readiness["ok"])
        self.assertIn("commit artifact missing commit sha", readiness["blockers"])

    def test_side_effects_plan_exposes_unconsumed_requests(self) -> None:
        plan = build_side_effects_plan(
            {"routePlan": {"initialDispatch": "super-review", "sideEffectRequests": ["post"], "sideEffectAuthorization": {"requested": ["post"]}}},
            {},
        )

        self.assertFalse(plan["ok"])
        self.assertEqual(["post"], plan["requestedActions"])
        self.assertEqual("blocked", plan["actions"][0]["status"])

    def test_side_effects_plan_marks_post_ready_when_review_comment_packet_exists(self) -> None:
        plan = build_side_effects_plan(
            {"routePlan": {"initialDispatch": "super-review", "sideEffectAuthorization": {"requested": ["post"], "denied": [], "ambiguous": []}}},
            {
                "prCommentPacket": {
                    "schemaVersion": "pr-process.review-comment-packet.v1",
                    "ownerRepo": "owner/repo",
                    "number": 1,
                    "reviewedHeadSha": "head",
                }
            },
        )

        self.assertTrue(plan["ok"])
        self.assertEqual(["post"], plan["requestedActions"])
        self.assertEqual("ready", plan["actions"][0]["status"])
        self.assertEqual("review-posting-skill", plan["actions"][0]["consumer"])

    def test_publish_readiness_allows_request_changes_with_failing_checks(self) -> None:
        readiness = build_readiness(
            {
                "ownerRepo": "owner/repo",
                "number": 1,
                "authenticatedUser": "reviewer",
                "view": {
                    "author": {"login": "author"},
                    "headRefName": "feature",
                    "statusCheckRollup": [{"conclusion": "FAILURE", "name": "ci"}],
                },
            },
            "request changes",
        )

        self.assertTrue(readiness["ok"])
        self.assertEqual([], readiness["blockers"])

    def test_validate_rejects_unknown_schema_and_publish_missing_fields(self) -> None:
        ok, errors = validate({"schemaVersion": "unknown.v1"})
        self.assertFalse(ok)
        self.assertIn("unknown schemaVersion unknown.v1", errors)

        ok, errors = validate({"schemaVersion": "pr-process.publish-readiness.v1"})
        self.assertFalse(ok)
        self.assertIn("target missing", errors)


if __name__ == "__main__":
    unittest.main()
