"""Build U27 brief from real U14/U15/U11/U12/U19 outputs in an isolated test workspace."""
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
    with tempfile.TemporaryDirectory(prefix="xiaoyi-u27-live-") as tmp:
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
            results = {}
            for unit_id in ("u14_market_feed", "u15_global_review", "u11_theme_sentiment", "u12_risk_profile"):
                code, receipt = run_cli(["run", unit_id, "--test"])
                results[unit_id] = {"exit_code": code, "status": receipt.get("status"),
                                    "published": receipt.get("published_to_pool"),
                                    "coverage": receipt.get("coverage")}
                if code != 0 or receipt.get("status") not in ("success", "partial"):
                    print(json.dumps({"failed_unit": unit_id, "results": results}, ensure_ascii=False, indent=2))
                    return 2

            market = facts.read_fact("market_all", mode="test") or {}
            rows = {x.get("symbol"): x for x in (market.get("payload") or []) if x.get("symbol")}
            chosen = [rows[s] for s in ("sh600000", "sz000001") if s in rows]
            if len(chosen) < 2:
                chosen = [x for x in (market.get("payload") or []) if x.get("symbol") and x.get("name")][:2]
            if len(chosen) < 2:
                print(json.dumps({"error": "真实market_all不足两只候选", "results": results}, ensure_ascii=False, indent=2))
                return 2
            first, second = chosen[:2]
            pool.publish(
                "u01_leader",
                {"recommend": [{"symbol": first["symbol"], "name": first.get("name"), "score": 88,
                                "reason": "synthetic test candidate; not a formal recommendation"}],
                 "candidate": []},
                mode="test", rule_version="fixture", run_id="fixture-u01",
            )
            pool.publish(
                "u02_second_leader",
                {"recommend": [], "candidate": [{"symbol": second["symbol"], "name": second.get("name"),
                                "score": 76, "reason": "synthetic test candidate; not a formal recommendation"}]},
                mode="test", rule_version="fixture", run_id="fixture-u02",
            )
            code19, receipt19 = run_cli(["run", "u19_double_check", "--test"])
            results["u19_double_check"] = {"exit_code": code19, "status": receipt19.get("status"),
                                           "published": receipt19.get("published_to_pool"),
                                           "coverage": receipt19.get("coverage")}
            if code19 != 0 or receipt19.get("status") != "success":
                print(json.dumps({"failed_unit": "u19_double_check", "results": results}, ensure_ascii=False, indent=2))
                return 2

            code23, receipt23 = run_cli(["run", "u23_daily_review", "--test"])
            results["u23_daily_review"] = {"exit_code": code23, "status": receipt23.get("status"),
                                           "published": receipt23.get("published_to_pool"),
                                           "coverage": receipt23.get("coverage")}
            if code23 != 0 or receipt23.get("status") != "success":
                print(json.dumps({"failed_unit": "u23_daily_review", "results": results}, ensure_ascii=False, indent=2))
                return 2

            # Deliberate private sentinel: U27 must not include this unit in the public brief.
            pool.publish(
                "u08_position_t",
                {"private_holdings": [{"symbol": "sh999999", "shares": 999999,
                                       "account": "PRIVATE_SENTINEL_DO_NOT_EXPORT"}]},
                mode="test", rule_version="fixture", run_id="fixture-u08-private",
            )
            code27, receipt27 = run_cli(["run", "u27_display", "--test"])
            report = root / "reports" / f"daily_brief_{receipt27.get('coverage', {}).get('day')}.md"
            report_text = report.read_text(encoding="utf-8") if report.exists() else ""
            summary = {
                "upstream_results": results,
                "u27": {"exit_code": code27, "status": receipt27.get("status"),
                        "coverage": receipt27.get("coverage"),
                        "published_to_pool": receipt27.get("published_to_pool"),
                        "selfcheck_ok": (receipt27.get("selfcheck") or {}).get("ok"),
                        "report_exists": report.exists(),
                        "report_chars": len(report_text),
                        "includes_real_global_review": "外部市场" in report_text,
                        "includes_real_theme_section": "题材热度" in report_text,
                        "includes_real_risk_section": "风险提示" in report_text,
                        "includes_real_double_check": "二次复核" in report_text,
                        "includes_daily_review": "每日复盘" in report_text,
                        "private_u08_excluded": "PRIVATE_SENTINEL_DO_NOT_EXPORT" not in report_text
                            and "sh999999" not in report_text and "u08_position_t" not in report_text},
                "isolation": {
                    "u14_test_db": (units_data / "u14_market_feed" / "state.test.sqlite").exists(),
                    "u15_test_db": (units_data / "u15_global_review" / "state.test.sqlite").exists(),
                    "u11_test_db": (units_data / "u11_theme_sentiment" / "state.test.sqlite").exists(),
                    "u12_test_db": (units_data / "u12_risk_profile" / "state.test.sqlite").exists(),
                    "u19_test_db": (units_data / "u19_double_check" / "state.test.sqlite").exists(),
                    "u23_test_db": (units_data / "u23_daily_review" / "state.test.sqlite").exists(),
                    "u27_test_db": (units_data / "u27_display" / "state.test.sqlite").exists(),
                    "u27_production_db_absent": not (units_data / "u27_display" / "state.sqlite").exists(),
                    "u27_test_output": (shared_test / "outputs" / "u27_display" / "latest.json").exists(),
                    "u27_production_output_absent": not (shared / "outputs" / "u27_display" / "latest.json").exists(),
                },
            }
            print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
            ok = (
                code27 == 0 and receipt27.get("status") == "success"
                and receipt27.get("published_to_pool") and summary["u27"]["selfcheck_ok"]
                and summary["u27"]["coverage"].get("units_in_brief", 0) >= 5
                and summary["u27"]["private_u08_excluded"]
                and all(summary["isolation"].values())
            )
            return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
