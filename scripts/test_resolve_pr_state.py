import json
import unittest
from pathlib import Path
from unittest.mock import patch

from pr_process_routing import build_route_plan, classify_plan_paths, classify_route, classify_side_effect_intent, normalize_intent
from resolve_pr_state import (
    VIEW_FIELDS,
    _flatten_paginated_json,
    approval_freshness,
    changed_paths_from_sources,
    filenames_from_files_api,
    gh_cmd,
    gh_pr_files,
    gh_review_threads,
    is_diff_too_large,
    json_contract_blocker,
    mergeability_unknown,
    normalize_check_rollup,
    pr_body_evidence,
)


def base_metrics(**overrides):
    metrics = {
        "veryLarge": False,
        "healthBlocked": False,
        "sensitiveSurfaces": [],
        "planScope": {},
        "reviewScope": {},
    }
    metrics.update(overrides)
    return metrics


class RouteClassificationTests(unittest.TestCase):
    def test_default_pr_view_fields_include_body(self) -> None:
        fields = set(VIEW_FIELDS.split(","))

        self.assertIn("body", fields)

    def test_pr_body_evidence_records_presence_and_size(self) -> None:
        evidence = pr_body_evidence({"body": "Summary\n\nWhy this PR is intentionally broad."})

        self.assertTrue(evidence["present"])
        self.assertEqual(44, evidence["length"])
        self.assertEqual(3, evidence["lineCount"])

    def test_detects_github_diff_file_limit(self) -> None:
        item = {
            "ok": False,
            "stdout": "",
            "stderr": "HTTP 406: Sorry, the diff exceeded the maximum number of files (300)\nPullRequest.diff too_large",
        }

        self.assertTrue(is_diff_too_large(item))

    def test_non_size_diff_failure_is_not_large_pr_fallback(self) -> None:
        item = {"ok": False, "stdout": "", "stderr": "HTTP 500: transient failure"}

        self.assertFalse(is_diff_too_large(item))

    def test_extracts_changed_paths_from_files_api_rows(self) -> None:
        rows = [{"filename": "src/a.ts"}, {"filename": "docs/readme.md"}, {"status": "renamed"}]

        self.assertEqual(["src/a.ts", "docs/readme.md"], filenames_from_files_api(rows))

    def test_prefers_files_api_rows_for_changed_paths(self) -> None:
        name_item = {"ok": True, "stdout": "src/old.ts\n"}
        rows = [{"filename": "src/current.ts", "status": "renamed", "changes": 4}]

        self.assertEqual(["src/current.ts"], changed_paths_from_sources(name_item, rows))

    def test_falls_back_to_diff_name_only_without_files_api_rows(self) -> None:
        name_item = {"ok": True, "stdout": "src/a.ts\n\nsrc/b.ts\n"}

        self.assertEqual(["src/a.ts", "src/b.ts"], changed_paths_from_sources(name_item, []))

    def test_mergeability_unknown_detects_retry_states(self) -> None:
        self.assertTrue(mergeability_unknown({"mergeable": "UNKNOWN"}))
        self.assertTrue(mergeability_unknown({"mergeStateStatus": "UNKNOWN"}))
        self.assertFalse(mergeability_unknown({"mergeable": "MERGEABLE", "mergeStateStatus": "CLEAN"}))

    def test_flattens_slurped_paginated_api_rows(self) -> None:
        self.assertEqual([{"a": 1}, {"b": 2}], _flatten_paginated_json([[{"a": 1}], [{"b": 2}]]))

    def test_github_command_override_supports_custom_cli_invocation(self) -> None:
        with patch.dict("os.environ", {"PR_PROCESS_GH_COMMAND": "npx -y custom-gh"}):
            self.assertEqual(["npx", "-y", "custom-gh", "pr", "view"], gh_cmd("pr", "view"))

    def test_json_contract_blocker_names_configured_command(self) -> None:
        item = {"ok": True, "stdout": "title: Example PR\nnumber: 7\n", "stderr": ""}

        with patch.dict("os.environ", {"PR_PROCESS_GH_COMMAND": "npx -y custom-gh"}):
            blocked = json_contract_blocker("gh pr view source-truth retrieval", item)

        self.assertIn("PR_PROCESS_GH_COMMAND='npx -y custom-gh'", blocked)
        self.assertIn("did not return JSON", blocked)

    def test_pr_files_use_explicit_page_iteration(self) -> None:
        responses = [
            [{"filename": f"src/{idx}.ts"} for idx in range(100)],
            [{"filename": "src/last.ts"}],
        ]

        def fake_run(cmd, cwd, required=False):
            self.assertNotIn("--paginate", cmd)
            self.assertIn("per_page=100", cmd[2])
            return {"ok": True, "stdout": json.dumps(responses.pop(0)), "stderr": "", "returncode": 0, "cmd": cmd}

        commands = []
        with patch("resolve_pr_state.run", fake_run):
            rows = gh_pr_files("owner", "repo", 7, Path("/tmp"), commands)

        self.assertIsNotNone(rows)
        self.assertEqual(101, len(rows))
        self.assertEqual("src/last.ts", rows[-1]["filename"])
        self.assertEqual(2, len(commands))
        self.assertIn("page=1", commands[0]["cmd"][2])
        self.assertIn("page=2", commands[1]["cmd"][2])

    def test_review_thread_comments_are_paginated(self) -> None:
        responses = [
            {
                "data": {
                    "repository": {
                        "pullRequest": {
                            "reviewThreads": {
                                "pageInfo": {"hasNextPage": False, "endCursor": None},
                                "nodes": [
                                    {
                                        "id": "thread-1",
                                        "comments": {
                                            "pageInfo": {"hasNextPage": True, "endCursor": "comment-cursor-1"},
                                            "nodes": [{"id": "comment-1"}],
                                        },
                                    }
                                ],
                            }
                        }
                    }
                }
            },
            {
                "data": {
                    "node": {
                        "comments": {
                            "pageInfo": {"hasNextPage": False, "endCursor": None},
                            "nodes": [{"id": "comment-2"}],
                        }
                    }
                }
            },
        ]

        def fake_run(cmd, cwd):
            return {"ok": True, "stdout": json.dumps(responses.pop(0)), "stderr": "", "returncode": 0, "cmd": cmd}

        commands = []
        with patch("resolve_pr_state.run", fake_run):
            threads = gh_review_threads("owner", "repo", 7, Path("/tmp"), commands)

        self.assertIsNotNone(threads)
        self.assertEqual(["comment-1", "comment-2"], [row["id"] for row in threads[0]["comments"]["nodes"]])
        self.assertEqual(2, len(commands))

    def test_root_level_plan_doc_is_plan_candidate(self) -> None:
        scope = classify_plan_paths(["ROADMAP.md"])

        self.assertTrue(scope["planReviewCandidate"])
        self.assertIn("plan-oriented", scope["reason"])

    def test_rebase_only_routes_health_fix_before_large_pr_split(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        route, downstream, reason = classify_route(
            view,
            base_metrics(veryLarge=True, healthBlocked=True),
            [],
            [],
            "rebase to latest base and resolve conflicts",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("health-fix", downstream)
        self.assertEqual("Rebase/update-base health work requested", reason)

    def test_large_health_blocker_without_fix_intent_still_splits(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        route, downstream, reason = classify_route(
            view,
            base_metrics(veryLarge=True, healthBlocked=True),
            [],
            [],
            "review this PR",
        )

        self.assertEqual("large-pr-split", route)
        self.assertIsNone(downstream)
        self.assertEqual("Very-large PR threshold met", reason)

    def test_conflicting_pr_routes_to_rebase_resolve_conflict_by_default(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        route, downstream, reason = classify_route(
            view,
            base_metrics(healthBlocked=True, mergeable="CONFLICTING", mergeStateStatus="DIRTY"),
            [],
            [],
            "process",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("rebase-resolve-conflict", downstream)
        self.assertEqual("Merge conflict needs local rebase/conflict resolution before review", reason)

    def test_large_conflicting_pr_routes_to_rebase_resolve_before_split(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        route, downstream, _ = classify_route(
            view,
            base_metrics(veryLarge=True, healthBlocked=True, mergeable="CONFLICTING", mergeStateStatus="DIRTY"),
            [],
            [],
            "process",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("rebase-resolve-conflict", downstream)

    def test_route_plan_records_rebase_resolve_iterative_review_continuation(self) -> None:
        route_plan = build_route_plan("rebase-resolve-conflict", "Merge conflict needs local rebase/conflict resolution before review", set(), [])

        self.assertEqual("rebase-resolve-conflict", route_plan["initialDispatch"])
        self.assertEqual("rebase-resolve-conflict", route_plan["legacyDownstreamDispatch"])
        self.assertIn("iterative-review-after-rebase-resolve-conflict", route_plan["continuations"])
        self.assertEqual([], route_plan["sideEffectRequests"])
        self.assertEqual("local-rebased-head", route_plan["headPolicy"])

    def test_conflict_auto_push_policy_adds_push_side_effect(self) -> None:
        route_plan = build_route_plan(
            "rebase-resolve-conflict",
            "Merge conflict needs local rebase/conflict resolution before review",
            normalize_intent("conflict-auto-push"),
            [],
        )

        self.assertEqual(["push"], route_plan["sideEffectRequests"])

    def test_negated_push_does_not_request_publish(self) -> None:
        route_plan = build_route_plan("comment-fix", "Comment fix requested", normalize_intent("fix comments but do not push"), [])

        self.assertNotIn("push", route_plan["sideEffectRequests"])
        self.assertNotIn("publish-readiness", route_plan["sideEffectRequests"])
        self.assertIn("push", route_plan["sideEffectAuthorization"]["denied"])

    def test_comment_fix_token_does_not_request_posting(self) -> None:
        route_plan = build_route_plan("comment-fix", "Comment fix requested", normalize_intent("fix comments"), [])

        self.assertEqual([], route_plan["sideEffectRequests"])

    def test_coordinated_side_effect_denials_fail_closed(self) -> None:
        for text, denied in [
            ("do not push or merge", {"push", "merge"}),
            ("don't approve or request changes", {"approve", "request-changes"}),
            ("no push, post, or merge", {"push", "post", "merge"}),
            ("do not publish", {"publish-readiness"}),
        ]:
            with self.subTest(text=text):
                auth = classify_side_effect_intent(text)
                self.assertEqual([], auth["requested"])
                self.assertTrue(denied.issubset(set(auth["denied"])))

    def test_negated_publish_readiness_is_not_reintroduced_by_route_plan(self) -> None:
        route_plan = build_route_plan("publish", "Publish/readiness side effect requested", normalize_intent("do not publish"), [])

        self.assertEqual([], route_plan["sideEffectRequests"])
        self.assertIn("publish-readiness", route_plan["sideEffectAuthorization"]["denied"])

    def test_request_changes_is_distinct_from_request_review(self) -> None:
        request_review = build_route_plan("publish", "Publish/readiness side effect requested", normalize_intent("request a review"), [])
        request_changes = build_route_plan("publish", "Publish/readiness side effect requested", normalize_intent("request changes"), [])

        self.assertNotIn("request-changes", request_review["sideEffectRequests"])
        self.assertIn("request-changes", request_changes["sideEffectRequests"])

    def test_super_review_post_request_remains_in_route_plan(self) -> None:
        route_plan = build_route_plan("super-review", "Super-review requested", normalize_intent("review this PR and post findings"), [])

        self.assertEqual("super-review", route_plan["initialDispatch"])
        self.assertIn("post", route_plan["sideEffectRequests"])
        self.assertEqual(["post"], route_plan["sideEffectAuthorization"]["requested"])

    def test_draft_review_intent_bypasses_draft_stop(self) -> None:
        view = {"state": "OPEN", "isDraft": True, "reviewDecision": ""}
        route, downstream, _ = classify_route(
            view,
            base_metrics(reviewScope={"codeLike": True, "reason": "Code changes default to super-review"}),
            [],
            [],
            "review this draft",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("super-review", downstream)

    def test_self_authored_draft_bypasses_draft_stop(self) -> None:
        view = {"state": "OPEN", "isDraft": True, "reviewDecision": "", "author": {"login": "octocat"}}
        route, downstream, reason = classify_route(
            view,
            base_metrics(reviewScope={"codeLike": True, "reason": "Code changes default to super-review"}),
            [],
            [],
            "process",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("super-review", downstream)
        self.assertEqual("Code changes default to super-review", reason)

    def test_other_author_draft_still_stops_without_draft_review_intent(self) -> None:
        view = {"state": "OPEN", "isDraft": True, "reviewDecision": "", "author": {"login": "someone-else"}}
        route, downstream, reason = classify_route(
            view,
            base_metrics(reviewScope={"codeLike": True, "reason": "Code changes default to super-review"}),
            [],
            [],
            "process",
            "octocat",
        )

        self.assertEqual("draft", route)
        self.assertIsNone(downstream)
        self.assertEqual("PR is draft", reason)

    def test_conflict_and_update_base_terms_normalize_to_health_fix(self) -> None:
        for intent in ["resolve conflicts", "fix conflict", "update-base", "merge ready", "rebase"]:
            with self.subTest(intent=intent):
                self.assertIn("health-fix", normalize_intent(intent))

    def test_rebase_resolve_conflict_term_normalizes(self) -> None:
        tokens = normalize_intent("rebase-resolve-conflict")

        self.assertIn("rebase-resolve-conflict", tokens)
        self.assertIn("health-fix", tokens)

    def test_rebase_only_routes_to_health_fix(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        route, downstream, reason = classify_route(view, base_metrics(healthBlocked=True), [], [], "rebase and update-base", "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("health-fix", downstream)
        self.assertEqual("Rebase/update-base health work requested", reason)

    def test_check_failure_without_review_blocker_still_routes_to_review(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        route, downstream, reason = classify_route(
            view,
            base_metrics(healthBlocked=True, reviewBlocked=False, reviewScope={"codeLike": True, "reason": "Code changes default to super-review"}),
            [],
            [],
            "process",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("super-review", downstream)
        self.assertEqual("Code changes default to super-review", reason)

    def test_check_rollup_tracks_pending_and_failures_separately(self) -> None:
        rollup = normalize_check_rollup(
            [
                {"name": "ci", "status": "IN_PROGRESS", "conclusion": None},
                {"name": "lint", "status": "COMPLETED", "conclusion": "FAILURE", "isRequired": True},
            ]
        )

        self.assertEqual(["ci"], [row["name"] for row in rollup["pending"]])
        self.assertEqual(["lint"], [row["name"] for row in rollup["failing"]])
        self.assertEqual(["lint"], [row["name"] for row in rollup["required"]])

    def test_approval_freshness_requires_current_head(self) -> None:
        freshness = approval_freshness(
            [{"state": "APPROVED", "commit_id": "old", "submitted_at": "2026-01-01T00:00:00Z"}],
            [{"sha": "old"}, {"sha": "new"}],
            "new",
        )

        self.assertTrue(freshness["approved"])
        self.assertFalse(freshness["fresh"])
        self.assertEqual(["new"], freshness["commitsAfterApproval"])

    def test_approved_pr_with_explicit_followup_does_not_stop(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": "APPROVED"}
        route, downstream, reason = classify_route(
            view,
            base_metrics(reviewScope={"codeLike": True, "reason": "Code changes default to super-review"}),
            [],
            [],
            "super-review",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("super-review", downstream)
        self.assertEqual("Super-review requested", reason)

    def test_explicit_rebase_on_conflicting_pr_routes_to_rebase_resolve(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        route, downstream, reason = classify_route(
            view,
            base_metrics(healthBlocked=True, mergeable="CONFLICTING", mergeStateStatus="DIRTY"),
            [],
            [],
            "rebase and update-base",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("rebase-resolve-conflict", downstream)
        self.assertEqual("Merge conflict needs local rebase/conflict resolution before review", reason)

    def test_rebase_with_comment_fix_routes_to_rebase_and_reverify(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        comments = [{"author": "reviewer", "source": "review-thread", "duplicateThreadResolved": [False]}]

        route, downstream, reason = classify_route(view, base_metrics(healthBlocked=True), comments, [], "rebase and fix review comments", "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("rebase-and-reverify-fixes", downstream)
        self.assertEqual("Rebase/update-base plus comment/fix verification requested", reason)

    def test_rebase_with_reverify_fixes_routes_to_rebase_and_reverify(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}

        route, downstream, reason = classify_route(view, base_metrics(), [], [], "rebase and reverify fixes", "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("rebase-and-reverify-fixes", downstream)
        self.assertEqual("Rebase/update-base plus comment/fix verification requested", reason)

    def test_resolved_third_party_comments_fall_through_to_review(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        comments = [
            {
                "author": "augmentcode[bot]",
                "duplicateThreadIds": ["thread-1"],
                "duplicateThreadResolved": [True],
            }
        ]

        route, downstream, reason = classify_route(
            view,
            base_metrics(reviewScope={"codeLike": True, "reason": "Code changes default to super-review"}),
            comments,
            [],
            "process",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("super-review", downstream)
        self.assertEqual("Code changes default to super-review", reason)

    def test_unresolved_bot_review_routes_to_comment_fix_by_default(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        comments = [
            {
                "author": "augmentcode[bot]",
                "authorType": "automated bot",
                "source": "review-thread",
                "duplicateThreadIds": ["thread-1"],
                "duplicateThreadResolved": [False],
            }
        ]

        route, downstream, reason = classify_route(view, base_metrics(), comments, [], "process", "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("comment-fix", downstream)
        self.assertEqual("Unresolved automated review comments need verification/fix before broad review", reason)

    def test_read_only_unresolved_bot_review_routes_to_comment_review_only(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        comments = [
            {
                "author": "augmentcode[bot]",
                "authorType": "automated bot",
                "source": "review-thread",
                "duplicateThreadIds": ["thread-1"],
                "duplicateThreadResolved": [False],
            }
        ]

        route, downstream, reason = classify_route(view, base_metrics(), comments, [], "read-only comments", "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("comment-review-only", downstream)
        self.assertEqual("Read-only comment route requested", reason)

    def test_resolved_own_material_comment_falls_through_to_review(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        comments = [{"author": "octocat", "duplicateThreadResolved": [True]}]

        route, downstream, reason = classify_route(
            view,
            base_metrics(reviewScope={"codeLike": True, "reason": "Code changes default to super-review"}),
            comments,
            [],
            "process",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("super-review", downstream)
        self.assertEqual("Code changes default to super-review", reason)

    def test_unresolved_own_material_comment_routes_to_comment_review(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        comments = [{"author": "octocat", "duplicateThreadResolved": [False]}]

        route, downstream, reason = classify_route(view, base_metrics(), comments, [], "process", "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("comment-review-only", downstream)
        self.assertEqual("Own or unresolved material comments exist", reason)

    def test_explicit_comment_fix_wins_over_own_recheck(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        comments = [{"author": "octocat", "duplicateThreadResolved": [False]}]
        recheck = [{"id": 1, "needsRecheck": True}]

        route, downstream, reason = classify_route(view, base_metrics(), comments, recheck, "fix review comments", "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("comment-fix", downstream)
        self.assertEqual("Comment fix requested", reason)

    def test_route_plan_represents_comment_triage_then_super_review(self) -> None:
        comments = [{"author": "augmentcode[bot]", "authorType": "automated bot", "source": "review-thread", "duplicateThreadResolved": [False]}]

        route_plan = build_route_plan("comment-review-only", "Read-only comment route requested", normalize_intent("read-only comments then super-review"), comments)

        self.assertEqual("comment-review-then-super-review", route_plan["initialDispatch"])
        self.assertEqual("comment-review-only", route_plan["legacyDownstreamDispatch"])
        self.assertIn("super-review-after-comment-triage", route_plan["continuations"])
        self.assertTrue(route_plan["intentFlags"]["superReview"])
        self.assertEqual("same-pr-head", route_plan["headPolicy"])
        self.assertIsNotNone(route_plan["commentSignals"]["latestUnresolvedBotReview"])

    def test_verify_inline_comments_sets_comment_review_only_flag(self) -> None:
        comments = [{"author": "marioalejandrom", "authorType": "human", "source": "review-thread", "duplicateThreadResolved": [False]}]

        route_plan = build_route_plan("comment-review-only", "Read-only comment route requested", normalize_intent("verify the 2 inline comments"), comments)

        self.assertTrue(route_plan["intentFlags"]["commentReviewOnly"])
        self.assertIn("comment-review-only", route_plan["intentTokens"])

    def test_verify_inline_comments_routes_to_comment_review_only(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}

        route, downstream, reason = classify_route(view, base_metrics(), [], [], "verify the 2 inline comments", "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("comment-review-only", downstream)
        self.assertEqual("Read-only comment route requested", reason)

    def test_verify_and_address_copilot_comments_routes_to_comment_fix(self) -> None:
        view = {"state": "OPEN", "isDraft": True, "reviewDecision": "", "author": {"login": "octocat"}}
        comments = [
            {
                "author": "copilot-pull-request-reviewer",
                "authorType": "automated bot",
                "source": "review-thread",
                "duplicateThreadIds": ["thread-1"],
                "duplicateThreadResolved": [False],
            }
        ]

        route, downstream, reason = classify_route(
            view,
            base_metrics(),
            comments,
            [],
            "auto-fix with a second reviewer. Verify, and if verified address the copilot comments",
            "octocat",
        )
        route_plan = build_route_plan(downstream, reason, normalize_intent("Verify, and if verified address the copilot comments"), comments)

        self.assertEqual("needs-clone", route)
        self.assertEqual("comment-fix", downstream)
        self.assertEqual("Comment fix requested", reason)
        self.assertTrue(route_plan["intentFlags"]["commentFix"])
        self.assertFalse(route_plan["intentFlags"]["commentReviewOnly"])

    def test_super_review_auto_fix_routes_to_auto_fix_branch(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        route, downstream, reason = classify_route(view, base_metrics(), [], [], "super-review then auto-fix", "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("super-review-auto-fix", downstream)
        self.assertEqual("Super-review auto-fix requested", reason)

    def test_explicit_auto_fix_routes_to_auto_fix_branch_without_super_review_token(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        route, downstream, reason = classify_route(
            view,
            base_metrics(reviewScope={"codeLike": True, "reason": "Code changes default to super-review"}),
            [],
            [],
            "auto-fix",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("super-review-auto-fix", downstream)
        self.assertEqual("Super-review auto-fix requested", reason)

    def test_auto_fix_with_material_comments_preserves_fix_continuation(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        comments = [{
            "id": 1,
            "author": "reviewer",
            "authorType": "human",
            "source": "review-thread",
            "threadResolved": False,
            "claimKey": "src/a.py:1:RIGHT:head:claim",
        }]

        route, downstream, reason = classify_route(view, base_metrics(), comments, [], "auto-fix", "octocat")
        plan = build_route_plan(downstream, reason, normalize_intent("auto-fix"), comments, "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("comment-fix", downstream)
        self.assertTrue(plan["intentFlags"]["autoFix"])
        self.assertIn("super-review-auto-fix-after-comment-fix", plan["continuations"])

    def test_auto_fix_material_comments_precede_large_and_review_blockers(self) -> None:
        comments = [{
            "id": 1,
            "author": "reviewer",
            "source": "review-comment",
            "claimKey": "src/a.py:1:RIGHT:head:claim",
        }]
        for metrics in (
            base_metrics(veryLarge=True),
            base_metrics(healthBlocked=True, reviewBlocked=True),
        ):
            route, downstream, reason = classify_route(
                {"state": "OPEN", "isDraft": False, "reviewDecision": ""},
                metrics,
                comments,
                [],
                "auto-fix",
                "octocat",
            )
            self.assertEqual("needs-clone", route)
            self.assertEqual("comment-fix", downstream)
            self.assertIn("material comments", reason)

    def test_verify_comments_then_auto_fix_preserves_mutating_route(self) -> None:
        comments = [{
            "id": 1,
            "author": "reviewer",
            "source": "review-comment",
            "claimKey": "src/a.py:1:RIGHT:head:claim",
        }]
        route, downstream, reason = classify_route(
            {"state": "OPEN", "isDraft": False, "reviewDecision": ""},
            base_metrics(),
            comments,
            [],
            "verify comments then auto-fix",
            "octocat",
        )
        self.assertEqual("needs-clone", route)
        self.assertEqual("comment-fix", downstream)
        plan = build_route_plan(downstream, reason, normalize_intent("super-review auto-fix"), comments, "octocat")
        self.assertEqual(["super-review-auto-fix-after-comment-fix"], plan["continuations"])
        self.assertTrue(plan["intentFlags"]["commentFix"])
        self.assertFalse(plan["intentFlags"]["commentReviewOnly"])

    def test_auto_fix_route_plan_marks_super_review_flag(self) -> None:
        route_plan = build_route_plan(
            "super-review-auto-fix",
            "Super-review auto-fix requested",
            normalize_intent("auto-fix"),
            [],
        )

        self.assertTrue(route_plan["intentFlags"]["autoFix"])
        self.assertTrue(route_plan["intentFlags"]["superReview"])
        self.assertEqual("post-fix-local-head", route_plan["headPolicy"])

    def test_explicit_auto_fix_bypasses_draft_stop(self) -> None:
        view = {"state": "OPEN", "isDraft": True, "reviewDecision": ""}
        route, downstream, reason = classify_route(
            view,
            base_metrics(reviewScope={"codeLike": True, "reason": "Code changes default to super-review"}),
            [],
            [],
            "auto-fix",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("super-review-auto-fix", downstream)
        self.assertEqual("Super-review auto-fix requested", reason)

    def test_plan_super_review_routes_to_escalated_plan_branch(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        route, downstream, reason = classify_route(
            view,
            base_metrics(planScope={"planReviewCandidate": True, "reason": "all changed paths are under docs/plans"}),
            [],
            [],
            "super-review this plan",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("plan-review-escalated", downstream)
        self.assertEqual("all changed paths are under docs/plans", reason)

    def test_specialized_plus_super_review_routes_to_composite_branch(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        route, downstream, reason = classify_route(
            view,
            base_metrics(sensitiveSurfaces=[{"label": "auth", "paths": ["src/auth.ts"], "count": 1}]),
            [],
            [],
            "specialized-review and super-review",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("specialized-then-super-review", downstream)
        self.assertEqual("Specialized surface review plus broad review requested", reason)

    def test_composite_specialized_route_plan_marks_super_review_flag(self) -> None:
        route_plan = build_route_plan(
            "specialized-then-super-review",
            "Specialized surface review plus broad review requested",
            normalize_intent("specialized-review"),
            [],
        )

        self.assertTrue(route_plan["intentFlags"]["specializedReview"])
        self.assertTrue(route_plan["intentFlags"]["superReview"])

    def test_publish_intent_routes_to_publish_readiness(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        route, downstream, reason = classify_route(view, base_metrics(), [], [], "publish readiness and push", "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("publish", downstream)
        self.assertEqual("Publish/readiness side effect requested", reason)

    def test_publish_intent_does_not_skip_code_review(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}

        route, downstream, reason = classify_route(
            view,
            base_metrics(reviewScope={"codeLike": True, "reason": "Code changes default to super-review"}),
            [],
            [],
            "publish readiness and push",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("super-review", downstream)
        self.assertEqual("Code changes default to super-review", reason)

    def test_comment_fix_and_push_routes_to_comment_fix_not_publish(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        comments = [{"author": "reviewer", "source": "review-thread", "duplicateThreadResolved": [False]}]

        route, downstream, reason = classify_route(view, base_metrics(), comments, [], "fix review comments and push", "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("comment-fix", downstream)
        self.assertEqual("Comment fix requested", reason)

    def test_very_large_pr_with_bot_review_routes_to_comment_fix(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}
        comments = [
            {
                "author": "coderabbitai[bot]",
                "authorType": "automated bot",
                "source": "review-thread",
                "createdAt": "2026-01-01T00:00:00Z",
                "duplicateThreadResolved": [False],
            }
        ]

        route, downstream, _ = classify_route(view, base_metrics(veryLarge=True), comments, [], "process", "octocat")

        self.assertEqual("needs-clone", route)
        self.assertEqual("comment-fix", downstream)

    def test_specialized_review_without_narrow_only_routes_to_composite(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}

        route, downstream, _ = classify_route(
            view,
            base_metrics(sensitiveSurfaces=[{"label": "auth", "paths": ["src/auth.ts"], "count": 1}]),
            [],
            [],
            "specialized-review",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("specialized-then-super-review", downstream)

    def test_specialized_review_narrow_only_routes_to_terminal_specialized(self) -> None:
        view = {"state": "OPEN", "isDraft": False, "reviewDecision": ""}

        route, downstream, _ = classify_route(
            view,
            base_metrics(sensitiveSurfaces=[{"label": "auth", "paths": ["src/auth.ts"], "count": 1}]),
            [],
            [],
            "specialized-review narrow-only",
            "octocat",
        )

        self.assertEqual("needs-clone", route)
        self.assertEqual("specialized-review", downstream)


if __name__ == "__main__":
    unittest.main()
