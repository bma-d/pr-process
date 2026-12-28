#!/usr/bin/env python3
"""Run deterministic temp-clone diff checks plus optional repo checks."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path
from typing import Any


def run(cmd: list[str], cwd: Path) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True)
    return {"cmd": cmd, "cwd": str(cwd), "returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr, "ok": proc.returncode == 0}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--out", default="")
    parser.add_argument("--check", action="append", default=[], help="Extra command string to run via shell")
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    commands = [
        run(["git", "status", "--short"], repo),
        run(["git", "diff", "--check"], repo),
        run(["git", "diff", "--cached", "--check"], repo),
    ]
    for check in args.check:
        proc = subprocess.run(check, cwd=str(repo), text=True, capture_output=True, shell=True)
        commands.append({"cmd": check, "cwd": str(repo), "returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr, "ok": proc.returncode == 0, "shell": True})
    ok = all(item["ok"] for item in commands)
    result = {"contractVersion": "pr-process.check-temp-diff.v1", "ok": ok, "changedFiles": commands[0]["stdout"].splitlines(), "commands": commands}
    out = Path(args.out).expanduser() if args.out else repo.parent / "check-temp-diff.json"
    out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"ok: {ok}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
