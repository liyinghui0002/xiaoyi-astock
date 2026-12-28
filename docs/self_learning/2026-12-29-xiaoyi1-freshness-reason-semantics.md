# 2026-12-29｜小艺1 输出推荐新鲜度 + risks/reason 语义修复（GPT 点名项）

## 问题（GPT 指出，核查属实）
- `plan_from_outputs` 未校验 data_date：旧日期输出会被写成小艺1 推荐（虽 dedupe 按 data_date，但会持续追加历史日期行，误导"今日推荐"）。
- `reason` 取 `risks or reason`：把单元"风险提示"当"推荐理由" → 语义错位。

## 修复
- 新增 `_is_fresh(day, today, fresh_days)`：合法日期、不晚于今天、距今 ≤ fresh_days（默认 3）；plan_from_outputs 跳过不新鲜输出。
- `extra.risk_note` 存 risks；`extra.reason` 只取 item.reason；两者互不替代。
- CLI 加 `--fresh-days`；测试 9 个；全量 824 tests OK。

## 教训
- 生成器把"公开风险文本"当"理由"是常见语义混淆：字段名要按来源语义命名（risk_note / reason），不要复用同一字段。
- 任何"从历史输出生成今日推荐"的脚本必须有新鲜度闸门。
