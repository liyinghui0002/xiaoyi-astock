# 跨单元共识度只读审计（阶段4 第3项）

**日期**：2026-12-28（21:40–22:00 第二十二段）
**基线**：main `62234e5b`

## 一、目标

小单元之间配合的可观测性：同一标的在同一天被多个单元放进 recommend/candidate，说明信号汇聚。只做只读观察，不产生信号。

## 二、实现

- `ci/unit_consensus_audit.py`：读 U26 cases.jsonl（默认 `data/units/u26_learning/cases.jsonl`，支持 `--cases`/`--min-units`），按 (symbol, pick_date) 聚合 → `consensus`（≥2 单元）、`strong_units`（recommend/candidate）。
- 缺失文件 → `status: no_data`，exit 0；不崩溃。
- 输出显式声明"不产生信号、不投票、不覆盖任何单元、不构成买卖建议"。
- +4 tests，全量 737 OK；deployment 第十四节审计入口同步。

## 三、困难与解决

1. **本地无生产 cases.jsonl**（只有 test 文件）→ 不能只靠真数据验证。**解决**：工具参数化 `--cases`，测试用合成 jsonl 覆盖共识/单单元/弱箱/缺文件四种场景。
2. **`global` 声明顺序 SyntaxError**：在函数体内先用后声明 global。**解决**：改为 `min_units` 参数传递，不用模块级可变全局（更干净、可测）。
3. **避免重复造轮子**：原计划"单元健康度看板"与既有 `ci/governance_summary.py`（已汇总 unit_receipts 状态/事实写入/输出数）重叠 → 放弃新建，改做共识度视图。

## 四、成功案例

- 737 tests OK；`python3 ci/unit_consensus_audit.py` 本地空数据输出 no_data。
- 可复用：**做新观测工具前先查既有工具是否已覆盖**（避免第二套汇总）；把"不产生信号"写进输出 note，边界可审计。
