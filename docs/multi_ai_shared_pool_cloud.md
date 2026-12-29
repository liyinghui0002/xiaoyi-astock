# 多 AI 共享池 · 云仓落地契约（阶段5 第1项）

**规则ID**：MULTI_AI_SHARED_POOL_CLOUD_001
**建立日期**：2026-12-28
**上位规则**：`MULTI_AI_POOL_CONTRACT_001`（`docs/multi_ai_pool_contract.md`）、`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`（`docs/multi_ai_comparison_safety_boundary.md`）
**导出工具**：`ci/multi_ai_pool_export.py`；**测试**：`tests/test_multi_ai_pool_export.py`

## 一、为什么需要云仓落地

- 本地共享池 `data/multi_ai_pool/recommendations.jsonl` 在 `data/` 下（`.gitignore` 排除），`ci/snapshot.py` 只同步 `data/units` 与 `data/shared_pool`，**不跨 workflow 持久化**，其它 AI 无法读到。
- 云仓 `ai-cloud-workstation` 是多 AI 共同可读的长期资料仓：把推荐记录落到 `shared_pool/`，多模型结果对比才有真实数据源。
- 本契约只规定**共享池文件位置、字段与边界**；不改变主系统任何单元行为、评分、阈值或通知。

## 二、云仓共享池位置与格式

| 路径（ai-cloud-workstation） | 内容 |
|---|---|
| `shared_pool/README.md` | 共享池契约（成员、字段、边界、写入方式） |
| `shared_pool/recommendations.jsonl` | 结构化推荐（一行一条，append-only，幂等键 ai_id+unit_id+data_date+symbol+box） |
| `shared_pool/<ai_id>_<data_date>.md` | 该 AI 当日推荐可读版（含理由、风险、边界声明） |

JSONL 字段（与 `core/multi_ai_pool.py` 一致，另加 `reason`）：

`ai_id` / `unit_id` / `data_date` / `symbol` / `name` / `box` / `score` / `model` / `rule_version` / `created_at` / `reason`

- `ai_id`：`^[a-z0-9][a-z0-9_-]{1,31}$`；首批成员 `xiaoyi1`（小艺1，小艺Work）。
- `unit_id`：`^u\d{2}_[a-z0-9_]+$`，**`u08_position_t` 一律拒绝**。
- `symbol`：`^(sh|sz|bj)\d{6}$`；`box` ∈ recommend/candidate/watch/pending。
- `reason`：≤200 字，单行；描述公开事实依据，不得写买卖指令/收益承诺。

## 三、硬边界

1. **不构成买卖建议**：全部记录只作多模型对比与自我升级参考。
2. **不写 U08 私有数据**、不写持仓/成本/凭证/token/secret 等字段（导出工具白名单已过滤）。
3. **不投票、不覆盖**主系统单元输出或评分/阈值；不写 U27 outbox、不推通知。
4. **不联网、不自动写云仓**：`ci/multi_ai_pool_export.py` 只读导出文本，云仓写入由人工/授权流程完成。
5. 云仓是**私有仓**，但仍按"最小必要字段"落盘；不放原始聊天文本、不放自由观点长文。

## 四、写入流程

1. 本地（或经 `core.multi_ai_pool.append_recommendation`）产生记录：`data/multi_ai_pool/recommendations.jsonl`。
2. 只读导出：`python3 ci/multi_ai_pool_export.py --ai-id xiaoyi1 --format jsonl`（或 `--format md`）。
3. 人工审核后追加到云仓 `shared_pool/recommendations.jsonl`，并写当日可读版 `shared_pool/xiaoyi1_<date>.md`。
4. 对比：`ci/multi_ai_compare_audit.py` 读本地池与主系统公开输出做一致性对比（只读）。

## 五、当前成员与状态（as_of 2026-12-29）

| ai_id | 名称 | 模型 | 状态 |
|---|---|---|---|
| `xiaoyi1` | 小艺1（小艺Work） | 小艺 Work（Auto-Model） | 已加入：首批 2026-12-28 推荐已写入云仓 `shared_pool/` |
| `xiaoyi_duck` | 小艺鸭子（小艺Work） | 小艺 Work（Auto-Model） | 已加入（2026-12-29，Owner 指定）：云仓成员表已登记（`becdef8d`），首批 2026-12-28 推荐 77 条已写入云仓（`bae3f609`，`xiaoyi_duck_2026-12-28.md`） |

- 真实身份认证入口仍未实现（沿用 `MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001` 五道安全门）；本批为 Owner 授权下的人工写入，不声称已开放自动化外部写入。
