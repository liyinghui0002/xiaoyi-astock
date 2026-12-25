"""U27 asynchronous notification outbox and receipt-aware channel fallback.

Business units only enqueue public research events. A separate worker sends them,
records every attempt, and never runs Position-T private holdings on a public runner.
"""
from __future__ import annotations

import hashlib
import json
import os
import smtplib
import uuid
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Any, Callable

from core.clock import is_market_notification_window

CHANNELS = ("qq_email", "pushplus", "wechat_official")
OUTBOX_RELATIVE = Path("reports") / "notifications" / "outbox"


def _notification_window_open() -> bool:
    """Fail closed: only the shared Beijing-time market window permits outbound notices."""
    try:
        return bool(is_market_notification_window())
    except Exception:
        return False


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)


def build_fresh_events(outputs: dict[str, dict[str, Any]], day: str) -> list[dict[str, Any]]:
    """Select only newly published same-day facts; never include private U08 data."""
    events: list[dict[str, Any]] = []
    for unit_id, record in outputs.items():
        if unit_id == "u08_position_t":
            continue
        published_day = str(record.get("published_at") or "")[:10]
        if published_day != day:
            continue
        payload = record.get("payload") or {}
        fact_ref = payload.get("fact_ref") or {}
        source_date = str(payload.get("fact_date") or fact_ref.get("data_date") or payload.get("data_date") or "")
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
                        "reason": str(item.get("reason") or "")[:300],
                        "source_date": source_date,
                        "source_collected_at": fact_ref.get("collected_at"),
                        "priority": (str(item.get("priority") or item.get("severity") or "").upper()
                                     if str(item.get("priority") or item.get("severity") or "").upper()
                                     in ("P0", "P1", "P2", "P3")
                                     else ("P1" if box == "recommend" else "P2")),
                    })
        u18_fact_ref = payload.get("fact_ref") or {}
        u18_fact_date = str(payload.get("fact_date") or u18_fact_ref.get("data_date") or payload.get("data_date") or "")[:10]
        if (unit_id == "u18_intraday_scan" and payload.get("replay") is False
                and payload.get("phase") in ("intraday", "afternoon")
                and u18_fact_date == day):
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
                    "priority": "P1",
                })
    order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
    return sorted(events, key=lambda x: (order.get(x["priority"], 9), x["unit_id"], x["symbol"]))


def enqueue_fresh_events(outputs: dict[str, dict[str, Any]], day: str, root: str | Path,
                         now_label: str = "") -> dict[str, Any]:
    """Persist a queue file and return immediately; no provider/network call is made here."""
    events = build_fresh_events(outputs, day)
    if not events:
        return {"status": "no_new_events", "event_count": 0}
    outbox = Path(root) / OUTBOX_RELATIVE
    outbox.mkdir(parents=True, exist_ok=True)
    existing_keys: set[str] = set()
    for existing_path in outbox.glob("*.json"):
        try:
            existing_message = json.loads(existing_path.read_text(encoding="utf-8"))
            existing_keys.update(existing_message.get("event_keys") or [])
        except (OSError, json.JSONDecodeError):
            continue
    events = [event for event in events if event["key"] not in existing_keys]
    if not events:
        return {"status": "already_queued", "event_count": 0}
    keys = sorted(event["key"] for event in events)
    message_id = hashlib.sha256("|".join(keys).encode("utf-8")).hexdigest()
    path = outbox / f"{message_id}.json"
    if path.exists():
        return {"status": "already_queued", "message_id": message_id, "event_count": len(events)}
    priority_order = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
    priority = min((e["priority"] for e in events), key=lambda value: priority_order.get(value, 9))
    title = f"[{priority}] A股新增候选观察｜{day} {now_label}".strip()
    lines = [
        "以下为小艺各独立单元新增的公开研究观察，仅供复核，不构成买卖指令。",
        "普通业务消息通道：QQ邮箱 → PushPlus → 微信公众号。",
        "服务商 accepted 只代表接受请求，不等于手机/收件箱实际 delivered。",
        "",
    ]
    for event in events[:30]:
        label = {"recommend": "推荐箱", "candidate": "候选箱",
                 "intraday_alert": "盘中异动"}.get(event["box"], event["box"])
        score = f"｜{event['score']}分" if event.get("score") is not None else ""
        lines.append(f"- {event['unit_id']}｜{label}｜{event.get('name','')}({event['symbol']}){score}")
        if event.get("reason"):
            lines.append(f"  依据：{event['reason']}")
        lines.append(f"  事实日期：{event.get('source_date') or 'UNKNOWN'}；采集时间：{event.get('source_collected_at') or 'UNKNOWN'}")
    if len(events) > 30:
        lines.append(f"- 另有 {len(events) - 30} 条新增事件，详见当日盘中简报。")
    message = {
        "schema_version": 1, "message_id": message_id, "priority": priority,
        "title": title, "content": "\n".join(lines), "event_keys": keys,
        "event_count": len(events), "created_at": _now(), "status": "queued",
        "next_channel_index": 0, "attempts": [], "final_status": None,
    }
    _atomic_json(path, message)
    return {"status": "queued", "message_id": message_id, "event_count": len(events),
            "outbox_file": str(path.relative_to(Path(root)))}


def _read_json_response(response: Any) -> dict[str, Any]:
    return json.loads(response.read(16384).decode("utf-8", "replace"))


def send_qq_email(title: str, content: str, env: dict[str, str] | None = None,
                  smtp_factory: Callable[..., Any] | None = None) -> dict[str, Any]:
    env = os.environ if env is None else env
    user = (env.get("QQ_SMTP_USER") or "").strip()
    password = (env.get("QQ_SMTP_PASSWORD") or "").strip()
    recipient = (env.get("QQ_SMTP_TO") or user).strip()
    if not user or not password or not recipient:
        return {"status": "not_configured", "provider": "qq_email"}
    if not _notification_window_open():
        return {"status": "quiet_window", "provider": "qq_email"}
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = user, recipient, title
    message.set_content(content)
    factory = smtp_factory or smtplib.SMTP_SSL
    try:
        with factory(env.get("QQ_SMTP_HOST", "smtp.qq.com"),
                     int(env.get("QQ_SMTP_PORT", "465")), timeout=15) as smtp:
            smtp.login(user, password)
            refused = smtp.send_message(message)
        if refused:
            return {"status": "failed", "provider": "qq_email",
                    "refused_recipient_count": len(refused)}
        return {"status": "accepted", "provider": "qq_email",
                "receipt_type": "smtp_data_accepted"}
    except (TimeoutError, OSError, smtplib.SMTPServerDisconnected) as exc:
        return {"status": "unknown", "provider": "qq_email",
                "error_type": type(exc).__name__}
    except smtplib.SMTPException as exc:
        return {"status": "failed", "provider": "qq_email",
                "error_type": type(exc).__name__}


def send_pushplus(title: str, content: str, env: dict[str, str] | None = None,
                  opener: Callable[..., Any] | None = None) -> dict[str, Any]:
    env = os.environ if env is None else env
    token = (env.get("PUSHPLUS_TOKEN") or "").strip()
    if not token:
        return {"status": "not_configured", "provider": "pushplus"}
    if not _notification_window_open():
        return {"status": "quiet_window", "provider": "pushplus"}
    open_url = opener or urllib.request.urlopen
    payload = {"token": token, "title": title, "content": content,
               "template": "txt", "channel": "wechat"}
    request = urllib.request.Request(
        "https://www.pushplus.plus/send",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with open_url(request, timeout=15) as response:
            result = _read_json_response(response)
        code = str(result.get("code", "unknown"))
        if code == "200":
            data = result.get("data")
            receipt_id = data.get("shortCode") if isinstance(data, dict) else None
            return {"status": "accepted", "provider": "pushplus",
                    "api_code": code, "receipt_id": receipt_id}
        return {"status": "failed", "provider": "pushplus", "api_code": code,
                "api_message": str(result.get("msg", "no-message"))[:120]}
    except (TimeoutError, OSError) as exc:
        return {"status": "unknown", "provider": "pushplus",
                "error_type": type(exc).__name__}
    except Exception as exc:  # noqa: BLE001
        return {"status": "failed", "provider": "pushplus",
                "error_type": type(exc).__name__}


def send_wechat_official(title: str, content: str, env: dict[str, str] | None = None,
                         opener: Callable[..., Any] | None = None) -> dict[str, Any]:
    """Last-resort official-account template message; requires explicit account/template setup."""
    env = os.environ if env is None else env
    appid = (env.get("WECHAT_OFFICIAL_APPID") or "").strip()
    secret = (env.get("WECHAT_OFFICIAL_APPSECRET") or "").strip()
    openid = (env.get("WECHAT_OFFICIAL_OPENID") or "").strip()
    template_id = (env.get("WECHAT_OFFICIAL_TEMPLATE_ID") or "").strip()
    if env.get("WECHAT_OFFICIAL_ENABLED") != "1":
        return {"status": "not_configured", "provider": "wechat_official",
                "reason": "official_account_channel_not_explicitly_enabled"}
    if not all((appid, secret, openid, template_id)):
        return {"status": "not_configured", "provider": "wechat_official"}
    if not _notification_window_open():
        return {"status": "quiet_window", "provider": "wechat_official"}
    open_url = opener or urllib.request.urlopen
    token_url = "https://api.weixin.qq.com/cgi-bin/token?" + urllib.parse.urlencode({
        "grant_type": "client_credential", "appid": appid, "secret": secret})
    try:
        with open_url(token_url, timeout=15) as response:
            token_data = _read_json_response(response)
        access_token = token_data.get("access_token")
        if not access_token:
            return {"status": "failed", "provider": "wechat_official",
                    "api_code": token_data.get("errcode", "missing_access_token")}
        template_data = {"first": {"value": title[:80]},
                         "keyword1": {"value": content[:1800]},
                         "remark": {"value": "本消息为独立单元研究观察，不构成买卖指令。"}}
        if env.get("WECHAT_OFFICIAL_TEMPLATE_DATA"):
            try:
                template_data = json.loads(env["WECHAT_OFFICIAL_TEMPLATE_DATA"])
                if not isinstance(template_data, dict):
                    raise ValueError("template data must be a JSON object")
            except (json.JSONDecodeError, ValueError):
                return {"status": "failed", "provider": "wechat_official",
                        "error_type": "invalid_template_data"}
        body = {"touser": openid, "template_id": template_id, "data": template_data}
        request = urllib.request.Request(
            "https://api.weixin.qq.com/cgi-bin/message/template/send?access_token="
            + urllib.parse.quote(access_token, safe=""),
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        with open_url(request, timeout=15) as response:
            result = _read_json_response(response)
        if str(result.get("errcode", "unknown")) == "0":
            return {"status": "accepted", "provider": "wechat_official",
                    "receipt_id": result.get("msgid"), "api_code": 0}
        return {"status": "failed", "provider": "wechat_official",
                "api_code": result.get("errcode", "unknown"),
                "api_message": str(result.get("errmsg", "no-message"))[:120]}
    except (TimeoutError, OSError) as exc:
        return {"status": "unknown", "provider": "wechat_official",
                "error_type": type(exc).__name__}
    except Exception as exc:  # noqa: BLE001
        return {"status": "failed", "provider": "wechat_official",
                "error_type": type(exc).__name__}


def _send(channel: str, message: dict[str, Any], env: dict[str, str],
          smtp_factory: Callable[..., Any] | None,
          opener: Callable[..., Any] | None) -> dict[str, Any]:
    if channel == "qq_email":
        return send_qq_email(message["title"], message["content"], env, smtp_factory)
    if channel == "pushplus":
        return send_pushplus(message["title"], message["content"], env, opener)
    if channel == "wechat_official":
        return send_wechat_official(message["title"], message["content"], env, opener)
    return {"status": "failed", "provider": channel, "error_type": "unknown_channel"}


def process_outbox(root: str | Path, env: dict[str, str] | None = None,
                   smtp_factory: Callable[..., Any] | None = None,
                   opener: Callable[..., Any] | None = None) -> dict[str, int]:
    """Worker only: each channel attempt gets a durable receipt; unknown also advances fallback."""
    env = os.environ if env is None else env
    directory = Path(root) / OUTBOX_RELATIVE
    counts = {"processed": 0, "accepted": 0, "failed": 0, "unknown": 0, "not_configured": 0, "disabled": 0, "quiet_window": 0}
    if str(env.get("U27_NOTIFICATIONS_ENABLED") or "").lower() != "true":
        counts["disabled"] = 1
        return counts
    if not _notification_window_open():
        counts["quiet_window"] = 1
        return counts
    if not directory.exists():
        return counts
    for path in sorted(directory.glob("*.json")):
        if counts["processed"] + counts["quiet_window"] >= 5:
            break
        try:
            message = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if message.get("status") == "sending":
            # A previous worker may have stopped after the request began but before its receipt was saved.
            # Never resend that same channel: classify it as unknown and advance to the next channel.
            index = int(message.get("next_channel_index", 0))
            attempts = message.setdefault("attempts", [])
            if attempts and attempts[-1].get("status") == "sending":
                attempts[-1].update({"status": "unknown", "receipt_at": _now(),
                                     "error_type": "worker_interrupted"})
            elif index < len(CHANNELS):
                attempts.append({
                    "attempt_id": str(uuid.uuid4()), "message_id": message["message_id"],
                    "channel": CHANNELS[index], "attempted_at": _now(),
                    "receipt_at": _now(), "status": "unknown",
                    "error_type": "worker_interrupted",
                })
            message["next_channel_index"] = min(index + 1, len(CHANNELS))
            message["status"] = "queued"
            _atomic_json(path, message)
        if message.get("status") != "queued":
            continue
        message["status"] = "sending"
        _atomic_json(path, message)
        deferred_for_quiet = False
        while int(message.get("next_channel_index", 0)) < len(CHANNELS):
            index = int(message.get("next_channel_index", 0))
            channel = CHANNELS[index]
            attempt = {
                "attempt_id": str(uuid.uuid4()), "message_id": message["message_id"],
                "channel": channel, "attempted_at": _now(), "status": "sending",
                "fallback_reason": (
                    "primary_channel" if index == 0 else
                    f"previous_{message['attempts'][-1].get('channel')}_"
                    f"{message['attempts'][-1].get('status')}_no_success_receipt"
                ),
            }
            message.setdefault("attempts", []).append(attempt)
            _atomic_json(path, message)
            result = _send(channel, message, env, smtp_factory, opener)
            if result.get("status") == "quiet_window":
                # The window may close after the worker starts; defer without a false attempt or fallback.
                message["attempts"].pop()
                message["status"] = "queued"
                message["next_channel_index"] = index
                message.pop("final_status", None)
                _atomic_json(path, message)
                counts["quiet_window"] += 1
                deferred_for_quiet = True
                break
            attempt.update(result)
            attempt["receipt_at"] = _now()
            message["next_channel_index"] = index + 1
            _atomic_json(path, message)
            if result.get("status") == "accepted":
                message["status"] = "complete"
                message["final_status"] = "accepted"
                break
        else:
            statuses = [a.get("status") for a in message.get("attempts", [])]
            message["status"] = "complete"
            message["final_status"] = (
                "unknown" if "unknown" in statuses else
                "not_configured" if statuses and all(s == "not_configured" for s in statuses) else
                "failed"
            )
        if deferred_for_quiet:
            continue
        if message.get("final_status") in counts:
            counts[message["final_status"]] += 1
        counts["processed"] += 1
        _atomic_json(path, message)
    return counts


def send_position_t_pushplus(title: str, content: str, env: dict[str, str] | None = None,
                             opener: Callable[..., Any] | None = None) -> dict[str, Any]:
    """Private U08-only path. Public GitHub runners must never invoke it or receive holdings."""
    env = os.environ if env is None else env
    if env.get("GITHUB_ACTIONS") == "true" or env.get("POSITION_T_PRIVATE_MODE") != "1":
        return {"status": "private_runtime_required", "provider": "pushplus"}
    return send_pushplus(title, content, env, opener)


def notify_position_t_if_holding(has_holdings: bool, title: str, content: str,
                                 env: dict[str, str] | None = None,
                                 opener: Callable[..., Any] | None = None) -> dict[str, Any]:
    """Private U08 caller: no holdings means no run notification and no provider request."""
    if not has_holdings:
        return {"status": "skipped_no_holdings", "provider": "pushplus"}
    return send_position_t_pushplus(title, content, env=env, opener=opener)
