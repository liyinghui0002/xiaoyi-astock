# U14 来源时间严格校验修复记录（2026-12-26）

## 背景与根因

PR #129 的原始诊断实现使用 `_source_date()` 检查日期分隔符位置，并以字符串长度大于等于 19 作为完整时间的辅助条件。该判断没有验证真实日历日期和时分秒范围。

因此，`2026-12-26 99:99:99`、`2026-99-26 15:00:00`、`2026-02-30 15:00:00` 等字符串可能被分类为 `full_datetime`，并进入 `market_all.source_timestamp`。当其他覆盖条件满足时，`market_all.quality.status` 可能误报为 `ok`；U13下游按来源日期判断当日基线时，也可能误信这类非法来源时间。

## 最小修复

- `_source_date()` 使用严格的 `%Y-%m-%d` 日历日期解析并进行格式往返校验。
- 新增 `_source_datetime()`：要求完整日期时间、明确的空格或 `T` 分隔符，并使用 `datetime.fromisoformat()` 校验整个字符串；支持合法时区偏移及 `Z` 后缀。
- `_ticktime_format()` 只有在完整解析成功时才返回 `full_datetime`；非法完整时间归类为 `other`。
- `full_source_times` 仅接收严格解析成功的来源时间。无合法来源时间时，保持 `source_timestamp="missing"`、`date_basis="collection_date_unverified"`，行情质量降为 `partial`；不伪造供应商时间，也不把采集日冒充来源日。

## 回归覆盖

新增非法值负例：
- 小时越界：`2026-12-26 99:99:99`
- 月份越界：`2026-99-26 15:00:00`
- 不存在的日历日期：`2026-02-30 15:00:00`
- 分钟越界：`2026-12-26T15:61:00+08:00`
- 秒越界：`2026-12-26 15:00:60`
- 合法时间后附加垃圾内容。

每个负例均验证：不分类为 `full_datetime`、不进入 `source_timestamp`、不确认来源日期，且 `market_all` 保持 `partial` 与 `collection_date_unverified`。另新增合法带时区ISO时间正例，保留原始时间字符串。

## 精确验证回执

- 代码/测试HEAD：`e74364d2e32b5b60ad7be22c6895e029a0046ca4`。
- PR事件Run：`51941718770`；Job：`160593551134`；结论SUCCESS。
- 日志确认新增 `test_invalid_full_datetimes_never_establish_market_source_time` 与 `test_timezone_qualified_iso_datetime_is_accepted` 均通过；全套 `247 tests` / `OK`。
- 只读manifest：28 units、0 errors、19 warnings；artifact：`17908649255`。
- 初次测试提交曾因多层代码生成把with上下文续行符多转义一层而失败（Run `51941686135`，SyntaxError，test文件第202行）。回读日志后将6处双反斜线修正为单个Python续行符；随后重新回读测试文件，确认不存在残留双反斜线，精确HEAD重新通过。旧失败记录保留，不用成功结果覆盖失败历史。

## 状态边界

- 沙箱已通过；PR #129仍Open/未合并。
- 真实供应商返回样本分布、生产行情自然运行、U13真实市场基线消费均未由本次沙箱测试证明。
- 生产环境未验证，真实股市接入待验证。
- 未改策略评分/阈值、Cron、Secret、Runner权限、真实通知、U08私有数据或交易行为。

## U13 下游基线联动复核

只读回读当前main的 `units/u13_fund_flow.py` 与 `tests/test_u13_fund_flow.py`（main HEAD `d810583ee42e29bfe7bc24710670941704ff9e7a`）：
- U13 的 `market_current` 同时要求 fact_date 与 target_date 相同、source_timestamp 日期与 target_date 相同、source_timestamp 非空且非missing/unknown，并且 `date_basis != collection_date_unverified`。
- 不满足时U13将 `rows=[]`，不会把该market_all payload当作当前行情输入。
- 现有回归 `test_collection_date_fallback_is_not_treated_as_current_market_data` 已断言 `market_fact_current=False` 且 amount 为None。

因此，本次U14修复继续保持缺失来源时间时的 `collection_date_unverified + partial` 契约即可；当前main的U13已有下游拒绝保护，本次不重复修改U13代码或测试，也不触碰PR #128/#130的U13共享写入scope。
