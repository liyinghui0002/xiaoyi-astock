"""Feed U16 with a real U14 market snapshot, then run U16 in isolated test mode."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cli  # noqa: E402
import core.config as config  # noqa: E402
import core.facts as facts  # noqa: E402
import core.pool as pool  # noqa: E402


def run_cli(args: list[str]) -> tuple[int, dict]:
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        code = cli.main(args)
    return code, json.loads(stdout.getvalue())


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="xiaoyi-u16-live-") as tmp:
        root = Path(tmp)
        data = root / "data"
        units_data = data / "units"
        shared = data / "shared_pool"
        shared_test = data / "shared_pool-test"
        logs = data / "logs"
        with (
            patch.object(config, "ROOT", root),
            patch.object(config, "DATA", data),
            patch.object(config, "UNITS_DATA", units_data),
            patch.object(config, "POOL", shared),
            patch.object(config, "POOL_TEST", shared_test),
            patch.object(config, "LOGS", logs),
            patch.object(facts, "POOL_TEST", shared_test),
            patch.object(pool, "POOL_TEST", shared_test),
        ):
            config.ensure_dirs()
            u14_code, u14_receipt = run_cli(["run", "u14_market_feed", "--test"])
            market = facts.read_fact("market_all", mode="test") or {}
            market_rows = market.get("payload") or []
            if len(market_rows) < 2:
                print(json.dumps({
                    "u14": {"exit_code": u14_code, "status": u14_receipt.get("status"),
                            "coverage": u14_receipt.get("coverage")},
                    "error": "真实market_all少于2条，无法构造U16集成样本",
                }, ensure_ascii=False, indent=2))
                return 2

            # Seed clearly identified test-only upstream candidates using real market rows.
            chosen = [x for x in market_rows if x.get("symbol") and x.get("name")][:2]
            leader = chosen[0]
            candidate = chosen[1]
            pool.publish(
                "u01_leader",
                {"recommend": [{"symbol": leader["symbol"], "name": leader["name"], "score": 88}],
                 "candidate": []},
                mode="test", rule_version="synthetic-upstream-fixture", run_id="fixture-u01",
            )
            pool.publish(
                "u09_candidate_t",
                {"recommend": [], "candidate": [{"symbol": candidate["symbol"],
                 "name": candidate["name"], "score": 76}]},
                mode="test", rule_version="synthetic-upstream-fixture", run_id="fixture-u09",
            )
            pool.publish(
                "u10_announcement",
                {"symbols": [{"symbol": leader["symbol"], "categories": ["synthetic-test-announcement"]}]},
                mode="test", rule_version="synthetic-upstream-fixture", run_id="fixture-u10",
            )
            u16_code, u16_receipt = run_cli(["run", "u16_prewarm", "--test"])
            u16_output_file = shared_test / "outputs" / "u16_prewarm" / "latest.json"
            u16_output = json.loads(u16_output_file.read_text(encoding="utf-8")) if u16_output_file.exists() else {}
            watchlist = (u16_output.get("payload") or {}).get("watchlist") or []
            summary = {
                "u14": {
                    "exit_code": u14_code, "status": u14_receipt.get("status"),
                    "market_rows": len(market_rows),
                    "data_date": market.get("data_date"),
                    "source": (market.get("quality") or {}).get("source"),
                    "fact_id": market.get("fact_id"),
                },
                "u16": {
                    "exit_code": u16_code, "status": u16_receipt.get("status"),
                    "coverage": u16_receipt.get("coverage"),
                    "consumed_facts": u16_receipt.get("consumed_facts"),
                    "published_to_pool": u16_receipt.get("published_to_pool"),
                    "selfcheck_ok": (u16_receipt.get("selfcheck") or {}).get("ok"),
                    "watchlist_count": len(watchlist),
                    "watchlist": watchlist,
                },
                "isolation": {
                    "u14_test_db": (units_data / "u14_market_feed" / "state.test.sqlite").exists(),
                    "u14_production_db_absent": not (units_data / "u14_market_feed" / "state.sqlite").exists(),
                    "u16_test_db": (units_data / "u16_prewarm" / "state.test.sqlite").exists(),
                    "u16_production_db_absent": not (units_data / "u16_prewarm" / "state.sqlite").exists(),
                    "u14_test_output": (shared_test / "outputs" / "u14_market_feed" / "latest.json").exists(),
                    "u16_test_output": u16_output_file.exists(),
                    "production_pool_absent": not shared.exists() or not (shared / "outputs").exists(),
                },
            }
            print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
            ok = (
                u14_code == 0 and u14_receipt.get("status") in ("success", "partial")
                and len(market_rows) >= 2 and u16_code == 0
                and u16_receipt.get("status") == "success"
                and u16_receipt.get("published_to_pool")
                and summary["u16"]["selfcheck_ok"] and len(watchlist) == 2
                and all(summary["isolation"].values())
            )
            return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
