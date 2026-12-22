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
