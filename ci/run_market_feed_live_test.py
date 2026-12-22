"""Run the real U14 collector in isolated --test mode; never touch production state."""
from __future__ import annotations

import contextlib
import io
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cli  # noqa: E402
from core import facts, pool  # noqa: E402
from core.config import POOL, POOL_TEST, UNITS_DATA  # noqa: E402
from ci.restore_market_universe import restore_market_universe  # noqa: E402
from ci.run_all_market_live_test import market_quality_issues  # noqa: E402


def main() -> int:
    restore_market_universe(POOL)
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        code = cli.main(["run", "u14_market_feed", "--test"])
    raw = stdout.getvalue()
    try:
        receipt = json.loads(raw)
    except json.JSONDecodeError:
        print(raw)
        raise
    unit_dir = UNITS_DATA / "u14_market_feed"
    market = facts.read_fact("market_all", mode="test") or {}
    indexes = facts.read_fact("indexes", mode="test") or {}
    industry = facts.read_fact("boards_industry", mode="test") or {}
    concept = facts.read_fact("boards_concept", mode="test") or {}
    output = pool.read_output("u14_market_feed", mode="test") or {}
    payload = market.get("payload") or []
    quality = market.get("quality") or {}
    market_problems = market_quality_issues(market, len(payload))
    summary = {
        "mode": receipt.get("mode"),
        "status": receipt.get("status"),
        "error": receipt.get("error"),
        "traceback": receipt.get("traceback"),
        "run_id": receipt.get("run_id"),
        "published_to_pool": receipt.get("published_to_pool"),
        "selfcheck_ok": (receipt.get("selfcheck") or {}).get("ok"),
        "market_rows": len(payload),
        "reported_market_total": quality.get("market_count_reported"),
        "reconciliation_gap": quality.get("reconciliation_gap"),
        "market_source": quality.get("source"),
        "market_pages_ok": quality.get("pages_ok"),
        "market_pages_fail": quality.get("pages_fail"),
        "market_failed_pages": quality.get("failed_pages", []),
        "market_sina_rows": quality.get("sina_rows"),
        "market_tencent_fallback_rows": quality.get("tencent_fallback_rows", 0),
        "market_tencent_fallback_batches": quality.get("tencent_fallback_batches"),
        "market_fallback_baseline_date": quality.get("fallback_baseline_date"),
        "market_quality_issues": market_problems,
        "indexes": len(indexes.get("payload") or []),
        "industry_boards": len(industry.get("payload") or []),
        "concept_boards": len(concept.get("payload") or []),
        "sample": [{"symbol": x.get("symbol"), "name": x.get("name"),
                    "price": x.get("price"), "ticktime": x.get("ticktime")}
                   for x in payload[:3]],
        "fact_ids": {k: (v.get("fact_id") if v else None) for k, v in {
            "market_all": market, "indexes": indexes,
            "boards_industry": industry, "boards_concept": concept,
        }.items()},
        "test_db_exists": (unit_dir / "state.test.sqlite").exists(),
        "production_db_absent": not (unit_dir / "state.sqlite").exists(),
        "test_output_exists": bool(output),
        "production_output_absent": not (POOL / "outputs" / "u14_market_feed" / "latest.json").exists(),
        "test_pool_root": str(POOL_TEST.name),
        "exit_code": code,
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
    ok = (
        code == 0 and receipt.get("mode") == "test"
        and receipt.get("status") == "success"
        and not market_problems
        and receipt.get("published_to_pool") and summary["selfcheck_ok"]
        and len(payload) > 0 and summary["test_db_exists"]
        and summary["production_db_absent"] and summary["test_output_exists"]
        and summary["production_output_absent"]
    )
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
