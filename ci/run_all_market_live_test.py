"""Full public-unit live-market smoke test in isolated test mode.

U08 is intentionally excluded: its real positions are private user data and must never
be loaded on a public GitHub runner. Every other registered unit is exercised against
a real U14 market_all snapshot and its actual public data sources where applicable.
"""
from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core import facts  # noqa: E402
from core.pool import POOL_TEST  # noqa: E402
from registry import UNITS  # noqa: E402
from ci.restore_market_universe import restore_market_universe  # noqa: E402

PRIVATE = {"u08_position_t"}


def run(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=ROOT, text=True, capture_output=True, check=False)


def market_fact_summary(market: dict, row_count: int) -> dict:
    """Expose source metadata from the fact's quality contract without inventing timestamps."""
    quality = market.get("quality") or {}
    return {
        "data_date": market.get("data_date"),
        "collected_at": market.get("collected_at"),
        "source_timestamp": market.get("source_timestamp", "missing"),
        "source": quality.get("source", market.get("source")),
        "quality_status": quality.get("status", "unknown"),
        "market_count_reported": quality.get("market_count_reported"),
        "reconciliation_gap": quality.get("reconciliation_gap"),
        "pages_ok": quality.get("pages_ok"),
        "pages_fail": quality.get("pages_fail"),
        "failed_pages": quality.get("failed_pages", []),
        "tencent_fallback_batches": quality.get("tencent_fallback_batches"),

        "sina_rows": quality.get("sina_rows"),
        "tencent_fallback_rows": quality.get("tencent_fallback_rows", 0),
        "fallback_baseline_date": quality.get("fallback_baseline_date"),
        "source_time_audit": quality.get("source_time_audit"),
        "rows": row_count,
    }


def source_time_audit_summary(market: dict, row_count: int) -> dict:
    quality = market.get("quality") or {}
    audit = quality.get("source_time_audit")
    if not isinstance(audit, dict):
        return {"ok": False, "status": "missing_audit", "rows": row_count}
    counts = {key: int(audit.get(key, 0) or 0)
              for key in ("full_datetime", "time_only", "missing")}
    by_source = audit.get("by_source") or {}
    source_totals = {
        source: sum(int(values.get(key, 0) or 0)
                    for key in ("full_datetime", "time_only", "missing"))
        for source, values in by_source.items()
    }
    ok = sum(counts.values()) == row_count and sum(source_totals.values()) == row_count
    return {"ok": ok, "status": "verified" if ok else "count_mismatch",
            "rows": row_count, "counts": counts, "by_source": by_source,
            "source_rows_total": sum(source_totals.values())}


def _bar_series_issues(bars: list, interval: int, symbol: str) -> list[str]:
    issues = []
    previous = None
    for index, bar in enumerate(bars):
        if not isinstance(bar, dict):
            issues.append(f"bar_not_object:{symbol}:{interval}:{index}")
            previous = None
            continue
        if bar.get("interval_minutes") != interval:
            issues.append(f"bar_interval:{symbol}:{interval}:{index}")
        coverage = bar.get("coverage_status")
        observed = bar.get("observed_minute_count")
        expected = bar.get("expected_minute_count")
        if coverage not in ("observed", "partial") or expected != interval:
            issues.append(f"bar_coverage_schema:{symbol}:{interval}:{index}")
        try:
            observed = int(observed)
        except (TypeError, ValueError):
            observed = -1
        if observed < 0 or observed > interval:
            issues.append(f"bar_observed_minutes:{symbol}:{interval}:{index}")
        if coverage == "observed" and observed != interval:
            issues.append(f"bar_false_complete:{symbol}:{interval}:{index}")
        if coverage == "partial" and observed >= interval:
            issues.append(f"bar_false_partial:{symbol}:{interval}:{index}")
        try:
            bucket = int(str(bar.get("bucket_start", "")).split(":")[0]) * 60 + int(
                str(bar.get("bucket_start", "")).split(":")[1]
            )
        except (IndexError, TypeError, ValueError):
            bucket = None
            issues.append(f"bar_bucket_time:{symbol}:{interval}:{index}")
        for prefix in ("volume", "amount"):
            status = bar.get(f"{prefix}_delta_status")
            value = bar.get(f"{prefix}_delta")
            if status == "observed":
                if value is None or coverage != "observed" or previous is None:
                    issues.append(f"bar_unjustified_{prefix}_delta:{symbol}:{interval}:{index}")
                elif previous.get("coverage_status") != "observed":
                    issues.append(f"bar_delta_after_partial:{symbol}:{interval}:{index}")
                elif bucket is None or previous.get("_bucket") is None or bucket - previous["_bucket"] != interval:
                    issues.append(f"bar_delta_nonadjacent:{symbol}:{interval}:{index}")
            elif value is not None:
                issues.append(f"bar_unlabelled_{prefix}_delta:{symbol}:{interval}:{index}")
        current = dict(bar)
        current["_bucket"] = bucket
        previous = current
    return issues


def u09_shared_bar_fact_audit(receipt: dict, market: dict) -> dict:
    coverage = receipt.get("coverage") or {}
    expected = int(coverage.get("bar_profile_symbols",
                                coverage.get("shared_bar_fact_symbols", 0)) or 0)
    if expected <= 0:
        return {"ok": True, "status": "not_exercised", "expected_symbols": 0}
    bar_fact = facts.read_fact("intraday_bars", mode="test")
    if not bar_fact:
        return {"ok": False, "status": "missing_fact", "expected_symbols": expected}
    payload = bar_fact.get("payload") or []
    quality = bar_fact.get("quality") or {}
    symbols = [row.get("symbol") for row in payload if isinstance(row, dict)]
    malformed = []
    for row in payload:
        if not isinstance(row, dict):
            malformed.append("non_object_row")
            continue
        if row.get("data_date") != market.get("data_date"):
            malformed.append(f"data_date:{row.get('symbol')}")
        ref = row.get("market_fact_ref") or {}
        if ref.get("fact_version") != market.get("fact_version"):
            malformed.append(f"market_fact_version:{row.get('symbol')}")
        if row.get("source_time_precision") != "time_only":
            malformed.append(f"source_time_precision:{row.get('symbol')}")
        if not isinstance(row.get("bars_5m"), list) or not isinstance(row.get("bars_30m"), list):
            malformed.append(f"bar_arrays:{row.get('symbol')}")
        if not (row.get("bars_5m") or row.get("bars_30m")):
            malformed.append(f"empty_bars:{row.get('symbol')}")
        else:
            malformed.extend(_bar_series_issues(row.get("bars_5m") or [], 5, row.get("symbol", "unknown")))
            malformed.extend(_bar_series_issues(row.get("bars_30m") or [], 30, row.get("symbol", "unknown")))
    unique_symbols = len(set(symbols))
    ok = (
        len(payload) == expected and unique_symbols == expected
        and bar_fact.get("data_date") == market.get("data_date")
        and quality.get("market_fact_version") == market.get("fact_version")
        and not malformed
    )
    return {
        "ok": ok, "status": "verified" if ok else "mismatch",
        "expected_symbols": expected, "fact_symbols": len(payload),
        "unique_symbols": unique_symbols, "fact_data_date": bar_fact.get("data_date"),
        "market_fact_version": market.get("fact_version"),
        "bar_fact_market_version": quality.get("market_fact_version"),
        "malformed": malformed,
        "bars_5m_count": sum(len(x.get("bars_5m") or []) for x in payload if isinstance(x, dict)),
        "bars_30m_count": sum(len(x.get("bars_30m") or []) for x in payload if isinstance(x, dict)),
    }


def market_quality_issues(market: dict, row_count: int) -> list[dict]:
    """A full-market acceptance run must not pass on an unverified partial snapshot."""
    quality = market.get("quality") or {}
    issues = []
    if quality.get("status") != "ok":
        issues.append({"reason": "market_quality_not_ok", "status": quality.get("status", "unknown")})
    total = quality.get("market_count_reported")
    if total is None:
        issues.append({"reason": "market_count_unavailable"})
    else:
        try:
            total = int(total)
        except (TypeError, ValueError):
            issues.append({"reason": "market_count_invalid", "value": total})
            total = None
    gap = quality.get("reconciliation_gap")
    if gap is None and total is not None:
        issues.append({"reason": "market_reconciliation_gap_unavailable"})
    elif gap is not None:
        try:
            if abs(int(gap)) > 5:
                issues.append({"reason": "market_reconciliation_gap", "gap": int(gap)})
        except (TypeError, ValueError):
            issues.append({"reason": "market_reconciliation_gap_invalid", "value": gap})
    if total is not None and abs(row_count - total) > 5:
        issues.append({"reason": "market_row_count_mismatch", "rows": row_count, "reported": total})
    return issues


def market_fact_version_audit(receipts: list[dict], market: dict) -> dict:
    """Require all consumers in this full acceptance pass to use the one U14 snapshot."""
    latest_version = market.get("fact_version")
    by_version: dict[str, list[str]] = {}
    missing_versions = []
    for receipt in receipts:
        uid = receipt.get("unit_id", "unknown")
        # U14 is the producer and may have read a prior snapshot before publishing
        # the current one; it is not a downstream consumer for this comparison.
        if uid == "u14_market_feed":
            continue
        for fact in receipt.get("consumed_facts") or []:
            if fact.get("kind") != "market_all":
                continue
            version = fact.get("fact_version")
            if not version:
                missing_versions.append(uid)
                continue
            by_version.setdefault(str(version), []).append(uid)
    versions = sorted(by_version)
    mismatched_units = sorted({
        uid for version, units in by_version.items()
        if latest_version and version != latest_version
        for uid in units
    })
    ok = bool(latest_version) and not missing_versions and len(versions) <= 1 and not mismatched_units
    return {
        "ok": ok,
        "latest_market_fact_version": latest_version,
        "consumed_market_fact_versions": {
            version: sorted(units) for version, units in by_version.items()
        },
        "unique_consumed_versions": len(versions),
        "missing_fact_version_units": sorted(set(missing_versions)),
        "units_not_using_latest_snapshot": mismatched_units,
    }


def u09_minute_window_summary(receipt: dict, root: Path = ROOT) -> dict:
    """Read back U09's private event evidence for the actual isolated live run.

    A skipped/no-candidate U09 is not a failure. When U09 evaluated watch items,
    every persisted watch event must carry the 1/3/6 interval observations.
    """
    written = receipt.get("written") or {}
    expected_watch = int(written.get("watch", 0) or 0)
    if receipt.get("status") != "success" or expected_watch <= 0:
        return {"required": False, "ok": True, "status": "not_exercised",
                "expected_watch": expected_watch}

    db_path = root / "data" / "units" / "u09_candidate_t" / "state.test.sqlite"
    if not db_path.exists():
        return {"required": True, "ok": False, "error": "u09_test_db_missing",
                "expected_watch": expected_watch}

    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        rows = conn.execute(
            "SELECT evidence_snapshot FROM events "
            "WHERE unit_id=? AND box='watch' AND run_id=? ORDER BY id",
            ("u09_candidate_t", receipt.get("run_id")),
        ).fetchall()
    finally:
        conn.close()

    allowed = {"observed", "insufficient_ticks", "invalid_tick_data", "invalid_tick_order"}
    counts = {n: {} for n in ("1", "3", "6")}
    missing = 0
    invalid = 0
    source_unavailable = 0
    research_rows = 0
    eligible_rows = 0
    for (snapshot,) in rows:
        try:
            evidence = json.loads(snapshot or "{}")
        except (TypeError, ValueError):
            missing += 1
            continue
        if evidence.get("t_eligibility") == "not_eligible_yet":
            if not evidence.get("eligibility_reasons"):
                invalid += 1
            research_rows += 1
            continue
        if evidence.get("t_eligibility") != "eligible":
            invalid += 1
            continue
        eligible_rows += 1
        if "intraday" not in evidence:
            missing += 1
            continue
        if evidence.get("intraday") is None:
            source_unavailable += 1
            continue
        if not isinstance(evidence.get("intraday"), dict):
            invalid += 1
            continue
        windows = evidence.get("minute_window_observations")
        if not isinstance(windows, dict):
            missing += 1
            continue
        for interval in ("1", "3", "6"):
            item = windows.get(interval)
            status = item.get("status") if isinstance(item, dict) else None
            if status not in allowed:
                invalid += 1
                continue
            counts[interval][status] = counts[interval].get(status, 0) + 1

    minute_fail = int((receipt.get("coverage") or {}).get("minute_fail", 0) or 0)
    observed_rows = eligible_rows - source_unavailable
    data_quality_failures = sum(
        counts[n].get("invalid_tick_data", 0) + counts[n].get("invalid_tick_order", 0)
        for n in ("1", "3", "6")
    )
    ok = (
        len(rows) == expected_watch
        and research_rows == int((receipt.get("coverage") or {}).get("research_watch", 0) or 0)
        and eligible_rows == int((receipt.get("coverage") or {}).get("t_eligible", 0) or 0)
        and missing == 0
        and invalid == 0
        and source_unavailable == minute_fail
        and all(sum(counts[n].values()) == observed_rows for n in ("1", "3", "6"))
    )
    return {
        "required": True, "ok": ok, "data_quality_ok": data_quality_failures == 0,
        "data_quality_failures": data_quality_failures,
        "expected_watch": expected_watch, "event_rows": len(rows),
        "source_unavailable": source_unavailable, "minute_fail": minute_fail,
        "research_watch_rows": research_rows, "eligible_rows": eligible_rows,
        "missing_window_evidence": missing, "invalid_window_status": invalid,
        "interval_status_counts": counts,
    }


def output_lineage_audit(receipts: list[dict], root: Path = ROOT) -> dict:
    """Verify actual shared-output lineage for this exact isolated run."""
    missing_receipt_fields = []
    malformed_consumed_refs = []
    consumed_output_refs = 0
    for receipt in receipts:
        uid = receipt.get("unit_id", "unknown")
        refs = receipt.get("consumed_outputs")
        if not isinstance(refs, list):
            missing_receipt_fields.append(uid)
            continue
        consumed_output_refs += len(refs)
        for ref in refs:
            if not isinstance(ref, dict) or not ref.get("output_id") or "payload" in ref:
                malformed_consumed_refs.append(uid)

    checked_outputs = []
    missing_output_files = []
    mismatched_run_ids = []
    untracked_outputs = []
    malformed_lineage = []
    for receipt in receipts:
        if not receipt.get("published_to_pool"):
            continue
        uid = receipt.get("unit_id")
        path = root / "data" / "shared_pool-test" / "outputs" / str(uid) / "latest.json"
        if not path.exists():
            missing_output_files.append(uid)
            continue
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            malformed_lineage.append(uid)
            continue
        if record.get("run_id") != receipt.get("run_id"):
            mismatched_run_ids.append(uid)
        lineage = record.get("lineage")
        if not isinstance(lineage, dict) or lineage.get("status") != "tracked":
            untracked_outputs.append(uid)
            continue
        if not isinstance(lineage.get("consumed_facts"), list) or not isinstance(
            lineage.get("consumed_outputs"), list
        ):
            malformed_lineage.append(uid)
            continue
        if any(not isinstance(x, dict) or "payload" in x for x in lineage["consumed_outputs"]):
            malformed_lineage.append(uid)
            continue
        checked_outputs.append(uid)

    ok = not any((missing_receipt_fields, malformed_consumed_refs, missing_output_files,
                  mismatched_run_ids, untracked_outputs, malformed_lineage))
    return {
        "ok": ok,
        "receipts_missing_consumed_outputs": missing_receipt_fields,
        "malformed_consumed_output_refs": malformed_consumed_refs,
        "published_outputs_expected": sum(1 for x in receipts if x.get("published_to_pool")),
        "published_outputs_lineage_checked": len(checked_outputs),
        "consumed_output_refs": consumed_output_refs,
        "missing_output_files": missing_output_files,
        "mismatched_output_run_ids": mismatched_run_ids,
        "untracked_published_outputs": untracked_outputs,
        "malformed_output_lineage": malformed_lineage,
    }


def main() -> int:
    expected = set(UNITS) - PRIVATE
    # Restore only the latest verified public market symbol universe. Never restore
    # unit state databases or shared business outputs into this isolated runner.
    restore_market_universe(POOL_TEST)
    # GROUPS["all"] starts with U14 exactly once, then runs all consumers against
    # that same market_all fact version. Do not prime U14 separately: a second feed
    # would overwrite the snapshot after early consumers had already read the first.

    # Exercise every public unit through the existing independent runner.
    # --force only bypasses phase gates in this isolated test run; no production DB/pool
    # and no trade/order endpoints are used.
    grouped = run([sys.executable, "ci/run_group.py", "--group", "all", "--mode", "test", "--force"])
    print(f"=== {len(expected)} public units ===")
    print(grouped.stdout)
    if grouped.returncode != 0:
        print(grouped.stderr)
        return 4

    # Read back the single U14 snapshot produced at the head of GROUPS["all"].
    market = facts.read_fact("market_all", mode="test") or {}
    rows = market.get("payload") or []
    market_quality_problems = market_quality_issues(market, len(rows))
    if len(rows) < 1000:
        # Do not let a failed base collector suppress the other independent units.
        # The runner continues each unit independently; overall acceptance still
        # fails through market_quality_issues below.
        print(json.dumps({"warning": "real market_all missing or too small; continuing independent units",
                          "rows": len(rows), "fact": market.get("kind")},
                         ensure_ascii=False, default=str))

    receipt_files = sorted((ROOT / "data" / "logs").glob("ci_all_*.json"))
    if not receipt_files:
        print("missing ci_all receipt")
        return 5
    summary = json.loads(receipt_files[-1].read_text(encoding="utf-8"))
    receipts = summary.get("receipts") or []
    by_id = {x.get("unit_id"): x for x in receipts}
    u09_windows = u09_minute_window_summary(by_id.get("u09_candidate_t") or {})
    lineage_audit = output_lineage_audit(receipts)
    market_version_audit = market_fact_version_audit(receipts, market)
    source_time_audit = source_time_audit_summary(market, len(rows))
    u09_bar_audit = u09_shared_bar_fact_audit(by_id.get("u09_candidate_t") or {}, market)
    seen = set(by_id)
    missing = sorted(expected - seen)
    unexpected = sorted(seen - expected)
    failed = [{"unit_id": x.get("unit_id"), "status": x.get("status"),
               "error": x.get("error"), "reason": x.get("reason")}
              for x in receipts if x.get("status") == "failed"]
    status_counts = {}
    for x in receipts:
        status_counts[x.get("status", "unknown")] = status_counts.get(x.get("status", "unknown"), 0) + 1

    production_dbs = sorted(str(p.relative_to(ROOT)) for p in
                            (ROOT / "data" / "units").glob("*/state.sqlite"))
    production_outputs = sorted(str(p.relative_to(ROOT)) for p in
                                (ROOT / "data" / "shared_pool" / "outputs").glob("*/latest.json"))
    report = {
        "group_status": summary.get("status"),
        "mode": summary.get("mode"),
        "trade_day": summary.get("trade_day"),
        "phase": summary.get("phase"),
        "real_market_fact": market_fact_summary(market, len(rows)),
        "market_quality_issues": market_quality_problems,
        "source_time_audit": source_time_audit,
        "public_units_expected": len(expected),
        "public_units_seen": len(seen),
        "private_u08_excluded": PRIVATE.issubset(UNITS)
            and not (PRIVATE & by_id.keys())
            and len(expected) == len(UNITS) - len(PRIVATE),
        "status_counts": status_counts,
        "u09_minute_windows": u09_windows,
        "u09_shared_bar_fact_audit": u09_bar_audit,
        "shared_output_lineage": lineage_audit,
        "market_fact_version_audit": market_version_audit,
        "missing_units": missing,
        "unexpected_units": unexpected,
        "failed_units": failed,
        "receipts": receipts,
        "isolation": {
            "production_state_dbs": production_dbs,
            "production_shared_outputs": production_outputs,
            "test_shared_pool_exists": (ROOT / "data" / "shared_pool-test").exists(),
        },
    }
    print("=== MACHINE-READABLE SUMMARY ===")
    print(json.dumps(report, ensure_ascii=False, indent=2, default=str))

    ok = (
        len(seen) == len(expected) and not missing and not unexpected and not failed
        and not market_quality_problems
        and report["private_u08_excluded"]
        and not production_dbs and not production_outputs
        and report["isolation"]["test_shared_pool_exists"]
        and (not u09_windows["required"] or u09_windows["ok"])
        and lineage_audit["ok"]
        and market_version_audit["ok"]
        and source_time_audit["ok"]
        and u09_bar_audit["ok"]
    )
    return 0 if ok else 6


if __name__ == "__main__":
    raise SystemExit(main())
