# U27通知静默窗口与default-off治理案例｜2026-12-26

## 当前主线事实
- main的U27只生成简报，不主动外发。
- PR #67异步outbox候选已关闭/未合并；其worker schedule、contents write权限、Secret/变量及afterhours分组变更未经Owner批准，不得启用或直接合并。
- 本轮候选分支曾加入统一时间保护与测试，但未进入main，不得将候选代码说成生产已生效。

## 永久规则
1. 未来任何外发worker和每个provider sender都必须调用统一`core.clock.is_market_notification_window()`。
2. 非交易日、盘前、午休、盘后、日历unknown、时钟异常均静默。
3. worker运行中窗口关闭，当前消息回到queued；不写失败attempt、不切fallback、不在15:00后继续发下一条。
4. U27简报生成与外发分离；静默不能阻断报告、采集、单元运行或测试。
5. worker、provider、Secret、schedule、收件范围和外部触发器保持default-off，只有Owner明确批准才启用。
6. 测试默认mock窗口开放；独立覆盖09:27静默、14:58允许、15:00静默、午休/休市/unknown静默，以及窗口运行中关闭。
