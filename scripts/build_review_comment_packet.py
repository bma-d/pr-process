#!/usr/bin/env python3
"""Build reviewer-facing PR comment packet from findings."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from validate_ledger_schema import validate


def findings_from(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [row for row in data if isinstance(row, dict)]
    if isinstance(data, dict):
        for key in ["findings", "items", "validatedFindings"]:
            if isinstance(data.get(key), list):
                return [row for row in data[key] if isinstance(row, dict)]
    return []


def target_from_state(state: dict[str, Any] | None) -> dict[str, Any]:
    state = state or {}
    view = state.get("view") or {}
    owner_repo = str(state.get("ownerRepo") or "")
    owner, repo = ("", "")
    if "/" in owner_repo:
        owner, repo = owner_repo.split("/", 1)
    return {
        "owner": owner or state.get("owner"),
        "repo": repo or state.get("repo"),
        "ownerRepo": owner_repo or None,
        "number": state.get("number"),
        "baseRef": view.get("baseRefName"),
        "headRef": view.get("headRefName"),
        "reviewedHeadSha": view.get("headRefOid"),
    }


def build_packet(findings: list[dict[str, Any]], state: dict[str, Any] | None = None) -> dict[str, Any]:
    seen: set[tuple[str, str, str]] = set()
    inline: list[dict[str, Any]] = []
    body_items: list[dict[str, Any]] = []
    blockers: list[dict[str, Any]] = []
    excluded: list[dict[str, Any]] = []
    for finding in findings:
        title = str(finding.get("title") or finding.get("summary") or finding.get("body") or "").strip()
        file = str(finding.get("file") or finding.get("path") or "")
        line = str(finding.get("line") or finding.get("startLine") or "")
        key = (file, line, title[:200])
        if key in seen:
            excluded.append({"title": title, "reason": "duplicate finding", "file": file or None, "line": int(line) if line.isdigit() else None})
            continue
        seen.add(key)
        status = str(finding.get("status") or finding.get("validation") or "validated").lower()
        evidence = finding.get("evidence") or finding.get("currentHeadEvidence") or finding.get("repro")
        item = {
            "sourceFindingId": finding.get("id"),
            "duplicateKey": "|".join(key),
            "title": title,
            "body": finding.get("body") or finding.get("details") or title,
            "status": status,
            "severity": finding.get("severity") or finding.get("priority"),
            "file": file or None,
            "line": int(line) if line.isdigit() else None,
            "evidence": evidence,
            "currentHeadEvidence": evidence,
            "publicRepro": finding.get("publicRepro") or finding.get("repro"),
            "caveats": finding.get("caveats") or [],
            "anchorRisk": finding.get("anchorRisk") or ("line-anchor" if file and line else "body-fallback"),
        }
        if status in {"rejected", "stale", "duplicate", "blocked"}:
            excluded.append({**item, "reason": f"status {status}"})
        elif finding.get("doNotPost") or finding.get("blocked"):
            blockers.append({**item, "reason": finding.get("blocked") or finding.get("doNotPost")})
        elif item["file"] and item["line"]:
            inline.append(item)
        else:
            item["anchorFallback"] = "body"
            item["bodyFallbackReason"] = finding.get("bodyFallbackReason") or "no current diff-visible file/line anchor"
            body_items.append(item)
    target = target_from_state(state)
    return {
        "schemaVersion": "pr-process.review-comment-packet.v1",
        "target": target,
        "ownerRepo": target.get("ownerRepo"),
        "number": target.get("number"),
        "reviewedHeadSha": target.get("reviewedHeadSha"),
        "sourceArtifactLineage": {
            "producer": "pr-process",
            "stateContractVersion": (state or {}).get("contractVersion"),
            "stateOutDir": (state or {}).get("outDir"),
        },
        "inlineComments": inline,
        "bodyFindings": body_items,
        "doNotPostBlockers": blockers,
        "excludedFindings": excluded,
        "body": "\n\n".join(f"- {item['title']}" for item in [*inline, *body_items] if item["title"]),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--findings-json", required=True)
    parser.add_argument("--state-json", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    data = json.loads(Path(args.findings_json).expanduser().read_text(encoding="utf-8"))
    state = json.loads(Path(args.state_json).expanduser().read_text(encoding="utf-8"))
    packet = build_packet(findings_from(data), state)
    ok, errors = validate(packet)
    if not ok:
        for error in errors:
            print(f"error: {error}")
        return 1
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(packet, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"inline: {len(packet['inlineComments'])}")
    print(f"body_findings: {len(packet['bodyFindings'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
