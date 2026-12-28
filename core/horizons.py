"""Shared evaluation horizons for U24/U25/U26 (single source).

Short/mid horizons (3/5/10/20/60) are unchanged. Long-cycle horizons
(120/240 trading days, ~half/full year) are added for long-horizon review:
they stay pending/insufficient until enough exchange-confirmed future
sessions exist — never extrapolated from bar counts.

MATURITY_HORIZON keeps the historical 60-day "matured" definition so
case_status/gating semantics do not change when horizons are extended.
"""
from __future__ import annotations

HORIZONS = (3, 5, 10, 20, 60, 120, 240)
MATURITY_HORIZON = 60
