#!/usr/bin/env python3
"""Build a deterministic stacked-terminal-merge ledger."""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "pr-process.stacked-terminal-merge.v1"
DEFAULT_REQUESTED = ["rebase/conflict-resolution", "push", "retarget", "read-back", "merge"]
DEFAULT_DENIED = ["approval", "request-changes", "deploy", "branch-delete"]
SUPER_REVIEW_NON_BLOCKING = {"clean", "no-findings", "findings-none", "non-blocking", "report-only", "stale", "rejected"}


def utc_now() -> str:
    return dt.datetime.now(dt.UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    return [value]


def unique_strings(values: list[Any]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for value in values:
        text = str(value)
        if text not in seen:
            result.append(text)
            seen.add(text)
    return result


def pr_number(item: dict[str, Any]) -> int | None:
    value = item.get("number")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def merge_stack_from(data: dict[str, Any], prs: list[dict[str, Any]]) -> list[int]:
    explicit = data.get("mergeStack")
    if isinstance(explicit, list) and explicit:
        return [int(value) for value in explicit]
    return [number for number in (pr_number(item) for item in prs) if number is not None]


def normalize_authorization(data: dict[str, Any]) -> dict[str, Any]:
    incoming = data.get("sideEffectAuthorization")
    auth = incoming if isinstance(incoming, dict) else {}
    return {
        "requested": unique_strings(as_list(auth.get("requested") or DEFAULT_REQUESTED)),
        "requestedCloseTargets": [int(value) for value in as_list(auth.get("requestedCloseTargets"))],
        "denied": unique_strings(as_list(auth.get("denied") or DEFAULT_DENIED)),
        "ambiguous": unique_strings(as_list(auth.get("ambiguous"))),
    }


def normalize_branch_deletion(data: dict[str, Any], head_refs: list[str]) -> dict[str, Any]:
    incoming = data.get("branchDeletion")
    branch_deletion = incoming if isinstance(incoming, dict) else {}
    remote_present = unique_strings(as_list(branch_deletion.get("remoteHeadsPresentAfterMerge")))
    explicitly_requested = bool(branch_deletion.get("explicitlyRequested"))
    delete_flag_used = bool(branch_deletion.get("ghDeleteBranchFlagUsed"))
    missing = sorted(set(head_refs) - set(remote_present))
    unexpected = missing if not explicitly_requested and delete_flag_used else []
    return {
        "explicitlyRequested": explicitly_requested,
        "ghDeleteBranchFlagUsed": delete_flag_used,
        "remoteHeadsPresentAfterMerge": remote_present,
        "autoDeletedOrExternallyDeletedHeads": missing if not delete_flag_used else [],
        "unexpectedDeletedHeads": unexpected,
        "observation": branch_deletion.get("observation") or "",
    }


def build_ledger(data: dict[str, Any]) -> dict[str, Any]:
    prs = [item for item in data.get("prs", []) if isinstance(item, dict)]
    head_refs = unique_strings([item.get("headRefName") or item.get("head") or "" for item in prs if item.get("headRefName") or item.get("head")])
    return {
        "schemaVersion": SCHEMA_VERSION,
        "generatedAt": data.get("generatedAt") or utc_now(),
        "repo": data.get("repo") or "",
        "route": data.get("route") or "stacked-terminal-merge",
        "tempClone": data.get("tempClone") or "",
        "goal": data.get("goal") or "",
        "closeTargets": [int(value) for value in as_list(data.get("closeTargets"))],
        "mergeStack": merge_stack_from(data, prs),
        "sideEffectAuthorization": normalize_authorization(data),
        "branchDeletion": normalize_branch_deletion(data, head_refs),
        "validation": data.get("validation") if isinstance(data.get("validation"), dict) else {},
        "prs": prs,
        "finalBase": data.get("finalBase") if isinstance(data.get("finalBase"), dict) else {},
        "blockers": as_list(data.get("blockers")),
    }


def validate_stacked_ledger(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if data.get("schemaVersion") != SCHEMA_VERSION:
        errors.append("schemaVersion must be pr-process.stacked-terminal-merge.v1")
    for field in ["repo", "route", "tempClone", "mergeStack", "sideEffectAuthorization", "branchDeletion", "prs", "finalBase", "blockers"]:
        if field not in data:
            errors.append(f"{field} missing")
    if data.get("route") != "stacked-terminal-merge":
        errors.append("route must be stacked-terminal-merge")
    if not data.get("repo"):
        errors.append("repo empty")
    if not isinstance(data.get("mergeStack"), list) or not data.get("mergeStack"):
        errors.append("mergeStack missing")
    prs = data.get("prs")
    if not isinstance(prs, list) or not prs:
        errors.append("prs missing")
    else:
        numbers = [pr_number(item) for item in prs if isinstance(item, dict)]
        if numbers != data.get("mergeStack"):
            errors.append("mergeStack must match prs[].number order")
        for idx, item in enumerate(prs):
            if not isinstance(item, dict):
                errors.append(f"prs[{idx}] is not object")
                continue
            for field in ["number", "title", "originalHead", "readBackHead", "retargetedBase", "state"]:
                if not item.get(field):
                    errors.append(f"prs[{idx}].{field} missing")
            if item.get("pushedHead") and item.get("readBackHead") != item.get("pushedHead"):
                errors.append(f"prs[{idx}].readBackHead must match pushedHead")
            if item.get("state") == "MERGED":
                review = item.get("superReview")
                if not isinstance(review, dict):
                    errors.append(f"prs[{idx}].superReview missing for merged PR")
                else:
                    reviewed_head = review.get("reviewedHead")
                    if not reviewed_head:
                        errors.append(f"prs[{idx}].superReview.reviewedHead missing")
                    elif reviewed_head != item.get("readBackHead"):
                        errors.append(f"prs[{idx}].superReview.reviewedHead must match readBackHead")
                    if not (review.get("artifact") or review.get("fallbackEvidence")):
                        errors.append(f"prs[{idx}].superReview artifact or fallbackEvidence missing")
                    decision = review.get("decision") or review.get("status")
                    if not decision:
                        errors.append(f"prs[{idx}].superReview.decision missing")
                    elif str(decision) not in SUPER_REVIEW_NON_BLOCKING:
                        errors.append(f"prs[{idx}].superReview.decision must be non-blocking")
                    if review.get("unresolvedMaterialFindings"):
                        errors.append(f"prs[{idx}].superReview.unresolvedMaterialFindings must be empty for merged PR")
                for field in ["mergeCommit", "mergedAt"]:
                    if not item.get(field):
                        errors.append(f"prs[{idx}].{field} missing for merged PR")
    auth = data.get("sideEffectAuthorization")
    if not isinstance(auth, dict):
        errors.append("sideEffectAuthorization is not object")
    else:
        for action in DEFAULT_REQUESTED:
            if action not in auth.get("requested", []):
                errors.append(f"sideEffectAuthorization.requested missing {action}")
        if "branch-delete" not in auth.get("denied", []):
            errors.append("sideEffectAuthorization.denied missing branch-delete")
    branch_deletion = data.get("branchDeletion")
    if not isinstance(branch_deletion, dict):
        errors.append("branchDeletion is not object")
    elif branch_deletion.get("unexpectedDeletedHeads"):
        errors.append("branchDeletion.unexpectedDeletedHeads must be empty unless branch deletion was explicitly requested")
    final_base = data.get("finalBase")
    if not isinstance(final_base, dict) or not final_base.get("branch") or not final_base.get("head"):
        errors.append("finalBase.branch/head missing")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="JSON file with stacked merge run data")
    parser.add_argument("--out", required=True, help="Output ledger JSON path")
    args = parser.parse_args()

    source = Path(args.input).expanduser()
    data = json.loads(source.read_text(encoding="utf-8"))
    ledger = build_ledger(data)
    errors = validate_stacked_ledger(ledger)
    out = Path(args.out).expanduser()
    out.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    print(f"artifact: {out}")
    print(f"ok: {not errors}")
    for error in errors:
        print(f"error: {error}")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
