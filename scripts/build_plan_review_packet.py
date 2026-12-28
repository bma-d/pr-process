#!/usr/bin/env python3
"""Build a deterministic plan-review packet for docs-only PR plan reviews."""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from pathlib import Path, PurePosixPath
from typing import Any


PROSE_EXTENSIONS = {".md", ".mdx", ".rst", ".txt", ".adoc"}
COMMAND_RE = re.compile(
    r"\b("
    r"pnpm|npm|npx|yarn|bun|go\s+test|pytest|python3?|node|deno|cargo|"
    r"git|gh|curl|psql|goose|terraform|docker|kubectl|supabase|maestro|"
    r"xcodebuild|gradle|just|bash\s+\S+|sh\s+\S+"
    r")\b"
)
MAKE_RE = re.compile(r"\bmake\s+[A-Za-z0-9_.:/-]+")
FENCE_RE = re.compile(r"^(```|~~~)\s*([A-Za-z0-9_-]*)(?:\s+.*)?$")
SHELL_FENCE_LANGS = {"bash", "sh", "zsh", "shell", "console", "terminal"}


def result(ok: bool, action: str, artifacts: dict[str, Any], warnings: list[str], errors: list[dict[str, Any]]) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "contractVersion": "pr-process.plan-review-packet.v1",
        "ok": ok,
        "action": action,
        "artifacts": artifacts,
        "warnings": warnings,
        "errors": errors,
    }
    if not ok and errors:
        payload["error"] = errors[0]
    return payload


def write_payload(payload: dict[str, Any], out: Path) -> int:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"ok: {payload['ok']}")
    if not payload["ok"] and payload.get("error"):
        print(f"error: {payload['error']['code']}: {payload['error']['message']}")
    return 0 if payload["ok"] else 2


def load_state(path: Path) -> dict[str, Any]:
    return json.loads(path.expanduser().read_text(encoding="utf-8"))


def is_safe_relative_path(path: str) -> bool:
    parts = PurePosixPath(path).parts
    return bool(parts) and not PurePosixPath(path).is_absolute() and all(part not in {"", ".."} for part in parts)


def is_prose_path(path: str) -> bool:
    return is_safe_relative_path(path) and PurePosixPath(path.lower()).suffix in PROSE_EXTENSIONS


def plan_root(path: str) -> str | None:
    if not is_safe_relative_path(path):
        return None
    parts = PurePosixPath(path).parts
    if len(parts) >= 4 and parts[0] == "docs" and parts[1] == "plans":
        return PurePosixPath(*parts[:3]).as_posix()
    if len(parts) == 1 and re.search(r"(^|[/_.-])(plans?|roadmap|rollout|migration|strategy|handoff)([/_.-]|$)", path, re.I):
        return PurePosixPath(path).as_posix()
    return None


def repo_file(repo: Path, rel: str) -> Path:
    return (repo / PurePosixPath(rel).as_posix()).resolve()


def path_is_inside_repo(path: Path, repo: Path) -> bool:
    try:
        path.relative_to(repo)
    except ValueError:
        return False
    return True


def read_text_file(path: Path, max_bytes: int) -> tuple[str, bool, int]:
    data = path.read_bytes()
    truncated = len(data) > max_bytes
    text = data[:max_bytes].decode("utf-8", "replace")
    return text, truncated, len(data)


def command_like(text: str) -> bool:
    lowered = text.strip().lower()
    if lowered.startswith("make sure"):
        return False
    return bool(COMMAND_RE.search(text) or MAKE_RE.search(text))


def extract_command_snippets(path: str, content: str) -> list[dict[str, Any]]:
    snippets: list[dict[str, Any]] = []
    in_fence = False
    fence_lang = ""
    block_lines: list[str] = []
    block_start = 0
    for idx, line in enumerate(content.splitlines(), start=1):
        fence = FENCE_RE.match(line)
        if fence:
            if in_fence:
                block_text = "\n".join(block_lines).strip()
                if fence_lang.lower() in SHELL_FENCE_LANGS or command_like(block_text):
                    snippets.append(
                        {
                            "path": path,
                            "line": block_start,
                            "kind": "fenced-command-block",
                            "language": fence_lang,
                            "text": block_text,
                        }
                    )
                in_fence = False
                fence_lang = ""
                block_lines = []
                block_start = 0
            else:
                in_fence = True
                fence_lang = fence.group(2) or ""
                block_start = idx
            continue
        if in_fence:
            block_lines.append(line)
            continue
        if command_like(line):
            snippets.append({"path": path, "line": idx, "kind": "inline-command-like-text", "text": line.strip()})
    return [item for item in snippets if item.get("text")]


def git_head(repo: Path) -> dict[str, Any]:
    proc = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(repo), text=True, capture_output=True)
    return {"cmd": ["git", "rev-parse", "HEAD"], "cwd": str(repo), "returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr, "ok": proc.returncode == 0}


def read_packet_texts(repo: Path, root: str, max_bytes: int, errors: list[dict[str, Any]]) -> list[str]:
    root_path = repo / root
    texts: list[str] = []
    if not root_path.exists():
        return texts
    for path in root_path.rglob("*"):
        if not path.is_file() or PurePosixPath(path.name.lower()).suffix not in PROSE_EXTENSIONS:
            continue
        resolved = path.resolve()
        if path.is_symlink() or not path_is_inside_repo(resolved, repo):
            errors.append({"code": "unsafe_packet_audit_file", "message": "Plan packet audit file is a symlink or resolves outside the temp clone", "details": {"path": path.relative_to(repo).as_posix(), "resolved": str(resolved)}})
            continue
        texts.append(read_text_file(resolved, max_bytes)[0])
    return texts


def audit_packet(repo: Path, roots: list[str], files: dict[str, dict[str, Any]], command_snippets: list[dict[str, Any]], errors: list[dict[str, Any]]) -> dict[str, Any]:
    audits: list[dict[str, Any]] = []
    for root in roots:
        root_path = repo / root
        if root_path.is_file():
            audits.append(
                {
                    "planRoot": root,
                    "singleFilePlan": True,
                    "requiredFiles": {},
                    "requiredFileSymlinks": {},
                    "phaseDocs": [],
                    "phaseTodoFiles": {},
                    "orphanPhaseTodoFiles": [],
                    "gateMap": {
                        "exists": False,
                        "safeToRead": True,
                        "requiredWhenGateClaimsExist": False,
                        "missingHeaders": [],
                        "commandSnippetCount": sum(1 for item in command_snippets if item["path"] == root_path.name),
                    },
                }
            )
            continue
        required = ["README.md", "TODO.md", "implementation-notes.md", "handoff-log.md"]
        required_status = {name: (root_path / name).exists() for name in required}
        required_symlinks = {name: (root_path / name).is_symlink() for name in required}
        phase_docs = sorted(p.relative_to(root_path).as_posix() for p in root_path.glob("[0-9][0-9]-*.md"))
        phase_nums = [p[:2] for p in phase_docs]
        todo_phase_docs = sorted(p.relative_to(root_path).as_posix() for p in (root_path / "TODO").glob("phase-[0-9][0-9].md")) if (root_path / "TODO").exists() else []
        todo_phase_status = {num: (root_path / "TODO" / f"phase-{num}.md").exists() for num in phase_nums}
        orphan_todo_phase_files = [path for path in todo_phase_docs if path[len("TODO/phase-") : len("TODO/phase-") + 2] not in phase_nums]
        gate_map = root_path / "gate-map.md"
        gate_text = ""
        gate_safe = True
        if gate_map.exists():
            resolved_gate = gate_map.resolve()
            gate_safe = not gate_map.is_symlink() and path_is_inside_repo(resolved_gate, repo)
            if gate_safe:
                gate_text = read_text_file(resolved_gate, 20000)[0]
            else:
                errors.append({"code": "unsafe_packet_audit_file", "message": "Plan packet audit file is a symlink or resolves outside the temp clone", "details": {"path": f"{root}/gate-map.md", "resolved": str(resolved_gate)}})
        gate_headers = ["Gate", "Owned by", "Local command", "Env/reset/cache", "CI status", "Pass/fail", "Failure diagnostic", "Blocked/risk"]
        missing_gate_headers = [header for header in gate_headers if header.lower() not in gate_text.lower()]
        root_files = {path: item for path, item in files.items() if path.startswith(root + "/")}
        packet_text = "\n".join(item.get("content", "") for item in root_files.values())
        packet_text += "\n" + "\n".join(read_packet_texts(repo, root, 20000, errors))
        has_gate_claims = bool(re.search(r"\b(gate|local command|pass/fail|verification|test)\b", packet_text, re.I))
        audits.append(
            {
                "planRoot": root,
                "requiredFiles": required_status,
                "requiredFileSymlinks": required_symlinks,
                "phaseDocs": phase_docs,
                "phaseTodoFiles": todo_phase_status,
                "orphanPhaseTodoFiles": orphan_todo_phase_files,
                "gateMap": {
                    "exists": gate_map.exists(),
                    "safeToRead": gate_safe,
                    "requiredWhenGateClaimsExist": has_gate_claims,
                    "missingHeaders": missing_gate_headers if gate_map.exists() else gate_headers,
                    "commandSnippetCount": sum(1 for item in command_snippets if item["path"].startswith(root + "/")),
                },
            }
        )
    return {"planRoots": audits}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-json", required=True, help="Step 01 pr-state.json")
    parser.add_argument("--repo", required=True, help="Temp clone repository root")
    parser.add_argument("--out", default="", help="Output JSON path")
    parser.add_argument("--max-file-bytes", type=int, default=20000)
    args = parser.parse_args()

    state_path = Path(args.state_json).expanduser().resolve()
    repo = Path(args.repo).expanduser().resolve()
    state: dict[str, Any] | None = None
    state_load_error: str | None = None
    if state_path.exists():
        try:
            state = load_state(state_path)
        except (OSError, json.JSONDecodeError) as exc:
            state_load_error = str(exc)
    default_out = Path(((state or {}).get("outDir") if state else "") or repo.parent) / "plan-review-packet.json"
    out = Path(args.out).expanduser().resolve() if args.out else default_out

    errors: list[dict[str, Any]] = []
    warnings: list[str] = []
    artifacts: dict[str, Any] = {"statePath": str(state_path), "repo": str(repo), "out": str(out)}

    if not state_path.exists():
        payload = result(False, "build-plan-review-packet", artifacts, warnings, [{"code": "missing_state_json", "message": "Step 01 state JSON does not exist", "details": {"path": str(state_path)}}])
        return write_payload(payload, out)
    if state_load_error:
        payload = result(False, "build-plan-review-packet", artifacts, warnings, [{"code": "invalid_state_json", "message": "Step 01 state JSON could not be parsed", "details": {"path": str(state_path), "error": state_load_error}}])
        return write_payload(payload, out)
    assert state is not None
    artifacts["pr"] = {"ownerRepo": state.get("ownerRepo"), "number": state.get("number"), "head": (state.get("view") or {}).get("headRefOid"), "base": (state.get("view") or {}).get("baseRefName")}
    artifacts["route"] = {"route": state.get("route"), "downstreamDispatch": state.get("downstreamDispatch"), "reason": state.get("routeReason")}
    artifacts["planScope"] = ((state.get("metrics") or {}).get("planScope") or {})
    changed_paths = [p for p in state.get("changedPaths") or [] if p]
    artifacts["changedPaths"] = changed_paths

    if not repo.exists():
        payload = result(False, "build-plan-review-packet", artifacts, warnings, [{"code": "missing_repo", "message": "Temp clone repo path does not exist", "details": {"repo": str(repo)}}])
        return write_payload(payload, out)
    head_item = git_head(repo)
    artifacts["repoHead"] = {"ok": head_item["ok"], "expectedHead": (state.get("view") or {}).get("headRefOid"), "actualHead": head_item["stdout"].strip(), "command": head_item}
    expected_head = artifacts["repoHead"]["expectedHead"]
    actual_head = artifacts["repoHead"]["actualHead"]
    if not head_item["ok"]:
        errors.append({"code": "repo_head_unavailable", "message": "Temp clone HEAD could not be read", "details": {"repo": str(repo), "stderr": head_item["stderr"]}})
    elif expected_head and actual_head != expected_head:
        errors.append({"code": "repo_head_mismatch", "message": "Temp clone HEAD does not match Step 01 PR head", "details": {"expectedHead": expected_head, "actualHead": actual_head}})
    if state.get("downstreamDispatch") != "plan-review":
        errors.append({"code": "wrong_dispatch", "message": "State is not routed to plan-review", "details": {"downstreamDispatch": state.get("downstreamDispatch")}})
    unsafe_paths = [p for p in changed_paths if not is_safe_relative_path(p)]
    if unsafe_paths:
        errors.append({"code": "unsafe_changed_paths", "message": "Plan-review only accepts safe relative changed paths", "details": {"paths": unsafe_paths}})
    non_prose = [p for p in changed_paths if not is_prose_path(p)]
    if non_prose:
        errors.append({"code": "non_prose_changed_paths", "message": "Plan-review only accepts docs prose paths", "details": {"paths": non_prose}})
    if not artifacts["planScope"].get("planReviewCandidate"):
        errors.append({"code": "not_plan_review_candidate", "message": "Step 01 planScope does not mark this PR as a plan-review candidate", "details": artifacts["planScope"]})

    diff_path_raw = state.get("diffPath") or ""
    diff_path = Path(diff_path_raw).expanduser() if diff_path_raw else None
    if diff_path and not diff_path.is_absolute():
        diff_path = (state_path.parent / diff_path).resolve()
    diff_artifact: dict[str, Any] | None = None
    if not diff_path:
        errors.append({"code": "missing_pr_diff", "message": "PR diff artifact is required", "details": {"diffPath": diff_path_raw}})
    else:
        allowed_diff_root = Path((state.get("outDir") or state_path.parent)).expanduser().resolve()
        resolved_diff = diff_path.resolve()
        if not path_is_inside_repo(resolved_diff, allowed_diff_root):
            errors.append({"code": "unsafe_diff_path", "message": "PR diff artifact must be inside the Step 01 output directory", "details": {"diffPath": str(diff_path), "allowedRoot": str(allowed_diff_root)}})
        elif not resolved_diff.exists():
            errors.append({"code": "missing_pr_diff", "message": "PR diff artifact does not exist", "details": {"diffPath": str(diff_path)}})
        else:
            try:
                diff_content, diff_truncated, diff_byte_count = read_text_file(resolved_diff, args.max_file_bytes * 4)
                diff_artifact = {"path": str(resolved_diff), "byteCount": diff_byte_count, "truncated": diff_truncated, "content": diff_content}
                artifacts["diff"] = diff_artifact
            except OSError as exc:
                errors.append({"code": "unreadable_pr_diff", "message": "PR diff artifact could not be read", "details": {"diffPath": str(resolved_diff), "error": str(exc)}})

    plan_files: list[dict[str, Any]] = []
    file_map: dict[str, dict[str, Any]] = {}
    command_snippets: list[dict[str, Any]] = []
    for rel in changed_paths:
        safe_rel = is_safe_relative_path(rel)
        candidate = repo / PurePosixPath(rel).as_posix() if safe_rel else repo
        abs_path = repo_file(repo, rel) if safe_rel else repo
        path_errors: list[str] = []
        if safe_rel and candidate.is_symlink():
            path_errors.append("symlink_changed_path")
            errors.append({"code": "symlink_changed_path", "message": "Changed plan path is a symlink", "details": {"path": rel}})
        if safe_rel and not path_is_inside_repo(abs_path, repo):
            path_errors.append("path_outside_repo")
            errors.append({"code": "path_outside_repo", "message": "Changed plan path resolves outside the temp clone", "details": {"path": rel, "resolved": str(abs_path)}})
        item: dict[str, Any] = {"path": rel, "exists": candidate.exists() if safe_rel else False, "isProse": is_prose_path(rel), "pathErrors": path_errors}
        if safe_rel and not path_errors and candidate.exists() and abs_path.is_file() and is_prose_path(rel):
            content, truncated, byte_count = read_text_file(abs_path, args.max_file_bytes)
            item.update({"byteCount": byte_count, "truncated": truncated, "content": content})
            command_snippets.extend(extract_command_snippets(rel, content))
        else:
            item.update({"byteCount": None, "truncated": False, "content": ""})
            if safe_rel and not candidate.exists():
                warnings.append(f"changed path missing in repo: {rel}")
        plan_files.append(item)
        file_map[rel] = item

    roots = sorted({root for path in changed_paths if (root := plan_root(path))})
    artifacts["planFiles"] = plan_files
    artifacts["commandSnippets"] = command_snippets
    artifacts["packetAudit"] = audit_packet(repo, roots, file_map, command_snippets, errors) if roots else {"planRoots": []}
    artifacts["validatePlanInput"] = {
        "mode": "validate",
        "source": "GitHub PR plan diff plus temp-clone file contents",
        "ownerRepo": state.get("ownerRepo"),
        "number": state.get("number"),
        "base": (state.get("view") or {}).get("baseRefName"),
        "headSha": (state.get("view") or {}).get("headRefOid"),
        "changedPlanPaths": changed_paths,
        "planRoots": roots,
        "diffPath": str(diff_path) if diff_path else "",
        "diffExcerpt": (diff_artifact or {}).get("content", ""),
        "diffTruncated": (diff_artifact or {}).get("truncated"),
    }
    ok = not errors
    payload = result(ok, "build-plan-review-packet", artifacts, warnings, errors)
    return write_payload(payload, out)


if __name__ == "__main__":
    raise SystemExit(main())
