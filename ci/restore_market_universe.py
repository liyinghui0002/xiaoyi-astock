"""Restore only a verified public market symbol universe from runtime-data.

No unit state DBs, shared business outputs, credentials, or U08 private positions
are fetched. The snapshot is used only as a symbol baseline for Tencent fallback.
"""
from __future__ import annotations

import argparse
import gzip
import json
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "runtime-data"
FACT_PREFIX = "data/shared_pool/facts/market_all/"


def git_bytes(*args: str) -> bytes:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True
    ).stdout


def is_complete_market_fact(fact: dict[str, Any]) -> bool:
    quality = fact.get("quality") or {}
    rows = fact.get("payload") or []
    if quality.get("status") != "ok" or not isinstance(rows, list) or not rows:
        return False
    total = quality.get("market_count_reported")
    gap = quality.get("reconciliation_gap")
    try:
        total = int(total)
        gap = int(gap)
    except (TypeError, ValueError):
        return False
    symbols = [row.get("symbol") for row in rows if isinstance(row, dict) and row.get("symbol")]
    return (
        len(symbols) == len(rows)
        and len(set(symbols)) == len(symbols)
        and abs(gap) <= 5
        and abs(len(rows) - total) <= 5
    )


def restore_market_universe(target_pool: Path) -> dict[str, Any]:
    """Fetch/decompress only market_all/latest.json.gz into target_pool."""
    fetch = subprocess.run(
        ["git", "fetch", "--depth=1", "origin", BRANCH],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    if fetch.returncode != 0:
        result = {"status": "not_restored", "reason": "runtime_data_branch_unavailable"}
        print(json.dumps(result, ensure_ascii=False))
        return result

    listing = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "FETCH_HEAD", "--", FACT_PREFIX],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    if listing.returncode != 0:
        result = {"status": "not_restored", "reason": "market_fact_listing_failed"}
        print(json.dumps(result, ensure_ascii=False))
        return result

    candidates = [
        path for path in listing.stdout.splitlines()
        if path.startswith(FACT_PREFIX) and path.endswith("/latest.json.gz")
    ]
    if not candidates:
        result = {"status": "not_restored", "reason": "no_market_all_snapshot"}
        print(json.dumps(result, ensure_ascii=False))
        return result

    latest_path = sorted(candidates)[-1]
    try:
        compressed = git_bytes("show", f"FETCH_HEAD:{latest_path}")
        fact = json.loads(gzip.decompress(compressed))
    except (subprocess.CalledProcessError, OSError, gzip.BadGzipFile, json.JSONDecodeError) as exc:
        result = {"status": "not_restored", "reason": "market_snapshot_decode_failed",
                  "detail": str(exc)[:160]}
        print(json.dumps(result, ensure_ascii=False))
        return result

    if not is_complete_market_fact(fact):
        result = {"status": "not_restored", "reason": "latest_market_snapshot_not_complete",
                  "data_date": fact.get("data_date"),
                  "rows": len(fact.get("payload") or []),
                  "quality": fact.get("quality") or {}}
        print(json.dumps(result, ensure_ascii=False, default=str))
        return result

    data_date = str(fact.get("data_date") or latest_path.split("/")[-2])
    destination = target_pool / "facts" / "market_all" / data_date / "latest.json"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(fact, ensure_ascii=False), encoding="utf-8")
    result = {
        "status": "restored",
        "source_branch": BRANCH,
        "source_path": latest_path,
        "data_date": data_date,
        "symbols": len(fact.get("payload") or []),
        "source": (fact.get("quality") or {}).get("source"),
        "target": str(destination),
        "scope": "market_all fact only; no private state DBs or shared business outputs",
    }
    print(json.dumps(result, ensure_ascii=False))
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-pool", default=str(ROOT / "data" / "shared_pool"))
    args = parser.parse_args()
    restore_market_universe(Path(args.target_pool))
    # A missing baseline must not block the independent U14 collector.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
