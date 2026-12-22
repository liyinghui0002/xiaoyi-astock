"""Read-only live-source probe for U14; never writes facts, state, or shared-pool data."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core import sources  # noqa: E402

INDEX_SYMBOLS = ["sh000001", "sz399001", "sz399006", "sh000688", "bj899050"]


def probe(name, fn):
    try:
        value = fn()
        return {"status": "ok", "value": value}
    except Exception as exc:  # noqa: BLE001 - each source is isolated
        return {"status": "unavailable", "error": f"{type(exc).__name__}: {str(exc)[:240]}"}


def main() -> int:
    checked_at = datetime.now(timezone.utc).isoformat()
    market = probe("market_page", lambda: sources.market_page(page=1, num=20, sort="symbol", asc=1))
    count = probe("market_count", sources.market_count)
    indexes = probe("sina_quotes", lambda: sources.sina_quotes(INDEX_SYMBOLS))
    industry = probe("industry_boards", lambda: sources.boards("industry"))
    concept = probe("concept_boards", lambda: sources.boards("concept"))

    market_rows = market.get("value") if market["status"] == "ok" else []
    index_rows = indexes.get("value") if indexes["status"] == "ok" else {}
    industry_rows = industry.get("value") if industry["status"] == "ok" else []
    concept_rows = concept.get("value") if concept["status"] == "ok" else []

    summary = {
        "checked_at_utc": checked_at,
        "mode": "read_only_live_source_probe",
        "writes_state": False,
        "writes_facts": False,
        "writes_shared_pool": False,
        "sources": {
            "market_page": {
                "status": market["status"], "rows": len(market_rows),
                "sample": [{"symbol": x.get("symbol"), "name": x.get("name"),
                            "ticktime": x.get("ticktime"), "price": x.get("price")}
                           for x in market_rows[:3]],
                **({"error": market["error"]} if "error" in market else {}),
            },
            "market_count": {
                "status": count["status"], "reported_total": count.get("value"),
                **({"error": count["error"]} if "error" in count else {}),
            },
            "sina_quotes": {
                "status": indexes["status"], "returned": len(index_rows),
                "symbols": sorted(index_rows.keys()),
                "timestamp_samples": [x.get("source_timestamp") for x in index_rows.values()][:3],
                **({"error": indexes["error"]} if "error" in indexes else {}),
            },
            "industry_boards": {
                "status": industry["status"], "rows": len(industry_rows),
                "sample": [x.get("name") for x in industry_rows[:5]],
                **({"error": industry["error"]} if "error" in industry else {}),
            },
            "concept_boards": {
                "status": concept["status"], "rows": len(concept_rows),
                "sample": [x.get("name") for x in concept_rows[:5]],
                **({"error": concept["error"]} if "error" in concept else {}),
            },
        },
        "limits": [
            "A reachable endpoint does not prove full-market coverage or intraday freshness.",
            "Sina rank rows may not include a source trading date/time; preserve missing timestamps as unknown.",
            "This probe does not validate production facts, downstream unit decisions, or trading execution.",
        ],
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2, default=str))
    reachable = sum(x["status"] == "ok" for x in (market, count, indexes, industry, concept))
    return 0 if reachable else 2


if __name__ == "__main__":
    raise SystemExit(main())
