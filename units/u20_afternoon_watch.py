"""U20 午后动态观察单元（目标日分钟窗口与独立观察名单版）。"""
from __future__ import annotations

from typing import Any

from core import facts, pool, sources
from core.clock import now_sh, today_str, trading_phase
from core.unit import UnitBase


class U20AfternoonWatch(UnitBase):
    unit_id = "u20_afternoon_watch"
    name = "午后动态观察单元"
    cycle = "afternoon"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "按目标日午后分钟窗口观察量能占比与午盘后价格变化"
    default_params = {
        "from_units": ["u01_leader", "u02_second_leader", "u06_demon_radar"],
        "watch_symbols": [], "max_symbols": 10, "afternoon_vol_ratio": 0.4, "rise_from_noon": 1.0,
    }
    uses_facts = ("market_all",)

    def _own_active_symbols(self, limit: int) -> list[str]:
        try:
            rows = self.store.query(
                "SELECT DISTINCT symbol FROM events WHERE unit_id=? "
                "AND box NOT IN ('runlog','rulever') ORDER BY id DESC LIMIT ?",
                (self.unit_id, max(limit * 4, limit)),
            )
        except Exception as exc:  # noqa: BLE001 — keep the main scan running but expose missing local state
            self._record_coverage_warning("own_active_symbols", exc, sampled_count=0)
            return []
        symbols = []
        for row in rows:
            symbol = row["symbol"]
            current = self.store.current_event(symbol, self.unit_id)
            if current and current["box"] in ("watch", "candidate", "recommend", "track"):
                if symbol not in symbols:
                    symbols.append(symbol)
            if len(symbols) >= limit:
                break
        return symbols

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        replay_context = ctx.get("replay")
        fact = facts.read_fact("market_all", mode=self.mode) or {}
        target_date = replay_context.as_of[:10] if replay_context is not None else today_str()
        fact_date = str(fact.get("data_date") or "")[:10]
        now = now_sh()
        phase = trading_phase(now)

        if replay_context is not None:
            run_mode = "historical_replay"
            cutoff_time = replay_context.as_of[11:16] if len(replay_context.as_of) >= 16 else None
        elif phase == "afternoon":
            run_mode = "live_afternoon" if fact_date == target_date else "live_afternoon_no_baseline"
            cutoff_time = now.strftime("%H:%M")
        elif phase == "afterhours" and fact_date == target_date:
            run_mode = "same_day_afterhours_replay"
            cutoff_time = "15:00"
        else:
            run_mode = "stale_or_nontrading"
            cutoff_time = None

        rows = {item["symbol"]: item for item in (fact.get("payload") or []) if item.get("symbol")}
        symbols = []
        for symbol in p.get("watch_symbols") or []:
            if symbol and symbol not in symbols:
                symbols.append(symbol)
        for symbol in self._own_active_symbols(p["max_symbols"]):
            if symbol not in symbols:
                symbols.append(symbol)
        for uid in p["from_units"]:
            record = pool.read_output(uid, mode=self.mode) or {}
            if str(record.get("data_date") or "")[:10] != target_date:
                continue
            payload = record.get("payload") or {}
            for box in ("recommend", "candidate"):
                for item in payload.get(box) or []:
                    symbol = item.get("symbol")
                    if symbol and symbol not in symbols:
                        symbols.append(symbol)
        symbols = symbols[:p["max_symbols"]]
        if not symbols:
            return {"status": "skipped", "boxes": {}, "coverage": {
                        "symbols": 0, "run_mode": run_mode, "fact_date": fact_date},
                    "notes": {"reason": "无用户配置、单元自身历史或同日上游候选"}}

        raw, watch = [], []
        minute_fail = minute_missing = base_missing = 0
        for symbol in symbols:
            base = rows.get(symbol)
            minute_status = "not_requested_stale_or_nontrading"
            ticks = []
            if run_mode != "stale_or_nontrading":
                try:
                    minute_data = sources.tencent_minute(symbol)
                    ticks = sorted(minute_data.get("ticks") or [], key=lambda x: str(x.get("time") or ""))
                    if cutoff_time:
                        ticks = [tick for tick in ticks if str(tick.get("time") or "")[:5] <= cutoff_time]
                    minute_status = "ok" if ticks else "empty_or_after_cutoff"
                except sources.FetchError:
                    minute_fail += 1
                    minute_status = "source_failed"
            if not base:
                base_missing += 1

            morning = [tick for tick in ticks if "09:15" <= str(tick.get("time") or "")[:5] < "12:00"]
            afternoon = [tick for tick in ticks if "13:00" <= str(tick.get("time") or "")[:5] <= "15:00"]
            if minute_status == "ok" and (not morning or not afternoon):
                minute_status = "incomplete_session_window"
            if minute_status not in ("ok", "not_requested_stale_or_nontrading"):
                minute_missing += 1
            pm_ratio = change_since_noon = None
            if morning and afternoon:
                first = ticks[0]
                morning_last = morning[-1]
                afternoon_last = afternoon[-1]
                first_vol = float(first.get("cum_volume") or 0)
                noon_vol = float(morning_last.get("cum_volume") or 0)
                pm_vol = float(afternoon_last.get("cum_volume") or 0)
                v_am = max(noon_vol - first_vol, 0)
                v_pm = max(pm_vol - noon_vol, 0)
                if v_am + v_pm > 0:
                    pm_ratio = v_pm / (v_am + v_pm)
                noon_price = morning_last.get("price")
                last_price = afternoon_last.get("price")
                if noon_price and last_price:
                    change_since_noon = (last_price / noon_price - 1) * 100

            flags = []
            if pm_ratio is not None and pm_ratio >= p["afternoon_vol_ratio"]:
                flags.append(f"午后量能占比{pm_ratio:.0%}")
            if change_since_noon is not None and change_since_noon >= p["rise_from_noon"]:
                flags.append(f"午后拉升{change_since_noon:+.1f}%")
            if change_since_noon is not None and change_since_noon <= -1.5:
                flags.append(f"午后走弱{change_since_noon:+.1f}%")

            name = (base or {}).get("name") or symbol
            day_change = ((base or {}).get("change_pct") if fact_date == target_date else None)
            item = {
                "symbol": symbol, "name": name, "score": None,
                "reason": (f"运行模式{run_mode}；全天涨幅{day_change if day_change is not None else 'UNKNOWN'}%；"
                           + (f"午后量能占比{pm_ratio:.0%}，午盘后变化{change_since_noon:+.2f}%" 
                              if pm_ratio is not None and change_since_noon is not None
                              else "午后分钟结构不完整")
                           + ("；" + "；".join(flags) if flags else "；无已确认午后异动")),
                "evidence": {
                    "run_mode": run_mode, "phase": phase, "target_date": target_date,
                    "fact_date": fact_date, "fact_is_target_date": fact_date == target_date,
                    "cutoff_time": cutoff_time, "minute_status": minute_status,
                    "am_ticks": len(morning), "pm_ticks": len(afternoon),
                    "pm_vol_ratio": round(pm_ratio, 4) if pm_ratio is not None else None,
                    "chg_since_noon_pct": round(change_since_noon, 2) if change_since_noon is not None else None,
                    "minute_last_time": str(ticks[-1].get("time"))[:5] if ticks else None,
                    "minute_time_precision": "time_only; date anchored by target-date fact/fixture",
                    "fact_ref": {"kind": "market_all", "data_date": fact_date,
                                 "collected_at": fact.get("collected_at")},
                },
                "source_ids": ["fact:market_all", "tencent_minute"],
                "source_timestamp": str(ticks[-1].get("time") if ticks else "missing"),
                "risks": ["午后量能占比是累计成交量代理，不代表真实主力资金流入",
                          "分钟源只含时分，日期由目标日事实/历史fixture锚定"],
                "invalid_conditions": ["分钟数据晚于as_of必须排除", "午后窗口不完整时不计算量能占比"],
            }
            raw.append({**item, "box": "raw"})
            watch.append(item)

        coverage = {
            "run_mode": run_mode, "phase": phase, "target_date": target_date, "fact_date": fact_date,
            "fact_is_target_date": fact_date == target_date, "symbols_requested": len(symbols),
            "symbols_scanned": len(watch), "base_missing": base_missing,
            "minute_fail": minute_fail, "minute_missing": minute_missing,
            "minute_ok": sum(x["evidence"]["minute_status"] == "ok" for x in watch),
            "signals": sum(x["evidence"]["pm_vol_ratio"] is not None
                           or x["evidence"]["chg_since_noon_pct"] is not None for x in watch),
        }
        status = "success" if watch and not (base_missing or minute_fail or minute_missing
                                               or run_mode == "live_afternoon_no_baseline"
                                               or run_mode == "stale_or_nontrading") else "partial"
        signals = [{"symbol": item["symbol"], "name": item["name"],
                    "pm_vol_ratio": item["evidence"]["pm_vol_ratio"],
                    "chg_since_noon": item["evidence"]["chg_since_noon_pct"]}
                   for item in watch if item["evidence"]["pm_vol_ratio"] is not None
                   or item["evidence"]["chg_since_noon_pct"] is not None]
        return {
            "status": status, "boxes": {"raw": raw, "watch": watch}, "coverage": coverage,
            "publish": {"kind": "afternoon_watch", "run_mode": run_mode, "phase": phase,
                        "target_date": target_date, "signals": signals[:10]},
            "notes": {"run_mode": run_mode,
                      "note": "午后量能/价格重心只按目标日期和as_of窗口计算；非交易日不读取当前分钟源"},
        }
