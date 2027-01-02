# 自我学习｜PIT回放研究分支的选择性测试迁移（2027-01-02）

## 背景与对账

PR #38（Draft/Open，旧研究分支）包含PIT回放引擎、U26 OutcomeLabel、U28/策略单元隔离适配、七股票回放脚本及多份历史研究材料。当前main已经有 `research/pit_backtest/{engine,outcome_labels,outcome_ledger,xiaoyi_adapter}.py`、U26 outcome消费基础和相应核心测试；PR #38的引擎/适配器/账本代码与当前main不同，不能整支覆盖。

## 本轮选择性迁移

从PR #38只提取三个仍未出现在main、且直接针对现有main API的合成回归测试：

- `tests/test_u28_pit_adapter.py`：U01/U02/U03/U05/U06/U28通过PIT adapter在隔离test store消费事实。
- `tests/test_u26_pit_outcomes.py`：U26只消费已成熟OutcomeLabel，未来标签不可提前见、账本幂等和篡改拒绝。
- `tests/test_seven_stock_pit_outcomes.py`：代理结果标签的入场时间、成熟时间、缺bar与不可用窗口边界。

不迁移旧的 `core/*`、`units/*`、`research/pit_backtest/*` 覆盖版本；不迁移历史QTrade回放脚本、外部数据下载、专用workflow、旧runtime样本或旧PROGRESS/ERRORS整段覆盖。

## 验收边界

本PR只增加合成测试，运行环境为GitHub Actions隔离runner；不调用外部数据源、不触发生产调度、不写runtime-data、不注册单元、不改评分/阈值/交易逻辑。测试通过只证明当前main API的隔离回归，不证明七股样本外效果、真实历史PIT数据或生产运行。

## 证据状态

- 源分支：PR #38 HEAD `52fb8cfe135a8949e25241e0c6f25e1f050b6aa5`。
- 迁移基线：main `af5a66e7380e4d67f7df36d4f0203fae3738808b`。
- 迁移后测试：待新PR精确HEAD CI。
- PR #38继续保留开放，供后续对其余唯一研究脚本/文档逐项审查；本次不将它标记为整体已吸收。


## 2027-01-02 精确HEAD CI纠偏

PR #574首轮HEAD e75861f20196a81a6f10b109f81bf859bb59140e的CI失败，证明PR #38中两个测试文件依赖当前main不存在的旧接口：U28测试要求当前main未实现的run_cross_unit_pit_study及旧replay_receipt字段；U26测试要求当前main不存在的私有_outcomes_path等旧路径。这两份测试不迁移，避免以测试倒逼恢复旧实现。只保留forward_outcomes纯函数边界测试，并按当前契约修正：结果区间从首个结果交易日09:30开始；缺少入场bar测试将entry_day设为信号后的下一交易日，再从series中移除该bar。此修正仅调整测试fixture，不修改生产实现。
