#!/usr/bin/env python3
"""Initialize canonical own-recheck ledger from pr-state."""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path
from typing import Any


def build_ledger(state: dict[str, Any]) -> dict[str, Any]:
    view = state.get("view") or {}
    items = []
    for row in state.get("ownRecheckLedger") or []:
        if not isinstance(row, dict):
            continue
        items.append(
            {
                **row,
                "status": row.get("status") or "pending",
                "laterCommitEvidence": row.get("laterCommitEvidence") or row.get("laterCommitShas") or [],
                "latestHeadEvidence": row.get("latestHeadEvidence") or "",
                "resolutionAction": row.get("resolutionAction") or "blocked",
                "resolutionComment": row.get("resolutionComment") or "",
            }
        )
    return {
        "schemaVersion": "pr-process.own-recheck-ledger.v1",
        "generatedAt": dt.datetime.now(dt.UTC).isoformat().replace("+00:00", "Z"),
        "pr": {
            "ownerRepo": state.get("ownerRepo"),
            "number": state.get("number"),
            "headSha": view.get("headRefOid"),
            "baseRef": view.get("baseRefName"),
            "headRef": view.get("headRefName"),
        },
        "items": items,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-json", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    state = json.loads(Path(args.state_json).expanduser().read_text(encoding="utf-8"))
    ledger = build_ledger(state)
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(ledger, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"items: {len(ledger['items'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
