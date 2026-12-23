"""U10 公告/公司事件/政策情报单元（v2 重建版）。"""
from __future__ import annotations

from typing import Any

from core import facts, pool, sources
from core.unit import UnitBase

KEYWORDS = {
    "业绩": ["业绩", "预增", "预减", "年报", "半年报", "季报", "扭亏", "亏损"],
    "监管": ["问询", "关注函", "监管", "立案", "处罚", "警示", "停牌", "核查", "退市", "风险提示"],
    "股权": ["减持", "增持", "回购", "质押", "解禁", "控制权", "股权转让", "要约"],
    "经营": ["中标", "合同", "订单", "投资", "收购", "重组", "发行", "产能", "扩产", "合作"],
    "分红": ["分红", "派息", "利润分配", "股息"],
}


def _classify(title: str) -> str:
    for cat, kws in KEYWORDS.items():
        if any(k in title for k in kws):
            return cat
    return "其他"


class U10Announcement(UnitBase):
    unit_id = "u10_announcement"
    name = "公告/公司事件/政策情报单元"
    cycle = "daily"
    expected_phases = None
    rule_version = "v2.0.0"
    description = "收集上市公司公告与公司事件证据（原文链接、分类），只提供证据不做策略否决"
    default_params = {"from_pool_units": ["u01_leader", "u02_second_leader", "u03_old_leader",
                                          "u04_ambush", "u06_demon_radar", "u07_omission_scan"],
                      "top_n_fallback": 8, "max_per_symbol": 8, "max_symbols": 12}
    uses_facts = ("market_all", "historical_bulletins")

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode) or {}
        rows = {s["symbol"]: s for s in (fact.get("payload") or [])}
        historical_fact = facts.read_fact("historical_bulletins", mode=self.mode)
        historical_items = {
            item["symbol"]: item.get("items") or []
            for item in (historical_fact or {}).get("payload") or []
            if item.get("symbol")
        }
        historical_missing: list[str] = []

        # 关注对象：优先取池中各单元公开推荐/候选（只读）
        watch_syms: list[str] = []
        for uid in p["from_pool_units"]:
            rec = pool.read_output(uid, mode=self.mode)
            payload = (rec or {}).get("payload") or {}
            for box in ("recommend", "candidate"):
                for it in payload.get(box) or []:
                    if it.get("symbol") and it["symbol"] not in watch_syms:
                        watch_syms.append(it["symbol"])
        source_note = "pool:recommend/candidate"
        if not watch_syms:  # 回退：按成交额前列
            ranked = sorted((fact.get("payload") or []), key=lambda s: s["amount"], reverse=True)
            watch_syms = [s["symbol"] for s in ranked[: p["top_n_fallback"]]]
            source_note = "fallback:top_amount（池中暂无候选）"
        watch_syms = watch_syms[: p["max_symbols"]]

        raw, pending, risk = [], [], []
        ok = fail = total_items = 0
        for sym in watch_syms:
            code = sym[-6:]
            if historical_fact is not None:
                if sym not in historical_items:
                    fail += 1
                    historical_missing.append(sym)
                    continue
                items = historical_items[sym][:p["max_per_symbol"]]
                ok += 1
            else:
                try:
                    items = sources.bulletins(code, limit=p["max_per_symbol"])
                    ok += 1
                except sources.FetchError:
                    fail += 1
                    continue
            if not items:
                continue
            total_items += len(items)
            cats = sorted({_classify(i["title"]) for i in items})
            risk_titles = [i["title"] for i in items
                          if _classify(i["title"]) in ("监管", "股权")
                          and any(k in i["title"] for k in ("减持", "立案", "问询", "风险"))]
            s = rows.get(sym, {})
            ev = {"bulletins": items, "categories": cats, "from": source_note,
                  "price": s.get("price"), "fact_ref": {"kind": "market_all", "data_date": fact.get("data_date")},
                  "historical_bulletins_ref": ({"kind": "historical_bulletins",
                                                "data_date": historical_fact.get("data_date")}
                                               if historical_fact else None)}
            item = {
                "symbol": sym, "name": s.get("name", ""), "score": None,
                "reason": f"抓到{len(items)}条公告，分类：{'/'.join(cats)}",
                "evidence": ev, "source_ids": (["fact:historical_bulletins"] if historical_fact else ["sina_bulletin"]),
                "source_timestamp": str(max((i.get("published_at") for i in items if i.get("published_at")), default="missing")),  # 不以采集日冒充披露时间
                "risks": risk_titles[:3],
                "invalid_conditions": ["分类为关键词自动识别，可能不准；以公告原文为准"],
            }
            raw.append({**item, "box": "raw"})
            pending.append({**item})
            if risk_titles:
                risk.append({**item})

        coverage = {"symbols": len(watch_syms), "fetch_ok": ok, "fetch_fail": fail,
                    "bulletins_total": total_items, "fact_date": fact.get("data_date"),
                    "historical_evidence_mode": historical_fact is not None,
                    "historical_missing_symbols": historical_missing,
                    "limitation": "公告列表页未提供可核验披露时间时，source_timestamp=missing；采集时间由运行回执单独记录"}
        return {"status": "success" if ok and not fail else "partial",
                "boxes": {"raw": raw, "pending": pending, "risk": risk},
                "coverage": coverage,
                "publish": {"kind": "announcement",
                            "symbols": [{"symbol": i["symbol"], "name": i["name"],
                                         "categories": i["evidence"]["categories"]} for i in raw],
                            "fact_ref": {"kind": "market_all", "data_date": fact.get("data_date")}},
                "notes": {"source": source_note}}
