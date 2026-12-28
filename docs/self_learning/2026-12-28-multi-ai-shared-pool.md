# 多 AI 共享池（安全边界内最小实现，阶段4 第5项）

**日期**：2026-12-28（22:25–22:55 第二十四段）
**基线**：main `5734549d`

## 一、需求

用户：让所有 AI 接入小艺选股大框架，只读共享池资讯 + U29 功能；不发微信；只把各单元推荐写回"多 AI 共享池"，用于多模型推演结果对比与自我升级。

## 二、先定位"之前的多 AI 共享池"

- 查 open PR：#54（multi-AI shared ingestion）、#29（ai feedback inbox）、#57（U26 AI comparison）。
- 历史结论：raw_opinion/自由文本/身份认证不满足安全边界 → 未合入 main；规则 RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001。
- 因此**不能整支移植**，要写一个"安全边界内的最小版"：无自由文本、无嵌套、无 raw_opinion、不声称远程认证。

## 三、实现

- `core/multi_ai_pool.py`：append-only JSONL（data/multi_ai_pool/recommendations.jsonl），幂等去重（ai_id+unit_id+data_date+symbol+box）。
  - 只读：`read_public_digest()`（U10/U12/U13/U15 摘要，字段白名单）、`read_u29_observations()`（U29 观察摘要）。
  - 只写：`append_recommendation()`，校验 ai_id/unit_id/symbol/box/date，拒绝 U08/嵌套/敏感子串。
  - 不 import notifications / 不写 outbox（测试源码级断言）。
- `docs/multi_ai_pool_contract.md`（MULTI_AI_POOL_CONTRACT_001）+ blueprint 第二十七节。
- +8 tests，全量 749 OK。

## 四、困难与解决

1. **"共享池"三处候选**（shared_pool / ai_feedback / u26 multi_ai_selection_pool）→ 逐一读 PR body 确认定义，最终落到"独立池 + 复用 shared_pool 只读通道"。
2. **安全边界与用户需求冲突**：用户要"自由推演结果写回"，但 PR #57 被拒正是因为自由文本 → **解决**：只允许结构化白名单推荐（box/score/symbol），自由文本一律拒绝；文档写明"启用外部写入仍需五道安全门"。
3. **测试断言误伤**：断言源码不含 "notifications" 时被 docstring 的"不写通知 outbox"命中 → 改为断言具体 import/调用名（import notifications / enqueue / process_notifications）。

## 五、成功案例

- 749 tests OK；8 条测试覆盖写入/幂等/U08 拒绝/嵌套拒绝/不触通知/只读摘要字段白名单/U29 摘要/summary 计数。
- 可复用：**"需求 → 安全边界内的最小可实现"**：保留用户要的能力（只读资讯+U29、写回推荐、可对比），去掉被拒的风险面（自由文本、嵌套、假身份）。
