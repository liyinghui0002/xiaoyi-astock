> **状态更新（2026-12-23）**：本文前半段记录的是候选源初审时“二进制未下载”的状态，后续已由Actions Runner实测覆盖：QTrade 2022—2026五个年度Parquet按SHA256SUMS复算通过；Qlib 883MB cn_data.zip与manifest下载并核验通过；四股关键截面与第二源核对通过。Quark Parquet仍未下载。U28信号/采样门历史回放详见 docs/self_learning/2026-12-23-u28-qtrade-universe-replay.md。历史系统消费receipt仍缺失。

# U14全市场历史行情候选数据源审查（2026-12-23）

## 结论先行

本轮发现两个比逐只抓取K线更接近U14需求的全市场历史数据候选：

1. noblechang/a-share-data FREE_DATA_v0：GitHub公开Release列出884MiB原始tar和约1.0GB DuckDB，覆盖2010-01-04至2026-09-24，声称包含沪深5559只（含退市）日K、复权因子、逐日ST/停牌/涨跌停、交易日历及指数等。Release API返回资产大小与SHA256；本轮未能下载二进制资产，故SHA256尚未独立复算，源构建链也未独立复核。
2. insogao/a-stock-quark：GitHub公开仓库与数据门户声称覆盖沪深北全市场含退市，2011-01-04至2026-12-22日线/分钟线、复权因子、证券主表、ST、停牌、涨跌停、每日股本市值、申万行业、每日筹码分布，并提供manifest逐文件SHA256。数据主体托管于夸克网盘；官方同步指南要求Python、Node.js、官方Quark CLI并由用户扫码授权。初审阶段没有Quark连接，也未下载manifest/Parquet；后续仍未取得Quark Parquet。

初审时状态为候选源已发现、二进制未下载、哈希未独立验证；后续已完成QTrade/Qlib二进制下载和样本回放，但Quark仍未下载。不能把候选数据集宣传口径当作已验证事实。

## 候选源A：noblechang/a-share-data

- 仓库：https://github.com/noblechang/a-share-data
- Release：https://github.com/noblechang/a-share-data/releases/tag/FREE_DATA_v0
- 发布者源决策：https://github.com/noblechang/a-share-data/blob/main/DATA_SOURCE_DECISION.md
- Release资产 a-share-raw-v0.tar：927,546,368 bytes；Release API声明SHA256 9e5d9d7386f695f5b255b4d44adb435aec410c5df4276f8db44be111deed0d35。
- Release资产 ashare_pit.duckdb：1,001,402,368 bytes；Release API声明SHA256 95601e2f1f5b62595a80e735a52da3a64c7446ebe7f8c984e3394b96f90e4778。
- 发布者说明主行情源为BaoStock、AKShare辅助审计，基础行情含不复权日K、preclose、volume/amount、tradestatus、isST和复权因子；历史股票池以指定日期证券列表和上市/退市区间双重校验。
- 局限：仓库目前只看到一次提交；本轮没有取得二进制内容、tar成员清单、DuckDB schema或逐日抽样结果。月度证监会行业分类不能替代动态概念成分。Release数据截止2026-09-24，覆盖本轮四个目标截面，但不能覆盖更晚的常山北明日期之后行情。

## 候选源B：insogao/a-stock-quark

- 仓库：https://github.com/insogao/a-stock-quark
- 数据门户：https://insogao.github.io/a-stock-quark/datasets/
- 质量说明：https://insogao.github.io/a-stock-quark/quality.html
- 同步说明：https://github.com/insogao/a-stock-quark/blob/main/使用方法.md
- 已回读代码仓库README、同步脚本、使用说明、LICENSE及2026-12-22最新commit c7f429ef9dccd4bf5fc6bdae771861081f59b5b8。
- 发布者说明每日行情按年/月Parquet存储，逐文件manifest含大小、行数、日期范围和SHA256；数据下载依赖夸克网盘官方CLI，需用户扫码授权。
- 局限：GitHub仓库不存储Parquet主体；本轮初审没有夸克账号连接/用户授权，没有下载manifest或样本文件，未核实供应商原始来源与字段时点。2026年9-11月附赠Level-2资料不能用于2024年历史截面。每日筹码/股本/行业表必须逐表验证公告时间字段，不能仅凭point-in-time描述直接使用。

## 官方付费备选

CIIS官方历史数据说明：上交所Level-1盘中快照/K线、Level-2快照和逐笔数据均可订阅；上交所日终数据覆盖自1990-12-19，按年订阅；官方产品覆盖上交所，不能单独恢复深交所全市场。CIIS页面列示Level-1快照产品US$1,250/3个月、Level-2快照US$3,000/3个月、日终数据US$1,000/年。该路线权限/成本更高，暂列备用，不假设已授权。
- https://www.ciis.com.hk/hongkong/en/historicaldata1/index.shtml

## U11边界

a-stock-quark声称提供申万行业2014/2021分类成员表，但申万行业分类不是华为、鸿蒙、智能驾驶等动态市场热点概念板块成分。该表在下载并核实成员有效期前不进入历史主题判断；即使验证通过，也只补行业背景，不替代历史概念成分、社区传播首发和采集回执。

## 推荐验证顺序

1. 优先在可用云端执行环境取得FREE_DATA_v0原始tar，先核对下载字节数和SHA256，再检查tar成员清单、schema、覆盖日期和逐日证券数量；不要直接覆盖小艺生产数据。
2. 选取四只股票目标日期前后样本，与BaoStock独立查询结果对照OHLCV、preclose、volume、amount、tradestatus、isST及复权因子；异常保留双源差异，不静默择优。
3. 如候选A不可独立复现，再评估Quark CLI路线。该路线需要用户主动扫码授权；不得索取密码或复用会话秘密。
4. 将原始文件固定到研究隔离区，保存source URL、release/commit、文件大小、SHA256、下载时间、schema和验证日志。
5. 个股日线和全市场证券状态验收后，再计算一年期价格位置、异动频次、回撤承接和全市场横截面。分钟数据另行验收。
6. 每日筹码分布、股本/市值、行业表按各自ann_date/available_date验证；缺少时点字段或来源快照时仍标UNKNOWN。
7. 以上数据事后取得只支持公共历史信息重建，不证明小艺在历史as-of当时已采集/消费。系统能力盲测仍需历史消费receipt。

## 当前执行状态

- 已完成：公开来源搜索、GitHub仓库/说明/同步脚本回读、Release API资产大小与SHA声明读取、候选源边界分析。
- 未完成：二进制下载、哈希复算、schema抽查、四股双源对账、全市场日线质量验收、分钟数据验收、回放。
- 失败/阻碍：本轮容器下载器拒绝未能由网页读取器打开的GitHub二进制下载地址；GitHub连接器只支持文本资源读取，不提供Release二进制资产下载；Quark同步路径需要官方CLI与用户扫码授权，本环境未连接。此为工具/授权路径未打通，不代表候选数据不存在。
- 不得宣称：数据已下载、数据质量已验证、U14已补齐或四股全市场盲测已执行。



## 新增候选C：Hugging Face QTrade CN Equity Daily（2026-12-23）

- 数据集： https://huggingface.co/datasets/panxy1019/qtrade 。公开数据集卡片/Viewer声明包含 `historical_daily` 约10,829,478行、4,422只证券、2016-10-24至2026-11-20；另有18个交易日的`shared_close`、逐日`daily_quality`及证券覆盖/字段字典配置，Parquet约432MB。
- Viewer可见字段包括不复权OHLCV、成交额、复权因子/后复权价、交易状态、ST、上市状态、数据有效性标志和观测时间；可见样例仅抽到`sh.600000`，不能据此推断四只目标股覆盖或退市股完整性。
- **关键限制**：数据集明确`historical_pit_certified=false`，`historical_available_at`为空；样例`source_observed_at`为2026-11-20。交易日日期不等于历史当时可得时间，不能把这些行回填为历史系统输入，也不能证明小艺当时已采集/消费。
- 发布者称日线来自BaoStock、复权因子来自Money Tree免费CSV，ETF基准由腾讯/Yahoo互校；数据集许可标注为`research-and-evaluation`，并声明不转移上游权利。下载和使用前仍须核实许可适用范围与上游数据权利。
- 初审阶段只完成数据集卡片/Viewer字段与样例审查；后续QTrade/Qlib已完成部分年度分片哈希、schema、四股样本和第二数据源对账。Quark Parquet仍未下载。
- 定位：候选C可优先作为日线公共历史重建备选；不能用于PIT系统能力盲测，不能替代分钟/Level-2、历史概念成分、社媒首发、历史资金流、筹码点时档案或消费receipt。
- 来源页面： https://huggingface.co/datasets/panxy1019/qtrade 。


## 新增候选源C：panxy1019/qtrade（Hugging Face）

- 数据集主页：https://huggingface.co/datasets/panxy1019/qtrade
- README：https://huggingface.co/datasets/panxy1019/qtrade/blob/main/README.md
- SHA256SUMS：https://huggingface.co/datasets/panxy1019/qtrade/blob/main/SHA256SUMS
- 当前数据发布commit：382b312（Hugging Face页面显示verified；仓库页面显示3次提交）。README声明约432MB Parquet，historical_daily 10,829,478行、4,422只证券、2,449个交易日（2016-10-24至2026-11-20）；另有18日shared_close（截至2026-12-09）、daily_quality、instrument_coverage、formal_coverage及field_dictionary。
- 字段包括不复权OHLCV、preclose、factor、后复权OHLCV、tradestatus、is_st、list_state、raw_valid、adjustment_valid、historical_pit_certified、source_observed_at、historical_available_at。README明确停牌行价格沿用停牌前值；复权字段缺失时为null，须显式过滤状态/缺失。
- **核心PIT限制**：发布者明确historical_pit_certified=false，historical_available_at本版恒为null。source_observed_at是数据流水线收到记录的批次时间（示例行均在2026-11-20），不是每条历史行情的历史公开时间。因此只能作为公共历史行情重建候选，不能用于证明历史时点可得或小艺当时已采集/消费。
- **覆盖/授权限制**：只声明4,422只证券，必须检查instrument_coverage和逐日universe，不能仅凭总数认定含退市股或覆盖四只目标股全部日期。页面license标识为research-and-evaluation，README元数据为license=other；使用前必须确认授权范围，不得默认视为无条件开放许可。
- 已完成：README、Viewer schema/样本行、文件目录、SHA256SUMS清单审查。未完成：Parquet下载、独立SHA复算、instrument_coverage核验、四股样本核对、双源对账、分钟/筹码/资金流验证。

### 更新后的优先顺序

1. 先确认qtrade的研究使用授权范围；若允许，再用最小单年/小样本下载验证Parquet、SHA和四股覆盖。由于其PIT未认证，结果定位为公共历史行情重建。
2. 并行保留FREE_DATA_v0作为覆盖声称更广（含退市）的全市场日线候选；继续寻找可直接下载的授权/镜像通道。
3. Quark候选仅在前两路无法满足证券覆盖/质量要求时，才考虑官方CLI扫码授权；不索取密码或会话秘密。
4. 任何一条日线候选通过后，仍需单独补历史题材、资金流、分钟/筹码、单元输出与消费receipt；不得据此宣称完整多单元盲测完成。


## 2026-12-23后续执行：下载路线恢复及双源实证

### QTrade四年日线样本实测

通过研究分支push触发的GitHub Actions Runner下载2023、2024、2025、2026四个年度Parquet，独立SHA256均与发布清单一致；行数分别为1,070,124、1,070,124、1,074,546、941,886。instrument_coverage（4,422行）和formal_coverage（12行）也完成SHA复算。四只目标股票各覆盖2016-10-24至2026-11-20、2,449条记录；常山北明有9条停牌记录，另外三只为0；四只样本st_rows均为0。

四只目标截面均取得246个有效交易日的一年窗口。QTrade关键日线与第二源复核：
- 600611 / 2024-07-16：Eastmoney匹配；OHLC 4.43/4.90/4.29/4.90，成交量423,841,126股，成交额约19.747亿元。
- 002261 / 2024-08-23：Eastmoney匹配；OHLC 10.00/10.80/9.99/10.80，成交量103,960,904股，成交额约10.946亿元。
- 600839 / 2024-08-19：Eastmoney匹配；OHLC 4.34/4.69/4.34/4.69，成交量350,516,167股，成交额约15.922亿元。
- 000158 / 2026-09-16：Eastmoney请求失败后使用Sina回退源匹配；OHLC 12.65/12.70/12.40/12.68，成交量23,025,861股，成交额约2.894亿元。

### Qlib/Tushare完整数据包实测

- 数据集：https://huggingface.co/datasets/joshuaxql/qlib_data；数据版本commit ee0fa6b2299cb5e927d2df491888c84f6c9c027a。manifest SHA256为ec3c450ce17555a89cb657d3b80c5af12e196a75430864917b2cc63ae6965eba；883,089,271字节cn_data.zip SHA256复算为50d6fbb35634eb858f0e665e4811cbcbdcaccfba1d1e0084e8b7227deae17757。
- Actions Run 51161591065 / Job 158008003286 SUCCESS。manifest声明4,067个交易日（2010-01-04至2026-09-30）、基础信息5,557只、日线5,490只、PIT 5,527只、44,572,513条PIT记录、163个季度指标、71,487个文件。涨跌停14,080,289行，其中2,324行缺少上下限之一。
- 目标日线、日历、all.txt、st.txt、行业文件、stock_basic.csv、四只股票pit.data/pit.index均按manifest逐项核验；PIT data/index内部checksum通过。四个as_of日线与QTrade匹配。
- 源码审查确认PIT构建使用Tushare ann_date作为公告可见日，同一公告日按update_flag最大值保留版本；PIT查询按as_of过滤公告日。目标股as_of可见财务快照：600611最新公告2024-04-30（2024Q1）；002261为2024-08-20（2024Q2）；600839为2024-04-26（2024Q1）；000158为2026-08-29（2026Q2）。未来记录被排除。
- 四只目标股票在对应as_of均在历史all股票池，未命中ST区间；行业区间分别为801170.SI、801750.SI、801110.SI、801750.SI。前三个目标截面最高价等于涨停价；常山北明截面日最高价低于涨停价。

### 一年价格结构初步观察（非交易结论）

| 股票/截面 | 一年区间位置 | 20日均成交额/前60日均值 | 20/60/120/240日收益 |
|---|---:|---:|---|
| 大众交通 2024-07-16 | 100.0% | 6.05倍 | +68.4% / +76.3% / +64.4% / +58.1% |
| 拓维信息 2024-08-23 | 12.8% | 0.77倍 | +4.5% / -8.1% / -27.4% / -24.6% |
| 四川长虹 2024-08-19 | 28.2% | 0.79倍 | +7.3% / -6.6% / -1.7% / +16.7% |
| 常山北明 2026-09-16 | 5.2% | 1.00倍 | -2.5% / -8.6% / -28.3% / -47.7% |

以上仅由as_of之前的有效日线计算；成交额/量能不是资金净流入，不能替代U13多周期资金流或筹码分布。

### 未闭环限制

- QTrade明确historical_pit_certified=false、historical_available_at为空；4,422只证券是否覆盖退市股/逐日全市场仍未证明。
- Qlib基础信息5,557只、日线5,490只、PIT 5,527只存在计数差异；全量71,487个文件并非全部逐项复算，只核验manifest、archive及目标相关文件。Tushare上游数据再分发权未独立确认，暂限内部研究，不再分发。
- 两个数据源都没有小艺当时的collected_at/consumption receipt；不能据此宣称历史系统已消费或完成完整多单元盲测。动态概念成分、社媒首发、资金流、分钟/筹码数据仍缺。



## QTrade 2022分片补充与U28回放回执（2026-12-23）

- 为覆盖U28最多500根历史K线，Actions研究任务额外下载QTrade 2022年度分片；与2023—2026四个年度分片合计5,226,804行、25列，五个文件均对照数据集`SHA256SUMS`独立复算匹配。Run 51163689959 / Job 158015259968 SUCCESS。
- 该次回放新增常山北明2025-12-23截面：成交额rank772、U28 score36、events_60d=1、未达candidate；宽扫描仅watch rank828。2025-07-21曾出现rank24 candidate，但后续240日收益约-49.9%。详细U28信号、Top80与宽扫描结果见`docs/self_learning/2026-12-23-u28-qtrade-universe-replay.md`。
- 年度分片只在Actions临时Runner中使用，没有把原始数据文件提交或上传。QTrade仍明确`historical_pit_certified=false`，不得用于证明历史系统当时可得/消费；完整A股覆盖、退市覆盖及授权边界未闭环。



## 新增Hugging Face候选源审查（2026-12-23并行数据线）

### A. ellendan/a-share-21：U13资金字段补充候选

- 页面：https://huggingface.co/datasets/ellendan/a-share-21
- Hugging Face卡片标示MIT；Viewer显示9,782,068行；卡片声明2021-01-01至2025-02-27、4.23GB，价格为前复权。
- 可见字段除OHLCV/成交额外，还包含is_paused、high_limit、low_limit、is_st、DDE大单/特大单主动/被动买卖、净额、净流率、换手、总股本/流通股本/自由流通股本、市值、行业、上市日期等。可作为2023-2024目标窗口的U13日频代理数据候选及状态字段交叉核验源。
- 限制：卡片可见内容未说明资金字段上游供应商、计算口径、单位/符号定义；价格为前复权；无可信历史available_at/source_observed_at。不能将供应商资金分类当作真实机构净流入，也不能证明历史当时可知。2025-02-27之后数据缺失，不能覆盖2025-07/2026截面。
- 状态：SOURCE_FOUND → DOC_REVIEWED；二进制未下载、SHA未验证、schema/目标股票/逐日完整性未核验，不进入回放。

### B. zcxi/suju：暂缓接受，数据声明存在冲突

- 页面：https://huggingface.co/datasets/zcxi/suju
- 页面声明CC-BY-4.0；卡片声称8,827只、8,327,981行、2021-08-02至2026-02-02、179MB；Hugging Face Viewer却显示34,420,746行、627MB。
- 可见字段仅Date/OHLCV/Amount/Vol/StockCode。样本StockCode=000001的价格约3,400、成交额数千亿元，形态更像上证指数而非股票000001，提示代码命名空间或数据转换可能混入指数。
- 状态：SOURCE_FOUND → DOC_REVIEWED → REJECT_PENDING_RECONCILIATION。先解决行数冲突、000001语义和目标代码抽样，再决定是否下载；不得进入当前回放。

### 当前数据线结论

- QTrade仍是已取得并做过分片SHA验证的主要日线研究底座，但PIT认证为false，不能证明历史系统当时可知。
- ellendan/a-share-21是U13资金字段补充候选，不是已验证资金事实；zcxi/suju存在数据口径矛盾，暂缓。
- 下一步优先对ellendan/a-share-21做可下载小样本、文件SHA、schema、四只目标股票覆盖与字段单位核验；无需先下载4.23GB全量。



### C. ellendan/a-share-prices：新增原始日线候选（比a-share-21更适合U14交叉核验）

- 页面：https://huggingface.co/datasets/ellendan/a-share-prices
- 原始文件：https://huggingface.co/datasets/ellendan/a-share-prices/resolve/main/all-prices.csv
- 页面声明MIT；10,946,343行、2.79GB；日期覆盖2005-01-04至2026-03-03。Dataset Card明确价格为不复权价。
- 可见字段：code/date、OHLC、prev_close、quote_rate、volume、turnover、high/low limit、turnover_rate、volume_ratio、PE/PB/PS、总股本/流通股本/自由流通股本、市值、名称、地区、行业、market、exchange、list_date。页面给出文件SHA256声明`0f34259467c41bebe04a47bfc86f492df1b6fd88c199a28835ed67ffeb110152`及Xet hash。
- 重要限制：卡片描述为A股主板市场，Viewer market仅一个类别；不能替代沪深北全市场证券池。2025-04-05后数据源切换，is_st和avg_price不再提供；is_paused字段缺失且卡片说明数据只包含未停牌记录，不能把缺行解释为停牌/零收益。无可信historical_available_at或PIT认证，且上游采集方法未充分说明。
- 状态：SOURCE_FOUND → DOC_REVIEWED；文件未下载、SHA未复算、目标股票抽样未对账。可作为覆盖股票的原始日线交叉核验候选，不得单独构建全市场回放。

### 候选优先级更新

- U14优先研究ellendan/a-share-prices小样本验证：不复权OHLCV、涨跌停价、成交额和股本字段较完整，页面有文件SHA声明；但只覆盖主板、缺ST/停牌字段、日期止于2026-03-03。
- U13仍优先评估ellendan/a-share-21的资金流字段；但其前复权、供应商定义不明、截至2025-02-27。
- zcxi/suju仍因卡片/Viewer行数和体积冲突、000001样本疑似指数而隔离。
- 不先下载任何2.79GB或4.23GB全量文件。先争取HF Viewer/公开数据集的按股票过滤小样本或官方文件范围下载；若无法取得小样本，再评估是否授权全量下载。


## 全量Qlib manifest/证券覆盖复核｜2026-12-26

本轮将原先只校验目标文件的研究脚本扩展为对整个Qlib归档执行manifest逐文件SHA256/size核验、证券池交叉表、ST区间、日线factor文件覆盖和全部PIT data/index内部校验。

### 精确运行回执

- Source HEAD：`b8f8a26c4472ea00c0e208153e54af47d4669e9e`
- Run：`51956324135`；Job：`160639376459`；结论SUCCESS。
- 归档：883,089,271 bytes；SHA256 `50d6fbb35634eb858f0e665e4811cbcbdcaccfba1d1e0084e8b7227deae17757`。
- 全manifest：71,487/71,487文件逐项核验通过；未压缩字节数2,957,288,869；所有路径、文件大小和SHA256均与manifest一致。
- stock_basic：5,557行、5,557唯一证券；其中333只具有退市日期或退市状态。
- all.txt：5,493只证券、5,493条有效上市区间；0条无效、0组相邻区间重叠。
- st.txt：938只证券、1,241条ST区间；0条无效、0组相邻区间重叠。
- stock_basic中有64只证券不在all.txt；逐项核对其delist_date均为1999—2009年，早于该Qlib归档的2010年日线起始范围；all.txt没有stock_basic之外的代码。不能把stock_basic条目数等同2010年以后历史可交易覆盖。
- 日线close文件5,490只；factor文件5,490只；无缺失factor、无孤立factor；14,080,289个有限正因子值，401,986个非有限值（保留为缺失，不替换为0），0个非正值，0个起始索引越界。all.txt中另有3只无daily close文件：000787.SZ、000805.SZ、600003.SH；其中600003.SH已在BaoStock独立探针中检出退市前245条日线记录，另外两只待定向补查。
- PIT data/index配对5,527只；全部内部头部、长度、generation和SHA256校验通过；data记录44,572,513，index条目44,551,812。
- 四只目标股票的OHLC、成交量和成交额均与QTrade样本在既定容差内匹配；对应ST区间样本为空。

### 结论与不可越级事项

1. Qlib归档的二进制完整性、manifest完整性和关键schema/索引结构已从抽样升级为全量验证。
2. 证券状态覆盖仍不完整：64只stock_basic证券均于2010年前退市，超出本归档2010年起始范围；all.txt中3只缺daily close文件，尚有000787.SZ和000805.SZ待定向补查。333只退市/已退市条目不等于已证明每只退市证券都有完整日线。
3. ST区间可用作历史状态候选，但仍需与独立源对账，且数据快照时间为2026-10-03。
4. factor文件完整存在，但其数值为数据集中的归一化因子字段；不能仅凭字段名把它当作交易所原始公司行动因子或证明复权口径完全一致。
5. Qlib数据卡声明来源Tushare。Tushare上游数据再分发/生产使用权利未独立确认；托管仓库或代码仓的MIT/BSD标签不自动授予底层行情/财务数据权利。
6. 公共历史重建、财务公告日期过滤均不证明小艺在历史截面当时已经采集/消费数据；`historical_available_at`和系统历史receipt仍缺失，不具备完整历史PIT认证。

因此，Qlib当前状态：`BINARY_DOWNLOADED`、`HASH_VERIFIED_FULL`、`SCHEMA_VALIDATED_FULL`、`SAMPLE_RECONCILED`；证券退市覆盖为`PARTIAL`，上游数据授权与系统PIT为`UNKNOWN`。不得标记`ASOF_READY`，不得接生产事实或策略回放作为历史已知证据。


## 2026-12-27｜当前脚本HEAD与全量归档回执边界

- 当前PR #145 HEAD：`8e66f292702bfc304476c7bdeff05773e74c67fa`；当前脚本Blob：`8e5c084052fec9da3b1066d9935ffe7520d7aa72`。
- 既有全量归档Run `51956324135` / Job `160639376459` SUCCESS，执行HEAD `b8f8a26c4472ea00c0e208153e54af47d4669e9e`；该回执已验证883,089,271字节归档SHA、71,487/71,487 manifest文件、证券池/ST/factor/PIT索引及目标样本。
- 当前HEAD相对该受测HEAD增加了22行覆盖诊断：逐证券列出stock_basic不在all.txt的delist/list状态、退市年份分布、all_without_daily_close与daily_close_without_all计数/样例。当前脚本Blob与受测脚本Blob `531a4f196e08e365ea0d133400d57fde86f5c3cf`不同；当前HEAD没有Push/PR Run。
- 因此，既有全量归档校验结论保留为旧HEAD已验证证据；新增22行覆盖诊断尚未在当前HEAD执行，不能把旧Run标成当前HEAD精确通过。后续需对当前脚本HEAD重新运行全量探针，或单独用可重复小样本测试覆盖新增诊断逻辑。
- 既有结论不变：Qlib数据归档完整性已验证；退市证券连续历史覆盖为PARTIAL，Tushare上游数据授权与系统历史PIT为UNKNOWN；不得标记ASOF_READY或接入生产事实/策略回放。


## 2026-12-27｜当前Qlib脚本精确HEAD全量复测完成

- 当前代码HEAD：`9b6f9603690ba8ce2a48450ba8d84f7dd4ff0179`；脚本Blob：`3000c4217f31245f9d3b74d96a0b9ecde30d38d1`。本次仅做覆盖诊断集合预计算优化（避免在逐行筛选中重复构建set），并直接导入Counter；不改变数据口径。
- 精确Push Run `52011819502` / Job `160815734655` SUCCESS。归档883,089,271 bytes，SHA256 `50d6fbb35634eb858f0e665e4811cbcbdcaccfba1d1e0084e8b7227deae17757`；全manifest **71,487/71,487** 文件、2,957,288,869未压缩字节逐项核验通过。
- 覆盖诊断新增字段已实际输出：stock_basic 5,557行/唯一代码5,557/重复0；其中333条有退市日期或退市状态。all.txt 5,493只证券、5,493个有效区间；st.txt 938只证券、1,241个有效区间；无无效行、无相邻区间重叠。
- stock_basic有64只不在all.txt，退市年份均为1999—2009，早于归档日线起始2010-01-04；all.txt没有stock_basic之外代码。all.txt中3只缺daily close文件（000787.SZ、000805.SZ、600003.SH）；daily close中无all.txt之外代码。不能将stock_basic总数当作完整可交易历史覆盖。
- 日线close/factor均5,490只；缺失/孤立factor均0；14,080,289个有限正因子值、401,986个非有限值（保留缺失）、非正值0。PIT data/index配对5,527只；data记录44,572,513、index条目44,551,812，全部内部校验通过。
- 四只目标股票日线与QTrade OHLC/成交量/成交额样本均匹配；对应PIT财务公告日期过滤均按as_of执行。
- **状态边界**：本轮已验证归档二进制、manifest、schema/索引和四个目标截面；退市历史覆盖仍PARTIAL，Tushare上游再分发/生产使用权利UNKNOWN，Qlib快照不证明小艺历史时点已采集/消费，系统PIT仍UNKNOWN。不得标记ASOF_READY或接入生产事实/策略回放。
