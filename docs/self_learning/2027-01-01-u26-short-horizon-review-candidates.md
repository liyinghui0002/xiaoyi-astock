# U26短周期学习候选与60日兼容边界（2027-01-01）

## 发现

U26的历史结果账本已经分别计算3/5/10/20/60/120/240交易日窗口，但既有学习候选生成器只接受`case_status=matured`，并只读取`MATURITY_HORIZON=60`的结果。这样会让已经完整的3/5/10/20日结果无法形成独立的短周期复盘候选，短线学习被60日成熟门槛拖延。

## 处理

- 保留`core/horizons.py`的`MATURITY_HORIZON=60`和既有`case_status`语义，避免旧消费者行为改变。
- 新增独立的3/5/10/20日候选构建函数，只读取对应期限的`status=complete`与`label=success/fail`。
- 按期限独立推导推荐后失败（false positive）和明确漏选后成功（false negative）；不重写旧的60日`judgement_error`。
- 新候选仍是人工复核候选，`approval_status=not_approved`、`strategy_change_applied=false`，不改策略、权重、阈值、调度或交易。
- 为避免修改共享`core/pool.py`白名单，将新候选并入既有`learning_candidates`发布字段，并使用已允许的`horizons`字段标明期限；保留原60日候选形态。
- 增加回归测试：3日结果已完整、60日仍pending时，仍能生成3日复核候选；并验证候选通过现有公共池净化契约。

## 证据与状态

- 代码分支：`feat/u26-short-horizon-learning-candidates-20270101`。
- PR：#523（Draft/Open，基于main；未合并）。
- 精确HEAD：`55cc8637ba823eaf270516cbd29fcd03afc7cf38`。
- 首次CI发现一项由新增候选导致的旧测试预期不再成立（原断言只期望1条60日候选，新增3/5/10/20日候选后实际为5条）。已将断言改为分别验证1条旧60日候选和4条独立短周期候选，并将新回归测试移入unittest实际发现的测试类。
- 后续精确HEAD全套运行Run `53033296646`：2,973 tests；U26测试组未出现失败；全局仍有3个与本次代码无关的基线fixture失败（`test_calendar_clock.py` 1项、`test_multi_ai_xiaoyi1_emit.py` 2项）。PR #520对这三项有确定性fixture修复且其unit-tests为SUCCESS；本PR仍基于main，等待#520合入后再做当前main全量复验。
- PR #523的全量CI未通过，因此本能力当前状态是“已实现于候选分支、U26测试未见失败、全局CI受既有fixture阻塞”，不是已合并或生产运行。

## 风险与后续

- 历史回补数据仍为`public_history_reconstruction`，不是严格PIT证据；候选不得被解释为真实盘中当时可得结论。
- 短周期完整只表示该期限有可计算结果，不代表策略正确或可自动升级。
- 继续检查样本外表现、反例、市场阶段、基准完整性和数据质量；60日旧成熟语义继续保留。
- PR #520合入后，将#523重新基于最新main运行全量CI；通过后仍需Review/Owner决策，未经授权不合并。
