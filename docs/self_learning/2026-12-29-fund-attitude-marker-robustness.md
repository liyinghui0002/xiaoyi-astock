# 2026-12-29｜§42.5 上线标记法假阴性收口：困难与解决办法（段 59-E）

规则 ID：`FUND_ATTITUDE_PROMOTION_MARKER_ROBUSTNESS_001`；对应 `PROGRESS.md` 第六十二段、蓝图 §45.10、核查报告第六节续七。

## 背景

用户「继续」触发断点续传。按 Owner 授权合并 #321（段 59-D 证据链收口层）后，首要检查点仍是三个上线标记字段的**自然 schedule 回执**：`runtime-data` 停在 `638283b`（09:48:20Z），`xiaoyi-scheduled-run` 自 09:48:06Z 起 2 小时 34 分无任何 schedule 事件、三标记回执 0 条。延续 E-54 / `SCHEDULE_EVENT_NOT_OBSERVED` 已登记的调度通道风险判定，非代码故障，不 dispatch/rerun/cancel。

## 困难 1：连续五段只读工具后，如何避免原地打转

- **表现**：段 55/57/59-A/59-C/59-D 都在新增观测/收口能力，新造同构工具只会扩大接口表、paths、守卫与文档同步面，价值递减。
- **办法**：本轮先做**全链路治理一致性核查**而非先想工具：deployment 第十四节 5 个资金态度只读工具是否全登记、blueprint §45.1–§45.9 续节是否连续且未占 #305 预留 §46、workflow 155 paths 是否覆盖 5 个 ci 脚本与对应测试、`governance_summary.py` / `snapshot.py` 双白名单 10 个资金态度标量键是否完全一致。四项**均无漂移**，说明缺口不在登记层，而在**已上线工具的判定假设**。
- **收益**：把搜索空间从"再造一个工具"收敛到"核查现有假设"，直接引出困难 2 的真实缺口。

## 困难 2：上线标记法的假阴性路径（真实契约缺口）

- **表现**：59-A 用 `fund_flow_priority_targets` / `sector_flow_failure_category` / `minute_live_requests` 三个仅合入后才出现的 coverage 标量键判定"上线后自然 schedule 回执"，`post_merge_receipts=False` 时**无条件**返回 `blocked_pre_merge_receipts`，建议文案断言"属合入前的历史回执"。但阅读单元代码发现：U19 在"池中无初筛结果可复核"时早退返回 `status="skipped"`、`coverage={"targets": 0}`（`units/u19_double_check.py` 约 100–102 行），U13 也有降级路径——**上线后真实回执同样可能不含任何标记键**。
- **实证**（合成回执 SIMULATION_ONLY，仅 `/tmp`）：skipped 形态下 59-A `blocked_pre_merge_receipts`、三标记全缺、建议"属合入前的历史回执"；59-D `consistent_blocked` / `inconsistencies=[]`，建议仍写"等待自然 schedule 触发"。即**回执已到达却被误归因为调度通道缺失**，会误导 Owner 继续等待、或误判前述合入无效。
- **办法**：在 59-D **收口层**增补 `marker_absence_analysis`（不是第四个独立观测器）：复用 `unit_health_dashboard.load_receipts` 唯一回执源与 59-A 报告内 `checks.markers` 的标记判定结果，按回执自身 `status` 与 coverage 键集合做纯内容归因；不依赖外部时钟 / GitHub API、不新增 coverage 键、不重实现状态机。bounded 四类：`markers_present`（标记齐全）、`pre_merge_shape`（含 003 时代键且缺 005/诊断/PIT 标记，可安全断言合入前）、`degraded_or_skipped_shape`（早退/降级/极简 coverage，**不得断言合入前**）、`ambiguous`（证据不足）；`asserts_pre_merge` 仅 `pre_merge_shape` 为真。
- **验证**：形态矩阵四种形态归因全部符合预期——真实 003 回执 `pre_merge_shape`/caveats []；skipped `degraded_or_skipped_shape`/caveat；上线后完整 `markers_present`/`consistent_ready`/上界 8；歧义 `ambiguous`/caveat/ready False。

## 困难 3：修复不能破坏已上线 59-A/59-C 输出契约

- **表现**：上一段刚定调"不改已上线工具输出契约，避免回归与文档漂移"；直接改 59-A 让其返回新状态，会牵动 59-C 的 `readiness_cross_check`、59-D 的矛盾码集与既有 1029 tests。
- **办法**：只在 59-D 收口层做**向后兼容的增量字段**：新增 `marker_absence` 块、`consistency.evidence_caveats` 与 `marker_absence_classification`，既有字段语义一律不变；`decision_ready` 增加"evidence_caveats 为空"条件（bounded `EVIDENCE_CAVEATS` 两码）。用直调 `consistency_check` 的守卫验证：即使 59-A eligible、59-C impact_estimable、上界 8 全部成立，人为注入 caveat 仍令 `decision_ready=False`。
- **收益**：1044 tests OK（1029 + 15），59-A/59-C 报告与直接调用结果完全相等，接口表与蓝图登记无需改写、只补述。

## 困难 4：E-54 建议文案在"回执已到"时自相矛盾

- **表现**：收口层原恒输出"按 E-54 治理：等待自然 schedule 触发"，与 degraded 形态下"回执已到达、只是单元早退"冲突；这属于层级冒充（把静态归因误当作调度缺口）。
- **办法**：把该条按 `caveats` 分叉——非空时改为"本轮已有回执形态提示，不适用『等待自然 schedule 触发』的推断，仍按 E-54 不 dispatch/rerun/cancel"；同时在 degraded 建议中明写"59-A 在此属上线标记法**假阴性**，不能据此断言为合入前历史回执，也不能继续归因于调度通道缺失，须人工核对 run_id 与自然 schedule 产物"。**治理禁令本身一字未松**。

## 困难 5：两处测试断言口径

- **表现**：① `assertNotIn("等待自然 schedule 触发")` 被新文案"不适用「等待自然 schedule 触发」的推断"命中；② `assertIs(evidence.load_receipts, load_receipts)` 失败——`ci.unit_health_dashboard` 与 `unit_health_dashboard` 因 sys.path 同时含 repo root 与 `ci/` 被导入两次，函数对象不同一。
- **办法**：① 断言改为精确匹配原 E-54 文案前缀 `"治理：等待自然 schedule 触发"` 并正向断言新说明存在；② 改为断言 `__module__.endswith("unit_health_dashboard")`、函数名相等、且两次加载结果相同（语义同源），不依赖对象同一性。15 tests 全过。

## 结论与下轮检查点

段 59-A（门槛）→ 59-C（影响上界）→ 59-D（一致性收口）→ 59-E（形态归因）→ 59-B（决策与实施）成链。首要检查点仍是**上线后自然 schedule 回执**：运行一次 `ci/fund_attitude_promotion_evidence.py` 拿完整证据包（现含 `marker_absence`）；仅 `consistency.decision_ready=True` 且 `evidence_caveats` 为空才把 59-B 提交 Owner 决策。若出现 `degraded_or_skipped_shape`，须先核对 run_id 与自然 schedule 产物，**不得**误归因于调度通道或据此断言合入前历史回执。段 60/61/62 不重编号，#305 转正前不占用 §46。
