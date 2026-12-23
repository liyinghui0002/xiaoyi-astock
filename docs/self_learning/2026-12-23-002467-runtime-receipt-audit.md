# 002467 per-unit runtime receipt audit

- Target: 二六三 (002467), 2026-12-09 through 2026-12-22.
- Reads each unit's own state.sqlite from the runtime-data branch using SQLite read-only mode.
- Scans unit DB text/JSON fields for 002467 and 二六三; keeps each unit's results separate.
- Global logs and shared_pool are scanned separately as reference sections; they do not replace unit-private receipts.
- Records database SHA256 and SQLite integrity_check; no runtime-data file is modified.
- Rows without a date remain date_unknown. A zero text match is not proof a unit did not observe the stock.
- This is a runtime receipt audit, not a new backtest, not a full source completeness claim, and not a production change.


## 首轮扫描结果的使用限制

首轮Run 51220835323扫描26个单元数据库，找到8条代码/名称匹配记录，但日期解析正则存在双重转义，全部被标记为date_unknown；因此首轮只作为“发现候选记录”的线索，不能作为2026-12-09至12-22区间审计结论。已修复日期正则并增加4项过滤测试，等待修复后重跑。
