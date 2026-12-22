"""Run U23 using real U14 facts, U19 minute review, and shared-pool histories in test mode."""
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
from ci.restore_market_universe import restore_market_universe  # noqa: E402


def run_cli(args: list[str]) -> tuple[int, dict]:
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        code = cli.main(args)
    return code, json.loads(stdout.getvalue())


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="xiaoyi-u23-live-") as tmp:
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
            concepts = facts.read_fact("boards_concept", mode="test") or {}
            rows = {x.get("symbol"): x for x in (market.get("payload") or []) if x.get("symbol")}
            chosen = [rows[s] for s in ("sh600000", "sz000001") if s in rows]
            if len(chosen) < 2 or not concepts.get("payload"):
                print(json.dumps({"u14_status": u14_receipt.get("status"), "market_rows": len(rows),
                                  "concept_rows": len(concepts.get("payload") or []),
                                  "error": "真实market_all/boards_concept不足"}, ensure_ascii=False, indent=2))
                return 2
            first, second = chosen[:2]

            # Yesterday's public history is written first, then today's U01 output is appended.
            u01_dir = shared_test / "outputs" / "u01_leader"
            u01_dir.mkdir(parents=True, exist_ok=True)
            yesterday = {
                "unit_id": "u01_leader", "published_at": "2026-12-21 15:00:00",
                "data_date": "2026-12-21", "run_id": "fixture-yesterday",
                "rule_version": "v2.0.0",
                "payload": {"recommend": [{"symbol": "sh600003", "name": "昨日候选"}], "candidate": []},
            }
            (u01_dir / "events.jsonl").write_text(json.dumps(yesterday, ensure_ascii=False) + "\n", encoding="utf-8")
            pool.publish(
                "u01_leader",
                {"recommend": [{"symbol": first["symbol"], "name": first.get("name"), "score": 88}],
                 "candidate": [{"symbol": second["symbol"], "name": second.get("name"), "score": 76}]},
                mode="test", rule_version="v2.0.0", run_id="fixture-u01-today",
            )
            pool.publish(
                "u12_risk_profile",
                {"high_risk": [{"symbol": first["symbol"], "name": first.get("name"), "flags": ["synthetic-risk-fixture"]}]},
                mode="test", rule_version="fixture", run_id="fixture-u12",
            )
            u19_code, u19_receipt = run_cli(["run", "u19_double_check", "--test"])
            u23_code, u23_receipt = run_cli(["run", "u23_daily_review", "--test"])
            output_file = shared_test / "outputs" / "u23_daily_review" / "latest.json"
            output = json.loads(output_file.read_text(encoding="utf-8"))["payload"] if output_file.exists() else {}
            summary = {
                "u14": {"exit_code": u14_code, "status": u14_receipt.get("status"),
                        "market_rows": len(rows), "market_fact_id": market.get("fact_id"),
                        "concept_rows": len(concepts.get("payload") or []), "concept_fact_id": concepts.get("fact_id")},
                "u19": {"exit_code": u19_code, "status": u19_receipt.get("status"),
                        "coverage": u19_receipt.get("coverage"),
                        "published_to_pool": u19_receipt.get("published_to_pool")},
                "u23": {"exit_code": u23_code, "status": u23_receipt.get("status"),
                        "coverage": u23_receipt.get("coverage"),
                        "published_to_pool": u23_receipt.get("published_to_pool"),
                        "selfcheck_ok": (u23_receipt.get("selfcheck") or {}).get("ok"),
                        "published_stats": output.get("stats") or [],
                        "confirmed_by_u19": output.get("confirmed_by_u19"),
                        "risk_overlap": output.get("risk_overlap") or []},
                "isolation": {
                    "u14_test_db": (units_data / "u14_market_feed" / "state.test.sqlite").exists(),
                    "u14_production_db_absent": not (units_data / "u14_market_feed" / "state.sqlite").exists(),
                    "u19_test_db": (units_data / "u19_double_check" / "state.test.sqlite").exists(),
                    "u19_production_db_absent": not (units_data / "u19_double_check" / "state.sqlite").exists(),
                    "u23_test_db": (units_data / "u23_daily_review" / "state.test.sqlite").exists(),
                    "u23_production_db_absent": not (units_data / "u23_daily_review" / "state.sqlite").exists(),
                    "u23_test_output": output_file.exists(),
                    "u23_production_output_absent": not (shared / "outputs" / "u23_daily_review" / "latest.json").exists(),
                },
            }
            print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
            ok = (
                u14_code == 0 and u14_receipt.get("status") in ("success", "partial")
                and len(rows) >= 2 and len(concepts.get("payload") or []) > 0
                and u19_code == 0 and u19_receipt.get("status") == "success" and u19_receipt.get("published_to_pool")
                and u23_code == 0 and u23_receipt.get("status") == "success"
                and u23_receipt.get("published_to_pool") and summary["u23"]["selfcheck_ok"]
                and summary["u23"]["coverage"].get("confirmed_by_u19", 0) == (u19_receipt.get("coverage") or {}).get("confirmed", 0)
                and summary["u23"]["coverage"].get("risk_overlap_units", 0) >= 1
                and all(summary["isolation"].values())
            )
            return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
