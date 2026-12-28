"""Route and scope classifiers for pr-process."""

from __future__ import annotations

import re
from pathlib import PurePosixPath
from typing import Any

from pr_process_common import is_explicitly_resolved_review_thread, latest_unresolved_bot_review_signal, review_thread_states


SENSITIVE_PATTERNS = {
    "auth": re.compile(r"auth|login|oauth|saml|session", re.I),
    "permission": re.compile(r"permission|policy|role|rbac|acl", re.I),
    "token-secret-crypto": re.compile(r"token|secret|credential|crypto|encrypt|hash|jwt", re.I),
    "webhook": re.compile(r"webhook|callback", re.I),
    "payment": re.compile(r"payment|billing|stripe|invoice", re.I),
    "migration-db-schema": re.compile(r"migration|schema|database|db/|sql|prisma|drizzle", re.I),
    "deployment-infra-ci": re.compile(r"deploy|infra|terraform|k8s|helm|docker|ci|workflow|production", re.I),
}

PROSE_EXTENSIONS = {".md", ".mdx", ".rst", ".txt", ".adoc"}
SIDE_EFFECT_ACTIONS = ("push", "post", "approve", "request-changes", "merge", "resolve-threads", "publish-readiness")
SIDE_EFFECT_PHRASES = {
    "request changes": "request-changes",
    "request-changes": "request-changes",
    "changes requested": "request-changes",
    "submit review": "post",
    "submit github review": "post",
    "review submission": "post",
    "post": "post",
    "push": "push",
    "approve": "approve",
    "approval": "approve",
    "merge": "merge",
    "resolve threads": "resolve-threads",
    "resolve review threads": "resolve-threads",
    "thread resolution": "resolve-threads",
    "publish": "publish-readiness",
    "publish readiness": "publish-readiness",
    "publish-readiness": "publish-readiness",
}
SIDE_EFFECT_ROUTE_WORDS = ("publish", "push", "post", "approve", "request changes", "merge", "submit review", "resolve threads")
NEGATION_RE = re.compile(r"\b(?:do not|don't|dont|no|never|without|neither)\b", re.I)
CLAUSE_SPLIT_RE = re.compile(r"(?:[.;]|\bbut\b|\bhowever\b)", re.I)

CODE_EXTENSIONS = {
    ".c",
    ".cc",
    ".cpp",
    ".cs",
    ".css",
    ".go",
    ".html",
    ".java",
    ".js",
    ".jsx",
    ".kt",
    ".kts",
    ".mjs",
    ".php",
    ".pl",
    ".py",
    ".rb",
    ".rs",
    ".scss",
    ".sh",
    ".sql",
    ".swift",
    ".ts",
    ".tsx",
    ".vue",
}

BEHAVIOR_PATH_PATTERNS = [
    re.compile(r"(^|/)(src|app|lib|server|api|scripts|bin|cmd|internal|packages|supabase|db|prisma|migrations|tests?|__tests__)(/|$)", re.I),
    re.compile(r"(^|/)(package-lock|pnpm-lock|yarn\.lock|package|requirements|pyproject|go\.mod|cargo\.toml|gemfile)(\.|$)", re.I),
    re.compile(r"(^|/)(Dockerfile|docker-compose|vercel|netlify|\.github/workflows|build|ci)(\.|/|$)", re.I),
]


def classify_plan_paths(changed_paths: list[str]) -> dict[str, Any]:
    """Classify docs-only plan PRs before generic sensitive-surface routing."""
    if not changed_paths:
        return {
            "docsOnly": False,
            "docsPlanPacket": False,
            "planReviewCandidate": False,
            "reason": "no changed paths",
            "representativePaths": [],
        }

    def is_safe_relative_path(path: str) -> bool:
        parts = PurePosixPath(path).parts
        return bool(parts) and not PurePosixPath(path).is_absolute() and all(part not in {"", ".."} for part in parts)

    def is_docs_prose(path: str) -> bool:
        lower = path.lower()
        suffix = PurePosixPath(lower).suffix
        return is_safe_relative_path(path) and suffix in PROSE_EXTENSIONS

    docs_only = all(is_docs_prose(path) for path in changed_paths)
    docs_plan_packet = docs_only and all(path.startswith("docs/plans/") for path in changed_paths)
    plan_named_docs = docs_only and any(
        re.search(r"(^|[/_.-])(plans?|roadmap|rollout|migration|strategy|handoff)([/_.-]|$)", path, re.I)
        for path in changed_paths
    )
    plan_review_candidate = docs_plan_packet or plan_named_docs
    if docs_plan_packet:
        reason = "all changed paths are under docs/plans"
    elif plan_named_docs:
        reason = "docs-only prose paths look plan-oriented"
    elif docs_only:
        reason = "docs-only prose paths, but not plan-oriented"
    else:
        reason = "non-docs or non-prose paths changed"
    return {
        "docsOnly": docs_only,
        "docsPlanPacket": docs_plan_packet,
        "planReviewCandidate": plan_review_candidate,
        "reason": reason,
        "representativePaths": changed_paths[:12],
    }


def classify_review_scope(changed_paths: list[str]) -> dict[str, Any]:
    code_like_paths: list[str] = []
    for path in changed_paths:
        lower = path.lower()
        suffix = PurePosixPath(lower).suffix
        if suffix in CODE_EXTENSIONS or any(pattern.search(path) for pattern in BEHAVIOR_PATH_PATTERNS):
            code_like_paths.append(path)
    return {
        "codeLike": bool(code_like_paths),
        "codeLikePaths": code_like_paths[:12],
        "reason": "code/schema/config/dependency/CI/release behavior changed" if code_like_paths else "no code-like paths detected",
    }


def _negated(text: str, phrase: str) -> bool:
    return bool(re.search(rf"\b(?:do not|don't|dont|no|never|without)\s+(?:[^.;]*?\b)?{re.escape(phrase)}\b", text))


def _actions_in_text(text: str) -> list[str]:
    found: list[str] = []
    for phrase, action in SIDE_EFFECT_PHRASES.items():
        if re.search(rf"\b{re.escape(phrase)}\b", text, re.I):
            found.append(action)
    return sorted(set(found))


def classify_side_effect_intent(intent: str) -> dict[str, Any]:
    text = intent.lower()
    requested: set[str] = set()
    denied: set[str] = set()
    ambiguous: set[str] = set()
    evidence: dict[str, list[str]] = {action: [] for action in SIDE_EFFECT_ACTIONS}
    clauses = [clause.strip(" ,") for clause in CLAUSE_SPLIT_RE.split(text) if clause.strip(" ,")]
    for clause in clauses:
        actions = _actions_in_text(clause)
        if not actions:
            continue
        negated = bool(NEGATION_RE.search(clause))
        target = denied if negated else requested
        for action in actions:
            target.add(action)
            evidence[action].append(clause)
    if "publish-readiness" not in requested and "publish-readiness" not in denied:
        if re.search(r"\bpublish\b", text) and not _negated(text, "publish"):
            requested.add("publish-readiness")
            evidence["publish-readiness"].append("publish")
    for action in requested & denied:
        ambiguous.add(action)
    requested -= ambiguous
    denied -= ambiguous
    by_action = {}
    for action in SIDE_EFFECT_ACTIONS:
        if action in ambiguous:
            status = "ambiguous"
        elif action in requested:
            status = "requested"
        elif action in denied:
            status = "denied"
        else:
            status = "not-mentioned"
        by_action[action] = {"status": status, "evidence": evidence[action]}
    return {
        "schemaVersion": "pr-process.side-effect-authorization.v1",
        "requested": sorted(requested),
        "denied": sorted(denied),
        "ambiguous": sorted(ambiguous),
        "byAction": by_action,
        "failClosed": bool(ambiguous),
    }


def normalize_intent(intent: str) -> set[str]:
    text = intent.lower()
    tokens = {token for token in re.split(r"[\s,;]+", text) if token}
    side_effect_auth = classify_side_effect_intent(intent)
    if re.search(r"\b(health[- ]fix|fix(?:ing)? health|merge[- ]ready|merge readiness|resolve conflicts?|fix conflicts?|rebase|update[- ]base)\b", text):
        tokens.add("health-fix")
    if re.search(r"\b(rebase|update[- ]base|resolve conflicts?|fix conflicts?)\b", text):
        tokens.add("rebase-update")
    if re.search(r"\b(rebase[- ]resolve[- ]conflicts?|resolve[- ]conflicts?[- ]then[- ]review)\b", text):
        tokens.add("rebase-resolve-conflict")
    if re.search(r"\b(fix|address|resolve)\b.*\b(comments?|review comments?|review feedback|bot)\b", text):
        tokens.add("comment-fix")
    if re.search(r"\b(reverify|re-verify|verify|fix(?:es|ing)?)\b", text):
        tokens.add("targeted-remediation")
    if re.search(r"\b(read[- ]only comments?|comments?[- ]only|comment triage|review[- ]thread resolution)\b", text):
        tokens.add("comment-review-only")
        tokens.add("comment-review-readonly")
    if re.search(
        r"\b(?:verify|reverify|re-verify|check|triage)\b.*\b(?:inline comments?|review comments?|comments?)\b"
        r"|\b(?:inline comments?|review comments?|comments?)\b.*\b(?:verify|reverify|re-verify|check|triage)\b",
        text,
    ):
        tokens.add("comment-review-only")
    if re.search(r"\b(resolve|resolved|resolution)\b.*\b(threads?|review threads?)\b", text):
        tokens.add("resolve-threads")
    if re.search(r"\b(draft[- ]review|review (?:this )?draft|process (?:this )?draft)\b", text):
        tokens.add("draft-review")
    if re.search(r"\b(super[- ]review)\b", text):
        tokens.add("super-review")
    if re.search(r"\b(specialized[- ]review|specialist[- ]only|surface[- ]review)\b", text):
        tokens.add("specialized-review")
    if re.search(r"\b(narrow[- ]only|specialist[- ]only|surface[- ]only)\b", text):
        tokens.add("narrow-only")
    if re.search(r"\b(escalated plan|plan escalation|high[- ]stakes plan|pivotal plan|orthogonal plan)\b", text):
        tokens.add("plan-escalation")
    if re.search(r"\b(auto[- ]fix|fix after review|review then fix|fix findings)\b", text):
        tokens.add("auto-fix")
    if re.search(r"\b(report[- ]only|read[- ]only|do not fix|no edits|review only)\b", text):
        tokens.add("report-only")
    if re.search(r"\b(conflict[- ]auto[- ]push|rebase[- ]resolve[- ]conflict[- ]auto[- ]push|auto[- ]push[- ]rebased[- ]head)\b", text):
        tokens.add("conflict-auto-push")
    if re.search(r"\bpublish(?:[- ]readiness)?\b", text):
        tokens.add("publish-readiness")
    if any(phrase in text for phrase in SIDE_EFFECT_ROUTE_WORDS) and (
        side_effect_auth["requested"] or side_effect_auth["ambiguous"]
    ):
        tokens.add("publish")
    for action in side_effect_auth["requested"]:
        tokens.add(action)
    for action in side_effect_auth["denied"]:
        tokens.add(f"no-{action}")
        tokens.discard(action)
    for action in side_effect_auth["ambiguous"]:
        tokens.add(f"ambiguous-{action}")
        tokens.discard(action)
    for action in ["fix", "commit"]:
        if _negated(text, action):
            tokens.add(f"no-{action}")
            tokens.discard(action)
    if "comment-fix" in tokens and "comment-review-readonly" not in tokens and "report-only" not in tokens:
        tokens.discard("comment-review-only")
    return tokens


def intent_flags(intent_tokens: set[str], authorization: dict[str, Any] | None = None) -> dict[str, bool]:
    requested = set((authorization or {}).get("requested") or [])
    return {
        "commentFix": "comment-fix" in intent_tokens,
        "commentReviewOnly": "comment-review-only" in intent_tokens or "report-only" in intent_tokens,
        "botReviewFix": "comment-fix" in intent_tokens,
        "ownRecheck": "own-recheck" in intent_tokens,
        "superReview": "super-review" in intent_tokens,
        "specializedReview": "specialized-review" in intent_tokens,
        "narrowOnly": "narrow-only" in intent_tokens,
        "planReview": "plan-review" in intent_tokens or "plan-escalation" in intent_tokens,
        "autoFix": "auto-fix" in intent_tokens,
        "rebaseOrUpdateBase": "rebase-update" in intent_tokens,
        "healthFix": "health-fix" in intent_tokens,
        "rebaseResolveConflict": "rebase-resolve-conflict" in intent_tokens,
        "postRequested": "post" in requested,
        "pushRequested": "push" in requested,
        "mergeRequested": "merge" in requested,
        "publishRequested": "publish-readiness" in requested or bool(requested),
        "conflictAutoPush": "conflict-auto-push" in intent_tokens,
        "reportOnly": "report-only" in intent_tokens,
    }


def side_effect_requests(intent_tokens: set[str], authorization: dict[str, Any] | None = None) -> list[str]:
    if authorization is not None:
        return sorted(set(authorization.get("requested") or []))
    requests = [action for action in SIDE_EFFECT_ACTIONS if action in intent_tokens and f"no-{action}" not in intent_tokens]
    return sorted(set(requests))


def head_policy_for_dispatch(dispatch: str | None) -> str:
    if dispatch in {"rebase-and-reverify-fixes", "rebase-resolve-conflict"}:
        return "local-rebased-head"
    if dispatch in {"super-review-auto-fix"}:
        return "post-fix-local-head"
    if dispatch in {"comment-review-then-super-review", "comment-review-only", "super-review", "specialized-then-super-review"}:
        return "same-pr-head"
    return "github-pr-head"


def dispatch_implies_super_review(dispatch: str | None) -> bool:
    return dispatch in {
        "super-review",
        "super-review-auto-fix",
        "comment-review-then-super-review",
        "specialized-then-super-review",
    }


def comment_signals(material_comments: list[dict[str, Any]], me: str = "") -> dict[str, Any]:
    latest_bot = latest_unresolved_bot_review_signal(material_comments)
    unresolved_bot = [
        row
        for row in material_comments
        if row.get("authorType") == "automated bot"
        and not is_explicitly_resolved_review_thread(row)
        and row.get("source") in {"review-comment", "review-thread"}
    ]
    resolved_bot = [
        row
        for row in material_comments
        if row.get("authorType") == "automated bot" and is_explicitly_resolved_review_thread(row)
    ]
    human_unresolved = [
        row
        for row in material_comments
        if row.get("authorType") != "automated bot" and not is_explicitly_resolved_review_thread(row)
    ]
    own_unresolved = [row for row in human_unresolved if me and row.get("author") == me]
    duplicate_groups = [row for row in material_comments if row.get("duplicateIds") or row.get("duplicateUrls") or row.get("duplicateThreadIds")]
    return {
        "materialCount": len(material_comments),
        "latestUnresolvedBotReview": latest_bot,
        "unresolvedAutomatedReviewCount": len(unresolved_bot),
        "ownUnresolvedMaterialCount": len(own_unresolved),
        "humanUnresolvedMaterialCount": len(human_unresolved),
        "resolvedAutomatedCount": len(resolved_bot),
        "duplicateGroupCount": len(duplicate_groups),
    }


def build_route_plan(
    downstream: str | None,
    reason: str,
    intent_tokens: set[str],
    material_comments: list[dict[str, Any]],
    me: str = "",
) -> dict[str, Any]:
    continuations: list[str] = []
    initial_dispatch = downstream
    authorization = classify_side_effect_intent(" ".join(sorted(intent_tokens)))
    explicit_authorization = {action for action in SIDE_EFFECT_ACTIONS if action in intent_tokens or f"no-{action}" in intent_tokens or f"ambiguous-{action}" in intent_tokens}
    if explicit_authorization:
        requested = sorted(action for action in explicit_authorization if action in intent_tokens)
        denied = sorted(action.removeprefix("no-") for action in intent_tokens if action.startswith("no-") and action.removeprefix("no-") in SIDE_EFFECT_ACTIONS)
        ambiguous = sorted(action.removeprefix("ambiguous-") for action in intent_tokens if action.startswith("ambiguous-") and action.removeprefix("ambiguous-") in SIDE_EFFECT_ACTIONS)
        authorization = {
            "schemaVersion": "pr-process.side-effect-authorization.v1",
            "requested": requested,
            "denied": denied,
            "ambiguous": ambiguous,
            "byAction": {
                action: {
                    "status": "ambiguous" if action in ambiguous else "requested" if action in requested else "denied" if action in denied else "not-mentioned",
                    "evidence": [],
                }
                for action in SIDE_EFFECT_ACTIONS
            },
            "failClosed": bool(ambiguous),
        }
    side_effects = side_effect_requests(intent_tokens, authorization)
    if downstream == "comment-review-only" and "super-review" in intent_tokens:
        initial_dispatch = "comment-review-then-super-review"
        continuations.append("super-review-after-comment-triage")
    if downstream == "comment-fix" and "super-review" in intent_tokens and "auto-fix" not in intent_tokens:
        continuations.append("super-review-after-comment-fix")
    if downstream == "comment-fix" and "auto-fix" in intent_tokens:
        continuations.append("super-review-auto-fix-after-comment-fix")
    if downstream == "super-review-auto-fix":
        continuations.append("fix-validated-super-review-findings")
    if downstream == "rebase-resolve-conflict":
        continuations.append("iterative-review-after-rebase-resolve-conflict")
        if "conflict-auto-push" in intent_tokens and "push" not in authorization.get("denied", []) and "push" not in authorization.get("ambiguous", []):
            side_effects = sorted(set(side_effects + ["push"]))
            authorization["requested"] = sorted(set((authorization.get("requested") or []) + ["push"]))
            authorization["byAction"]["push"]["status"] = "requested"
            authorization["byAction"]["push"].setdefault("evidence", []).append("conflict-auto-push")

    flags = intent_flags(intent_tokens, authorization)
    if initial_dispatch == "comment-fix":
        flags["commentFix"] = True
        flags["commentReviewOnly"] = False
    if dispatch_implies_super_review(initial_dispatch):
        flags["superReview"] = True

    return {
        "schemaVersion": "pr-process.route-plan.v1",
        "initialDispatch": initial_dispatch,
        "legacyDownstreamDispatch": downstream,
        "reason": reason,
        "intentTokens": sorted(intent_tokens),
        "intentFlags": flags,
        "sideEffectAuthorization": authorization,
        "sideEffectRequests": side_effects,
        "continuations": continuations,
        "headPolicy": head_policy_for_dispatch(initial_dispatch),
        "commentSignals": comment_signals(material_comments, me),
    }


def has_own_or_unresolved_material_comments(material_comments: list[dict[str, Any]], me: str) -> bool:
    for comment in material_comments:
        if is_explicitly_resolved_review_thread(comment):
            continue
        thread_states = review_thread_states(comment)
        if any(state is False for state in thread_states):
            return True
        if comment.get("author") == me:
            return True
        if not thread_states:
            return True
    return False


def _author_login(view: dict[str, Any]) -> str:
    author = view.get("author") or {}
    if isinstance(author, dict):
        return str(author.get("login") or "")
    return str(author or "")


def classify_route(
    view: dict[str, Any],
    metrics: dict[str, Any],
    material_comments: list[dict[str, Any]],
    recheck: list[dict[str, Any]],
    intent: str,
    me: str = "",
) -> tuple[str, str | None, str]:
    intent_tokens = normalize_intent(intent)
    state = view.get("state")
    if state != "OPEN":
        return "closed", None, "PR is not open"
    explicit_follow_up = bool(
        {
            "comment-fix",
            "comment-review-only",
            "auto-fix",
            "super-review",
            "specialized-review",
            "rebase-update",
            "health-fix",
            "publish",
            "merge",
            "post",
            "push",
            "approve",
            "request-changes",
            "draft-review",
        }.intersection(intent_tokens)
    )
    draft_bypass = {"draft-review", "auto-fix"}.intersection(intent_tokens) or (bool(me) and _author_login(view) == me)
    if view.get("isDraft") and not draft_bypass:
        return "draft", None, "PR is draft"
    approval_freshness = metrics.get("approvalFreshness") or {}
    if view.get("reviewDecision") == "APPROVED" and not explicit_follow_up and approval_freshness.get("fresh", True):
        return "approved", None, "Review decision already approved"
    health_blocked = metrics["healthBlocked"]
    review_blocked = metrics.get("reviewBlocked", health_blocked)
    merge_conflict_blocked = is_merge_conflict_blocked(metrics.get("mergeable"), metrics.get("mergeStateStatus"))
    bot_signal = latest_unresolved_bot_review_signal(material_comments)
    comments_need_handling = has_own_or_unresolved_material_comments(material_comments, me)
    targeted_intent = bool(
        {"comment-fix", "comment-review-only", "auto-fix"}.intersection(intent_tokens)
        or "targeted-remediation" in intent_tokens
        or bot_signal
        or recheck
        or comments_need_handling
    )
    if "rebase-update" in intent_tokens:
        if targeted_intent:
            return "needs-clone", "rebase-and-reverify-fixes", "Rebase/update-base plus comment/fix verification requested"
        if merge_conflict_blocked:
            return "needs-clone", "rebase-resolve-conflict", "Merge conflict needs local rebase/conflict resolution before review"
        return "needs-clone", "health-fix", "Rebase/update-base health work requested"
    if (
        "comment-review-readonly" in intent_tokens
        or (
            "comment-review-only" in intent_tokens
            and "comment-fix" not in intent_tokens
            and ("auto-fix" not in intent_tokens or "report-only" in intent_tokens)
        )
        or "resolve-threads" in intent_tokens
    ):
        return "needs-clone", "comment-review-only", "Read-only comment route requested"
    if "comment-fix" in intent_tokens and material_comments:
        return "needs-clone", "comment-fix", "Comment fix requested"
    if bot_signal and "report-only" not in intent_tokens:
        return "needs-clone", "comment-fix", "Unresolved automated review comments need verification/fix before broad review"
    if recheck:
        return "needs-clone", "recheck-comments", "Own actionable comments need recheck"
    if merge_conflict_blocked:
        return "needs-clone", "rebase-resolve-conflict", "Merge conflict needs local rebase/conflict resolution before review"
    if health_blocked and "health-fix" in intent_tokens:
        return "needs-clone", "health-fix", "Health blocker fix requested"
    if comments_need_handling and "auto-fix" in intent_tokens and "report-only" not in intent_tokens:
        return "needs-clone", "comment-fix", "Auto-fix requested; material comments require verification/fix first"
    if metrics["veryLarge"]:
        return "large-pr-split", None, "Very-large PR threshold met"
    if review_blocked:
        return "health-blockers", None, "Health blocker makes review unsafe"
    if comments_need_handling:
        return "needs-clone", "comment-review-only", "Own or unresolved material comments exist"
    if "auto-fix" in intent_tokens and "report-only" not in intent_tokens:
        return "needs-clone", "super-review-auto-fix", "Super-review auto-fix requested"
    if "specialized-review" in intent_tokens and metrics["sensitiveSurfaces"] and "narrow-only" not in intent_tokens:
        return "needs-clone", "specialized-then-super-review", "Specialized surface review plus broad review requested"
    plan_scope = metrics.get("planScope") or {}
    if plan_scope.get("planReviewCandidate") and ("plan-escalation" in intent_tokens or "super-review" in intent_tokens):
        return "needs-clone", "plan-review-escalated", plan_scope.get("reason") or "Plan review escalation requested"
    if "super-review" in intent_tokens:
        return "needs-clone", "super-review", "Super-review requested"
    if plan_scope.get("planReviewCandidate"):
        return "needs-clone", "plan-review", plan_scope.get("reason") or "Plan-only PR"
    if "specialized-review" in intent_tokens and metrics["sensitiveSurfaces"] and "narrow-only" in intent_tokens:
        return "needs-clone", "specialized-review", "Specialized surface review requested"
    review_scope = metrics.get("reviewScope") or {}
    if review_scope.get("codeLike"):
        return "needs-clone", "super-review", review_scope.get("reason") or "Code changes default to super-review"
    if "publish" in intent_tokens:
        return "needs-clone", "publish", "Publish/readiness side effect requested"
    reviews = view.get("reviews") or []
    comments = view.get("comments") or []
    if not reviews:
        return "needs-clone", "never-reviewed", "No reviews found"
    if reviews and not comments:
        return "needs-clone", "super-review", "Reviewed but not approved"
    return "needs-clone", "super-review", "Default review route"


def is_health_blocked(mergeable: Any, merge_state: Any, failing_checks: list[dict[str, Any]]) -> bool:
    mergeable_state = str(mergeable or "").upper()
    merge_state_value = str(merge_state or "").upper()
    return (
        mergeable is False
        or mergeable_state in {"CONFLICTING", "UNKNOWN"}
        or merge_state_value in {"DIRTY", "UNKNOWN"}
        or bool(failing_checks)
    )


def is_merge_conflict_blocked(mergeable: Any, merge_state: Any) -> bool:
    mergeable_state = str(mergeable or "").upper()
    merge_state_value = str(merge_state or "").upper()
    return mergeable_state == "CONFLICTING" or merge_state_value == "DIRTY"
