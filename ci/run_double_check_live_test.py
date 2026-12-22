"""Run U19 using real U14 market/board facts and live Tencent minute sources in test mode."""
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


def run_cli(args: list[str]) -> tuple[int, dict]:
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        code = cli.main(args)
    return code, json.loads(stdout.getvalue())


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="xiaoyi-u19-live-") as tmp:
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
            concepts = facts.read_fact("boards_concept", mode="test") or {}
            market_rows = market.get("payload") or []
            by_symbol = {x.get("symbol"): x for x in market_rows if x.get("symbol")}
            chosen = [by_symbol[s] for s in ("sh600000", "sz000001") if s in by_symbol]
            if len(chosen) < 2:
                chosen = [x for x in market_rows if x.get("symbol") and x.get("name")][:2]
            if len(chosen) < 2 or not concepts.get("payload"):
                print(json.dumps({
                    "u14": {"exit_code": u14_code, "status": u14_receipt.get("status"),
                            "market_rows": len(market_rows), "concept_rows": len(concepts.get("payload") or [])},
                    "error": "真实market_all或boards_concept不足，无法执行U19真实事实复核",
                }, ensure_ascii=False, indent=2))
                return 2

            first, second = chosen[:2]
            pool.publish(
                "u01_leader",
                {"recommend": [{"symbol": first["symbol"], "name": first.get("name"),
                                "score": 88, "reason": "synthetic upstream candidate; no board mapping asserted"}],
                 "candidate": []},
                mode="test", rule_version="synthetic-upstream-fixture", run_id="fixture-u01",
            )
            pool.publish(
                "u02_second_leader",
                {"recommend": [], "candidate": [{"symbol": second["symbol"], "name": second.get("name"),
                                "score": 76, "reason": "synthetic upstream candidate; no board mapping asserted"}]},
                mode="test", rule_version="synthetic-upstream-fixture", run_id="fixture-u02",
            )
            u19_code, u19_receipt = run_cli(["run", "u19_double_check", "--test"])
            unit_dir = units_data / "u19_double_check"
            db_path = unit_dir / "state.test.sqlite"
            observations = []
            if db_path.exists():
                db = sqlite3.connect(db_path)
                try:
                    rows = db.execute(
                        "SELECT symbol, name, source_timestamp, evidence_snapshot, independent_score FROM events "
                        "WHERE run_id=? AND box='pending' ORDER BY id",
                        (u19_receipt.get("run_id"),),
                    ).fetchall()
                finally:
                    db.close()
                for symbol, name, source_timestamp, evidence_snapshot, independent_score in rows:
                    try:
                        evidence = json.loads(evidence_snapshot or "{}")
                    except json.JSONDecodeError:
                        evidence = {}
                    observations.append({
                        "symbol": symbol, "name": name, "source_timestamp": source_timestamp,
                        "verdict": evidence.get("verdict"), "score": independent_score,
                        "tick_count": evidence.get("tick_count"),
                        "half_day_rising": evidence.get("half_day_rising"),
                        "vol_price_ok": evidence.get("vol_price_ok"),
                        "board_resonance": evidence.get("board_resonance"),
                    })
            output_file = shared_test / "outputs" / "u19_double_check" / "latest.json"
            output = json.loads(output_file.read_text(encoding="utf-8"))["payload"] if output_file.exists() else {}
            summary = {
                "u14": {
                    "exit_code": u14_code, "status": u14_receipt.get("status"),
                    "market_rows": len(market_rows), "market_fact_id": market.get("fact_id"),
                    "concept_rows": len(concepts.get("payload") or []), "concept_fact_id": concepts.get("fact_id"),
                    "data_date": market.get("data_date"),
                },
                "u19": {
                    "exit_code": u19_code, "status": u19_receipt.get("status"),
                    "coverage": u19_receipt.get("coverage"),
                    "consumed_facts": u19_receipt.get("consumed_facts"),
                    "published_to_pool": u19_receipt.get("published_to_pool"),
                    "selfcheck_ok": (u19_receipt.get("selfcheck") or {}).get("ok"),
                    "observations": observations,
                    "published_confirmed": output.get("confirmed") or [],
                    "published_doubted": output.get("doubted") or [],
                },
                "isolation": {
                    "u14_test_db": (units_data / "u14_market_feed" / "state.test.sqlite").exists(),
                    "u14_production_db_absent": not (units_data / "u14_market_feed" / "state.sqlite").exists(),
                    "u19_test_db": db_path.exists(),
                    "u19_production_db_absent": not (unit_dir / "state.sqlite").exists(),
                    "u14_test_output": (shared_test / "outputs" / "u14_market_feed" / "latest.json").exists(),
                    "u19_test_output": output_file.exists(),
                    "production_outputs_absent": not (shared / "outputs" / "u19_double_check" / "latest.json").exists(),
                },
            }
            print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
            ok = (
                u14_code == 0 and u14_receipt.get("status") in ("success", "partial")
                and len(market_rows) >= 2 and len(concepts.get("payload") or []) > 0
                and u19_code == 0 and u19_receipt.get("status") == "success"
                and u19_receipt.get("published_to_pool") and summary["u19"]["selfcheck_ok"]
                and len(observations) >= 1 and all(summary["isolation"].values())
            )
            return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
