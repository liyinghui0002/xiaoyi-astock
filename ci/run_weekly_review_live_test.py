"""Run U24 on real Sina daily K-lines using isolated public-pool recommendation fixtures."""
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
from core import sources  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="xiaoyi-u24-live-") as tmp:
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
            pool.publish(
                "u01_leader",
                {"recommend": [
                    {"symbol": "sh600000", "name": "浦发银行", "reason": "测试候选，用于真实日线回看"},
                ], "candidate": []},
                mode="test", rule_version="fixture", run_id="fixture-u01",
            )
            pool.publish(
                "u02_second_leader",
                {"recommend": [
                    {"symbol": "sz000001", "name": "平安银行", "reason": "测试候选，用于真实日线回看"},
                ], "candidate": []},
                mode="test", rule_version="fixture", run_id="fixture-u02",
            )
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                exit_code = cli.main(["run", "u24_weekly_review", "--test"])
            receipt = json.loads(stdout.getvalue())
            unit_dir = units_data / "u24_weekly_review"
            db_path = unit_dir / "state.test.sqlite"
            observations = []
            if db_path.exists():
                db = sqlite3.connect(db_path)
                try:
                    rows = db.execute(
                        "SELECT symbol, name, source_timestamp, evidence_snapshot FROM events "
                        "WHERE run_id=? AND box='watch' ORDER BY id",
                        (receipt.get("run_id"),),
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
                        "pick_date": evidence.get("pick_date"), "base_close": evidence.get("base_close"),
                        "last_close": evidence.get("last_close"), "ret_pct": evidence.get("ret_pct"),
                        "method_note": evidence.get("method_note"),
                    })
            kline_order = {}
            for symbol in ("sh600000", "sz000001"):
                try:
                    sample = sources.sina_kline(symbol, datalen=10)
                except sources.FetchError:
                    sample = []
                kline_order[symbol] = {
                    "rows": len(sample),
                    "first_day": sample[0].get("day") if sample else None,
                    "last_day": sample[-1].get("day") if sample else None,
                    "first_close": sample[0].get("close") if sample else None,
                    "last_close": sample[-1].get("close") if sample else None,
                    "sample_days": [x.get("day") for x in sample[:3]] + [x.get("day") for x in sample[-3:]],
                }
            output_file = shared_test / "outputs" / "u24_weekly_review" / "latest.json"
            output = json.loads(output_file.read_text(encoding="utf-8"))["payload"] if output_file.exists() else {}
            summary = {
                "exit_code": exit_code,
                "status": receipt.get("status"),
                "coverage": receipt.get("coverage"),
                "published_to_pool": receipt.get("published_to_pool"),
                "selfcheck_ok": (receipt.get("selfcheck") or {}).get("ok"),
                "ranking": output.get("ranking") or [],
                "kline_order": kline_order,
                "best_unit": output.get("best_unit"),
                "observations": observations,
                "isolation": {
                    "test_db": db_path.exists(),
                    "production_db_absent": not (unit_dir / "state.sqlite").exists(),
                    "test_output": output_file.exists(),
                    "production_output_absent": not (shared / "outputs" / "u24_weekly_review" / "latest.json").exists(),
                },
            }
            print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
            ok = (
                exit_code == 0 and receipt.get("status") == "success"
                and receipt.get("published_to_pool") and summary["selfcheck_ok"]
                and summary["isolation"]["test_db"] and summary["isolation"]["production_db_absent"]
                and summary["isolation"]["test_output"] and summary["isolation"]["production_output_absent"]
            )
            return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
