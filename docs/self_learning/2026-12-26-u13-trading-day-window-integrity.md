# U13资金窗口交易日完整性与U14源时间质量复核｜2026-12-26

## 本轮事实

- U13原有 `aggregate_fund_flow_windows()` 按最近N条合格记录取样，没有核对交易日历中间是否缺日。若历史接口漏掉某个交易日，3/5/10/20日窗口仍可能被误标为complete。
- U13原有每股资金流水抓取为Eastmoney优先、Sina历史回退；每次轮转抓取有限数量股票。历史记录保留供应商、单位、定义和采集时间，不应把成交额/换手/VWAP代理指标替代真实资金流。
- U14 2026-12-25真实回执：22:42 afterhours首轮U14 partial，覆盖1300只；22:45 watchdog重跑afterhours+weekly后覆盖5584只。两次 `source_timestamp` 均为missing、`date_basis=collection_date_unverified`。覆盖恢复不等于源时间质量合格。

## 修复与规则

1. **按交易日而不是记录条数验收。** U13复用 `core.calendar` 现有交易日历，窗口必须覆盖最近N个预期交易日；缺任何一天，状态为 `insufficient_data`，不得用更早记录补位。
2. **日历缺失时保守降级。** 如果所需年度日历不存在或缺少 `trading_days`，窗口状态为 `calendar_unavailable`；不使用周一至周五推算，不把未知当完整。
3. **异常按股票隔离。** 单只股票同日重复资金流水触发 `invalid_data`/UNKNOWN，仅隔离该股票窗口，U13其他股票继续处理。
4. **供应商口径不混加。** Eastmoney/Sina定义、单位未一致验证前，不混合累计；供应商估算仍不是可识别的真实主力账户。
5. **源时间不伪造。** `collected_at`、采集日期和市场源时间是不同字段；不能用采集日期拼接时分秒冒充 `source_timestamp`。覆盖数高但源时间缺失，仍须标partial/unknown。

## 实施与验证

- 代码/测试在PR #128分支：`fix/u13-duplicate-flow-history-isolation-final-20261226`。
- PR head `e39fb15844973958fc26b927b36029735edd4ed0`；Run `51870477207` / Job `160366223963` SUCCESS，246 tests / OK；manifest 28 units、0 errors、19 warnings。
- 该Run是pull_request merge-result CI，实际checkout merge ref `9c50be0`（PR head合入base `60fad9a`），不是裸分支HEAD CI。
- 首轮新增日历约束后，3项旧U13测试失败，根因是测试夹具使用2024日期却未提供预期日历；已为夹具显式注入预期交易日，复验通过。
- PR仍Open、未合并；生产环境和真实股市数据效果未验证。

## 旧生产输出的时间边界校正

- runtime-data中的U13 `latest.json` 发布于2026-12-25 16:54:41，run_id为`u13_fund_flow-20261225165432-20f9ae`，rule_version为`v2.0.0`。
- PR #78于2026-12-25 20:26（北京时间）才合并，当前main的U13为v2.1.0；因此16:54旧输出早于VWAP保护和资金窗口字段进入main，不能作为当前版本的生产验收，也不能用它判定当前代码仍有同一问题。
- 该次intraday组回执只提供U13 success与data_date，未暴露当前资金窗口覆盖细节；周六无A股自然盘中运行。当前v2.1.0及本PR修复仍需下一个交易日自然运行回读，不能用旧artifact替代。

## 后续验收

- PR独立Review/合并后，回读main确认代码与文档一致。
- 下一次可用A股交易日观察U13自然运行：确认日历可用、缺日窗口降级、完整窗口只在所有预期交易日均有有效记录时成立。
- U14下一次真实行情采集仍需核验原始 `ticktime` 字段格式和独立源时间；未证实前保留UNKNOWN，不以本地采集时间替代。


## 2026-12-26｜E-140统一交易日override语义补充
- 复核发现core.calendar.list_trading_days()按年度缓存合并交易日，不应用is_trading_day()中的force_open/force_closed人工override。
- U13预期资金交易日现逐日调用calendar.is_trading_day()：强制开市/休市按override执行；若任一日期日历状态为None，则窗口整体返回calendar_unavailable，不使用周末推算。
- 新增测试覆盖周六force_open与周一force_closed。代码/测试已提交，最终CI待验证。


## 2026-12-26｜正常运行路径重复历史行隔离补充

- 独立Review发现，`replay=None`正常采集路径在逐股聚合前先用`(symbol, data_date, source)`字典压缩持久化历史；同一股票/日期/来源的重复行被静默覆盖，导致后续逐股`invalid_data/UNKNOWN`隔离看不到原始异常。此前重复历史回归只使用ReplayStub，未覆盖该入口。
- 修复：历史载入和合并改为保留原始list；仅对本轮成功刷新的股票移除旧记录并追加新历史；未刷新或抓取失败的股票保留原始记录，让聚合器按股票隔离重复/坏数据。
- 新增`replay=None`正常live路径回归：关闭本轮历史抓取，注入含重复行的持久化事实，验证写回保留全部原始行、该股票窗口为`invalid_data`、U13整体为`partial`。
- 精确HEAD `fb9b8ec29ba8de9ef4ca055d678bdc4432babeb3`的PR Run `51925943159` / Job `160543828917` SUCCESS；本次回执证明该候选代码和新增测试通过CI。PR仍Open/未合并，尚未做自然生产运行或真实市场验收。


## 2026-12-26｜正常路径抓取失败时重复历史保留回归补充

- 在正常 `replay=None` 路径增加抓取失败场景：东财与新浪历史接口均返回 `FetchError` 时，不替换该股票持久化历史；原始重复行继续进入逐股窗口校验，不能因失败刷新而被静默清洗。
- 回归测试 `test_failed_live_refresh_preserves_duplicate_persisted_history` 断言：写回仍保留全部原始行、该股票进入 `invalid_data/UNKNOWN` 隔离、U13整体为 `partial`，并记录该股票本轮抓取失败。
- 代码/测试HEAD `32db143ab3ff914df5a1aebdcb020825be5f392e`；Run `51926819240` / Job `160546593119` SUCCESS，252 tests / OK；manifest 28 units、0 errors、19 warnings，artifact上传成功。
- 此次仅新增回归测试和本学习记录；未改U13业务评分/阈值、生产Cron、Secret、Runner权限、通知、U08或交易行为。PR仍Open/未合并；沙箱已通过，生产环境未验证，真实股市接入待验证。


## 首轮新增回归CI失败复盘与恢复（2026-12-26）
- 首次测试提交 `9a4eaa35729709359bad9c1d8946044ad607ebea` 的多行 `with patch(...)` 续行符多写了一层反斜线，GitHub Actions Run `51926778802` / Job `160546462966` 报 `SyntaxError: unexpected character after line continuation character`（测试模块导入失败，239 tests运行后1 error）。
- 根因是通过远程文件内容生成Python源码时，字符串转义层数判断错误；不是业务代码或Runner问题。
- 恢复：回读远端测试文件，限定新增测试块，把8处双反斜线续行改为单反斜线；随后精确代码/测试HEAD `32db143ab3ff914df5a1aebdcb020825be5f392e` Run `51926819240` / Job `160546593119` SUCCESS，新增失败刷新回归通过，252 tests / OK；manifest 28 units、0 errors、19 warnings，artifact上传成功。
- 防复发：远程编辑Python多行上下文管理器时，提交前必须回读原始源码，确认续行符为单个反斜线；首轮CI失败必须定位到日志中的具体文件/行后再修复，不把失败提交描述为通过。


## 增量边界复核：交易日键必须严格解析（2026-12-26）

复核当前精确HEAD时发现，交易日窗口虽然已按日历核对缺日，但两个入口仍曾用字符串切片截取前10位：资金流记录的 data_date 与日历截止日 as_of。带尾随垃圾的日期可能被误当作合法交易日；外部传入的 expected_trading_days 也曾截断后去重，可能掩盖无效日历输入。

本次在PR #128分支增加以下防护：
- data_date 必须是有效且完整的 YYYY-MM-DD 真实日历日期；无效值单独计入 invalid_data_date 并拒绝入样。
- expected_trading_days 必须全部是合法、无重复日期；否则该窗口按 calendar_unavailable 关闭，不把坏日历输入当作完整窗口。
- as_of 只接受完整ISO日期或可解析的完整ISO日期时间；不再通过切片接受尾随字符。
- 新增后缀日期、非法日历日期和非法预期交易日负例。

这只是数据契约/沙箱修复；不改变U13生产评分、真实资金流口径或策略阈值。真实API连通、全板块覆盖、U13生产接线仍未验证。

## 2026-12-26｜E-147时区偏移跨上海午夜的交易日边界修复

- 根因：U13交易日历以Asia/Shanghai为准，但交易日历截止计算曾直接对带时区as_of调用.date()。同一时刻用UTC/其他偏移表达且跨越上海午夜时，可能得到不同交易日截止日，导致预期交易日列表错位或窗口漏算。
- 规则：凡交易日历日边界，先将带时区时间转换为Asia/Shanghai再取date；无时区完整时间按项目本地（上海）时间解释；date-only保持原日历日期。事实源时间比较仍按真实时间点比较，不改供应商原始时间。
- 修复：_expected_fund_flow_trading_days()与aggregate_fund_flow_windows()统一使用上海本地日历日期；窗口聚合的实际时间先后仍使用带时区datetime比较。
- 回归：同一时刻2026-12-24T16:30:00Z与2026-12-25T00:30:00+08:00必须得到完全相同的预期交易日；窗口回归验证UTC跨日表达不会错误裁掉上海交易日。
- 验收边界：本次为#128父线代码修复，需对新精确HEAD执行公共Runner全量沙箱验证；#130已基于旧#128 HEAD，父线更新后必须再刷新#130并对其最终HEAD单独验证。生产自然运行未验证，但不阻断沙箱迭代。
