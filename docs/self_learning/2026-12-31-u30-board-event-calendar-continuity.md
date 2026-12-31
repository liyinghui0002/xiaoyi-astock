# 自我学习档案｜U30板块事件交易日连续性与缺失值语义（2026-12-31）

- **规则 ID**：`U30_BOARD_EVENT_SESSION_CONTINUITY_001`
- **权威规则位置**：`docs/unit_blueprints/U30-cross-board-discovery.md` §43
- **实际调用入口**：`units/u30_cross_board.py::build_board_event_timeline`；由其调用私有 helper `_board_observation_session_interval`
- **工作性质**：U30独立研究分支增量；不改U01–U29，不注册、不调度、不生产运行。

## 一、发现的问题

1. U30板块事件时间线按板块、日期去重后，比较最近两条已观察日涨跌幅，计算差值。
2. 原代码即使两次观察之间隔了多个交易日，也会输出 `daily_return_accelerating` / `daily_return_decelerating`。蓝图此前虽说明“不推断相邻交易日”，但机器状态字段仍可能被下游误读为相邻交易日加速度。
3. 原状态判断把 `delta is None` 一律标成 `observed_single_snapshot`；当实际存在两条观察、但其中一条缺少日涨跌幅时，会把“指标缺失”误报成“只有一次观察”。

## 二、治理规则与代码修复

- 复用主仓已有 `core.calendar.is_trading_day()`，不新建、不复制交易日历。
- 只有两次观察日期均为已知交易日，且区间（含端点）恰好包含2个交易日时，才允许输出 `daily_return_accelerating`、`daily_return_decelerating` 或 `daily_return_unchanged`。
- 区间包含超过2个交易日时，状态为 `observed_return_delta_nonconsecutive_sessions`；保留原始两点差值，但不将其称为加速度。
- 日历未知时为 `observed_return_delta_calendar_unknown`；任一观察日为休市日时为 `observed_date_not_trading_day`。
- 两条观察存在但日涨跌幅缺失时为 `observed_change_unavailable`；只有实际一条观察才是 `observed_single_snapshot`。
- 输出 `observation_interval_trading_sessions`、`observation_sessions_consecutive`、`delta_interpretation_status`，让消费者能区分连续、非连续、日历未知、休市日和指标缺失。
- 该规则直接接入现有 `build_board_event_timeline`，不改变板块采集、成员查询、资金来源、策略角色、评分、推荐或调度。

## 三、回归覆盖

新增/强化回归覆盖：
- 连续交易日的日涨幅加速/减速仍可识别；
- 跨越多个交易日的观察差值不再标记加速度；
- 交易日历返回UNKNOWN时不推断加速度；
- 法定休市日观察不被接受为交易日；
- 两条观察但日涨跌幅缺失，不再误标为单次观察。

## 四、非工作日推进原则

这类逻辑、日期契约和负向测试不依赖当日行情，可以在非工作日使用仓库版本化交易日历和固定历史夹具推进。CI通过只证明代码/测试，不证明真实板块快照连续、U13行业资金恢复、U14指数基准可用或U30自然运行。

## 五、精确HEAD与真实数据边界

- 本档案写入前的代码精确HEAD：`cc63e8c6f041aafa2f50a32f0270b61f7041afe7`。
- 该HEAD基于main `dbd5009f542c18f91772da559fc7dd2ab13aced2`，compare 37 ahead / 0 behind；仅U30源码、U30测试、U30专属蓝图三文件有差异。
- 该HEAD U30专项93 tests / OK、全仓库2908 tests / OK；unit-tests Run `52921326849`、receipt-lineage Run `52921326901`、freshness Run `52921326833`均SUCCESS。档案文件加入后必须对新HEAD重跑CI，不沿用本条父HEAD绿色结果。
- runtime-data最新自然afterhours watchdog Run `52920875953`：U13行业联动仍不可用；U13活跃前10的3/5/10/20日窗口全部`insufficient_data`；U14日K manifest仍partial且缺上证基准事实；runtime-data无U30公开输出。
- 因此本修复不改变U30的`pit_eligible=false`，不代表生产验收、资金—价格互验或推荐输出成立。
