# U30 mixed board relative comparison integrity (2026-12-31)

## Finding
U30 computed a single mean board return for a cross-board member and subtracted it from the stock return. The membership can contain both industry and concept boards. Their constituent definitions and classification scopes differ; averaging them creates a synthetic reference that can be misread as one comparable sector benchmark.

## Correction
- Preserve every board's same-as-of return separately.
- Compute stock excess versus each board independently when both values are present.
- Retain the compatibility field `relative_to_board_mean_change_pct` only when all member boards have same-as-of returns and all share the same board kind.
- For mixed industry/concept membership, return null for the aggregate and set `relative_comparison_status=mixed_board_kinds_not_aggregated`.
- If any board fact is missing/stale, keep the aggregate unknown; never average a subset.

## Boundaries
This is descriptive arithmetic only. It adds no ranking, score, vote, causality inference, strategy override, source fetch, or PIT eligibility. It does not modify U01-U29 or upstream data contracts.

## Regression
- Mixed industry/concept: no aggregate mean; per-board excess remains available.
- Same-kind boards: descriptive mean retained with per-board values.
