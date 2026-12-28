#!/usr/bin/env python3
"""Merge clean-context comment verification results into a comment ledger."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


FINAL_STATUSES = {"verified", "stale", "rejected", "blocked"}


def load_json_object(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"{path}: invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected JSON object")
    return data


def load_results(path: Path) -> list[dict[str, Any]]:
    data = load_json_object(path)
    results = data.get("results")
    if not isinstance(results, list):
        raise ValueError(f"{path}: results must be a list")
    output: list[dict[str, Any]] = []
    for idx, row in enumerate(results):
        if not isinstance(row, dict):
            raise ValueError(f"{path}: results[{idx}] must be an object")
        key = str(row.get("key") or "").strip()
        status = str(row.get("status") or "").strip()
        evidence = str(row.get("evidence") or "").strip()
        if not key:
            raise ValueError(f"{path}: results[{idx}].key missing")
        if status not in FINAL_STATUSES:
            raise ValueError(f"{path}: results[{idx}].status must be one of {sorted(FINAL_STATUSES)}")
        if not evidence:
            raise ValueError(f"{path}: results[{idx}].evidence missing")
        output.append(row)
    return output


def merge_results(ledger: dict[str, Any], result_sets: list[list[dict[str, Any]]]) -> dict[str, Any]:
    items = ledger.get("items")
    if not isinstance(items, list):
        raise ValueError("ledger.items missing")

    results_by_key: dict[str, dict[str, Any]] = {}
    duplicates: list[str] = []
    for result_set in result_sets:
        for row in result_set:
            key = str(row.get("key") or "").strip()
            if key in results_by_key:
                duplicates.append(key)
            results_by_key[key] = row
    if duplicates:
        raise ValueError(f"duplicate verification result keys: {', '.join(sorted(set(duplicates)))}")

    ledger_keys = [str(item.get("key") or "").strip() for item in items if isinstance(item, dict)]
    missing = [key for key in ledger_keys if key not in results_by_key]
    extra = [key for key in results_by_key if key not in set(ledger_keys)]
    if missing:
        raise ValueError(f"missing verification results for ledger keys: {', '.join(missing)}")
    if extra:
        raise ValueError(f"verification results do not match ledger keys: {', '.join(sorted(extra))}")

    for item in items:
        if not isinstance(item, dict):
            continue
        result = results_by_key[str(item.get("key") or "").strip()]
        status = str(result["status"]).strip()
        item["verification"] = status
        item["status"] = status
        item["evidence"] = str(result.get("evidence") or "").strip()
        item["resolution"] = "" if status == "verified" else status
        fix_hint = str(result.get("fix_hint") or result.get("fixHint") or "").strip()
        if fix_hint:
            item["fixHint"] = fix_hint
        else:
            item.pop("fixHint", None)
    return ledger


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--ledger-json", required=True)
    parser.add_argument("--result-json", action="append", required=True, help="JSON file with a top-level results list")
    parser.add_argument("--out", default="", help="Output ledger path. Defaults to updating --ledger-json in place.")
    args = parser.parse_args()

    ledger_path = Path(args.ledger_json).expanduser()
    ledger = load_json_object(ledger_path)
    result_sets = [load_results(Path(path).expanduser()) for path in args.result_json]
    merged = merge_results(ledger, result_sets)

    out = Path(args.out).expanduser() if args.out else ledger_path
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(merged, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"items: {len(merged.get('items') or [])}")
    print("ok: True")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ValueError as exc:
        print(f"error: {exc}")
        raise SystemExit(1)
