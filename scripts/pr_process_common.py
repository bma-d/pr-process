"""Shared helpers for pr-process scripts."""

from __future__ import annotations

import datetime as dt
import hashlib
import re
from typing import Any


STATUS_ONLY = re.compile(
    r"^\s*(resolved|fixed|addressed|done|resolved at\s+[0-9a-f]{7,40}|fixed in\s+[0-9a-f]{7,40})[\s.!:-]*$",
    re.I,
)
ACTION_HINT = re.compile(
    r"bug|fix|should|must|need|missing|wrong|fail|test|docs?|code|line|behavior|regression|security|null|crash|error",
    re.I,
)
KNOWN_BOT_LOGIN = re.compile(
    r"^(?:coderabbitai|augmentcode|codecov|sonarcloud|snyk-bot|dependabot(?:\[bot\])?|renovate(?:\[bot\])?|github-actions(?:\[bot\])?)$",
    re.I,
)
BOT_REVIEW_TRIGGER = re.compile(r"^\s*(?:@(coderabbitai|augmentcode)\s+review(?:\s+please)?\s*)+$", re.I)
BOT_REVIEW_STATUS = re.compile(
    r"(?:review triggered|full review triggered|actions performed|review command invocation|"
    r"sorry,\s+augment failed to review this pull request)",
    re.I,
)
AWS_GITSYNC_NO_CHANGE = re.compile(
    r"\s*this commit updates a branch tracked by aws cloudformation gitsync\.\s*"
    r"below is a summary of the changes that would be generated if you merged the change in:\s*"
    r"stack\s*:\s*`[^`]+`\s*"
    r"summary:\s*change set creation failed with message [`'\"]?"
    r"the submitted information (?:didn['’]t|did not) contain changes\."
    r"\s*submit different information to create a change set\.?[`'\"]?\s*",
    re.I | re.S,
)
NON_ACTIONABLE_ISSUE_MARKERS = (
    "<!-- this is an auto-generated comment: summarize by coderabbit.ai -->",
    "<!-- augment-pr-summary -->",
    "<!-- review_stack_entry_start -->",
    "<!-- walkthrough_start -->",
    "<!-- review_comment_addressed -->",
)
RESOLUTION_UPDATE = re.compile(
    r"^\s*(?:thanks\b.*)?(?:addressed (?:all|the latest|latest|previous) review (?:feedback|comments)|"
    r".*already resolved|.*no further changes needed|.*fixes look correct)",
    re.I | re.S,
)
COMMIT_UPDATE = re.compile(r"^\s*(?:repositioned|moved|updated|rebased|pushed)\b.*\b(?:new commit|commit on top|no force-push|pushed)\b", re.I | re.S)
REVIEW_CONTEXT_UPDATE = re.compile(
    r"^\s*(?:intentional\b|by design\b|expected\b|works as intended\b|"
    r"no change needed\b|no further changes needed\b|fixes look correct\b|already resolved\b)",
    re.I | re.S,
)


def parse_time(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def author_login(obj: Any) -> str:
    author = obj.get("author") if isinstance(obj, dict) else None
    if isinstance(author, dict):
        return author.get("login") or ""
    if isinstance(obj.get("user"), dict):
        return obj["user"].get("login") or ""
    return ""


def github_actor_kind(obj: Any) -> str:
    if not isinstance(obj, dict):
        return ""
    for key in ("author", "user"):
        actor = obj.get(key)
        if isinstance(actor, dict):
            value = actor.get("type") or actor.get("__typename")
            if value:
                return str(value)
    return ""


def body_of(obj: dict[str, Any]) -> str:
    return obj.get("body") or obj.get("bodyText") or ""


def is_status_only(body: str) -> bool:
    return bool(STATUS_ONLY.match(body.strip()))


def is_non_actionable_issue_comment(body: str) -> bool:
    compact = body.strip().lower()
    if BOT_REVIEW_TRIGGER.match(body) or BOT_REVIEW_STATUS.search(body):
        return True
    if AWS_GITSYNC_NO_CHANGE.fullmatch(body):
        return True
    if any(marker in compact for marker in NON_ACTIONABLE_ISSUE_MARKERS):
        return True
    return bool(RESOLUTION_UPDATE.search(body) or COMMIT_UPDATE.search(body))


def is_material(body: str, source: str) -> bool:
    if not body.strip() or is_status_only(body):
        return False
    if source == "issue-comment":
        if is_non_actionable_issue_comment(body):
            return False
        return bool(ACTION_HINT.search(body))
    return True


def is_non_actionable_review_context(body: str, login: str) -> bool:
    if bot_type(login) != "human":
        return False
    return bool(REVIEW_CONTEXT_UPDATE.search(body.strip()) or RESOLUTION_UPDATE.search(body))


def normalize_claim(path: str, body: str, line: Any = None, side: Any = None, commit_id: str | None = None) -> str:
    compact = re.sub(r"\s+", " ", body.strip().lower())
    compact = re.sub(r"https?://\S+", "", compact)
    digest = hashlib.sha1(compact[:500].encode("utf-8", "ignore")).hexdigest()[:12]
    location = f"{path or 'no-path'}:{line or 'no-line'}:{side or 'no-side'}:{commit_id or 'no-commit'}"
    return f"{location}:{digest}"


def bot_type(login: str, actor_kind: str = "") -> str:
    actor = actor_kind.lower()
    if actor in {"bot", "app", "githubapp"}:
        return "automated bot"
    if actor and actor not in {"user", "organization", "mannequin"}:
        return "unknown"
    if login and (KNOWN_BOT_LOGIN.match(login) or login.endswith("[bot]")):
        return "automated bot"
    return "human" if login else "unknown"


def is_automated_author(login: str) -> bool:
    return bot_type(login) == "automated bot"


def is_review_bot(login: str) -> bool:
    return bot_type(login) == "automated bot"


def is_material_automated_review(row: dict[str, Any]) -> bool:
    if str(row.get("authorType") or "").lower() != "automated bot" and not is_automated_author(str(row.get("author") or "")):
        return False
    if row.get("source") not in {"review-comment", "review-thread"}:
        return False
    return not is_explicitly_resolved_review_thread(row)


def latest_unresolved_bot_review_signal(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    candidates = [row for row in rows if is_material_automated_review(row)]
    if not candidates:
        return None

    def sort_key(row: dict[str, Any]) -> tuple[str, str]:
        return (str(row.get("createdAt") or ""), str(row.get("id") or row.get("url") or ""))

    latest = sorted(candidates, key=sort_key)[-1]
    return {
        "author": latest.get("author"),
        "source": latest.get("source"),
        "url": latest.get("url"),
        "path": latest.get("path"),
        "line": latest.get("line"),
        "createdAt": latest.get("createdAt"),
        "reviewThreadId": latest.get("reviewThreadId"),
        "claimKey": latest.get("claimKey"),
    }


def collect_comments(
    review_comments: list[dict[str, Any]],
    issue_comments: list[dict[str, Any]],
    review_threads: list[dict[str, Any]],
    reviews: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for review in reviews or []:
        add_row(
            rows,
            review,
            "review-body",
            None,
            None,
            review.get("submitted_at") or review.get("submittedAt"),
            review.get("commit_id") or review.get("commitId"),
            review_state=review.get("state"),
            review_dismissed=bool(review.get("dismissedAt") or review.get("dismissed_at")),
        )
    for c in review_comments:
        add_row(
            rows,
            c,
            "review-comment",
            c.get("path"),
            c.get("line") or c.get("original_line"),
            c.get("created_at"),
            c.get("commit_id") or c.get("original_commit_id"),
            side=c.get("side") or c.get("start_side"),
        )
    for c in issue_comments:
        add_row(rows, c, "issue-comment", None, None, c.get("created_at"), None)
    for t in review_threads:
        for c in ((t.get("comments") or {}).get("nodes") or []):
            add_row(
                rows,
                c,
                "review-thread",
                c.get("path") or t.get("path"),
                c.get("line") or t.get("line") or c.get("originalLine"),
                c.get("createdAt"),
                ((c.get("commit") or {}).get("oid")),
                t.get("id"),
                t.get("isResolved"),
                c.get("side") or t.get("side"),
            )
    return rows


def add_row(
    rows: list[dict[str, Any]],
    comment: dict[str, Any],
    source: str,
    path: str | None,
    line: Any,
    created_at: str | None,
    commit_id: str | None,
    thread_id: str | None = None,
    thread_resolved: bool | None = None,
    side: Any = None,
    review_state: Any = None,
    review_dismissed: bool = False,
) -> None:
    login = author_login(comment)
    actor_kind = github_actor_kind(comment)
    body = body_of(comment)
    if source in {"review-comment", "review-thread"} and is_non_actionable_review_context(body, login):
        return
    if source == "review-body" and review_dismissed:
        return
    if not is_material(body, source):
        return
    rows.append(
        {
            "id": comment.get("databaseId") or comment.get("id"),
            "url": comment.get("html_url") or comment.get("url"),
            "source": source,
            "author": login,
            "authorType": bot_type(login, actor_kind),
            "authorActorKind": actor_kind or None,
            "body": body,
            "claimKey": normalize_claim(path or "", body, line, side, commit_id),
            "path": path,
            "line": line,
            "side": side,
            "createdAt": created_at,
            "commitId": commit_id,
            "reviewState": review_state,
            "reviewThreadId": thread_id,
            "threadResolved": thread_resolved,
        }
    )


def dedupe_comments(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, dict[str, Any]] = {}
    for row in rows:
        comment_id = row.get("id")
        if comment_id and row.get("source") in {"review-comment", "review-thread"}:
            key = f"review-comment-id:{comment_id}"
        else:
            key = row["claimKey"]
        if key not in groups:
            groups[key] = {
                **row,
                "duplicateIds": [],
                "duplicateUrls": [],
                "duplicateThreadIds": [],
                "duplicateThreadResolved": [],
            }
            if row.get("reviewThreadId"):
                groups[key]["duplicateThreadIds"].append(row["reviewThreadId"])
                groups[key]["duplicateThreadResolved"].append(row.get("threadResolved"))
            continue
        groups[key]["duplicateIds"].append(row.get("id"))
        if row.get("url"):
            groups[key]["duplicateUrls"].append(row["url"])
        if row.get("reviewThreadId"):
            groups[key]["duplicateThreadIds"].append(row["reviewThreadId"])
            groups[key]["duplicateThreadResolved"].append(row.get("threadResolved"))
    return list(groups.values())


def review_thread_states(row: dict[str, Any]) -> list[bool]:
    states = list(row.get("duplicateThreadResolved") or [])
    if row.get("reviewThreadId"):
        states.append(row.get("threadResolved"))
    return [state for state in states if isinstance(state, bool)]


def is_explicitly_resolved_review_thread(row: dict[str, Any]) -> bool:
    states = review_thread_states(row)
    return bool(states) and all(state is True for state in states)


def own_recheck(rows: list[dict[str, Any]], me: str, commits: list[dict[str, Any]], head_sha: str | None) -> list[dict[str, Any]]:
    commit_rows = []
    for c in commits:
        commit = c.get("commit") or {}
        when = parse_time(((commit.get("committer") or {}).get("date")) or ((commit.get("author") or {}).get("date")))
        if c.get("sha") and when:
            commit_rows.append({"sha": c["sha"], "time": when})
    unique_rows: dict[Any, dict[str, Any]] = {}
    for row in rows:
        key = row.get("id") or (
            row.get("source"),
            row.get("url"),
            row.get("path"),
            row.get("line"),
            row.get("createdAt"),
            row.get("claimKey"),
        )
        existing = unique_rows.get(key)
        if not existing:
            unique_rows[key] = dict(row)
            continue
        for field in ("reviewThreadId", "threadResolved", "url", "path", "line", "commitId", "createdAt"):
            if existing.get(field) in {None, ""} and row.get(field) not in {None, ""}:
                existing[field] = row[field]
    ledger = []
    for row in unique_rows.values():
        if row.get("author") != me or is_status_only(row.get("body") or ""):
            continue
        if is_explicitly_resolved_review_thread(row):
            continue
        created = parse_time(row.get("createdAt"))
        later = [c["sha"] for c in commit_rows if created and c["time"] > created]
        head_mismatch = bool(row.get("commitId") and head_sha and row.get("commitId") != head_sha)
        if later or head_mismatch:
            ledger.append(
                {
                    "id": row.get("id"),
                    "url": row.get("url"),
                    "reviewThreadId": row.get("reviewThreadId"),
                    "claim": (row.get("body") or "").strip()[:240],
                    "path": row.get("path"),
                    "line": row.get("line"),
                    "commentTime": row.get("createdAt"),
                    "commentCommitId": row.get("commitId"),
                    "laterCommitShas": later,
                    "headMismatch": head_mismatch,
                    "needsRecheck": True,
                    "status": "pending",
                }
            )
    return ledger
