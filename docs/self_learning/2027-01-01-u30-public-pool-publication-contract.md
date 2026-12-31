# U30 public-pool publication contract (2027-01-01)

## Root cause
- `analyze_u30_inputs()` produced `price_response_matrix` and `fund_price_cross_validation` as internal diagnostic fields.
- `UnitBase.run()` publishes only the `publish` object, and the U30 publish object did not include either matrix.
- The shared-pool sanitizer also did not whitelist the two top-level fields or their nested 3/5/10/20-session structures.
- U30's membership and leader continuity metadata existed in the watchlist builder but was filtered by the nested-field allowlist.

## Correction
- U30 now explicitly attaches both matrices to its public `publish` payload.
- The price matrix carries each board's independent context and per-board relative comparison status; mixed industry/concept kinds are never averaged.
- The public pool allowlist includes only named U30 diagnostic fields, nested window keys 3/5/10/20, controlled fact references, membership atomicity metadata, and leader observation continuity/absence metadata.
- Unknown top-level and nested fields remain dropped.

## Regression
- A local synthetic test exercises `UnitBase.run → pool.publish → safe_public_payload → read_output`.
- It asserts that price windows, board context, flow-price alignment, and membership/leader continuity fields survive publication.
- It also asserts that unknown/private fields are removed.
- The fixture patches all fact reads and uses temporary test-state/pool paths; it makes no provider request.

## Boundaries
- This is publication-contract plumbing only. It does not change U13 aggregation, U14 source rights, PIT eligibility, strategy scores, rankings, votes, recommendations, unit registration, schedules, runtime-data, notifications, or production configuration.
