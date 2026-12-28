import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from resolve_review_threads import build_plan


class ResolveReviewThreadsPlanTests(unittest.TestCase):
    def test_bot_cleanup_uses_no_reply(self) -> None:
        ledger = [
            {
                "reviewThreadId": "thread-1",
                "status": "fixed",
                "authorType": "automated bot",
                "author": "augmentcode[bot]",
                "evidence": "tests passed",
            }
        ]

        candidates, skipped = build_plan(ledger, False, False, reply_mode="none", author_scope="automated")

        self.assertEqual([], skipped)
        self.assertEqual("thread-1", candidates[0]["threadId"])
        self.assertFalse(candidates[0]["willReply"])

    def test_own_recheck_requires_resolution_comment(self) -> None:
        ledger = [
            {
                "reviewThreadId": "thread-1",
                "status": "addressed",
                "authorType": "human",
                "author": "octocat",
                "evidence": "current head contains the fix",
            }
        ]

        candidates, skipped = build_plan(
            ledger,
            False,
            True,
            reply_mode="required",
            require_resolution_comment=True,
            author_scope="authenticated-user",
            authenticated_user="octocat",
        )

        self.assertEqual([], candidates)
        self.assertEqual("missing resolution comment", skipped[0]["reason"])

    def test_own_recheck_posts_when_comment_present(self) -> None:
        ledger = [
            {
                "reviewThreadId": "thread-1",
                "status": "addressed",
                "authorType": "human",
                "author": "octocat",
                "evidence": "current head contains the fix",
                "resolutionComment": "Rechecked current head; fixed by abc1234.",
            }
        ]

        candidates, skipped = build_plan(
            ledger,
            False,
            True,
            reply_mode="required",
            require_resolution_comment=True,
            author_scope="authenticated-user",
            authenticated_user="octocat",
        )

        self.assertEqual([], skipped)
        self.assertTrue(candidates[0]["willReply"])
        self.assertEqual("Rechecked current head; fixed by abc1234.", candidates[0]["resolutionComment"])

    def test_verified_and_blocked_statuses_do_not_resolve(self) -> None:
        ledger = [
            {"reviewThreadId": "thread-1", "status": "verified", "authorType": "automated bot", "evidence": "still valid"},
            {"reviewThreadId": "thread-2", "status": "blocked", "authorType": "automated bot", "evidence": "missing env"},
        ]

        candidates, skipped = build_plan(ledger, False, False, reply_mode="none", author_scope="automated")

        self.assertEqual([], candidates)
        self.assertEqual(["status verified is not safe", "status blocked is not safe"], [row["reason"] for row in skipped])

    def test_include_human_does_not_expand_to_automated_threads(self) -> None:
        ledger = [
            {
                "reviewThreadId": "thread-1",
                "status": "fixed",
                "authorType": "automated bot",
                "author": "coderabbitai[bot]",
                "evidence": "fixed by pushed commit",
            },
            {
                "reviewThreadId": "thread-2",
                "status": "fixed",
                "authorType": "human",
                "author": "reviewer",
                "evidence": "fixed by pushed commit",
            },
        ]

        candidates, skipped = build_plan(ledger, True, False, reply_mode="none", author_scope="automated")

        self.assertEqual(["thread-2"], [row["threadId"] for row in candidates])
        self.assertEqual("automated bot thread is not explicit human", skipped[0]["reason"])

    def test_include_human_skips_unknown_author_type(self) -> None:
        ledger = [
            {
                "reviewThreadId": "thread-1",
                "status": "fixed",
                "author": "reviewer",
                "evidence": "fixed by pushed commit",
            }
        ]

        candidates, skipped = build_plan(ledger, True, False, reply_mode="none", author_scope="automated")

        self.assertEqual([], candidates)
        self.assertEqual("unknown thread is not explicit human", skipped[0]["reason"])

    def test_expected_head_mismatch_blocks_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            out = Path(tmp) / "out.json"
            ledger.write_text(
                json.dumps(
                    {
                        "pr": {"headSha": "old"},
                        "items": [
                            {
                                "reviewThreadId": "thread-1",
                                "status": "fixed",
                                "authorType": "automated bot",
                                "evidence": "fixed",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            proc = subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).with_name("resolve_review_threads.py")),
                    "--ledger-json",
                    str(ledger),
                    "--expected-head-sha",
                    "new",
                    "--out",
                    str(out),
                ],
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(0, proc.returncode)
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertFalse(result["ok"])
            self.assertEqual("ledger head lineage does not match requested head constraints", result["blocked"])
            self.assertEqual("old", result["ledgerOriginalHeadSha"])

    def test_expected_head_missing_in_ledger_blocks_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            out = Path(tmp) / "out.json"
            ledger.write_text(
                json.dumps(
                    {
                        "items": [
                            {
                                "reviewThreadId": "thread-1",
                                "status": "fixed",
                                "authorType": "automated bot",
                                "evidence": "fixed",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            proc = subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).with_name("resolve_review_threads.py")),
                    "--ledger-json",
                    str(ledger),
                    "--expected-head-sha",
                    "new",
                    "--out",
                    str(out),
                ],
                text=True,
                capture_output=True,
            )

            self.assertNotEqual(0, proc.returncode)
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertFalse(result["ok"])
            self.assertEqual("ledger head lineage does not match requested head constraints", result["blocked"])

    def test_current_head_lineage_satisfies_expected_head(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            ledger = Path(tmp) / "ledger.json"
            out = Path(tmp) / "out.json"
            ledger.write_text(
                json.dumps(
                    {
                        "pr": {"headSha": "old", "originalHeadSha": "old", "currentHeadSha": "new"},
                        "items": [
                            {
                                "reviewThreadId": "thread-1",
                                "status": "fixed",
                                "authorType": "automated bot",
                                "evidence": "fixed on pushed head",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            proc = subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).with_name("resolve_review_threads.py")),
                    "--ledger-json",
                    str(ledger),
                    "--expected-head-sha",
                    "new",
                    "--original-head-sha",
                    "old",
                    "--out",
                    str(out),
                ],
                text=True,
                capture_output=True,
            )

            self.assertEqual(0, proc.returncode, proc.stderr)
            result = json.loads(out.read_text(encoding="utf-8"))
            self.assertTrue(result["ok"])
            self.assertEqual("new", result["ledgerCurrentHeadSha"])
            self.assertEqual("old", result["ledgerOriginalHeadSha"])


if __name__ == "__main__":
    unittest.main()
