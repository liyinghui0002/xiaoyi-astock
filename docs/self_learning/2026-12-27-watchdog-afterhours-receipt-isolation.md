# Watchdog 回执隔离与 afterhours 完成契约对齐

## 修复目标

- Watchdog 以最新尝试为准；后续未完成/失败尝试不能被早先成功回执覆盖。
- 同一预期 unit_id 出现重复回执时视为歧义，不能让后项绿色记录掩盖失败。
- 单个损坏的runtime-data回执（包括非法UTF-8、非对象JSON、嵌套结构类型错误）必须局部隔离，不得中断其他回执扫描或独立单元计划。
- POOL_TEST恢复器只允许测试隔离路径；拒绝生产路径、POOL别名、路径穿越和symlink逃逸。
- Live-market smoke保持显式测试工具，不成为普通测试或单元运行前置条件。

## afterhours 依赖边界校正

- afterhours交付完成继续要求：当日可用market_all，以及U22/U23/U26/U27同日、receipt-bound输出。
- U13资金流可在watchdog顺序中作为brief enrichment的best-effort生产者优先尝试，但不成为afterhours完成硬门槛。
- U13缺失、失败、部分或来源时间UNKNOWN时，U27必须如实标注source section的stale_input=true/unknown；只要其他交付契约满足，不能因此无限重跑afterhours。
- Watchdog仍可将U13排在U14之后作为best-effort尝试；U13失败不得阻断U14刷新或U22/U23/U26/U27等独立消费者。
- 这与业务单元独立、失败局部隔离、来源质量与交付完成分离的现行AGENTS规则一致。

## 回归覆盖与来源

- 复用已审查PR #125的watchdog、POOL_TEST隔离、schedule registry、afterhours与测试workflow实现。
- 增加回归：缺少U13回执、U13失败但U27准确标记UNKNOWN时，afterhours仍可完成；U27不得把实际陈旧的U13输出标为新鲜。
- 本次在当前main `99fb1e8ad038d585e1ba9ccb47ca3b3b6771a595`上建立干净整合提交；不携带旧PR共享进度文档。
- 精确HEAD CI待运行；PR #125旧HEAD的276 tests不能替代本次整合HEAD验收。

## 安全与验收边界

- 沙箱测试通过不等于生产Watchdog、自然schedule或真实市场烟测通过。
- 不改生产cron、Secret、Runner权限、真实通知、策略阈值、U08私有数据或交易行为。
