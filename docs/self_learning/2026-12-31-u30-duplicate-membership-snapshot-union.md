# U30 duplicate membership snapshot union guard (2026-12-31)

## Finding
`build_cross_board_membership` accepted multiple complete snapshots for the same `(kind, board_code, snapshot_date)`. Its symbol accumulator then combined members from those snapshots while de-duplicating the board label. A stock present only in an earlier snapshot and another present only in a later snapshot could therefore both appear as members of one synthetic board snapshot and create false cross-board overlaps.

## Correction
- Identify duplicate snapshot identities before joining members.
- Exclude every snapshot for a duplicated `(kind, board_code, snapshot_date)`; never union or silently choose one.
- Keep same board_code under different kinds distinct.
- Expose duplicate identity count and excluded snapshot count in coverage.
- Preserve existing date, count, duplicate-member and symbol-shape fail-closed checks.

## Boundaries
This does not make provider pagination atomic, grant data-use permission, establish provider valid-time intervals, or promote PIT eligibility. Unique count-reconciled non-atomic snapshots remain current-day descriptive candidates only. No provider request, persistence, runtime-data write, strategy override, score or rank is added.

## Regression
- Two disjoint same-board snapshots plus a concept snapshot containing both symbols must produce zero overlaps.
- Same board_code with different board kinds remains distinct.
