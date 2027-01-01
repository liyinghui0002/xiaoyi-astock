# U30 cross-board membership snapshot timing and atomicity labels (2026-12-31)

## Finding
U30 aligned membership snapshots by collection date. That proves only the same calendar date, not the same collection instant. Each board endpoint is paginated independently and currently returns count-reconciled but non-atomic membership. A date-aligned intersection can therefore be mistaken for an atomic cross-board membership observation.

## Correction
- Preserve per-board `collected_at`, `snapshot_atomic`, `consistency_status`, and temporal provenance status.
- Emit aggregate per-board atomicity and collection-timestamp alignment statuses on each overlap.
- Explicitly state `membership_cross_board_snapshot_atomic=false`; a common date never implies a common atomic snapshot.
- Carry these labels into the current-member K-line matrix and its limitations.
- Keep same-date membership as a descriptive candidate only; do not promote PIT.

## Boundaries
No provider request, pagination expansion, persistence, runtime-data write, provider permission change, strategy override, score or rank. A future atomic claim requires a provider-supported common snapshot token/version and a separately verified contract.

## Regression
- Same-day snapshots with different collection timestamps retain both labels.
- Matrix output preserves non-atomic and time-skew metadata.
