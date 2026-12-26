# U14 市场广度隔离适配器（B3候选）

## 范围

本候选新增U14可选的市场广度事实：Sina全市场快照用于上涨/下跌/平盘家数与成交额汇总；Sina行业/概念快照用于板块上涨/下跌家数；东方财富近期涨停、跌停、炸板池用于封板池、炸板池、连板数观察。

东方财富池接口的字段映射参考AKShare公开实现：涨停池使用\`getTopicZTPool\`，跌停池使用\`getTopicDTPool\`，炸板池使用\`getTopicZBPool\`；字段包含证券代码/名称、涨跌幅、成交额、封板时间、炸板次数及连板数。参考：[AKShare limit-pool implementation](https://docs.rs/akshare/latest/src/akshare/stock/feature/ztb_em.rs.html)。接口目录注明这些池仅能获取近期指定日期数据：[AKShare interface catalog](https://github.com/choppin/akshare-sync/blob/master/README-LIST.md)。

## 重要口径与fail-closed

- 只接受严格\`YYYYMMDD\`请求日期；返回中的\`qdate\`只作诊断，不覆盖请求日期。
- \`data\`对象缺失表示不可用，不得伪装成0家；只有上游显式\`tc=0\`才记录为空池。
- 供应商总数与返回行数不一致时，可信count置为null并标记partial。
- Eastmoney池无可核验盘中源时间，\`source_available_at=null\`、\`source_timestamp=missing\`；即使行数有效，整体质量仍为partial，不进入ASOF_READY。
- 池与Sina快照只做证券代码重叠诊断，不把两种语义不同的计数强行要求相等。
- ST、停牌、新增/退市状态在本适配器中保持unknown，不填0。
- 东方财富行情接口可能限流；请求仅尝试一次，不自动重试。参考[AKShare rate-limit guidance](https://github.com/akfamily/akshare/blob/main/docs/faq.md)。
- U14参数\`enable_breadth_adapter\`默认false；未开启时不发起新增网络请求、不影响现有生产输出。

## 未完成边界

当前是隔离候选，不是生产广度指标。仍缺独立第二源的同语义对账、ST/停牌/上市退市状态覆盖、历史完整性及source_available_at盘中时间；不接入生产评分，不改变策略权重，不触发真实通知。

## B2分钟历史隔离候选补充

- U14新增可选Tencent分钟采集器，\`enable_minute_history_adapter=false\`默认关闭；仅在显式开启后采集最多10只配置监控/按成交额排序的股票。
- 保存分钟价、累计量额与可观察增量；首条增量缺少基线，累计计数回退标记counter_reset，不插值。
- Tencent返回HH:MM而无可验证交易日期，故\`source_available_at=null\`、\`source_timestamp=missing\`，日期仅借用市场快照上下文且标记unverified；事实整体partial，不进入ASOF_READY。
- 成交量/成交额单位未核验，标记provider_native_unverified；不接生产评分。
- 每只股票的分钟事实索引保留最近20个data_date引用；只滚动裁剪索引，不删除/压缩旧的不可变事实记录。

## 2026-12-26｜输入边界增量复核

- 两个网络适配器的开关必须是JSON布尔值 `true` 才启用；字符串 `"false"`、数字或其他truthy值不得触发额外网络请求。
- Eastmoney `tc` 缺失或格式无效时，`reported_count`保持UNKNOWN；不得用已返回的行数伪装供应商报告总数。
- 只有供应商报告总数为严格整数且与实际返回行数一致时，才填充已核对的pool count；报告缺失时保留observed_rows，但count/count_consistent为UNKNOWN。
- 回归覆盖字符串false不触发网络、缺失供应商总数不合成、观察行数与报告总数分离。

## 2026-12-27｜市场广度来源时间状态fail-closed

- 市场广度质量中的 `market_source_timestamp_status` 只有在输入为完整且可解析的日期时间时才标记available。
- `unknown`、`missing`、date-only及非法年月日/时分秒均保持unknown；不再仅凭非空字符串抬升来源时间状态。
- 新增6类负例，覆盖显式unknown/missing/空值、date-only、非法时分秒和非法日历日期。

## 2026-12-27｜第二独立广度源可用性核查

本轮公开资料交叉核查结论：**暂未找到可确认永久免费、匿名可用且与Eastmoney涨停/跌停/炸板池同语义的第二源**。不把“另一个AKShare函数”误当成独立来源。

- AKShare现有`stock_zt_pool_em`、`stock_zt_pool_dtgc_em`、`stock_zt_pool_zbgc_em`接口名称及数据源后缀均指向Eastmoney（`em`），只是同一上游的封装，不构成第二源。参考：[AKShare接口命名与来源说明](https://github.com/akfamily/akshare/blob/main/README.md)及[接口清单](https://github.com/akfamily/akshare/blob/main/docs/introduction.md)。
- BaoStock官方日线字段包含date/OHLC/volume/amount/adjustflag/tradestatus/isST，可用于独立日级证券状态与行情交叉核验；官方字段表没有涨停池/跌停池/炸板池成员或封板时间字段，因此不能声称它与Eastmoney池语义等价。参考：[BaoStock官方K线字段说明](https://www.baostock.com/mainContent?file=stockKData.md)。
- 智图API公开了涨停/跌停/炸板池端点，但URL要求token，并列出体验版、包月/包年等请求套餐；在未确认可持续免费额度及授权前，不纳入免费源。参考：[智图A股API文档](https://www.zhituapi.cn/hsstockapi.html)。
- 一个公开的THS特色数据API封装包含涨停/跌停/炸板接口，但要求`X-api-key`；未能证明无需付费或存在永久免费稳定配额。参考：[THS特色数据API契约](https://fuyao.aicubes.cn/docs/api-reference/special-data/)。

因此：B3继续保留Eastmoney池+Sina快照的现有诊断关系；BaoStock可作为日级独立行情/证券状态交叉验证候选，但不能替代同语义封板/炸板池；第二同语义源保持UNKNOWN。不得因API封装不同、token体验额度或字段可推导就标记second_source_verified/ASOF_READY。

## 2026-12-27｜分钟时间规范化与同分钟重复隔离

- 分钟事实的粒度固定为每分钟一个点；输入允许`HH:MM`与`HH:MM:SS`两种文本形式时，必须先归一为`HH:MM`再执行严格递增/重复检查。
- 同一交易分钟即使分别写成`09:31`、`09:31:00`或不同秒值，也只保留首个有效点，后续点计入invalid_ticks，不得重复累计量额差分。
- 新增混合格式同分钟重复回归，验证输出统一为HH:MM且重复点被隔离。

## E-149｜分钟字符串格式混用导致同一分钟被重复累计（2026-12-27）

- **发现**：分钟规范化原先允许`HH:MM`与`HH:MM:SS`，但用原始字符串比较严格递增；同一分钟的`09:31`与`09:31:00`会被误认为两个不同点，可能重复计算累计量额差分。
- **修复**：解析后统一归一为`HH:MM`，再做分钟级唯一性/单调检查；同分钟后续点计入invalid_ticks，不进入差分序列。
- **回归**：混合格式同分钟重复测试确认仅保留首个点，输出统一HH:MM，valid_ticks=2、invalid_ticks=1。
- **精确验证**：代码/测试HEAD `006a8a257fe48ea8a872e16d9d127541a643dc42`，Run `52009287483` / Job `160807602523` SUCCESS，**269 tests / OK**；manifest 28 units、0 errors、19 warnings；artifact `17934704388`。
- **边界**：仅修复分钟粒度的重复/排序判断；Tencent源日期、source_available_at、量额单位仍UNKNOWN，不得将minute facts升格为ASOF_READY或生产评分输入。


## E-152｜分钟累计成交额计数器独立回退未被标记（2026-12-27）

- **发现**：原差分逻辑只检查累计成交量是否单调；若累计成交量继续增长、累计成交额却回退，成交额增量会变成null，但整条tick仍标记 `delta_status=ok`，掩盖单字段计数器重置。
- **修复**：分别检查量/额累计计数器。任一已知计数器回退均标记 `counter_reset` 并计入重置事件；仍单调的成交量增量可以保留，成交额增量不插值。成交额基线缺失时标记 `partial_amount`，不再标记完整ok。
- **回归**：新增 `test_amount_counter_reset_is_not_reported_as_ok` 与 `test_missing_amount_baseline_is_marked_partial`，分别覆盖成交量正常但成交额回退、成交额基线缺失。
- **精确验证**：PR #144 HEAD `64cf1a75ddf074bee7da2ec6ceb086b7b42b00e2`；公共PR Run `52013353049` / Job `160820627707` SUCCESS，**271 tests / OK**；日志明确两项新增回归通过；manifest 28 units、0 errors、19 warnings；artifact `17936947701`。
- **边界**：仅修复隔离分钟事实的增量质量状态；Tencent分钟日期、source_available_at及量额单位仍UNKNOWN，适配器默认关闭，不进入ASOF_READY或生产评分。PR仍Draft/Open/未合并；生产环境与真实市场验证未完成。


## 2026-12-27｜current-main整合后精确HEAD回执

- 当前代码/测试HEAD：483c7ca85e0d9385849e27fd9afc103daf238df1。
- 精确PR Run 52016661189 / Job 160831189686 SUCCESS，383 tests / OK；manifest 28 units、0 errors、19 warnings。
- 已在当前main基线上整合U14 B2/B3适配器与#148严格来源时间诊断；units/u14_market_feed.py包含完整日期/ISO时间解析、ticktime形态分类、market breadth和分钟历史开关。测试覆盖来源时间、非法日期、分钟重复/计数器回退、市场广度fail-closed。
- 当前PR base为main HEAD 08dcdddff86c7378efb06348d6df24063eb1ccba；GitHub mergeable=true / mergeable_state=clean。compare暂显示ahead26/behind5（main之后新增的是D1-D9文档提交），但无冲突，可继续由Owner审阅。
- 适配器仍default-off；Eastmoney池source_available_at、Tencent分钟日期/量额单位、第二同语义源、ST/停牌/上市退市完整性仍UNKNOWN/PARTIAL；不接生产评分、不标ASOF_READY。PR仍Draft/Open/未合并。
