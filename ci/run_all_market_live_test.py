"""Full public-unit live-market smoke test in isolated test mode.

U08 is intentionally excluded: its real positions are private user data and must never
be loaded on a public GitHub runner. Every other registered unit is exercised against
a real U14 market_all snapshot and its actual public data sources where applicable.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import facts  # noqa: E402
from registry import UNITS  # noqa: E402

PRIVATE = {"u08_position_t"}


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=ROOT, text=True, capture_output=True, check=False)


def market_fact_summary(market: dict, row_count: int) -> dict:
    """Expose source metadata from the fact's quality contract without inventing timestamps."""
    quality = market.get("quality") or {}
    return {
        "data_date": market.get("data_date"),
        "collected_at": market.get("collected_at"),
        "source_timestamp": market.get("source_timestamp", "missing"),
        "source": quality.get("source", market.get("source")),
        "quality_status": quality.get("status", "unknown"),
        "rows": row_count,
    }


def main() -> int:
    # Prime the test shared pool with a fresh real full-market snapshot first.
    feed = run([sys.executable, "cli.py", "run", "u14_market_feed", "--test"])
    print("=== U14 real market feed ===")
    print(feed.stdout)
    if feed.returncode != 0:
        print(feed.stderr)
        return 2

    market = facts.read_fact("market_all", mode="test") or {}
    rows = market.get("payload") or []
    if len(rows) < 1000:
        print(json.dumps({"error": "real market_all missing or too small",
                          "rows": len(rows), "fact": market.get("kind")}, ensure_ascii=False))
        return 3

    # Exercise every public unit through the existing independent runner.
    # --force only bypasses phase gates in this isolated test run; no production DB/pool
    # and no trade/order endpoints are used.
    grouped = run([sys.executable, "ci/run_group.py", "--group", "all", "--mode", "test", "--force"])
    print("=== 26 public units ===")
    print(grouped.stdout)
    if grouped.returncode != 0:
        print(grouped.stderr)
        return 4

    receipt_files = sorted((ROOT / "data" / "logs").glob("ci_all_*.json"))
    if not receipt_files:
        print("missing ci_all receipt")
        return 5
    summary = json.loads(receipt_files[-1].read_text(encoding="utf-8"))
    receipts = summary.get("receipts") or []
    by_id = {x.get("unit_id"): x for x in receipts}
    expected = set(UNITS) - PRIVATE
    seen = set(by_id)
    missing = sorted(expected - seen)
    unexpected = sorted(seen - expected)
    failed = [{"unit_id": x.get("unit_id"), "status": x.get("status"),
               "error": x.get("error"), "reason": x.get("reason")}
              for x in receipts if x.get("status") == "failed"]
    status_counts = {}
    for x in receipts:
        status_counts[x.get("status", "unknown")] = status_counts.get(x.get("status", "unknown"), 0) + 1

    production_dbs = sorted(str(p.relative_to(ROOT)) for p in
                            (ROOT / "data" / "units").glob("*/state.sqlite"))
    production_outputs = sorted(str(p.relative_to(ROOT)) for p in
                                (ROOT / "data" / "shared_pool" / "outputs").glob("*/latest.json"))
    report = {
        "group_status": summary.get("status"),
        "mode": summary.get("mode"),
        "trade_day": summary.get("trade_day"),
        "phase": summary.get("phase"),
        "real_market_fact": market_fact_summary(market, len(rows)),
        "public_units_expected": len(expected),
        "public_units_seen": len(seen),
        "private_u08_excluded": "u08_position_t" in UNITS
            and "u08_position_t" not in by_id
            and len(expected) == 26,
        "status_counts": status_counts,
        "missing_units": missing,
        "unexpected_units": unexpected,
        "failed_units": failed,
        "receipts": receipts,
        "isolation": {
            "production_state_dbs": production_dbs,
            "production_shared_outputs": production_outputs,
            "test_shared_pool_exists": (ROOT / "data" / "shared_pool-test").exists(),
        },
    }
    print("=== MACHINE-READABLE SUMMARY ===")
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))

    ok = (
        len(seen) == len(expected) and not missing and not unexpected and not failed
        and report["private_u08_excluded"]
        and not production_dbs and not production_outputs
        and report["isolation"]["test_shared_pool_exists"]
    )
    return 0 if ok else 6


if __name__ == "__main__":
    raise SystemExit(main())
