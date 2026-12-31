# U14补齐上证指数日线基准事实（2027-01-01）

## 运行事实与根因

runtime-data分支当前HEAD为`8e3b9ddb54940695aa8e3f4463091c66cd259f12`（snapshot Run `52993070238`）。回读U26私有案例账本（Blob `dc2eb1cf6caa0ec2808802c8fcf3bb66c0d47ea0`）后，最新143条案例中：
- 78个不同标的；
- 121条案例的3日结果原因是`missing_u14_history_fact`；
- 13条为`pick_date_not_in_fact_window`；
- 9条为`insufficient_future_trading_days`；
- 143/143条均带`index_benchmark_missing`。

进一步检查U14源码：`INDEX_SYMBOLS`已有上证指数`sh000001`，但`_collect_history()`只对市场股票Universe、配置优先标的和轮转批次调用`sources.sina_kline`，指数采集仅写`indexes`快照，不写U26所需的`market_kline_daily_sh000001`历史K线事实。因此U26长期缺少可计算的上证基准引用。

## 处理

- 在U14增加`history_benchmark_symbols`配置，默认只补`sh000001`，并限制为现有`INDEX_SYMBOLS`白名单。
- 基准K线复用现有`sources.sina_kline`与相同的120日历史事实写入路径，生成`market_kline_daily_sh000001`。
- 股票Universe的轮转、优先级、覆盖率和失败状态仍按原口径计算；基准请求单独计数，不混入股票覆盖率。
- 基准拉取失败独立记录，不把股票历史采集状态降级；不阻塞U14其他事实输出。
- 保持`source_timestamp=missing`与`knowledge_mode=public_history_reconstruction`，不伪造源端时间，不把历史重建标记为PIT。
- 增加基准成功写入与基准失败隔离测试。

## 安全边界

该改动只补公共历史基准事实，不改U13资金定义、U26策略判定、评分/阈值、运行组、调度、Secret、Runner、交易或通知。历史数据仍然只能作为事后复盘依据，不得宣称是系统在当时已知的实时事实。

## 验证状态

- 当前分支：`feat/u14-benchmark-kline-fact-20270101`。
- 当前为代码候选，待精确HEAD CI；未合并、未生产运行。
- 合并后应在下一次真实U14运行中核验`market_kline_daily_sh000001`的fact_id/version/data_date和保留K线；随后回读U26，确认`index_benchmark_missing`按事实可用性消退，而不是被默认清零。
