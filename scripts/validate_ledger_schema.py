#!/usr/bin/env python3
"""Validate canonical pr-process ledger shape."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from build_stacked_terminal_merge_ledger import validate_stacked_ledger


def validate(data: dict[str, Any]) -> tuple[bool, list[str]]:
    errors: list[str] = []
    schema = data.get("schemaVersion")
    if not isinstance(schema, str):
        errors.append("schemaVersion missing")
    known_schemas = {
        "pr-process.comment-ledger.v1",
        "pr-process.own-recheck-ledger.v1",
        "pr-process.auto-fix-plan.v1",
        "pr-process.review-comment-packet.v1",
        "pr-process.publish-readiness.v1",
        "pr-process.side-effects-plan.v1",
        "pr-process.stacked-terminal-merge.v1",
    }
    if isinstance(schema, str) and schema not in known_schemas:
        errors.append(f"unknown schemaVersion {schema}")
    item_schemas = {"pr-process.comment-ledger.v1", "pr-process.own-recheck-ledger.v1"}
    if schema in item_schemas and not isinstance(data.get("pr"), dict):
        errors.append("pr missing")
    if schema in item_schemas and not isinstance(data.get("items"), list):
        errors.append("items missing")
    if schema == "pr-process.auto-fix-plan.v1":
        if not isinstance(data.get("changeBudget"), dict) or not data.get("changeBudget"):
            errors.append("changeBudget missing")
        if not isinstance(data.get("fixGroups"), list):
            errors.append("fixGroups missing")
        if not isinstance(data.get("skipped"), list):
            errors.append("skipped missing")
        if not isinstance(data.get("reportOnlyScopeExpansions"), list):
            errors.append("reportOnlyScopeExpansions missing")
    if schema == "pr-process.review-comment-packet.v1":
        for field in ["target", "ownerRepo", "number", "reviewedHeadSha", "inlineComments", "bodyFindings", "excludedFindings", "body"]:
            if field not in data:
                errors.append(f"{field} missing")
        for field in ["ownerRepo", "number", "reviewedHeadSha"]:
            if field in data and not data.get(field):
                errors.append(f"{field} empty")
        target = data.get("target")
        if not isinstance(target, dict):
            errors.append("target is not object")
        else:
            for field in ["owner", "repo", "ownerRepo", "number", "reviewedHeadSha"]:
                if not target.get(field):
                    errors.append(f"target.{field} empty")
        for group in ["inlineComments", "bodyFindings"]:
            for idx, finding in enumerate(data.get(group) or []):
                if not isinstance(finding, dict):
                    errors.append(f"{group}[{idx}] is not object")
                    continue
                for field in ["status", "currentHeadEvidence", "anchorRisk"]:
                    if field not in finding:
                        errors.append(f"{group}[{idx}].{field} missing")
                if "currentHeadEvidence" in finding and not finding.get("currentHeadEvidence"):
                    errors.append(f"{group}[{idx}].currentHeadEvidence empty")
                if group == "bodyFindings" and not finding.get("bodyFallbackReason"):
                    errors.append(f"{group}[{idx}].bodyFallbackReason missing")
    if schema == "pr-process.publish-readiness.v1":
        for field in ["pr", "requestedActions", "target", "readbackChecks", "blockers", "mergeability", "sideEffectsExecuted"]:
            if field not in data:
                errors.append(f"{field} missing")
    if schema == "pr-process.side-effects-plan.v1":
        for field in ["requestedActions", "actions", "unconsumedOrBlocked"]:
            if field not in data:
                errors.append(f"{field} missing")
    if schema == "pr-process.stacked-terminal-merge.v1":
        errors.extend(validate_stacked_ledger(data))
    if schema == "pr-process.comment-ledger.v1" and not data.get("generatedAt"):
        errors.append("generatedAt missing")
    if schema == "pr-process.comment-ledger.v1" and "testPaths" in data:
        if not isinstance(data.get("testPaths"), list) or not all(
            isinstance(path, str) and path for path in data.get("testPaths") or []
        ):
            errors.append("testPaths must be a list of non-empty strings")
    for idx, item in enumerate(data.get("items") or []):
        if not isinstance(item, dict):
            errors.append(f"items[{idx}] is not object")
            continue
        if schema == "pr-process.comment-ledger.v1":
            required = [
                "key",
                "status",
                "verification",
                "resolution",
                "threadResolution",
                "id",
                "url",
                "reviewThreadId",
                "duplicateIds",
                "duplicateUrls",
                "duplicateThreadIds",
                "authorType",
                "evidence",
            ]
        elif schema == "pr-process.own-recheck-ledger.v1":
            required = ["status", "laterCommitEvidence", "latestHeadEvidence", "resolutionAction", "resolutionComment"]
        else:
            required = ["status"]
        for field in required:
            if field not in item and field not in data:
                errors.append(f"items[{idx}].{field} missing")
        if schema == "pr-process.own-recheck-ledger.v1":
            if item.get("resolutionAction") == "candidate-resolve-thread" and not item.get("resolutionComment"):
                errors.append(f"items[{idx}].resolutionComment required for candidate-resolve-thread")
            if item.get("status") in {"addressed", "outstanding", "stale", "blocked"} and not item.get("latestHeadEvidence"):
                errors.append(f"items[{idx}].latestHeadEvidence missing for final status")
        if schema == "pr-process.comment-ledger.v1" and "testPaths" in item:
            if not isinstance(item.get("testPaths"), list) or not all(
                isinstance(path, str) and path for path in item.get("testPaths") or []
            ):
                errors.append(f"items[{idx}].testPaths must be a list of non-empty strings")
        if not (item.get("key") or item.get("id") or item.get("reviewThreadId")) and schema not in {"pr-process.auto-fix-plan.v1", "pr-process.review-comment-packet.v1"}:
            errors.append(f"items[{idx}] lacks stable identifier")
    return not errors, errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger-json", required=True)
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    path = Path(args.ledger_json).expanduser()
    data = json.loads(path.read_text(encoding="utf-8"))
    ok, errors = validate(data)
    result = {"schemaVersion": "pr-process.ledger-validation.v1", "ok": ok, "errors": errors}
    if args.out:
        Path(args.out).expanduser().write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"ok: {ok}")
    for error in errors:
        print(f"error: {error}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
