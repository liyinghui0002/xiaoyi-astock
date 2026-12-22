"""Read-only live Sina quote probe for U17 inputs; never writes unit state or shared pool."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import sources  # noqa: E402

SYMBOLS = ["bj920000", "bj920001"]


def main() -> int:
    checked_at = datetime.now(timezone.utc).isoformat()
    try:
        quotes = sources.sina_quotes(SYMBOLS)
        error = None
    except Exception as exc:  # noqa: BLE001 - report source failure without side effects
        quotes = {}
        error = f"{type(exc).__name__}: {str(exc)[:240]}"
    records = []
    for symbol in SYMBOLS:
        q = quotes.get(symbol) or {}
        records.append({
            "symbol": symbol,
            "returned": bool(q),
            "name": q.get("name"),
            "open": q.get("open"),
            "prev_close": q.get("prev_close"),
            "price": q.get("price"),
            "source_date": q.get("date"),
            "source_time": q.get("time"),
            "source_timestamp": q.get("source_timestamp"),
            "source": q.get("source"),
        })
    result = {
        "checked_at_utc": checked_at,
        "mode": "read_only_live_quote_probe",
        "writes_state": False,
        "writes_facts": False,
        "writes_shared_pool": False,
        "requested_symbols": SYMBOLS,
        "returned_count": len(quotes),
        "records": records,
        "error": error,
        "limits": [
            "Current quote snapshots do not prove an auction-window observation.",
            "Use U17 live CLI only during the actual auction window; this probe is source reachability/field evidence only.",
        ],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2, default=str))
    return 0 if quotes else 2


if __name__ == "__main__":
    raise SystemExit(main())
