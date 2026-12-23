"""Isolated user notification adapter for U27; credentials are environment-only."""
from __future__ import annotations

import hashlib
import json
import os
import re
import urllib.parse
import urllib.request
from typing import Any, Callable

from core.clock import now_iso

def send_wechat_text(title: str, content: str, environ: dict[str, str] | None = None,
                     opener: Callable[..., Any] | None = None) -> dict[str, Any]:
    """Send one text message through PushPlus or Server酱; never expose credentials."""
    env = os.environ if environ is None else environ
    open_url = opener or urllib.request.urlopen
    push_token = (env.get("PUSHPLUS_TOKEN") or env.get("PUSHPLUSTOKEN") or "").strip()
    server_key = (env.get("SERVERCHAN_SENDKEY") or "").strip()
    if not push_token and not server_key:
        return {"status": "not_configured", "provider": None}
    try:
        if push_token:
            payload = {"token": push_token, "title": title, "content": content,
                       "template": "txt", "channel": "wechat"}
            request = urllib.request.Request(
                "https://www.pushplus.plus/send",
                data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                headers={"Content-Type": "application/json"}, method="POST")
            provider = "pushplus"
            with open_url(request, timeout=20) as response:
                result = json.loads(response.read(8192).decode("utf-8", "replace"))
            code = str(result.get("code", "unknown"))
            data = result.get("data")
            receipt_id = data.get("shortCode") if isinstance(data, dict) else None
            if code == "200":
                return {"status": "accepted", "provider": provider,
                        "api_code": code, "receipt_id": receipt_id}
            return {"status": "rejected", "provider": provider, "api_code": code,
                    "api_message": str(result.get("msg", "no-message"))[:120]}
        match = re.match(r"^sctp(\d+)t", server_key)
        url = (f"https://{match.group(1)}.push.ft07.com/send/{server_key}.send"
               if match else f"https://sctapi.ftqq.com/{server_key}.send")
        payload = urllib.parse.urlencode({"title": title, "desp": content}).encode("utf-8")
        request = urllib.request.Request(url, data=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
        with open_url(request, timeout=20) as response:
            result = json.loads(response.read(8192).decode("utf-8", "replace"))
        code = str(result.get("code", "unknown"))
        if code == "0":
            return {"status": "accepted", "provider": "serverchan", "api_code": code}
        return {"status": "rejected", "provider": "serverchan", "api_code": code,
                "api_message": str(result.get("message", result.get("msg", "no-message")))[:120]}
    except Exception as exc:  # noqa: BLE001 — no request URL, payload or credential in logs
        return {"status": "unknown", "provider": "pushplus" if push_token else "serverchan",
                "error_type": type(exc).__name__}


def build_fresh_alert_events(outputs: dict[str, dict[str, Any]], day: str) -> list[dict[str, Any]]:
    """Only emit new candidate/recommend entries with an explicit same-day fact reference.

    U18 live alerts are accepted only when replay=False. Stale source dates are excluded.
    """
    events: list[dict[str, Any]] = []
    for unit_id, record in outputs.items():
        published_day = str(record.get("published_at") or "")[:10]
        if published_day != day:
            continue
        payload = record.get("payload") or {}
        fact_ref = payload.get("fact_ref") or {}
        source_date = str(fact_ref.get("data_date") or payload.get("fact_date") or "")
        if source_date == day:
            for box in ("recommend", "candidate"):
                for item in payload.get(box) or []:
                    symbol = str(item.get("symbol") or "").strip()
                    if not symbol:
                        continue
                    events.append({
                        "key": f"{day}|{unit_id}|{box}|{symbol}",
                        "unit_id": unit_id, "box": box, "symbol": symbol,
                        "name": item.get("name", ""), "score": item.get("score"),
                        "reason": item.get("reason", ""),
                        "source_date": source_date,
                        "source_collected_at": fact_ref.get("collected_at"),
                    })
        if (unit_id == "u18_intraday_scan" and payload.get("replay") is False
                and payload.get("phase") in ("intraday", "afternoon")):
            for item in payload.get("alerts") or []:
                symbol = str(item.get("symbol") or "").strip()
                if not symbol:
                    continue
                events.append({
                    "key": f"{day}|{unit_id}|intraday_alert|{symbol}",
                    "unit_id": unit_id, "box": "intraday_alert", "symbol": symbol,
                    "name": item.get("name", ""), "score": None,
                    "reason": f"盘中异动 delta={item.get('delta')} vwap_bias={item.get('vwap_bias')}",
                    "source_date": day, "source_collected_at": record.get("published_at"),
                })
    order = {"recommend": 0, "candidate": 1, "intraday_alert": 2}
    return sorted(events, key=lambda x: (order.get(x["box"], 9), x["unit_id"], x["symbol"]))


def deliver_new_candidate_alerts(store: Any, outputs: dict[str, dict[str, Any]], day: str,
                                 mode: str = "normal", now_label: str = "",
                                 environ: dict[str, str] | None = None,
                                 opener: Callable[..., Any] | None = None) -> dict[str, Any]:
    """Local outbox dedupe; accepted and unknown outcomes are never blindly resent."""
    if mode == "test":
        return {"status": "skipped_test_mode", "event_count": 0}
    events = build_fresh_alert_events(outputs, day)
    if not events:
        return {"status": "no_new_events", "event_count": 0}
    state = store.get_kv("u27_wechat_outbox_v1", {}) or {}
    accepted = set(state.get("accepted_keys") or [])
    unknown = set(state.get("unknown_keys") or [])
    new_events = [e for e in events if e["key"] not in accepted and e["key"] not in unknown]
    if not new_events:
        return {"status": "already_processed_or_unknown", "event_count": len(events),
                "new_event_count": 0, "unknown_count": len(unknown)}
    max_items = 15
    title = f"A股新增候选观察｜{day} {now_label}".strip()
    lines = [
        "以下是小艺各独立单元新进入候选/推荐箱或盘中异动的公开研究结果。",
        "仅供观察与复核，不构成买卖指令；各单元判断保持独立。",
        "仅纳入事实日期为当日的候选/推荐；U18仅纳入replay=false盘中异动。",
        "",
    ]
    for item in new_events[:max_items]:
        label = {"recommend": "单元推荐箱", "candidate": "单元候选箱",
                 "intraday_alert": "盘中异动"}.get(item["box"], item["box"])
        score = f"｜{item['score']}分" if item.get("score") is not None else ""
        lines.append(f"- {item['unit_id']}｜{label}｜{item.get('name','')}({item['symbol']}){score}")
        if item.get("reason"):
            lines.append(f"  依据：{str(item['reason'])[:120]}")
        lines.append(f"  事实日期：{item.get('source_date') or 'UNKNOWN'}；采集时间：{item.get('source_collected_at') or 'UNKNOWN'}")
    if len(new_events) > max_items:
        lines.append(f"- 另有 {len(new_events) - max_items} 条新事件，请查看当日盘中简报。")
    message = "\n".join(lines)
    message_id = hashlib.sha256("|".join(sorted(e["key"] for e in new_events)).encode("utf-8")).hexdigest()
    result = send_wechat_text(title, message, environ=environ, opener=opener)
    attempts = list(state.get("attempts") or [])
    attempts.append({"message_id": message_id, "status": result.get("status"),
                     "provider": result.get("provider"), "event_count": len(new_events),
                     "attempted_at": now_iso(), "api_code": result.get("api_code"),
                     "receipt_id": result.get("receipt_id"), "error_type": result.get("error_type")})
    next_state = {**state, "attempts": attempts[-30:]}
    if result.get("status") == "accepted":
        next_state["accepted_keys"] = sorted(accepted | {e["key"] for e in new_events})[-500:]
    elif result.get("status") == "unknown":
        # A timeout may have happened after provider acceptance; suppress automatic resend to avoid duplicates.
        next_state["unknown_keys"] = sorted(unknown | {e["key"] for e in new_events})[-200:]
    store.set_kv("u27_wechat_outbox_v1", next_state)
    return {**result, "message_id": message_id, "event_count": len(new_events),
            "api_acceptance_is_not_device_delivery": True}
