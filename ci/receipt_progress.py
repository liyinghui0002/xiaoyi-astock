#!/usr/bin/env python3
"""Receipt-driven progress dispatcher; no external side effects."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def decide(receipt: dict[str, Any]) -> dict[str, Any]:
    receipt_id = str(receipt.get("receipt_id", "")).strip()
    if not receipt_id:
        raise ValueError("receipt_id is required")
    if "acceptance_met" not in receipt:
        raise ValueError("acceptance_met is required")

    accepted_value = receipt["acceptance_met"]
    if not isinstance(accepted_value, bool):
        raise ValueError("acceptance_met must be a boolean")
    accepted = accepted_value
    next_action = str(receipt.get("next_action", "")).strip()
    if not next_action:
        raise ValueError("next_action is required")
    next_check = receipt.get("next_check")
    fallback_route = str(receipt.get("fallback_route", "")).strip()
    if not accepted and (not next_check or not fallback_route):
        raise ValueError("next_check and fallback_route are required while waiting")
    independent = receipt.get("independent_tasks") or []
    if not isinstance(independent, list):
        raise ValueError("independent_tasks must be a list")

    return {
        "rule_id": "OPS-RECEIPT-001",
        "receipt_id": receipt_id,
        "receipt_action": "verify_then_close_or_sync" if accepted else "record_gap_and_set_recheck",
        "acceptance_met": accepted,
        "next_check": next_check,
        "next_action": {"task": next_action, "action": "execute_after_receipt_check" if accepted else "continue_now",
                        "blocked_by_receipt": False},
        "fallback_route": fallback_route or None,
        "continuation_required": True,
        "independent_work": [
            {"task": str(task), "action": "continue_now", "blocked_by_receipt": False}
            for task in independent
        ],
        "sync_required": ["issue_or_pr", "progress", "learning_case", "readback"],
        "safety": {
            "auto_merge": False,
            "production_config_changes": False,
            "real_notifications": False,
            "private_position_data_access": False,
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt_json", type=Path)
    args = parser.parse_args()
    receipt = json.loads(args.receipt_json.read_text(encoding="utf-8"))
    print(json.dumps(decide(receipt), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
