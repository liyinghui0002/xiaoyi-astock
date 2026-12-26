# D1调度登记表与D2生产者—消费者顺序｜2026-12-26

## 单一登记与同步约束

- ci/schedule_registry.py is the canonical code registry for active cron-to-group mapping, dispatch groups, group-to-unit lists, producer dependencies, input facts, and receipt acceptance rules.
- GitHub Actions requires cron expressions to be repeated in .github/workflows/scheduled-run.yml; tests/test_schedule_registry_contract.py enforces exact equality between YAML active cron entries and ACTIVE_SCHEDULE_MAP.
- The old 7 * * * 1-5 watchdog expression remains only in LEGACY_SCHEDULE_ALIASES for historical receipt/manual parsing; it is not an active trigger and is not included in the YAML equality set.
- No cron expression, schedule time, workflow permission, or runtime-data behavior was changed.

## Producer/consumer DAG

- u14_market_feed and u13_fund_flow are first in intraday, daily, close, and afterhours groups.
- Auction remains U14 then U17; prelayout remains isolated U28; global_collect remains isolated U15.
- U22/U23/U26/U27 execute after U14/U13 in afterhours.
- Unit failures remain locally isolated; this registry documents order/dependencies but does not add a central gate or stop later independent consumers.

## Receipt rules

- Default: reconcile latest attempt and unique per-unit receipts; failed/missing/not_implemented are incomplete.
- prelayout: U28 same-day broad snapshot with rows_written > 0.
- afterhours: same-day usable U14 market_all plus same-day receipt-bound U22/U23/U26/U27 outputs.
- watchdog: stale earlier success cannot mask a later incomplete attempt; bounded intraday throttle remains 75 minutes.

## Validation

- New contract tests compare the workflow cron set exactly, validate dispatch groups, ensure every unit exists, exclude U08, and enforce producer-first order.
- This is a sandbox candidate; no production workflow schedule was triggered or changed.
