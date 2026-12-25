"""Backward-compatible U13 import path for the shared pure fund-flow window helper.

The implementation lives in core so independent units can reuse the pure
calculation without importing another unit's business module.
"""
from core.fund_flow_windows import (
    SHANGHAI,
    WINDOWS,
    _instant,
    aggregate_fund_flow_windows,
    invalid_fund_flow_windows,
)

__all__ = [
    "SHANGHAI",
    "WINDOWS",
    "_instant",
    "aggregate_fund_flow_windows",
    "invalid_fund_flow_windows",
]
