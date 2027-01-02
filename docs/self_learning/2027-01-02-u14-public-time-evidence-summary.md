# U14 public freshness evidence projection

## Finding
U14 already computes `date_basis`, `date_verification_status`, `date_verification`, and ticktime shape counts in the fact quality object. Its market_all rule correctly distinguishes a missing provider-native source timestamp from a date that was independently cross-checked against the same provider's full datetime quote channel. The public output sanitizer in `core/pool.py` was dropping those details because the nested allowlist did not include the fields.

## Change
The U14-specific public quality summary now preserves:
- provider-native `source_timestamp` (including the literal `missing`);
- `date_basis` and verification status/details;
- ticktime format counts/examples;
- page/unique-symbol/duplicate/market-count diagnostics and fallback note.

This does not manufacture a provider timestamp. A `cross_source_sampled` date remains explicitly distinct from `source_timestamp`. Unknown/private fields remain dropped.

## Validation
Added a sanitizer regression test asserting both visibility of the verified-date evidence and continued removal of an unapproved debug field. Candidate branch only; full exact-HEAD CI required. No runtime data, provider calls, schedule, or production configuration changed.
