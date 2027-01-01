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


## Rounded-zero net amount ambiguity (2027-01-01)

- U13 calculates the aggregate direction from the unrounded sum, then publishes `net_amount` rounded to two decimal places. A small positive/negative sum can therefore be published as `0.00` while `direction` and the trailing direction streak retain the unrounded sign.
- U30 must not infer a net sign from the rounded zero. If the public amount is zero but direction is non-`balanced`, mark the window `window_contract_incomplete` with `net_direction_sign_unverifiable_after_rounding`; do not silently repair the upstream value or claim an independently verified sign.
- A zero amount with `balanced` direction remains eligible for normal sequence-consistency checks. Positive/negative rounded amounts continue to be checked against the declared direction.
- Regression covers both inflow and outflow ambiguity, plus a genuinely balanced zero fixture.
- This is a read-only consumer-contract correction, not a change to U13 aggregation, scoring, PIT eligibility, or production behavior.
