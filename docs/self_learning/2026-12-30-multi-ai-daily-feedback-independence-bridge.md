# 段 77 自我学习：每日反馈包桥接对比独立性分层（2026-12-30）

- **规则**：`MULTI_AI_DAILY_FEEDBACK_INDEPENDENCE_BRIDGE_001`（第七十七段，蓝图 §45.24）
- **上位规则**：`MULTI_AI_DAILY_FEEDBACK_001`（段 69）、`MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001`（段 72）、`MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001`（段 76）、`MULTI_AI_SHARED_POOL_CLOUD_001`、`MULTI_AI_POOL_CONTRACT_001`、`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`、`RULE_TO_CALLSITE_CLOSURE_001`、V2 防重复开发、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`
- **边界**：只读、非门禁、零 IO/零网络/无时钟的桥接判定；不写共享池、不回写云仓、不触发调度、不发通知、不改 schema。

## 一、为什么做这一段（缺口不是「规则没写」，而是「规律没接进运营入口」）

段 76 已把独立性分层、揭盲时序、后续表现窗口状态落进 `ci/multi_ai_compare_audit.py` 的唯一对比入口。但断点续传复核发现：**Owner 审核回写云仓共享池时看的是每日反馈包**（`ci/multi_ai_daily_feedback.py`），它的「三、共享池现状」「四、证据分层与运行事实」只有一句文字口径「历史记录为主系统公开输出抽取的基准/导入来源；不宣称独立推演」，既没有机器可判读的 `LAYERING_STATES` / `REVEAL_STATES` / `OUTCOME_STATES`，也没有段 76 的 `by_independence` 分组计数。于是「对比审计里已有分层证据」和「审核材料里看不到分层证据」之间有一道缺口，计数仍可能被读成多 AI 独立共识。

按 `RULE_TO_CALLSITE_CLOSURE_001`，正确解法是**把规律接进真实调用入口**，而不是再写一份说明文档或新建平行反馈包。按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 V2 防重复开发，先对账已有能力：段 69 反馈生成器、段 72 `seat_bridge_section`、段 76 `comparison_layering_attribution`、云仓契约第 13 节四态、154 条 `main_system_output_extraction` 历史快照全部存在，因此只扩展同一 `ci/multi_ai_daily_feedback.py`。

## 二、设计要点与解决思路

| 问题 | 解决思路 | 落地 |
|---|---|---|
| 分层结果如何进反馈包而不产生第二套解析 | 桥接函数只消费**调用方显式提供**的段 76 `independence_layering` 结果 dict | `independence_bridge_section(annotation)` 纯内容判定，零 IO/零网络/无时钟，不重复解析共享池或对比报告 |
| 如何防止手工标注被抬高成「已核验独立推演」 | 12 项证据纪律标志必须恒 False、`non_gate` 恒 True，任何抬升/缺失/非法形状 fail closed | `_validate_independence_annotation` 返回 None → `annotation_shape_invalid`，只记状态、不纳入任何白名单字段 |
| 段 76 `state` 与桥接自身 `state` 同名 | 采用显式字段映射，避免语义串台 | `INDEPENDENCE_BRIDGE_FIELDS` 7 项，段 76 `state` → 反馈包 `layering_state` |
| 旧反馈包调用方如何不受影响 | 新增**可选关键字参数**，缺省不新增键 | `build_feedback(..., independence_annotation=None)`；缺省 digest 源、五节 `##` 结构、`boundary`、`seat_bridge` 逐字不变 |
| Markdown 如何加标注而不破坏章节契约 | 只在「四、证据分层与运行事实」追加 bullets | 不新增 `##`/`###` 章节；测试守卫五节标题逐字不变 |
| 状态语义来源如何不漂移 | 复用段 76 常量与 `core.multi_ai_pool.AI_ID_RE` | `compare.LAYERING_STATES` / `REVEAL_STATES` / `OUTCOME_STATES` / `PROVENANCE_CLASSES` / `INDEPENDENCE_CLASSES` / `OUTCOME_HORIZONS` |

**证据纪律**：恒 `writes_recommendations=False`、`auto_write_to_cloud=False`、`produces_receipts=False`、`triggers_schedule=False`、`asserts_performance=False`、`counts_are_consensus_evidence=False`、`independence_verified=False`、`outcome_verified=False`、`non_gate=True`。`annotation_included` 只表示标注已透传，不代表独立推演、揭盲完成或收益已核验；**分层结果只做只读透传**，154 条同源记录不得混算为独立共识。

## 三、遇到的困难与实际解决办法

1. **8 项接线守卫先红**：按既有「先红后绿」纪律，先只写核心实现与新测试，让接线静态守卫全部失败，再逐项补 `AGENTS.md`、启动自检、preflight 两个必需标记列表、CI 精确 paths、`docs/deployment.md` 第十四节接口唯一权威表、`docs/blueprint.md` §45.24、`PROGRESS.md` 第七十七段、双仓自我学习箱，最后全绿。**收益**：证明新增规律确实接到了所有调用/验证入口，而不是只在代码里自洽。
2. **fixture 空报告导致分层状态不可达**：`comparison_layering_attribution` 的 `by_independence` 只按**报告中实际出现的 ai_id** 分组，标注 dict 里写了 `xiaoyi_duck`/`xiaoyi1` 但 `_report()` 传空 `ai_rows` 时 `ai_counts` 为空，`classes` 为空 → 恒 `unverified_or_copied_only`，`mixed_independence_classes`、分组计数、未标注单列三个测试失败。**解决**：测试 helper `_two_rows()` 构造两条真实形态的 `ai_rows`，`_annotation` / `_valid` 增加 `rows` 参数；不放宽任何断言，不改生产代码语义。
3. **段 76 空标注 dict ≠ 未提供标注**：原断言写 `manifest_not_supplied`，实测为 `unverified_or_copied_only`——`manifest_not_supplied` 只在 `layering_manifest=None` 时出现，传 `{"ai_independence": {}}` 时 `classes` 为空落入 `unverified_or_copied_only`。**解决**：按唯一入口实际语义更正断言，并保留 `undeclared_ai_ids=["xiaoyi1"]` 的验证（未标注 ai_id 单列、不折叠）。
4. **preflight 标记数误算**：初写 109 → 111，实际两个必需标记列表各加 2 个标记，总数 +4 → **113**；用 `python ci/xiaoyi_full_mode_preflight.py` 实际输出 `113/113` 更正 `AGENTS.md` 与报告，不靠心算。
5. **Markdown 破坏「旧契约逐字不变」断言**：`markdown` 是 `report` 的一个键，传入标注后必然增加只读标注行，直接比较「除 `independence_bridge` 外全等」失败。**解决**：把断言收紧为「除 `independence_bridge` 与 `markdown` 外逐字不变」，并单独用五节标题守卫证明 Markdown 章节结构没变——既不隐藏真实变化，也不放宽结构约束。
6. **字段名冲突**：桥接自身有 `state`，段 76 结果也有 `state`，若直接透传会把「独立性分层状态」写成「桥接状态」。**解决**：白名单映射成 `layering_state`，并在 Markdown 中分别打印。

## 四、防复发规则

1. 新增「证据分层」类规律时，先问**Owner 真正审核/消费的是哪个入口**，把规律接进那个入口，而不是只留在生成它的脚本里。
2. 复用已有分段结果一律走**形状校验 + 白名单字段映射**，禁止把上游 dict 整包并入下游报告（防未知键、防语义串台、防证据纪律被抬升）。
3. 可选参数扩展必须配「缺省旧契约逐字不变」测试；若报告含派生字段（markdown/digest），要明确哪些派生字段允许变化并用独立守卫钉住结构。
4. 构造上游 fixture 时先确认其**数据依赖**（本例 `ai_counts` 来自报告中的 ai 行），不要用空 fixture 期望非空分组状态。
5. preflight / CI paths / 接口表 / 蓝图 / 进度等数字一律以工具实际输出为准，逐项回读后再写入档案。

## 五、验证与状态分层

- 新守卫 65 tests；接线 8 项先红后绿；preflight 21/21 文件、113/113 标记；CI paths 178。
- 真实 154 条共享池快照只读实测：段 76 得 `counts.agreements=0` / `ai_only=138` / `xiaoyi_only=0`；显式标注两席位 `COPIED_REFERENCE` + `main_system_output_extraction` 得 `unverified_or_copied_only`；桥接得 `annotation_included` / `by_independence_counts.COPIED_REFERENCE.ai_only=138` / `counts_are_consensus_evidence=False`；不传标注时旧契约与 digest 逐字不变。
- 状态分层：分层结果产出 / 只读透传进反馈包 / 精确 HEAD CI / 合并 main / 合并后复验 / Owner 授权回写 / 每日自动执行生效 / 生产验收互不冒充。本次是本地只读事实透传与 SIMULATION_ONLY 显式标注 fixture，不代表云仓实际产物、真实独立推演或每日自动执行已生效。
