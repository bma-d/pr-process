#!/usr/bin/env python3
"""Build a terminal side-effect consumption plan for pr-process routes."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


ACTIONS = ("push", "post", "approve", "request-changes", "merge", "resolve-threads", "publish-readiness")


def load_optional(path: str) -> dict[str, Any]:
    return json.loads(Path(path).expanduser().read_text(encoding="utf-8")) if path else {}


def action_status(action: str, artifacts: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if action == "push":
        push = artifacts.get("push") or {}
        if push.get("ok") and push.get("pushedCommit") and push.get("prHeadAfterPush") == push.get("pushedCommit"):
            return {"action": action, "status": "completed", "consumer": "push_pr_head.py", "evidence": push.get("headLineage") or push}
        return {"action": action, "status": "blocked", "consumer": "push_pr_head.py", "reason": push.get("blocked") or "push/read-back artifact missing"}
    if action in {"post", "approve", "request-changes"}:
        packet = artifacts.get("prCommentPacket") or {}
        if packet.get("schemaVersion") == "pr-process.review-comment-packet.v1":
            return {"action": action, "status": "ready", "consumer": "review-posting-skill", "evidence": {"ownerRepo": packet.get("ownerRepo"), "number": packet.get("number"), "reviewedHeadSha": packet.get("reviewedHeadSha")}}
        return {"action": action, "status": "blocked", "consumer": "review-posting-skill", "reason": "review comment packet missing"}
    if action == "resolve-threads":
        resolution = artifacts.get("threadResolution") or {}
        if resolution.get("ok") and resolution.get("execute"):
            return {"action": action, "status": "completed", "consumer": "resolve_review_threads.py", "evidence": {"resolved": resolution.get("resolved"), "headLineage": {k: resolution.get(k) for k in ["ledgerHeadSha", "ledgerCurrentHeadSha", "ledgerOriginalHeadSha"]}}}
        return {"action": action, "status": "blocked", "consumer": "resolve_review_threads.py", "reason": resolution.get("blocked") or "thread resolution artifact missing or plan-only"}
    if action == "merge":
        readiness = artifacts.get("publishReadiness") or {}
        if readiness.get("ok") and "merge" in readiness.get("requestedActions", []):
            return {"action": action, "status": "ready", "consumer": "guarded merge step", "evidence": readiness.get("mergeCommand")}
        return {"action": action, "status": "blocked", "consumer": "guarded merge step", "reason": "merge readiness missing or blocked"}
    if action == "publish-readiness":
        readiness = artifacts.get("publishReadiness") or {}
        if readiness.get("schemaVersion") == "pr-process.publish-readiness.v1":
            return {"action": action, "status": "completed", "consumer": "build_publish_readiness.py", "evidence": {"ok": readiness.get("ok"), "blockers": readiness.get("blockers")}}
        return {"action": action, "status": "blocked", "consumer": "build_publish_readiness.py", "reason": "publish-readiness artifact missing"}
    return {"action": action, "status": "not-applicable", "reason": "unknown action"}


def build_plan(state: dict[str, Any], artifacts: dict[str, dict[str, Any]]) -> dict[str, Any]:
    route_plan = state.get("routePlan") or {}
    authorization = route_plan.get("sideEffectAuthorization") or {}
    requested = sorted(set(route_plan.get("sideEffectRequests") or authorization.get("requested") or []))
    denied = sorted(set(authorization.get("denied") or []))
    ambiguous = sorted(set(authorization.get("ambiguous") or []))
    actions = [action_status(action, artifacts) for action in requested]
    for action in denied:
        actions.append({"action": action, "status": "denied", "reason": "explicitly denied by user intent"})
    for action in ambiguous:
        actions.append({"action": action, "status": "blocked", "reason": "ambiguous side-effect authorization"})
    missing = [action for action in requested if action not in ACTIONS]
    for action in missing:
        actions.append({"action": action, "status": "blocked", "reason": "unknown side-effect action"})
    unconsumed = [row for row in actions if row["status"] in {"blocked", "ready"} and row["action"] in requested]
    blocked = [row for row in actions if row["status"] == "blocked" and row["action"] in requested]
    return {
        "schemaVersion": "pr-process.side-effects-plan.v1",
        "ok": not ambiguous and not missing and not blocked,
        "initialDispatch": route_plan.get("initialDispatch") or state.get("downstreamDispatch"),
        "requestedActions": requested,
        "deniedActions": denied,
        "ambiguousActions": ambiguous,
        "actions": actions,
        "unconsumedOrBlocked": unconsumed,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-json", required=True)
    parser.add_argument("--publish-readiness-json", default="")
    parser.add_argument("--push-json", default="")
    parser.add_argument("--thread-resolution-json", default="")
    parser.add_argument("--review-comment-packet-json", default="")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    state = json.loads(Path(args.state_json).expanduser().read_text(encoding="utf-8"))
    plan = build_plan(
        state,
        {
            "publishReadiness": load_optional(args.publish_readiness_json),
            "push": load_optional(args.push_json),
            "threadResolution": load_optional(args.thread_resolution_json),
            "prCommentPacket": load_optional(args.review_comment_packet_json),
        },
    )
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"ok: {plan['ok']}")
    print(f"requested: {len(plan['requestedActions'])}")
    return 0 if plan["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
