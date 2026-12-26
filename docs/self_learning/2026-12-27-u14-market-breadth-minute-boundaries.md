# U14市场广度与分钟历史隔离适配器｜2026-12-27 current-main复核

## 市场广度
- Sina全市场快照用于涨跌家数/成交额汇总；来源时间只有完整日期时间才记录available。若时间串无offset，显式标记assumed_asia_shanghai；Eastmoney涨停/跌停/炸板池始终source_available_at=null、trade_date_only。
- 池计数必须有供应商reported_count且与observed_rows一致；缺失不以观察行数冒充供应商总数；来源失败/空池/不一致分开记录。
- Sina与Eastmoney只做代码重叠诊断，不把语义不同的计数强行对齐；ST、停牌、上市/退市状态保持UNKNOWN。
- 合并后的market_breadth事实始终pit_eligible=false，因为Eastmoney池缺盘中source_available_at且同语义第二源未验证。

## 分钟历史
- Tencent `minute/query`为非版本化公开网页接口，未发现官方稳定API契约/时限承诺；只在显式布尔true开启后，最多采集10只配置监控/按成交额排序的标的。默认关闭。
- 尝试读取响应中的provider date字段（YYYYMMDD）；若存在，必须与调用方data_date一致，否则fail-closed不写入该分钟事实；若缺失则保留caller_context_date_unverified。
- 分钟时间统一HH:MM，同分钟不同文本格式只保留首条；累计量/额差分只在可观察基线存在且计数器单调时计算，重置不插值。
- source_available_at始终null，source_timestamp missing；volume_unit/amount_unit仍provider_native_unverified；即使provider date匹配，pit_eligible仍false。provider date只证明响应自报日期，不证明当时可得时间。
- 不解析或声称五档盘口；当前适配器仅保存分钟价与供应商原生累计量额。

## 验收边界
- Eastmoney来源仍只有交易日精度；Tencent分钟源无可验证source_available_at，单位/证券状态未核验，第二同语义池源UNKNOWN。
- 两适配器默认关闭，不进入ASOF_READY、U13/U01评分或生产交易逻辑；不改Cron、Secret、Runner权限、真实通知或U08私有数据。
- 当前clean-main PR新增provider date match/mismatch、pit_eligible=false和时区假设状态回归；精确HEAD CI待运行。


## Validation repair note

- Initial current-main CI ran 495 tests and exposed a test-fixture error: three optional-adapter tests were added to TencentQuoteVolumeUnitTests but the class lacked setUp/tearDown for self.unit. Added U14MarketFeed(mode="test") fixture and closes its test-store connection after each test. No production adapter behavior was changed by this repair. Exact final HEAD CI must re-run before merge.

- Final readback: the U14 adapter and tests remain disabled/non-PIT; the fixture repair only initializes and closes the isolated test-mode unit store.
