"""U10 公告/公司事件/政策情报单元（v2 重建版）。"""
from __future__ import annotations

import json
from typing import Any

from core import facts, pool, sources
from core.clock import now_iso
from core.event_lifecycle import normalize_bulletin_event
from core.unit import UnitBase

KEYWORDS = {
    "业绩": ["业绩", "预增", "预减", "年报", "半年报", "季报", "扭亏", "亏损"],
    "监管": ["问询", "关注函", "监管", "立案", "处罚", "警示", "停牌", "核查", "退市", "风险提示"],
    "股权": ["减持", "增持", "回购", "质押", "解禁", "控制权", "股权转让", "要约"],
    "经营": ["中标", "合同", "订单", "投资", "收购", "重组", "发行", "产能", "扩产", "合作"],
    "分红": ["分红", "派息", "利润分配", "股息"],
}




def _prior_event_first_seen(store: Any) -> dict[tuple[str, str, str], str]:
    """Recover first-seen time per stable event/version from this unit's own history."""
    if store is None:
        return {}
    first_seen: dict[tuple[str, str, str], str] = {}
    try:
        rows = store.query(
            "SELECT symbol,evidence_snapshot FROM events "
            "WHERE unit_id=? AND box='raw' ORDER BY id DESC LIMIT 5000",
            ("u10_announcement",),
        )
    except Exception:  # noqa: BLE001 - history lookup is optional, never blocks current intake
        return first_seen
    for row in rows:
        try:
            evidence = json.loads(row["evidence_snapshot"] or "{}")
        except (KeyError, TypeError, ValueError, json.JSONDecodeError):
            continue
        symbol = str(row.get("symbol") or "")
        for event in evidence.get("event_records") or []:
            if not isinstance(event, dict):
                continue
            key = (symbol, str(event.get("event_id") or ""), str(event.get("event_version") or ""))
            stamp = event.get("available_at") or event.get("first_observed_at")
            if all(key) and stamp:
                stamp = str(stamp)
                if key not in first_seen or stamp < first_seen[key]:
                    first_seen[key] = stamp
    return first_seen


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
    rule_version = "v2.0.1"
    description = "收集上市公司公告与公司事件证据（原文链接、分类），只提供证据不做策略否决"
    default_params = {"from_pool_units": ["u01_leader", "u02_second_leader", "u03_old_leader",
                                          "u04_ambush", "u06_demon_radar", "u07_omission_scan"],
                      "top_n_fallback": 8, "max_per_symbol": 8, "max_symbols": 12}
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode) or {}
        rows = {s["symbol"]: s for s in (fact.get("payload") or [])}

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
        retrieved_at = now_iso()  # 本轮观察时间；不冒充公告实际披露时间
        prior_event_times = _prior_event_first_seen(ctx.get("store"))
        for sym in watch_syms:
            code = sym[-6:]
            try:
                items = sources.bulletins(code, limit=p["max_per_symbol"])
                ok += 1
            except sources.FetchError:
                fail += 1
                continue
            if not items:
                continue
            total_items += len(items)
            event_records = []
            for item in items:
                current_event = normalize_bulletin_event(sym, item, retrieved_at)
                key = (sym, current_event["event_id"], current_event["event_version"])
                event_records.append(normalize_bulletin_event(
                    sym, item, retrieved_at, first_observed_at=prior_event_times.get(key)
                ))
            cats = sorted({_classify(i["title"]) for i in items})
            risk_titles = [i["title"] for i in items
                          if _classify(i["title"]) in ("监管", "股权")
                          and any(k in i["title"] for k in ("减持", "立案", "问询", "风险"))]
            s = rows.get(sym, {})
            ev = {"bulletins": items, "event_records": event_records,
                  "categories": cats, "from": source_note,
                  "retrieved_at": retrieved_at,
                  "price": s.get("price"), "fact_ref": {"kind": "market_all", "data_date": fact.get("data_date")}}
            item = {
                "symbol": sym, "name": s.get("name", ""), "score": None,
                "reason": f"抓到{len(items)}条公告，分类：{'/'.join(cats)}",
                "evidence": ev, "source_ids": ["sina_bulletin"],
                "source_timestamp": "missing",  # 源端未提供披露时间，禁止伪造
                "retrieved_at": retrieved_at,  # 本系统采集时间，与披露时间严格区分
                "risks": risk_titles[:3],
                "invalid_conditions": ["分类为关键词自动识别，可能不准；以公告原文为准"],
            }
            raw.append({**item, "box": "raw"})
            pending.append({**item})
            if risk_titles:
                risk.append({**item})

        coverage = {"symbols": len(watch_syms), "fetch_ok": ok, "fetch_fail": fail,
                    "bulletins_total": total_items, "fact_date": fact.get("data_date"),
                    "retrieved_at": retrieved_at,
                    "limitation": "公告披露时间未从源端取得；retrieved_at仅表示本系统采集时间"}
        return {"status": "success" if ok else "partial",
                "boxes": {"raw": raw, "pending": pending, "risk": risk},
                "coverage": coverage,
                "publish": {"kind": "announcement",
                            "symbols": [{"symbol": i["symbol"], "name": i["name"],
                                         "categories": i["evidence"]["categories"],
                                         "retrieved_at": i.get("retrieved_at"),
                                         "bulletins": [{"event_id": event.get("event_id"),
                                                        "event_version": event.get("event_version"),
                                                        "title": b.get("title"), "url": b.get("url"),
                                                        "publish_date": b.get("publish_date", "missing"),
                                                        "published_date_precision": event.get("published_date_precision"),
                                                        "available_at": event.get("available_at"),
                                                        "event_status": event.get("event_status"),
                                                        "verification_status": event.get("verification_status"),
                                                        "category": _classify(b.get("title") or "")}
                                                       for b, event in zip(
                                                           (i["evidence"].get("bulletins") or [])[:5],
                                                           (i["evidence"].get("event_records") or [])[:5]
                                                       )]}
                                        for i in raw],
                            "fact_ref": {"kind": "market_all", "data_date": fact.get("data_date")}},
                "notes": {"source": source_note}}
