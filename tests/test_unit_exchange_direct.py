from __future__ import annotations

import json

from core import unit_exchange


def test_unit_exports_are_owned_by_provider_and_read_directly(tmp_path, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "UNITS_DATA", tmp_path / "units")
    monkeypatch.setattr(config, "unit_dir", lambda uid: config.UNITS_DATA / uid)
    monkeypatch.setattr(unit_exchange, "unit_dir", lambda uid: config.UNITS_DATA / uid)

    assert unit_exchange.publish("u01_leader", {"recommend": [{"symbol": "600000"}]},
                                 run_id="run-1")
    own_file = tmp_path / "units/u01_leader/exports/events.jsonl"
    assert own_file.exists()
    assert not (tmp_path / "shared_pool/outputs/u01_leader/events.jsonl").exists()

    rows = unit_exchange.read_output_history("u01_leader")
    assert len(rows) == 1
    assert rows[0]["payload"]["recommend"][0]["symbol"] == "600000"
    assert unit_exchange.read_output("u01_leader")["run_id"] == "run-1"


def test_position_t_exports_are_never_published_or_read(tmp_path, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "UNITS_DATA", tmp_path / "units")
    monkeypatch.setattr(unit_exchange, "unit_dir", lambda uid: config.UNITS_DATA / uid)
    assert unit_exchange.publish("u08_position_t", {"holding": "private"}) is False
    assert unit_exchange.read_output("u08_position_t") is None
    assert unit_exchange.read_output_history("u08_position_t") == []



def test_public_unit_publish_keeps_a_shared_pool_backup(tmp_path, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "UNITS_DATA", tmp_path / "data" / "units")
    monkeypatch.setattr(config, "unit_dir", lambda uid: config.UNITS_DATA / uid)
    monkeypatch.setattr(unit_exchange, "unit_dir", lambda uid: config.UNITS_DATA / uid)

    assert unit_exchange.publish("u01_leader", {"candidate": "600000"}, run_id="backup-1")
    primary = tmp_path / "data/units/u01_leader/exports/latest.json"
    backup = tmp_path / "data/shared_pool/outputs/u01_leader/latest.json"
    assert primary.exists() and backup.exists()
    assert json.loads(primary.read_text(encoding="utf-8")) == json.loads(
        backup.read_text(encoding="utf-8"))
