"""Run U22 archive using real U14/U15 facts and public outputs in isolated test mode."""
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
    with tempfile.TemporaryDirectory(prefix="xiaoyi-u22-live-") as tmp:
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
            if not market.get("payload"):
                print(json.dumps({"u14_status": u14_receipt.get("status"), "error": "U14未生成market_all"}, ensure_ascii=False, indent=2))
                return 2
            u15_code, u15_receipt = run_cli(["run", "u15_global_review", "--test"])
            # Clearly marked test-only public output ensures archive coverage even if an external source is temporarily unavailable.
            pool.publish(
                "u01_leader",
                {"recommend": [{"symbol": "FIXTURE:U01", "name": "测试上游公开输出", "score": 88}],
                 "candidate": []},
                mode="test", rule_version="synthetic-upstream-fixture", run_id="fixture-u01",
            )
            u22_code, u22_receipt = run_cli(["run", "u22_close_archive", "--test"])
            output_file = shared_test / "outputs" / "u22_close_archive" / "latest.json"
            output = json.loads(output_file.read_text(encoding="utf-8"))["payload"] if output_file.exists() else {}
            archive_db = units_data / "u22_close_archive" / "state.test.sqlite"
            archive_evidence = {}
            if archive_db.exists():
                db = sqlite3.connect(archive_db)
                try:
                    row = db.execute("SELECT evidence_snapshot FROM events WHERE run_id=? AND box='watch'", (u22_receipt.get("run_id"),)).fetchone()
                    archive_evidence = json.loads(row[0]) if row else {}
                finally:
                    db.close()
            facts_index = archive_evidence.get("facts_index") or {}
            archived = archive_evidence.get("outputs") or []
            summary = {
                "u14": {"exit_code": u14_code, "status": u14_receipt.get("status"),
                        "market_rows": len(market.get("payload") or []), "data_date": market.get("data_date"),
                        "fact_id": market.get("fact_id")},
                "u15": {"exit_code": u15_code, "status": u15_receipt.get("status"),
                        "coverage": u15_receipt.get("coverage"),
                        "published_to_pool": u15_receipt.get("published_to_pool")},
                "u22": {"exit_code": u22_code, "status": u22_receipt.get("status"),
                        "coverage": u22_receipt.get("coverage"),
                        "published_to_pool": u22_receipt.get("published_to_pool"),
                        "selfcheck_ok": (u22_receipt.get("selfcheck") or {}).get("ok"),
                        "facts_index": facts_index,
                        "archived_units": archived},
                "isolation": {
                    "u14_test_db": (units_data / "u14_market_feed" / "state.test.sqlite").exists(),
                    "u14_production_db_absent": not (units_data / "u14_market_feed" / "state.sqlite").exists(),
                    "u15_test_db": (units_data / "u15_global_review" / "state.test.sqlite").exists(),
                    "u15_production_db_absent": not (units_data / "u15_global_review" / "state.sqlite").exists(),
                    "u22_test_db": (units_data / "u22_close_archive" / "state.test.sqlite").exists(),
                    "u22_production_db_absent": not (units_data / "u22_close_archive" / "state.sqlite").exists(),
                    "u22_test_output": output_file.exists(),
                    "production_output_absent": not (shared / "outputs" / "u22_close_archive" / "latest.json").exists(),
                },
            }
            print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
            archived_ids = {x.get("unit") for x in archived}
            ok = (
                u14_code == 0 and u14_receipt.get("status") in ("success", "partial")
                and u15_code == 0 and u15_receipt.get("status") in ("success", "partial")
                and u22_code == 0 and u22_receipt.get("status") == "success"
                and u22_receipt.get("published_to_pool") and summary["u22"]["selfcheck_ok"]
                and {"market_all", "boards_concept", "boards_industry"}.issubset(facts_index)
                and {"u14_market_feed", "u01_leader"}.issubset(archived_ids)
                and all(summary["isolation"].values())
            )
            return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
