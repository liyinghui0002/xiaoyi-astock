"""U28 低位反复异动与资金预布局观察单元（研究验证版）。
只识别可观察的量价行为，不声称识别真实账户或确认主力吸筹。
独立维护自己的历史；不改写其他单元结论。
"""
from __future__ import annotations
from datetime import date, datetime, timedelta, timezone
from typing import Any
from core import facts, pool, sources
from core.features import limit_pct
from core.unit import UnitBase

_U31_REASON_METADATA_BY_PATH = {
    "top80_liquidity": (
        "top80_repeated_volume_price_impulse",
        "u28.top80_repeated_volume_price_impulse.v1",
    ),
    "broad_event_queue": (
        "broad_snapshot_event_kline_confirmed",
        "u28.broad_snapshot_event_kline_confirmed.v1",
    ),
    "broad_event_queue_watch": (
        "broad_snapshot_event_provisional_watch",
        "u28.broad_snapshot_event_provisional_watch.v1",
    ),
}


def _with_u31_reason_metadata(item: dict[str, Any]) -> dict[str, Any]:
    """Attach only the explicit U28 discovery-path type; never infer from reason text."""
    result = dict(item)
    discovery_path = result.get("discovery_path")
    metadata = (
        _U31_REASON_METADATA_BY_PATH.get(discovery_path)
        if isinstance(discovery_path, str) else None
    )
    if metadata is not None:
        result["reason_type"], result["reason_id"] = metadata
    return result


def _public_broad_early_watch_item(observation: dict[str, Any]) -> dict[str, Any]:
    """Publish broad snapshot observations as provisional, not K-line-confirmed tickets."""
    item = dict(observation)
    item.update({
        "reason": (
            "U28全市场快照观察：同时间槽出现重复量价异动；"
            "尚未完成或尚未形成充分的长期K线评分，保留为临时观察"
        ),
        "discovery_path": "broad_event_queue_watch",
    })
    return _with_u31_reason_metadata(item)


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))

def analyze_pre_layout(rows: list[dict[str, Any]], *, limit_pct: float = 10.0,
                       min_bars: int = 80) -> dict[str, Any]:
    """只使用输入截止日及以前的已完成日K；不读取未来行。"""
    if len(rows) < min_bars:
        return {"eligible": False, "reason": "insufficient_bars", "bars": len(rows)}
    bars = sorted(rows, key=lambda x: str(x.get("day") or ""))
    closes = [float(x["close"]) for x in bars]
    highs = [float(x["high"]) for x in bars]
    lows = [float(x["low"]) for x in bars]
    volumes = [float(x["volume"]) for x in bars]
    if any(v <= 0 for v in closes) or any(v < 0 for v in volumes):
        return {"eligible": False, "reason": "invalid_ohlcv", "bars": len(bars)}
    n = len(bars)
    window = min(500, n)
    high_ref, low_ref, last = max(highs[-window:]), min(lows[-window:]), closes[-1]
    drawdown_pct = (last / high_ref - 1.0) * 100 if high_ref else 0.0
    low_position = (last - low_ref) / (high_ref - low_ref) if high_ref > low_ref else 1.0
    threshold = max(4.0, float(limit_pct) * 0.55)
    events = []
    for i in range(20, n):
        prev = closes[i - 1]
        if prev <= 0:
            continue
        change_pct = (closes[i] / prev - 1.0) * 100
        base_vol = sum(volumes[i - 20:i]) / 20
        vol_ratio = volumes[i] / base_vol if base_vol > 0 else 0.0
        if change_pct >= threshold and vol_ratio >= 1.6:
            if not events or i - events[-1]["index"] >= 3:
                events.append({"index": i, "day": bars[i].get("day"),
                               "change_pct": round(change_pct, 2),
                               "volume_ratio": round(vol_ratio, 2), "close": closes[i]})
    recent = [e for e in events if n - 1 - e["index"] <= 60]
    if not recent:
        return {"eligible": False, "reason": "no_recent_volume_price_impulse",
                "bars": n, "drawdown_pct": round(drawdown_pct, 2),
                "low_position": round(low_position, 3), "events_60d": 0}
    pullbacks = []
    for j, event in enumerate(recent):
        end = recent[j + 1]["index"] if j + 1 < len(recent) else n - 1
        segment = lows[event["index"] + 1:end + 1]
        if segment:
            trough = min(segment)
            retrace = (trough / event["close"] - 1.0) * 100
            pullbacks.append({"after": event.get("day"),
                              "trough_retrace_pct": round(retrace, 2),
                              "held_85pct": bool(trough >= event["close"] * 0.85)})
    count = len(recent)
    avg_vol = sum(e["volume_ratio"] for e in recent) / count
    held_ratio = sum(p["held_85pct"] for p in pullbacks) / len(pullbacks) if pullbacks else 0.0
    last_age = n - 1 - recent[-1]["index"]
    low_score = _clamp((0.55 - low_position) / 0.55) * 25
    drawdown_score = _clamp((-drawdown_pct - 10.0) / 40.0) * 15
    repeat_score = _clamp((count - 1) / 3.0) * 25
    volume_score = _clamp((avg_vol - 1.4) / 2.0) * 20
    pullback_score = held_ratio * 10
    recency_score = _clamp((30 - last_age) / 30.0) * 5
    score = round(low_score + drawdown_score + repeat_score + volume_score
                  + pullback_score + recency_score, 1)
    eligible = low_position <= 0.55 and drawdown_pct <= -15.0 and count >= 2 and last_age <= 30
    return {
        "eligible": bool(eligible), "status": "pre_layout_watch" if eligible else "early_signal_incomplete",
        "score": score, "bars": n, "window_bars": window,
        "drawdown_pct": round(drawdown_pct, 2), "low_position": round(low_position, 3),
        "events_60d": count,
        "events": [{k: v for k, v in e.items() if k != "index"} for e in recent],
        "avg_event_volume_ratio": round(avg_vol, 2), "pullbacks": pullbacks,
        "pullback_hold_ratio": round(held_ratio, 2), "last_event_age_bars": last_age,
        "components": {"low_position": round(low_score, 1), "drawdown": round(drawdown_score, 1),
                       "repeated_impulses": round(repeat_score, 1), "event_volume": round(volume_score, 1),
                       "pullback_hold": round(pullback_score, 1), "recency": round(recency_score, 1)},
        "limitations": ["量价代理信号，不代表已确认机构/主力吸筹",
                        "不含龙虎榜、逐笔主动买卖、融资、板块和消息证据",
                        "历史窗口不足两年时不能据此判断两年低位"],
    }


def _as_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        if isinstance(value, str):
            value = value.replace(",", "").replace("%", "").strip()
            if not value:
                return None
        return float(value)
    except (TypeError, ValueError):
        return None


def _five_minute_slot(value: Any) -> str:
    text = str(value or "").strip()
    if " " in text:
        text = text.rsplit(" ", 1)[-1]
    if len(text) < 5 or text[2] != ":":
        return ""
    try:
        hour, minute = int(text[:2]), int(text[3:5])
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            return ""
        return f"{hour:02d}:{(minute // 5) * 5:02d}"
    except ValueError:
        return ""



_SHANGHAI = timezone(timedelta(hours=8))


def _aware_datetime(value: Any) -> datetime | None:
    raw = str(value or "").strip()
    if not raw:
        return None
    raw = raw.replace("Z", "+00:00")
    if " " in raw and "T" not in raw:
        raw = raw.replace(" ", "T", 1)
    try:
        parsed = datetime.fromisoformat(raw)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=_SHANGHAI)
    return parsed.astimezone(_SHANGHAI)


def _source_timestamp(snapshot_date: str, ticktime: Any) -> str | None:
    raw = str(ticktime or "").strip()
    if not raw:
        return None
    if ":" in raw and "-" not in raw and "T" not in raw and " " not in raw:
        if len(raw) == 5:
            raw += ":00"
        try:
            parsed = datetime.fromisoformat(f"{snapshot_date}T{raw}").replace(tzinfo=_SHANGHAI)
        except ValueError:
            return None
    else:
        parsed = _aware_datetime(raw)
        if parsed is None or parsed.date().isoformat() != snapshot_date:
            return None
    return parsed.isoformat()



def _validated_source_timestamp(snapshot_date: str, ticktime: Any, collected_at: Any) -> str | None:
    source_timestamp = _source_timestamp(snapshot_date, ticktime)
    source_dt = _aware_datetime(source_timestamp)
    collected_dt = _aware_datetime(collected_at)
    if source_timestamp is None or source_dt is None or collected_dt is None or collected_dt < source_dt:
        return None
    return source_timestamp


def _ensure_u28_broad_tables(conn: Any) -> None:
    conn.execute("""
        CREATE TABLE IF NOT EXISTS u28_market_history (
            code TEXT NOT NULL, snapshot_date TEXT NOT NULL, slot TEXT NOT NULL,
            symbol TEXT, name TEXT, price REAL, change_pct REAL, volume REAL,
            amount REAL, turnover_pct REAL, ticktime TEXT, collected_at TEXT,
            is_st INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY(code, snapshot_date, slot)
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_u28_market_history_code_slot_date ON u28_market_history(code, slot, snapshot_date)")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS u28_broad_events (
            code TEXT NOT NULL, snapshot_date TEXT NOT NULL, slot TEXT NOT NULL,
            symbol TEXT, name TEXT, price REAL, change_pct REAL, volume REAL,
            amount REAL, ratio_metric TEXT, activity_ratio REAL,
            threshold_pct REAL, ticktime TEXT, collected_at TEXT,
            PRIMARY KEY(code, snapshot_date)
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_u28_broad_events_date_code ON u28_broad_events(snapshot_date, code)")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS u28_broad_queue (
            code TEXT PRIMARY KEY, symbol TEXT, name TEXT,
            first_event_date TEXT, last_event_date TEXT,
            event_count_60 INTEGER NOT NULL DEFAULT 0,
            last_activity_ratio REAL, last_change_pct REAL,
            last_kline_refresh TEXT, last_score REAL,
            status TEXT NOT NULL DEFAULT 'pending',
            attempts INTEGER NOT NULL DEFAULT 0,
            priority REAL NOT NULL DEFAULT 0, updated_at TEXT
        )
    """)
    conn.execute("CREATE INDEX IF NOT EXISTS idx_u28_broad_queue_status_priority ON u28_broad_queue(status, priority DESC)")


def _broad_snapshot_watch(store: Any, fact: dict[str, Any], rows: list[dict[str, Any]],
                          params: dict[str, Any]) -> dict[str, Any]:
    """Persist all market snapshots in U28-private SQLite and maintain a non-top80 event queue."""
    if store is None or not getattr(store, "conn", None):
        return {"status": "store_missing", "snapshot_rows_written": 0,
                "new_events": [], "active_watchlist": [], "pending_queue": [],
                "queue_pending_count": 0, "chronology_invalid": 0}
    snapshot_date = str(fact.get("data_date") or "")
    collected_at = str(fact.get("collected_at") or "")
    if not snapshot_date or not collected_at:
        return {"status": "missing_fact_time", "snapshot_rows_written": 0,
                "new_events": [], "active_watchlist": [], "pending_queue": [],
                "queue_pending_count": 0, "chronology_invalid": 0}
    conn = store.conn
    _ensure_u28_broad_tables(conn)
    min_amount = float(params.get("broad_min_amount", params.get("min_amount", 30_000_000)))
    ratio_min = float(params.get("broad_activity_ratio_min", 1.6))
    baseline_days = int(params.get("broad_baseline_days", 20))
    history_sessions = int(params.get("broad_history_sessions", 60))
    snapshot_rows_written = baseline_ready_count = missing_ticktime = st_proxy_excluded = chronology_invalid = 0
    new_events = []
    current_status_by_code = {}

    for stock in rows:
        symbol = str(stock.get("symbol") or "")
        code = str(stock.get("code") or (symbol[-6:] if len(symbol) >= 6 else ""))
        if not code or not symbol:
            continue
        name = str(stock.get("name") or "")
        is_st = name.upper().startswith(("ST", "*ST"))
        current_status_by_code[code] = {"name": name, "is_st": is_st, "chronology_valid": False}
        ticktime = str(stock.get("ticktime") or "")
        slot = _five_minute_slot(ticktime)
        source_timestamp = _source_timestamp(snapshot_date, ticktime)
        collected_dt = _aware_datetime(collected_at)
        source_dt = _aware_datetime(source_timestamp)
        if not slot:
            missing_ticktime += 1
            continue
        if source_timestamp is None or collected_dt is None or source_dt is None or collected_dt < source_dt:
            chronology_invalid += 1
            continue
        current_status_by_code[code]["chronology_valid"] = True
        price = _as_float(stock.get("price"))
        change_pct = _as_float(stock.get("change_pct"))
        volume = _as_float(stock.get("volume"))
        amount = _as_float(stock.get("amount"))
        turnover = _as_float(stock.get("turnover"))
        if is_st:
            st_proxy_excluded += 1

        previous = conn.execute(
            "SELECT volume, amount FROM u28_market_history "
            "WHERE code=? AND slot=? AND snapshot_date<? "
            "ORDER BY snapshot_date DESC LIMIT ?",
            (code, slot, snapshot_date, baseline_days),
        ).fetchall()
        activity_ratio = None
        ratio_metric = None
        if len(previous) >= baseline_days:
            prev_volumes = [_as_float(r["volume"]) for r in previous]
            if volume is not None and volume > 0 and all(v is not None and v > 0 for v in prev_volumes):
                baseline = sum(prev_volumes) / len(prev_volumes)
                activity_ratio = volume / baseline if baseline > 0 else None
                ratio_metric = "volume"
            else:
                prev_amounts = [_as_float(r["amount"]) for r in previous]
                if amount is not None and amount > 0 and all(v is not None and v > 0 for v in prev_amounts):
                    baseline = sum(prev_amounts) / len(prev_amounts)
                    activity_ratio = amount / baseline if baseline > 0 else None
                    ratio_metric = "amount"
            if activity_ratio is not None:
                baseline_ready_count += 1

        conn.execute(
            """INSERT OR REPLACE INTO u28_market_history
               (code,snapshot_date,slot,symbol,name,price,change_pct,volume,amount,
                turnover_pct,ticktime,collected_at,is_st)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (code, snapshot_date, slot, symbol, name, price, change_pct, volume,
             amount, turnover, ticktime, collected_at, int(is_st)),
        )
        snapshot_rows_written += 1

        threshold_pct = max(4.0, float(limit_pct(code, name)) * 0.55)
        is_event = (
            not is_st and amount is not None and amount >= min_amount
            and change_pct is not None and change_pct >= threshold_pct
            and activity_ratio is not None and activity_ratio >= ratio_min
        )
        if is_event:
            cursor = conn.execute(
                """INSERT OR IGNORE INTO u28_broad_events
                   (code,snapshot_date,slot,symbol,name,price,change_pct,volume,amount,
                    ratio_metric,activity_ratio,threshold_pct,ticktime,collected_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (code, snapshot_date, slot, symbol, name, price, change_pct, volume,
                 amount, ratio_metric, activity_ratio, threshold_pct, ticktime, collected_at),
            )
            if cursor.rowcount == 1:
                new_events.append({
                    "code": code, "symbol": symbol, "name": name,
                    "event_date": snapshot_date, "slot": slot,
                    "change_pct": round(change_pct, 2),
                    "activity_ratio": round(activity_ratio, 2),
                    "ratio_metric": ratio_metric, "amount": amount,
                    "price": price, "source_ticktime": ticktime,
                    "collected_at": collected_at,
                    "status": "provisional_broad_event_unscored", "score": None,
                    "source_timestamp": source_timestamp,
                    "fact_ref": {"kind": fact.get("kind"), "data_date": snapshot_date, "collected_at": collected_at},
                    "source_ids": ["fact:market_all", "u28_private_broad_history"],
                    "reason": "全市场快照出现同时间槽量价异动；尚未完成长期K线复核",
                })

    conn.commit()
    # Keep a rolling 180-calendar-day snapshot baseline; event history is retained.
    try:
        cutoff_history = (date.fromisoformat(snapshot_date) - timedelta(days=180)).isoformat()
        conn.execute("DELETE FROM u28_market_history WHERE snapshot_date < ?", (cutoff_history,))
        conn.commit()
    except ValueError:
        pass

    cutoff_recent = (date.fromisoformat(snapshot_date) - timedelta(days=180)).isoformat()
    event_codes = conn.execute(
        "SELECT DISTINCT code FROM u28_broad_events WHERE snapshot_date>=? AND snapshot_date<=?",
        (cutoff_recent, snapshot_date),
    ).fetchall()
    active_watchlist = []
    for code_row in event_codes:
        code = code_row["code"]
        current_status = current_status_by_code.get(code)
        if not current_status or not current_status.get("name"):
            conn.execute("UPDATE u28_broad_queue SET status='stale_current_status',updated_at=? WHERE code=?",
                         (collected_at, code))
            continue
        if current_status.get("is_st"):
            conn.execute("UPDATE u28_broad_queue SET status='st_excluded',updated_at=? WHERE code=?",
                         (collected_at, code))
            continue
        if not current_status.get("chronology_valid"):
            conn.execute("UPDATE u28_broad_queue SET status='stale_current_status',updated_at=? WHERE code=?",
                         (collected_at, code))
            continue
        latest = conn.execute(
            "SELECT * FROM u28_broad_events WHERE code=? AND snapshot_date<=? "
            "ORDER BY snapshot_date DESC LIMIT 1",
            (code, snapshot_date),
        ).fetchone()
        if latest is None:
            continue
        observed_dates = conn.execute(
            "SELECT DISTINCT snapshot_date FROM u28_market_history "
            "WHERE code=? AND slot=? AND snapshot_date<=? "
            "ORDER BY snapshot_date DESC LIMIT ?",
            (code, latest["slot"], snapshot_date, history_sessions),
        ).fetchall()
        window_start = observed_dates[-1]["snapshot_date"] if observed_dates else latest["snapshot_date"]
        recent_events = conn.execute(
            "SELECT * FROM u28_broad_events WHERE code=? AND snapshot_date>=? AND snapshot_date<=? "
            "ORDER BY snapshot_date DESC",
            (code, window_start, snapshot_date),
        ).fetchall()
        if not recent_events:
            continue
        existing = conn.execute(
            "SELECT last_kline_refresh,last_score,status,attempts FROM u28_broad_queue WHERE code=?",
            (code,),
        ).fetchone()
        last_refresh = existing["last_kline_refresh"] if existing else None
        queue_status = "pending" if not last_refresh or latest["snapshot_date"] > last_refresh else (existing["status"] if existing else "pending")
        ratio = float(latest["activity_ratio"] or 0)
        change = float(latest["change_pct"] or 0)
        priority = len(recent_events) * 10 + min(ratio, 5.0) * 5 + min(max(change, 0), 15)
        first_event = min(x["snapshot_date"] for x in recent_events)
        conn.execute(
            """INSERT INTO u28_broad_queue
               (code,symbol,name,first_event_date,last_event_date,event_count_60,
                last_activity_ratio,last_change_pct,last_kline_refresh,last_score,
                status,attempts,priority,updated_at)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(code) DO UPDATE SET
                symbol=excluded.symbol,name=excluded.name,
                first_event_date=excluded.first_event_date,last_event_date=excluded.last_event_date,
                event_count_60=excluded.event_count_60,
                last_activity_ratio=excluded.last_activity_ratio,last_change_pct=excluded.last_change_pct,
                status=CASE WHEN u28_broad_queue.last_kline_refresh IS NULL
                                  OR excluded.last_event_date > u28_broad_queue.last_kline_refresh
                            THEN 'pending' ELSE u28_broad_queue.status END,
                priority=excluded.priority,updated_at=excluded.updated_at""",
            (code, latest["symbol"], latest["name"], first_event, latest["snapshot_date"],
             len(recent_events), ratio, change, last_refresh,
             existing["last_score"] if existing else None, queue_status,
             existing["attempts"] if existing else 0, priority, collected_at),
        )
        active_watchlist.append({
            "code": code, "symbol": latest["symbol"], "name": latest["name"],
            "first_event_date": first_event, "last_event_date": latest["snapshot_date"],
            "event_count_60": len(recent_events), "activity_ratio": round(ratio, 2),
            "ratio_metric": latest["ratio_metric"], "change_pct": round(change, 2),
            "amount": latest["amount"], "price": latest["price"],
            "slot": latest["slot"], "source_ticktime": latest["ticktime"],
            "source_timestamp": _source_timestamp(latest["snapshot_date"], latest["ticktime"]),
            "collected_at": latest["collected_at"],
            "status": queue_status, "priority": round(priority, 2),
        })
    conn.commit()
    active_watchlist.sort(key=lambda x: (x["priority"], x["last_event_date"]), reverse=True)
    pending_count_row = conn.execute(
        "SELECT COUNT(*) AS n FROM u28_broad_queue WHERE status='pending'"
    ).fetchone()
    pending_rows = conn.execute(
        "SELECT code,symbol,name,event_count_60,last_event_date,last_activity_ratio,"
        "last_change_pct,priority,attempts FROM u28_broad_queue "
        "WHERE status='pending' ORDER BY priority DESC,last_event_date DESC LIMIT 100"
    ).fetchall()
    pending_queue = []
    for row in pending_rows:
        item = dict(row)
        latest_event = conn.execute(
            "SELECT snapshot_date,slot,ticktime,collected_at FROM u28_broad_events WHERE code=? "
            "ORDER BY snapshot_date DESC LIMIT 1", (item["code"],)
        ).fetchone()
        if latest_event:
            item["last_event_slot"] = latest_event["slot"]
            item["last_event_ticktime"] = latest_event["ticktime"]
            item["last_event_source_timestamp"] = _source_timestamp(latest_event["snapshot_date"], latest_event["ticktime"])
            item["last_event_collected_at"] = latest_event["collected_at"]
        pending_queue.append(item)
    return {
        "status": "ready" if baseline_ready_count else "warming_up",
        "snapshot_date": snapshot_date, "fact_quality_status": (fact.get("quality") or {}).get("status", "unknown"),
        "snapshot_rows_written": snapshot_rows_written,
        "baseline_ready_count": baseline_ready_count,
        "missing_ticktime": missing_ticktime, "st_proxy_excluded": st_proxy_excluded,
        "chronology_invalid": chronology_invalid,
        "new_events": sorted(new_events, key=lambda x: x["activity_ratio"], reverse=True),
        "active_watchlist": active_watchlist[:int(params.get("broad_publish_limit", 50))],
        "pending_queue": pending_queue,
        "queue_pending_count": int(pending_count_row["n"] if pending_count_row else 0),
    }


def _mark_broad_queue(store: Any, code: str, snapshot_date: str,
                      status: str, score: float | None = None,
                      increment_attempt: bool = False) -> None:
    if store is None or not getattr(store, "conn", None):
        return
    store.conn.execute(
        """UPDATE u28_broad_queue SET
             last_kline_refresh=CASE WHEN ?='scored' OR ?='insufficient_history' THEN ? ELSE last_kline_refresh END,
             last_score=?,status=?,attempts=attempts+?,updated_at=?
           WHERE code=?""",
        (status, status, snapshot_date, score, status, int(increment_attempt), snapshot_date, code),
    )
    store.conn.commit()


def _dedupe_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_symbol = {}
    for item in items:
        symbol = item.get("symbol")
        if not symbol:
            continue
        current = by_symbol.get(symbol)
        if current is None or float(item.get("score") or 0) > float(current.get("score") or 0):
            by_symbol[symbol] = item
    return sorted(by_symbol.values(), key=lambda x: float(x.get("score") or 0), reverse=True)


def _u29_context_by_symbol(record: dict[str, Any] | None, reference_date: str) -> dict[str, str]:
    """Build read-only context from U29's public watch/pending output; never a U28 gate."""
    if not isinstance(record, dict):
        return {}
    payload = record.get("payload") or {}
    if not isinstance(payload, dict):
        return {}
    record_date = record.get("data_date")
    freshness = (
        "same_day" if isinstance(record_date, str) and record_date == reference_date
        else "stale" if isinstance(record_date, str) and record_date
        else "unknown"
    )
    contexts: dict[str, str] = {}
    for box in ("watch", "pending"):
        for item in payload.get(box) or []:
            if not isinstance(item, dict):
                continue
            symbol = str(item.get("symbol") or "").strip()
            if not symbol:
                continue
            reason = str(item.get("reason") or "U29公开风险线索，详情待核验").strip()
            note = f"U29_{box}(data_date={record_date or 'UNKNOWN'},freshness={freshness}): {reason[:240]}"
            previous = contexts.get(symbol)
            contexts[symbol] = f"{previous}；{note}" if previous else note
    return contexts


def _attach_u29_context(items: list[dict[str, Any]], contexts: dict[str, str]) -> int:
    """Annotate matching U28 items only; scores, boxes and eligibility stay untouched."""
    matched = 0
    for item in items:
        if not isinstance(item, dict):
            continue
        note = contexts.get(str(item.get("symbol") or "").strip())
        if not note:
            continue
        evidence = item.get("evidence")
        evidence = dict(evidence) if isinstance(evidence, dict) else {}
        existing = str(evidence.get("catalyst") or "").strip()
        evidence["catalyst"] = (existing + "；" + note).strip("；")[:500]
        item["evidence"] = evidence
        source_ids = item.get("source_ids")
        source_ids = list(source_ids) if isinstance(source_ids, list) else []
        if "u29_early_risk" not in source_ids:
            source_ids.append("u29_early_risk")
        item["source_ids"] = source_ids
        risks = item.get("risks")
        risks = list(risks) if isinstance(risks, list) else []
        annotation = "U29风险线索仅作为只读背景；不改变U28分数、箱体晋级或扫描范围"
        if annotation not in risks:
            risks.append(annotation)
        item["risks"] = risks
        matched += 1
    return matched


class U28PreLayout(UnitBase):
    u31_eligibility_class = "independent_research"
    unit_id = "u28_pre_layout"
    name = "低位反复异动与资金预布局观察"
    cycle = "daily"
    expected_phases = None
    rule_version = "research-v0.2.0"
    description = "独立追踪长期调整后的量价异动；高流动性K线评分与全市场早期快照观察双路径并行"
    default_params = {
        "min_amount": 30000000, "max_scan": 80, "kline_bars": 500,
        "min_bars": 80, "candidate_min": 48.0, "watch_min": 30.0,
        "recommend_min": 62.0,
        "broad_min_amount": 30000000, "broad_activity_ratio_min": 1.6,
        "broad_baseline_days": 20, "broad_history_sessions": 60,
        "broad_kline_budget": 10, "broad_publish_limit": 50,
    }
    uses_facts = ("market_all",)

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        p = ctx["params"]
        fact = facts.read_fact("market_all", mode=self.mode)
        if not fact or not fact.get("payload"):
            return {"status": "insufficient_data", "boxes": {}, "coverage": {"fact": "missing"},
                    "notes": {"reason": "共享池无 market_all；先由行情供给单元产生公共事实"}}

        all_rows = [r for r in fact["payload"] if r.get("symbol")]
        broad_store = ctx.get("store")
        try:
            broad = _broad_snapshot_watch(broad_store, fact, all_rows, p)
        except Exception as exc:
            # Broad path is isolated: a private-history error must not block the existing top80 path.
            broad = {"status": "error", "error": f"{type(exc).__name__}: {exc}",
                     "snapshot_rows_written": 0, "baseline_ready_count": 0,
                     "new_events": [], "active_watchlist": [], "pending_queue": [],
                     "queue_pending_count": 0, "chronology_invalid": 0}

        rows = [r for r in all_rows
                if not str(r.get("name", "")).startswith(("ST", "*ST"))
                and float(r.get("amount") or 0) >= float(p["min_amount"])]
        rows.sort(key=lambda r: float(r.get("amount") or 0), reverse=True)
        sampled = rows[:int(p["max_scan"])]
        raw, watch, candidate = [], [], []
        kline_ok = kline_fail = too_short = 0
        kline_cache, analysis_cache = {}, {}
        sampled_symbols = {stock["symbol"] for stock in sampled}

        for stock in sampled:
            symbol = stock["symbol"]
            try:
                bars = sources.sina_kline(symbol, datalen=int(p["kline_bars"]))
            except sources.FetchError:
                bars = None
            if not bars:
                kline_fail += 1
                continue
            kline_ok += 1
            kline_cache[symbol] = bars
            if len(bars) < int(p["min_bars"]):
                too_short += 1
                analysis_cache[symbol] = {"eligible": False, "reason": "insufficient_bars", "bars": len(bars)}
                continue
            try:
                result = analyze_pre_layout(bars, limit_pct=limit_pct(stock.get("code", ""), stock.get("name", "")),
                                            min_bars=int(p["min_bars"]))
            except (KeyError, TypeError, ValueError):
                too_short += 1
                analysis_cache[symbol] = {"eligible": False, "reason": "invalid_ohlcv"}
                continue
            analysis_cache[symbol] = result
            if result.get("reason") == "no_recent_volume_price_impulse":
                continue
            fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"],
                        "collected_at": fact["collected_at"]}
            evidence = {"signal": result, "fact_ref": fact_ref,
                        "kline_asof": bars[-1].get("day") if bars else "missing",
                        "market_fact_data_date": fact["data_date"],
                        "market_snapshot": {"price": stock.get("price"),
                                            "change_pct": stock.get("change_pct"),
                                            "amount_yi": round(float(stock.get("amount") or 0) / 1e8, 3),
                                            "turnover_pct": stock.get("turnover")},
                        "data_sources": ["fact:market_all", "sina_kline"]}
            item = _with_u31_reason_metadata({"symbol": symbol, "name": stock.get("name", ""),
                    "score": result.get("score", 0.0),
                    "reason": (f"近60日反复量价异动{result.get('events_60d', 0)}次；"
                               f"距{min(500, result.get('bars', 0))}日高点"
                               f"{result.get('drawdown_pct', 0)}%；低位区间位置"
                               f"{result.get('low_position', 0)}；回撤承接需继续观察"),
                    "evidence": evidence, "fact_ref": fact_ref,
                    "source_ids": ["fact:market_all", "sina_kline"],
                    "source_timestamp": (
                        _validated_source_timestamp(str(fact.get("data_date") or ""), stock.get("ticktime"), fact.get("collected_at"))
                        or "UNKNOWN"
                    ),
                    "discovery_path": "top80_liquidity",
                    "risks": result.get("limitations", []),
                    "invalid_conditions": ["后续异动消失且跌破前次异动低点",
                                           "连续放量下跌、回撤承接持续恶化"]})
            raw.append({**item, "box": "raw"})
            if result.get("eligible") and result.get("score", 0) >= float(p["candidate_min"]):
                candidate.append(item)
            elif result.get("score", 0) >= float(p["watch_min"]):
                watch.append(item)

        broad_kline_fetched = broad_kline_fail = broad_kline_reused = broad_kline_processed = 0
        broad_budget = max(0, int(p.get("broad_kline_budget", 10)))
        for queued in broad.get("pending_queue", []):
            symbol = queued.get("symbol")
            if not symbol:
                continue
            if symbol in analysis_cache:
                result = analysis_cache[symbol]
                broad_kline_reused += 1
                _mark_broad_queue(broad_store, queued["code"], fact["data_date"],
                                  "insufficient_history" if result.get("reason") == "insufficient_bars" else "scored",
                                  result.get("score"))
                broad_kline_processed += 1
                continue
            if broad_kline_fetched >= broad_budget:
                break
            bars = kline_cache.get(symbol)
            if bars is None:
                try:
                    bars = sources.sina_kline(symbol, datalen=int(p["kline_bars"]))
                except sources.FetchError:
                    bars = None
                broad_kline_fetched += 1
            if not bars:
                broad_kline_fail += 1
                _mark_broad_queue(broad_store, queued["code"], fact["data_date"],
                                  "pending", increment_attempt=True)
                continue
            kline_cache[symbol] = bars
            if len(bars) < int(p["min_bars"]):
                _mark_broad_queue(broad_store, queued["code"], fact["data_date"], "insufficient_history")
                broad_kline_processed += 1
                continue
            try:
                result = analyze_pre_layout(bars, limit_pct=limit_pct(queued["code"], queued.get("name", "")),
                                            min_bars=int(p["min_bars"]))
            except (KeyError, TypeError, ValueError):
                broad_kline_fail += 1
                _mark_broad_queue(broad_store, queued["code"], fact["data_date"],
                                  "pending", increment_attempt=True)
                continue
            analysis_cache[symbol] = result
            _mark_broad_queue(broad_store, queued["code"], fact["data_date"], "scored", result.get("score"))
            broad_kline_processed += 1
            if result.get("reason") == "no_recent_volume_price_impulse" or result.get("score") is None:
                continue
            fact_ref = {"kind": fact["kind"], "data_date": fact["data_date"],
                        "collected_at": fact["collected_at"]}
            event_evidence = {
                "signal": result, "fact_ref": fact_ref,
                "kline_asof": bars[-1].get("day") if bars else "missing",
                "broad_event_history": {
                    "first_event_date": queued.get("first_event_date"),
                    "last_event_date": queued.get("last_event_date"),
                    "last_event_slot": queued.get("last_event_slot"),
                    "last_event_ticktime": queued.get("last_event_ticktime"),
                    "last_event_source_timestamp": queued.get("last_event_source_timestamp"),
                    "last_event_collected_at": queued.get("last_event_collected_at"),
                    "event_count_60": queued.get("event_count_60"),
                    "last_activity_ratio": queued.get("last_activity_ratio"),
                    "last_change_pct": queued.get("last_change_pct"),
                    "amount_rank_gate": "none",
                },
                "data_sources": ["fact:market_all", "u28_private_broad_history", "sina_kline"],
            }
            item = _with_u31_reason_metadata({
                "symbol": symbol, "name": queued.get("name", ""),
                "score": result.get("score", 0.0),
                "reason": (f"全市场早期异动队列复核：近60个同时间槽快照异动"
                           f"{queued.get('event_count_60', 0)}次；K线确认近60日量价异动"
                           f"{result.get('events_60d', 0)}次，低位位置{result.get('low_position', 0)}"),
                "evidence": event_evidence, "fact_ref": fact_ref,
                "source_ids": ["fact:market_all", "u28_private_broad_history", "sina_kline"],
                "source_timestamp": queued.get("last_event_source_timestamp") or "UNKNOWN",
                "discovery_path": "broad_event_queue",
                "risks": result.get("limitations", []),
                "invalid_conditions": ["后续异动消失且跌破前次异动低点",
                                       "连续放量下跌、回撤承接持续恶化"],
            })
            raw.append({**item, "box": "raw"})
            if result.get("eligible") and result.get("score", 0) >= float(p["candidate_min"]):
                candidate.append(item)
            elif result.get("score", 0) >= float(p["watch_min"]):
                watch.append(item)

        # Persist broad-snapshot early clues into U28's own watch box even before K-line scoring.
        # These are provisional observations, not scored candidates or buy signals.
        broad_fact_ref = {"kind": fact.get("kind"), "data_date": fact.get("data_date"),
                          "collected_at": fact.get("collected_at")}
        for observation in broad.get("active_watchlist", []):
            watch.append(_with_u31_reason_metadata({
                "symbol": observation.get("symbol"), "name": observation.get("name", ""),
                "score": None,
                "reason": ("U28全市场快照观察：同时间槽出现重复量价异动；"
                           "尚未完成或尚未形成充分的长期K线评分，保留在本单元观察箱继续跟踪"),
                "evidence": {"provisional": True, "broad_event_history": observation,
                             "fact_ref": broad_fact_ref},
                "fact_ref": broad_fact_ref,
                "source_ids": ["fact:market_all", "u28_private_broad_history"],
                "source_timestamp": observation.get("source_timestamp") or "UNKNOWN",
                "discovery_path": "broad_event_queue_watch",
                "risks": ["全市场快照异动尚不等于长期K线确认", "量价代理不代表真实主力账户行为"],
                "invalid_conditions": ["后续异动消失且跌破前次异动低点", "当前证券状态或来源时间戳失效"],
            }))

        candidate = _dedupe_items(candidate)
        watch = _dedupe_items(watch)
        recommend_min = float(p.get("recommend_min", 62.0))
        recommend = []
        for item in candidate:
            if float(item.get("score") or 0) < recommend_min:
                continue
            recommended = {**item}
            recommended["recommendation_scope"] = "u28_internal_priority_review"
            recommended["reason"] = (f"{item.get('reason', '')}；达到U28内部优先复核阈值"
                                      f"{recommend_min:.1f}分，建议进入优先跟踪/跨证据复核")
            recommended["risks"] = list(item.get("risks") or []) + [
                "这是U28单元内部研究优先级，不代表多单元确认、买入信号或自动下单"
            ]
            recommended["evidence"] = {
                **(item.get("evidence") or {}),
                "u28_recommendation": {
                    "scope": "u28_internal_priority_review",
                    "threshold": recommend_min,
                    "meaning": "优先跟踪并补充公司/题材/资金等独立证据，不构成买入建议",
                },
            }
            recommend.append(recommended)

        # U29 is an optional read-only evidence consumer for U28.
        # Missing/stale U29 output never blocks or changes U28's own signal decisions.
        try:
            u29_record = pool.read_output("u29_early_risk", mode=self.mode)
        except Exception:
            u29_record = None
        u29_contexts = _u29_context_by_symbol(u29_record, str(fact.get("data_date") or ""))
        u29_context_matched = 0
        for items in (watch, candidate, recommend, broad.get("active_watchlist", [])):
            u29_context_matched += _attach_u29_context(items, u29_contexts)

        coverage = {
            "fact_date": fact["data_date"], "universe_eligible": len(rows),
            "sampled": len(sampled), "max_scan": int(p["max_scan"]),
            "kline_ok": kline_ok, "kline_fail": kline_fail, "too_short": too_short,
            "kline_coverage": round(kline_ok / max(len(sampled), 1), 3),
            "universe_scan_complete": len(sampled) == len(rows),
            "sampling_rule": "高流动性完整K线仍按成交额前80；另一路全市场同时间槽快照历史与异动队列不受前80名排名限制",
            "broad_path_status": broad.get("status"),
            "broad_snapshot_rows_written": broad.get("snapshot_rows_written", 0),
            "broad_baseline_ready_count": broad.get("baseline_ready_count", 0),
            "broad_missing_ticktime": broad.get("missing_ticktime", 0),
            "broad_chronology_invalid": broad.get("chronology_invalid", 0),
            "broad_new_events_today": len(broad.get("new_events", [])),
            "broad_active_watchlist_count": len(broad.get("active_watchlist", [])),
            "broad_queue_pending_before": broad.get("queue_pending_count", 0),
            "broad_kline_budget": broad_budget,
            "broad_kline_fetched": broad_kline_fetched,
            "broad_kline_reused_from_top80": broad_kline_reused,
            "broad_kline_processed": broad_kline_processed,
            "broad_kline_fail": broad_kline_fail,
            "watch_box_count": len(watch), "candidate_box_count": len(candidate),
            "recommend_box_count": len(recommend), "recommend_min": recommend_min,
            "u29_context_available": bool(u29_record),
            "u29_context_data_date": (u29_record or {}).get("data_date", "UNKNOWN") if isinstance(u29_record, dict) else "UNKNOWN",
            "u29_context_matched_items": u29_context_matched,
            "broad_error": broad.get("error"),
        }
        if broad_store is not None and getattr(broad_store, "conn", None):
            pending = broad_store.conn.execute(
                "SELECT COUNT(*) AS n FROM u28_broad_queue WHERE status='pending'"
            ).fetchone()
            coverage["broad_queue_pending_after"] = int(pending["n"] if pending else 0)
        else:
            coverage["broad_queue_pending_after"] = None

        return {
            "status": "success" if kline_ok or broad.get("snapshot_rows_written", 0) else "partial",
            "boxes": {"raw": raw, "watch": watch, "candidate": candidate,
                      "recommend": recommend, "history": broad.get("new_events", [])},
            "coverage": coverage,
            "publish": {
                "kind": "pre_layout_watch",
                "candidate": candidate, "watch": watch, "recommend": recommend,
                "early_watch": [_public_broad_early_watch_item(item)
                                for item in broad.get("active_watchlist", [])],
                "broad_queue_pending": coverage["broad_queue_pending_after"],
                "fact_ref": {"kind": fact["kind"], "data_date": fact["data_date"],
                             "collected_at": fact["collected_at"]},
                "note": "U28独立观察箱/推荐箱；推荐仅表示本单元优先复核，不是买入信号；早期快照观察不受成交额前80名限制；不覆盖其他单元",
            },
            "notes": {
                "rule_version": self.rule_version,
                "interpretation": "量价代理与同时间槽快照异动；资金承接需由独立资金流证据复核，不可表述为确认主力吸筹",
                "broad_path": "U28私有SQLite保留全市场快照/事件历史并维护待K线队列；K线预算用完不丢弃队列，下轮继续",
                "broad_error": broad.get("error"),
            },
        }
