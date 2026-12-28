#!/usr/bin/env python3
"""Build a canonical comment ledger from pr-state material comments."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
from typing import Any

from pr_process_common import latest_unresolved_bot_review_signal


def load_json(path: str) -> dict[str, Any]:
    return json.loads(Path(path).expanduser().read_text(encoding="utf-8"))


def stable_key(row: dict[str, Any]) -> str:
    base = "|".join(
        str(row.get(key) or "")
        for key in ["claimKey", "path", "line", "side", "commitId", "author", "source", "body"]
    )
    return hashlib.sha1(base.encode("utf-8", "ignore")).hexdigest()[:16]


def unique_values(values: list[Any]) -> list[Any]:
    result: list[Any] = []
    for value in values:
        if value in {None, ""} or value in result:
            continue
        result.append(value)
    return result


def ledger_group_key(row: dict[str, Any]) -> tuple[str, str] | tuple[str, str, str, str, str, str, str]:
    if row.get("source") in {"review-comment", "review-thread"} and row.get("id"):
        return ("review-comment-id", str(row["id"]))
    return (
        "claim",
        str(row.get("claimKey") or ""),
        str(row.get("path") or ""),
        str(row.get("line") or ""),
        str(row.get("side") or ""),
        str(row.get("commitId") or ""),
        str(row.get("author") or ""),
    )


def merge_comment_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[tuple[Any, ...], dict[str, Any]] = {}
    for row in rows:
        key = ledger_group_key(row)
        existing = groups.get(key)
        if existing is None:
            groups[key] = {**row}
            existing = groups[key]
        else:
            for field in ("reviewThreadId", "threadResolved", "path", "line", "side", "commitId", "url", "createdAt"):
                if existing.get(field) in {None, ""} and row.get(field) not in {None, ""}:
                    existing[field] = row[field]

        duplicate_ids = list(existing.get("duplicateIds") or [])
        duplicate_urls = list(existing.get("duplicateUrls") or [])
        duplicate_thread_ids = list(existing.get("duplicateThreadIds") or [])
        duplicate_thread_resolved = list(existing.get("duplicateThreadResolved") or [])

        for duplicate_id in row.get("duplicateIds") or []:
            duplicate_ids.append(duplicate_id)
        if existing.get("id") != row.get("id"):
            duplicate_ids.append(row.get("id"))

        for duplicate_url in row.get("duplicateUrls") or []:
            duplicate_urls.append(duplicate_url)
        if existing.get("url") != row.get("url"):
            duplicate_urls.append(row.get("url"))

        for duplicate_thread_id in row.get("duplicateThreadIds") or []:
            duplicate_thread_ids.append(duplicate_thread_id)
        if row.get("reviewThreadId"):
            duplicate_thread_ids.append(row.get("reviewThreadId"))

        for thread_resolved in row.get("duplicateThreadResolved") or []:
            duplicate_thread_resolved.append(thread_resolved)
        if isinstance(row.get("threadResolved"), bool):
            duplicate_thread_resolved.append(row.get("threadResolved"))

        existing["duplicateIds"] = unique_values(duplicate_ids)
        existing["duplicateUrls"] = unique_values(duplicate_urls)
        existing["duplicateThreadIds"] = unique_values(duplicate_thread_ids)
        existing["duplicateThreadResolved"] = unique_values(duplicate_thread_resolved)
    return list(groups.values())


def state_pr(state: dict[str, Any]) -> dict[str, Any]:
    view = state.get("view") or {}
    return {
        "ownerRepo": state.get("ownerRepo"),
        "number": state.get("number"),
        "headSha": view.get("headRefOid"),
        "originalHeadSha": view.get("headRefOid"),
        "currentHeadSha": view.get("headRefOid"),
        "baseRef": view.get("baseRefName"),
        "headRef": view.get("headRefName"),
    }


def ledger_items(rows: list[dict[str, Any]], mode: str) -> list[dict[str, Any]]:
    rows = merge_comment_rows(rows)
    if mode in {"latest-bot", "latest-bot-review"}:
        signal = latest_unresolved_bot_review_signal(rows)
        keys = {signal.get("claimKey")} if signal else set()
        rows = [row for row in rows if row.get("claimKey") in keys]
    items = []
    for row in rows:
        items.append(
            {
                "key": stable_key(row),
                "status": row.get("status") or "pending",
                "verification": row.get("verification") or "pending",
                "resolution": row.get("resolution") or "",
                "threadResolution": row.get("threadResolution") or ("available" if row.get("reviewThreadId") or row.get("duplicateThreadIds") else "unavailable"),
                "id": row.get("id"),
                "author": row.get("author"),
                "authorType": row.get("authorType"),
                "authorActorKind": row.get("authorActorKind"),
                "source": row.get("source"),
                "reviewState": row.get("reviewState"),
                "path": row.get("path"),
                "line": row.get("line"),
                "side": row.get("side"),
                "commitId": row.get("commitId"),
                "claim": (row.get("body") or row.get("claim") or "").strip(),
                "url": row.get("url"),
                "reviewThreadId": row.get("reviewThreadId"),
                "duplicateIds": row.get("duplicateIds") or [],
                "duplicateUrls": row.get("duplicateUrls") or [],
                "duplicateThreadIds": row.get("duplicateThreadIds") or [],
                "threadResolved": row.get("threadResolved"),
                "evidence": row.get("evidence") or "",
                "resolutionComment": row.get("resolutionComment") or "",
            }
        )
    return items


def build_ledger(state: dict[str, Any], mode: str) -> dict[str, Any]:
    rows = state.get("materialComments") or state.get("items") or []
    return {
        "schemaVersion": "pr-process.comment-ledger.v1",
        "mode": mode,
        "generatedAt": dt.datetime.now(dt.UTC).isoformat().replace("+00:00", "Z"),
        "pr": state_pr(state),
        "headLineage": state.get("headLineage")
        or {
            "schemaVersion": "pr-process.head-lineage.v1",
            "originalHeadSha": (state.get("view") or {}).get("headRefOid"),
            "currentRemoteHeadSha": (state.get("view") or {}).get("headRefOid"),
        },
        "testPaths": [],
        "items": ledger_items([row for row in rows if isinstance(row, dict)], mode),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-json", required=True)
    parser.add_argument("--mode", choices=["all-material", "latest-bot", "latest-bot-review", "review-only", "fix-request"], default="all-material")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    state = load_json(args.state_json)
    ledger = build_ledger(state, args.mode)
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"items: {len(ledger['items'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
