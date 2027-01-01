# Deterministic time-dependent test fixtures

Date, freshness, expiry, and session-boundary tests must not inherit the wall clock unless wall-clock behavior is the subject under test.

## Rules

- For an expiry test, set the test clock explicitly or use an expiry far enough in the future that it cannot expire during the supported lifetime of the fixture.
- For a freshness test using a historical output, pass an explicit `today` value consistent with the fixture's `data_date`.
- If testing real-time behavior, freeze/inject the clock and test both sides of the boundary.
- A CI failure caused by a fixture expiring as the calendar advances is a test defect, not evidence that production expiry/freshness logic is wrong.
- Do not change production freshness or calendar policy merely to make a stale fixture pass.

## 2027-01-02 repair

- `test_override_force_closed`: change the fixture expiry from 2026-12-31 to 2999-12-31 so the forced closure remains active independent of current date.
- `test_outputs_plan_strong_boxes_with_reason` and `test_outputs_emit_keeps_reason_in_extra`: pin `today=2026-12-31` to match their 2026-12-28 historical output and three-day freshness window.
- Only test fixtures changed; production calendar, freshness logic, recommendation logic, provider, runtime-data and scheduling are untouched.
