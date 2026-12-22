"""U08 real Tencent minute connectivity using a synthetic private-position fixture."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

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
    with tempfile.TemporaryDirectory(prefix="xiaoyi-u08-live-") as tmp:
        root = Path(tmp)
        data = root / "data"
        units_data = data / "units"
        shared = data / "shared_pool"
        shared_test = data / "shared_pool-test"
        logs = data / "logs"
        with (
            __import__("unittest.mock", fromlist=["patch"]).patch.object(config, "ROOT", root),
            __import__("unittest.mock", fromlist=["patch"]).patch.object(config, "DATA", data),
            __import__("unittest.mock", fromlist=["patch"]).patch.object(config, "UNITS_DATA", units_data),
            __import__("unittest.mock", fromlist=["patch"]).patch.object(config, "POOL", shared),
            __import__("unittest.mock", fromlist=["patch"]).patch.object(config, "POOL_TEST", shared_test),
            __import__("unittest.mock", fromlist=["patch"]).patch.object(config, "LOGS", logs),
            __import__("unittest.mock", fromlist=["patch"]).patch.object(facts, "POOL_TEST", shared_test),
            __import__("unittest.mock", fromlist=["patch"]).patch.object(pool, "POOL_TEST", shared_test),
        ):
            config.ensure_dirs()
            feed_code, feed = run_cli(["run", "u14_market_feed", "--test"])
            if feed_code != 0 or feed.get("status") != "success":
                print(json.dumps({"stage": "u14", "receipt": feed}, ensure_ascii=False, indent=2))
                return 2
            position_dir = units_data / "u08_position_t"
            position_dir.mkdir(parents=True, exist_ok=True)
            fixture = [{"symbol": "sh600000", "name": "浦发银行", "cost": 10.0,
                        "qty": 100, "available": 100}]
            (position_dir / "positions.json").write_text(
                json.dumps(fixture, ensure_ascii=False), encoding="utf-8")
            code, receipt = run_cli(["run", "u08_position_t", "--test"])
            output_file = shared_test / "outputs" / "u08_position_t" / "latest.json"
            output = json.loads(output_file.read_text(encoding="utf-8"))["payload"] if output_file.exists() else {}
            report = {
                "u14": {"status": feed.get("status"), "market_rows": feed.get("coverage", {}).get("market_rows")},
                "u08": {"exit_code": code, "status": receipt.get("status"),
                        "coverage": receipt.get("coverage"),
                        "published_to_pool": receipt.get("published_to_pool")},
                "synthetic_position_only": (position_dir / "positions.json").exists(),
                "public_output_redacted": "cost" not in json.dumps(output, ensure_ascii=False)
                    and "qty" not in json.dumps(output, ensure_ascii=False)
                    and "available" not in json.dumps(output, ensure_ascii=False),
                "isolation": {
                    "test_db": (position_dir / "state.test.sqlite").exists(),
                    "production_db_absent": not (position_dir / "state.sqlite").exists(),
                    "test_output": output_file.exists(),
                    "production_output_absent": not (shared / "outputs" / "u08_position_t" / "latest.json").exists(),
                },
            }
            print(json.dumps(report, ensure_ascii=False, indent=2, default=str))
            ok = (code == 0 and receipt.get("status") == "success"
                  and receipt.get("coverage", {}).get("positions") == 1
                  and receipt.get("coverage", {}).get("minute_fail") == 0
                  and report["public_output_redacted"] and all(report["isolation"].values()))
            return 0 if ok else 3


if __name__ == "__main__":
    raise SystemExit(main())
