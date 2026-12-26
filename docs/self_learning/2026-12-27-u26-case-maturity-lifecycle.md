# U26案例生命周期与成熟度｜2026-12-27

## 功能边界

- 从U01/U02/U03/U04/U06/U07/U28的公开pool历史中收集案例；明确不读取U08私有持仓。
- 以symbol+source unit+pick_date建立案例键，聚合来源box和run_id；同一案例只在快照变化时追加revision。
- U14公开日K回补3/5/10/20/60交易日结果；收益、保守日内峰谷回撤、相对指数/板块表现、成交量变化分开记录。amount/turnover字段缺失时显式UNKNOWN/ unavailable，不推算。
- 60日成熟必须以交易所日历逐日确认所有预期交易日；日历缺失、缺失交易日K、重复日K、非法OHLC均降insufficient/unavailable，不以自然日代替交易日。
- 日线OHLC无法确定日内先后，drawdown采用每日high先于low的保守峰谷回撤估算；不是tick级真实路径。
- 结果标记knowledge_mode=public_history_reconstruction及PIT=false；这是事后公开历史行情回补，不是可用于当时决策的无前视回测。

## 持久化与隐私

- U26私有append-only案例账本存完整evidence_snapshot和revision；共享pool只发布经allowlist净化的case_summaries/learning_candidates。
- test/replay模式使用cases.test.jsonl和POOL_TEST，不读写生产案例账本。
- public fact_ref只放行fact_id/fact_version/kind/data_date/collected_at/source_timestamp；private_position/account/token/secret/raw ticks等不出池。
- U08在任何模式下不得发布到shared_pool；U26 SOURCE_UNITS不包含U08。

## 学习候选规则

- 只对60日complete且label为success/fail的成熟案例生成候选。
- 默认至少5个同组样本、至少2次重复false_positive/false_negative；不足门槛只计数不生成建议。
- 候选状态validation_status=candidate_only_pending_independent_review、approval_status=not_approved、strategy_change_applied=false；不自动改策略、权重、阈值、调度或交易。
- max_cases只控制本轮处理批次；matured/pending/insufficient/unavailable库级总数独立于批次大小。

## 验收边界

- 当前实现以当前main clean reapply；新增U26测试路径进入test-pre-layout，精确HEAD CI待运行。
- U26 cycle=afterhours；本PR不修改cron/schedule。生产自然afterhours执行与cases.jsonl真实持久化仍待运行证据。
- 不改Secret、Runner权限、真实通知、策略阈值、U08私有数据或交易行为。


## Mainline integration check

- This clean PR is based on the post-U15/U13 mainline; the test-pre-layout path list now explicitly includes tests/test_u26_learning.py so future U26 test-only changes continue to trigger the full suite.
