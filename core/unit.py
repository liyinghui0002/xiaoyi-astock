"""单元基座：独立启动、独立周期、单实例锁、实盘/测试隔离、独立回执与自检落库。

子类只需实现 analyze(ctx)，返回：
{
  "status": "success|partial|failed|skipped|insufficient_data",
  "boxes": {box: [ {symbol,name,box,score,reason,evidence,fact_ref,source_ids,
                    source_timestamp,risks,invalid_conditions,strategy_id}, ... ]},
  "coverage": {...},              # 必填：扫描数/成功/失败/覆盖率/数据局限
  "publish": {...} | None,        # 可选：发布到共享信息数据池的公开结论
  "notes": {...}
}
"""
from __future__ import annotations

import fcntl
import json
import traceback
from contextlib import nullcontext
from pathlib import Path
from typing import Any

from . import facts, pool
from .clock import now_iso, trading_phase
from .config import unit_dir
from .store import UnitStore, new_run_id


class UnitBase:
    unit_id: str = ""
    name: str = ""
    cycle: str = "daily"          # premarket/auction/intraday/noon/afternoon/close/afterhours/daily/weekly/monthly
    expected_phases: tuple[str, ...] | None = None  # 时段校验；None 表示不校验
    rule_version: str = "v2.0.0"
    description: str = ""
    # U31 reads this declarative role; it does not alter unit execution.
    u31_eligibility_class: str = "unknown"
    default_params: dict[str, Any] = {}
    uses_facts: tuple[str, ...] = ()  # 本单元依赖的公共事实类别（自检时检查新鲜度）
    optional_facts: tuple[str, ...] = ()  # 可选依赖：缺失时单元可降级运行，selfcheck 只记录不判失败

    def __init__(self, mode: str = "normal"):
        assert self.unit_id, "unit_id required"
        if mode not in {"normal", "test"}:
            raise ValueError("unsupported unit mode; only normal and test are implemented")
        self.mode = mode
        self.dir = unit_dir(self.unit_id)
        db = "state.test.sqlite" if mode == "test" else "state.sqlite"
        self.store = UnitStore(self.unit_id, self.dir / db, mode=mode)
        self.params = {**self.default_params, **self._load_user_config()}

    def _load_user_config(self) -> dict[str, Any]:
        """用户覆盖配置：只覆盖显式写明的键；代码默认值改动始终生效（修复 v1 参数锁死问题）。"""
        f = self.dir / "config.json"
        if not f.exists():
            return {}
        try:
            return json.loads(f.read_text(encoding="utf-8")).get("params", {}) or {}
        except Exception:  # noqa: BLE001
            return {}

    # ------------------------------------------------------------ 子类实现
    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:  # pragma: no cover
        raise NotImplementedError

    # ------------------------------------------------------------ 运行
    def run(self, replay_context=None) -> dict[str, Any]:
        if replay_context is not None and self.mode != "test":
            raise ValueError("historical replay must use mode='test' to isolate production state")
        if replay_context is not None and replay_context.unit_id != self.unit_id:
            raise ValueError("ReplayContext.unit_id must match the invoking unit")
        run_id = new_run_id(self.unit_id)
        started = now_iso()
        receipt: dict[str, Any] = {
            "unit_id": self.unit_id, "name": self.name, "run_id": run_id, "mode": self.mode,
            "started_at": started, "rule_version": self.rule_version,
            "consumed_facts": [],
            "facts_written": [], "facts_written_count": 0,
            "events_written": 0, "outputs_published": 0,
        }
        if self.unit_id != "u08_position_t":
            receipt["consumed_output_refs"] = []
        lock_file = self.dir / ".lock"
        lf = open(lock_file, "w")
        try:
            try:
                fcntl.flock(lf, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                receipt.update({"finished_at": now_iso(), "status": "skipped",
                                "reason": "already_running（单实例锁）"})
                return receipt
            # 时段校验
            if self.expected_phases is not None and not self.params.get("ignore_phase"):
                ph = trading_phase()
                if ph not in self.expected_phases:
                    receipt.update({"finished_at": now_iso(), "status": "skipped",
                                    "reason": f"当前时段 {ph} 不属于本单元运行时段（可设 ignore_phase 强制）",
                                    "phase": ph})
                    self.store.save_run(run_id, self.mode, started, "skipped", {"phase": ph}, receipt)
                    return receipt
            consumed_facts: list[dict[str, Any]] = []
            consumed_output_refs: list[dict[str, Any]] = []
            output_tracker = (pool.track_consumed_outputs() if self.unit_id != "u08_position_t"
                              else nullcontext(consumed_output_refs))
            facts_written: list[dict[str, Any]] = []
            events_before = self.store.conn.execute(
                "SELECT COUNT(*) FROM events WHERE unit_id=?", (self.unit_id,)
            ).fetchone()[0]
            try:
                self.store.record_rule_version(self.rule_version, self.params)
                ctx = {"run_id": run_id, "params": self.params, "mode": self.mode,
                       "store": self.store, "facts": facts, "pool": pool,
                       "replay": replay_context}
                with facts.track_written() as facts_written:
                    if replay_context is not None:
                        with replay_context.activate(self.unit_id):
                            with facts.track_consumed() as consumed_facts, output_tracker as consumed_output_refs:
                                result = self.analyze(ctx) or {}
                    else:
                        with facts.track_consumed() as consumed_facts, output_tracker as consumed_output_refs:
                            result = self.analyze(ctx) or {}
                boxes = result.get("boxes") or {}
                written = self._write_findings(
                    boxes, run_id,
                    event_time=replay_context.as_of if replay_context is not None else None,
                )
                coverage = result.get("coverage") or {}
                status = result.get("status") or "success"
                if not coverage:
                    status = "partial" if status == "success" else status
                    coverage = {"missing": True, "warn": "单元未报告 coverage"}
                published = False
                pub = result.get("publish")
                if pub is not None and replay_context is None:
                    published = pool.publish(self.unit_id, pub, mode=self.mode,
                                            rule_version=self.rule_version, run_id=run_id)
                elif pub is not None and replay_context is not None:
                    receipt["replay_publication_suppressed"] = True
                receipt.update({
                    "finished_at": now_iso(), "status": status, "written": written,
                    "coverage": coverage, "notes": result.get("notes", {}),
                    "published_to_pool": published, "consumed_facts": consumed_facts,
                })
                if self.unit_id != "u08_position_t":
                    receipt["consumed_output_refs"] = consumed_output_refs
            except Exception as e:  # noqa: BLE001 —— 异常隔离：本单元失败不传播
                frames = traceback.extract_tb(e.__traceback__)
                error_frame = None
                if frames:
                    project_root = Path(__file__).resolve().parents[1]
                    selected = None
                    # Prefer the deepest repository-owned frame; JSON/provider
                    # exceptions often end in stdlib code such as json.decoder.
                    for frame in reversed(frames):
                        try:
                            relative = Path(frame.filename).resolve().relative_to(project_root)
                        except ValueError:
                            continue
                        selected = (relative.as_posix(), frame)
                        break
                    if selected is not None:
                        error_path, frame = selected
                    else:
                        frame = frames[-1]
                        error_path = Path(frame.filename).name
                    error_frame = {"path": error_path, "function": frame.name, "line": frame.lineno}
                receipt.update({"finished_at": now_iso(), "status": "failed",
                                "error": f"{type(e).__name__}: {e}",
                                "error_type": type(e).__name__, "error_frame": error_frame,
                                "traceback": traceback.format_exc(limit=6),
                                "consumed_facts": consumed_facts})
                if self.unit_id != "u08_position_t":
                    receipt["consumed_output_refs"] = consumed_output_refs
            receipt["facts_written"] = facts_written
            receipt["facts_written_count"] = len(facts_written)
            receipt["outputs_published"] = 1 if receipt.get("published_to_pool") else 0
            events_before_runlog = self.store.conn.execute(
                "SELECT COUNT(*) FROM events WHERE unit_id=?", (self.unit_id,)
            ).fetchone()[0]
            receipt["events_written"] = max(0, events_before_runlog - events_before + 1)
            if replay_context is not None:
                with replay_context.activate(self.unit_id):
                    sc = self.selfcheck()
                receipt["replay"] = replay_context.receipt()
            else:
                sc = None
            self.store.conn.execute(
                "INSERT OR IGNORE INTO events(unit_id,strategy_id,symbol,name,box,event_time,current_status,"
                "reason,evidence_snapshot,collected_at,rule_version,run_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                (self.unit_id, self.unit_id, "", "", "runlog", now_iso(), receipt.get("status", "unknown"),
                 f"run mode={self.mode}", json.dumps(
                     {k: v for k, v in receipt.items() if k in ("written", "coverage", "published_to_pool", "consumed_facts", "consumed_output_refs", "facts_written", "facts_written_count", "events_written", "outputs_published", "replay", "replay_publication_suppressed")},
                     ensure_ascii=False, default=str),
                 now_iso(), self.rule_version, run_id),
            )
            self.store.conn.commit()
            events_after_runlog = self.store.conn.execute(
                "SELECT COUNT(*) FROM events WHERE unit_id=?", (self.unit_id,)
            ).fetchone()[0]
            receipt["events_written"] = max(0, events_after_runlog - events_before)
            self.store.save_run(run_id, self.mode, started, receipt.get("status", "unknown"),
                                receipt.get("coverage"), {k: v for k, v in receipt.items() if k != "traceback"})
            if sc is None:
                sc = self.selfcheck()
            self.store.save_selfcheck(run_id, sc)
            receipt["selfcheck"] = sc
            return receipt
        finally:
            lf.close()

    def _write_findings(self, boxes: dict[str, list], run_id: str,
                        event_time: str | None = None) -> dict[str, int]:
        written: dict[str, int] = {"total": 0}
        for box, items in boxes.items():
            for it in items or []:
                if not isinstance(it, dict) or not it.get("symbol"):
                    continue
                it["box"] = box
                try:
                    eid = self.store.record_finding(
                        it, run_id, self.rule_version, event_time=event_time
                    )
                except AssertionError:
                    continue
                if eid:
                    written["total"] += 1
                    written[box] = written.get(box, 0) + 1
        return written

    # ------------------------------------------------------------ 自检
    def selfcheck(self) -> dict[str, Any]:
        base = self.store.selfcheck()
        # 依赖的公共事实新鲜度检查
        for kind in self.uses_facts:
            f = facts.read_fact(kind, mode=self.mode)
            if not f:
                base["checks"].append({"name": f"fact_{kind}_available", "ok": False})
                base["ok"] = False
            else:
                base["checks"].append({"name": f"fact_{kind}_available", "ok": True,
                                       "data_date": f.get("data_date")})
        # 可选依赖：只记录可用性，不置 ok=False（单元自身已容错降级）
        for kind in self.optional_facts:
            f = facts.read_fact(kind, mode=self.mode)
            check = {"name": f"fact_{kind}_optional_available", "ok": bool(f),
                     "required": False}
            if f:
                check["data_date"] = f.get("data_date")
            base["checks"].append(check)
        return base

    # ------------------------------------------------------------ 报告
    def report(self, limit: int = 20) -> dict[str, Any]:
        last = self.store.last_runs(1)
        run_id = last[0]["run_id"] if last else None
        out: dict[str, Any] = {"unit_id": self.unit_id, "name": self.name,
                               "cycle": self.cycle, "run_id": run_id,
                               "last_run_status": last[0]["status"] if last else None}
        if run_id:
            for box in ("recommend", "candidate", "watch", "track", "failed", "risk", "exit", "reentry"):
                rows = self.store.box_events(box, run_id=run_id, limit=limit)
                if rows:
                    out[box] = [{
                        "symbol": r["symbol"], "name": r["name"], "score": r["independent_score"],
                        "status": r["current_status"], "box": r["box"], "reason": r["reason"],
                        "risks": json.loads(r["risk_notices"] or "[]"),
                        "invalid_conditions": json.loads(r["invalid_conditions"] or "[]"),
                        "evidence": json.loads(r["evidence_snapshot"] or "{}"),
                        "source_timestamp": r["source_timestamp"],
                    } for r in rows]
        return out

    def close(self) -> None:
        self.store.close()
