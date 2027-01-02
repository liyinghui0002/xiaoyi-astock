"""U29 上市公司异常经营与重大风险早期观察单元。

首期只复用共享事实池和其他单元已公开的摘要，不重复采集、不读取其他单元私有库。
观察信号不等于财务造假认定；缺失数据保持 UNKNOWN/PARTIAL。
"""
from __future__ import annotations

from typing import Any

from core import facts, pool
from core.unit import UnitBase

SOURCE_UNITS = ("u10_announcement", "u12_risk_profile", "u13_fund_flow")
SOURCE_BOXES = ("watch", "pending", "candidate", "recommend")


def _as_items(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _source_items(record: dict[str, Any], source_unit: str) -> list[dict[str, Any]]:
    payload = record.get("payload") or {}
    if not isinstance(payload, dict):
        return []
    if source_unit == "u10_announcement":
        return _as_items(payload.get("symbols"))
    if source_unit == "u12_risk_profile":
        return _as_items(payload.get("high_risk"))
    if source_unit == "u13_fund_flow":
        items: list[dict[str, Any]] = []
        for key in ("watchlist", "signals", "alerts", "hot"):
            items.extend(_as_items(payload.get(key)))
        return items
    return []


def build_observations(source_records: dict[str, dict[str, Any]],
                       market_fact: dict[str, Any] | None = None) -> dict[str, list[dict[str, Any]]]:
    """Merge already-published public clues; no single clue is labeled fraud."""
    market_rows = (market_fact or {}).get("payload") or []
    market_by_symbol = {
        str(row.get("symbol")): row for row in market_rows
        if isinstance(row, dict) and row.get("symbol")
    } if isinstance(market_rows, list) else {}
    fact_ref = None
    if isinstance(market_fact, dict):
        fact_ref = {
            "kind": market_fact.get("kind", "market_all"),
            "data_date": market_fact.get("data_date", "UNKNOWN"),
            "collected_at": market_fact.get("collected_at", "UNKNOWN"),
        }

    grouped: dict[str, dict[str, Any]] = {}
    for source_unit in SOURCE_UNITS:
        record = source_records.get(source_unit)
        if not isinstance(record, dict):
            continue
        for item in _source_items(record, source_unit):
            symbol = str(item.get("symbol") or "").strip()
            if not symbol:
                continue
            row = grouped.setdefault(symbol, {
                "symbol": symbol, "name": str(item.get("name") or ""),
                "sources": [], "fresh_sources": [], "stale_sources": [], "unknown_sources": [], "signals": [], "categories": [],
            })
            if not row["name"]:
                row["name"] = str(item.get("name") or "")
            if source_unit not in row["sources"]:
                row["sources"].append(source_unit)
            record_date = record.get("data_date")
            reference_date = (market_fact or {}).get("data_date")
            if isinstance(record_date, str) and isinstance(reference_date, str):
                freshness_key = "fresh_sources" if record_date == reference_date else "stale_sources"
            else:
                freshness_key = "unknown_sources"
            if source_unit not in row[freshness_key]:
                row[freshness_key].append(source_unit)
            flags = item.get("flags") or item.get("categories") or item.get("signals") or []
            if isinstance(flags, str):
                flags = [flags]
            if isinstance(flags, list):
                for flag in flags:
                    if isinstance(flag, str) and flag.strip() and flag not in row["signals"]:
                        row["signals"].append(flag[:120])
            category = item.get("category")
            if isinstance(category, str) and category and category not in row["categories"]:
                row["categories"].append(category[:80])

    watch, pending = [], []
    for symbol, row in sorted(grouped.items()):
        market_row = market_by_symbol.get(symbol, {})
        name = row["name"] or str(market_row.get("name") or "")
        independent_sources = len(row["fresh_sources"])
        # Only same-data-date source outputs count as contemporaneous cross-unit evidence.
        # Two fresh publishers are a review-priority hint, never a fraud verdict or strategy gate.
        target_box = "watch" if independent_sources >= 2 else "pending"
        signals = row["signals"][:12]
        item = {
            "symbol": symbol, "name": name, "score": None,
            # U29是risk_only观察单元；此类型不是支持/反对某只股票的策略票。
            "reason_type": "cross_unit_early_risk_observation",
            "reason_id": "u29.cross_unit_early_risk_observation.v1",
            "reason": (
                f"同事实日期的独立公开来源{independent_sources}个；"
                f"过期来源{len(row['stale_sources'])}个、时间未知来源{len(row['unknown_sources'])}个；"
                f"线索：{'、'.join(signals[:5]) or '摘要字段不足，待回看原文'}。"
                "仅作早期观察，不构成造假或违法认定。"
            ),
            "evidence": {
                "fact_ref": fact_ref or {},
                "catalyst": "fresh:" + "；".join(row["fresh_sources"]) + "|stale:" + "；".join(row["stale_sources"]) + "|unknown:" + "；".join(row["unknown_sources"]),
                "market_stage": "cross_unit_public_clue",
                "price": market_row.get("price"),
            },
            "source_ids": row["sources"], "source_timestamp": "missing",
            "risks": signals[:8],
            "invalid_conditions": [
                "当前仅汇总既有公开摘要，尚未完成原始公告/财报/诉讼/债务逐项核验",
                "缺少来源或时间字段不代表没有风险；不得将采集时间冒充首次公开时间",
                "单一维度异常、低市盈率、亏损或股价异常均不能单独认定财务造假",
            ],
            "box": target_box,
        }
        (watch if target_box == "watch" else pending).append(item)
    return {"watch": watch, "pending": pending}


class U29EarlyRisk(UnitBase):
    u31_eligibility_class = "risk_only"
    unit_id = "u29_early_risk"
    name = "上市公司异常经营与重大风险早期观察"
    cycle = "daily"
    expected_phases = None
    rule_version = "v0.1.0"
    description = "复用U10/U12/U13公开摘要与U14公共事实，建立跨维度风险线索观察池；只提示不否决"
    default_params = {"source_units": list(SOURCE_UNITS), "max_items": 500}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        market_fact = facts.read_fact("market_all", mode=self.mode)
        records = {
            uid: (pool.read_output(uid, mode=self.mode) or {})
            for uid in self.params.get("source_units", SOURCE_UNITS)
            if uid in SOURCE_UNITS
        }
        boxes = build_observations(records, market_fact)
        limit = max(1, min(2000, int(self.params.get("max_items", 500))))
        boxes = {key: items[:limit] for key, items in boxes.items()}
        source_count = sum(1 for value in records.values() if value)
        coverage = {
            "source_units_expected": len(SOURCE_UNITS),
            "source_units_available": source_count,
            "watch_count": len(boxes["watch"]),
            "pending_count": len(boxes["pending"]),
            "market_fact_date": (market_fact or {}).get("data_date", "UNKNOWN"),
            "limitation": "首期只汇总既有公开摘要；财务报表质量、债务诉讼、股东行为与历史PIT指标尚待后续增量接入",
        }
        status = "success" if market_fact and source_count == len(SOURCE_UNITS) else "partial"
        return {
            "status": status, "boxes": boxes, "coverage": coverage,
            "publish": {
                "kind": "early_risk_watch", "watch": boxes["watch"],
                "pending": boxes["pending"],
                "fact_ref": {
                    "kind": (market_fact or {}).get("kind", "market_all"),
                    "data_date": (market_fact or {}).get("data_date", "UNKNOWN"),
                    "collected_at": (market_fact or {}).get("collected_at", "UNKNOWN"),
                },
                "coverage": coverage,
                "note": "观察优先级不等于违法认定；不否决其他单元业务结论",
            },
            "notes": {
                "independence": "U29只维护自己的观察结果，不读取其他单元私有SQLite",
                "learning": "U26通过既有公开输出历史入口收集U29 watch/pending案例",
                "not_a_gate": True,
            },
        }
