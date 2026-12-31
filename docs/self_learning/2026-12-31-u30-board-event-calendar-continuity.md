# U30板块事件交易日连续性与缺失值语义（2026-12-31）

- **规则ID**：`U30_BOARD_EVENT_SESSION_CONTINUITY_001`
- **实际调用入口**：`units/u30_cross_board.py::build_board_event_timeline`，复用`core.calendar.is_trading_day`。
- **范围**：U30研究原型；不注册、不调度、不生产运行，不改变U01–U29。

## 发现的问题

- 原时间线按板块/日期取最近两条观察，直接比较涨跌幅差值；即使两次观察之间隔了多个交易日，也会输出`daily_return_accelerating/decelerating`。
- degraded/unknown/missing质量的观察可能参与事件计算。
- 两条观察存在但其中一条日涨跌幅缺失时，原状态将`delta is None`一律标成`observed_single_snapshot`，丢失了“有两条观察但指标不可用”的区别。

## 修复

- 只消费`quality_status=ok`快照。
- 两端都必须是已知交易日，且闭区间交易日数量恰为2，才允许标记加速/减速/不变。
- 跨缺失交易日保留两点原始差值，但状态为`observed_return_delta_nonconsecutive_sessions`。
- 日历未知为`observed_return_delta_calendar_unknown`；观察日期非交易日为`observed_date_not_trading_day`。
- 两条观察但日涨跌幅缺失为`observed_change_unavailable`；只有真实一条合格观察才是`observed_single_snapshot`。
- 输出交易日间隔、是否连续和delta解释状态，防止下游误读。

## 回归

覆盖同日去重、连续交易日加速/减速、跨缺失交易日、日历UNKNOWN、休市日、质量降级/未知、缺少质量状态和指标缺失。

## 验收边界

CI只证明合成fixture下的代码行为。该改动不证明真实板块快照连续、U13行业资金恢复、U14指数基准可用或U30自然运行；不触发U13/U14，不改采集/成员查询/资金/评分/推荐/通知/调度。

补充：涨跌幅输入通过既有`_number`规范化，非法/NaN/Inf不参与delta计算，输出`observed_change_unavailable`而不崩溃；专项回归覆盖字符串非法值和NaN。

## PR #510合入回执（2026-12-31）

- 最终HEAD `3af633bec66b7b83f3628ef2edabbad56be6d8c7`，19 ahead / 0 behind；merge `02d292d9f8db1c5e9fdc5fe7fb61cc2e9412dbfb`。
- U28 Run `52955337717` / Job `163954815740`：2971 tests / OK；Core/receipt Run `52955337738` / Job `163954816021`：2971 tests / OK；fingerprint Run `52955337744` / Job `163954815849`：6 tests / OK；manifest 29 units / 0 errors / 2 warnings。
- U30仍是未注册/未调度研究原型；CI不代表自然运行、生产板块快照连续或U13/U14事实恢复。
