# U27通知outbox安全复用与接口补齐（2026-12-26）

## 来源与去重结论
- 豆包MainAgent Issue #61 的E1/E2/E3要求异步outbox、逐通道回执、幂等去重和新鲜公开事件过滤。
- 历史PR #58为PushPlus优先旧方案，已由#59取代；#59又明确标注由#67取代。
- #67于2026-12-25关闭且未合并；其head当前与base相同，GitHub已无可用分支差异。当前main不存在core/notifications.py。
- 因此复用#59的已有实现与测试，不重写U27简报/新鲜度代码；只把安全要求补到当前main接口上。

## 本轮修复
- U27只在normal模式且同时具备U27_NOTIFICATIONS_ENABLED=true、U27_NOTIFICATIONS_APPROVED=true时写入outbox；默认关闭。
- worker和每个provider发送入口均检查同一双重opt-in，并调用core.clock.is_market_notification_window()；日历未知、非交易日、盘前、午休、盘后均不发送。
- outbox按event_key跨批次去重；批次扩大时不重复打包已排队/已完成事件。
- 原子临时文件名使用唯一标识，队列文件使用exclusive create，避免并发入队覆盖。
- 保留QQ SMTP → PushPlus → 微信公众号顺序；accepted只代表服务端接受，不标记delivered。
- 移除U08发送辅助函数；不读取持仓、不把U08纳入公共worker。
- 只提供手动CLI和mock-only测试workflow；不新增schedule/worker cron、不增加contents:write、不配置Secret、不启用真实发送。

## 验收边界
- 本分支CI只使用mock provider；普通测试环境设置通知开关为false。
- 沙箱通过不代表真实QQ/PushPlus/公众号可用，也不代表消息送达。
- 真实发送仍需Owner另行批准双重opt-in、渠道Secret、发送频率和收件范围；本轮不执行。


## 精确验证回执

### 精确HEAD与CI最终回执（2026-12-26）
- 最终代码/测试HEAD：`487c4850c7eced74ec34d208bcf6108bd876365e`。
- Push Run `51890597748` / Job `160430903496`：SUCCESS，日志确认257 tests。
- Pull-request Run `51890602051` / Job `160430918642`：SUCCESS，日志确认257 tests；治理manifest 28 units / 0 errors / 19 warnings（均为非阻断提示）。
- 新增回归实际执行通过：双重opt-in、默认关闭、test模式禁止入队、非交易窗口静默、跨批次event_key去重、worker互斥、窗口在provider调用前关闭时保留原通道位置。
- 首轮失败Run `51890365039`对应早期HEAD `52eecac7`，根因为移植时遗留U08函数签名残行；已修复并在最终HEAD重新全量通过。保留失败记录，不把它计为通过。
- PR #133保持Draft/Open/未合并；独立Review未完成。没有worker schedule、cron、contents:write、Secret配置或真实发送；U08代码未迁入。



### Latest parent refresh and exact-head receipt｜2026-12-27
- Parent #124 is refreshed onto main `08dcdddff86c7378efb06348d6df24063eb1ccba`, current parent PR HEAD `1edb7bd9490dbebfcb623f79c8a5a525a24f6096`; this PR is stacked directly on that exact head.
- Current code/test HEAD `7afd1113fdfb79ce6a650f19a612557426d4b12c`; Pull-request Run `52016804373` / Job `160831643989` SUCCESS, **390 tests / OK**.
- All providers are mocked; `U27_NOTIFICATIONS_ENABLED=false` and `U27_NOTIFICATIONS_APPROVED=false` in CI. Outbox stays default-off; no real send, Secret, schedule/cron or U08 access.
