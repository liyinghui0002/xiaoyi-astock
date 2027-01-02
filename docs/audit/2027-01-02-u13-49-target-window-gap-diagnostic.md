# U13 49 目标逐股窗口缺口诊断（2027-01-02，只读）

**规则 ID**：`U13_WINDOW_GAP_DIAGNOSTIC_001`
**性质**：只读观测报告；不写 runtime-data、不改调度/预算/评分/阈值/注册。
**触发**：Owner「复核现状不要重复造轮子 继续」；承接 `docs/audit/2027-01-02-u13-u14-comprehensive-status-and-next-steps.md` §四 P0 第 3 项「49 个 U13 目标逐股窗口缺口诊断」。

## 一、基线与方法

| 项 | 值 |
|---|---|
| 代码基线 | main `efc94f53`（代码/运行对账基线 `3822550a`） |
| runtime-data | `5280270d`（runtime snapshot 53247590574，2027-01-02T04:22Z） |
| 事实快照 | `fund_flow_daily/2026-12-31/latest.json.gz`，`collected_at=2026-12-31 23:44:36`，payload 10322 条、87 个 symbol |
| 交易日历 | `core.calendar.expected_completed_trading_days(as_of, lookback_calendar_days=90)` → 61 个已完成交易日（末 5 日 12-25、12-28、12-29、12-30、12-31） |
| 聚合器（复用，不重造） | `units.u13_fund_flow_windows.aggregate_fund_flow_windows(rows, as_of, expected_trading_days=...)` |
| 目标集复现 | `market_all` 按 `amount` 降序 top25 + `u13_fund_flow` 自有 active（`state.sqlite` events，box∈watch/candidate/recommend/track，上限 25）去重 → **49**，与回执 `symbols=49` 一致 |
| 对账基线 | 12-31 23:44 watchdog 回执 Run `52993070238`：`fund_flow_history_selected_symbols=49`、`covered=48`、`uncovered=1`、`calendar_expected_trading_days=61` |

## 二、49 目标逐股分布（以 20 日窗口分组；四周期同构）

| 组 | 数量 | 供应商 | 20 日窗口状态 | 缺失交易日 |
|---|---|---|---|---|
| complete（四周期全完整） | **28** | eastmoney | complete | 无 |
| unit_unverified | **6** | sina | unit_unverified | 无（天数齐） |
| missing_1d | **11** | 8 eastmoney + 3 sina | insufficient_data | `2026-12-31` |
| missing_2d | **3** | 2 eastmoney + 1 sina | insufficient_data | `2026-12-30`、`2026-12-31` |
| zero_history | **1** | 无（None） | insufficient_data | 20 日全缺（12-31 新晋目标，未轮到，非源拒绝） |

合计 49。**3/5/10/20 四个周期均为 complete 28 / insufficient_data 15 / unit_unverified 6**，与回执「每周期完整窗口 28/49」一致。

**名单（可复核）**
- unit_unverified（6，均 `sina_stock_moneyflow_history`）：`sz300750`、`sz300502`、`sz300454`、`sz300674`、`sz002474`、`sz300579`
- missing_1d（11，缺 12-31）：`sh601899`、`sh688795`、`sh688256`、`sh603259`、`sh688012`、`sh603893`、`sh603906`、`sh603026`、`sh688489`、`sh688353`、`sh603268`
- missing_2d（3，缺 12-30、12-31）：`sh688041`、`sh601398`、`sz002017`
- zero_history（1）：`sh603993`（洛阳钼业，12-31 新晋 top25，详见三.3）

## 三、缺口成因（逐类）

1. **missing_1d / missing_2d（14 只）＝轮转预算，不是数据源失败**
   - U13 `flow_fetch_limit=5`（每轮最多 5 个历史目标）、`flow_cursor` 轮转；12-31 当日轮到的目标有限，其余目标最新记录停在 12-30 / 12-29。
   - 证据：这些目标 `eligible_trading_days=120`（历史覆盖正常）、`rejected` 无时间戳/契约类拒绝，仅 `invalid_turnover_amounts=120`（见第 4 点）。
   - 处置：**不扩大采集预算**，等下一交易日自然轮转补齐后复核；如需调整顺序属 Owner 决策。
2. **unit_unverified（6 只）＝Sina 历史净额单位未验证**
   - `provider_by_symbol` 为 `sina_stock_moneyflow_history`；窗口天数齐全但 `amount_unit != CNY`（`provider_native_unverified`），聚合器按设计判 `unit_unverified` 而不产出净额。
   - 处置：需供应商字段定义/授权证据，不得自行把 Sina 净额当 CNY。
3. **zero_history（1 只，`sh603993` 洛阳钼业）＝新晋目标尚未被轮转覆盖，已排除源拒绝**
   - 12-31 涨停 10.03%、成交额 53.09 亿进入 `market_all` top25，同时 16:30 首入 U13 watch（events id 1480/1489，box=watch）——即 **12-31 当日新晋目标集**。
   - 事实侧证据：`fund_flow_daily` quality `symbols_failed_this_run=0`、`failed_symbols={}`（最近轮 5/5 成功，无源失败记录）；`next_symbol_cursor=5`。
   - 归因：afterhours 每轮 `flow_fetch_limit=5` 按 `sorted(selected)` 轮转，该目标 12-31 才入集且字母序靠后，尚未轮到，故 payload 0 条、`provider=None`。与 14 只缺日同属轮转预算形态，非数据源拒绝。
   - 处置：不改预算，下一交易日按 `next_symbol_cursor=5` 继续自然轮转补齐后复核（具体哪一轮取决于目标集排序稳定性，不做日期预测）。
4. **成交额分母（全 49）仍 UNKNOWN**
   - 38/49 目标 `rejected.invalid_turnover_amounts=120`，11/49 无 turnover 记录；`net_pct_of_turnover` 全部为空。与既有结论一致（`VERIFIED_TURNOVER_UNIT_EVIDENCE_IDS` 为空）。
5. **时间证据**（既有回执口径）：`full timestamp=0`、`date-only=6600`、`unclassified=3722`；本诊断未新增时间证据判断。

## 四、与「公开 Top10 活动样本」的差异

此前公开的 Top10 活动样本拆分为「4 完整 / 3 新浪单位未验证 / 2 仅 19-20 日 / 1 无历史」，与全体 49 分布（28/6/14/1）**不可互相外推**；本报告补齐了全 49 的逐股状态分布，Top10 拆分继续作为样本描述保留。

## 五、边界声明

- 只读：未写 `runtime-data`、未写共享池、未改 `units/*`、`core/*`、`registry.py`、`ci/run_group.py`、cron、Secret、Runner、评分/阈值/推荐逻辑。
- 未 dispatch / rerun / cancel 任何 workflow；未做真实 API 调用。
- 结论分层：本报告是**静态只读观测**，不等于生产恢复、不等于 59-B 升格依据、不等于成交额分母已可信。
- 复用既有聚合器与交易日历，不新增第二套窗口语义源。
