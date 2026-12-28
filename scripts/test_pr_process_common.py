import unittest

from pr_process_common import collect_comments, dedupe_comments, latest_unresolved_bot_review_signal, own_recheck


class CommentClassifierTests(unittest.TestCase):
    def test_review_triggers_do_not_route_as_material_or_recheck(self) -> None:
        issue_comments = [
            {
                "id": 1,
                "user": {"login": "octocat"},
                "body": "@coderabbitai review please",
                "created_at": "2026-06-01T00:00:00Z",
            },
            {
                "id": 2,
                "user": {"login": "octocat"},
                "body": "@augmentcode review\n@coderabbitai review",
                "created_at": "2026-06-01T00:00:00Z",
            },
            {
                "id": 3,
                "user": {"login": "coderabbitai[bot]"},
                "body": "Review triggered. Note: CodeRabbit is an incremental review system.",
                "created_at": "2026-06-01T00:00:00Z",
            },
            {
                "id": 4,
                "user": {"login": "augmentcode[bot]"},
                "body": "Sorry, Augment failed to review this pull request.",
                "created_at": "2026-06-01T00:00:00Z",
            },
        ]
        commits = [{"sha": "later", "commit": {"committer": {"date": "2026-06-02T00:00:00Z"}}}]

        rows = collect_comments([], issue_comments, [])

        self.assertEqual([], rows)
        self.assertEqual([], dedupe_comments(rows))
        self.assertEqual([], own_recheck(rows, "octocat", commits, "later"))

    def test_actionable_issue_comment_still_routes(self) -> None:
        issue_comments = [
            {
                "id": 5,
                "user": {"login": "octocat"},
                "body": "This should fail when the state file is missing.",
                "created_at": "2026-06-01T00:00:00Z",
            }
        ]
        commits = [{"sha": "later", "commit": {"committer": {"date": "2026-06-02T00:00:00Z"}}}]

        rows = collect_comments([], issue_comments, [])

        self.assertEqual(1, len(dedupe_comments(rows)))
        self.assertEqual(1, len(own_recheck(rows, "octocat", commits, "later")))

    def test_addressed_latest_review_comments_issue_update_is_not_material(self) -> None:
        issue_comments = [
            {
                "id": 6,
                "user": {"login": "contributor"},
                "body": "Addressed the latest review comments on this branch.\n\nMain fixes in this pass:\n- tightened Step 03",
                "created_at": "2026-06-01T00:00:00Z",
            }
        ]

        self.assertEqual([], collect_comments([], issue_comments, []))

    def test_aws_gitsync_no_change_comment_is_not_material(self) -> None:
        issue_comments = [
            {
                "id": 7,
                "user": {"login": "aws-connector-for-github[bot]", "type": "Bot"},
                "body": (
                    "This commit updates a branch tracked by AWS CloudFormation GitSync. "
                    "Below is a summary of the changes that would be generated if you merged the change in:\n\n"
                    "Stack : `arn:aws:cloudformation:us-east-1:123456789012:stack/example-stack`\n\n"
                    "Summary: Change set creation failed with message `The submitted information didn't contain "
                    "changes. Submit different information to create a change set.`"
                ),
                "created_at": "2026-06-01T00:00:00Z",
            }
        ]

        self.assertEqual([], collect_comments([], issue_comments, []))

    def test_aws_gitsync_quote_with_action_stays_material(self) -> None:
        issue_comments = [
            {
                "id": 8,
                "user": {"login": "reviewer", "type": "User"},
                "body": (
                    "This commit updates a branch tracked by AWS CloudFormation GitSync. "
                    "Below is a summary of the changes that would be generated if you merged the change in:\n\n"
                    "Stack : `arn:aws:cloudformation:us-east-1:123456789012:stack/example-stack`\n\n"
                    "Summary: Change set creation failed with message `The submitted information didn't contain "
                    "changes. Submit different information to create a change set.`\n\n"
                    "This should still block merge until the failing deploy check is fixed."
                ),
                "created_at": "2026-06-01T00:00:00Z",
            }
        ]

        rows = collect_comments([], issue_comments, [])
        self.assertEqual(1, len(rows))
        self.assertEqual("human", rows[0]["authorType"])

    def test_own_recheck_dedupes_rest_and_thread_copy(self) -> None:
        review_comments = [
            {
                "id": 9,
                "user": {"login": "octocat"},
                "body": "This should fail closed when policy metadata is missing.",
                "html_url": "https://github.test/comment/9",
                "path": "src/example.py",
                "line": 10,
                "created_at": "2026-06-01T00:00:00Z",
                "commit_id": "old",
            }
        ]
        review_threads = [
            {
                "id": "thread-9",
                "isResolved": False,
                "path": "src/example.py",
                "line": 10,
                "comments": {
                    "nodes": [
                        {
                            "databaseId": 9,
                            "author": {"login": "octocat"},
                            "body": "This should fail closed when policy metadata is missing.",
                            "url": "https://github.test/comment/9",
                            "path": "src/example.py",
                            "line": 10,
                            "createdAt": "2026-06-01T00:00:00Z",
                            "commit": {"oid": "old"},
                        }
                    ]
                },
            }
        ]
        commits = [{"sha": "later", "commit": {"committer": {"date": "2026-06-02T00:00:00Z"}}}]

        rows = collect_comments(review_comments, [], review_threads)
        ledger = own_recheck(rows, "octocat", commits, "later")

        self.assertEqual(1, len(ledger))
        self.assertEqual(9, ledger[0]["id"])
        self.assertEqual("thread-9", ledger[0]["reviewThreadId"])

    def test_material_comments_dedupe_rest_and_thread_by_database_id(self) -> None:
        review_comments = [{
            "id": 91,
            "user": {"login": "reviewer"},
            "body": "This should fail closed when policy metadata is missing.",
            "path": "src/example.py",
            "line": 10,
            "side": "RIGHT",
            "commit_id": "head",
        }]
        review_threads = [{
            "id": "thread-91",
            "isResolved": False,
            "path": "src/example.py",
            "originalLine": 9,
            "comments": {"nodes": [{
                "databaseId": 91,
                "author": {"login": "reviewer"},
                "body": "This should fail closed when policy metadata is missing.",
                "path": "src/example.py",
                "originalLine": 9,
                "commit": {"oid": "head"},
            }]},
        }]

        rows = dedupe_comments(collect_comments(review_comments, [], review_threads))

        self.assertEqual(1, len(rows))
        self.assertEqual(["thread-91"], rows[0]["duplicateThreadIds"])

    def test_own_recheck_skips_resolved_review_threads(self) -> None:
        review_comments = [
            {
                "id": 10,
                "user": {"login": "octocat"},
                "body": "This should fail closed when policy metadata is missing.",
                "html_url": "https://github.test/comment/10",
                "path": "src/example.py",
                "line": 10,
                "created_at": "2026-06-01T00:00:00Z",
                "commit_id": "old",
            }
        ]
        review_threads = [
            {
                "id": "thread-10",
                "isResolved": True,
                "path": "src/example.py",
                "line": 10,
                "comments": {
                    "nodes": [
                        {
                            "databaseId": 10,
                            "author": {"login": "octocat"},
                            "body": "This should fail closed when policy metadata is missing.",
                            "url": "https://github.test/comment/10",
                            "path": "src/example.py",
                            "line": 10,
                            "createdAt": "2026-06-01T00:00:00Z",
                            "commit": {"oid": "old"},
                        }
                    ]
                },
            }
        ]
        commits = [{"sha": "later", "commit": {"committer": {"date": "2026-06-02T00:00:00Z"}}}]

        rows = collect_comments(review_comments, [], review_threads)

        self.assertEqual([], own_recheck(rows, "octocat", commits, "later"))

    def test_human_acceptance_reply_is_context_not_material_claim(self) -> None:
        review_comments = [
            {
                "id": 6,
                "user": {"login": "augmentcode[bot]"},
                "body": "This should handle symlinked project roots.",
                "path": "src/example.py",
                "line": 10,
                "created_at": "2026-06-01T00:00:00Z",
                "commit_id": "head",
            },
            {
                "id": 7,
                "in_reply_to_id": 6,
                "user": {"login": "contributor"},
                "body": "Intentional, and consistent with the sibling helper.",
                "path": "src/example.py",
                "line": 10,
                "created_at": "2026-06-01T00:01:00Z",
                "commit_id": "head",
            },
        ]

        rows = collect_comments(review_comments, [], [])

        self.assertEqual(1, len(dedupe_comments(rows)))
        self.assertEqual("augmentcode[bot]", rows[0]["author"])

    def test_actionable_human_review_reply_still_routes(self) -> None:
        review_comments = [
            {
                "id": 8,
                "in_reply_to_id": 6,
                "user": {"login": "reviewer"},
                "body": "This should also cover the missing error branch.",
                "path": "src/example.py",
                "line": 10,
                "created_at": "2026-06-01T00:02:00Z",
                "commit_id": "head",
            }
        ]

        rows = collect_comments(review_comments, [], [])

        self.assertEqual(1, len(dedupe_comments(rows)))
        self.assertEqual("reviewer", rows[0]["author"])

    def test_latest_unresolved_bot_review_signal_ignores_resolved_threads(self) -> None:
        review_threads = [
            {
                "id": "thread-old",
                "isResolved": True,
                "path": "src/example.py",
                "line": 5,
                "comments": {
                    "nodes": [
                        {
                            "databaseId": 11,
                            "author": {"login": "augmentcode[bot]"},
                            "body": "This should fail on old input.",
                            "url": "https://github.test/comment/11",
                            "createdAt": "2026-06-01T00:00:00Z",
                            "path": "src/example.py",
                            "line": 5,
                            "commit": {"oid": "old"},
                        }
                    ]
                },
            },
            {
                "id": "thread-new",
                "isResolved": False,
                "path": "src/example.py",
                "line": 6,
                "comments": {
                    "nodes": [
                        {
                            "databaseId": 12,
                            "author": {"login": "coderabbitai[bot]"},
                            "body": "This should handle the missing error branch.",
                            "url": "https://github.test/comment/12",
                            "createdAt": "2026-06-02T00:00:00Z",
                            "path": "src/example.py",
                            "line": 6,
                            "commit": {"oid": "head"},
                        }
                    ]
                },
            },
        ]

        rows = dedupe_comments(collect_comments([], [], review_threads))
        signal = latest_unresolved_bot_review_signal(rows)

        self.assertIsNotNone(signal)
        self.assertEqual("coderabbitai[bot]", signal["author"])
        self.assertEqual("thread-new", signal["reviewThreadId"])

    def test_review_body_changes_requested_becomes_material_claim(self) -> None:
        reviews = [
            {
                "id": 21,
                "user": {"login": "reviewer", "type": "User"},
                "state": "CHANGES_REQUESTED",
                "body": "This should validate the migration rollback path.",
                "html_url": "https://github.test/review/21",
                "commit_id": "head",
                "submitted_at": "2026-06-01T00:00:00Z",
            }
        ]

        rows = collect_comments([], [], [], reviews)

        self.assertEqual(1, len(rows))
        self.assertEqual("review-body", rows[0]["source"])
        self.assertEqual("CHANGES_REQUESTED", rows[0]["reviewState"])

    def test_human_username_containing_bot_is_not_automated(self) -> None:
        review_comments = [
            {
                "id": 22,
                "user": {"login": "robotics-reviewer", "type": "User"},
                "body": "This should handle an edge case.",
                "path": "src/a.py",
                "line": 1,
                "created_at": "2026-06-01T00:00:00Z",
            }
        ]

        rows = collect_comments(review_comments, [], [])

        self.assertEqual("human", rows[0]["authorType"])

    def test_graphql_actor_typename_marks_app_comment_automated(self) -> None:
        review_threads = [
            {
                "id": "thread-1",
                "isResolved": False,
                "comments": {
                    "nodes": [
                        {
                            "id": "comment-1",
                            "author": {"login": "github-actions", "__typename": "Bot"},
                            "body": "This should be fixed.",
                            "path": "src/a.ts",
                            "line": 9,
                        }
                    ]
                },
            }
        ]

        rows = collect_comments([], [], review_threads)

        self.assertEqual("automated bot", rows[0]["authorType"])
        self.assertEqual("Bot", rows[0]["authorActorKind"])

    def test_identical_claims_on_different_lines_do_not_dedupe(self) -> None:
        review_comments = [
            {
                "id": 23,
                "user": {"login": "coderabbitai[bot]", "type": "Bot"},
                "body": "This should handle null.",
                "path": "src/a.py",
                "line": 1,
                "created_at": "2026-06-01T00:00:00Z",
                "commit_id": "head",
            },
            {
                "id": 24,
                "user": {"login": "coderabbitai[bot]", "type": "Bot"},
                "body": "This should handle null.",
                "path": "src/a.py",
                "line": 2,
                "created_at": "2026-06-01T00:01:00Z",
                "commit_id": "head",
            },
        ]

        rows = dedupe_comments(collect_comments(review_comments, [], []))

        self.assertEqual(2, len(rows))


if __name__ == "__main__":
    unittest.main()
