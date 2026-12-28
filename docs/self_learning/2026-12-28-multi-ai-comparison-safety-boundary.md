# U26 多 AI 比较安全边界文档化 + 静态守卫（阶段3 第11条）

**日期**：2026-12-28（19:55–20:10 第十七段）
**基线**：main `4911afa4`（PR #264 合并后）

## 一、做法

与第10条同款"边界文档 + 静态守卫"双件套：先核实现状（上位规则、候选 PR、生产单元是否已有裸写路径），再写权威文档 `docs/multi_ai_comparison_safety_boundary.md`（规则ID `MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`）+ 4 条静态守卫。

## 二、调研结论

- 上位规则 RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001 已在 AGENTS.md + preflight 标记 + 测试；
- 当前 main 生产单元无 raw_opinion 持久化路径（守卫测试断言 offenders==[]）；
- u26_learning 保持 "No strategy rules are rewritten automatically"；
- 多 AI 候选 PR #39/#54/#57/#29 保持 open draft 未移植（历史结论：不整支合并，安全前置均未实现）。
- **无代码缺口**——本条为文档化 + 静态固化。

## 三、困难与解决

- 历史结论分散在 PROGRESS 多处（465/730/1130 行）——**解决**：汇总成单一权威文档（五道安全门 + 允许/禁止清单 + 当前状态表），并引用上位规则 ID，避免多文档漂移（与第9条同源原则一致）。

## 四、成功案例

- 720 tests OK；4 条静态守卫：文档条款、上位规则入口（AGENTS+preflight）、生产单元无 raw_opinion 裸写、U26 不自动改写策略。
- 可复用：**历史遗留项的安全边界处理模式**——不移植候选代码、只固化"当前状态 + 前置条件 + 禁止清单 + 守卫"，让"不开放"成为可验证的事实而非口头结论。
