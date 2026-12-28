# 多 AI 推荐 vs 小艺单元输出对比审计（阶段4 第6项）

**日期**：2026-12-28（22:55–23:15 第二十五段）
**基线**：main `a738b5f7`

## 一、目标

闭环用户需求的后半段："通过多 AI 不同模型推演的不同结果做对比然后自我升级"——需要一个只读对比入口。

## 二、实现

`ci/multi_ai_compare_audit.py`：
- 读 `core.multi_ai_pool.read_recommendations()` 与 `core.pool.read_output_history(unit)` 的公开输出；
- 按 (unit_id, data_date, symbol) 比较 box 集合 → `agreements`（有交集）、`ai_only`、`xiaoyi_only`；
- 输出显式声明"只读对比：不裁决优劣、不改策略/阈值、不下单、不推通知"；无数据 → `status: no_data`。
- +3 tests，全量 752 OK；deployment 第十四节审计入口同步。

## 三、困难与解决

- **xiaoyi_only 漏算**：初版只遍历 AI 出现的 (unit,date,symbol) key，导致"小艺有、AI 没有"的标的统计不到。**解决**：改为按 (unit,date) 取并集（AI symbols ∪ xiaoyi symbols）逐一比较，测试覆盖该场景。

## 四、成功案例

- 752 tests OK；3 条测试覆盖 agreement+ai_only / xiaoyi_only / 空数据 note。
- 可复用：**对比审计要同时遍历"两侧并集"**，否则只会看到 AI 侧信号（幸存者偏差）。
