# U14 BaoStock 指数日线来源资格审查（2026-12-30）

> 状态：技术样本通过；数据许可未核实；生产采集契约为候选设计；供应商源可用时刻未提供；不得接入生产。
> 本文只审查公开指数日线，不涉及U08、交易、策略评分或生产调度变更。

## 1. 审查基线与已有证据

- 仓库：`liyinghui0002/xiaoyi-astock`
- 本轮main基线：`6b8f23fb058927af57df39379ad5ca1b2b650e60`
- 研究PR：[#416](https://github.com/liyinghui0002/xiaoyi-astock/pull/416)，branch `research/u14-baostock-index-kline-probe-20261230-r2`
- 最近一次通过全量测试与在线探针的代码HEAD：`dfb3cf101e5fcbbc796d482f44d9db921008e23f`。当前PR HEAD以PR #416实时快照为准；本次更新前为`3d92048564e1046b26899ea791f901697a978693`，相对main 15 ahead / 0 behind；之后仅更新审查文档、权威索引及研究workflow触发路径。
- 原始探针代码HEAD `3ff9707ce287fe490a462d86f4326acff64c9c17`相对main为3 ahead / 0 behind，改动仅为一次性workflow、探针脚本、专项测试三个文件；加入本审查文档和workflow触发路径后的当前PR HEAD以PR实时快照为准（文档增量不改变探针脚本/测试逻辑）。
- 原始探针Run：`52715675654` / Job `163148562674` SUCCESS。
- 当前HEAD复测：Run `52718839447` / Job `163159209342` SUCCESS；6项确定性测试通过，五个指数仍各59条有效唯一日线，重复/无效均为0；未持久化原始行情。
- API样本：BaoStock client 0.9.4；`query_history_k_data_plus`；frequency=d；adjustflag=3；请求窗口为2026-10-01至2026-12-30。以下五个指数各返回59条有效唯一日线，实际日期范围均为2026-10-08至2026-12-29，重复日期0、无效行0。Runner在2026-12-30 17:09（北京时间）发起请求，虽请求end_date为12-30，最新返回仍为12-29；本次样本没有证明12-30当日日线在17:09前已可用。
  - `sh.000001` 上证综指
  - `sz.399001` 深证成指
  - `sz.399006` 创业板指
  - `sh.000300` 沪深300
  - `sh.000905` 中证500
- 探针只输出汇总数量、日期范围、最新收盘价和规范化摘要哈希；未持久化原始K线，未写入facts/runtime-data。
- 探针自身明确输出：`rights=underlying_market_data_license_not_verified`、`source_available_at=not_provided_by_this_probe`、`knowledge_mode=public_history_reconstruction_only`、`production_integration=false`。

以上只证明指定五个代码在该次Runner、该查询窗口下可返回并通过有限OHLC校验，不证明持续可用、完整交易日覆盖、数据许可、生产存储或严格PIT资格。

## 2. 数据许可审查

### 2.1 已查到的官方材料

1. [BaoStock Python API文档](https://www.baostock.com/mainContent?file=pythonAPI.md)：说明历史K线查询接口、日期字段、频率/复权参数；指数没有分钟线；接口说明未提供指数日线的独立数据再利用许可条款。
2. [BaoStock免责声明](https://www.baostock.com/disclaimer)：其中网站内容（文字、图片、代码、设计等）的知识产权及未经书面许可复制、传播或商业使用限制，至少说明不能把“可访问”理解为“可任意复制/传播”。该条款是否覆盖API原始行情数据、衍生数据及个人内部研究，公开文本没有清楚划界。
3. [BaoStock平台入口](https://www.baostock.com/xampp/)列有平台访问规则/受限IP查询入口；当前探针没有做高频访问，也没有完成生产调用频率、并发、IP限制和封禁规则的专项核验。

### 2.2 不能混淆的许可层

- Python客户端/软件包的开源许可，只约束客户端代码，不自动授予底层指数行情数据的复制、存储、展示、导出或再分发权。
- API可免费登录/返回数据，只能证明访问路径和价格条件，不能单独证明长期自动采集、持久化或对外分发权。
- 本仓库是公开仓库，`runtime-data`分支及其中facts若写入行情数据，实际可被公众读取；这比个人本地研究多出公开传播/再分发风险。
- 当前没有取得BaoStock对以下用途的书面确认：个人非商业自动采集、长期留存、个人系统内展示、衍生指标使用、公开GitHub/runtime-data存储或对外再分发。

### 2.3 许可结论与待确认问题

**结论：DATA_RIGHTS_UNKNOWN，不满足生产接入门槛。**

需向BaoStock官方（知识库公开联系邮箱：baostock@163.com）书面确认并保存答复/工单引用：

1. 个人非商业、定时自动调用指数日线是否允许；允许的频率、并发、IP/账户限制是多少？
2. 是否允许将原始指数日线长期保存到个人系统？保存期限和删除要求是什么？
3. 是否允许个人内部研究、图表展示及计算均线/收益等衍生指标？
4. 是否允许将原始或规范化行情、哈希/摘要、衍生数据写入公开GitHub仓库或公开runtime-data分支？如不允许，哪些内部私有存储形式可用？
5. 是否允许将数据展示给本人手机端/私人应用？是否有署名、来源标注或缓存时长要求？
6. 上述许可是否适用于五个已测指数及后续新增指数，条款版本和生效日期是什么？

在书面确认前，不将任何BaoStock行情样本或派生行情事实写入公开runtime-data；不将“免费”或客户端许可证作为授权依据。

## 3. U14覆盖范围对账

当前main的 `units/u14_market_feed.py` 使用的指数快照集合为：

- `sh000001` 上证指数
- `sz399001` 深证成指
- `sz399006` 创业板指
- `sh000688` 科创50
- `bj899050` 北证50

本次BaoStock探针测试集合为上节五项：其中前三项与U14当前指数集合重合；`sh.000300`和`sh.000905`是新增的沪深300/中证500基准；**没有测试U14现有的科创50与北证50**。

因此：
- U30所需的上证综指/沪深300/中证500基准：本次技术样本通过。
- U14当前五个指数的完整历史日线覆盖：尚未通过；科创50、北证50仍未验证。
- 不得把“5个指数测试通过”表述成“U14现有全部指数均已通过”。

此外，当前探针验证的是日期、代码、OHLC正值和OHLC高低关系、重复日期及最少样本数；尚未完成交易日历逐日缺口对账、第二独立来源对账，以及preclose/pctChg/volume/amount字段级单位与异常校验。样本数59不等于59个预期交易日全部无缺口。

## 4. source_available_at审查

### 4.1 供应商实际返回的时间语义

BaoStock日线返回字段中的`date`是交易所行情日期（YYYY-MM-DD），不是发布时间/首次可查询时间。探针未取得供应商原生发布时间字段，报告也明确`source_available_at=not_provided_by_this_probe`。

官方API说明对`query_all_stock`指出：证券列表与日K同时更新，闭市后日K更新后才返回当日数据；更新前即使请求成功也可能返回空结果。但该说明没有给出固定的具体发布时间，也没有为每根历史指数K线提供原生可用时间戳。本次真实探针在北京时间17:09请求至12-30，五个指数最新均只到12-29，进一步说明不能把15:00或15:10当作供应商已发布时刻；但单次样本也不能推断每日固定延迟。

因此禁止：
- 将`date`直接拼成`T15:00:00+08:00`并声称是供应商发布时间；
- 将采集日、请求发起时间或固定收盘时刻冒充历史数据的原生发布时间；
- 将今天回补的历史K线标成历史当时已知或PIT eligible。

### 4.2 建议的保守字段契约（尚未接入）

每条指数日线至少保留：

- `source=baostock`
- `provider_code`与U14规范化`symbol`
- `day/data_date`：交易所行情日期
- `source_timestamp=missing`：供应商没有返回原生发布时间时必须如实标记
- `collected_at`：本系统完成响应读取和校验的真实带时区时间
- `source_available_at`：仅对未来真实定时采集版本，使用该版本**首次成功读取并通过校验的时间**作为保守可用时间上界；同时写`availability_basis=first_successful_observation_upper_bound`和`availability_precision=observed_upper_bound`。它不是供应商原生发布时间，不能回填到过去。
- `knowledge_mode=system_collected_by_asof`仅适用于有真实首次观察回执的版本；`public_history_reconstruction`适用于事后历史回补。
- `pit_eligible=false`默认值；只有经过PIT消费端契约测试，且as_of不早于该版本首次观察上界时，才允许按保守口径评估该版本。历史回补始终保持false。
- `adjustflag=3`、frequency、字段单位、请求窗口、响应行数、缺失/重复/无效数、内容哈希、质量状态和来源限制写入quality/manifest。

若同一交易日数据被供应商后续修订，必须追加新版本并记录该版本新的首次观察时间，不得覆盖旧版本或沿用旧的available时间。

### 4.3 盘后采集规则

- 复用U14现有afterhours采集入口，不新增cron、不在盘中轮询指数日线。
- 15:10只是现有调度槽位，不等于BaoStock保证在15:10前完成发布。若返回空结果、数据未更新或质量校验失败，记录`pending_update/partial`，不写成功的新鲜事实；可在现有允许的后续afterhours复核中有限重试，不无限请求。
- 只有响应完成且校验通过后，才记录首次观察时间；不能把失败尝试时间作为available时间。
- 历史回补与真实逐日采集分开存储/标记；回补数据不得进入严格PIT历史样本。

## 5. 生产采集契约草案

### 5.1 数据范围

- 仅指数日线；不承诺指数分钟线或实时行情。BaoStock API文档明确指数没有分钟线。
- 先限定已测试的五个代码。U14当前科创50/北证50需单独探测后才能列入支持清单。
- 不替换U14现有新浪/腾讯指数快照，不把历史日线当作盘中行情。

### 5.2 写入边界

- 不能直接假设指数可写入现有股票`market_kline_daily`清单；需避免指数混入股票证券覆盖率、股票数量及市场全量覆盖统计。
- **并行消费者契约核对**：当前PR #415候选分支`feat/u30-kline-response-consumption-20261230-r3`（HEAD `c8bfbf822b4b0589d7c85ea9c9395841cb8955fe`）的`read_u14_kline_facts_for_members`只读`market_kline_daily`清单及`market_kline_daily_{symbol}`事实，不读取`market_index_kline_daily`；其`_u30_kline_close_map`还要求`source_available_at=data_dateT15:00:00+08:00`、`availability_precision=trade_date_only_conservative_eod`、`knowledge_mode=public_history_reconstruction`。
- 该PR #415候选消费契约与BaoStock的`first_successful_observation_upper_bound`不同；15:00是现有候选消费者的日期型EOD代理，不是BaoStock提供的发布时间。本次17:09请求当日数据仍只返回前一交易日，不能把该代理冒充供应商可用时间。
- 因此需先与PR #415负责人对齐两种方案之一：A) 继续共用`market_kline_daily`清单，增加`instrument_type=index`并让覆盖率统计排除指数，同时升级消费者时间校验以显式识别BaoStock首次观察上界；B) 独立`market_index_kline_daily`事实类型并同步修改U30消费者读取逻辑。两者都必须保持历史回补`PIT=false`，不得伪造15:00源时间。此线不擅自修改PR #415。
- 写入前必须通过数据许可门槛；若许可仅允许内部使用，则不得写入公开runtime-data，需先有获准的私有持久化路径。

### 5.3 质量与失败策略

- 每个指数逐日核验日期格式、代码一致、OHLC有限且为正、high/low逻辑、重复日期、交易日历预期覆盖和窗口连续性。
- volume/amount/pctChg/preclose等字段在单位与语义未核验前标记UNKNOWN，不参与计算；不以空字符串填0。
- 失败、空结果、缺交易日、字段单位不明、源时间不明、许可不明分别记录，不用旧快照冒充当日数据，不将partial标记为success。
- 对同一代码/日期/来源/参数做幂等去重；修订版保留新版本和哈希，不覆盖历史。
- 生产健康指标至少包含请求数、成功/失败数、每指数行数、交易日缺口、最后成功采集时间、响应耗时、错误类别、源版本及许可状态。

## 6. 当前资格判定

| 审查项 | 结果 | 说明 |
|---|---|---|
| API登录与五指数日线返回 | PASS（有限样本） | 5×59条；一次Runner |
| OHLC基础校验 | PASS（有限样本） | 不代表完整字段/全交易日覆盖 |
| BaoStock数据许可 | UNKNOWN | 无针对自动采集、存储、展示、公开分发的书面授权 |
| U14现有指数集合覆盖 | PARTIAL | 科创50、北证50未测 |
| 交易日完整性/第二源 | UNKNOWN | 尚未核验 |
| 原生source_available_at | NOT_PROVIDED | API响应无发布时间 |
| 保守首次观察时间契约 | DRAFT | 设计未接入、未测试 |
| 生产采集契约 | DRAFT | 未写生产代码/事实 |
| 生产资格 | **NOT_QUALIFIED** | 不得接入生产 |

## 7. 下一步顺序与解除条件

1. 先取得BaoStock关于个人自动采集、存储、内部展示、公开runtime-data及衍生数据范围的书面许可；未回复即保持UNKNOWN。
2. 补测U14当前科创50、北证50代码，并对7个目标指数集合做逐交易日缺口与字段单位检查；不能支持的代码明确标unsupported。
3. 用mock测试固化`source_available_at`首次观察上界、历史回补非PIT、供应商修订追加版本、缺日/空响应fail-closed。
4. 先与PR #415负责人对齐事实类型和source_available_at语义；当前候选消费者只读`market_kline_daily`且要求15:00 EOD代理，和BaoStock首次观察上界不兼容。确定方案后补兼容测试，不得把指数计入股票覆盖统计。
5. 许可、时间、字段、覆盖、存储边界全部有证据后，再提生产接入PR；生产调度/部署仍需独立授权与生产回执。

**当前结论：BaoStock是可继续研究的指数日线技术候选，但不是已获许可的生产数据源。P0-3保持未完成，生产接入关闭。**

## 8. 研究探针依赖隔离问题与修复回执

- 首次将探针纳入完整项目测试时，Run `52718656887` / Job `163158590030`执行2399项测试，出现1项ImportError：`ModuleNotFoundError: No module named 'baostock'`。
- 根因：探针脚本在模块顶层导入可选BaoStock包；全局测试发现该测试模块时，默认项目环境未安装该可选依赖。该问题属于研究脚本导入边界，不是U14生产运行故障。
- 修复：提交 `1b722d89c468aa53a992cbff378987c921d0bfdd` 将BaoStock导入延迟到`main()`；专用研究workflow仍固定安装`baostock==0.9.4`后再执行在线探针。
- 修复后完整项目Run `52718839444` / Job `163159197929`：`Ran 2404 tests / OK`；manifest为29 units、0 errors、2 warnings。
- 代码HEAD `dfb3cf1...`的新鲜度Run `52718897244`：SUCCESS；当时HEAD相对main 10 ahead / 0 behind。之后仅有文档更新；最新文档HEAD的新鲜度需以PR #416最新回执为准。
- 预防：研究脚本的可选外部数据包不得在模块导入阶段成为全局测试依赖；只有实际运行探针时才加载，并由隔离的研究workflow安装固定版本。修复后已回读脚本和当前HEAD CI回执。

## 9. BaoStock访问稳定性复核

- 当前代码/数据查询逻辑未改变的再次探针Run `52719374391`首次尝试Job `163161076177`：登录3次均返回`10002007`，结果`FAIL_PROVIDER_LOGIN`；没有进入指数查询、没有写入数据、`raw_data_persisted=false`。
- 对同一Job做了一次有界重跑，重跑Job `163161407388`仍在3次登录后返回相同`10002007`。两次失败均发生在登录阶段，不能据此否定此前成功返回的五指数样本，但足以说明当前访问稳定性未经证明。
- 已停止继续重试，避免在未知访问规则下增加请求、触发IP限制或扩大封禁风险。现有一次成功样本可证明接口曾可用，不可证明日常稳定性。
- 预防性调整研究workflow：在线探针仅由探针脚本/专项测试代码变化触发；文档、权威索引或workflow自身的文档性更新不再触发供应商在线请求。之后若需复测，仍按固定客户端版本、最大3次登录尝试和单次有界查询执行。
