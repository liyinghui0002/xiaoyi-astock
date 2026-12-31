"""U27 asynchronous notification outbox and receipt-aware channel fallback.

Business units only enqueue public research events. A separate worker sends them,
records every attempt, and never runs Position-T private holdings on a public runner.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import smtplib
import time
import uuid
from contextlib import contextmanager
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from email.message import EmailMessage
from pathlib import Path

from core.clock import is_market_notification_window, market_context, today_str
from typing import Any, Callable

def _valid_day(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    raw = value.strip()
    try:
        parsed = date.fromisoformat(raw)
    except ValueError:
        return None
    return parsed.isoformat() if raw == parsed.isoformat() else None


# 通道优先级：PushPlus（实名 200 次/天）优先，QQ 邮箱（普通约 50–100 封/天、另有 IP/频率限制）
# 降为备用，微信公众号最后兜底。顺序即 fallback 链：主通道 accepted 即停止。
CHANNELS = ("pushplus", "qq_email", "wechat_official")
OUTBOX_RELATIVE = Path("reports") / "notifications" / "outbox"
REPORT_MESSAGE_TYPES = frozenset({"morning_report", "close_watch_report", "closing_report"})

# 报告通知窗口（北京时间，仅交易日有效；Owner 授权于 2026-12-31 放宽：E-166 平台 schedule 丢失后
# watchdog 补跑往往迟到，旧窗口（morning 08:55 / close 14:59 / closing 15:30）过窄导致补跑报告
# 系统性过窗而必须人工豁免补发。放宽后：补跑迟到时自动入队发送，不再依赖手动豁免；
# 仍保留“仅当日、仅交易日”边界，不跨日补发。E-166 自我学习档案记录依据。
REPORT_NOTIFICATION_WINDOWS = {
    "morning_report": ("08:30", "09:40"),
    "close_watch_report": ("14:30", "15:10"),
    "closing_report": ("15:05", "16:00"),
}


def report_notification_window_state(report_type: str, now: datetime | None = None) -> str:
    """Return before/open/expired/closed/unknown using the shared Shanghai market clock."""
    bounds = REPORT_NOTIFICATION_WINDOWS.get(report_type)
    if bounds is None:
        return "unknown"
    ctx = market_context(now)
    trading_day = ctx.get("trade_day_status")
    if trading_day is None:
        return "unknown"
    if trading_day is not True:
        return "closed"
    try:
        local_time = datetime.fromisoformat(str(ctx["now"])).strftime("%H:%M")
    except (KeyError, TypeError, ValueError):
        return "unknown"
    start, end = bounds
    if local_time < start:
        return "before"
    if local_time <= end:
        return "open"
    return "expired"


def is_market_report_notification_window(report_type: str, now: datetime | None = None) -> bool:
    """Typed report-only delivery window; never widens ordinary event notifications."""
    return report_notification_window_state(report_type, now) == "open"


# Explicit one-shot resend window exemption (Owner-authorized, 2026-12-30):
# lifts ONLY the typed time-window layer for all three report types
# (morning / close-watch / afterhours). Owner approval gates
# (U27_NOTIFICATIONS_ENABLED + U27_NOTIFICATIONS_APPROVED) stay mandatory;
# default (env unset/false) keeps production behavior unchanged.
REPORT_WINDOW_EXEMPT_TYPES = frozenset({"morning_report", "close_watch_report", "closing_report"})
REPORT_WINDOW_EXEMPT_ENV = "U27_REPORT_WINDOW_EXEMPT"


def _report_window_exempt(env: dict[str, str], message_type: str) -> bool:
    """True only when the explicit opt-in is set AND the type is on the exemption list."""
    if env.get(REPORT_WINDOW_EXEMPT_ENV) != "true":
        return False
    return message_type in REPORT_WINDOW_EXEMPT_TYPES


# 单元中文名（与 registry.PLANNED 保持同步）。通知/外发文案只展示中文名，不暴露内部 unit_id。
UNIT_NAMES = {
    "u01_leader": "龙头选股策略", "u02_second_leader": "补涨龙/替补龙策略",
    "u03_old_leader": "老龙头复活策略", "u04_ambush": "潜伏机会策略",
    "u05_ecosystem": "市场生态策略", "u06_demon_radar": "妖股情报雷达",
    "u07_omission_scan": "遗漏对照体/曲线美扫描", "u08_position_t": "持仓做T（私有）",
    "u09_candidate_t": "非持仓做T候选", "u10_announcement": "公告/公司事件/政策情报",
    "u11_theme_sentiment": "题材/产业链/社会舆情情报", "u12_risk_profile": "公司历史与风险背景档案",
    "u13_fund_flow": "资金行为与市场资金数据", "u14_market_feed": "公共行情采集与快照",
    "u15_global_review": "盘前外部市场回顾", "u16_prewarm": "交易日预热",
    "u17_auction": "集合竞价观察", "u18_intraday_scan": "盘中动态扫描",
    "u19_double_check": "二次扫描与复核", "u20_afternoon_watch": "午后动态观察",
    "u21_tail_watch": "尾盘观察", "u22_close_archive": "收盘归档与当日复盘",
    "u23_daily_review": "每日策略复盘", "u24_weekly_review": "每周策略效果评估",
    "u25_monthly_review": "每月复盘与升级研究", "u26_learning": "系统自我学习与案例知识",
    "u27_display": "推荐展示与用户通知", "u28_pre_layout": "低位反复异动与资金预布局观察",
}

# 箱型展示符号与分组顺序
_BOX_META = {
    "recommend": {"title": "推荐箱", "icon": "⭐", "order": 0},
    "intraday_alert": {"title": "盘中异动", "icon": "⚡", "order": 1},
    "candidate": {"title": "候选箱", "icon": "📋", "order": 2},
}
_PRIORITY_MARK = {"P0": "🔴", "P1": "🔴", "P2": "🟡", "P3": "⚪"}


def _opt_in_guard(env: dict[str, str]) -> str | None:
    if env.get("U27_NOTIFICATIONS_ENABLED") != "true":
        return "notifications_disabled"
    if env.get("U27_NOTIFICATIONS_APPROVED") != "true":
        return "owner_approval_required"
    return None


def _delivery_guard(env: dict[str, str], window_check: Callable[[], bool] | None = None) -> str | None:
    reason = _opt_in_guard(env)
    if reason:
        return reason
    check = window_check or is_market_notification_window
    try:
        if check() is not True:
            return "outside_market_notification_window"
    except Exception:
        return "market_window_unknown"
    return None


@contextmanager
def _file_lock(lock_path: Path, *, blocking: bool):
    """Use a kernel advisory lock; process death releases it without stale-file unlink races."""
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    acquired = False
    try:
        flags = fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB)
        try:
            fcntl.flock(fd, flags)
            acquired = True
        except BlockingIOError:
            pass
        if acquired:
            os.ftruncate(fd, 0)
            os.write(fd, f"{os.getpid()} {time.time()} {uuid.uuid4().hex}".encode("ascii"))
        yield acquired
    finally:
        if acquired:
            fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


@contextmanager
def _worker_lock(directory: Path):
    """Serialize workers with an OS lock; kernel releases it if a worker dies."""
    with _file_lock(directory / ".worker.lock", blocking=False) as acquired:
        yield acquired

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + "." + uuid.uuid4().hex + ".tmp")
    try:
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    finally:
        try:
            tmp.unlink()
        except FileNotFoundError:
            pass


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
                        "reason": str(item.get("reason") or "")[:300],
                        "source_date": source_date,
                        "source_collected_at": fact_ref.get("collected_at"),
                        "priority": (str(item.get("priority") or item.get("severity") or "").upper()
                                     if str(item.get("priority") or item.get("severity") or "").upper()
                                     in ("P0", "P1", "P2", "P3")
                                     else ("P1" if box == "recommend" else "P2")),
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
                    "priority": "P1",
                })
    order = {"P1": 0, "P2": 1, "P3": 2}
    return sorted(events, key=lambda x: (order.get(x["priority"], 9), x["unit_id"], x["symbol"]))


def _render_message(events: list[dict[str, Any]], day: str, now_label: str) -> dict[str, str]:
    """Render the outbound notification. Display only Chinese unit names, never the internal unit_id."""
    has_p1 = any(e["priority"] == "P1" for e in events)
    tag_mark = "🔴" if has_p1 else "🟡"
    tag = "重点关注" if has_p1 else "候选观察"
    title = f"【{tag_mark} {tag}】A股新增候选观察｜{day}"
    if now_label:
        title += f" {now_label}"

    groups: dict[str, list[dict[str, Any]]] = {}
    for ev in events:
        groups.setdefault(ev["box"], []).append(ev)

    lines = ["> 各独立单元新增的公开研究观察，仅供复核，不构成买卖指令。", ""]
    for box in sorted(groups, key=lambda b: _BOX_META.get(b, {}).get("order", 9)):
        meta = _BOX_META.get(box, {"title": box, "icon": "•"})
        lines.append(f"{meta['icon']} **{meta['title']}**")
        for ev in groups[box][:30]:
            unit_name = UNIT_NAMES.get(ev["unit_id"], "研究单元")
            score = f"｜{ev['score']}分" if ev.get("score") is not None else ""
            pmark = _PRIORITY_MARK.get(ev["priority"], "⚪")
            stock_name = ev.get("name", "")
            lines.append(f"{pmark} **{unit_name}** {stock_name}（{ev['symbol']}）{score}")
            if ev.get("reason"):
                lines.append(f"　依据：{ev['reason']}")
            lines.append(f"　事实日期：{ev.get('source_date') or 'UNKNOWN'}｜采集时间：{ev.get('source_collected_at') or 'UNKNOWN'}")
        lines.append("")
    if len(events) > 30:
        lines.append(f"另有 {len(events) - 30} 条新增事件，详见当日盘中简报。")
    lines.append("———")
    lines.append("推送通道：PushPlus → QQ邮箱 → 微信公众号。")
    lines.append("服务商 accepted 仅代表接受请求，不等于手机/收件箱实际送达。")
    return {"title": title.strip(), "content": "\n".join(lines).strip()}


def enqueue_fresh_events(outputs: dict[str, dict[str, Any]], day: str, root: str | Path,
                         now_label: str = "", env: dict[str, str] | None = None,
                         mode: str = "normal") -> dict[str, Any]:
    """Persist fresh public events only after explicit opt-in; never sends from U27."""
    env = os.environ if env is None else env
    if mode != "normal":
        return {"status": "disabled", "reason": "non_normal_mode", "event_count": 0}
    if not _valid_day(day):
        return {"status": "rejected", "reason": "invalid_day", "event_count": 0}
    opt_in = _opt_in_guard(env)
    if opt_in:
        return {"status": "disabled", "reason": opt_in, "event_count": 0}
    events = build_fresh_events(outputs, day)
    if not events:
        return {"status": "no_new_events", "event_count": 0}
    outbox = Path(root) / OUTBOX_RELATIVE
    outbox.mkdir(parents=True, exist_ok=True)
    with _file_lock(outbox / ".enqueue.lock", blocking=True) as lock_acquired:
        if not lock_acquired:
            return {"status": "busy", "event_count": 0}
        seen_keys: set[str] = set()
        if outbox.exists():
            for existing_path in outbox.glob("*.json"):
                try:
                    existing = json.loads(existing_path.read_text(encoding="utf-8"))
                    seen_keys.update(str(key) for key in (existing.get("event_keys") or []))
                except (OSError, json.JSONDecodeError, AttributeError):
                    continue
        events = [event for event in events if event["key"] not in seen_keys]
        if not events:
            return {"status": "already_queued", "event_count": 0}
        keys = sorted(event["key"] for event in events)
        message_id = hashlib.sha256("|".join(keys).encode("utf-8")).hexdigest()
        path = outbox / f"{message_id}.json"
        if path.exists():
            return {"status": "already_queued", "message_id": message_id, "event_count": len(events)}
        priority = "P1" if any(e["priority"] == "P1" for e in events) else "P2"
        rendered = _render_message(events, day, now_label)
        message = {
            "schema_version": 1, "message_id": message_id, "day": day, "message_type": "event", "priority": priority,
            "title": rendered["title"], "content": rendered["content"], "event_keys": keys,
            "event_count": len(events), "created_at": _now(), "status": "queued",
            "next_channel_index": 0, "attempts": [], "final_status": None,
        }
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            return {"status": "already_queued", "message_id": message_id, "event_count": len(events)}
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(message, handle, ensure_ascii=False, indent=2)
        return {"status": "queued", "message_id": message_id, "event_count": len(events),
                "outbox_file": str(path.relative_to(Path(root)))}


def enqueue_report_event(report_type: str, day: str, report_path: str | Path,
                         root: str | Path, env: dict[str, str] | None = None,
                         mode: str = "normal",
                         window_state_check: Callable[[str], str] | None = None) -> dict[str, Any]:
    """Queue one same-day public U27 report; only its own named window can deliver it."""
    env = os.environ if env is None else env
    if mode != "normal":
        return {"status": "disabled", "reason": "non_normal_mode"}
    if not _valid_day(day):
        return {"status": "rejected", "reason": "invalid_day"}
    if report_type not in REPORT_MESSAGE_TYPES:
        return {"status": "rejected", "reason": "invalid_report_type"}
    opt_in = _opt_in_guard(env)
    if opt_in:
        return {"status": "disabled", "reason": opt_in}
    state = (window_state_check or report_notification_window_state)(report_type)
    if state != "open":
        return {"status": "not_queued", "reason": f"report_window_{state}"}

    root_path = Path(root).resolve()
    source_path = Path(report_path)
    if not source_path.is_absolute():
        source_path = root_path / source_path
    try:
        source_path = source_path.resolve()
        source_path.relative_to(root_path)
    except (OSError, ValueError):
        return {"status": "rejected", "reason": "report_path_outside_root"}
    try:
        content = source_path.read_text(encoding="utf-8").strip()
    except OSError:
        return {"status": "rejected", "reason": "report_file_missing"}
    if not content:
        return {"status": "rejected", "reason": "report_file_empty"}

    titles = {
        "morning_report": f"A股盘前早报｜{day}",
        "close_watch_report": f"A股尾盘观察｜{day}",
        "closing_report": f"A股收盘复盘｜{day}",
    }
    event_key = f"{day}|{report_type}|u27_display|report"
    message_id = hashlib.sha256(event_key.encode("utf-8")).hexdigest()
    outbox = root_path / OUTBOX_RELATIVE
    outbox.mkdir(parents=True, exist_ok=True)
    with _file_lock(outbox / ".enqueue.lock", blocking=True) as lock_acquired:
        if not lock_acquired:
            return {"status": "busy", "event_count": 0}
        for existing_path in outbox.glob("*.json"):
            try:
                existing = json.loads(existing_path.read_text(encoding="utf-8"))
                if event_key in (existing.get("event_keys") or []):
                    return {"status": "already_queued", "message_id": message_id, "event_count": 1}
            except (OSError, json.JSONDecodeError, AttributeError):
                continue
        path = outbox / f"{message_id}.json"
        message = {
            "schema_version": 1, "message_id": message_id, "day": day,
            "message_type": report_type, "priority": "P2",
            "title": titles[report_type], "content": content[:12000],
            "event_keys": [event_key], "event_count": 1, "created_at": _now(),
            "status": "queued", "next_channel_index": 0, "attempts": [],
            "final_status": None,
        }
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            return {"status": "already_queued", "message_id": message_id, "event_count": 1}
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(message, handle, ensure_ascii=False, indent=2)
        return {"status": "queued", "message_id": message_id, "event_count": 1,
                "message_type": report_type, "outbox_file": str(path.relative_to(root_path))}


def _read_json_response(response: Any) -> dict[str, Any]:
    return json.loads(response.read(16384).decode("utf-8", "replace"))


def _first_env(env: dict[str, str], *names: str, default: str = "") -> str:
    """Read the first non-empty provider setting, preserving legacy repository secret names."""
    for name in names:
        value = env.get(name)
        if value is not None and str(value).strip():
            return str(value).strip()
    return default


def send_qq_email(title: str, content: str, env: dict[str, str] | None = None,
                  smtp_factory: Callable[..., Any] | None = None,
                  window_check: Callable[[], bool] | None = None) -> dict[str, Any]:
    env = os.environ if env is None else env
    user = _first_env(env, "QQ_SMTP_USER", "SMTPUSER", "SMTP_USER")
    password = _first_env(env, "QQ_SMTP_PASSWORD", "SMTPPASS", "SMTP_PASSWORD")
    recipient = _first_env(env, "QQ_SMTP_TO", "MAILTO", "SMTP_TO", default=user)
    host = _first_env(env, "QQ_SMTP_HOST", "SMTPHOST", "SMTP_HOST", default="smtp.qq.com")
    port = _first_env(env, "QQ_SMTP_PORT", "SMTPPORT", "SMTP_PORT", default="465")
    if not user or not password or not recipient:
        return {"status": "not_configured", "provider": "qq_email"}
    blocked = _delivery_guard(env, window_check)
    if blocked:
        return {"status": "blocked", "provider": "qq_email", "reason": blocked}
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = user, recipient, title
    # 邮件按纯文本投递：去掉 Markdown 加粗标记，避免星号裸露；emoji 与分组符号保留。
    message.set_content(content.replace("**", ""))
    factory = smtp_factory or smtplib.SMTP_SSL
    try:
        with factory(host, int(port), timeout=15) as smtp:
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
                  opener: Callable[..., Any] | None = None,
                  window_check: Callable[[], bool] | None = None) -> dict[str, Any]:
    env = os.environ if env is None else env
    token = _first_env(env, "PUSHPLUS_TOKEN", "PUSHPLUSTOKEN")
    if not token:
        return {"status": "not_configured", "provider": "pushplus"}
    blocked = _delivery_guard(env, window_check)
    if blocked:
        return {"status": "blocked", "provider": "pushplus", "reason": blocked}
    open_url = opener or urllib.request.urlopen
    payload = {"token": token, "title": title, "content": content,
               "template": "markdown", "channel": "wechat"}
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
            if isinstance(data, dict):
                receipt_id = data.get("shortCode")
            elif isinstance(data, str):
                # PushPlus returns asynchronous receipt IDs as a string; rule-based
                # multi-channel sends may return comma-separated IDs.
                receipt_id = data.strip() or None
            else:
                receipt_id = None
            return {"status": "accepted", "provider": "pushplus",
                    "api_code": code, "receipt_id": receipt_id,
                    "delivery_state": "pending_confirmation" if receipt_id else "receipt_unavailable"}
        return {"status": "failed", "provider": "pushplus", "api_code": code,
                "api_message": str(result.get("msg", "no-message"))[:120]}
    except (TimeoutError, OSError) as exc:
        return {"status": "unknown", "provider": "pushplus",
                "error_type": type(exc).__name__}
    except Exception as exc:  # noqa: BLE001
        return {"status": "failed", "provider": "pushplus",
                "error_type": type(exc).__name__}


def send_wechat_official(title: str, content: str, env: dict[str, str] | None = None,
                         opener: Callable[..., Any] | None = None,
                         window_check: Callable[[], bool] | None = None) -> dict[str, Any]:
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
    blocked = _delivery_guard(env, window_check)
    if blocked:
        return {"status": "blocked", "provider": "wechat_official", "reason": blocked}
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
          opener: Callable[..., Any] | None,
          window_check: Callable[[], bool] | None = None) -> dict[str, Any]:
    if channel == "qq_email":
        return send_qq_email(message["title"], message["content"], env, smtp_factory, window_check)
    if channel == "pushplus":
        return send_pushplus(message["title"], message["content"], env, opener, window_check)
    if channel == "wechat_official":
        return send_wechat_official(message["title"], message["content"], env, opener, window_check)
    return {"status": "failed", "provider": channel, "error_type": "unknown_channel"}


def process_outbox(root: str | Path, env: dict[str, str] | None = None,
                   smtp_factory: Callable[..., Any] | None = None,
                   opener: Callable[..., Any] | None = None,
                   window_check: Callable[[], bool] | None = None) -> dict[str, int]:
    """Worker only: default-off, owner-approved, typed-window, receipt-aware fallback."""
    env = os.environ if env is None else env
    directory = Path(root) / OUTBOX_RELATIVE
    counts = {"processed": 0, "accepted": 0, "failed": 0, "unknown": 0,
              "not_configured": 0, "deferred": 0, "disabled": 0, "busy": 0,
              "stale": 0, "expired_window": 0}
    opt_in = _opt_in_guard(env)
    if opt_in:
        counts["disabled"] = 1
        return counts
    if not directory.exists():
        return counts
    with _worker_lock(directory) as lock_acquired:
        if not lock_acquired:
            counts["busy"] = 1
            return counts
        for path in sorted(directory.glob("*.json")):
            if counts["processed"] >= 5:
                break
            try:
                message = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if not isinstance(message, dict) or message.get("status") not in ("queued", "sending"):
                continue
            message_day = _valid_day(message.get("day"))
            try:
                current_day = _valid_day(today_str())
            except Exception:
                current_day = None
            if not message_day or not current_day or message_day != current_day:
                # Fail closed: never deliver yesterday's or legacy undated notifications in a later session.
                message["status"] = "complete"
                message["final_status"] = "stale"
                message["completed_at"] = _now()
                message["last_error_type"] = "stale_message_day"
                _atomic_json(path, message)
                counts["stale"] += 1
                counts["processed"] += 1
                continue
            message_type = str(message.get("message_type") or "event")
            if message_type != "event" and message_type not in REPORT_MESSAGE_TYPES:
                message["status"] = "complete"
                message["final_status"] = "invalid_message_type"
                message["completed_at"] = _now()
                _atomic_json(path, message)
                counts["failed"] += 1
                counts["processed"] += 1
                continue
            if message_type in REPORT_MESSAGE_TYPES:
                report_state = report_notification_window_state(message_type)
                if report_state in {"expired", "closed"} and not _report_window_exempt(env, message_type):
                    attempts = message.setdefault("attempts", [])
                    if attempts and attempts[-1].get("status") == "sending":
                        attempts[-1].update({
                            "status": "unknown", "receipt_at": _now(),
                            "error_type": "worker_interrupted",
                        })
                    has_unknown_attempt = any(a.get("status") == "unknown" for a in attempts)
                    message["status"] = "complete"
                    message["final_status"] = "unknown" if has_unknown_attempt else "expired_window"
                    message["completed_at"] = _now()
                    message["last_error_type"] = (
                        "report_window_closed_after_unknown_attempt"
                        if has_unknown_attempt else f"report_window_{report_state}"
                    )
                    _atomic_json(path, message)
                    counts["unknown" if has_unknown_attempt else "expired_window"] += 1
                    counts["processed"] += 1
                    continue
                message_window_check = window_check or (
                    lambda report_type=message_type: is_market_report_notification_window(report_type)
                )
            else:
                message_window_check = window_check
            # Count only real same-day queued messages as deferred. Expire stale
            # messages above even outside market hours; never send them.
            blocked = _delivery_guard(env, message_window_check)
            if blocked:
                counts["deferred"] += 1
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
            while int(message.get("next_channel_index", 0)) < len(CHANNELS):
                index = int(message.get("next_channel_index", 0))
                channel = CHANNELS[index]
                blocked = _delivery_guard(env, message_window_check)
                if blocked:
                    message["status"] = "queued"
                    _atomic_json(path, message)
                    counts["deferred"] += 1
                    break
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
                result = _send(channel, message, env, smtp_factory, opener, message_window_check)
                attempt.update(result)
                attempt["receipt_at"] = _now()
                if result.get("status") == "blocked":
                    message.setdefault("attempts", []).pop()
                    message["next_channel_index"] = index
                    message["status"] = "queued"
                    message["last_deferred_reason"] = result.get("reason")
                    _atomic_json(path, message)
                    counts["deferred"] += 1
                    break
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
            if message.get("status") == "queued" and message.get("final_status") is None:
                _atomic_json(path, message)
                continue
            if message.get("final_status") in counts:
                counts[message["final_status"]] += 1
            counts["processed"] += 1
            _atomic_json(path, message)
        return counts
