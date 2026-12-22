from __future__ import annotations

import json
from pathlib import Path

from ci import snapshot
from core import facts, sources
from units.u11_theme_sentiment import U11ThemeSentiment


def test_snapshot_persists_allowlisted_private_research_but_excludes_u08_and_tests(tmp_path, monkeypatch):
    data = tmp_path / "data"
    u26 = data / "units" / "u26_learning"
    u26.mkdir(parents=True)
    (u26 / "cases.jsonl").write_text('{"key":"case-1"}\\n', encoding="utf-8")
    (u26 / "state.sqlite").write_bytes(b"sqlite-state")
    (u26 / "config.json").write_text('{"params":{}}', encoding="utf-8")
    exports = u26 / "exports"
    exports.mkdir()
    (exports / "latest.json").write_text('{"unit_id":"u26_learning"}', encoding="utf-8")
    (exports / "events.jsonl").write_text('{"unit_id":"u26_learning"}\\n', encoding="utf-8")
    (exports / "test").mkdir()
    (exports / "test" / "events.jsonl").write_text('{"test":true}\\n', encoding="utf-8")
    test_dir = u26 / "test"
    test_dir.mkdir()
    (test_dir / "cases.jsonl").write_text('{"key":"test-only"}\\n', encoding="utf-8")

    u08 = data / "units" / "u08_position_t"
    u08.mkdir(parents=True)
    (u08 / "state.sqlite").write_bytes(b"private-position-state")
    (u08 / "config.json").write_text('{"private":true}', encoding="utf-8")

    monkeypatch.setattr(snapshot, "DATA", data)
    staging = tmp_path / "staging"
    snapshot._stage(staging)

    assert (staging / "data/units/u26_learning/cases.jsonl").read_text(encoding="utf-8") == '{"key":"case-1"}\\n'
    assert (staging / "data/units/u26_learning/state.sqlite").read_bytes() == b"sqlite-state"
    assert not (staging / "data/units/u26_learning/test/cases.jsonl").exists()
    assert (staging / "data/units/u26_learning/exports/latest.json").exists()
    assert (staging / "data/units/u26_learning/exports/events.jsonl").exists()
    assert not (staging / "data/units/u26_learning/exports/test/events.jsonl").exists()
    assert not (staging / "data/shared_pool/outputs").exists()
    assert not (staging / "data/units/u08_position_t").exists()


def test_u11_fetches_board_data_when_shared_fact_missing(tmp_path, monkeypatch):
    captured = {}
    row = {"board_code": "BK001", "name": "测试题材", "count": 3, "avg_price": 10,
           "avg_chg": 2, "chg_pct": 3.2, "volume": 1000, "amount": 2e8,
           "lead_symbol": "sh600000", "lead_price": 10, "lead_chg_pct": 5,
           "lead_name": "测试股", "kind": "concept", "source": "sina_concept"}
    fact = {"kind": "boards_concept", "data_date": "2026-12-22",
            "quality": {"status": "ok", "acquisition_path": "u11_independent_fallback"},
            "payload": [row]}

    monkeypatch.setattr(facts, "read_fact", lambda kind, mode="normal": fact if kind == "boards_concept" and captured.get("written") else None)
    monkeypatch.setattr(sources, "boards", lambda kind: [row] if kind == "concept" else [])
    def write_fact(kind, payload, **kwargs):
        captured["written"] = (kind, payload, kwargs)
        return {"kind": kind, "file": "facts/boards_concept/test.json"}
    monkeypatch.setattr(facts, "write_fact", write_fact)

    unit = object.__new__(U11ThemeSentiment)
    unit.mode = "test"
    got = unit._board_fact("concept")

    assert got == fact
    assert captured["written"][0] == "boards_concept"
    assert captured["written"][2]["mode"] == "test"


def test_legacy_shared_outputs_migrate_to_provider_exports_and_skip_u08(tmp_path, monkeypatch):
    data = tmp_path / "data"
    legacy = data / "shared_pool" / "outputs"
    (legacy / "u01_leader").mkdir(parents=True)
    (legacy / "u01_leader" / "latest.json").write_text('{"unit_id":"u01_leader"}', encoding="utf-8")
    (legacy / "u01_leader" / "events.jsonl").write_text('{"unit_id":"u01_leader"}\\n', encoding="utf-8")
    (legacy / "u08_position_t").mkdir()
    (legacy / "u08_position_t" / "latest.json").write_text('{"holding":"private"}', encoding="utf-8")

    monkeypatch.setattr(snapshot, "DATA", data)
    snapshot._migrate_legacy_outputs()

    assert (data / "units/u01_leader/exports/latest.json").exists()
    assert (data / "units/u01_leader/exports/events.jsonl").exists()
    assert not (data / "units/u08_position_t/exports/latest.json").exists()
    assert legacy.exists()  # 原共享池副本保留，作为第二信息来源/故障备用
    assert (legacy / "u01_leader" / "latest.json").exists()



def test_snapshot_keeps_shared_pool_backup_copy(tmp_path, monkeypatch):
    data = tmp_path / "data"
    backup = data / "shared_pool" / "outputs" / "u01_leader"
    backup.mkdir(parents=True)
    (backup / "latest.json").write_text('{"unit_id":"u01_leader"}', encoding="utf-8")
    (backup / "events.jsonl").write_text('{"unit_id":"u01_leader"}\\n', encoding="utf-8")
    u08 = data / "shared_pool" / "outputs" / "u08_position_t"
    u08.mkdir()
    (u08 / "latest.json").write_text('{"private":true}', encoding="utf-8")
    monkeypatch.setattr(snapshot, "DATA", data)

    staging = tmp_path / "staging"
    snapshot._stage(staging)

    assert (staging / "data/shared_pool/outputs/u01_leader/latest.json").exists()
    assert (staging / "data/shared_pool/outputs/u01_leader/events.jsonl").exists()
    assert not (staging / "data/shared_pool/outputs/u08_position_t").exists()
