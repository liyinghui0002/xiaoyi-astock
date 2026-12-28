#!/usr/bin/env python3
"""Read-only audit: U27 通知 outbox 回执概览（阶段5 第3项）。

读 reports/notifications/outbox/*.json（U27 写入的通知回执），按 day 汇总：
- 消息数 / status 分布 / final_status 分布
- 各通道 attempts 分布（qq_email / pushplus / wechat_mp）
- queued 数量与最老 queued 等待时长（相对 --now）

只读：不发送、不改回执、不写 outbox、不联网、不输出正文内容（只输出元数据）。
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

DEFAULT_DIR = _REPO_ROOT / "reports" / "notifications" / "outbox"
CHANNELS = ("qq_email", "pushplus", "wechat_mp")


def _parse_ts(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    text = value.strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def load_messages(directory: Path) -> list[dict[str, Any]]:
    if not directory.is_dir():
        return []
    rows: list[dict[str, Any]] = []
    for path in sorted(directory.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            rows.append(data)
    return rows


def audit(messages: list[dict[str, Any]], now: datetime | None = None,
          days: int | None = None) -> dict[str, Any]:
    now = now or datetime.now(timezone.utc)
    by_day: dict[str, dict[str, Any]] = {}
    queued_details: list[dict[str, Any]] = []
    totals = {"messages": 0, "queued": 0, "accepted": 0, "failed": 0, "unknown": 0,
              "not_configured": 0, "stale": 0, "complete": 0}
    channel_counts: dict[str, dict[str, int]] = {}

    for msg in messages:
        day = str(msg.get("day") or "unknown")
        status = str(msg.get("status") or "unknown")
        final_status = msg.get("final_status")
        bucket = by_day.setdefault(day, {
            "messages": 0, "by_status": {}, "by_final_status": {},
            "channels": {}, "queued": 0,
        })
        bucket["messages"] += 1
        bucket["by_status"][status] = bucket["by_status"].get(status, 0) + 1
        if isinstance(final_status, str) and final_status:
            bucket["by_final_status"][final_status] = bucket["by_final_status"].get(final_status, 0) + 1
            if final_status in totals:
                totals[final_status] += 1
        totals["messages"] += 1
        if status == "complete":
            totals["complete"] += 1
        if status in ("queued", "sending"):
            bucket["queued"] += 1
            totals["queued"] += 1
            created = _parse_ts(msg.get("created_at"))
            age = round((now - created).total_seconds() / 3600.0, 1) if created else None
            queued_details.append({
                "message_id": str(msg.get("message_id") or "")[:16],
                "day": day, "status": status, "priority": msg.get("priority"),
                "created_at": msg.get("created_at"), "age_hours": age,
            })
        for attempt in msg.get("attempts") or []:
            if not isinstance(attempt, dict):
                continue
            channel = str(attempt.get("channel") or "unknown")
            astatus = str(attempt.get("status") or "unknown")
            bucket["channels"].setdefault(channel, {})
            bucket["channels"][channel][astatus] = bucket["channels"][channel].get(astatus, 0) + 1
            channel_counts.setdefault(channel, {})
            channel_counts[channel][astatus] = channel_counts[channel].get(astatus, 0) + 1

    if days is not None and days > 0:
        keep = sorted(by_day.keys())[-days:]
        by_day = {k: by_day[k] for k in keep}

    oldest = max((q["age_hours"] for q in queued_details if q["age_hours"] is not None), default=None)
    return {
        "tool": "notification_outbox_audit",
        "scope": "read_only_audit",
        "note": "只读概览：不发送、不改回执、不联网、不输出正文内容",
        "as_of": now.isoformat(),
        "totals": totals,
        "channels": channel_counts,
        "queued": queued_details,
        "oldest_queued_age_hours": oldest,
        "by_day": by_day,
        "status": "ok" if messages else "no_data",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="U27 notification outbox audit (read-only).")
    parser.add_argument("--dir", default=str(DEFAULT_DIR))
    parser.add_argument("--days", type=int, default=0, help="keep last N days (0=all)")
    parser.add_argument("--now", default=None, help="ISO timestamp for deterministic output")
    args = parser.parse_args(argv)
    messages = load_messages(Path(args.dir))
    now = _parse_ts(args.now) if args.now else None
    print(json.dumps(audit(messages, now=now, days=args.days), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
