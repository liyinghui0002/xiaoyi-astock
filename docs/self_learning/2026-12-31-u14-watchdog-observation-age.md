# U14 watchdog receipt observation-age correction

Date: 2026-12-31
Scope: candidate-only correction to `ci/run_group.py::_market_feed_observation_complete`.

## Observed production failure

Two natural watchdog runs on 2026-12-31 reused the same U14 same-day snapshot instead of refreshing it:

- Run `52913202931` (intraday catch-up): the prior U14 receipt was from Run `52889981136`, started 10:56:12 +08; `market_all.source_timestamp=missing`, `date_basis=cross_source_sampled`, `date_verification_status=verified`. The watchdog omitted U14.
- Run `52917001288` (close catch-up): the same 10:56 U14 receipt was still treated as complete more than three hours later. The watchdog receipt contained U13 partial, U21 success and U27 success, but no U14 receipt.

The main-branch helper returned `True` for `cross_source_sampled` after same-day verification alone. That proves the sampled rows belonged to the requested date; it does not prove that the snapshot is still recent.

## Corrected contract

- Date validity and observation freshness are independent checks.
- For `source_timestamp`, the provider timestamp must be parseable, non-future and younger than `WATCHDOG_INTRADAY_THROTTLE_MIN` (currently 75 minutes).
- For `cross_source_sampled`, keep `source_timestamp=missing`; use an explicit `market_all.collected_at` when present, otherwise the group `started_at` as a conservative collection-time lower bound. It must also be non-future and younger than 75 minutes.
- Missing/invalid observation time fails closed and causes U14 to remain in the watchdog refresh plan.
- The 75-minute value reuses the existing watchdog refresh throttle; this change does not alter cron expressions, workflow schedules, data providers, score weights or trading rules.

## Candidate regression coverage

- Same-day cross-source verified receipt older than 75 minutes is rejected and U14 is first in the close catch-up order.
- A receipt younger than 75 minutes is reusable; exactly 75 minutes is expired.
- Explicit collection time takes precedence over group start time.
- Missing observation time is rejected.
- Full provider timestamps older than 75 minutes are rejected; future and malformed values remain rejected.

## Verification boundary

This document describes a feature-branch candidate. It is not merged or deployed. CI on the exact candidate HEAD is required. A passing test proves the watchdog's receipt-age decision only; it does not prove that a new U14 provider request succeeds or that the resulting market data has a complete source timestamp.
