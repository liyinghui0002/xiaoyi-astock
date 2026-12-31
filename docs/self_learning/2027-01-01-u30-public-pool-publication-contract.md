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
- Test: `tests/test_u30_isolated_mode.py::U30IsolatedModeTests.test_unitbase_publication_preserves_u30_diagnostic_matrices_and_watchlist_contract`.

## Nested deny-by-default regression follow-up (2027-01-01)

### Finding
The first end-to-end publication fixture checked unknown/private keys at the root of each U30 matrix/validation/watchlist record, but did not exercise unknown keys inside the nested handlers. The sanitizer had explicit nested allowlists; the missing piece was a negative regression at those nested boundaries, not an observed data leak.

### Correction
- Extend the same synthetic `UnitBase.run → pool.publish → safe_public_payload → read_output` test with private sentinels in board context, sector-flow evidence, matrix windows, flow-price alignment, U13 evidence refs and leader-watchlist evidence refs.
- Assert every sentinel is absent after the real read-back while approved sibling values (sector-flow vendor, session basis, alignment summary, evidence-ref identity and continuity metadata) remain.
- Keep the global nested allowlist unchanged; `alignment.summary` remains scoped to the U30 alignment schema.

### Regression and evidence
- Test-only commit: `618b21c7525f321bece8adf05949bd4e00f34bd4`.
- Core/receipt-lineage Run `53033419752`, U28 Run `53033419720`, U27 safety Run `53033419736`: each passed 3,014 tests / OK.
- Freshness Run `53033419695`: SUCCESS, 11 ahead / 0 behind at that tested code HEAD.

### Boundaries
This is CI/synthetic evidence only. It does not establish provider rights, U13/U14 source completeness, strict PIT, a natural U30 run, registration, scheduling or production readiness.

## Overall boundaries
- This is publication-contract plumbing only. It does not change U13 aggregation, U14 source rights, PIT eligibility, strategy scores, rankings, votes, recommendations, unit registration, schedules, runtime-data, notifications, or production configuration.
