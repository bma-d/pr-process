#!/usr/bin/env python3
"""Plan or resolve GitHub review threads from a verified ledger."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any


SAFE_STATUSES = {"fixed", "stale", "rejected"}


def run(cmd: list[str], cwd: Path | None = None) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, text=True, capture_output=True)
    return {"cmd": cmd, "cwd": str(cwd) if cwd else None, "returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr, "ok": proc.returncode == 0}


def values(obj: Any) -> list[Any]:
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for key in ["items", "ledger", "comments", "materialComments", "ownRecheckLedger"]:
            if isinstance(obj.get(key), list):
                return obj[key]
    return []


def get_any(row: dict[str, Any], names: list[str]) -> Any:
    for name in names:
        if name in row:
            return row[name]
    return None


def thread_ids(row: dict[str, Any]) -> list[str]:
    ids: list[str] = []
    for key in ["reviewThreadId", "review_thread_id", "threadId", "thread_id"]:
        value = row.get(key)
        if isinstance(value, str) and value:
            ids.append(value)
    for key in ["duplicateThreadIds", "duplicate thread IDs", "duplicate_thread_ids"]:
        value = row.get(key)
        if isinstance(value, list):
            ids.extend([str(v) for v in value if v])
    return sorted(set(ids))


def author_matches_scope(row: dict[str, Any], author_scope: str, authenticated_user: str) -> tuple[bool, str]:
    author_type = str(get_any(row, ["authorType", "author type"]) or "").lower()
    author = str(row.get("author") or "")
    if author_scope == "automated":
        return author_type == "automated bot", f"{author_type or 'unknown'} thread is not automated"
    if author_scope == "authenticated-user":
        if not authenticated_user:
            return False, "authenticated-user scope requires --authenticated-user"
        return author == authenticated_user, f"{author or 'unknown'} is not authenticated user {authenticated_user}"
    if author_scope == "human-explicit":
        return author_type == "human", f"{author_type or 'unknown'} thread is not explicit human"
    if author_scope == "all":
        return True, ""
    return False, f"unknown author scope {author_scope}"


def build_plan(
    ledger: list[Any],
    include_human: bool,
    allow_addressed: bool,
    reply_mode: str = "if-present",
    require_resolution_comment: bool = False,
    author_scope: str = "automated",
    authenticated_user: str = "",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    candidates: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    safe_statuses = set(SAFE_STATUSES)
    if allow_addressed:
        safe_statuses.add("addressed")
    for row in ledger:
        if not isinstance(row, dict):
            continue
        ids = thread_ids(row)
        status = str(get_any(row, ["resolution", "status", "ledgerStatus"]) or "").lower()
        author_type = str(get_any(row, ["authorType", "author type"]) or "").lower()
        author = str(row.get("author") or "")
        evidence = row.get("evidence") or row.get("claim") or row.get("url")
        resolution_comment = row.get("resolutionComment") or row.get("resolution_comment") or ""
        reason = ""
        scope_ok, scope_reason = author_matches_scope(row, "human-explicit" if include_human else author_scope, authenticated_user)
        if not ids:
            reason = "no review thread id"
        elif status not in safe_statuses:
            reason = f"status {status or 'missing'} is not safe"
        elif not scope_ok:
            reason = scope_reason
        elif not evidence:
            reason = "missing verification evidence"
        elif (require_resolution_comment or reply_mode == "required") and not resolution_comment:
            reason = "missing resolution comment"
        if reason:
            skipped.append({"threadIds": ids, "status": status, "author": author, "reason": reason})
            continue
        for tid in ids:
            candidates.append(
                {
                    "threadId": tid,
                    "status": status,
                    "author": author,
                    "authorType": author_type,
                    "url": row.get("url"),
                    "evidence": evidence,
                    "resolutionComment": resolution_comment,
                    "replyMode": reply_mode,
                    "willReply": reply_mode != "none" and bool(resolution_comment),
                }
            )
    return candidates, skipped


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger-json", required=True)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--include-human", action="store_true")
    parser.add_argument("--allow-addressed", action="store_true")
    parser.add_argument("--reply-mode", choices=["none", "if-present", "required"], default="if-present")
    parser.add_argument("--require-resolution-comment", action="store_true")
    parser.add_argument("--author-scope", choices=["automated", "authenticated-user", "human-explicit", "all"], default="automated")
    parser.add_argument("--authenticated-user", default="")
    parser.add_argument("--expected-head-sha", default="")
    parser.add_argument("--original-head-sha", default="")
    parser.add_argument("--readback-before", action="store_true")
    parser.add_argument("--cwd", default="")
    parser.add_argument("--out", default="")
    args = parser.parse_args()
    cwd = Path(args.cwd).resolve() if args.cwd else None
    out = Path(args.out).expanduser() if args.out else Path(args.ledger_json).expanduser().with_suffix(".thread-resolution.json")
    try:
        data = json.loads(Path(args.ledger_json).expanduser().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        result = {
            "contractVersion": "pr-process.resolve-review-threads.v1",
            "ok": False,
            "execute": args.execute,
            "blocked": f"invalid ledger json: {exc}",
            "candidates": [],
            "skipped": [],
            "resolved": [],
            "commands": [],
        }
        out.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"artifact: {out}")
        print("ok: False")
        print(f"blocked: {result['blocked']}")
        return 1
    pr_info = (data.get("pr") or {}) if isinstance(data, dict) else {}
    lineage = (data.get("headLineage") or {}) if isinstance(data, dict) else {}
    ledger_head = pr_info.get("headSha")
    current_head = pr_info.get("currentHeadSha") or lineage.get("currentHeadSha")
    original_head = pr_info.get("originalHeadSha") or lineage.get("originalHeadSha") or ledger_head
    expected_matches = not args.expected_head_sha or args.expected_head_sha in {ledger_head, current_head}
    original_matches = not args.original_head_sha or args.original_head_sha == original_head
    if not expected_matches or not original_matches:
        result = {
            "contractVersion": "pr-process.resolve-review-threads.v1",
            "ok": False,
            "execute": args.execute,
            "blocked": "ledger head lineage does not match requested head constraints",
            "replyMode": args.reply_mode,
            "authorScope": args.author_scope,
            "expectedHeadSha": args.expected_head_sha,
            "originalHeadSha": args.original_head_sha or None,
            "ledgerHeadSha": ledger_head,
            "ledgerCurrentHeadSha": current_head,
            "ledgerOriginalHeadSha": original_head,
            "candidates": [],
            "skipped": [],
            "resolved": [],
            "commands": [],
        }
        out.write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(f"artifact: {out}")
        print("ok: False")
        print(f"blocked: {result['blocked']}")
        return 1
    candidates, skipped = build_plan(
        values(data),
        args.include_human,
        args.allow_addressed,
        args.reply_mode,
        args.require_resolution_comment,
        args.author_scope,
        args.authenticated_user,
    )
    commands: list[dict[str, Any]] = []
    resolved: list[dict[str, Any]] = []
    if args.execute:
        reply_query = "mutation($id:ID!,$body:String!){addPullRequestReviewThreadReply(input:{pullRequestReviewThreadId:$id,body:$body}){comment{id url}}}"
        query = "mutation($id:ID!){resolveReviewThread(input:{threadId:$id}){thread{id isResolved}}}"
        readback_query = "query($id:ID!){node(id:$id){... on PullRequestReviewThread{id isResolved}}}"
        for item in candidates:
            if args.readback_before:
                before_cmd = ["gh", "api", "graphql", "-f", f"query={readback_query}", "-F", f"id={item['threadId']}"]
                before_result = run(before_cmd, cwd)
                commands.append(before_result)
                if not before_result["ok"]:
                    resolved.append({"threadId": item["threadId"], "ok": False, "isResolved": None, "replyPosted": False, "raw": {}, "reason": "readback-before failed"})
                    continue
            reply_posted = False
            if item.get("willReply"):
                reply_cmd = ["gh", "api", "graphql", "-f", f"query={reply_query}", "-F", f"id={item['threadId']}", "-f", f"body={item['resolutionComment']}"]
                reply_result = run(reply_cmd, cwd)
                commands.append(reply_result)
                if not reply_result["ok"]:
                    resolved.append({"threadId": item["threadId"], "ok": False, "isResolved": None, "replyPosted": False, "raw": {}, "reason": "reply failed"})
                    continue
                reply_posted = True
            cmd = ["gh", "api", "graphql", "-f", f"query={query}", "-F", f"id={item['threadId']}"]
            result = run(cmd, cwd)
            commands.append(result)
            readback_cmd = ["gh", "api", "graphql", "-f", f"query={readback_query}", "-F", f"id={item['threadId']}"]
            readback_result = run(readback_cmd, cwd) if result["ok"] else {"cmd": readback_cmd, "cwd": str(cwd) if cwd else None, "returncode": None, "ok": False, "stdout": "", "stderr": "mutation failed; read-back skipped"}
            commands.append(readback_result)
            payload = {}
            if readback_result["stdout"].strip():
                try:
                    payload = json.loads(readback_result["stdout"])
                except json.JSONDecodeError:
                    payload = {}
            thread = (((payload.get("data") or {}).get("node") or {}))
            resolved.append({"threadId": item["threadId"], "ok": result["ok"] and readback_result["ok"], "isResolved": thread.get("isResolved"), "replyPosted": reply_posted, "raw": thread})
    ok = all(r.get("ok") and r.get("isResolved") for r in resolved) if args.execute else True
    result = {
        "contractVersion": "pr-process.resolve-review-threads.v1",
        "ok": ok,
        "execute": args.execute,
        "replyMode": args.reply_mode,
        "authorScope": args.author_scope,
        "expectedHeadSha": args.expected_head_sha or None,
        "originalHeadSha": args.original_head_sha or None,
        "ledgerHeadSha": ledger_head,
        "ledgerCurrentHeadSha": current_head,
        "ledgerOriginalHeadSha": original_head,
        "candidates": candidates,
        "skipped": skipped,
        "resolved": resolved,
        "commands": commands,
    }
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"ok: {ok}")
    print(f"candidates: {len(candidates)}")
    print(f"skipped: {len(skipped)}")
    if args.execute:
        print(f"resolved: {sum(1 for r in resolved if r.get('isResolved'))}/{len(resolved)}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
