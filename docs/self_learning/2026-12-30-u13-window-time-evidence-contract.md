# U13 3/5/10/20-day public window time-evidence contract

Date: 2026-12-30

## Existing data, not new collection

`aggregate_fund_flow_windows()` already validates each eligible daily row's:
- `source_available_at` (not after the requested `as_of`);
- `collected_at` (not before source availability, and not after `as_of` when system-collected mode is required);
- trading date, amount and provider/unit/flow-definition contract.

Before this change, those timestamps remained in the internal eligible-row map but were omitted from each complete window's public `daily_direction_sequence`. The public window also omitted its `knowledge_mode`.

## Public contract addition

Each complete 3/5/10/20-day window now carries:
- `knowledge_mode` matching the aggregator's existing top-level mode;
- each daily direction entry carries `source_available_at` and `collected_at` beside `data_date`, `sign`, and `direction`.

The shared-pool sanitizer allows only those two exact timestamp keys in the daily direction item and the exact `knowledge_mode` key at the window level. Unknown nested fields, arbitrary text, secret-like keys and unapproved horizons remain filtered. Legacy intraday/daily window paths are unchanged.

## Meaning and safety boundary

- `system_collected_by_asof` means the daily rows passed the existing collection cutoff checks; it is not a new claim about licensing or third-party redistribution rights.
- `public_history_reconstruction` may carry a `collected_at` later than `as_of`; the explicit timestamps make that distinction visible rather than hiding it.
- This change does not fetch, archive, retain, or redistribute additional data. It only exposes already-validated metadata through the existing public output.
- U30 continues to set `pit_eligible=false`. Per-window time metadata is necessary for review but does not resolve P2 membership-source permission/atomicity, U14 historical source coverage, or the full evidence provenance contract.
- No formula, ranking, amount, unit, provider, request budget, schedule, U30 registration, or production behavior changes.
