"""Run U15 against live public global-index sources in isolated test mode."""
from __future__ import annotations

import contextlib
import io
import json
import sqlite3
import tempfile
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import cli
import core.config as config
import core.facts as facts
import core.pool as pool


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="xiaoyi-u15-live-") as tmp:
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
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = cli.main(["run", "u15_global_review", "--test"])
            raw = stdout.getvalue()
            try:
                receipt = json.loads(raw)
            except json.JSONDecodeError:
                print(raw)
                raise

            unit_dir = units_data / "u15_global_review"
            output_file = shared_test / "outputs" / "u15_global_review" / "latest.json"
            published = json.loads(output_file.read_text(encoding="utf-8"))["payload"] if output_file.exists() else {}
            indices = published.get("indices") or []
            db = sqlite3.connect(unit_dir / "state.test.sqlite") if (unit_dir / "state.test.sqlite").exists() else None
            try:
                event_rows = db.execute("SELECT symbol, name, source_timestamp, evidence_snapshot FROM events WHERE run_id=? AND box='watch' ORDER BY id", (receipt.get("run_id"),)).fetchall() if db else []
            finally:
                if db:
                    db.close()
            persisted_sources = []
            for symbol, name, source_timestamp, evidence_snapshot in event_rows:
                try:
                    evidence = json.loads(evidence_snapshot or "{}")
                except json.JSONDecodeError:
                    evidence = {}
                persisted_sources.append({"symbol": symbol, "name": name, "source_timestamp": source_timestamp, "market": evidence.get("market"), "change_pct": evidence.get("chg_pct")})
            summary = {
                "mode": receipt.get("mode"),
                "status": receipt.get("status"),
                "run_id": receipt.get("run_id"),
                "coverage": receipt.get("coverage"),
                "notes": receipt.get("notes"),
                "published_to_pool": receipt.get("published_to_pool"),
                "selfcheck_ok": (receipt.get("selfcheck") or {}).get("ok"),
                "tone": published.get("tone"),
                "indices": indices,
                "index_count": len(indices),
                "persisted_source_timestamps": persisted_sources,
                "test_db_exists": (unit_dir / "state.test.sqlite").exists(),
                "production_db_absent": not (unit_dir / "state.sqlite").exists(),
                "test_output_exists": output_file.exists(),
                "production_output_absent": not (shared / "outputs" / "u15_global_review" / "latest.json").exists(),
                "exit_code": code,
            }
            print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
            ok = (
                code == 0 and receipt.get("mode") == "test"
                and receipt.get("status") == "success"
                and receipt.get("published_to_pool")
                and summary["selfcheck_ok"] and len(indices) > 0
                and summary["test_db_exists"] and summary["production_db_absent"]
                and summary["test_output_exists"] and summary["production_output_absent"]
            )
            return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
