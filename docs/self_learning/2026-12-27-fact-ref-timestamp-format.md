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

## Current-main integration receipt｜2026-12-27
- Reapplied the #139 delta onto current main `f47bc732c1a2f9c1741e487d8ae4fcb4265c6cf7` as PR #150; the watchdog parent tree was not copied.
- The current-main PR exact-head CI is pending; historical #139 runs do not substitute for this branch's verification.

## Exact HEAD sandbox receipt｜2026-12-27
- Code/test HEAD: `b4e28342afa836dd37feb19b656d0802ff180055`; source blob `6a1d1a7bad649d67f72ae499f7f828c2ccb27f46`, test blob `7c7599dce2081b9810789fc5dcc42881620bdb49`.
- Push Run `52013597295` / Job `160821416466` SUCCESS. The new `test_safe_ref_timestamp_requires_canonical_full_iso_datetime` regression passed in the targeted suite and full suite; receipt-lineage targeted 8 tests, run_group targeted 6 tests, full repository **296 tests / OK**.
- PR #139 remains based on #125 exact HEAD `2317003472f9877dfdb0d9095f1d5d142510c65c`; compare ahead2/behind0. PR remains Open/unmerged.
- Stacked children #142 and #123 still require parent refresh and their own exact-HEAD validation; no child result is inferred from this run.
- Sandbox passed; production fact writes and natural workflow receipts remain unverified. No payload export, strategy, production schedule, Secret, notification or U08 change.
