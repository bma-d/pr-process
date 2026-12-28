#!/usr/bin/env python3
"""Build guarded publish-readiness artifact without mutating GitHub."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from pr_process_routing import classify_side_effect_intent


def requested_actions(text: str) -> list[str]:
    authorization = classify_side_effect_intent(text)
    return authorization["requested"] or ["publish-readiness"]


def load_optional(path: str) -> dict[str, Any]:
    return json.loads(Path(path).expanduser().read_text(encoding="utf-8")) if path else {}


def normalized_commit_sha(commit: dict[str, Any]) -> str | None:
    for key in ("commitFull", "afterHead", "commit", "pushedCommit"):
        value = commit.get(key)
        if value:
            return str(value)
    return None


def build_readiness(
    state: dict[str, Any],
    request: str = "",
    commit: dict[str, Any] | None = None,
    push: dict[str, Any] | None = None,
    ledger: dict[str, Any] | None = None,
) -> dict[str, Any]:
    view = state.get("view") or {}
    route_plan = state.get("routePlan") or {}
    has_route_authorization = "sideEffectAuthorization" in route_plan
    authorization = route_plan.get("sideEffectAuthorization") or classify_side_effect_intent(request)
    commit = commit or {}
    push = push or {}
    ledger = ledger or {}
    author = (view.get("author") or {}).get("login")
    user = state.get("authenticatedUser")
    is_self_owned = bool(author and user and author == user)
    is_cross_repo = bool(view.get("isCrossRepository"))
    actions = sorted(set(authorization.get("requested") or ([] if has_route_authorization else requested_actions(request))))
    denied_actions = sorted(set(authorization.get("denied") or []))
    ambiguous_actions = sorted(set(authorization.get("ambiguous") or []))
    blockers = []
    approvals = []
    if "approve" in actions and is_self_owned:
        blockers.append("self-owned approval is blocked")
    if "push" in actions and is_cross_repo:
        approvals.append("explicit fork/cross-repo push target and permission evidence")
    if ambiguous_actions:
        blockers.append(f"ambiguous side-effect authorization: {', '.join(ambiguous_actions)}")
    checks = view.get("statusCheckRollup") or []
    failing_checks = [
        check
        for check in checks
        if isinstance(check, dict)
        and str(check.get("conclusion") or check.get("state") or "").upper()
        in {"FAILURE", "FAILED", "ERROR", "CANCELLED", "TIMED_OUT"}
    ]
    pending_checks = [
        check
        for check in checks
        if isinstance(check, dict)
        and (
            str(check.get("status") or check.get("state") or "").upper() in {"PENDING", "QUEUED", "IN_PROGRESS", "WAITING", "EXPECTED", "REQUESTED"}
            or not check.get("conclusion")
        )
    ]
    pushed_commit = push.get("pushedCommit")
    pr_head_after_push = push.get("prHeadAfterPush")
    bot_cleanup_eligible = bool(pushed_commit and pr_head_after_push and pushed_commit == pr_head_after_push)
    target_owner_repo = push.get("targetOwnerRepo") or state.get("ownerRepo")
    target_branch = push.get("targetBranch") or view.get("headRefName")
    expected_push_command = ["git", "push", push.get("remote") or "origin", f"HEAD:{target_branch}"] if target_branch else []
    unresolved_items = [
        row for row in ledger.get("items") or [] if isinstance(row, dict) and row.get("status") in {"verified", "blocked", "outstanding"}
    ]
    if unresolved_items:
        blockers.append("unresolved verified/blocked ledger items remain")
    commit_full = normalized_commit_sha(commit)
    if commit and not commit_full:
        blockers.append("commit artifact missing commit sha")
    mergeable_state = str(view.get("mergeable") or "").upper()
    merge_state_status = str(view.get("mergeStateStatus") or "").upper()
    if failing_checks and any(action in actions for action in ["merge", "approve"]):
        blockers.append("failing checks block requested merge/approval side effect until branch-protection requiredness is known")
    if pending_checks and any(action in actions for action in ["merge", "approve"]):
        blockers.append("pending checks block requested merge/approval side effect")
    if "merge" in actions and (view.get("mergeable") is False or mergeable_state in {"CONFLICTING", "UNKNOWN"} or merge_state_status in {"DIRTY", "UNKNOWN"}):
        blockers.append("mergeability blocks merge")
    if "push" in actions and not bot_cleanup_eligible:
        blockers.append("push readback is missing or does not match pushed commit")
    effective_head_sha = pr_head_after_push if bot_cleanup_eligible else view.get("headRefOid")
    return {
        "schemaVersion": "pr-process.publish-readiness.v1",
        "ok": not blockers,
        "requestedActions": actions,
        "deniedActions": denied_actions,
        "ambiguousActions": ambiguous_actions,
        "sideEffectAuthorization": authorization,
        "requiredApprovals": approvals,
        "blockers": blockers,
        "target": {
            "ownerRepo": target_owner_repo,
            "branch": target_branch,
            "expectedPushCommand": expected_push_command,
        },
        "readbackChecks": {
            "pushedCommit": pushed_commit,
            "prHeadAfterPush": pr_head_after_push,
            "pushReadbackMatches": bot_cleanup_eligible,
        },
        "botThreadCleanupEligible": bot_cleanup_eligible,
        "ciStatus": {"failingChecks": failing_checks, "pendingChecks": pending_checks, "raw": checks},
        "mergeability": {"mergeable": view.get("mergeable"), "mergeStateStatus": view.get("mergeStateStatus")},
        "mergeCommand": ["gh", "pr", "merge", str(state.get("number")), "--repo", str(state.get("ownerRepo"))] if "merge" in actions else None,
        "pr": {
            "ownerRepo": state.get("ownerRepo"),
            "number": state.get("number"),
            "baseRef": view.get("baseRefName"),
            "headRef": view.get("headRefName"),
            "headSha": effective_head_sha,
            "sourceHeadSha": view.get("headRefOid"),
            "author": author,
            "authenticatedUser": user,
            "isSelfOwned": is_self_owned,
            "isCrossRepository": is_cross_repo,
            "maintainerCanModify": view.get("maintainerCanModify"),
            "mergeable": view.get("mergeable"),
            "mergeStateStatus": view.get("mergeStateStatus"),
            "reviewDecision": view.get("reviewDecision"),
        },
        "commit": {
            "beforeHead": commit.get("beforeHead"),
            "afterHead": commit.get("afterHead"),
            "commitFull": commit_full,
            "stagedFiles": commit.get("stagedFiles") or [],
        },
        "sideEffectsExecuted": [],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-json", required=True)
    parser.add_argument("--request", default="")
    parser.add_argument("--commit-json", default="")
    parser.add_argument("--push-json", default="")
    parser.add_argument("--ledger-json", default="")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    state = json.loads(Path(args.state_json).expanduser().read_text(encoding="utf-8"))
    readiness = build_readiness(state, args.request, load_optional(args.commit_json), load_optional(args.push_json), load_optional(args.ledger_json))
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(readiness, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"ok: {readiness['ok']}")
    return 0 if readiness["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
