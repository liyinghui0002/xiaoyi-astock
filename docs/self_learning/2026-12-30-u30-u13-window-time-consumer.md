# U30 U13 per-window time-evidence consumer

Date: 2026-12-30
Merged: PR #405

## Purpose

U13 PR #400 already exposes the existing per-window `knowledge_mode` and per-day `source_available_at` / `collected_at` through the scoped public pool contract. U30 must validate these fields rather than continue reporting that the metadata is unavailable.

## Consumer rules

- Consume the existing U13 3/5/10/20 windows; do not recompute or read U13 private SQLite.
- Every complete window must declare either `system_collected_by_asof` or `public_history_reconstruction`.
- Every daily timestamp must be timezone-aware ISO-8601.
- All modes require `source_available_at <= as_of` and `collected_at >= source_available_at`.
- `system_collected_by_asof` additionally requires `collected_at <= as_of`.
- `public_history_reconstruction` may have `collected_at > as_of`; retain the explicit reconstruction label and never describe it as system knowledge at the historical cutoff.
- Mixed modes across horizons, missing fields, naive timestamps, future source availability or collection-before-source are fail-closed.
- Expose mode and source-time quality at window, symbol and U30 coverage levels.

## Hard boundary

This is descriptive provenance validation, not a strict PIT eligibility grant. U30 continues to return `pit_eligible=false` because P2 member-source permission/atomicity/effective intervals and U14 historical source coverage remain separate blockers. No membership lookup authorization, production registration, schedule, live data fetch, or trading behavior is changed.


## Test-fixture correction (2026-12-30)

- The first full CI run exposed a fixture mistake in `test_flow_window_rejects_collection_before_source_availability`: the collection time was set to 2026-12-29 14:00, but the source availability time was 2026-12-27 15:00, so collection was actually later than source availability and the expected rejection reason was invalid.
- Corrected the collection timestamp to 2026-12-27 14:00, which is truly before the fixture's source availability. This was a test-data error, not a production-code defect.
- Prevention: when testing temporal ordering, construct the invalid timestamp relative to the exact paired source timestamp, not merely relative to the overall as_of date.


## Merge receipt (2026-12-30)

- PR #405 merged to main: `805f844b997d70aba8b8fc621d3e5180316ca87b`; source head `626d35ec6b1a4dde47f68ed1a40b61ecb351a2ca`.
- Full suite 2363 tests / OK; U30 focused suite 58 tests / OK; U28 pre-layout 10 + 14 + 2363 tests / OK; manifest 29/0/2; Freshness SUCCESS.
- U30 continues to keep `pit_eligible=false`; P2 membership permissions/atomicity and U14 historical source coverage remain blockers.
