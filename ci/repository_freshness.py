#!/usr/bin/env python3
"""Check that a pull request and its target branch include the current mainline.

Read-only: fetches remote refs and compares ancestry. It never rebases, merges,
pushes, deletes branches, changes repository settings, or touches production.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path
from typing import Any


def _git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        check=check,
        capture_output=True,
        text=True,
        timeout=90,
    )


def _count(root: Path, revision_range: str) -> int:
    result = _git(root, "rev-list", "--count", revision_range)
    return int(result.stdout.strip())


def _is_ancestor(root: Path, ancestor: str, descendant: str) -> bool:
    result = _git(root, "merge-base", "--is-ancestor", ancestor, descendant, check=False)
    if result.returncode not in (0, 1):
        raise RuntimeError(result.stderr.strip() or "git merge-base failed")
    return result.returncode == 0


def evaluate(root: Path, event: dict[str, Any], main_ref: str = "main") -> dict[str, Any]:
    """Fetch exact remote refs and evaluate base/head freshness for one PR event."""
    root = root.resolve()
    pr = event.get("pull_request") or {}
    base = pr.get("base") or {}
    head = pr.get("head") or {}
    base_ref = base.get("ref")
    head_ref = head.get("ref")
    base_repo = (base.get("repo") or {}).get("full_name")
    head_repo = (head.get("repo") or {}).get("full_name")
    number = pr.get("number") or event.get("number")

    result: dict[str, Any] = {
        "rule_id": "REPOSITORY_FRESHNESS_AND_STALE_BASE_001",
        "status": "fail",
        "scope": "pull_request_branch_freshness_only",
        "read_only": True,
        "pr_number": number,
        "main_ref": main_ref,
        "base_ref": base_ref,
        "head_ref": head_ref,
        "base_sha_from_event": base.get("sha"),
        "head_sha_from_event": head.get("sha"),
        "main_sha": None,
        "base_sha": None,
        "head_sha": None,
        "base_behind_main": None,
        "head_behind_base": None,
        "head_ahead_base": None,
        "reasons": [],
    }

    if not base_ref or not head_ref or not number:
        result["reasons"].append("pull_request_event_missing_ref_or_number")
        return result
    for ref in (main_ref, base_ref, head_ref):
        checked = _git(root, "check-ref-format", f"refs/heads/{ref}", check=False)
        if checked.returncode != 0:
            result["reasons"].append("invalid_branch_ref")
            return result

    try:
        head_refspec = (
            f"+refs/pull/{number}/head:refs/remotes/freshness/head"
            if head_repo and base_repo and head_repo != base_repo
            else f"+refs/heads/{head_ref}:refs/remotes/freshness/head"
        )
        result["head_source_ref"] = (
            f"refs/pull/{number}/head"
            if head_repo and base_repo and head_repo != base_repo
            else f"refs/heads/{head_ref}"
        )
        _git(
            root,
            "fetch",
            "--no-tags",
            "origin",
            f"+refs/heads/{main_ref}:refs/remotes/freshness/main",
            f"+refs/heads/{base_ref}:refs/remotes/freshness/base",
            head_refspec,
        )
        main_sha = _git(root, "rev-parse", "refs/remotes/freshness/main").stdout.strip()
        base_sha = _git(root, "rev-parse", "refs/remotes/freshness/base").stdout.strip()
        head_sha = _git(root, "rev-parse", "refs/remotes/freshness/head").stdout.strip()
        result.update({"main_sha": main_sha, "base_sha": base_sha, "head_sha": head_sha})

        # A PR can advance while a workflow is queued. Never report a newer ref
        # as proof that the older event checkout was verified.
        event_base_sha = base.get("sha")
        event_head_sha = head.get("sha")
        # GitHub PR webhook payloads can retain the base SHA from the PR's
        # previous synchronization point even after the target branch advances.
        # Record that mismatch for diagnostics, but judge freshness from the
        # current remote base/head ancestry below; otherwise a refreshed PR can
        # be falsely rejected solely because its event base SHA is historical.
        result["event_base_sha_stale"] = bool(event_base_sha and event_base_sha != base_sha)
        if event_head_sha and event_head_sha != head_sha:
            result["reasons"].append("pull_request_head_advanced_since_workflow_event")

        if base_ref == main_ref:
            base_behind_main = 0
            base_is_current = True
        else:
            base_is_current = _is_ancestor(root, main_sha, base_sha)
            base_behind_main = 0 if base_is_current else _count(root, f"{base_sha}..{main_sha}")

        head_is_based_on_target = _is_ancestor(root, base_sha, head_sha)
        head_behind_base = 0 if head_is_based_on_target else _count(root, f"{head_sha}..{base_sha}")
        head_ahead_base = _count(root, f"{base_sha}..{head_sha}")

        result.update(
            {
                "base_behind_main": base_behind_main,
                "head_behind_base": head_behind_base,
                "head_ahead_base": head_ahead_base,
            }
        )

        if not base_is_current:
            result["reasons"].append("target_base_branch_is_behind_or_diverged_from_main")
        if not head_is_based_on_target:
            result["reasons"].append("pull_request_head_is_behind_or_diverged_from_target_base")
        if not result["reasons"]:
            result["status"] = "pass"
        return result
    except (OSError, subprocess.SubprocessError, ValueError, RuntimeError) as exc:
        # Fail visibly rather than silently treating missing remote evidence as fresh.
        result["reasons"].append(f"freshness_evidence_unavailable:{type(exc).__name__}")
        return result


def audit_open_prs(root: Path, pull_requests: list[dict[str, Any]], main_ref: str = "main") -> dict[str, Any]:
    """Read-only inventory audit used after a mainline push; findings never block main."""
    results = [
        evaluate(root, {"number": item.get("number"), "pull_request": item}, main_ref)
        for item in pull_requests
    ]
    stale = [item for item in results if item.get("status") != "pass"]
    return {
        "rule_id": "REPOSITORY_FRESHNESS_AND_STALE_BASE_001",
        "status": "audit_complete_with_stale_prs" if stale else "audit_complete",
        "scope": "mainline_push_open_pr_inventory",
        "read_only": True,
        "main_ref": main_ref,
        "checked_count": len(results),
        "stale_pr_count": len(stale),
        "stale_prs": [
            {
                "pr_number": item.get("pr_number"),
                "base_ref": item.get("base_ref"),
                "head_ref": item.get("head_ref"),
                "base_behind_main": item.get("base_behind_main"),
                "head_behind_base": item.get("head_behind_base"),
                "reasons": item.get("reasons", []),
            }
            for item in stale
        ],
        "results": results,
    }


def _write_summary(result: dict[str, Any]) -> None:
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return
    with open(summary_path, "a", encoding="utf-8") as summary:
        summary.write("## Repository branch freshness\n\n")
        summary.write(f"- Rule: `{result['rule_id']}`\n")
        summary.write(f"- Status: **{result['status']}**\n")
        if result.get("scope") == "mainline_push_open_pr_inventory":
            summary.write(f"- Open PRs checked: {result.get('checked_count', 0)}\n")
            summary.write(f"- Stale/unknown PRs: {result.get('stale_pr_count', 0)}\n")
            for item in result.get("stale_prs", []):
                summary.write(
                    f"- PR #{item.get('pr_number')}: base={item.get('base_ref')}, "
                    f"head={item.get('head_ref')}, base behind main={item.get('base_behind_main')}, "
                    f"head behind base={item.get('head_behind_base')}, reasons={item.get('reasons')}\n"
                )
        else:
            summary.write(f"- Main: `{result.get('main_sha', 'UNKNOWN')}`\n")
            summary.write(f"- Base: `{result.get('base_ref', 'UNKNOWN')}` / `{result.get('base_sha', 'UNKNOWN')}`\n")
            summary.write(f"- Head: `{result.get('head_ref', 'UNKNOWN')}` / `{result.get('head_sha', 'UNKNOWN')}`\n")
            summary.write(f"- Base behind main: `{result.get('base_behind_main', 'UNKNOWN')}`; head behind target: `{result.get('head_behind_base', 'UNKNOWN')}`\n")
            for reason in result.get("reasons", []):
                summary.write(f"- Finding: `{reason}`\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--event-path", type=Path, default=Path(os.environ.get("GITHUB_EVENT_PATH", "")))
    parser.add_argument("--open-prs-jsonl", type=Path, help="JSONL of open GitHub PR objects for a mainline-push audit")
    parser.add_argument("--main-ref", default="main")
    args = parser.parse_args()

    if args.open_prs_jsonl:
        if not args.open_prs_jsonl.is_file():
            result = {
                "rule_id": "REPOSITORY_FRESHNESS_AND_STALE_BASE_001",
                "status": "fail",
                "scope": "mainline_push_open_pr_inventory",
                "reasons": ["open_pr_inventory_file_missing"],
            }
            print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
            _write_summary(result)
            return 1
        pull_requests = [
            json.loads(line)
            for line in args.open_prs_jsonl.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        result = audit_open_prs(args.root, pull_requests, args.main_ref)
        print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
        _write_summary(result)
        # Mainline remains live: this inventory is diagnostic and never blocks the main push.
        return 0

    if not str(args.event_path) or not args.event_path.is_file():
        result = {
            "rule_id": "REPOSITORY_FRESHNESS_AND_STALE_BASE_001",
            "status": "fail",
            "scope": "pull_request_branch_freshness_only",
            "reasons": ["github_event_payload_missing"],
        }
    else:
        event = json.loads(args.event_path.read_text(encoding="utf-8"))
        result = evaluate(args.root, event, args.main_ref)
    print(json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True))
    _write_summary(result)
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
