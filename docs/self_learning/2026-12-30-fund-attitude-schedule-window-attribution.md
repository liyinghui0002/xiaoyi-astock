# 自我学习箱｜段 59-J：把"混合窗口"精确化为可判定的调度窗口预期

- 规则 ID：`FUND_ATTITUDE_PROMOTION_SCHEDULE_WINDOW_ATTRIBUTION_001`
- 段：59-J（PROGRESS 第六十八段 / 蓝图 §45.15）
- 时间：2026-12-30 05:12–05:45 +08（as_of 2026-12-29T21:12:00Z）
- 触发：用户「继续推进」（按全部授权断点续传）

## 一、困难

1. **有结论但没有"为什么 / 什么时候"**。段 59-I 已用真实 116 条回执证明 `mixed_window=True`、U19 两标记 0 条，并排除白名单遗漏；但 `evidence_caveats=['marker_absence_degraded_or_skipped']` 只能停在"证据不足"，不能说明 U19 为何缺标记、下一次能推进 59-B 的自然回执何时可能到达。继续空等或再写一遍"等待自然 schedule 触发"都无法推进。
2. **扁平化回执丢失文件级上下文**。`unit_health_dashboard.load_receipts` 只保留单元条目，`group` / `started_at` / `workflow_run_id` 全部丢失，导致 59-I 的逐 run 归因无法回答"这个单元本来该由哪个调度组产出"。
3. **不能把 run 的 `head_sha` 偷换成代码版本断言**。GitHub Actions run 的 head_sha 是已核实事实，但用它直接判定"合入前/合入后代码"需要提交谱系与合入时刻的额外证据；只读工具若擅自这么判定，就会把事实与推断混在一起。
4. **回执已到却仍写"等待自然 schedule 触发"**。推荐文案里 `if not caveats` 分支会输出"按 E-54 / SCHEDULE_EVENT_NOT_OBSERVED 治理：等待自然 schedule 触发"，与 59-I 已确认"自然回执已到、不归因调度通道"直接矛盾，属文案层的证据口径漂移。

## 二、解决思路与办法

1. **引入两个缺失维度：单元→调度组、已核实合入边界**。从唯一权威 `ci/schedule_registry.py::GROUPS` 派生（U19 只属 `intraday`；U13 属 `afterhours`/`close`/`daily`/`intraday`），边界由调用方用 `--post-merge-since` 从**已核实**的合入事实提供（段 57 main `58050c00` = 11:11:44Z）；缺省或不可解析一律 `boundary_unspecified` / `unparsable`，不臆造。
2. **读原始回执文件而非扁平列表**。`_load_receipt_files` 沿用 `load_receipts` 的 `started_at` 窗口口径（无时区按 UTC+8），保留文件级上下文；`--run-manifest` 只透传已核实的 `event` / `head_sha` / `created_at` 用于展示，恒 `asserts_code_version=False`，版本判断由调用方在报告/文档层用提交谱系举证。
3. **bounded 判定 + 单一形态语义源**。抽出 `_receipt_shape` 让 59-I 与 59-J 共用同一形态判定（旧行为逐字不变），新增 `WINDOW_VERDICTS` 与"最缺证据单元决定总体判定"优先级，使"U13 已见标记但 U19 合入后无任何所属组回执"这类混合情形给出确定的总体结论而非泛泛的"证据不足"。
4. **文案层同步纠偏**：`recommendations` 增窗口预期分支，并把"有回执却写等待自然 schedule 触发"改为固定 E-54 三不纪律（不 dispatch / 不 rerun / 不 cancel，且明写自然回执已到时不得以调度通道缺失作解释）。旧测试断言的 "E-54" 与"三不"仍保留，行为契约不破。
5. **不改门槛**：`consistency_check` 第 5 参数可选，只增 `schedule_window_summary` 注解；`decision_ready` 判定、`chain_status`、caveats、上界一律不动，避免归因层悄悄变成门禁。

## 三、实证（公共侧举证）

- 远端回读：main `41e18f77`（21:08:58Z）、`runtime-data` 仍 `00f1b6ec`（16:42:54Z，无新增回执）、26 份 `ci_*.json` / 116 条单元回执不变；开放 PR 14 个，资金态度线无在途 PR。
- 真实 run 事实（只读核实）：U19 4 条回执全部早于合入边界 —— `52490623668`（schedule 09:24:21Z、head `f72708b446`、08:49:27Z 代码，唯一完整 003 形态）、`52428537197` / `52440094702`（`workflow_dispatch` 01:52/03:20Z 早退）、`52268190878`（12-28）；15:43/15:57/16:42Z 三次 schedule 属 `afterhours`/`watchdog` 组，不含 U19；U13 在 `afterhours` 出现 `fund_flow_priority_targets`。
- 工具实测（零网络、只读）：`verdict=post_merge_unit_group_receipt_absent`、U13 `post_merge_markers_observed`（16/3/1/1）、U19 `post_merge_unit_group_receipt_absent`（4/0/0）、`next_expected_groups={'u19_double_check': ['intraday']}`、`requires_trading_day=True`；`chain_status=consistent_blocked`、`decision_ready=False`、`may_submit_59b=False`、caveats 非空、上界 0 保持。
- 验证：全量 **1184 tests OK**（1160 + 24）；preflight pass、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML 168 paths。

## 四、可复用规则

1. 只读归因层要能回答"是什么 / 为什么 / 下一次何时可能"，只给状态名不算闭环；缺失维度优先从既有单一权威源派生，不新增同构观测器。
2. 扁平化数据丢失上下文时，回到原始载体读文件级字段，但必须与现有窗口口径一致，并用测试锁定等价性。
3. 已核实事实（run head_sha / event / created_at）只做展示与人工举证材料；工具若缺少谱系证据，必须显式 `asserts_code_version=False`，不能把事实透传升级为推断断言。
4. 边界值由调用方从已核实事实提供，缺省即"未指定"；**宁可 bounded 地说不知道，也不猜一个时间窗**。
5. 证据链的"归因层"与"门禁层"分开：新增注解不改变 `decision_ready`，旧调用契约用可选参数逐字保持；同时检查推荐文案是否与最新证据口径矛盾。
6. 自然 schedule 回执已到后，不得再用 `SCHEDULE_EVENT_NOT_OBSERVED` 作解释；E-54 三不仍是纪律（不用人工触发掩盖事实），但不是阻塞理由。
