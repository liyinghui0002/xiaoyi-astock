"""Restore only a verified public market symbol universe from runtime-data.

No unit state DBs, shared business outputs, credentials, or U08 private positions
are fetched. The snapshot is used only as a symbol baseline for Tencent fallback.
"""
from __future__ import annotations

import argparse
import gzip
import json
import subprocess
import zlib
from datetime import date
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0, str(ROOT))
from core.config import POOL, POOL_TEST  # noqa: E402
BRANCH = "runtime-data"
FACT_PREFIX = "data/shared_pool/facts/market_all/"


def git_bytes(*args: str) -> bytes:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True
    ).stdout


def _strict_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        raw = value.strip()
        if raw and raw.lstrip("+-").isdigit():
            return int(raw)
    return None


def is_complete_market_fact(fact: dict[str, Any]) -> bool:
    if not isinstance(fact, dict):
        return False
    quality = fact.get("quality") or {}
    if not isinstance(quality, dict):
        return False
    rows = fact.get("payload") or []
    if quality.get("status") != "ok" or not isinstance(rows, list) or not rows:
        return False
    total = _strict_int(quality.get("market_count_reported"))
    gap = _strict_int(quality.get("reconciliation_gap"))
    if total is None or gap is None:
        return False
    symbols = []
    for row in rows:
        if not isinstance(row, dict):
            return False
        symbol = row.get("symbol")
        if not isinstance(symbol, str) or not symbol.strip():
            return False
        symbols.append(symbol.strip())
    return (
        total > 0
        and len(set(symbols)) == len(symbols)
        and abs(gap) <= 5
        and abs(len(rows) - total) <= 5
    )


def restore_market_universe(target_pool: Path | None = None) -> dict[str, Any]:
    """Restore only into an isolated test pool; never default to production shared_pool."""
    # This helper is a test-only restore interface. Never accept a caller-supplied
    # production/shared pool (or any other destination), even if the caller passes it
    # explicitly through the CLI. Resolve paths before comparison to block symlink aliases.
    production_pool = Path(POOL).resolve()
    allowed_pool = Path(POOL_TEST).resolve()
    if allowed_pool == production_pool:
        raise RuntimeError("POOL_TEST resolves to the production POOL; refusing unsafe restore configuration")
    requested_pool = Path(target_pool).resolve() if target_pool is not None else allowed_pool
    if requested_pool != allowed_pool:
        raise ValueError("restore_market_universe only permits the isolated POOL_TEST destination")
    target_pool = allowed_pool
    fetch = subprocess.run(
        ["git", "fetch", "--filter=blob:none", "--depth=1", "origin", BRANCH],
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
        if path.startswith(FACT_PREFIX) and path.endswith(".json.gz")
    ]
    if not candidates:
        result = {"status": "not_restored", "reason": "no_market_all_snapshot"}
        print(json.dumps(result, ensure_ascii=False))
        return result

    fact = None
    selected_path = None
    rejected = []
    # Prefer the newest snapshot that is actually complete, not merely the latest alias.
    for candidate in reversed(sorted(candidates)):
        try:
            compressed = git_bytes("show", f"FETCH_HEAD:{candidate}")
            candidate_fact = json.loads(gzip.decompress(compressed))
        except (subprocess.CalledProcessError, OSError, EOFError, zlib.error,
                gzip.BadGzipFile, json.JSONDecodeError, UnicodeDecodeError) as exc:
            rejected.append({"path": candidate, "reason": "decode_failed", "detail": str(exc)[:120]})
            continue
        if not isinstance(candidate_fact, dict):
            rejected.append({"path": candidate, "reason": "malformed_candidate_root"})
            continue
        if is_complete_market_fact(candidate_fact):
            fact = candidate_fact
            selected_path = candidate
            break
        rejected.append({
            "path": candidate, "reason": "snapshot_not_complete",
            "rows": len(candidate_fact.get("payload") or []),
            "quality": candidate_fact.get("quality") or {},
        })
    if fact is None or selected_path is None:
        result = {"status": "not_restored", "reason": "no_verified_complete_market_snapshot",
                  "rejected_candidates": rejected}
        print(json.dumps(result, ensure_ascii=False, default=str))
        return result

    raw_data_date = str(fact.get("data_date") or selected_path.split("/")[-2]).strip()
    try:
        parsed_data_date = date.fromisoformat(raw_data_date)
    except (TypeError, ValueError):
        parsed_data_date = None
    if parsed_data_date is None or parsed_data_date.isoformat() != raw_data_date:
        result = {"status": "not_restored", "reason": "invalid_market_fact_data_date"}
        print(json.dumps(result, ensure_ascii=False))
        return result
    data_date = parsed_data_date.isoformat()

    destination = allowed_pool / "facts" / "market_all" / data_date / "latest.json"
    allowed_root = allowed_pool.resolve()
    resolved_destination = destination.resolve()
    try:
        resolved_destination.relative_to(allowed_root)
    except ValueError:
        result = {"status": "not_restored", "reason": "market_fact_destination_escapes_pool_test"}
        print(json.dumps(result, ensure_ascii=False))
        return result
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Re-check after directory creation in case an existing symlink redirects the path.
    resolved_destination = destination.resolve()
    try:
        resolved_destination.relative_to(allowed_root)
    except ValueError:
        result = {"status": "not_restored", "reason": "market_fact_destination_escapes_pool_test"}
        print(json.dumps(result, ensure_ascii=False))
        return result
    destination.write_text(json.dumps(fact, ensure_ascii=False), encoding="utf-8")
    result = {
        "status": "restored",
        "source_branch": BRANCH,
        "source_path": selected_path,
        "data_date": data_date,
        "symbols": len(fact.get("payload") or []),
        "rejected_newer_candidates": len(rejected),
        "source": (fact.get("quality") or {}).get("source"),
        "target": str(destination),
        "scope": "market_all fact only; no private state DBs or shared business outputs",
    }
    print(json.dumps(result, ensure_ascii=False))
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--target-pool", default=str(POOL_TEST))
    args = parser.parse_args()
    restore_market_universe(Path(args.target_pool))
    # A missing baseline must not block the independent U14 collector.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
