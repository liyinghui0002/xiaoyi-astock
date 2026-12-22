"""Live read-only connectivity smoke test for public market-data adapters.

This is diagnostic only: it is not a production gate and does not change data,
unit state, shared-pool facts, or schedules.
"""
from __future__ import annotations

import traceback
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core import sources


CHECKS = [
    ("sina_market_count", sources.market_count),
    ("sina_market_page_1", lambda: sources.market_page(page=1, num=100)),
    ("sina_market_page_2", lambda: sources.market_page(page=2, num=100)),
    ("sina_index_quotes", lambda: sources.sina_quotes(["sh000001", "sz399001", "sz399006"])),
    ("sina_industry_boards", lambda: sources.boards("industry")),
    ("sina_concept_boards", lambda: sources.boards("concept")),
    ("sina_kline_600000", lambda: sources.sina_kline("sh600000", datalen=5)),
    ("tencent_minute_600000", lambda: sources.tencent_minute("sh600000")),
]


def describe(value):
    if isinstance(value, dict):
        if "ticks" in value:
            return f"ticks={len(value.get('ticks') or [])}, source={value.get('source')}"
        return f"rows={len(value)}"
    if isinstance(value, list):
        return f"rows={len(value)}"
    return str(value)


def main() -> int:
    failed = []
    for name, fn in CHECKS:
        try:
            value = fn()
            if value is None or value == [] or value == {}:
                raise RuntimeError("empty response")
            print(f"PASS {name}: {describe(value)}", flush=True)
        except Exception as exc:  # noqa: BLE001 - report each source independently
            failed.append(name)
            print(f"FAIL {name}: {type(exc).__name__}: {exc}", flush=True)
            traceback.print_exc(limit=2)
    print(f"SUMMARY passed={len(CHECKS) - len(failed)} failed={len(failed)}", flush=True)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
