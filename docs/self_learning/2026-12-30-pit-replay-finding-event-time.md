# P5 Replay finding event-time correctness

Date: 2026-12-30
Rule: replay decision time and physical collection time are distinct facts.

## Root cause confirmed on main

- `UnitBase.run()` activates `ReplayContext` only while `analyze()` runs.
- It exits that context before `_write_findings()`.
- `UnitStore.record_finding()` previously called `now_iso()` once and reused that wall-clock value for `first_entry_time`, `event_time`, and `collected_at`.
- The old PR #38 branch changed the broader clock/replay lifecycle, but that branch is far behind main and modifies shared core files. Its implementation is not copied wholesale.

## Narrow current-main correction

- For a replay call only, `UnitBase._write_findings()` passes the validated `ReplayContext.as_of` to `UnitStore.record_finding()`.
- `UnitStore` normalizes that event timestamp to `Asia/Shanghai` local storage format and uses it for `first_entry_time` and `event_time`.
- `collected_at` is independently generated from the real wall clock at the time the event is persisted.
- Normal execution passes no event-time override; existing wall-clock behavior is preserved.
- Run start/end and `runlog` timestamps remain wall-clock execution metadata. They are not rewritten to historical decision time.

## Regression coverage

1. A replayed finding stores event time equal to as_of.
2. Its collected_at remains the actual write time.
3. UTC offsets normalize to Shanghai local time.
4. Invalid explicit replay event time fails closed without inserting an event.
5. Normal non-replay findings continue to use wall-clock time for both event_time and collected_at.

## Scope and limits

- Test mode only; no production scheduling or registration.
- No changes to ReplayContext evidence modes, DataMode, U26 identity/state, public pool, notifications, trading, or runtime databases.
- This patch fixes event chronology only. It does not establish source licensing, historical source availability, or U30 strict-PIT eligibility.
- U30 P5 adapter still needs a separate compatibility review; current main's ReplayContext does not accept the old adapter's `evidence_mode` keyword.
