#!/usr/bin/env python3
"""Build a scoped auto-fix plan from validated review findings."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any


FIXABLE_STATUSES = {"fixable", "confirmed", "valid", "open"}
REPORT_ONLY_BUDGET_DISPOSITIONS = {
    "report-only",
    "report-only-scope-expansion",
    "scope-expansion",
    "outside-budget",
    "out-of-budget",
    "over-budget",
}
ACTION_ROUTE_FIELDS = (
    "finalAction",
    "final_action",
    "action",
    "actionRoute",
    "actionRouting",
    "route",
)
ASK_USER_ACTIONS = {
    "ask-user",
    "askuser",
    "user-decision",
    "needs-user",
    "needs-authorization",
}


def rows(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [row for row in data if isinstance(row, dict)]
    if isinstance(data, dict):
        for key in ["findings", "items", "validatedFindings"]:
            if isinstance(data.get(key), list):
                return [row for row in data[key] if isinstance(row, dict)]
    return []


def budget_disposition(finding: dict[str, Any]) -> str:
    raw = (
        finding.get("changeBudgetDisposition")
        or finding.get("change_budget_disposition")
        or finding.get("budgetDisposition")
        or ""
    )
    hyphenated = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", str(raw).strip())
    return re.sub(r"[\s_]+", "-", hyphenated).lower()


def normalize_label(raw: Any) -> str:
    if isinstance(raw, dict):
        for key in ACTION_ROUTE_FIELDS:
            if raw.get(key):
                raw = raw[key]
                break
    hyphenated = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "-", str(raw or "").strip())
    return re.sub(r"[\s_]+", "-", hyphenated).lower()


def action_route(finding: dict[str, Any]) -> str:
    for field in ACTION_ROUTE_FIELDS:
        action = normalize_label(finding.get(field))
        if action:
            return action
    return ""


def is_report_only_scope_expansion(finding: dict[str, Any]) -> bool:
    if finding.get("reportOnly"):
        return True
    return budget_disposition(finding) in REPORT_ONLY_BUDGET_DISPOSITIONS


def build_plan(findings: list[dict[str, Any]], change_budget: dict[str, Any] | None = None) -> dict[str, Any]:
    fix_groups: list[dict[str, Any]] = []
    skipped: list[dict[str, Any]] = []
    report_only_scope_expansions: list[dict[str, Any]] = []
    for idx, finding in enumerate(findings, 1):
        status = str(finding.get("status") or finding.get("resolution") or "open").lower()
        if is_report_only_scope_expansion(finding):
            skipped_row = {"id": finding.get("id") or idx, "reason": "report-only scope expansion", "finding": finding}
            skipped.append(skipped_row)
            report_only_scope_expansions.append(skipped_row)
            continue
        if action_route(finding) in ASK_USER_ACTIONS:
            skipped.append(
                {
                    "id": finding.get("id") or idx,
                    "reason": "ask-user authorization needed",
                    "finding": finding,
                }
            )
            continue
        if status not in FIXABLE_STATUSES:
            skipped.append({"id": finding.get("id") or idx, "reason": f"not fixable: {status}", "finding": finding})
            continue
        files = [finding["file"]] if finding.get("file") else finding.get("files") or []
        fix_groups.append(
            {
                "id": finding.get("id") or f"fix-{idx}",
                "severity": finding.get("severity") or finding.get("priority"),
                "files": files,
                "summary": finding.get("title") or finding.get("summary") or finding.get("body") or "",
                "evidence": finding.get("evidence") or finding.get("repro"),
                "verification": finding.get("verification") or finding.get("tests") or [],
                "risk": finding.get("risk") or "unknown",
            }
        )
    return {
        "schemaVersion": "pr-process.auto-fix-plan.v1",
        "changeBudget": change_budget or {},
        "fixGroups": fix_groups,
        "skipped": skipped,
        "reportOnlyScopeExpansions": report_only_scope_expansions,
        "ok": bool(fix_groups),
    }


def load_budget(path: str) -> dict[str, Any]:
    if not path:
        return {}
    data = json.loads(Path(path).expanduser().read_text(encoding="utf-8"))
    return data if isinstance(data, dict) else {}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--findings-json", required=True)
    parser.add_argument("--change-budget-json", default="")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    data = json.loads(Path(args.findings_json).expanduser().read_text(encoding="utf-8"))
    input_budget = data.get("changeBudget") if isinstance(data, dict) else {}
    plan = build_plan(rows(data), load_budget(args.change_budget_json) or input_budget)
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"fix_groups: {len(plan['fixGroups'])}")
    print(f"skipped: {len(plan['skipped'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
