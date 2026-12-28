# 多 AI 共享池契约（安全边界内的最小实现）

**规则ID**：MULTI_AI_POOL_CONTRACT_001
**建立日期**：2026-12-28（阶段4 第5项）
**代码**：`core/multi_ai_pool.py`
**测试**：`tests/test_multi_ai_pool.py`

## 一、定位

- 存储：`data/multi_ai_pool/recommendations.jsonl`（append-only，幂等去重：ai_id+unit_id+data_date+symbol+box）。
- 目的：让多个 AI（各自模型）按同一框架跑单元推演，把结果写回同一池子，供**多模型结果对比与自我升级参考**。
- 历史渊源：PR #54（多 AI 共享采集协议）、#29（多 AI 反馈 inbox）、#57（U26 多 AI 逐单元比较）均为 open draft 未合入（raw_opinion/自由文本/身份认证不满足安全边界）。本实现是**安全边界内的最小版**：无自由文本、无嵌套、无 raw_opinion、不声称远程认证。

## 二、各 AI 可读什么（只读）

| 接口 | 内容 | 字段白名单 |
|---|---|---|
| `read_public_digest()` | 共享池资讯类单元最新公开摘要（U10 公告 / U12 风险画像 / U13 资金 / U15 全球新闻） | symbol / name / box / score / reason_code / source_ids |
| `read_u29_observations()` | U29 风险观察公开摘要（只读观察，不等同风险认定） | symbol / name / box / score / source_ids / risks |

- 只读自 `shared_pool/outputs/<unit>/events.jsonl`（既有公开通道），不读任何单元私有 sqlite。
- 不返回 `private_position`、凭证、嵌套对象、自由文本。

## 三、各 AI 可写什么（只追加）

`append_recommendation(ai_id, unit_id, symbol, box, name=, score=, model=, rule_version=, data_date=, extra=)`

- 字段：ai_id / unit_id / data_date / symbol / name / box / score / model / rule_version / created_at / extra（扁平标量）。
- 校验：ai_id `^[a-z0-9][a-z0-9_-]{1,31}$`；unit_id `^u\d{2}_[a-z0-9_]+$`；symbol `^(sh|sz|bj)\d{6}$`；box ∈ recommend/candidate/watch/pending。
- 拒绝：`u08_position_t`（U08 排除）、嵌套 dict/list、含 position/shares/cost/token/secret/password/credential/api_key/account/balance/holding 的键或值、超长字符串。
- 幂等：同 (ai_id, unit_id, data_date, symbol, box) 只记一条。

## 四、不做什么（硬边界）

1. **不推微信**：不 import notifications、不写 U27 outbox、不调用 process_notifications（测试断言源码级）。
2. **不产生买卖建议**、不下单、不投票、不覆盖主系统单元输出或评分/阈值。
3. **不写** `shared_pool/facts`、不写任何单元私有库、不改生产状态。
4. **不自动改策略**：对比结果只作自我升级参考（人工/后续评审）。

## 五、对比与自我升级（下一步）

- 对比维度：同 (symbol, data_date) 下 各 AI × unit_id 的 box 差异、与主系统单元输出的一致性（交集/仅AI/仅小艺）。
- 对比只读输出，不自动裁决谁优谁劣；如需调整策略，走独立评审。

## 六、当前状态

- 池模块 + 契约 + 测试已实现（本轮）；**尚未接入任何外部 AI 写入入口**（无真实 AI 调用、无外部认证入口）。
- 启用外部 AI 写入仍需：真实认证入口 + 复测 + Owner 批准（见 `docs/multi_ai_comparison_safety_boundary.md` 五道安全门）。
