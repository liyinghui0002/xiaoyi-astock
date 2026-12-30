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
import hashlib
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

# 段 75 / NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001：
# 云仓治理侧（ai-cloud-workstation/governance/task-index-operational-activity.mjs
# 的 collectNotificationReceipts）已明确 "accepted means provider acceptance,
# not device receipt"。本入口只做只读元数据分层与可选跨仓脱敏摘要对账，
# 不联网、不改 outbox、不推断设备送达。
DELIVERY_LAYERING_RULE = "NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001"
DELIVERY_LAYER_STATES = (
    "no_receipt_data",
    "provider_accepted_without_device_proof",
    "provider_accepted_with_stale",
    "no_provider_acceptance",
    "invalid_report",
)
CROSS_REPO_STATES = (
    "summary_not_supplied",
    "summary_shape_invalid",
    "summary_incomplete",
    "window_scope_mismatch",
    "counts_aligned",
    "counts_mismatch",
)
DELIVERY_LAYER_NOTES = {
    "no_receipt_data": "outbox 无回执记录，不做任何送达推断",
    "provider_accepted_without_device_proof": "存在 provider accepted 回执，但公共仓 outbox 契约无设备送达证据字段",
    "provider_accepted_with_stale": "provider accepted 与 stale/未发送回执并存，分层统计不互相抵消",
    "no_provider_acceptance": "有回执但无 provider accepted，仍不推断设备送达",
    "invalid_report": "审计报告形状非法，fail closed 不输出分层结论",
}
CROSS_REPO_NOTES = {
    "summary_not_supplied": "调用方未提供云仓脱敏摘要，绝不自行 fetch 或臆造对账结论",
    "summary_shape_invalid": "云仓摘要缺必需键/类型不合法，fail closed 不比对",
    "summary_incomplete": "云仓摘要 complete 非 True（扫描不完整），不比对",
    "window_scope_mismatch": "本地 --days（按 day 键末 N 个）与摘要 window_days（日历窗口）非严格等价，仅作指示性对账",
    "counts_aligned": "在相同 days 指示性范围内，记录数与 accepted/stale 分层计数一致",
    "counts_mismatch": "在相同 days 指示性范围内出现计数差异，列出 mismatch_keys 供人工复核",
}
DELIVERY_LAYER_HINTS = {
    "no_receipt_data": "保持 U27 default-off 纪律；真实外发与设备送达证据仍须单独授权与验收",
    "provider_accepted_without_device_proof": "provider 接受不等于设备收到；设备送达须有独立证据，不把 accepted 写成已送达",
    "provider_accepted_with_stale": "分别复核 accepted 与 stale 两类，不用 accepted 覆盖 stale",
    "no_provider_acceptance": "复核渠道凭据/窗口/失败态，不据此推断任何送达",
    "invalid_report": "先修复审计输入形状，再复跑本入口",
}
INVALID_SUMMARY_SENTINEL = {"__shape_invalid__": True}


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


def load_messages(directory: Path,
                   exclude_names: set[str] | None = None) -> list[dict[str, Any]]:
    if not directory.is_dir():
        return []
    rows: list[dict[str, Any]] = []
    for path in sorted(directory.glob("*.json")):
        if exclude_names and path.name in exclude_names:
            # 段 75: 调用方把云仓脱敏摘要放在 --dir 内时，不得把它当回执读。
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            rows.append(data)
    return rows


def _safe_int(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        return 0
    return value


def delivery_layering_attribution(report: dict[str, Any],
                                  governance_summary: dict[str, Any] | None = None,
                                  *, days: int | None = None) -> dict[str, Any]:
    """段 75 只读纯内容判定：零 IO、零网络、无时钟、不读 outbox、不改回执。

    只消费已生成的审计报告 dict 与调用方显式提供的云仓脱敏摘要 dict；
    不把 provider accepted 解释为设备送达，也不自行获取云仓状态。
    """
    totals = report.get("totals") if isinstance(report, dict) else None
    by_day = report.get("by_day") if isinstance(report, dict) else None
    valid = isinstance(totals, dict) and isinstance(by_day, dict)
    messages = _safe_int(totals.get("messages")) if valid else 0
    accepted = _safe_int(totals.get("accepted")) if valid else 0
    stale = _safe_int(totals.get("stale")) if valid else 0
    if not valid:
        state = "invalid_report"
    elif messages <= 0:
        state = "no_receipt_data"
    elif accepted > 0 and stale > 0:
        state = "provider_accepted_with_stale"
    elif accepted > 0:
        state = "provider_accepted_without_device_proof"
    else:
        state = "no_provider_acceptance"

    day_messages = day_accepted = day_stale = 0
    if valid:
        for bucket in by_day.values():
            if not isinstance(bucket, dict):
                continue
            day_messages += _safe_int(bucket.get("messages"))
            final = bucket.get("by_final_status")
            if isinstance(final, dict):
                day_accepted += _safe_int(final.get("accepted"))
                day_stale += _safe_int(final.get("stale"))

    cross_state = "summary_not_supplied"
    mismatch_keys: list[str] = []
    if governance_summary is not None:
        summary = governance_summary if isinstance(governance_summary, dict) else INVALID_SUMMARY_SENTINEL
        required = ("complete", "status", "window_days", "records_in_window", "totals", "note")
        gov_totals = summary.get("totals")
        if any(k not in summary for k in required) or not isinstance(gov_totals, dict):
            cross_state = "summary_shape_invalid"
        elif summary.get("complete") is not True:
            cross_state = "summary_incomplete"
        else:
            window_days = summary.get("window_days")
            records = summary.get("records_in_window")
            gov_final = gov_totals.get("by_final_status")
            if (not isinstance(window_days, int) or isinstance(window_days, bool) or window_days <= 0
                    or not isinstance(records, int) or isinstance(records, bool) or records < 0
                    or not isinstance(gov_final, dict)):
                cross_state = "summary_shape_invalid"
            elif days is None or days <= 0 or days != window_days:
                cross_state = "window_scope_mismatch"
            else:
                gov_accepted = _safe_int(gov_final.get("accepted"))
                gov_stale = _safe_int(gov_final.get("stale"))
                if day_messages != records:
                    mismatch_keys.append("records_in_window")
                if day_accepted != gov_accepted:
                    mismatch_keys.append("accepted")
                if day_stale != gov_stale:
                    mismatch_keys.append("stale")
                cross_state = "counts_mismatch" if mismatch_keys else "counts_aligned"

    return {
        "rule": DELIVERY_LAYERING_RULE,
        "state": state,
        "state_note": DELIVERY_LAYER_NOTES[state],
        "cross_repo_state": cross_state,
        "cross_repo_note": CROSS_REPO_NOTES[cross_state],
        "next_check_hint": DELIVERY_LAYER_HINTS[state],
        "observed": {
            "messages": messages,
            "provider_accepted": accepted,
            "stale": stale,
            "day_messages": day_messages,
            "day_provider_accepted": day_accepted,
            "day_stale": day_stale,
            "compared_scope": "day_keys_last_N" if days and days > 0 else "all_day_keys",
        },
        "mismatch_keys": mismatch_keys,
        "device_delivery_proven": False,
        "provider_acceptance_is_device_delivery": False,
        "device_delivery_evidence_fields": [],
        "asserts_external_delivery": False,
        "changes_outbox": False,
        "writes_receipts": False,
        "calls_github": False,
        "triggers_schedule": False,
        "non_gate": True,
    }


def _attempt_correlation(messages: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return opt-in, metadata-only correlation; never expose raw provider receipt IDs."""
    rows: list[dict[str, Any]] = []
    for msg in messages:
        message_id = str(msg.get("message_id") or "")
        if not message_id:
            continue
        for attempt in msg.get("attempts") or []:
            if not isinstance(attempt, dict):
                continue
            raw_receipt = attempt.get("receipt_id")
            receipt_shape_invalid = raw_receipt is not None and not isinstance(raw_receipt, str)
            if isinstance(raw_receipt, str):
                receipt_parts = [part.strip() for part in raw_receipt.split(",") if part.strip()]
            else:
                # Outbox contract is string | null; malformed values are not receipt IDs.
                receipt_parts = []
            fingerprints = [
                hashlib.sha256(part.encode("utf-8")).hexdigest()[:16]
                for part in receipt_parts
            ]
            rows.append({
                "day": str(msg.get("day") or "unknown"),
                "message_id": message_id,
                "attempt_id": str(attempt.get("attempt_id") or "") or None,
                "channel": str(attempt.get("channel") or "unknown"),
                "provider": str(attempt.get("provider") or "") or None,
                "status": str(attempt.get("status") or "unknown"),
                "attempted_at": attempt.get("attempted_at"),
                "receipt_at": attempt.get("receipt_at"),
                "api_code": str(attempt.get("api_code")) if attempt.get("api_code") is not None else None,
                "delivery_state": str(attempt.get("delivery_state") or "") or None,
                "receipt_count": len(fingerprints),
                "receipt_shape_invalid": receipt_shape_invalid,
                "receipt_fingerprints": fingerprints,
            })
    return rows


def audit(messages: list[dict[str, Any]], now: datetime | None = None,
          days: int | None = None, *,
          governance_summary: dict[str, Any] | None = None,
          include_attempt_correlation: bool = False) -> dict[str, Any]:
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
    result = {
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
    if include_attempt_correlation:
        # Opt-in only: receipt IDs are query-capable provider references; expose hashes, never raw values.
        result["attempt_correlation_note"] = "LOCAL_ONLY: fingerprints are pseudonymous correlation aids, not anonymization; do not publish this opt-in output."
        correlation_days = set(by_day)
        correlation_messages = [
            msg for msg in messages
            if str(msg.get("day") or "unknown") in correlation_days
        ]
        result["attempt_correlation"] = _attempt_correlation(correlation_messages)
    if governance_summary is not None:
        # 段 75: 仅调用方显式提供云仓脱敏摘要时追加，旧输出契约逐字不变。
        result["delivery_layering"] = delivery_layering_attribution(
            result, governance_summary, days=days)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="U27 notification outbox audit (read-only).")
    parser.add_argument("--dir", default=str(DEFAULT_DIR))
    parser.add_argument("--days", type=int, default=0, help="keep last N days (0=all)")
    parser.add_argument("--now", default=None, help="ISO timestamp for deterministic output")
    parser.add_argument("--include-attempt-correlation", action="store_true",
                        help="Opt-in LOCAL-ONLY correlation view; raw receipt IDs are not printed, hashes remain pseudonymous.")
    parser.add_argument("--governance-summary", default=None,
                        help="Caller-supplied sanitized cloud governance summary JSON path; "
                             "omitting it yields summary_not_supplied, never a fetch.")
    args = parser.parse_args(argv)
    now = _parse_ts(args.now) if args.now else None
    summary = None
    exclude_names = None
    if args.governance_summary:
        summary_path = Path(args.governance_summary)
        if summary_path.resolve().parent == Path(args.dir).resolve():
            exclude_names = {summary_path.name}
        try:
            summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            summary = INVALID_SUMMARY_SENTINEL
    messages = load_messages(Path(args.dir), exclude_names=exclude_names)
    print(json.dumps(audit(messages, now=now, days=args.days,
                           governance_summary=summary,
                           include_attempt_correlation=args.include_attempt_correlation),
                          ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
