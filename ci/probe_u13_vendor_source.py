"""One-shot, read-only U13 THS/Eastmoney provider probe.

Calls THS once and Eastmoney once for one public symbol. It never writes to
Xiaoyi state, shared_pool, production outputs, or a trading account.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.capital_flow import collect_vendor_flow_evidence, load_optional_provider


def main() -> int:
    symbol = sys.argv[1] if len(sys.argv) > 1 else "600000"
    report = {
        "probe": "u13_vendor_source_read_only",
        "symbol": symbol,
        "requests": {"ths_rank": 1, "eastmoney_symbol_history": 1, "retries": 0},
        "writes": [],
        "date_policy": "retain provider dates; do not infer expected market date or promote midnight serialization to intraday precision",
    }
    try:
        provider = load_optional_provider()
        ak = provider.ak  # import the optional package only for this explicit probe
        set_timeout = getattr(ak, "set_timeout", None)
        if callable(set_timeout):
            set_timeout(12)
        evidence, audit = collect_vendor_flow_evidence(
            provider,
            [symbol],
            fact_date=None,  # record source dates; do not guess today's market date pre-open
            eastmoney_limit=1,
            eastmoney_symbols=[symbol],
        )
        report.update({
            "adapter_version": provider.version,
            "audit": audit,
            "evidence": evidence,
        })
    except Exception as exc:
        report.update({
            "adapter_status": "unavailable",
            "failure": type(exc).__name__,
        })
    out = json.dumps(report, ensure_ascii=False, indent=2, default=str)
    Path("ci_artifacts").mkdir(exist_ok=True)
    Path("ci_artifacts/u13_vendor_source_probe.json").write_text(out + "\n", encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
