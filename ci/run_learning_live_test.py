"""Run U26 against live Sina daily K-lines using isolated shared-pool history fixtures."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cli  # noqa: E402
import core.config as config  # noqa: E402
import core.facts as facts  # noqa: E402
import core.pool as pool  # noqa: E402


def run_cli() -> tuple[int, dict]:
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        code = cli.main(["run", "u26_learning", "--test"])
    return code, json.loads(stdout.getvalue())


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="xiaoyi-u26-live-") as tmp:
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
            pick_date = date.today().isoformat()
            pool.publish(
                "u01_leader",
                {"recommend": [{"symbol": "sh600000", "name": "浦发银行",
                                "reason": "测试历史推荐，用于真实日线案例验证"}], "candidate": []},
                mode="test", rule_version="v2.0.0", run_id="fixture-u01",
            )
            pool.publish(
                "u02_second_leader",
                {"recommend": [{"symbol": "sz000001", "name": "平安银行",
                                "reason": "测试历史推荐，用于真实日线案例验证"}], "candidate": []},
                mode="test", rule_version="v2.0.0", run_id="fixture-u02",
            )
            code1, receipt1 = run_cli()
            code2, receipt2 = run_cli()
            cases_file = units_data / "u26_learning" / "cases.jsonl"
            cases = [json.loads(x) for x in cases_file.read_text(encoding="utf-8").splitlines()] if cases_file.exists() else []
            latest = {}
            for case in cases:
                latest[case["key"]] = case
            output_file = shared_test / "outputs" / "u26_learning" / "latest.json"
            output = json.loads(output_file.read_text(encoding="utf-8"))["payload"] if output_file.exists() else {}
            summary = {
                "pick_date": pick_date,
                "first_run": {"exit_code": code1, "status": receipt1.get("status"),
                              "coverage": receipt1.get("coverage")},
                "second_run": {"exit_code": code2, "status": receipt2.get("status"),
                               "coverage": receipt2.get("coverage")},
                "private_library": {
                    "exists": cases_file.exists(), "attempt_records": len(cases),
                    "unique_cases": len(latest),
                    "latest_cases": [{"symbol": x.get("symbol"), "pick_date": x.get("pick_date"),
                                      "outcome": x.get("outcome"), "matured": x.get("matured"),
                                      "last_available_day": x.get("last_available_day"),
                                      "evaluation_day": x.get("evaluation_day"),
                                      "ret_pct": x.get("ret_pct")} for x in latest.values()],
                },
                "public_summary": output,
                "isolation": {
                    "test_db": (units_data / "u26_learning" / "state.test.sqlite").exists(),
                    "production_db_absent": not (units_data / "u26_learning" / "state.sqlite").exists(),
                    "test_output": output_file.exists(),
                    "production_output_absent": not (shared / "outputs" / "u26_learning" / "latest.json").exists(),
                    "private_case_file_not_in_shared_pool": not (shared_test / "outputs" / "u26_learning" / "cases.jsonl").exists(),
                },
            }
            print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
            ok = (
                code1 == 0 and receipt1.get("status") == "success"
                and code2 == 0 and receipt2.get("status") == "success"
                and receipt2.get("coverage", {}).get("pending_retry", 0) >= 1
                and len(latest) == 2 and all(x.get("outcome") == "pending" for x in latest.values())
                and all(summary["isolation"].values())
            )
            return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
