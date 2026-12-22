"""Read-only smoke probe for the Tencent minute endpoint used by Candidate-T."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from core.sources import FetchError, tencent_minute


def main():
    symbol = "sh600000"
    try:
        result = tencent_minute(symbol)
    except FetchError as exc:
        print(json.dumps({"status": "failed", "symbol": symbol,
                          "error_type": type(exc).__name__, "error": str(exc)},
                         ensure_ascii=False))
        return 1

    ticks = result.get("ticks") or []
    summary = {
        "status": "success" if ticks else "empty",
        "symbol": result.get("symbol", symbol),
        "prev_close_present": result.get("prev_close") is not None,
        "tick_count": len(ticks),
        "first_tick_time": ticks[0].get("time") if ticks else None,
        "last_tick_time": ticks[-1].get("time") if ticks else None,
        "last_price_positive": bool(ticks and ticks[-1].get("price", 0) > 0),
        "source": result.get("source"),
    }
    print(json.dumps(summary, ensure_ascii=False))
    return 0 if ticks and summary["last_price_positive"] else 2


if __name__ == "__main__":
    sys.exit(main())
