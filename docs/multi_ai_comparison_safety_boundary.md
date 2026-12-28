# 多 AI 比较能力的安全边界（U26 历史遗留，阶段3 第11条）

**规则ID**：MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001
**建立日期**：2026-12-28
**上位规则**：`RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001`（AGENTS.md；preflight 标记）
**静态守卫**：`tests/test_multi_ai_comparison_safety.py`

## 一、背景

- 历史遗留：PR #39（U26 蓝图扩展）、#54（多 AI 共享采集与隔离研究协议）、#57（U26 多 AI 逐单元比较）、#29（多 AI 反馈 inbox）为多 AI 候选实现，**均未整支合并**（#39/#54/#57/#29 保留 open draft）。
- 公开性前提：**xiaoyi-astock 主仓与 runtime-data 分支均为公开仓库**——任何写入 runtime-data 的内容都按公开发布处理，不得称为私有存储。

## 二、五道安全门（全部满足才可开放外部 AI 写入）

1. **真实身份认证入口**：`authenticated_ai_id` 只是可信适配层提供的身份声明，**不是远程认证**；须有真实认证入口。
2. **来源授权 + 字段级 schema**：raw_opinion、自由文本、任意嵌套 selection_output / market_context / result_linkage **不得**仅凭字段名黑名单或调用方传入的 id 写入公开 runtime-data；须有来源授权与字段级 schema。
3. **文本 DLP / 拒绝策略 + 大小限制**：自由文本进入公开持久化前须经 DLP 与拒绝策略审查。
4. **U08 隔离**：U08 持仓、私有 SQLite、别名/凭证/私有数据必须拒绝进入公开快照。
5. **隔离测试**：以上全部经隔离测试验证后，才可开放外部写入。

## 三、允许 / 禁止清单

| 允许 | 禁止 |
|---|---|
| 本地隔离研究（不接入生产、不跨 workflow 持久化） | 裸写公开 runtime-data（raw_opinion / 自由文本 / 任意嵌套文本） |
| 经审查的结构化白名单字段公开持久化 | AI 输出转成用户买卖建议、交易指令 |
| U26 现有历史输出入口（结构化摘要） | AI 输出对其他单元投票/覆盖（只提示不下单） |
| 规则文档 + preflight 标记 + 静态守卫 | 为追求跨 workflow 持久化而放宽安全边界 |

## 四、当前状态（as_of 2026-12-28，main `4911afa4`）

| 前置条件 | 状态 |
|---|---|
| 真实身份认证入口 | 未实现 |
| 冻结 shared_pool 只读 ACL/API | 未实现 |
| research runner 网络 deny | 未实现 |
| U26 跨 Runner 自动归档 | 未实现 |
| 规则入口（RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001） | 已存在（AGENTS.md + preflight 标记 + 测试） |
| 多 AI 候选 PR（#39/#54/#57/#29） | open draft，未移植；**不得整支合并** |

**结论**：安全边界未补齐前，**不开放外部 AI 生产接入**；多 AI 比较能力保持"本地隔离研究/不接入生产"状态。规则文档与 preflight 通过只证明规则入口存在，不代表外部 AI 入口已实现或获准启用。

## 五、守卫清单

| 守卫 | 位置 |
|---|---|
| 上位规则文本 | `AGENTS.md`（RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001） |
| preflight 必需标记 | `ci/xiaoyi_full_mode_preflight.py` |
| 静态回归守卫 | `tests/test_multi_ai_comparison_safety.py` |
