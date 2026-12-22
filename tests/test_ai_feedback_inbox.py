from __future__ import annotations

import json
from pathlib import Path

import pytest

from core import ai_feedback


def test_append_is_idempotent_and_preserves_history(tmp_path, monkeypatch):
    monkeypatch.setattr(ai_feedback, "INBOX", tmp_path / "inbox")
    event = {"event_id": "evt-1", "ai_id": "xiaoyi", "unit_id": "u01_leader",
             "market_date": "2026-12-22", "stage": "snapshot", "symbols": []}
    assert ai_feedback.append_feedback(event)["appended"] is True
    assert ai_feedback.append_feedback(event)["appended"] is False
    stream = tmp_path / "inbox/xiaoyi/u01_leader/events.jsonl"
    assert len(stream.read_text(encoding="utf-8").splitlines()) == 1


def test_u08_and_private_fields_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(ai_feedback, "INBOX", tmp_path / "inbox")
    event = {"event_id": "evt-2", "ai_id": "xiaoyi", "unit_id": "u08_position_t",
             "market_date": "2026-12-22", "stage": "snapshot"}
    with pytest.raises(ValueError):
        ai_feedback.append_feedback(event)
    event["unit_id"] = "u01_leader"
    event["cost_basis"] = 10
    with pytest.raises(ValueError):
        ai_feedback.append_feedback(event)


def test_ingest_unit_output_maps_boxes_and_keeps_source_stage(tmp_path, monkeypatch):
    monkeypatch.setattr(ai_feedback, "INBOX", tmp_path / "inbox")
    monkeypatch.setattr(ai_feedback, "RAW", tmp_path / "raw")
    record = {"unit_id": "u01_leader", "run_id": "run-1", "data_date": "2026-12-22",
              "published_at": "2026-12-22T09:00:00+08:00", "rule_version": "v2",
              "payload": {"recommend": [{"symbol": "600000", "name": "浦发银行", "score": 80,
                                         "reason": "test"}],
                          "candidate": [{"symbol": "000001", "name": "平安银行"}]}}
    result = ai_feedback.ingest_unit_output("u01_leader", record)
    assert result["appended"] is True
    event = json.loads((tmp_path / "inbox/xiaoyi/u01_leader/latest.json").read_text())
    assert {x["stage"] for x in event["symbols"]} == {"recommend", "candidate"}
    assert event["symbols"][0]["source_stage"] == "recommend"
    assert (tmp_path / "raw/xiaoyi/u01_leader").exists()

def test_test_mode_ingestion_is_separate_from_production(tmp_path, monkeypatch):
    from core import config

    production_pool = tmp_path / "production-pool"
    test_pool = tmp_path / "test-pool"
    monkeypatch.setattr(config, "POOL", production_pool)
    monkeypatch.setattr(config, "POOL_TEST", test_pool)
    monkeypatch.setattr(ai_feedback, "ROOT", tmp_path)
    output = test_pool / "outputs" / "u01_leader" / "latest.json"
    output.parent.mkdir(parents=True)
    output.write_text(json.dumps({
        "unit_id": "u01_leader", "run_id": "test-run", "data_date": "2026-12-22",
        "payload": {"candidate": [{"symbol": "600000", "name": "浦发银行"}]}
    }), encoding="utf-8")

    result = ai_feedback.ingest_all_xiaoyi_outputs(mode="test")
    assert result["ingested"] == 1
    assert (tmp_path / "data/ai_feedback-test/inbox/xiaoyi/u01_leader/events.jsonl").exists()
    assert not (tmp_path / "data/ai_feedback/inbox/xiaoyi/u01_leader/events.jsonl").exists()

def test_comparison_keeps_ai_opinions_separate(tmp_path, monkeypatch):
    monkeypatch.setattr(ai_feedback, "ROOT", tmp_path)
    inbox = tmp_path / "data/ai_feedback/inbox"
    for ai_id, score in (("xiaoyi", 81), ("doubao", 74)):
        folder = inbox / ai_id / "u01_leader"
        folder.mkdir(parents=True)
        event = {
            "event_id": f"{ai_id}-evt", "ai_id": ai_id, "unit_id": "u01_leader",
            "market_date": "2026-12-22", "stage": "snapshot",
            "symbols": [{"symbol": "600000", "stage": "candidate", "score": score,
                         "rationale": f"{ai_id}独立理由"}]
        }
        (folder / "events.jsonl").write_text(json.dumps(event, ensure_ascii=False) + "\n", encoding="utf-8")
    report = ai_feedback.build_comparison_report()
    assert report["event_count"] == 2
    assert report["comparison_rows"] == 1
    row = report["rows"][0]
    assert row["ai_ids"] == ["doubao", "xiaoyi"]
    assert row["score_spread"] == 7
    assert len(row["opinions"]) == 2
