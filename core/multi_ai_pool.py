"""多 AI 共享池（只读公开资讯与 U29 观察；只追加结构化推荐；不推微信）。

边界（与 RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001 / MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001 一致）：
- 只读：共享池已公开的资讯类摘要（U10/U12/U15/U13 等）与 U29 风险观察摘要；
- 只写：扁平白名单字段（ai_id/unit_id/data_date/symbol/name/box/score/model/rule_version/created_at），
  extra 白名单（reason/risk_note/consensus_units + B 类溯源字段，见 MULTI_AI_B_FIELDS_SCHEMA_001），
  拒绝自由文本、嵌套对象、U08 别名/持仓/凭证字段、超长字符串；
- 不调用 U27、不写通知 outbox、不产生买卖建议、不覆盖主系统单元输出；
- 本池只用于"多模型推演结果对比与自我升级参考"，不自动改策略/阈值。

存储：data/multi_ai_pool/recommendations.jsonl（append-only，幂等去重）。
"""
from __future__ import annotations

import json
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from . import pool
from .clock import now_iso, today_str
from .config import DATA

_WLOCK = threading.Lock()
AI_ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,31}$")
UNIT_ID_RE = re.compile(r"^u\d{2}_[a-z0-9_]+$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SYMBOL_RE = re.compile(r"^(sh|sz|bj)\d{6}$")
BOXES = ("recommend", "candidate", "watch", "pending")
NAME_MAX = 32
MODEL_MAX = 64
FORBIDDEN_SUBSTRINGS = (
    "position", "shares", "cost", "token", "secret", "password", "credential",
    "api_key", "apikey", "account", "balance", "holding",
)
# ---- B 类字段（MULTI_AI_SCHEMA_MAPPING_001 → MULTI_AI_B_FIELDS_SCHEMA_001 落地，段 65）----
# 字段级白名单：池 extra 白名单 + 导出；仅 platform/data_mode 另进 snapshot 中转（映射表约定）。
# 本层是 B 类字段校验的唯一语义源（导出/中转复用 validate_b_field，不重实现枚举）。
B_EXTRA_FIELDS = (
    "account_label", "platform", "model_call_mode", "model_identity_status",
    "inference_mode", "data_mode", "as_of", "collected_at", "run_id", "snapshot_id",
)
PLATFORMS = ("xiaoyi_work", "other", "unknown")
MODEL_CALL_MODES = ("fixed", "auto", "unknown")
MODEL_IDENTITY_STATUSES = ("verified", "platform_declared", "auto_unresolved", "unknown")
INFERENCE_MODES = (
    "local_verified", "hosted_api", "platform_managed", "auto_unresolved", "unknown",
)
DATA_MODES = ("post_close_historical", "live_intraday", "replay", "unknown")
ACCOUNT_LABEL_MAX = 32
ISO_TIME_MAX = 32
SHORT_ID_MAX = 64
ISO_TIME_RE = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:?\d{2})?)?$")
SHORT_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")
# extra 白名单 = 既有三个合法 key + B 类字段（未知 key 拒绝，防自由文本/任意字段入池）
EXTRA_KEYS = ("reason", "risk_note", "consensus_units") + B_EXTRA_FIELDS
_B_ENUM_FIELDS = {
    "platform": PLATFORMS,
    "model_call_mode": MODEL_CALL_MODES,
    "model_identity_status": MODEL_IDENTITY_STATUSES,
    "inference_mode": INFERENCE_MODES,
    "data_mode": DATA_MODES,
}
# 只读资讯类单元（公开摘要）
DIGEST_UNITS = ("u10_announcement", "u12_risk_profile", "u13_fund_flow", "u15_global_review")
U29_UNIT = "u29_early_risk"
DIGEST_ITEM_FIELDS = ("symbol", "name", "box", "score", "reason_code", "source_ids")
U29_FIELDS = ("symbol", "name", "box", "score", "source_ids", "risks")


def pool_dir(mode: str = "normal") -> Path:
    base = DATA / ("multi_ai_pool-test" if mode == "test" else "multi_ai_pool")
    base.mkdir(parents=True, exist_ok=True)
    return base


def _records_path(mode: str = "normal") -> Path:
    return pool_dir(mode) / "recommendations.jsonl"


def _safe_str(value: Any, max_len: int) -> str | None:
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text or len(text) > max_len:
        return None
    if any(tok in text.lower() for tok in FORBIDDEN_SUBSTRINGS):
        return None
    return text


def _safe_score(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if not (-1000.0 <= num <= 1000.0):
        return None
    return round(num, 2)


def _reject_nested(payload: dict[str, Any]) -> bool:
    for key, value in payload.items():
        if isinstance(value, (dict, list)):
            return True
        # B 类白名单 key 自身豁免子串检查（account_label 含 "account"），其值由 validate_b_field 校验
        if key in B_EXTRA_FIELDS:
            continue
        if any(tok in str(key).lower() for tok in FORBIDDEN_SUBSTRINGS):
            return True
    return False


def validate_b_field(key: str, value: Any) -> str | None:
    """B 类字段单一校验源：合法返回 None，否则返回拒绝原因码。

    枚举字段只收映射表登记的有限枚举；account_label 禁邮箱（@）与敏感子串；
    as_of/collected_at 为 ISO 时间（日期或带时区时间）；run_id/snapshot_id 为短 ID
    （仅字母数字 . _ : -，禁路径/URL）。未知字段直接拒绝。
    """
    if key == "account_label":
        if not isinstance(value, str):
            return "account_label_not_string"
        text = value.strip()
        if not text or len(text) > ACCOUNT_LABEL_MAX:
            return "account_label_invalid_length"
        if "@" in text:
            return "account_label_contains_email"
        if any(tok in text.lower() for tok in FORBIDDEN_SUBSTRINGS):
            return "account_label_unsafe"
        return None
    if key in _B_ENUM_FIELDS:
        return None if value in _B_ENUM_FIELDS[key] else f"{key}_not_allowed"
    if key in ("as_of", "collected_at"):
        if (not isinstance(value, str) or len(value) > ISO_TIME_MAX
                or not ISO_TIME_RE.match(value)):
            return f"{key}_invalid_format"
        try:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return f"{key}_invalid_format"
        return None
    if key in ("run_id", "snapshot_id"):
        if (not isinstance(value, str) or len(value) > SHORT_ID_MAX
                or not SHORT_ID_RE.match(value) or "://" in value):
            return f"{key}_invalid_format"
        return None
    return "unknown_b_field"


def append_recommendation(ai_id: str, unit_id: str, symbol: str, box: str, *,
                          name: str = "", score: float | None = None,
                          model: str = "", rule_version: str = "",
                          data_date: str | None = None, mode: str = "normal",
                          extra: dict[str, Any] | None = None) -> dict[str, Any]:
    """追加一条 AI 的单元推荐（幂等：同 ai_id+unit_id+data_date+symbol+box 只记一次）。"""
    if not isinstance(ai_id, str) or not AI_ID_RE.match(ai_id):
        return {"ok": False, "reason": "invalid_ai_id"}
    if not isinstance(unit_id, str) or not UNIT_ID_RE.match(unit_id):
        return {"ok": False, "reason": "invalid_unit_id"}
    if unit_id == "u08_position_t":
        return {"ok": False, "reason": "u08_excluded"}
    if not isinstance(symbol, str) or not SYMBOL_RE.match(symbol):
        return {"ok": False, "reason": "invalid_symbol"}
    if box not in BOXES:
        return {"ok": False, "reason": "invalid_box"}
    day = data_date or today_str()
    if not isinstance(day, str) or not DATE_RE.match(day):
        return {"ok": False, "reason": "invalid_data_date"}
    safe_name = _safe_str(name, NAME_MAX) if name else ""
    if name and safe_name is None:
        return {"ok": False, "reason": "unsafe_name"}
    safe_model = _safe_str(model, MODEL_MAX) if model else ""
    if model and safe_model is None:
        return {"ok": False, "reason": "unsafe_model"}
    safe_rule = _safe_str(rule_version, MODEL_MAX) if rule_version else ""
    if rule_version and safe_rule is None:
        return {"ok": False, "reason": "unsafe_rule_version"}
    if extra is not None:
        if not isinstance(extra, dict) or _reject_nested(extra):
            return {"ok": False, "reason": "unsafe_extra"}
        if any(not isinstance(v, (str, int, float, bool)) for v in extra.values()):
            return {"ok": False, "reason": "unsafe_extra"}
        for key, value in extra.items():
            if key not in EXTRA_KEYS:
                return {"ok": False, "reason": "unsafe_extra_key"}
            if key in B_EXTRA_FIELDS:
                b_error = validate_b_field(key, value)
                if b_error:
                    return {"ok": False, "reason": b_error}
    record = {
        "ai_id": ai_id,
        "unit_id": unit_id,
        "data_date": day,
        "symbol": symbol,
        "name": safe_name or "",
        "box": box,
        "score": _safe_score(score),
        "model": safe_model or "",
        "rule_version": safe_rule or "",
        "created_at": now_iso(),
    }
    if extra:
        record["extra"] = {k: v for k, v in extra.items() if isinstance(v, (str, int, float, bool))}
    key = (ai_id, unit_id, day, symbol, box)
    path = _records_path(mode)
    with _WLOCK:
        if path.exists():
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    existing = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if (existing.get("ai_id"), existing.get("unit_id"), existing.get("data_date"),
                        existing.get("symbol"), existing.get("box")) == key:
                    return {"ok": True, "deduped": True, "record": existing}
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False, allow_nan=False) + "\n")
    return {"ok": True, "deduped": False, "record": record}


def read_recommendations(ai_id: str | None = None, *, mode: str = "normal",
                         limit: int = 500) -> list[dict[str, Any]]:
    path = _records_path(mode)
    if not path.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(item, dict):
            continue
        if ai_id and item.get("ai_id") != ai_id:
            continue
        rows.append(item)
    return rows[-limit:]


def _safe_items(payload: dict[str, Any], fields: tuple[str, ...]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    if not isinstance(payload, dict):
        return out
    boxes = payload.get("public_boxes") if isinstance(payload.get("public_boxes"), dict) else payload
    for box in BOXES:
        items = boxes.get(box)
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            row = {"box": box}
            for field in fields:
                value = item.get(field)
                if isinstance(value, str):
                    row[field] = value[:120]
                elif isinstance(value, (int, float)) and not isinstance(value, bool):
                    row[field] = value
                elif isinstance(value, list):
                    row[field] = [str(v)[:80] for v in value[:5]]
            if row.get("symbol"):
                out.append(row)
    return out


def read_public_digest(mode: str = "normal", limit: int = 30) -> dict[str, Any]:
    """只读：共享池资讯类单元的最新公开摘要（白名单字段）。"""
    digest: dict[str, list[dict[str, Any]]] = {}
    for unit_id in DIGEST_UNITS:
        records = pool.read_output_history(unit_id, mode=mode, limit=1)
        if not records:
            digest[unit_id] = []
            continue
        latest = records[-1]
        digest[unit_id] = _safe_items(latest.get("payload") or {}, DIGEST_ITEM_FIELDS)[:limit]
    return {
        "scope": "read_only_public_digest",
        "units": list(DIGEST_UNITS),
        "digest": digest,
    }


def read_u29_observations(mode: str = "normal", limit: int = 50) -> dict[str, Any]:
    """只读：U29 风险观察公开摘要（只读观察，不等同风险认定）。"""
    records = pool.read_output_history(U29_UNIT, mode=mode, limit=1)
    items: list[dict[str, Any]] = []
    if records:
        items = _safe_items(records[-1].get("payload") or {}, U29_FIELDS)[:limit]
    return {
        "scope": "read_only_u29_observation",
        "note": "U29 观察信号不等于财务造假认定；缺失保持 UNKNOWN/PARTIAL",
        "unit": U29_UNIT,
        "observations": items,
    }


def summary(mode: str = "normal") -> dict[str, Any]:
    rows = read_recommendations(mode=mode, limit=100000)
    by_ai: dict[str, int] = {}
    by_unit: dict[str, int] = {}
    for row in rows:
        by_ai[row.get("ai_id", "?")] = by_ai.get(row.get("ai_id", "?"), 0) + 1
        by_unit[row.get("unit_id", "?")] = by_unit.get(row.get("unit_id", "?"), 0) + 1
    return {
        "scope": "multi_ai_pool",
        "note": "只读/追加池：不推微信、不产生买卖建议、不覆盖主系统单元输出",
        "total": len(rows),
        "by_ai": by_ai,
        "by_unit": by_unit,
    }
