"""Run U20 with real U14 facts and Tencent minute data in isolated test mode."""
from __future__ import annotations

import contextlib
import io
import json
import sqlite3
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
from ci.restore_market_universe import restore_market_universe  # noqa: E402


def run_cli(args: list[str]) -> tuple[int, dict]:
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        code = cli.main(args)
    return code, json.loads(stdout.getvalue())


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="xiaoyi-u20-live-") as tmp:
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
            restore_market_universe(shared)
            u14_code, u14_receipt = run_cli(["run", "u14_market_feed", "--test"])
            market = facts.read_fact("market_all", mode="test") or {}
            market_rows = market.get("payload") or []
            by_symbol = {x.get("symbol"): x for x in market_rows if x.get("symbol")}
            chosen = [by_symbol[s] for s in ("sh600000", "sz000001") if s in by_symbol]
            if len(chosen) < 2:
                chosen = [x for x in market_rows if x.get("symbol") and x.get("name")][:2]
            if len(chosen) < 2:
                print(json.dumps({"u14": {"status": u14_receipt.get("status"), "market_rows": len(market_rows)},
                                  "error": "真实market_all不足两只股票，无法构造U20观察输入"}, ensure_ascii=False, indent=2))
                return 2
            first, second = chosen[:2]
            pool.publish(
                "u01_leader",
                {"recommend": [{"symbol": first["symbol"], "name": first.get("name"), "score": 88}],
                 "candidate": []},
                mode="test", rule_version="synthetic-upstream-fixture", run_id="fixture-u01",
            )
            pool.publish(
                "u02_second_leader",
                {"recommend": [], "candidate": [{"symbol": second["symbol"], "name": second.get("name"), "score": 76}]},
                mode="test", rule_version="synthetic-upstream-fixture", run_id="fixture-u02",
            )
            u20_code, u20_receipt = run_cli(["run", "u20_afternoon_watch", "--test"])
            unit_dir = units_data / "u20_afternoon_watch"
            db_path = unit_dir / "state.test.sqlite"
            observations = []
            if db_path.exists():
                db = sqlite3.connect(db_path)
                try:
                    rows = db.execute(
                        "SELECT symbol, name, source_timestamp, evidence_snapshot FROM events "
                        "WHERE run_id=? AND box='watch' ORDER BY id",
                        (u20_receipt.get("run_id"),),
                    ).fetchall()
                finally:
                    db.close()
                for symbol, name, source_timestamp, evidence_snapshot in rows:
                    try:
                        evidence = json.loads(evidence_snapshot or "{}")
                    except json.JSONDecodeError:
                        evidence = {}
                    observations.append({
                        "symbol": symbol, "name": name, "source_timestamp": source_timestamp,
                        "phase": evidence.get("phase"), "replay": evidence.get("replay"),
                        "pm_vol_ratio": evidence.get("pm_vol_ratio"),
                        "chg_since_noon_pct": evidence.get("chg_since_noon_pct"),
                        "pm_ticks": evidence.get("pm_ticks"),
                    })
            output_file = shared_test / "outputs" / "u20_afternoon_watch" / "latest.json"
            output = json.loads(output_file.read_text(encoding="utf-8"))["payload"] if output_file.exists() else {}
            summary = {
                "u14": {
                    "exit_code": u14_code, "status": u14_receipt.get("status"),
                    "market_rows": len(market_rows), "data_date": market.get("data_date"),
                    "fact_id": market.get("fact_id"),
                },
                "u20": {
                    "exit_code": u20_code, "status": u20_receipt.get("status"),
                    "coverage": u20_receipt.get("coverage"),
                    "consumed_facts": u20_receipt.get("consumed_facts"),
                    "published_to_pool": u20_receipt.get("published_to_pool"),
                    "selfcheck_ok": (u20_receipt.get("selfcheck") or {}).get("ok"),
                    "observations": observations,
                    "published_signals": output.get("signals") or [],
                },
                "isolation": {
                    "u14_test_db": (units_data / "u14_market_feed" / "state.test.sqlite").exists(),
                    "u14_production_db_absent": not (units_data / "u14_market_feed" / "state.sqlite").exists(),
                    "u20_test_db": db_path.exists(),
                    "u20_production_db_absent": not (unit_dir / "state.sqlite").exists(),
                    "u14_test_output": (shared_test / "outputs" / "u14_market_feed" / "latest.json").exists(),
                    "u20_test_output": output_file.exists(),
                    "production_output_absent": not (shared / "outputs" / "u20_afternoon_watch" / "latest.json").exists(),
                },
            }
            print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
            ok = (
                u14_code == 0 and u14_receipt.get("status") in ("success", "partial")
                and len(market_rows) >= 2 and u20_code == 0
                and u20_receipt.get("status") == "success" and u20_receipt.get("published_to_pool")
                and summary["u20"]["selfcheck_ok"] and len(observations) >= 1
                and all(summary["isolation"].values())
            )
            return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
