#!/usr/bin/env python3
"""Manage local rebase/conflict-resolution artifacts for pr-process."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any


CONTRACT_VERSION = "pr-process.rebase-resolve-conflict.v1"
MARKER_RE = re.compile(r"^(<<<<<<<|=======|>>>>>>>)", re.MULTILINE)
PRESERVED_ARTIFACT_KEYS = (
    "verification",
    "commit",
    "changeBudget",
    "secondReviewerOverlay",
    "secondReviewer",
    "iterativeReviewResult",
)
SECOND_REVIEWER_PHASE_KEYS = ("preEditEvidence", "currentGateEvidence", "postEditEvidence")


def run(cmd: list[str], cwd: Path, env: dict[str, str] | None = None) -> dict[str, Any]:
    proc = subprocess.run(cmd, cwd=str(cwd), text=True, capture_output=True, env=env)
    return {
        "cmd": cmd,
        "cwd": str(cwd),
        "returncode": proc.returncode,
        "stdout": proc.stdout,
        "stderr": proc.stderr,
        "ok": proc.returncode == 0,
    }


def load_json(path: str) -> dict[str, Any]:
    return json.loads(Path(path).expanduser().read_text(encoding="utf-8"))


def previous_artifacts(path: str) -> dict[str, Any]:
    if not path:
        return {}
    try:
        previous = load_json(path)
    except (OSError, json.JSONDecodeError):
        return {}
    artifacts = previous.get("artifacts")
    return artifacts if isinstance(artifacts, dict) else {}


def planned_base_sha(path: str) -> str:
    artifacts = previous_artifacts(path)
    value = artifacts.get("plannedBaseSha") or artifacts.get("fetchedBaseSha")
    return value if isinstance(value, str) else ""


def optional_json(path: str) -> dict[str, Any] | None:
    return load_json(path) if path else None


def merge_second_reviewer_evidence(prior: Any, current: Any) -> dict[str, Any] | None:
    prior_data = prior if isinstance(prior, dict) else {}
    current_data = current if isinstance(current, dict) else {}
    if not prior_data and not current_data:
        return None
    merged = {**prior_data, **current_data}
    for key in SECOND_REVIEWER_PHASE_KEYS:
        old_phase = prior_data.get(key)
        new_phase = current_data.get(key)
        if isinstance(old_phase, dict) or isinstance(new_phase, dict):
            merged[key] = {
                **(old_phase if isinstance(old_phase, dict) else {}),
                **(new_phase if isinstance(new_phase, dict) else {}),
            }
    return merged


def second_reviewer_baselines(second_reviewer: Any) -> dict[str, Any]:
    if not isinstance(second_reviewer, dict):
        return {}
    phases: dict[str, Any] = {}
    for artifact_key, output_key in (
        ("preEditEvidence", "preEdit"),
        ("currentGateEvidence", "currentGate"),
        ("postEditEvidence", "postEdit"),
    ):
        evidence = second_reviewer.get(artifact_key)
        if not isinstance(evidence, dict):
            continue
        baseline = evidence.get("baseline") or evidence.get("baseline_id")
        if baseline:
            phases[output_key] = {"baseline": baseline}
    return phases


def string_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def rev_parse(repo: Path, ref: str, commands: list[dict[str, Any]]) -> str:
    item = run(["git", "rev-parse", ref], repo)
    commands.append(item)
    return item["stdout"].strip() if item["ok"] else ""


def lines(item: dict[str, Any]) -> list[str]:
    return [line for line in str(item.get("stdout") or "").splitlines() if line.strip()]


def git_lines(repo: Path, args: list[str], commands: list[dict[str, Any]]) -> list[str]:
    item = run(["git", *args], repo)
    commands.append(item)
    return lines(item) if item["ok"] else []


def conflict_files(repo: Path, commands: list[dict[str, Any]]) -> list[str]:
    return git_lines(repo, ["diff", "--name-only", "--diff-filter=U"], commands)


def status_paths(repo: Path, commands: list[dict[str, Any]]) -> list[str]:
    return git_lines(repo, ["status", "--short"], commands)


def changed_files(repo: Path, base_ref: str, commands: list[dict[str, Any]]) -> list[str]:
    files = git_lines(repo, ["diff", "--name-only", f"origin/{base_ref}...HEAD"], commands)
    if files:
        return files
    return git_lines(repo, ["diff", "--name-only"], commands)


def rebase_in_progress(repo: Path) -> bool:
    git_dir = repo / ".git"
    return (git_dir / "rebase-merge").exists() or (git_dir / "rebase-apply").exists()


def marker_files(repo: Path, paths: list[str]) -> list[str]:
    marked: list[str] = []
    for rel in paths:
        path = repo / rel
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if MARKER_RE.search(text):
            marked.append(rel)
    return marked


def state_fields(state: dict[str, Any]) -> dict[str, Any]:
    view = state.get("view") or {}
    metrics = state.get("metrics") or {}
    return {
        "ownerRepo": state.get("ownerRepo"),
        "number": state.get("number"),
        "prBody": state.get("prBody") or view.get("body") or "",
        "baseRef": view.get("baseRefName"),
        "headRef": view.get("headRefName"),
        "originalPrHeadSha": view.get("headRefOid"),
        "mergeable": metrics.get("mergeable", view.get("mergeable")),
        "mergeStateStatus": metrics.get("mergeStateStatus", view.get("mergeStateStatus")),
        "changedPaths": state.get("changedPaths") or [],
        "prBodyEvidence": state.get("prBodyEvidence") or {},
        "route": state.get("route"),
        "downstreamDispatch": state.get("downstreamDispatch"),
    }


def validate_state(state_info: dict[str, Any]) -> list[dict[str, Any]]:
    errors: list[dict[str, Any]] = []
    if state_info.get("downstreamDispatch") != "rebase-resolve-conflict":
        errors.append({"code": "wrong_dispatch", "message": "state is not routed to rebase-resolve-conflict"})
    if not state_info.get("baseRef"):
        errors.append({"code": "missing_base_ref", "message": "PR base ref is missing from state"})
    mergeable = str(state_info.get("mergeable") or "").upper()
    merge_state = str(state_info.get("mergeStateStatus") or "").upper()
    if mergeable != "CONFLICTING" and merge_state != "DIRTY":
        errors.append({"code": "missing_conflict_evidence", "message": "state does not show source-truth merge conflict"})
    return errors


def pr_body_claims_docs_only(body: str) -> tuple[bool, list[str]]:
    normalized = " ".join(body.lower().split())
    signals: list[str] = []
    if "docs-only" in normalized or "docs only" in normalized:
        signals.append("docs-only")
    if re.search(r"\b(?:diff|pr|pull request|changes?) (?:is|are) docs[- ]only\b", normalized):
        signals.append("diff-is-docs-only")
    if re.search(r"\bno (?:code|runtime|behaviou?r|functional) changes?\b", normalized):
        signals.append("no-code-changes")
    claimed = "docs-only" in signals and len(signals) > 1
    return claimed, signals


def docs_only_path(path: str) -> bool:
    return path.startswith("docs/") or path in {"AGENTS.md", "CLAUDE.md", "README.md"} or (
        path.endswith(".md") and "/" not in path
    )


def source_truth_diff_class(state_info: dict[str, Any], changed: list[str]) -> dict[str, Any]:
    claimed, signals = pr_body_claims_docs_only(str(state_info.get("prBody") or ""))
    non_doc_changed = [path for path in changed if not docs_only_path(path)]
    return {
        "docsOnlyClaimed": claimed,
        "signals": signals,
        "nonDocChangedFiles": non_doc_changed,
        "mismatch": claimed and bool(non_doc_changed),
    }


def iterative_review_packet(
    state_info: dict[str, Any],
    artifact_path: str,
    repo: Path,
    changed: list[str],
    conflicts: list[str],
    resolved_conflicts: list[str],
    source_truth: dict[str, Any],
    fetched_base: str,
    local_head: str,
) -> dict[str, Any]:
    return {
        "target": "local rebased/conflict-resolved head versus PR base",
        "repo": str(repo),
        "artifact": artifact_path,
        "ownerRepo": state_info.get("ownerRepo"),
        "number": state_info.get("number"),
        "baseRef": state_info.get("baseRef"),
        "headRef": state_info.get("headRef"),
        "originalPrHeadSha": state_info.get("originalPrHeadSha"),
        "repositoryIdentity": {
            "repoPath": str(repo),
            "baselineKind": "local-rebased-head-versus-pr-base",
            "baseRef": state_info.get("baseRef"),
            "baseSha": fetched_base,
            "headRef": state_info.get("headRef"),
            "headSha": local_head,
            "diffSpec": f"origin/{state_info.get('baseRef')}...{local_head}",
            "verificationCwd": str(repo),
        },
        "acceptance": [
            "original PR branch behavior remains intact",
            "already-merged base behavior is not regressed by conflict resolution",
            "PR-body docs-only source truth must not retain runtime/code paths in changedFiles without an explicit iterative-review scope decision",
        ],
        "domains": [
            "conflict-resolution correctness",
            "branch-intent preservation",
            "base-behavior regression risk",
            "verification adequacy for touched surfaces",
        ],
        "packetInputs": {
            "conflictFiles": conflicts,
            "resolvedConflictFiles": resolved_conflicts,
            "changedFiles": changed,
            "prBodyEvidence": state_info.get("prBodyEvidence"),
            "sourceTruthDiffClass": source_truth,
        },
    }


def optional_bool(value: Any) -> bool | None:
    return value if isinstance(value, bool) else None


def artifact_summary(artifacts: dict[str, Any]) -> dict[str, Any]:
    verification = artifacts.get("verification")
    commit = artifacts.get("commit")
    verification_ok = optional_bool(verification.get("ok")) if isinstance(verification, dict) else None
    commit_data = commit if isinstance(commit, dict) else {}
    return {
        "phase": artifacts.get("phase"),
        "route": "rebase-resolve-conflict",
        "finalHead": artifacts.get("localHeadAfterOperation"),
        "verificationOk": verification_ok,
        "committed": optional_bool(commit_data.get("committed")),
        "commit": commit_data.get("commit"),
        "commitFull": commit_data.get("commitFull"),
        "githubStateChanged": artifacts.get("githubStateChanged"),
    }


def build(args: argparse.Namespace) -> tuple[dict[str, Any], int]:
    repo = Path(args.repo).resolve()
    state = load_json(args.state_json)
    state_info = state_fields(state)
    commands: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []
    errors = validate_state(state_info)
    before_head = rev_parse(repo, "HEAD", commands)
    base_ref = str(state_info.get("baseRef") or "")
    if errors:
        return result(args, repo, state_info, before_head, "", [], [], [], [], commands, warnings, errors), 1

    commands.append(run(["git", "fetch", "origin", base_ref], repo))
    fetched_base = rev_parse(repo, f"origin/{base_ref}", commands)
    if not fetched_base:
        errors.append({"code": "fetch_base_failed", "message": "could not fetch or resolve base ref", "details": {"baseRef": base_ref}})
        return result(args, repo, state_info, before_head, "", [], [], [], [], commands, warnings, errors), 1

    planned_base = planned_base_sha(args.previous_artifact)
    if args.phase == "execute":
        if not args.execute:
            errors.append({"code": "execute_flag_required", "message": "phase execute requires --execute"})
            return result(args, repo, state_info, before_head, fetched_base, [], [], [], [], commands, warnings, errors), 1
        if not planned_base:
            errors.append(
                {
                    "code": "missing_planned_base_artifact",
                    "message": "phase execute requires a previous plan artifact with artifacts.fetchedBaseSha",
                    "details": {"previousArtifact": args.previous_artifact or None, "baseRef": base_ref, "fetchedBaseSha": fetched_base},
                }
            )
            return result(args, repo, state_info, before_head, fetched_base, [], [], [], [], commands, warnings, errors), 1
        if planned_base != fetched_base:
            errors.append(
                {
                    "code": "stale_planned_base",
                    "message": "execute-time base differs from the planned base artifact; rerun source-truth Step 01 before rebasing",
                    "details": {
                        "baseRef": base_ref,
                        "plannedBaseSha": planned_base,
                        "fetchedBaseSha": fetched_base,
                        "previousArtifact": args.previous_artifact,
                    },
                }
            )
            return result(args, repo, state_info, before_head, fetched_base, [], [], [], [], commands, warnings, errors), 1

    dirty_start = status_paths(repo, commands)
    if args.phase == "execute":
        if dirty_start and not args.allow_dirty_start:
            errors.append({"code": "dirty_start", "message": "repo has local changes before rebase", "details": {"status": dirty_start}})
            return result(args, repo, state_info, before_head, fetched_base, [], [], [], dirty_start, commands, warnings, errors), 1
        commands.append(run(["git", "rebase", f"origin/{base_ref}"], repo))

    previous_conflicts: list[str] = []
    previous_resolved_conflicts: list[str] = []
    if args.previous_artifact:
        previous = load_json(args.previous_artifact)
        previous_artifacts = previous.get("artifacts") or {}
        previous_conflicts = string_list(previous_artifacts.get("conflictFiles") or previous.get("conflictFiles"))
        previous_resolved_conflicts = string_list(
            previous_artifacts.get("resolvedConflictFiles") or previous.get("resolvedConflictFiles")
        )

    if args.phase == "continue" and args.execute:
        pre_stage_paths = sorted(set(previous_conflicts + changed_files(repo, base_ref, commands)))
        markers = marker_files(repo, pre_stage_paths)
        if markers:
            errors.append({"code": "conflict_markers", "message": "conflict markers remain in files", "details": {"files": markers}})
        if not errors:
            for rel in previous_conflicts:
                if (repo / rel).exists():
                    commands.append(run(["git", "add", rel], repo))

    current_conflicts = conflict_files(repo, commands)
    marker_scan_paths = sorted(set(previous_conflicts + current_conflicts + changed_files(repo, base_ref, commands)))
    markers = marker_files(repo, marker_scan_paths)
    if args.phase == "continue":
        if not args.execute:
            errors.append({"code": "execute_flag_required", "message": "phase continue requires --execute"})
        if current_conflicts:
            errors.append({"code": "unmerged_conflicts", "message": "unmerged conflict files remain", "details": {"conflictFiles": current_conflicts}})
        if markers:
            errors.append({"code": "conflict_markers", "message": "conflict markers remain in files", "details": {"files": markers}})
        if not errors:
            if rebase_in_progress(repo):
                env = dict(os.environ)
                env["GIT_EDITOR"] = "true"
                commands.append(run(["git", "rebase", "--continue"], repo, env=env))
            else:
                warnings.append({"code": "no_rebase_in_progress", "message": "no rebase metadata found; recorded current local head"})

    final_conflicts = conflict_files(repo, commands)
    changed = changed_files(repo, base_ref, commands)
    status = status_paths(repo, commands)
    resolved_conflicts = sorted(set(previous_resolved_conflicts) | (set(previous_conflicts) - set(final_conflicts)))
    unresolved_markers = marker_files(repo, sorted(set(previous_conflicts + final_conflicts + changed)))
    source_truth = source_truth_diff_class(state_info, changed)
    if final_conflicts and not any(error["code"] == "unmerged_conflicts" for error in errors):
        errors.append({"code": "rebase_conflicts", "message": "local rebase stopped with conflicts", "details": {"conflictFiles": final_conflicts}})
    if unresolved_markers and not any(error["code"] == "conflict_markers" for error in errors):
        errors.append({"code": "conflict_markers", "message": "conflict markers remain in files", "details": {"files": unresolved_markers}})
    if (
        args.phase in {"execute", "continue"}
        and not final_conflicts
        and source_truth.get("mismatch")
        and not any(error["code"] == "docs_only_source_truth_mismatch" for error in errors)
    ):
        errors.append(
            {
                "code": "docs_only_source_truth_mismatch",
                "message": "PR body says the reviewed diff is docs-only, but the local rebased head still changes non-doc paths",
                "details": source_truth,
            }
        )
    if args.phase == "execute" and commands and commands[-5:]:
        rebase_cmds = [item for item in commands if item.get("cmd") == ["git", "rebase", f"origin/{base_ref}"]]
        if rebase_cmds and not rebase_cmds[-1]["ok"] and not final_conflicts:
            errors.append({"code": "rebase_failed", "message": "git rebase failed without reported unmerged files"})
    if args.phase == "continue":
        continue_cmds = [item for item in commands if item.get("cmd") == ["git", "rebase", "--continue"]]
        failed_adds = [item for item in commands if item.get("cmd", [])[:2] == ["git", "add"] and not item.get("ok")]
        if failed_adds and not any(error["code"] == "stage_resolved_files_failed" for error in errors):
            errors.append({"code": "stage_resolved_files_failed", "message": "failed to stage resolved conflict files"})
        if continue_cmds and not continue_cmds[-1]["ok"] and not any(error["code"] == "rebase_continue_failed" for error in errors):
            errors.append({"code": "rebase_continue_failed", "message": "git rebase --continue failed"})

    return result(
        args,
        repo,
        state_info,
        before_head,
        fetched_base,
        final_conflicts,
        resolved_conflicts,
        changed,
        status,
        commands,
        warnings,
        errors,
    ), 0 if not errors else 1


def result(
    args: argparse.Namespace,
    repo: Path,
    state_info: dict[str, Any],
    before_head: str,
    fetched_base: str,
    unresolved_conflicts: list[str],
    resolved_conflicts: list[str],
    changed: list[str],
    status: list[str],
    commands: list[dict[str, Any]],
    warnings: list[dict[str, Any]],
    errors: list[dict[str, Any]],
) -> dict[str, Any]:
    local_head = rev_parse(repo, "HEAD", commands)
    out_path = str(Path(args.out).expanduser()) if args.out else ""
    prior_artifacts = previous_artifacts(args.previous_artifact)
    prior_second_reviewer = prior_artifacts.get("secondReviewerOverlay") or prior_artifacts.get("secondReviewer")
    second_reviewer = merge_second_reviewer_evidence(prior_second_reviewer, optional_json(args.second_reviewer_json))
    observed_conflicts = sorted(set(unresolved_conflicts) | set(resolved_conflicts))
    artifacts = {
        "repo": str(repo),
        "phase": args.phase,
        "executed": bool(args.execute),
        "githubStateChanged": False,
        "ownerRepo": state_info.get("ownerRepo"),
        "number": state_info.get("number"),
        "baseRef": state_info.get("baseRef"),
        "headRef": state_info.get("headRef"),
        "originalPrHeadSha": state_info.get("originalPrHeadSha"),
        "beforeHead": before_head,
        "plannedBaseSha": prior_artifacts.get("plannedBaseSha") or prior_artifacts.get("fetchedBaseSha"),
        "fetchedBaseSha": fetched_base,
        "localHeadAfterOperation": local_head,
        "conflictFiles": observed_conflicts,
        "unresolvedConflictFiles": unresolved_conflicts,
        "resolvedConflictFiles": resolved_conflicts,
        "changedFiles": changed,
        "status": status,
        "sourceTruthDiffClass": source_truth_diff_class(state_info, changed),
        "verifiedAgainst": "local-rebased-head" if args.phase in {"execute", "continue"} and not unresolved_conflicts else "plan-only",
        "verification": optional_json(args.verification_json),
        "commit": optional_json(args.commit_json),
        "changeBudget": optional_json(args.change_budget_json),
        "secondReviewerOverlay": second_reviewer,
        "secondReviewer": second_reviewer,
        "secondReviewerBaselines": second_reviewer_baselines(second_reviewer),
        "iterativeReviewResult": optional_json(args.iterative_review_result_json),
    }
    for key in PRESERVED_ARTIFACT_KEYS:
        if artifacts.get(key) is None and key in prior_artifacts:
            artifacts[key] = prior_artifacts[key]
    artifacts["iterativeReviewPacket"] = iterative_review_packet(
        state_info,
        out_path,
        repo,
        changed,
        observed_conflicts,
        resolved_conflicts,
        artifacts["sourceTruthDiffClass"],
        fetched_base,
        local_head,
    )
    summary = artifact_summary(artifacts)
    return {
        "contractVersion": CONTRACT_VERSION,
        "ok": not errors,
        "action": f"rebase-resolve-conflict:{args.phase}",
        **summary,
        "artifacts": artifacts,
        "warnings": warnings,
        "errors": errors,
        "commands": commands,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state-json", required=True)
    parser.add_argument("--repo", required=True)
    parser.add_argument("--phase", choices=["plan", "execute", "continue"], default="plan")
    parser.add_argument("--execute", action="store_true", help="Allow local temp-clone mutation for execute/continue phases")
    parser.add_argument("--allow-dirty-start", action="store_true")
    parser.add_argument("--previous-artifact", default="")
    parser.add_argument("--verification-json", default="")
    parser.add_argument("--commit-json", default="")
    parser.add_argument("--change-budget-json", default="")
    parser.add_argument("--second-reviewer-json", default="")
    parser.add_argument("--iterative-review-result-json", default="")
    parser.add_argument("--out", default="")
    args = parser.parse_args()

    result_obj, code = build(args)
    out = Path(args.out).expanduser() if args.out else Path(args.state_json).expanduser().parent / "rebase-resolve-conflict.json"
    result_obj["artifacts"]["artifactPath"] = str(out)
    result_obj["artifacts"]["iterativeReviewPacket"]["artifact"] = str(out)
    out.write_text(json.dumps(result_obj, indent=2), encoding="utf-8")
    print(f"artifact: {out}")
    print(f"ok: {result_obj['ok']}")
    print(f"phase: {args.phase}")
    if result_obj["errors"]:
        print("errors: " + ",".join(error["code"] for error in result_obj["errors"]))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
