"""Shared evaluation win/lose thresholds for U24/U25/U26 (single source).

Case outcome labelling: ret >= WIN_THRESHOLD -> success,
ret <= LOSE_THRESHOLD -> fail, otherwise pending. Units may still override
via params; these are only the shared defaults.
"""
from __future__ import annotations

WIN_THRESHOLD = 3.0
LOSE_THRESHOLD = -3.0
