"""U22 收盘归档单元（目标日期、完整公开输出快照版）。"""
from __future__ import annotations

import json
from typing import Any

from core import facts, pool
from core.clock import now_iso, today_str
from core.unit import UnitBase

FACT_KINDS = ("market_all", "boards_concept", "boards_industry")
PRIVATE_OUTPUT_UNITS = {"u08_position_t"}


class U22CloseArchive(UnitBase):
    unit_id = "u22_close_archive"
    name = "收盘归档与当日复盘单元"
    cycle = "close"
    expected_phases = None
    rule_version = "v2.1.0"
    description = "按目标交易日归档公共事实索引与单元公开输出完整快照；不读取私有持仓"
    default_params = {}
    uses_facts = ()

    def _archive_file(self, day: str):
        folder = "archive" if self.mode == "normal" else "archive_test"
        return self.dir / folder / f"{day}.jsonl"

    def analyze(self, ctx: dict[str, Any]) -> dict[str, Any]:
        replay = ctx.get("replay")
        day = replay.as_of[:10] if replay is not None else today_str()

        facts_index, missing_facts = {}, []
        for kind in FACT_KINDS:
            fact = facts.read_fact(kind, date=day, mode=self.mode)
            if fact and str(fact.get("data_date") or "")[:10] == day:
                facts_index[kind] = {
                    "data_date": fact.get("data_date"),
                    "collected_at": fact.get("collected_at"),
                    "source_timestamp": fact.get("source_timestamp", "missing"),
                    "quality": fact.get("quality"),
                    "fact_id": fact.get("fact_id"),
                }
            else:
                missing_facts.append(kind)

        outputs = pool.read_all_outputs(mode=self.mode)
        current_outputs, stale_outputs, raw = [], [], []
        for uid, record in outputs.items():
            if uid == self.unit_id or uid in PRIVATE_OUTPUT_UNITS:
                continue
            if str(record.get("data_date") or "")[:10] != day:
                stale_outputs.append({
                    "unit": uid, "data_date": record.get("data_date"),
                    "published_at": record.get("published_at"),
                    "run_id": record.get("run_id"),
                })
                continue
            # 仅归档明确发布到公共池的公开输出；不触碰其他单元私有库。
            snapshot = {
                "unit_id": uid, "data_date": record.get("data_date"),
                "published_at": record.get("published_at"), "run_id": record.get("run_id"),
                "rule_version": record.get("rule_version"),
                "payload": record.get("payload") or {},
            }
            current_outputs.append(snapshot)
            payload = snapshot["payload"]
            n_rec = len(payload.get("recommend") or [])
            n_cand = len(payload.get("candidate") or [])
            n_obs = len(payload.get("observations") or payload.get("symbols") or payload.get("active")
                        or payload.get("confirmed") or payload.get("signals")
                        or payload.get("watchlist") or payload.get("hot") or payload.get("alerts")
                        or payload.get("high_risk") or payload.get("gaps") or payload.get("indices") or [])
            kind = payload.get("kind", "-")
            raw.append({
                "symbol": f"OUT:{uid}", "name": kind, "score": None,
                "reason": f"{uid}目标日期公开输出：recommend {n_rec} / candidate {n_cand} / 其他 {n_obs}",
                "evidence": {"unit": uid, "kind": kind, "recommend": n_rec, "candidate": n_cand,
                             "data_date": snapshot["data_date"], "published_at": snapshot["published_at"],
                             "run_id": snapshot["run_id"], "rule_version": snapshot["rule_version"]},
                "source_ids": [f"pool:{uid}"],
                "source_timestamp": str(snapshot["published_at"] or "missing"),
                "risks": [], "invalid_conditions": [],
            })

        archive_file = self._archive_file(day)
        archive_file.parent.mkdir(parents=True, exist_ok=True)
        archive_record = {
            "unit_id": self.unit_id, "run_id": ctx.get("run_id"),
            "archived_at": now_iso(), "target_date": day,
            "facts_index": facts_index, "missing_facts": missing_facts,
            "public_outputs": current_outputs, "stale_outputs_excluded": stale_outputs,
            "private_outputs_excluded": sorted(PRIVATE_OUTPUT_UNITS),
        }
        with archive_file.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(archive_record, ensure_ascii=False) + "\n")

        item = {
            "symbol": "DAY:" + day, "name": f"{day} 当日归档", "score": None,
            "reason": (f"目标日期公共事实{len(facts_index)}/{len(FACT_KINDS)}类；"
                       f"公开输出完整快照{len(current_outputs)}份；排除过期输出{len(stale_outputs)}份"),
            "evidence": {
                "facts_index": facts_index, "missing_facts": missing_facts,
                "outputs": [{k: x.get(k) for k in ("unit_id", "data_date", "published_at", "run_id", "rule_version")}
                            for x in current_outputs],
                "stale_outputs_excluded": stale_outputs,
                "private_outputs_excluded": sorted(PRIVATE_OUTPUT_UNITS),
                "archive_file": str(archive_file), "day": day,
            },
            "source_ids": ["pool:outputs", "pool:facts"], "source_timestamp": day,
            "risks": ["事实原始快照仍以shared_pool/facts日期分片为准；本文件保存索引与公开输出私有副本"],
            "invalid_conditions": ["不得将其他日期latest输出作为目标日期证据"],
        }
        coverage = {
            "day": day, "facts_expected": len(FACT_KINDS), "facts_archived": len(facts_index),
            "missing_facts": missing_facts, "outputs_archived": len(current_outputs),
            "stale_outputs_excluded": len(stale_outputs),
            "stale_output_units": [x["unit"] for x in stale_outputs],
            "private_outputs_excluded": sorted(PRIVATE_OUTPUT_UNITS),
            "archive_file": str(archive_file),
        }
        status = "success" if not missing_facts and not stale_outputs else "partial"
        if not facts_index and not current_outputs:
            status = "insufficient_data"
        return {
            "status": status,
            "boxes": {"raw": raw + [{**item, "box": "raw"}], "watch": [{**item}]},
            "coverage": coverage,
            "publish": {"kind": "close_archive", "day": day,
                        "facts": list(facts_index), "units_published": len(current_outputs),
                        "missing_facts": missing_facts, "stale_outputs_excluded": len(stale_outputs),
                        "archive_file": str(archive_file)},
            "notes": {"day": day, "note": "只归档目标日期公共事实索引和公开输出完整快照；U08私有持仓不读取"},
        }
