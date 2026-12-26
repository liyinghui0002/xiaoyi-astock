# Fact lineage timestamp format contract｜2026-12-27

## Root cause
`datetime.fromisoformat()` accepts more than the receipt contract intends: compact dates (`20261226`), ISO week dates (`2026-W52-5`), reduced-precision datetimes (`2026-12-26T12:00`) and compact full datetimes can be parsed as datetime objects. Returning those raw strings as exact `source_timestamp` / `collected_at` metadata can overstate timestamp precision and weaken freshness/lineage evidence.

## Contract
- Preserve only complete extended ISO date+clock timestamps: `YYYY-MM-DD[T ]HH:MM:SS[.ffffff][Z|±HH:MM]`.
- Validate the calendar date, clock and offset after the strict shape check.
- Date-only values remain `UNKNOWN`; clock-only values remain `time_only`; sentinel values remain unchanged.
- Do not infer missing dates, seconds, time zones or publication instants.

## Regression coverage
`test_safe_ref_timestamp_requires_canonical_full_iso_datetime` accepts full timestamps with/without timezone and up to six fractional digits; rejects compact dates, week dates, reduced precision, compact datetime, trailing junk, impossible dates/times and over-precision fractions.

## Scope and evidence
This is a metadata precision correction in PR #139 only. It does not change fact payloads, source availability, strategy, ranking, production scheduling, notifications or U08. Exact-HEAD CI is required before marking the change tested. PR #142 is a stacked child that also modifies `core/facts.py`; refresh it only after this parent change is verified, preserving its immutable snapshot filename fix.
