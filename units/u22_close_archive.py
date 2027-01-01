"""U22 收盘归档与当日复盘单元（v2 重建版）。

当日证据归档：盘点当日共享池全部事实与各单元公开输出，写当日归档清单；
自身不产生新推荐。归档目录 = facts 的日期分片 + outputs 最新索引快照（本单元私有副本）。
"""
from __future__ import annotations

from typing import Any

from core import facts, pool
from core.clock import today_str
from core.unit import UnitBase


_COUNT_BOX_KEYS = ("observations", "symbols", "active", "confirmed", "signals",
                  "watchlist", "hot", "alerts", "high_risk", "gaps", "indices")


def _counted_items(payload: dict[str, Any]) -> int:
    """仅对真正的序列型字段计数。

    E-165：部分单元（如 u23_daily_review）会把 "confirmed"/"doubted" 等
    键发布为 int 计数（语义是“确认了 N 只”而非条目列表）。旧实现
    `len(payload.get(...) or ...)` 会把首个真值直接 len()，遇到 int 即
    TypeError 崩溃。这里只接受 list/tuple/dict/str 且非空，与旧 `or` 链
    的“首个真值”语义保持一致。计数型字段不计入条目数。
    """
    for key in _COUNT_BOX_KEYS:
        value = payload.get(key)
        if isinstance(value, (list, tuple, dict, str)) and value:
            return len(value)
    return 0


class U22CloseArchive(UnitBase):
    u31_eligibility_class = "support_only"
    unit_id = "u22_close_archive"
    name = "收盘归档与当日复盘单元"
    cycle = "close"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "当日证据归档与回放索引：公共事实清单 + 各单元公开输出快照（私有副本）"
    default_params = {}
    uses_facts = ()

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        day = (ctx["replay"].as_of[:10] if ctx.get("replay") is not None else today_str())
        # 1) 当日公共事实清单（池内 facts 目录已有日期分片，本身可回放）
        fact_kinds = ("market_all", "boards_concept", "boards_industry")
        facts_index = {}
        for k in fact_kinds:
            f = facts.read_fact(k, mode=self.mode)
            if f:
                facts_index[k] = {"data_date": f["data_date"], "collected_at": f["collected_at"]}
        if not facts_index:
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"facts": 0},
                    "notes": {"reason": "共享池当日无公共事实，请先运行 u14_market_feed"}}

        # 2) 各单元公开输出快照（归档为私有副本，供回放）
        outputs = pool.read_all_outputs(mode=self.mode)
        archive = []
        raw = []
        for uid, rec in outputs.items():
            if uid == self.unit_id:
                continue
            payload = rec.get("payload") or {}
            n_rec = len(payload.get("recommend") or [])
            n_cand = len(payload.get("candidate") or [])
            n_obs = _counted_items(payload)
            kind = payload.get("kind", "-")
            archive.append({"unit": uid, "kind": kind, "recommend": n_rec, "candidate": n_cand,
                            "other_items": n_obs, "ts": rec.get("published_at")})
            raw.append({"symbol": f"OUT:{uid}", "name": kind, "score": None,
                        "reason": f"{uid} 当日公开输出：recommend {n_rec} / candidate {n_cand} / 其他 {n_obs}",
                        "evidence": {"unit": uid, "kind": kind, "recommend": n_rec, "candidate": n_cand,
                                     "published_at": rec.get("published_at")},
                        "source_ids": [f"pool:{uid}"], "source_timestamp": str(rec.get("published_at") or day),
                        "risks": [], "invalid_conditions": []})

        item = {
            "symbol": "DAY:" + day, "name": f"{day} 当日归档", "score": None,
            "reason": (f"公共事实 {len(facts_index)} 类已按日期分片可回放；"
                       f"单元公开输出 {len(archive)} 份已归档私有副本"),
            "evidence": {"facts_index": facts_index, "outputs": archive, "day": day},
            "source_ids": ["pool:outputs", "pool:facts"], "source_timestamp": day,
            "risks": ["归档为当日快照；原始证据以池内 facts 日期分片为准"],
            "invalid_conditions": [],
        }
        coverage = {"day": day, "facts_kinds": len(facts_index), "outputs_archived": len(archive),
                    "fact_dates": sorted({v["data_date"] for v in facts_index.values()})}
        return {"status": "success",
                "boxes": {"raw": raw + [{**item, "box": "raw"}], "watch": [{**item}]},
                "coverage": coverage,
                "publish": {"kind": "close_archive", "day": day,
                            "facts": list(facts_index), "units_published": len(archive)},
                "notes": {"day": day, "note": "归档完成；facts 可回放，outputs 有私有副本"}}
