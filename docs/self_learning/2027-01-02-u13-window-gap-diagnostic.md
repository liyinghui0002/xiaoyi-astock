# 自我学习档案｜U13 49 目标逐股窗口缺口诊断（2027-01-02）

**规则 ID**：`U13_WINDOW_GAP_DIAGNOSTIC_001`
**对应报告**：`docs/audit/2027-01-02-u13-49-target-window-gap-diagnostic.md`

## 一、遇到的困难 × 解决思路 × 解决办法

| # | 困难 | 解决思路 | 解决办法 | 防复发 |
|---|---|---|---|---|
| D1 | 公开输出只有 Top10 活动样本，49 目标的逐股状态分布未公开；回执只有聚合数（28/49），无法归因到具体股票 | 先看能不能从已有事实与状态库直接复现目标集，而不是另写采集 | 用 `market_all` 按 `amount` 降序 top25 + `u13_fund_flow/state.sqlite` 的 active（box∈watch/candidate/recommend/track，上限 25）去重复现 49，与回执 `symbols=49` 对齐 | 目标集复现要写进报告「方法」列，可被下一个人复核；不要用 Top10 外推全体 |
| D2 | 是否要新写一套窗口聚合逻辑（担心重复造轮子） | 先搜已有实现 | 复用 `units.u13_fund_flow_windows.aggregate_fund_flow_windows` 与 `core.calendar.expected_completed_trading_days`，零新增语义源 | 新增诊断前先 grep `aggregate_fund_flow_windows` / `expected_completed_trading_days`；不复制状态枚举 |
| D3 | 49 目标里 15 个 `insufficient_data`，要区分是「数据源失败」还是「轮转没轮到」 | 看 rejected 分类与 eligible_trading_days | 14 只 `eligible_trading_days=120` 且 rejected 无时间戳/契约拒绝、只缺 12-30/12-31 → 判为轮转预算 `flow_fetch_limit=5`；1 只 `eligible_trading_days=0` → 零历史 | 缺日归因必须同时看 `eligible_trading_days`、`rejected`、`missing_trading_days` 三项，不能只看 status |
| D4 | 6 只天数齐全却 `unit_unverified`，容易被误读为「数据缺失」 | 看 provider 与 amount_unit | `provider_by_symbol` 全是 `sina_stock_moneyflow_history`，`amount_unit != CNY` → 单位未验证，不是缺天 | 报告中把「单位未验证」与「缺交易日」分开列，避免把单位问题写成覆盖问题 |
| D5 | 零历史 1 只（sh603993）容易直接归因「源失败」 | 先查状态库与质量字段，只描述可观察事实 | 已核实：12-31 新晋 top25（涨停+放量）+16:30 首入 watch，`symbols_failed_this_run=0`、`failed_symbols={}`，判为轮转未轮到；报告写清归因链 | 零历史归因必须查 `events` 入集时间 + `failed_symbols`/`symbols_failed_this_run`，不能只看 payload 0 条就写「源拒绝」 |
| D6 | 38/49 的 `invalid_turnover_amounts=120` 与窗口 complete 并存，容易被误读为窗口失败 | 对照既有分母结论 | 窗口净额可 complete 而 `net_pct_of_turnover` 为空；与 `VERIFIED_TURNOVER_UNIT_EVIDENCE_IDS` 为空一致 | 不要把「净额窗口完整」写成「成交额分母可用」 |
| D7 | 改动范围容易越界（想顺手改预算/评分） | 明确本轮是只读观测 | 只新增审计报告与学习档案 + PROGRESS 段；不改 units/core/registry/cron/预算 | 只读报告段只写文档；任何预算/调度/评分变更另走 Owner 决策 |

## 二、本轮未做的事（边界）

- 未写 runtime-data、未写共享池、未改任何代码/调度/预算/评分/注册。
- 未 dispatch / rerun / cancel workflow；未做真实 API 调用。
- 未对 59-B 升格做任何判断（`decision_ready=False` 维持）。
