# 2026-12-29｜§42.5 升格证据链一致性收口：困难与解决办法（段 59-D）

规则 ID：`FUND_ATTITUDE_PROMOTION_EVIDENCE_001`；对应 `PROGRESS.md` 第六十一段、蓝图 §45.9、核查报告第六节续六。

## 背景

用户「继续」触发断点续传。本轮按 Owner 授权合并 #320（段 59-C 影响上界工具）后，首要检查点仍是三个上线标记字段的**自然 schedule 回执**：`runtime-data` 停在 `638283b`（09:48:20Z），`xiaoyi-scheduled-run` 自 09:48:06Z 起 2 小时 25 分无任何 schedule 事件。59-B 升格与段 61 概念板块的先决条件都不满足。

## 困难 1：自然回执连续多轮缺失，容易误判为代码故障或绕过治理

- **表现**：连续四轮「继续」的首要检查点结论相同（三标记回执 0 条、schedule 事件连续缺失），容易诱导出"用 dispatch/rerun/cancel 造一个回执"或"判定前述代码有问题"的错误动作。
- **办法**：按用户明确要求「遇问题查私有仓问题箱与成功案例」回读私仓 `ERROR_BOX.md`、`SUCCESS_CASES.md`、`FAILURE_INDEX.md`，以及主仓 `ERRORS.md` 的 **E-54 原文**与 `docs/self_learning/2026-12-29-schedule-gap-now.md`。E-54 记载 12-23 全日计划时点大面积丢失、watchdog 兜底同样被丢弃、根因 `probable` GitHub 平台 schedule 投递丢失且 `ROOT_CAUSE_UNKNOWN`，治理已把 watchdog 加密为 `7,27,47 * * * 1-5`，并明写"外部触发器方案需用户另行授权配置"。成功案例中也有"无 Run 不记 failed 或 skipped"的口径。
- **结论**：属已登记的**调度通道风险而非代码故障**；不 dispatch/rerun/cancel，不擅自配置外部触发器，改用不依赖自然回执的确定性工作继续推进，并把 E-54 治理建议写进工具输出。

## 困难 2：只读观测工具已连续四段，再堆"第三个观测器"价值递减

- **表现**：段 55/57/59-A/59-C 都是新增只读观测器。若本轮再造一个同构工具，属于原地打转，且会增加接口表、paths、双白名单守卫等同步面。
- **办法**：改为对**已上线工具做端到端一致性演练**，让发现决定方向，而非先定工具再找理由。用合成回执（SIMULATION_ONLY，仅 `/tmp`）构造两种形态跑 59-A → 59-C，看链条是否真的互相对得上。
- **收益**：确实查出了真实缺口（见困难 3），方向由证据产生，不是硬造。

## 困难 3：59-C 的 `impact.status` 与 59-A 门槛未联动（真实契约缺口）

- **表现**：合成"**历史回执但数字好看**"形态（三个上线标记缺失，但快照可用、五态 partial、`sector_alignment_annotated=8`）下，59-A 判 `blocked_pre_merge_receipts`，59-C 却仍 `impact_estimable` 且上界 8 条；`readiness_cross_check` 只是注解字段，不参与 59-C 状态判定。单独看影响报告，建议文案会输出"观测到 8 条非 unknown 呼应标注：这是升格后可能受影响的复核条目上界"，**容易被误读为 8 条复核可拿新加减分**，而该上界来自合入前历史回执，根本不能证明上线后运行效果。另发现 59-A 允许 float 标注而 59-C 只收整数的降级差异，会造出反向矛盾（59-A eligible、59-C `no_alignment_annotation`）。
- **办法**：新增**只读收口层** `ci/fund_attitude_promotion_evidence.py`（不是第三个观测器）：
  1. 复用 `build_readiness_report` / `build_impact_report` 为唯一语义源，内嵌两份完整报告，Owner 一次调用即可判定；
  2. 输出 bounded `chain_status` 与 `inconsistencies` 矛盾码集（`source_mismatch`、`cross_check_mismatch`、`impact_estimable_but_review_blocked`、`review_eligible_but_impact_blocked`），把脱节态变成机器可见；
  3. `decision_ready` 仅在「无矛盾 + `eligible_for_owner_review` + `impact_estimable` + 上界 > 0」时为真并列出四项条件；决策卡恒 `owner_decision_required=True` / `promotion_approved=False` / `score_delta_table_defined=False` / `non_gate=True`；
  4. **不修改已上线 59-A/59-C 的输出契约**，避免破坏已有 1013 tests、接口表与蓝图登记；一致性判定独立成层，职责清晰。
- **验证**：真实历史回执 `consistent_blocked`/上界 0/`decision_ready=False`；演练 A `consistent_ready`/上界 8/ready True；演练 B `inconsistent`/码 `impact_estimable_but_review_blocked`/上界 8/ready **False**——矛盾被收口层拦截。

## 困难 4：测试辅助函数关键字重复

- **表现**：`_post_merge_cov(**kwargs)` 内部写 `_cov(..., annotated=8, **kwargs)`，调用 `_post_merge_cov(annotated=2.5)` 时抛 `TypeError: got multiple values for keyword argument 'annotated'`。
- **办法**：改为先构造默认 `params` 字典、`params.update(kwargs)` 再 `_cov(**params)`，默认值与覆盖值分离。16 tests 全过。

## 困难 5：决策记录表插入新行时的顺序与空行（上轮同类坑的延续）

- **表现**：新决策项初次插入到了第 9 项之前（倒序），且表格内混入一个空行会截断 Markdown 表格；上轮曾出现"残留重复文本"。
- **办法**：不靠目测，用脚本按 `## 五、Owner` 到 `**授权与规则对齐**` 区间枚举所有 `|` 行，校验列数（均为 5）与编号顺序（1…10）、检查行间空行；发现 10 在 9 前与表格内空行后立即重排并删除空行，再复核一次。

## 层级纪律与边界

沙箱测试 / 静态只读回执观测 / 内存合成演练（SIMULATION_ONLY，只写临时目录）/ 精确 HEAD CI / 自然 schedule / 生产验收互不冒充；本工具**不产生**自然回执。未改任何单元代码、评分公式/阈值/推荐逻辑、五态资金态度与 U19 加减分、板块呼应是否加减分（仍只标注）、`fund_flow_daily` 事实语义、U13 轮转、U19 回放 PIT 门禁与血缘、已上线 59-A/59-C 输出契约、调度组与 UNIT_DEPENDENCIES、cron/Secret/Runner 权限、通知、交易、U08 私有数据或 runtime-data；未新增 coverage 键、未引入备用板块源、未 dispatch/rerun/cancel、未合并 #305、未部署。凭据未写入任何仓库文件、日志或提交。
