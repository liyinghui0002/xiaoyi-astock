# D9时区文档口径统一（2026-12-26）

## 全盘核查
- `core/clock.py`是唯一时钟事实入口，统一`Asia/Shanghai`。
- README、AGENTS、docs/architecture、docs/deployment、docs/blueprint、ERRORS均已使用Asia/Shanghai或“北京时间”表述。
- PROGRESS.md有4处历史记录使用Asia/Taipei：2026-12-24任务记录、2026-12-25预约复查、claim lease说明、2026-12-25进度头部。
- 当前未发现与D9同范围的开放时区文档PR；本项未改动代码和生产配置。

## 修复策略
- 只把4处历史时区标签替换为Asia/Shanghai；不改变日期、时刻、UTC时间、事件顺序和历史结论。
- 2026年Asia/Taipei与Asia/Shanghai均为UTC+8，因此仅规范标签，不改变时间数值。
- 不重写历史任务内容；保留UTC+8作为偏移量表达。

## 验证边界
- 变更后回读PROGRESS.md，确认Asia/Taipei出现次数从4降为0。
- 复核core/clock.py仍固定Asia/Shanghai，其他权威文档无变更。
- 这是文档候选分支；在独立Review和Owner合并前，main仍保留原历史标签。
- 未修改core/clock/calendar/cron/workflow/策略/Secret/通知。
