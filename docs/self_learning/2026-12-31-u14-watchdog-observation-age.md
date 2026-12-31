# U14 watchdog receipt observation-age correction

Date: 2026-12-31
Scope: candidate-only correction to `ci/run_group.py::_market_feed_observation_complete`.

## Observed production failure

The same U14 same-day snapshot was reused instead of refreshed across one natural schedule run and two later workflow-dispatch runs:

- Run `52913202931` is the natural GitHub `schedule` event (actor `liyinghui0002`), phase `afternoon`, catch-up plan `intraday`. The prior U14 receipt was from Run `52889981136`, started 10:56:12 +08; `market_all.source_timestamp=missing`, `date_basis=cross_source_sampled`, `date_verification_status=verified`. The watchdog omitted U14.
- Run `52917001288` is `workflow_dispatch` (actor `github-actions[bot]`), phase `close`; the same 10:56 U14 receipt was still treated as complete more than three hours later. Its receipt contained U13 partial, U21 success and U27 success, but no U14.
- Run `52920875953` is also `workflow_dispatch` (actor `github-actions[bot]`), phase `afterhours`; it again produced U13 partial, U21 success and U27 success, but no U14. Its upstream dispatch origin is not established by the available run metadata.

Only `52913202931` counts as a natural GitHub schedule event. The two `workflow_dispatch` runs are useful runtime evidence but must not be counted as natural schedule liveness.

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


## Clean-main selective port and E-171 record

- The original PR #487 contains report/outbox/lock runtime artifacts in its changed-file history; only `ci/run_group.py`, `tests/test_watchdog_group_receipts.py` and this learning record are ported to a clean branch based on current main.
- E-171 is recorded in `ERRORS.md` using the existing `stale_input_unlabeled` fingerprint; the two `workflow_dispatch` runs remain separate observations and are not counted as natural schedule liveness.
- Latest runtime-data Run `52931518804` (2026-12-31 16:28:54 +08) produced U14 success with 5586 symbols, `date_basis=cross_source_sampled`, `source_timestamp=missing`, `date_verification_status=verified`, and `written=0`. It confirms a successful sampled date check, not a complete provider timestamp or complete index/market history.
- The watchdog freshness fix validates the age of the observation separately from the date. It does not force provider timestamps to be invented and does not change the provider, cron, notification, scoring or trading behavior.

## PR #494合入回执（2026-12-31）

- PR #494已合并main；PR HEAD `bcf842895dae8f286183634ecfd32b3e5e360713`，merge commit `87145e3467a5d2c27d2a93c704ea45075fca6807`。
- 最终精确HEAD U28 Run `52946688783` / Job `163925914011`：2917 tests / OK；Core/receipt-lineage Run `52946688934` / Job `163925915189`：2917 tests / OK；fingerprint map Run `52946688814` SUCCESS；freshness Run `52946688782` SUCCESS；manifest 29/0/2。
- 代码已进入main，但合并后自然watchdog尚未回读；下一个自然watchdog需核对是否按观察年龄刷新U14、产生新的U14回执。provider source_timestamp仍缺失，不得将该代码合并称为数据源恢复。

## 最新runtime-data复核（Run 52938031925，2026-12-31 17:16–17:20 +08）

U14再次status=success、symbols=5586、date_basis=cross_source_sampled、source_timestamp=missing、date_verification_status=verified、written=0。该组消费的market_kline_daily事实采集于16:29:51，source_timestamp仍missing、quality_status=partial；个股K线样本quality_status=ok但source_timestamp也missing。PR #494合并后尚无新的自然watchdog/U14回执，因此75分钟观察年龄保护尚未完成生产回读验收。
