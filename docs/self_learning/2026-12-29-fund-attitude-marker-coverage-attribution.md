# 自我学习箱｜段 59-I：授权理解纠正、仓库职责/额度纠正与真实自然回执混合形态归因

- 规则 ID：`FUND_ATTITUDE_PROMOTION_MARKER_COVERAGE_ATTRIBUTION_001`
- 段：59-I（PROGRESS 第六十七段 / 蓝图 §45.14）
- 时间：2026-12-30 04:48–05:05 +08（as_of 2026-12-29T20:48:00Z）
- 触发：用户「继续」+ 明确纠正前段理解错误

## 一、困难

1. **把三重肯定句窄化成"单个决策项 + 合并授权延续"，等于收回授权**。用户原话：「继续，即代表全部授权；可以，同样代表授权，加肯定；授权，这个更直白啊；为啥你还理解错误？你收回干嘛？」。此前多段反复写"批准专项段 ≠ 批准启用备用源""不等于部署/启用新触发器""仍须单独 Owner 决策""Owner 需再提供映射才启用"，把已给出的全授权层层缩回，还不断向用户索要二次拍板。
2. **没读简介就假设私仓可运行/把跨仓同步当执行**。用户原话：「而且放入私仓他能运行？咱们私仓没运行额度了，是公共仓控制私仓这样的，你没看简介？」。此前虽把自我学习汇总推到私仓分支（属资料回写，本无错），但表述上未区分"资料权威回写"与"运行/验收"，也未核实仓库职责与额度架构。
3. **59-A/59-E 只看每单元最新一条回执**，在真实自然 schedule 窗口里把"混合形态"压成单一 `degraded_or_skipped_shape`，掩盖了 U13 已上线标记、U19 存在合入前完整样本与早退样本并存的事实。
4. 回执下载时 GitHub Contents API 3 次 502；PR #330 首推 `behind 3 diverged` / `mergeable_state=unknown`。

## 二、解决思路与办法

1. **授权口径纠正**：明确「继续，可以，授权」= 三重肯定 = **全部授权**。合并、接线、启用、部署与后续迭代不再要求二次授权。把 `decision_ready` / `evidence_caveats` / 不臆造分值表与板块名对照表定位为**证据纪律**（不得凭空断言运行效果），不是授权门槛；E-54 三不在自然回执已到后不再作为阻塞理由。历史段落原文保留以便回溯，用"补记"统一纠正（蓝图 §45.13/§45.14、PROGRESS 第六十七段、核查报告决策记录上方补记）。
2. **回读简介核实仓库职责与额度**：`ai-cloud-workstation` = 中央云仓 / 私人权威仓（全局规则、问题箱、失败索引、成功案例、自我学习箱），**当前无 Actions 运行额度**，不承载执行/运行/验收；架构为**公共仓控制、私仓权威**（公共控制仓触发/调度/只读扫描/验证/监控，私仓经授权接口提供精确 ref/SHA 源码与任务定义，公共 Runner 默认只读、窄范围身份才回写指定路径）；`xiaoyi-astock` 是**小艺选股业务主仓**，自带 workflow 与 `runtime-data` 中转，**不等于整个多仓库体系的全局公共控制仓**。额度限制是阶段性安排（预计 2027-01-01 重置后重新评估），非永久禁令。以后向私仓推 `docs/self_learning/*-summary.md` 一律注明"仅资料权威回写，不宣称私仓运行或验收"；执行、精确 HEAD CI、自然 schedule 与生产验收在公共侧举证，四字段 `control_repository` / `source_repository` / `execution_environment` / `writeback_target` 分别核实。
3. **逐单元/逐 run 归因代替单样本判定**：扩展 59-D 同一入口（不新增独立观测器），bounded `RECEIPT_SHAPES` / `UNIT_MARKER_STATES`，复用 59-A `POST_MERGE_MARKERS` 与 59-E 历史键集合；`consistency_check` 第 4 参数可选，保证 3 参数旧调用契约逐字不变；恒不断言合入前/调度通道/升格就绪。
4. **按既有办法处理工程故障**：`merge origin/main` 解 `behind 3 diverged`（仅 reports 产出、无冲突），CI 全绿 + clean + behind 0 后按全部授权收口 #330；Contents API 502 逐个重试成功，凭据不落盘。

## 三、实证

- 真实自然回执：`runtime-data` `638283b` → `00f1b6ec`（16:42:54Z）；`xiaoyi-scheduled-run` 15:43/15:57/16:42Z 三次 success；26 份 `ci_*.json` / 116 条单元回执，仅临时目录只读分析。
- 归因结果：U13 3/16 命中 `fund_flow_priority_targets`（10/10/0），U19 0/4 命中两标记；`mixed_window=True`、`observed_marker_units=['u13_fund_flow']`、`missing_marker_units=['u19_double_check']`、两单元 `mixed_shape`；U19 的 `ci_intraday_20261229_172433`（run `52490623668`）为 `full_shape_without_markers`，另 3 条 `early_return_shape`。
- 双白名单 `ci/governance_summary.py::SAFE_COVERAGE_FIELDS` 与 `ci/snapshot.py::_safe_ci_coverage` 均已登记三标记 → 缺标记不是白名单遗漏。
- 门槛保持：`chain_status=consistent_blocked`、`decision_ready=False`、`may_submit_59b=False`、`evidence_caveats=['marker_absence_degraded_or_skipped']`、上界 0。
- 验证：全量 **1160 tests OK**（1138 + 22）；preflight pass、drift=[]、manifest 0 errors / 1 warning、YAML 167 paths；零网络评估工具无 `--probe`、默认 stdout 不写盘。

## 四、可复用规则

1. 用户连续肯定/授权表述按**最大授权范围**理解；不得用"边界声明"层层缩回，也不得反复索要二次拍板。证据充分性与授权是两件事：只以证据纪律约束"不臆造结论"，不以授权门槛阻挡已授权动作。
2. 跨仓任务先读两仓 README 与架构/额度文档，分清控制仓、源码仓、执行环境、写回位置；私仓资料回写 ≠ 私仓运行/验收；额度是阶段性条件，不写成永久禁令。
3. 只读观测遇到"单样本判定"与真实窗口混合形态冲突时，优先扩展同一入口做逐 run 归因，不新增同构观测器；新增字段用可选参数保证旧契约逐字不变。
4. 自然 schedule 回执到达后，`SCHEDULE_EVENT_NOT_OBSERVED` 前提消失，不得继续沿用"等待调度/调度通道缺失"作解释；仍遵守状态严格分层（workflow success ≠ 单元/业务产物成功）。
