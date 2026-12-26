# U14 来源时间严格校验与原始 ticktime 诊断

## 根因

供应商 ticktime 可能为完整日期时间、仅日期、仅时分秒、非字符串或非法日期时间。仅检查分隔符位置、字符串长度，不能证明时间真实有效；非法时分秒或不存在的日期可能被误当作 source_timestamp，污染 U14 行情新鲜度判断和 U13 当日基线。

## 修复

- `_source_date()` 对日期执行严格日历解析及格式往返校验。
- `_source_datetime()` 仅接受完整、可解析的 ISO 日期时间；非法日期、越界时分秒、尾随垃圾均拒绝。
- `_ticktime_format()` 将 full_datetime/date_only/time_only/missing/other 分开计数；整数等非字符串值先安全字符串化，不使采集崩溃。
- `full_source_times` 仅纳入严格解析成功的完整日期时间。无合法来源时间时保留 `source_timestamp=missing`、`date_basis=collection_date_unverified`，并按质量规则降级；不以采集时间伪造供应商时间。
- U13 当前已有对 `collection_date_unverified` 与缺失来源时间的拒绝保护；本次不重复改动 U13。

## 回归覆盖

覆盖 time-only、非字符串整数、非法小时/月/日/分钟/秒、尾随垃圾，以及合法时区 ISO 时间。每个非法完整时间均不得建立 source_timestamp 或确认 source date。

## 证据与边界

- 代码/测试来源：已审查的 PR #129 分支 `fix/u14-ticktime-shape-diagnostics-20261226`，源代码 Blob `dc57a9244a355556c45edb0eba67952af58b310d`，测试 Blob `f31c1b8331a5bddf1641b96017379c6e7a2dd2e8`。
- 本次在 main `16c668066950ef7eb55cecb8a79d75e880976dc7` 上建立干净整合分支 `integrate/u14-source-time-strict-guard-main-20261227`，避免继承旧分支历史。
- 本次精确 HEAD CI 待运行；历史候选 HEAD 曾有 247 tests / OK，但不替代本次精确 HEAD 验证。
- 沙箱通过不代表生产行情源真实返回时间格式已验证；自然盘中 U14 回执仍需观察。
- 未改策略评分/阈值、Cron、Secret、Runner权限、真实通知、U08 私有数据或交易行为。
