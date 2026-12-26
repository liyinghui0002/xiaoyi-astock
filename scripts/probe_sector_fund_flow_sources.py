#!/usr/bin/env python3
"""Read-only same-session Eastmoney vs THS sector-flow direction probe.

This is a research comparison only. Provider definitions are not assumed
equivalent; amounts are not summed and no production fact is written.
"""
from __future__ import annotations

import json
import math
import time
from datetime import datetime
from zoneinfo import ZoneInfo

import akshare as ak
from core.sector_fund_flow import (
    eastmoney_sector_fund_flow_boards,
    eastmoney_sector_fund_flow_history,
    ths_sector_fund_flow_snapshot,
)

BEIJING = ZoneInfo("Asia/Shanghai")


def _number(value):
    try:
        number = float(str(value).replace(",", "").replace("%", "").strip())
    except (TypeError, ValueError):
        return None
    if not math.isfinite(number):
        return None
    return number


def _find(row, names):
    for name in names:
        if name in row:
            return row[name]
    return None


def _sign(value):
    if value is None:
        return None
    return 1 if value > 0 else (-1 if value < 0 else 0)


def _retry(label, operation, attempts=3):
    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            return operation()
        except Exception as exc:
            last_error = exc
            print(f"SECTOR_FLOW_RETRY label={label} attempt={attempt}/{attempts} error={type(exc).__name__}")
            if attempt < attempts:
                time.sleep(2 ** attempt)
    raise RuntimeError(f"SECTOR_FLOW_RETRIES_EXHAUSTED:{label}:{type(last_error).__name__}") from last_error


def probe_kind(kind: str, ths_frame, collected_at: str) -> dict:
    if ths_frame is None or ths_frame.empty:
        raise RuntimeError(f"THS_EMPTY:{kind}")
    print(f"THS_SOURCE_OK kind={kind} rows={len(ths_frame)} columns={list(ths_frame.columns)}")
    ths_rows = ths_frame.to_dict(orient="records")
    ths_by_name = {}
    for row in ths_rows:
        name = str(_find(row, ("行业", "概念", "板块名称", "名称")) or "").strip()
        net = _number(_find(row, ("净额", "净流入", "净流入额", "主力净流入")))
        if name and net is not None:
            ths_by_name[name] = {"net_native": net, "sign": _sign(net)}

    try:
        east_boards = _retry(
            f"eastmoney_board_list_{kind}",
            lambda: eastmoney_sector_fund_flow_boards(kind, page_size=100, max_pages=20),
        )
    except Exception as exc:
        return {
            "kind": kind,
            "collected_at": collected_at,
            "ths_rows": len(ths_rows),
            "ths_sample": [
                {"name": name, **values}
                for name, values in list(ths_by_name.items())[:10]
            ],
            "eastmoney_status": "unavailable",
            "board_list_coverage": "unverified_dynamic_rank_pagination",
            "eastmoney_error": type(exc).__name__,
            "exact_name_matches": 0,
            "sign_agreement_count": None,
            "direction_agreement_rate": None,
            "source_time": "unknown",
            "pit_eligible": False,
            "limitation": "THS current ranking was reachable; Eastmoney board dictionary returned transient/provider HTTP errors. Board-list coverage is unverified; no cross-source agreement is claimed.",
        }
    if not east_boards:
        raise RuntimeError(f"EASTMONEY_NO_BOARDS:{kind}")
    comparisons = []
    failures = []
    for board in east_boards[:10]:
        try:
            history = _retry(
                f"eastmoney_history_{kind}_{board['board_code']}",
                lambda: eastmoney_sector_fund_flow_history(
                    kind, board["board_code"], limit=30, board_name=board["board_name"]
                ),
            )
            if not history:
                failures.append({"board": board["board_name"], "reason": "empty_history"})
                continue
            latest = history[-1]
            east_net = _number(latest.get("main_net"))
            ths = ths_by_name.get(board["board_name"])
            if ths is None or east_net is None:
                continue
            comparisons.append({
                "board_name": board["board_name"],
                "board_code": board["board_code"],
                "eastmoney_data_date": latest.get("data_date"),
                "eastmoney_main_net_cny": east_net,
                "ths_net_native_100m_cny": ths["net_native"],
                "eastmoney_sign": _sign(east_net),
                "ths_sign": ths["sign"],
                "sign_match": _sign(east_net) == ths["sign"],
                "definitions_equivalent": False,
            })
        except Exception as exc:
            failures.append({"board": board.get("board_name"), "reason": type(exc).__name__})
    matches = [row for row in comparisons if row["sign_match"] is not None]
    agree = sum(1 for row in matches if row["sign_match"])
    return {
        "kind": kind,
        "collected_at": collected_at,
        "ths_rows": len(ths_rows),
        "eastmoney_status": "ok",
        "board_list_coverage": "unverified_dynamic_rank_pagination",
        "eastmoney_board_rows_returned": len(east_boards),
        "exact_name_matches": len(comparisons),
        "sign_agreement_count": agree,
        "sign_disagreement_count": len(matches) - agree,
        "direction_agreement_rate": (agree / len(matches)) if matches else None,
        "comparisons": comparisons,
        "failures": failures,
        "source_time": "unknown",
        "pit_eligible": False,
        "limitation": "THS current ranking and Eastmoney order-size-classification estimate are different vendor definitions; direction-only comparison is diagnostic, not equivalent-flow reconciliation. Eastmoney sorts pages by dynamic f62 flow rank, so full-board pagination coverage is unverified; only the first-ten exploratory sample is compared.",
    }


def main():
    collected_at = datetime.now(BEIJING).isoformat()
    industry = ak.stock_fund_flow_industry_ths()
    concept = ak.stock_fund_flow_concept_ths()
    periods = ("即时", "3日排行", "5日排行", "10日排行", "20日排行")
    multi_period = {}
    for kind in ("industry", "concept"):
        fetcher = getattr(ak, f"stock_fund_flow_{kind}_ths")
        multi_period[kind] = {}
        for period in periods:
            rows = ths_sector_fund_flow_snapshot(
                kind, period=period, collected_at=collected_at
            )
            multi_period[kind][period] = {
                "rows": len(rows),
                "top_sample": [
                    {
                        "name": row["board_name"],
                        "net_amount_native_100m_cny": row["net_amount_native"],
                        "net_amount_cny": row["net_amount"],
                    }
                    for row in rows[:5]
                ],
                "source_available_at": None if all(row["source_available_at"] is None for row in rows) else "unexpected",
                "data_date": None if all(row["data_date"] is None for row in rows) else "unexpected",
                "pit_guard_verified": all(row["pit_eligible"] is False for row in rows),
                "pit_eligible": any(row["pit_eligible"] for row in rows),
                "provider_snapshot_only": all(
                    row["data_date"] is None and row["source_available_at"] is None
                    for row in rows
                ),
                "window_days": rows[0]["window_days"] if rows else None,
            }
    result = {
        "provider_versions": {"akshare": ak.__version__},
        "collected_at": collected_at,
        "industry": probe_kind("industry", industry, collected_at),
        "concept": probe_kind("concept", concept, collected_at),
        "multi_period": multi_period,
    }
    print("SECTOR_FLOW_SECOND_SOURCE_PROBE " + json.dumps(result, ensure_ascii=False, sort_keys=True))
    print("SECTOR_FLOW_LIMITATION source_available_at remains unknown; THS current snapshots do not establish a historical daily series or PIT publication time.")


if __name__ == "__main__":
    main()
