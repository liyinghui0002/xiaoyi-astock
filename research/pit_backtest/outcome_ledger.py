"""Append-only validated outcome-label ledger, kept separate from strategy features."""
from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
from typing import Iterable

from research.pit_backtest.engine import (
    DataMode, OutcomeLabel, PITBacktestEngine, canonical_sha256,
)



def _validated_existing_label_id(row: dict, line_no: int) -> str:
    if not isinstance(row, dict):
        raise ValueError(f"invalid outcome ledger row at line {line_no}")
    try:
        label = OutcomeLabel(
            symbol=row["symbol"],
            signal_as_of=row["signal_as_of"],
            outcome_start=row["outcome_start"],
            outcome_end=row["outcome_end"],
            label_available_at=row["label_available_at"],
            forward_return=row["forward_return"],
            label_source_ref=row["label_source_ref"],
            case_id=row.get("case_id", ""),
            evidence_mode=row.get("evidence_mode", "public_reconstruction"),
        )
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(f"invalid outcome ledger label at line {line_no}") from exc
    label_body = {
        "symbol": label.symbol,
        "signal_as_of": label.signal_as_of,
        "outcome_start": label.outcome_start,
        "outcome_end": label.outcome_end,
        "label_available_at": label.label_available_at,
        "forward_return": label.forward_return,
        "label_source_ref": label.label_source_ref,
        "case_id": label.case_id,
        "evidence_mode": label.evidence_mode,
    }
    expected_label_id = canonical_sha256(label_body)
    if row.get("ledger_status") != "validated" or row.get("label_id") != expected_label_id:
        raise ValueError(f"outcome ledger label hash/status mismatch at line {line_no}")
    record_body = {key: value for key, value in row.items() if key != "record_sha256"}
    if row.get("record_sha256") != canonical_sha256(record_body):
        raise ValueError(f"outcome ledger record hash mismatch at line {line_no}")
    if label.evidence_mode == DataMode.PROXY_RECONSTRUCTION.value:
        raise ValueError(f"proxy outcome found in validated ledger at line {line_no}")
    return expected_label_id


def append_validated_outcomes(
    path: str | Path,
    labels: Iterable[OutcomeLabel],
    *,
    evaluation_as_of: str,
) -> dict:
    report = PITBacktestEngine().evaluate_labels(
        labels=labels, evaluation_as_of=evaluation_as_of
    )
    accepted = []
    for row in report["accepted_labels"]:
        if not row.get("case_id"):
            report["rejected_labels"].append({
                "symbol": row.get("symbol"),
                "signal_as_of": row.get("signal_as_of"),
                "reason": "outcome_case_id_required",
            })
            continue
        if row.get("evidence_mode") == DataMode.PROXY_RECONSTRUCTION.value:
            report["rejected_labels"].append({
                "symbol": row.get("symbol"),
                "signal_as_of": row.get("signal_as_of"),
                "reason": "proxy_outcome_not_promoted_to_learning_label",
            })
            continue
        accepted.append(row)

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    appended, duplicates = 0, 0
    with target.open("a+", encoding="utf-8") as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_EX)
        try:
            existing_ids = set()
            stream.seek(0)
            for line_no, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    existing = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise ValueError(f"invalid outcome ledger JSONL at line {line_no}") from exc
                existing_ids.add(_validated_existing_label_id(existing, line_no))

            stream.seek(0, os.SEEK_END)
            end_pos = stream.tell()
            if accepted and end_pos:
                stream.seek(end_pos - 1)
                last_char = stream.read(1)
                if last_char != "\n":
                    stream.seek(0, os.SEEK_END)
                    stream.write("\n")
            stream.seek(0, os.SEEK_END)
            for row in accepted:
                label_id = canonical_sha256(row)
                if label_id in existing_ids:
                    duplicates += 1
                    continue
                record = {
                    **row,
                    "label_id": label_id,
                    "recorded_at": evaluation_as_of,
                    "ledger_status": "validated",
                }
                record["record_sha256"] = canonical_sha256(record)
                stream.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
                existing_ids.add(label_id)
                appended += 1
            stream.flush()
            os.fsync(stream.fileno())
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)

    return {
        "path": str(target),
        "accepted_count": len(accepted),
        "appended_count": appended,
        "duplicate_count": duplicates,
        "rejected_labels": report["rejected_labels"],
        "append_only": True,
    }


def load_available_outcomes(
    path: str | Path,
    *,
    evaluation_as_of: str,
) -> dict:
    """Read a complete validated ledger snapshot under a shared lock.

    Any malformed or tampered row invalidates the whole read. A caller must not
    silently learn from a partial ledger while another writer is appending.
    """
    target = Path(path)
    if not target.exists():
        return {
            "status": "empty", "by_case_id": {}, "conflicts": [],
            "rows_read": 0, "invalid_rows": 0,
        }

    labels, rows_read, invalid_rows = [], 0, 0
    with target.open("r", encoding="utf-8") as stream:
        fcntl.flock(stream.fileno(), fcntl.LOCK_SH)
        try:
            for line_no, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                    _validated_existing_label_id(row, line_no)
                    label = OutcomeLabel(
                        symbol=row["symbol"],
                        signal_as_of=row["signal_as_of"],
                        outcome_start=row["outcome_start"],
                        outcome_end=row["outcome_end"],
                        label_available_at=row["label_available_at"],
                        forward_return=row["forward_return"],
                        label_source_ref=row["label_source_ref"],
                        case_id=row.get("case_id", ""),
                        evidence_mode=row.get("evidence_mode", "public_reconstruction"),
                    )
                except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                    invalid_rows += 1
                    continue
                labels.append((row, label))
                rows_read += 1
        finally:
            fcntl.flock(stream.fileno(), fcntl.LOCK_UN)

    if invalid_rows:
        return {
            "status": "invalid_ledger", "by_case_id": {}, "conflicts": [],
            "rows_read": 0, "invalid_rows": invalid_rows,
        }

    valid = PITBacktestEngine().evaluate_labels(
        labels=[label for _, label in labels],
        evaluation_as_of=evaluation_as_of,
    )["accepted_labels"]
    valid_ids = {
        (row["case_id"], row["signal_as_of"], row["label_available_at"],
         row["label_source_ref"], row["forward_return"])
        for row in valid if row.get("case_id")
    }
    by_case: dict[str, list[dict]] = {}
    for row, _ in labels:
        identity = (row.get("case_id"), row.get("signal_as_of"),
                    row.get("label_available_at"), row.get("label_source_ref"),
                    row.get("forward_return"))
        if identity in valid_ids and row.get("case_id"):
            by_case.setdefault(row["case_id"], []).append(row)

    conflicts = sorted(
        case_id for case_id, values in by_case.items()
        if len({value.get("label_id") for value in values}) > 1
    )
    result = {
        case_id: values[-1]
        for case_id, values in by_case.items()
        if case_id not in conflicts and values
    }
    return {
        "status": "ok", "by_case_id": result, "conflicts": conflicts,
        "rows_read": rows_read, "invalid_rows": 0,
    }
