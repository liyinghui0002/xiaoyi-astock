"""U09 Candidate-T 非持仓做T候选单元（v2 重建版）。

- 候选来源：共享池中订阅单元的公开输出（subscribe_units 参数化，按需读取）+ 用户指定观察对象；
- 不读取/不修改 Position-T 私有持仓数据；
- 不以用户是否买入为运行前提，持续跟踪候选。
"""
from __future__ import annotations

from datetime import datetime
import json
from math import isfinite
from typing import Any

from core import facts, pool, sources
from core.unit import UnitBase


def _tick_window_observations(
    ticks: list[dict[str, Any]], intervals: tuple[int, ...] = (1, 3, 6)
) -> dict[str, dict[str, Any]]:
    """Describe recent price changes over observed minute-tick intervals only.

    These are retrospective intraday observations, not forward returns or trade signals.
    Invalid/incomplete tick sequences are marked unavailable rather than guessed.
    """
    normalized: list[dict[str, Any]] = []
    for tick in ticks:
        try:
            price = float(tick["price"])
            stamp = str(tick["time"]).strip()
        except (KeyError, TypeError, ValueError):
            return {str(n): {"status": "invalid_tick_data", "intervals": n} for n in intervals}
        if not isfinite(price) or price <= 0 or not stamp:
            return {str(n): {"status": "invalid_tick_data", "intervals": n} for n in intervals}
        parsed = None
        for time_format in ("%H:%M:%S", "%H:%M", "%H%M%S", "%H%M"):
            try:
                parsed = datetime.strptime(stamp, time_format)
                break
            except ValueError:
                continue
        if parsed is None:
            return {str(n): {"status": "invalid_tick_data", "intervals": n} for n in intervals}
        normalized.append({"price": price, "time": stamp,
                           "seconds": parsed.hour * 3600 + parsed.minute * 60 + parsed.second})

    # Reject unordered data; sorting would hide source-order defects and alter interval meaning.
    if any(a["seconds"] > b["seconds"] for a, b in zip(normalized, normalized[1:])):
        return {str(n): {"status": "invalid_tick_order", "intervals": n} for n in intervals}

    latest = normalized[-1] if normalized else None
    result: dict[str, dict[str, Any]] = {}
    for n in intervals:
        if latest is None or len(normalized) <= n:
            result[str(n)] = {"status": "insufficient_ticks", "intervals": n,
                              "available_ticks": len(normalized)}
            continue
        base = normalized[-(n + 1)]
        result[str(n)] = {
            "status": "observed",
            "intervals": n,
            "base_time": base["time"],
            "last_time": latest["time"],
            "base_price": round(base["price"], 4),
            "last_price": round(latest["price"], 4),
            "change_pct": round((latest["price"] / base["price"] - 1) * 100, 4),
            "interpretation": "retrospective_minute_tick_change_not_forward_return",
        }
    return result


def _minute_seconds(value: Any) -> int | None:
    stamp = str(value or "").strip()
    for fmt in ("%H:%M:%S", "%H:%M", "%H%M%S", "%H%M"):
        try:
            parsed = datetime.strptime(stamp, fmt)
            return parsed.hour * 3600 + parsed.minute * 60 + parsed.second
        except ValueError:
            continue
    return None


def _pending_forward_symbols(store: Any, data_date: str, run_id: str) -> list[str]:
    if not store:
        return []
    rows = store.query(
        "SELECT symbol,evidence_snapshot FROM events WHERE unit_id=? AND box='watch' "
        "AND run_id<>? ORDER BY id DESC LIMIT 1000",
        ("u09_candidate_t", run_id),
    )
    symbols = []
    seen = set()
    for row in rows:
        symbol = row["symbol"]
        if not symbol or symbol in seen:
            continue
        try:
            evidence = json.loads(row["evidence_snapshot"] or "{}")
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        intraday = evidence.get("intraday") or {}
        # Early research-only watch items have no minute baseline and cannot mature a forward label.
        if evidence.get("t_eligibility") == "not_eligible_yet":
            continue
        if not intraday.get("last_time") or intraday.get("last_price") is None:
            continue
        if (evidence.get("fact_ref") or {}).get("data_date") == data_date:
            symbols.append(symbol)
            seen.add(symbol)
    return symbols


def _forward_label_observations(store: Any, symbol: str, current_ticks: list[dict[str, Any]], data_date: str, run_id: str) -> list[dict[str, Any]]:
    if not store or not current_ticks:
        return []
    normalized = []
    for tick in current_ticks:
        try:
            seconds, price = _minute_seconds(tick.get("time")), float(tick.get("price"))
        except (TypeError, ValueError):
            return []
        if seconds is None or not isfinite(price) or price <= 0:
            return []
        normalized.append({"seconds": seconds, "time": tick.get("time"), "price": price})
    if any(a["seconds"] > b["seconds"] for a, b in zip(normalized, normalized[1:])):
        return []
    prior = store.query(
        "SELECT id,name,evidence_snapshot,run_id FROM events WHERE unit_id=? AND symbol=? "
        "AND box='watch' AND run_id<>? ORDER BY id DESC LIMIT 30",
        ("u09_candidate_t", symbol, run_id),
    )
    history = store.query(
        "SELECT evidence_snapshot FROM events WHERE unit_id=? AND symbol=? "
        "AND box='history' ORDER BY id DESC LIMIT 100", ("u09_candidate_t", symbol)
    )
    matured: dict[int, set[int]] = {}
    for row in history:
        try:
            ev = json.loads(row["evidence_snapshot"] or "{}")
            for source_id, intervals in (ev.get("matured_intervals_by_observation") or {}).items():
                matured.setdefault(int(source_id), set()).update(int(x) for x in intervals)
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
    labels = []
    for row in prior:
        try:
            evidence = json.loads(row["evidence_snapshot"] or "{}")
        except (TypeError, ValueError, json.JSONDecodeError):
            continue
        if (evidence.get("fact_ref") or {}).get("data_date") != data_date:
            continue
        intraday = evidence.get("intraday") or {}
        base_seconds = _minute_seconds(intraday.get("last_time"))
        try:
            base_price = float(intraday.get("last_price"))
        except (TypeError, ValueError):
            continue
        if base_seconds is None or not isfinite(base_price) or base_price <= 0:
            continue
        source_id = int(row["id"])
        new_labels = {}
        for interval in (1, 3, 6):
            if interval in matured.get(source_id, set()):
                continue
            future = next((x for x in normalized if x["seconds"] >= base_seconds + interval * 60), None)
            if future is None:
                continue
            elapsed = (future["seconds"] - base_seconds) / 60
            # Reject large gaps (notably the lunch break) rather than mislabel
            # the first post-gap tick as a 1/3/6-minute forward observation.
            if elapsed > interval + 1:
                continue
            new_labels[str(interval)] = {
                "status": "matured", "target_minutes": interval,
                "actual_elapsed_minutes": round(elapsed, 3),
                "base_time": intraday.get("last_time"), "forward_time": future["time"],
                "base_price": round(base_price, 4), "forward_price": round(future["price"], 4),
                "return_pct": round((future["price"] / base_price - 1) * 100, 4),
            }
        if new_labels:
            labels.append({
                "symbol": symbol, "name": row["name"] or symbol, "box": "history", "score": None,
                "reason": "追加记录既有U09观察的成熟前瞻分钟结果；不修改原观察",
                "evidence": {"label_type": "forward_minute_return",
                    "source_observation_event_id": source_id, "source_observation_run_id": row["run_id"],
                    "data_date": data_date, "forward_labels": new_labels,
                    "matured_intervals_by_observation": {str(source_id): [int(x) for x in new_labels]},
                    "label_run_id": run_id},
                "source_ids": [f"u09_event:{source_id}", "tencent_minute"],
                "source_timestamp": "missing", "risks": ["前瞻回标受分钟源缺口与实际采样间隔影响"],
                "invalid_conditions": ["跨交易日或分钟序列异常时不生成该日标签"],
            })
        # Use the latest valid same-day observation for this symbol; a newer
        # research-only event without intraday data is skipped above.
        break
    return labels


def _intraday(sym: str) -> dict[str, Any] | None:
    try:
        m = sources.tencent_minute(sym)
    except sources.FetchError:
        return None
    ticks = m.get("ticks") or []
    if not ticks:
        return None
    prices = [t["price"] for t in ticks]
    last = ticks[-1]
    avg = None
    if last.get("cum_amount") and last.get("cum_volume"):
        avg = round(last["cum_amount"] / (last["cum_volume"] * 100), 3)
    return {"day_high": max(prices), "day_low": min(prices), "vwap": avg,
            "last_time": last["time"], "last_price": last["price"], "ticks": ticks,
            "bars_5m": sources.aggregate_intraday_bars(ticks, 5),
            "bars_30m": sources.aggregate_intraday_bars(ticks, 30),
            "bar_time_basis": "provider_time_only; market_all.data_date_attached_by_consumer",
            "window_observations": _tick_window_observations(ticks)}


def _write_shared_bar_fact(mode: str, data_date: str, market_fact_ref: dict[str, Any],
                           rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Publish candidate 5m/30m bars as an append-only shared fact, never as a signal."""
    if not rows:
        return None
    return facts.write_fact(
        "intraday_bars", rows,
        quality={
            "status": "ok", "source": "tencent_minute",
            "intervals_minutes": [5, 30], "symbol_count": len(rows),
            "source_time_precision": "time_only",
            "market_fact_version": market_fact_ref.get("fact_version"),
            "note": "bars are observed provider-time OHLC; date is attached from market_all",
        },
        source_timestamp="missing", data_date=data_date, mode=mode,
    )


class U09CandidateT(UnitBase):
    unit_id = "u09_candidate_t"
    name = "Candidate-T 非持仓做T候选单元"
    cycle = "intraday"
    expected_phases = None
    rule_version = "v2.1.1"
    description = "非持仓候选与潜在领涨对象的做T适配评估与持续跟踪（不依赖用户持仓）"
    default_params = {
        "subscribe_units": ["u01_leader", "u02_second_leader", "u03_old_leader",
                            "u04_ambush", "u06_demon_radar", "u07_omission_scan"],
        "max_items": 10, "min_amount": 3e8, "min_amplitude": 3.0, "min_change_pct": 1.0,
        "recommend_min": 70.0, "candidate_min": 55.0,
    }
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all，请先运行 u14_market_feed"}}
        rows = {s["symbol"]: s for s in fact["payload"]}
        fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"], "collected_at": fact["collected_at"],
                    "fact_id": fact.get("fact_id"), "fact_version": fact.get("fact_version"),
                    "source_timestamp": fact.get("source_timestamp", "missing")}

        # ---- 候选来源：订阅单元的公开输出（只读）+ 原始来源标签 ----
        candidates: dict[str, dict[str, Any]] = {}
        source_coverage = {"fresh": [], "missing": [], "stale": []}
        for uid in p["subscribe_units"]:
            rec = pool.read_output(uid, mode=self.mode)
            if not rec:
                source_coverage["missing"].append(uid)
                continue
            if rec.get("data_date") != fact.get("data_date"):
                source_coverage["stale"].append({"unit_id": uid, "data_date": rec.get("data_date"),
                                                 "market_data_date": fact.get("data_date")})
                continue
            source_coverage["fresh"].append(uid)
            payload = rec.get("payload") or {}
            for box in ("recommend", "candidate", "watch"):
                for it in payload.get(box) or []:
                    if not isinstance(it, dict):
                        continue
                    sym = it.get("symbol")
                    if not sym:
                        continue
                    ref = {"unit_id": uid, "box": box}
                    if sym not in candidates:
                        candidates[sym] = {"from_unit": uid, "from_box": box,
                                           "source_refs": [ref], "name": it.get("name") or sym}
                    else:
                        candidates[sym]["source_refs"].append(ref)
                        if candidates[sym]["from_box"] == "watch" and box in ("recommend", "candidate"):
                            candidates[sym]["from_unit"] = uid
                            candidates[sym]["from_box"] = box
        if not candidates:
            pending_symbols = _pending_forward_symbols(ctx.get("store"), fact["data_date"], ctx.get("run_id", ""))
            labels = []
            source_fail = 0
            bar_rows = []
            for symbol in pending_symbols:
                prof = _intraday(symbol)
                if not prof:
                    source_fail += 1
                    continue
                ticks = prof.pop("ticks", [])
                labels.extend(_forward_label_observations(
                    ctx.get("store"), symbol, ticks, fact["data_date"], ctx.get("run_id", "")
                ))
                if prof.get("bars_5m") or prof.get("bars_30m"):
                    bar_rows.append({"symbol": symbol, "data_date": fact["data_date"],
                                     "source": "tencent_minute", "source_time_precision": "time_only",
                                     "bars_5m": prof.get("bars_5m", []), "bars_30m": prof.get("bars_30m", []),
                                     "market_fact_ref": fact_ref})
            bar_fact_ref = _write_shared_bar_fact(self.mode, fact["data_date"], fact_ref, bar_rows)
            coverage = {
                "candidates_in": 0, "source_coverage": source_coverage, "fact_date": fact["data_date"],
                "forward_label_symbols_checked": len(pending_symbols),
                "forward_label_source_fail": source_fail,
                "forward_label_events": len(labels),
                "forward_labels_matured": sum(len(x["evidence"]["forward_labels"]) for x in labels),
                "shared_bar_fact_symbols": len(bar_rows),
                "shared_bar_fact_version": (bar_fact_ref or {}).get("fact_version"),
            }
            if labels:
                return {"status": "success", "boxes": {"history": labels}, "coverage": coverage,
                        "publish": {"shared_bar_fact_ref": bar_fact_ref} if bar_fact_ref else {},
                        "notes": {"reason": "当前无新候选；已独立回标此前同日Candidate-T观察"}}
            if bar_fact_ref:
                return {"status": "success", "boxes": {}, "coverage": coverage,
                        "publish": {"shared_bar_fact_ref": bar_fact_ref},
                        "notes": {"reason": "当前无新候选；已继续采集历史观察的共享5m/30m bars"}}
            return {"status": "skipped", "boxes": {}, "coverage": coverage,
                    "notes": {"reason": "当前无新候选，且此前同日观察尚无可成熟的后续分钟结果"}}

        # ---- 宽入口研究观察 + 做T适配评估 ----
        raw, watch, cand, rec_out, minute_fail = [], [], [], [], 0
        bar_profile_symbols = bars_5m_count = bars_30m_count = 0
        forward_labels = []
        shared_bar_rows = []
        research_watch = []
        scored = []
        for sym, meta in candidates.items():
            s = rows.get(sym)
            if not s:
                reasons = ["not_in_current_market_snapshot"]
                research_watch.append({
                    "symbol": sym, "name": meta.get("name", sym), "score": None,
                    "reason": "策略观察样本暂未出现在当前全市场快照，保留研究观察，不进行做T评估",
                    "evidence": {"from_unit": meta["from_unit"], "from_box": meta["from_box"],
                                 "source_refs": meta["source_refs"], "t_eligibility": "not_eligible_yet",
                                 "eligibility_reasons": reasons, "fact_ref": fact_ref},
                    "source_ids": [f"pool:{x['unit_id']}" for x in meta["source_refs"]] + ["fact:market_all"],
                    "risks": ["当前快照未匹配，可能为停牌、数据缺口或标的代码口径差异"],
                    "invalid_conditions": ["后续全市场快照仍无法匹配时需复核标的状态"],
                })
                continue
            amp = (s["high"] - s["low"]) / s["prev_close"] * 100 if s["prev_close"] else 0
            reasons = []
            if s["change_pct"] < p["min_change_pct"]:
                reasons.append("change_below_intraday_t_threshold")
            if s["amount"] < p["min_amount"]:
                reasons.append("amount_below_intraday_t_threshold")
            if amp < p["min_amplitude"]:
                reasons.append("amplitude_below_intraday_t_threshold")
            if reasons:
                research_watch.append({
                    "symbol": sym, "name": s.get("name") or sym, "score": None,
                    "reason": "保留策略早期观察样本；当前尚未达到日内做T适配条件：" + "、".join(reasons),
                    "evidence": {"from_unit": meta["from_unit"], "from_box": meta["from_box"],
                                 "source_refs": meta["source_refs"], "t_eligibility": "not_eligible_yet",
                                 "eligibility_reasons": reasons, "change_pct": s["change_pct"],
                                 "amount": s["amount"], "amplitude_pct": round(amp, 2),
                                 "fact_ref": fact_ref},
                    "source_ids": [f"pool:{x['unit_id']}" for x in meta["source_refs"]] + ["fact:market_all"],
                    "risks": ["研究观察不代表当前具备做T流动性或振幅条件"],
                    "invalid_conditions": ["策略原始观察假设被后续行情证伪"],
                })
                continue
            scored.append((amp, s, meta))
        scored.sort(key=lambda x: (x[1]["amount"], x[0]), reverse=True)
        scored = scored[: p["max_items"]]
        watch.extend(research_watch)

        for amp, s, meta in scored:
            prof = _intraday(s["symbol"])
            current_ticks = (prof or {}).pop("ticks", [])
            if prof:
                forward_labels.extend(_forward_label_observations(
                    ctx.get("store"), s["symbol"], current_ticks, fact["data_date"], ctx.get("run_id", "")
                ))
            if not prof:
                minute_fail += 1
            else:
                bars_5m = prof.get("bars_5m") or []
                bars_30m = prof.get("bars_30m") or []
                bars_5m_count += len(bars_5m)
                bars_30m_count += len(bars_30m)
                if bars_5m or bars_30m:
                    bar_profile_symbols += 1
                    shared_bar_rows.append({
                        "symbol": s["symbol"], "name": s["name"], "data_date": fact["data_date"],
                        "source": "tencent_minute", "source_time_precision": "time_only",
                        "bars_5m": bars_5m, "bars_30m": bars_30m,
                        "market_fact_ref": fact_ref,
                    })
            avg = (prof or {}).get("vwap") or s["price"]
            day_low = (prof or {}).get("day_low") or s["low"]
            day_high = (prof or {}).get("day_high") or s["high"]
            score = round(min(100, 30 + min(amp, 12) * 3 + min(s["amount"] / 2e9, 1) * 25
                              + min(s["turnover"] / 20, 1) * 15), 1)
            item = {
                "symbol": s["symbol"], "name": s["name"], "score": score,
                "reason": (f"来自{meta['from_unit']}({meta['from_box']})；涨{s['change_pct']}%、振幅{amp:.1f}%、"
                           f"成交额{round(s['amount'] / 1e8, 2)}亿；支撑{day_low}/压力{day_high}，分时均价{avg}"),
                "evidence": {"from_unit": meta["from_unit"], "from_box": meta["from_box"],
                             "source_refs": meta["source_refs"], "t_eligibility": "eligible",
                             "change_pct": s["change_pct"], "amplitude_pct": round(amp, 2),
                             "amount": round(s["amount"] / 1e8, 2), "turnover": s["turnover"],
                             "intraday": prof,
                             "minute_window_observations": (prof or {}).get("window_observations", {}),
                             "low_buy_ref": round(max(day_low, avg * 0.99), 3),
                             "high_sell_ref": round(max(day_high, avg * 1.015), 3),
                             "liquidity_ok": s["amount"] >= 5e8, "fact_ref": fact_ref},
                "source_ids": [f"pool:{x['unit_id']}" for x in meta["source_refs"]] + ["fact:market_all", "tencent_minute"],
                "source_timestamp": sources.quote_source_timestamp(s),
                "risks": ["非持仓标的做T需注意T+1与隔夜风险", "高波动可能双向大幅波动"],
                "invalid_conditions": ["跌破日内支撑且量能放大", "冲高回落跌破分时均价", "成交额显著萎缩"],
            }
            raw.append({**item, "box": "raw"})
            watch.append({**item})
            if score >= p["recommend_min"]:
                rec_out.append(item)
            elif score >= p["candidate_min"]:
                cand.append(item)

        shared_bar_fact_ref = _write_shared_bar_fact(
            self.mode, fact["data_date"], fact_ref, shared_bar_rows
        )
        coverage = {"candidates_in": len(candidates), "evaluated": len(scored),
                    "t_eligible": len(scored), "research_watch": len(research_watch),
                    "not_in_market_snapshot": sum(1 for x in research_watch
                                                  if "not_in_current_market_snapshot" in
                                                  x.get("evidence", {}).get("eligibility_reasons", [])),
                    "minute_fail": minute_fail,
                    "bar_profile_symbols": bar_profile_symbols,
                    "bars_5m_count": bars_5m_count, "bars_30m_count": bars_30m_count,
                    "forward_label_events": len(forward_labels),
                    "forward_labels_matured": sum(len(x["evidence"]["forward_labels"]) for x in forward_labels),
                    "bar_time_precision": "time_only; market_all.data_date_attached_by_consumer",
                    "shared_bar_fact_symbols": len(shared_bar_rows),
                    "shared_bar_fact_version": (shared_bar_fact_ref or {}).get("fact_version"),
                    "fact_date": fact["data_date"],
                    "source_coverage": source_coverage,
                    "subscribe_units": p["subscribe_units"]}
        compact_watch = [{
            "symbol": i["symbol"], "name": i["name"], "score": i.get("score"),
            "t_eligibility": i.get("evidence", {}).get("t_eligibility", "eligible"),
            "eligibility_reasons": i.get("evidence", {}).get("eligibility_reasons", []),
            "from_unit": i.get("evidence", {}).get("from_unit"),
            "from_box": i.get("evidence", {}).get("from_box"),
        } for i in watch]
        return {
            "status": "success" if scored or research_watch else "skipped",
            "boxes": {"raw": raw, "watch": watch, "candidate": cand, "recommend": rec_out,
                      **({"history": forward_labels} if forward_labels else {})},
            "coverage": coverage,
            "publish": {"kind": "candidate_t",
                        "recommend": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in rec_out],
                        "candidate": [{"symbol": i["symbol"], "name": i["name"], "score": i["score"]} for i in cand],
                        "watch": compact_watch,
                        "fact_ref": fact_ref,
                        **({"shared_bar_fact_ref": shared_bar_fact_ref} if shared_bar_fact_ref else {})},
            "notes": {"note": "早期策略观察先保留；只有达到日内条件才做T评估；5m/30m bars另行写入共享事实池；不读取/修改Position-T私有持仓数据"},
        }
