#!/usr/bin/env python3
"""Read-only audit: branch parity with main (never rebases, merges or deletes).

检查本地 main 与 origin/main 是否一致、工作区是否干净、每个远程分支相对 main 的
ahead/behind 计数，把"超前/落后"显式暴露出来。

只读：不 rebase、不 merge、不 force-push、不删分支；报告 status 供人工/CI 参考。
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]


def _git(args: list[str], cwd: Path = REPO_ROOT) -> tuple[int, str, str]:
    proc = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True, timeout=120)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def parse_ahead_behind(text: str) -> tuple[int, int]:
    """Parse `git rev-list --left-right --count a...b` output -> (ahead, behind)."""
    parts = text.replace("\t", " ").split()
    if len(parts) != 2:
        return 0, 0
    try:
        return int(parts[0]), int(parts[1])
    except ValueError:
        return 0, 0


LEGACY_PREFIXES = ("origin/gpt/", "origin/runtime-data")


def is_legacy(name: str) -> bool:
    """历史遗留分支（旧 draft PR / runtime-data）：只报告不告警，不 rebase/不删除。"""
    return name.startswith(LEGACY_PREFIXES)


def build_report(*, local_main: str, origin_main: str, dirty: bool,
                 branches: dict[str, tuple[int, int]]) -> dict[str, Any]:
    own = {b: v for b, v in branches.items() if not is_legacy(b)}
    legacy = {b: v for b, v in branches.items() if is_legacy(b)}
    ahead = {b: v[0] for b, v in own.items() if v[0] > 0}
    behind = {b: v[1] for b, v in own.items() if v[1] > 0}
    diverged = sorted(set(ahead) & set(behind))
    legacy_diverged = sorted({b for b, v in legacy.items() if v[0] > 0 and v[1] > 0})
    issues: list[str] = []
    if local_main != origin_main:
        issues.append("local_main_differs_from_origin_main")
    if dirty:
        issues.append("working_tree_dirty")
    if diverged:
        issues.append("own_branches_diverged_from_main")
    return {
        "tool": "branch_parity_audit",
        "scope": "read_only_observation",
        "note": "只读一致性审计：不 rebase、不 merge、不 force-push、不删分支",
        "local_main": local_main,
        "origin_main": origin_main,
        "local_main_in_sync": local_main == origin_main,
        "working_tree_clean": not dirty,
        "branch_count": len(branches),
        "own_branch_count": len(own),
        "ahead": ahead,
        "behind": behind,
        "diverged": diverged,
        "legacy_diverged": legacy_diverged,
        "legacy_note": "历史 draft/runtime-data 分支落后于 main 属预期；只报告，不 rebase/不删除",
        "issues": issues,
        "status": "pass" if not issues else "attention",
    }


def collect(cwd: Path = REPO_ROOT) -> dict[str, Any]:
    rc1, local_main, _ = _git(["rev-parse", "main"], cwd)
    rc2, origin_main, _ = _git(["rev-parse", "origin/main"], cwd)
    _, status_out, _ = _git(["status", "--porcelain"], cwd)
    _, refs_out, _ = _git(["for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/"], cwd)
    branches: dict[str, tuple[int, int]] = {}
    for ref in refs_out.splitlines():
        name = ref.strip()
        if not name or name.endswith("/HEAD") or name == "origin/main":
            continue
        rc, out, _ = _git(["rev-list", "--left-right", "--count", f"origin/main...{name}"], cwd)
        if rc == 0:
            branches[name] = parse_ahead_behind(out)
    return build_report(
        local_main=local_main if rc1 == 0 else "",
        origin_main=origin_main if rc2 == 0 else "",
        dirty=bool(status_out),
        branches=branches,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Branch parity audit (read-only).")
    parser.add_argument("--cwd", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    print(json.dumps(collect(args.cwd), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
