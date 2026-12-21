"""单元私有事件库：追加式事件 + 箱体状态机 + 运行回执落库。

对应总蓝图第十一章：
- 原始发现箱只记一次（首次发现）；此后记录评估与状态转移；
- 每次进入/升级/降级/退出/重新进入都是新事件（supersedes 指向前一事件），历史永不覆盖、永不删除；
- 同一单元内多策略并存：唯一键含 strategy_id；
- 实盘与测试隔离由不同数据库文件实现（state.sqlite / state.test.sqlite）。
"""
from __future__ import annotations

import json
import math
import re
import sqlite3
import uuid
from typing import Any

from .clock import now_iso, now_sh

# 股票业务箱（rank 用于升降级判定；risk/history 为旁挂箱不参与升降级）
BOXES = ("raw", "pending", "watch", "candidate", "recommend", "track",
         "risk", "failed", "exit", "reentry", "history")
SYSTEM_BOXES = ("runlog", "rulever")
RANK = {"exit": -1, "failed": 0, "pending": 1, "watch": 2, "candidate": 3, "recommend": 4, "track": 4}
VALID_STATUS = {"first_entry", "stay", "upgrade", "downgrade", "exit", "reentry", "sidecar"}
SIDECAR_BOXES = {"risk", "history"}  # 旁挂箱：不参与升降级，只追加记录

SCHEMA = """
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  unit_id TEXT NOT NULL,
  strategy_id TEXT NOT NULL DEFAULT '',
  symbol TEXT NOT NULL,
  name TEXT,
  box TEXT NOT NULL,
  first_entry_time TEXT,
  event_time TEXT,
  current_status TEXT,
  reason TEXT,
  evidence_snapshot TEXT,
  fact_ref TEXT,
  source_ids TEXT,
  source_timestamp TEXT,
  collected_at TEXT,
  independent_score REAL,
  risk_notices TEXT,
  invalid_conditions TEXT,
  rule_version TEXT,
  run_id TEXT,
  supersedes_event_id INTEGER
);
CREATE INDEX IF NOT EXISTS idx_e_symbol ON events(unit_id, strategy_id, symbol, id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_e_run ON events(run_id, unit_id, strategy_id, symbol, box);
CREATE TABLE IF NOT EXISTS runs (
  run_id TEXT PRIMARY KEY,
  unit_id TEXT NOT NULL,
  mode TEXT,
  started_at TEXT,
  finished_at TEXT,
  status TEXT,
  coverage TEXT,
  selfcheck TEXT,
  detail TEXT
);
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT, updated_at TEXT);
CREATE TABLE IF NOT EXISTS source_health (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  unit_id TEXT NOT NULL,
  source_id TEXT NOT NULL,
  checked_at TEXT NOT NULL,
  status TEXT NOT NULL CHECK(status IN ('success','empty','error')),
  elapsed_ms REAL NOT NULL CHECK(elapsed_ms >= 0),
  sample_count INTEGER NOT NULL CHECK(sample_count >= 0),
  error_type TEXT
);
CREATE INDEX IF NOT EXISTS idx_source_health_latest
  ON source_health(unit_id, source_id, id DESC);
"""


def new_run_id(unit_id: str) -> str:
    return f"{unit_id}-{now_sh().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6]}"


class UnitStore:
    def __init__(self, unit_id: str, db_path, mode: str = "normal"):
        self.unit_id = unit_id
        self.mode = mode
        self.db_path = str(db_path)
        self.conn = sqlite3.connect(self.db_path, timeout=15)
        self.conn.row_factory = sqlite3.Row
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    # ------------------------------------------------------------ 记录发现/评估
    def record_finding(self, item: dict[str, Any], run_id: str, rule_version: str) -> int | None:
        """item: symbol/name/box/score/reason/evidence/fact_ref/source_ids/
        source_timestamp/risks/invalid_conditions/strategy_id"""
        symbol = item["symbol"]
        box = item["box"]
        assert box in BOXES, f"invalid box {box}"
        strategy_id = item.get("strategy_id") or self.unit_id
        ts = now_iso()
        first = self.first_entry_time(symbol, strategy_id)
        prev = self.current_event(symbol, strategy_id)

        # 原始发现只记一次：后续运行中 raw 箱条目直接跳过，不产生新事件
        # （E-16：防止 raw 被当作普通箱再次写入，产生 raw/downgrade 等脏事件）
        if box == "raw" and first is not None:
            return None

        # 首次发现：登记 raw
        if first is None:
            self._insert(symbol, item.get("name", ""), "raw", "first_entry", item.get("reason", ""),
                         item, run_id, rule_version, ts, first=ts, supersedes=None)

        # 计算状态转移（旁挂箱只追加，不参与升降级）
        if box in SIDECAR_BOXES:
            status = "sidecar"
        elif prev is None:
            status = "first_entry"
        else:
            pb = prev["box"]
            if pb == box:
                status = "stay"
            elif pb in ("failed", "exit") and box not in ("failed", "exit"):
                status = "reentry"
            elif box in ("failed",):
                status = "downgrade"
            elif box == "exit":
                status = "exit"
            elif RANK.get(box, 0) > RANK.get(pb, 0):
                status = "upgrade"
            else:
                status = "downgrade"

        eid = self._insert(symbol, item.get("name", ""), box, status, item.get("reason", ""),
                           item, run_id, rule_version, ts, first=first or ts,
                           supersedes=prev["id"] if prev else None)
        return eid

    def _insert(self, symbol, name, box, status, reason, item, run_id, rule_version, ts,
                first, supersedes) -> int | None:
        cur = self.conn.execute(
            """INSERT OR IGNORE INTO events
            (unit_id,strategy_id,symbol,name,box,first_entry_time,event_time,current_status,reason,
             evidence_snapshot,fact_ref,source_ids,source_timestamp,collected_at,independent_score,
             risk_notices,invalid_conditions,rule_version,run_id,supersedes_event_id)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                self.unit_id, item.get("strategy_id") or self.unit_id, symbol, name, box,
                first, ts, status, reason,
                json.dumps(item.get("evidence"), ensure_ascii=False, default=str)
                if item.get("evidence") is not None else "",
                json.dumps(item.get("fact_ref"), ensure_ascii=False) if item.get("fact_ref") else "",
                json.dumps(item.get("source_ids"), ensure_ascii=False, default=str)
                if item.get("source_ids") is not None else "",
                item.get("source_timestamp") or "missing",
                ts,
                item.get("score"),
                json.dumps(item.get("risks") or [], ensure_ascii=False),
                json.dumps(item.get("invalid_conditions") or [], ensure_ascii=False),
                rule_version, run_id, supersedes,
            ),
        )
        self.conn.commit()
        return cur.lastrowid if cur.rowcount else None

    # ------------------------------------------------------------ 查询
    def first_entry_time(self, symbol: str, strategy_id: str = "") -> str | None:
        row = self.conn.execute(
            "SELECT MIN(event_time) t FROM events WHERE unit_id=? AND symbol=? "
            "AND strategy_id IN (?, ?) AND box NOT IN ('runlog','rulever')",
            (self.unit_id, symbol, strategy_id or self.unit_id, self.unit_id),
        ).fetchone()
        return row["t"] if row and row["t"] else None

    def current_event(self, symbol: str, strategy_id: str = "") -> sqlite3.Row | None:
        return self.conn.execute(
            "SELECT * FROM events WHERE unit_id=? AND symbol=? AND strategy_id IN (?, ?) "
            "AND box NOT IN ('runlog','rulever','history','risk') ORDER BY id DESC LIMIT 1",
            (self.unit_id, symbol, strategy_id or self.unit_id, self.unit_id),
        ).fetchone()

    def query(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        return self.conn.execute(sql, params).fetchall()

    def box_events(self, box: str, run_id: str | None = None, limit: int = 200) -> list[sqlite3.Row]:
        if run_id:
            return self.query("SELECT * FROM events WHERE unit_id=? AND box=? AND run_id=? "
                              "ORDER BY id DESC LIMIT ?", (self.unit_id, box, run_id, limit))
        return self.query("SELECT * FROM events WHERE unit_id=? AND box=? ORDER BY id DESC LIMIT ?",
                          (self.unit_id, box, limit))

    # ------------------------------------------------------------ 运行回执
    def save_run(self, run_id: str, mode: str, started_at: str, status: str,
                 coverage: dict | None, detail: dict | None) -> None:
        self.conn.execute(
            "INSERT OR REPLACE INTO runs(run_id,unit_id,mode,started_at,finished_at,status,coverage,selfcheck,detail) "
            "VALUES(?,?,?,?,?,?,?,?,?)",
            (run_id, self.unit_id, mode, started_at, now_iso(), status,
             json.dumps(coverage or {}, ensure_ascii=False), "", json.dumps(detail or {}, ensure_ascii=False, default=str)),
        )
        self.conn.commit()

    def save_selfcheck(self, run_id: str, selfcheck: dict[str, Any]) -> None:
        self.conn.execute("UPDATE runs SET selfcheck=? WHERE run_id=?",
                          (json.dumps(selfcheck, ensure_ascii=False), run_id))
        self.conn.commit()

    def last_runs(self, limit: int = 5) -> list[sqlite3.Row]:
        return self.query("SELECT * FROM runs WHERE unit_id=? ORDER BY started_at DESC LIMIT ?",
                          (self.unit_id, limit))

    # ------------------------------------------------------------ KV / 规则版本
    def set_kv(self, key: str, value: Any) -> None:
        self.conn.execute(
            "INSERT INTO kv(key,value,updated_at) VALUES(?,?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (key, json.dumps(value, ensure_ascii=False, default=str), now_iso()),
        )
        self.conn.commit()

    def get_kv(self, key: str, default: Any = None) -> Any:
        row = self.conn.execute("SELECT value FROM kv WHERE key=?", (key,)).fetchone()
        if not row:
            return default
        try:
            return json.loads(row["value"])
        except json.JSONDecodeError:
            return default

    def record_rule_version(self, rule_version: str, params: dict) -> None:
        cur = self.get_kv("rule_version") or {}
        if cur.get("version") == rule_version and cur.get("params") == params:
            return
        self.conn.execute(
            "INSERT OR IGNORE INTO events(unit_id,strategy_id,symbol,name,box,event_time,current_status,reason,"
            "evidence_snapshot,collected_at,rule_version) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
            (self.unit_id, self.unit_id, "", "", "rulever", now_iso(), "rule_version",
             "rule version recorded", json.dumps({"params": params}, ensure_ascii=False),
             now_iso(), rule_version),
        )
        self.conn.commit()
        self.set_kv("rule_version", {"version": rule_version, "params": params})

    # ------------------------------------------------------------ 数据源健康事件（单元私有、追加式）
    def record_source_health(self, source_id: str, status: str, elapsed_ms: float,
                             sample_count: int = 0, error_type: str | None = None,
                             checked_at: str | None = None) -> int:
        """追加一次来源探测结果；只存错误类型，不存异常消息、URL 或响应正文。

        调用方应在数据采集主流程之外 best-effort 调用，记录失败不得改变来源调用结果。
        每个 UnitStore 使用自己的数据库，因此单元之间不会互相覆盖或形成全局门禁。
        """
        source_id = str(source_id or "").strip()
        if not source_id or len(source_id) > 128:
            raise ValueError("source_id must be 1..128 characters")
        if status not in {"success", "empty", "error"}:
            raise ValueError("invalid source health status")
        try:
            elapsed = float(elapsed_ms)
        except (TypeError, ValueError) as exc:
            raise ValueError("elapsed_ms must be finite and non-negative") from exc
        if not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("elapsed_ms must be finite and non-negative")
        if isinstance(sample_count, bool) or not isinstance(sample_count, int) or sample_count < 0:
            raise ValueError("sample_count must be a non-negative integer")
        if status == "error":
            if not isinstance(error_type, str):
                raise ValueError("error_type must be an exception class label")
            error_type = error_type.strip()
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,79}", error_type):
                raise ValueError("error_type must be an exception class label")
        else:
            error_type = None
        cur = self.conn.execute(
            "INSERT INTO source_health(unit_id,source_id,checked_at,status,elapsed_ms,sample_count,error_type) "
            "VALUES(?,?,?,?,?,?,?)",
            (self.unit_id, source_id, checked_at or now_iso(), status, elapsed, sample_count, error_type),
        )
        self.conn.commit()
        return int(cur.lastrowid)

    def source_health_history(self, source_id: str | None = None, limit: int = 50) -> list[sqlite3.Row]:
        """读取本单元来源健康历史，按新到旧返回；不自动禁用或筛除任何来源。"""
        if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
            raise ValueError("limit must be a positive integer")
        if source_id is None:
            return self.query(
                "SELECT * FROM source_health WHERE unit_id=? ORDER BY id DESC LIMIT ?",
                (self.unit_id, limit),
            )
        return self.query(
            "SELECT * FROM source_health WHERE unit_id=? AND source_id=? ORDER BY id DESC LIMIT ?",
            (self.unit_id, source_id, limit),
        )

    # ------------------------------------------------------------ 自检
    def selfcheck(self) -> dict[str, Any]:
        checks: list[dict[str, Any]] = []
        # 1) raw 唯一性：同一 symbol+strategy 只能有一条 raw
        dup = self.query("SELECT symbol, COUNT(*) c FROM events WHERE unit_id=? AND box='raw' "
                         "GROUP BY symbol, strategy_id HAVING c>1 LIMIT 5", (self.unit_id,))
        checks.append({"name": "raw_unique_per_symbol", "ok": not dup, "bad": [r["symbol"] for r in dup]})
        # 2) 评分范围
        bad = self.query("SELECT COUNT(*) c FROM events WHERE unit_id=? AND independent_score IS NOT NULL "
                        "AND (independent_score<0 OR independent_score>100)", (self.unit_id,))[0]["c"]
        checks.append({"name": "score_in_range", "ok": bad == 0, "bad": bad})
        # 3) 推荐必须完整：理由+评分+失效条件
        bad2 = self.query("SELECT COUNT(*) c FROM events WHERE unit_id=? AND box='recommend' "
                          "AND (reason='' OR independent_score IS NULL OR invalid_conditions='[]')",
                          (self.unit_id,))[0]["c"]
        checks.append({"name": "recommend_fields_complete", "ok": bad2 == 0, "bad": bad2})
        # 4) 状态取值合法（排除系统箱）
        bad3 = self.query("SELECT COUNT(*) c FROM events WHERE unit_id=? AND box NOT IN ('runlog','rulever') "
                          "AND current_status NOT IN "
                          "('first_entry','stay','upgrade','downgrade','exit','reentry','sidecar')",
                          (self.unit_id,))[0]["c"]
        checks.append({"name": "status_valid", "ok": bad3 == 0, "bad": bad3})
        # 5) 事件时间与采集时间分离（collected_at 非空）
        bad4 = self.query("SELECT COUNT(*) c FROM events WHERE unit_id=? AND (collected_at IS NULL OR collected_at='')",
                          (self.unit_id,))[0]["c"]
        checks.append({"name": "collected_at_present", "ok": bad4 == 0, "bad": bad4})
        # 6) 最近一次运行必须有 coverage
        last = self.last_runs(1)
        ok6 = bool(last) and bool(last[0]["coverage"])
        checks.append({"name": "coverage_present", "ok": ok6})
        return {"ok": all(c["ok"] for c in checks), "checks": checks}

    def close(self) -> None:
        self.conn.close()
