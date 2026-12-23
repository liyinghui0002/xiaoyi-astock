# 002467 per-unit runtime receipt audit

- Target: 二六三 (002467), 2026-12-09 through 2026-12-22.
- Reads each unit's own state.sqlite from the runtime-data branch using SQLite read-only mode.
- Scans unit DB text/JSON fields for 002467 and 二六三; keeps each unit's results separate.
- Global logs and shared_pool are scanned separately as reference sections; they do not replace unit-private receipts.
- Records database SHA256 and SQLite integrity_check; no runtime-data file is modified.
- Rows without a date remain date_unknown. A zero text match is not proof a unit did not observe the stock.
- This is a runtime receipt audit, not a new backtest, not a full source completeness claim, and not a production change.
