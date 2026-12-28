# 2026-12-29｜调度“应跑未跑”实时只读观察（阶段5 第5项）

## 背景
按日审计 `schedule_coverage_audit.py` 只能在事后看整日缺失；需要一个"当前时刻应跑未跑"的实时只读视图（12-28 afterhours 缺失场景）。

## 实现
- `ci/schedule_gap_now.py`：解析 ACTIVE_SCHEDULE_MAP 的 cron（分/时/*/*/周；支持 * 与逗号/连字符），按北京日期算每组首个到期时刻（UTC）。
- 状态：已有回执（含 watchdog 补跑）→ done；到期+grace(20min) 仍无 → overdue；未到 → pending。
- 复用 `schedule_coverage_audit.load_receipts / _watchdog_covers / expected_groups`，不重复实现回执解析。
- 6 tests；全量 815 OK；实测 12-28 14:40Z → overdue=[premarket, auction, afterhours]。

## 教训
- 写 cron 解析要先看调度表实际用到的语法（`*` 在分/时字段），不要假设只有数字/列表。
- `close` 组没有独立 cron（intraday 尾段轮转），到期表里没有它属正常，与按日审计口径一致。
