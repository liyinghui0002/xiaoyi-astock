"""Deprecated compatibility shim.

Processed unit results are no longer stored in shared_pool. They belong to the
providing unit's own data/units/<unit_id>/exports directory and are read directly
through core.unit_exchange. Raw public acquisition facts belong to core.facts.
"""
from .unit_exchange import publish, read_output, read_all_outputs, read_output_history

__all__ = ["publish", "read_output", "read_all_outputs", "read_output_history"]
