# U30 U13 continuity sequence integrity (2026-12-31)

## Finding
U30 already checked that U13 positive/negative/flat day counts matched the daily direction sequence and that published ratios/streaks were within broad numeric bounds. It did not prove that the ratios and streak statistics were actually derived from that same sequence. A structurally valid but internally contradictory U13 window could therefore be accepted as descriptive evidence.

## Root cause
The consumer contract validated field presence, ranges, and day-count totals, but not cross-field arithmetic consistency. This is a consumer-side contract gap; no evidence indicates that U13's source aggregation algorithm itself is defective.

## Rule
- Recalculate positive/negative/flat ratios from the validated daily sign sequence using U13's four-decimal rounding convention.
- Recalculate longest and trailing positive/negative streaks from that sequence.
- Recalculate net-direction trailing streak using the aggregate net amount's sign.
- Reject any mismatch as `window_contract_incomplete`; never silently repair or overwrite the U13 values.
- Keep U30 read-only: do not refetch, reaggregate, or mutate U13 data. Do not change PIT status, source quality, score, rank, vote, or recommendation semantics.

## Regression coverage
- `test_u13_window_rejects_continuity_ratios_that_disagree_with_daily_sequence`
- `test_u13_window_rejects_streaks_that_disagree_with_daily_sequence`
- `test_u13_window_rejects_net_direction_streak_that_disagrees_with_net_amount`

## Evidence boundary
The fix validates internal consistency only. It does not establish vendor accuracy, complete turnover denominators, U13 sector linkage, U14 benchmark availability, strict PIT, natural U30 execution, or production readiness.
