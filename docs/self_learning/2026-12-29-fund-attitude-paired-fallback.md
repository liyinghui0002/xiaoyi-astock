# 自我学习箱｜段 59-H：有序成对降级链接线（2026-12-29）

规则 ID：`FUND_ATTITUDE_SECTOR_PAIRED_FALLBACK_001`｜第六十六段｜蓝图 §45.13

## 一、本段困难

1. 用户「继续，可以，授权」同时包含断点续传、批准上一轮单独决策项、延续合并授权三层含义；需精确区分**批准启用备用源专项段**与**批准默认切换生产源 / 部署 / 启用新触发器**。
2. 59-G 已把 U19 两处依赖绑成成对门禁，但 `backup_provider_enabled` 恒 False、生产代码未接通备用源；此前连续多段为只读评估，自我学习箱已记"再造同构工具属原地打转"。
3. 真实 THS 端点未验证（akshare 可选依赖、缺来源时间戳、`pit_eligible=False`、`quality=partial`），不能因"未验证"就暂停实施，也不能宣称已验收。
4. 不臆造板块名对照表：本仓无可验证的两侧真实板块名证据；但又必须让两处依赖在同一 taxonomy 相遇。
5. 动 U19 生产代码风险高：回放 PIT 门禁、coverage 键集合、双白名单、59-A/59-C/59-D/59-G 输出契约都不允许回归。
6. 59-G 静态守卫对 `not sector_pairing["blocked"]` 计数为 2，新增降级门禁会破坏它。

## 二、解决思路与办法

| # | 困难 | 解决思路 | 具体办法 |
|---|---|---|---|
| 1 | "可以，授权"的多层含义 | 授权边界显式化 | 文档写明"批准专项段 ≠ 默认切换生产源 ≠ 部署 ≠ 新触发器"；先按既有合并授权收口 #327，再从新 main 起分支 |
| 2 | 连续只读评估原地打转 | 按 `WRITE_NOW` **现在写入生产接线** | 真实改 `units/u19_double_check.py`、`core/sector_flow_taxonomy.py`，不新增独立只读观测器，只扩展 59-G 同一入口 `fallback_demo` |
| 3 | 端点未验证 | `LIVE_VERIFY_LATER` + `FALLBACK_ORDERED` + `NO_GLOBAL_BLOCK` | 东财仍优先，THS 仅在东财快照不可用时启用；单源失败只局部降级、不阻断复核主流程；真实产出留待自然 schedule 回执验收（E-54 三不），不宣称已验收 |
| 4 | 不臆造映射又要同 taxonomy | 显式映射 + **精确同名交集**两类可审计证据 | `exact_name_overlap` 只给文本归一后字面相等（`semantic_equivalence_claimed=False`）；`build_paired_net_map` 只经显式映射条目或精确同名交集投键，未映射只报告不猜；`validate_mapping` 与 `resolve_paired_sector_context` 门禁决定 `mapping_verified` |
| 5 | U19 回归风险 | 触发条件严格 + 行为测试实证 | 触发须 `replay is None` + 东财快照不可用 + fallback provider=ths + **Owner 提供非空显式映射** + 配对未阻断；映射缺省时生产路径逐字不变、不发 THS 请求；26 tests 含 U19 真实 `analyze()` 行为用例与 coverage/双白名单静态守卫 |
| 6 | 静态守卫计数回归 | 按真实结构更新而非放松 | `test_u19_guards_both_coupled_dependencies_with_one_gate` 由 2 改 3 并注释"第 3 处为 59-H 降级前置门禁"，守卫强度不变 |

## 三、可复用办法（沉淀）

- **`WRITE_NOW + LIVE_VERIFY_LATER + FALLBACK_ORDERED + NO_GLOBAL_BLOCK`**（私仓 `FAILURE_INDEX.md`）是"批准启用但端点未验收"场景的标准解：写入接线不依赖盘中验证，真实验收交给自然回执；主源优先、备用源有序、单源失败局部降级。
- **"精确同名交集"可作为不臆造映射的过渡证据**：只承认文本归一后字面相等的板块名，且明确 `semantic_equivalence_claimed=False`、保留 vendor / flow_definition / PIT / quality 标注，不把字面相等说成口径等价。
- **降级链必须做行为测试而非只做静态守卫**：mock 东财快照为空 + 显式映射 → 断言 THS 调用一次、`sector_flow_resonant`；无映射 → 不发 THS 请求、保留 `empty_net_map`；东财成功 → 不触发降级。这才能证明"真接线"而非"代码在、证据不在"。
- **不改 coverage 键也能改生产数据语义**：把降级结果并入既有 `sector_net_map` / `sector_flow_available` / `sector_flow_failure_category`（bounded 既有类别），避免双白名单与 59-A/59-C/59-D 契约漂移。
- **层级不冒充**：沙箱测试 / 静态映射验证 / 内存演练（SIMULATION_ONLY）/ 精确 HEAD CI / 自然 schedule / 生产验收；本段不产生自然回执、不宣称真实端点已验收。

## 四、验证与断点续传

- 全量 **1121 tests OK**（1095 + 26，`tests/test_sector_flow_paired_fallback.py`）；preflight pass、依赖审计 31 units / drift=[]、manifest 0 errors / 1 warning、YAML **166 paths**（精确登记 1 个新测试文件）。
- 工具实测（零网络）：演练无证据 `fallback_blocked_unverified_mapping`/`sector_flow_unknown`、显式映射 `fallback_applied`/`sector_flow_resonant`、精确同名交集同效；`paired_fallback_wired=True`、`fallback_status_set` bounded、决策卡恒不批准升格。
- 主线演进：先按 Owner 授权合并 #327（段 59-G），main `9226eee3` → `72c608ce`；本段从新 main 起分支并建 Draft PR。
- 首要检查点仍未满足：runtime-data `638283b`（09:48:20Z）、三上线标记回执 0 条、`xiaoyi-scheduled-run` 自 09:48:06Z 起约 3 小时 10 分无 schedule 事件，按 E-54 处理，未 dispatch/rerun/cancel、未部署。
