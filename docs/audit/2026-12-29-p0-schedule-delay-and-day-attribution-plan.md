# 2026-12-29｜P0 方案（待 Owner 决策）：调度延迟 + 跨日归属错位

> 只给方案，不改 cron / 不改 workflow / 不改 dispatch 脚本。需 Owner 明确批准后再实施。

## 1. 现象（已核实）

- 12-28 调度覆盖：ok=daily/intraday/prelayout；**missing=premarket/auction/close/afterhours**。
- GitHub `scheduled-run` 实际触发远晚于 cron：cron 01:35Z/02:15Z/07:10Z，实际 run created_at 17:40Z、17:50Z、18:03Z（延迟数小时，GitHub schedule 队列延迟不可控）。
- `afterhours` 于 2026-12-29 01:40:44（CST）才跑，回执 `phase=premarket`、`idempotency.key=afterhours|2026-12-29|normal` → 记到 12-29 账上：
  - 12-28 afterhours 永久 missing；
  - 12-29 afterhours 开盘前就被"提前记账"，若 12-29 15:10 正常跑会被判重复/跳过。
- 外部兜底（小艺 cron `20,50 8-15 * * 1-5` → watchdog dispatch）覆盖 08:20–15:20 CST；15:10 afterhours 一旦被延迟，兜底窗口在 15:20 结束，01:06 的 watchdog 回执 `status=skipped` 未能补跑归属正确的组。
- 结果：runtime-data `data/logs` 仅 5 份回执（12-28 三份 + 12-29 两份）。

## 2. 根因假设

1. **触发延迟**：GitHub Actions `schedule` 在高峰期排队，cron 不保证准点（外部事实，无法在仓内根治）。
2. **日期归属用"运行时日期"而非"目标交易日"**：`today_str()` 取运行时刻的上海日期；跨零点补跑时把上一交易日的组记到新一天。
3. **兜底窗口与 afterhours 时点不匹配**：15:10 触发、15:20 窗口结束，延迟后无补救；凌晨的 watchdog 不认领"上一交易日的 afterhours"。

## 3. 候选方案

### 方案 A（推荐，改动最小、可回滚）：显式 `target_day`

- `ci/run_group.py` / workflow 增加可选参数 `target_day`（默认空=现状行为）。
- 兜底 dispatch 计算 `target_day`：若当前 CST 在 00:00–09:00 → 上一交易日；09:00–24:00 → 当前交易日（用 `core.calendar` 判定，unknown 不猜）。
- 回执 `day` 与 `idempotency.key` 用 `target_day`；`phase` 保留真实时段但新增 `scheduled_phase` 字段（可空）。
- 效果：01:40 补跑的 afterhours 记到 12-28，不再污染 12-29；12-29 15:10 正常跑不会被误判重复。
- 风险：改动日期语义，需 2 个交易日 test mode 演练；需同步 `schedule_coverage_audit` / `schedule_gap_now` 口径。

### 方案 B（不改语义，只加密触发）：加一组 cron + 延长兜底窗口

- `scheduled-run.yml` 给 afterhours 增加 `50 6 * * 1-5`（14:50 CST）提前触发；外部兜底窗口延到 `20,50 8-16 * * 1-5`（16:20 结束）。
- 效果：减少延迟导致的整组缺失，但**跨日归属问题仍在**（凌晨补跑仍会记错日）。
- 风险：cron/外部脚本改动，需 Owner 授权；治标不治本。

### 方案 C（组合，推荐落地路径）：A + B

- 先上 A（归属正确，解决根因），再评估 B（减少延迟）；两者都可独立回滚。
- 兜底 dispatch 每次带上 `target_day`；watchdog 认领"上一交易日未完成的组"。

## 4. 验证与验收指标

- `ci/schedule_coverage_audit.py --logs-dir ... --date 2026-12-28`：missing 为空（或仅剩客观未到期组）。
- `ci/schedule_gap_now.py --date 2026-12-29 --now ...`：不出现"提前记账"的 afterhours。
- 回执：afterhours 的 `day=2026-12-28`、`scheduled_phase=afterhours`、`phase` 可为真实时段。
- 重复执行：`duplicate=false`（watchdog catch-up 与 direct 不重复计数）。
- 连续 2 个交易日 test mode 通过后再切 normal。

## 5. 需要 Owner 决策的点

1. 选 A / B / C？
2. 是否授权修改 `.github/workflows/scheduled-run.yml`（cron 与参数）与外部兜底脚本（`~/bin/xiaoyi_watchdog_dispatch.sh`）？
3. 是否允许改 `ci/run_group.py` 的日期语义（影响所有单元回执 day）？
4. 是否先用 test mode 演练 2 个交易日再切 normal？

## 6. 本轮未做

- 未改 cron / workflow / dispatch / 单元日期语义；未触发任何生产运行。
