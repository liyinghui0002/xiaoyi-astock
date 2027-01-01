> 迁移说明：本记录从历史PR #410选择性迁移；当前候选PR #570待精确HEAD验证。本文描述outcome-only标签，不是策略特征，也不证明真实成交或数据来源许可。

# PIT forward outcome labels (separate from strategy features)

Date: 2026-12-30
Current-main candidate: `feat/pit-forward-outcome-labels-current-main-20261230-r3`

## Contract

- Freeze the decision at the next trading session's 09:30–09:35 window using the prior signal day; without intraday execution bars, use that session's close only as an explicitly labeled proxy entry.
- Outcome horizons begin at 09:30 on the following trading session and end at 15:00 on the horizon's final session (1/3/5/10/20 sessions).
- Label availability is the next trading session at 09:30 after the horizon end. A label is not mature before that timestamp.
- Calendar sessions must be sorted and unique; entry must be the next session after signal; decision timestamp must be timezone-aware and within the decision window.
- Price bars must be sorted, unique, on-calendar, finite and internally consistent. A missing intermediate session stops the contiguous sample; later bars cannot be skipped over to complete a horizon.
- Output is outcome-only: `entry_execution_is_proxy=true`, `actual_fill_proven=false`, `not_passed_to_strategy=true`. Percent returns are separate labels, not strategy features.
- Existing `OutcomeLabel.validate_for_signal` / `PITBacktestEngine.evaluate_labels` continue to enforce label maturity and separate label evaluation from feature manifests.

## Validation scope

- 11 focused regression tests cover entry timing, decision cutoff/timezone, calendar chronology, invalid/non-finite prices, missing/duplicate/unsorted bars, contiguous horizons, label maturity, and proxy-only semantics.
- Existing `.github/workflows/test-pre-layout.yml` already watches `research/pit_backtest/**` and runs full unittest discovery; no workflow or shared CI file change is needed for this helper.

## Limits

This helper does not prove an actual 09:35 execution, historical data collection, source availability, or provider licensing. It must not be fed back into the strategy's feature inputs. Use only with separately qualified price-bar evidence; proxy execution labels remain proxy evidence.
