# PIT回测机制单元：严格点时证据、反事实重建与自学习隔离

- 建立日期：2026-12-23
- 所属：小艺A股系统自学习研究路径（U26可读取结果）
- 定位：独立研究机制，不注册为U29，不加入U01–U28调度，不拥有选股/交易决策权
- 当前版本：research.pit_backtest v0.4
- 状态：基础证据门、代码时点门、标签隔离、网络阻断、U03/U06七股逐日代理适配与回归测试已实现；严格历史归档、完整点时universe、其他单元证据和样本外验证仍在建设

## 一、先纠正本次违规回放

上一轮七股QTrade运行（Run 51196297580）虽然完成了14次U03/U06测试模式调用，但**不能作为严格历史盲测结果**，原因如下：

1. 回放显式使用 `require_collected_by_asof=False`，允许2026年才下载的历史行情进入2024/2025年截面。
2. runner把历史交易日15:00直接写成`source_available_at`，这只是人为设定，不是原始供应商发布/可用时间证据。
3. 代码版本来自2026年代码基线；没有证明该策略逻辑在对应历史as_of时已经存在。
4. QTrade覆盖集约4,422只证券，不等于完整历史A股universe；没有完整退市/暂停上市证券成员快照，存在幸存者偏差风险。
5. 事后重建的市场数据只能证明“今天拿到的历史数据长什么样”，不能证明小艺当时已采集、看见或消费。

因此，Run 51196297580及其七股排名只保留为**事后探索性结果**。不得用于声称历史系统发现、策略有效、提前量或漏选率；不得把其推荐箱输出当作当年实际推荐。

## 二、回测必须分开的四种证据等级

| 模式 | 数据要求 | 代码要求 | 可以回答 | 不可以声称 |
|---|---|---|---|---|
| STRICT_ARCHIVED | 来源可用时间、归档时间、首次入库时间均可核验且不晚于as_of | 历史代码提交时间不晚于as_of | 在归档证据和历史代码范围内做严格点时重放 | 没有单元消费回执时，不能声称当时单元确实读取/输出 |
| PUBLIC_RECONSTRUCTION | 来源原始发布时间/可用时间有可核验证据；允许今天补采，但采集时间必须保留 | 可用历史代码或当前冻结代码；两者明确区分 | 重建当时公众可见的信息，测试冻结规则的反事实表现 | 不能证明小艺当时已经采集或知道 |
| PROXY_RECONSTRUCTION | 来源可用时间无法精确恢复，只能使用明确保守假设；每项代理需有assumption_ref | 规则版本固定 | 探索代理假设下可能的结果、定位数据能力缺口 | 不能称严格PIT、不能混入严格成绩 |
| SYNTHETIC_FIXTURE | 合成数据完整标记synthetic，不冒充历史事实 | 测试版本 | 测试逻辑、故障隔离、输入输出契约 | 不能证明历史策略有效或当时可发现 |

**代码版本是独立维度**：
- `historical_code`：代码提交时间必须早于或等于as_of。
- `current_rules_counterfactual`：允许用今天冻结的代码回放历史数据，但报告必须明确“当前规则反事实”，不能证明历史系统当时具有该逻辑。
- 参数SHA、代码SHA、依赖/适配器版本必须固定，禁止在测试集上边看结果边改规则。

## 三、每条特征证据的强制时间字段

每条行情、资金、板块、公告、舆情、公司关系和单元输出证据都必须分别保存：

- `data_date`：事实描述的业务日期。
- `source_published_at`：原始来源发布时间（如来源提供）。
- `source_available_at`：该数据真正可用于决策的时间；不能从data_date或source_timestamp自动推断。
- `collected_at`：本次/历史采集器获取时间。
- `first_seen_at`：系统第一次持久化看见该证据的时间。
- `effective_from/effective_to`：事实在现实世界生效的时间范围，适用于板块成员、公司关系、股本、ST等。
- `source_ref/source_family`：原始来源、供应商家族、文档/接口引用。
- `timestamp_precision`：instant / trading_date / date_only，不能把午夜序列化日期升级成盘中时间。
- `payload_sha256/value_sha256`：原始来源载荷与标准化字段值的哈希；版本修订不得覆盖旧版本。

时间字段不得互相代替：
- data_date不是source_available_at；
- source_timestamp不是source_available_at的默认替代；
- collected_at晚于as_of时，即使来源早已公开，也只能进入PUBLIC_RECONSTRUCTION，不能证明系统当时已经归档；
- source_available_at缺失时，不允许猜测；若只能做保守估计，必须进入PROXY_RECONSTRUCTION并记录假设。

## 四、点时输入与未来标签必须物理分离

每个as_of建立不可变feature manifest：
- 只包含source_available_at不晚于as_of、且满足所选证据模式的特征；
- 记录所有接收和拒绝条目、拒绝原因、来源、哈希、代码SHA、参数SHA；
- 单元策略函数只能收到过滤后的features和as_of，不得收到未来收益标签；
- 禁止latest/实时源回退，回放时网络默认阻断；
- 同一symbol/field同一截面有多个版本时必须显式选择版本，不得静默覆盖。

未来表现作为独立OutcomeLabel保存：
- signal_as_of必须早于outcome_start；
- outcome_end必须完成，label_available_at不早于outcome_end；
- 只有evaluation_as_of到达label_available_at后，才能用于统计；
- T+3/T+5/T+10/T+20等标签不能进入信号生成函数；
- 连续重叠信号必须按股票/事件/持有期聚类或使用purge/embargo，不能伪装独立样本。

## 五、全市场和股票池的额外门槛

任何“全市场TopN”“全A股漏选率”结论必须提供该日点时universe：
- 包含当日上市、停牌、ST、退市整理及后来退市证券；证券状态按当日有效区间判定。
- 目标日成员列表、状态、数据覆盖率和来源版本均要存档。
- 仅有今天仍上市证券或数据集当前覆盖清单时，只能称覆盖集样本，不能称全市场。
- 缺少历史板块成员、流通股本、换手率、筹码或资金数据时，按字段降级；不得用现值回填。
- 多供应商资金估算分开保存，不能拼成“真实主力资金”。

## 六、样本与统计纪律

1. 先冻结成功样本、失败/假启动样本和对照样本；不能只挑后来涨幅最大的股票。
2. 预先固定T-20至T+20、关键阶段逐日窗口和一年窗口；先跑原策略，不调参。
3. 按时间顺序划分探索/验证/最终留出集；最终留出集不得参与阈值调整。
4. 采用walk-forward；跨窗口标签重叠时purge/embargo。
5. 每个单元独立记录：输入覆盖、筛选漏斗、首次触发、watch/candidate/recommend状态、失败原因和数据缺口。
6. 增强策略另建版本，与原策略同样本、同as_of、同成本假设对照；不能覆盖原结果。
7. 报告收益时纳入交易成本、滑点、涨跌停不可成交、停牌、容量和退市收益处理；未建模项明确列出。
8. 同时报告假阳性、漏报、回撤、提前量、样本数和覆盖率；不能只报命中案例。
9. 真实历史系统输出、严格归档重放、公众历史反事实、代理重建、合成测试分别呈现。
10. 所有结果绑定run_id、精确代码/参数SHA、数据manifest SHA、artifact SHA和回读证据。

## 七、当前已实现的基础能力

代码：
- `research/pit_backtest/engine.py`：EvidenceRecord、StrategyVersion、OutcomeLabel、PITBacktestEngine。
- `prepare()`：校验来源发布时间、来源可用时间、归档/首次看见时间、时区、数据日期、有效期、证据模式、代码提交时间、值哈希；产出不可变manifest SHA。
- `UniverseSnapshot`：单独校验点时股票池快照；只有覆盖完整且包含后来退市证券，才允许标记full_market_claim_allowed=true；缺失或active-only池不能声称全市场。
- `execute()`：只把通过门槛的特征交给策略回调；不把OutcomeLabel传给策略；阻断常见socket网络入口；输出策略结果SHA。
- `research/pit_backtest/xiaoyi_adapter.py`：校验manifest SHA、实际运行代码SHA和单元参数SHA；将PIT证据映射到ReplayContext，以`mode=test`调用现有小艺单元；仅使用`state.test.sqlite`，不发布shared_pool。
- `research/pit_backtest/outcome_ledger.py`：未来表现标签独立追加写入，label与record双哈希、幂等写入、版本冲突检测；未成熟标签在evaluation_as_of之前不可读。
- `U26Learning`：已移除自行抓取最新新浪K线推算历史推荐收益；只读取与case_id、推荐published_at精确匹配且已成熟的OutcomeLabel。没有标签保持pending，下一轮可重试；测试/生产案例库与标签库分开。
- `core.clock`、`core.unit`与`core.pool`：单元策略计算和观察箱事件时间冻结在历史as_of；新发布输出使用带Asia/Shanghai时区的published_at；workflow实际启动/完成时间仍保留真实运行时间，二者不混淆。
- `evaluate_labels()`：独立验证未来标签的时间顺序和标签可用时间。
- core/replay.py：禁止require_collected_by_asof=False绕过；不再以source_timestamp替代source_available_at；拒绝无时区时间；增加严格归档/公众历史重建/代理重建三种显式模式，逐条回执记录消费证据来源；不把归档检查夸大为历史实际消费证明。可选研究fact通过required=False读取，缺失单独进入optional_missing，不伪装成生产必需依赖。
- `tests/test_pit_backtest_engine.py`与`tests/test_replay_context.py`：覆盖事后采集、未来可用时间、naive时间、未来代码、date_only代理、标签隔离、哈希篡改、重复版本、网络访问阻断等。

## 八、尚未完成的关键工作

- U03/U06已接入QTrade历史行情fixture并完成七股T-20至T+20逐日代理回放；该输入源historical_pit_certified=false、historical_available_at=null，故170个唯一截面全部为PROXY_RECONSTRUCTION，不是STRICT_ARCHIVED或PUBLIC_RECONSTRUCTION，也不是历史系统当时真实消费回放。
- 尚未完成点时universe/退市证券/历史ST/历史板块成员的统一快照schema与覆盖门。
- U10/U11/U12/U13已增加各自独立的可选历史证据fact消费路径，并完成七股样本test-mode回放；仍缺原始公告修订版本、社媒原始首发、完整历史板块成员、资金字段供应商原始定义及覆盖七股的连续3/5/10/20日资金序列。仅葫芦娃有一组事后发布的3/5/10日供应商估算，20日缺失。
- 尚未完成成本/滑点/涨跌停成交模型、组合持仓路径、purged walk-forward和样本外统计。
- 进程内网络阻断适用于受信任测试适配器；不受信任代码必须放到OS/容器网络与文件系统沙箱。
- 当前CI通过只证明引擎边界测试通过，不证明历史数据齐备或策略有收益优势。

## 九、接下来执行顺序

P0：
1. 已完成：本分支PIT引擎、ReplayContext、U26 OutcomeLabel测试通过53/53；精确Run 51199828043 / Job 158139771735。
2. 已完成：旧七股Run 51196297580降级为RETROSPECTIVE_EXPLORATION_ONLY；新回放独立标记代理证据，不覆盖旧失败历史。
3. 已完成第一版：QTrade无historical_available_at时统一使用显式PROXY_RECONSTRUCTION；以数据日后下一交易日09:30作为假设可用时间、09:35作为决策截面，禁止伪造同日15:00来源时间。
4. 待完成：构造同一交易日STRICT_ARCHIVED、PUBLIC_RECONSTRUCTION、PROXY_RECONSTRUCTION三模式对照fixture，验证证据级别差异。

P1：
5. 已完成第一版：U03/U06在mode=test下逐日适配；七股各41个交易日窗口、170个唯一截面，U03/U06各170次运行全部success；每个截面单独生成manifest并保存SHA、unit receipt及分箱/硬门结果。
6. 待完成：取得完整点时universe、退市/暂停/ST/历史板块成员后再评估全市场TopN；当前QTrade覆盖集不能做全市场漏选结论。
7. 已完成第一版：U10公告、U11题材/新闻、U12公司背景、U13资金点观察分别映射到各自可选fact，由各单元独立读取并保留自己的history/观察箱；下一步补U01历史板块成员、U11社媒原始首发和U13完整资金序列。
8. U26只消费带证据等级的回测回执，学习结论先作为候选规则，不能自动改写生产策略。

## 十、验收标准

- 任一未来来源、未来代码、事后归档冒充历史已知、无时区、缺失可用时间、未来标签进入特征、重复版本、哈希篡改、实时网络访问，都必须被拒绝或明确降级。
- 相同manifest/代码/参数重复执行得到相同run输入指纹。
- 报告可回读所有被接受/拒绝的证据和原因。
- 任何“严格盲测”必须同时满足：严格归档数据、历史代码版本、点时universe、独立未来标签、完整运行回执；否则按相应证据等级命名，不升级称谓。


## 十一、七股T-20至T+20逐日代理回放（2026-12-23）

### 执行与证据等级

- GitHub Actions Run：51202798407
- Job：158149797015
- 代码SHA：615fea8108fd774eb42ae8a2547d3700622c72de
- 结果：SUCCESS；7组各41个交易日窗口（287个股票—交易日样本），合并为170个唯一数据日；U03和U06各170次mode=test调用，全部success。
- Artifact：17609201220，seven-stock-t20-t20-proxy-replay.zip；SHA256：31fd80d55fc7c32f5c6ef89af3c3dea05d7bc75a5aa6e60b1fb33d8b38f1de69。
- QTrade 2022—2026五个年度分片共5,226,804行，按数据集SHA256SUMS逐文件校验。
- 证据级别：STRICT_ARCHIVED=0、PUBLIC_RECONSTRUCTION=0、PROXY_RECONSTRUCTION=170。每个数据日D的收盘数据仅按显式假设在下一交易日09:30可用，策略决策时间设为下一交易日09:35；没有把D日15:00伪装成来源可用时间。
- 代码模式：current_rules_counterfactual；不是历史代码。每个截面绑定PIT manifest SHA；未来收益只在独立OutcomeLabel计算，不传给U03/U06。
- QTrade只覆盖4,422只证券，点时universe的includes_delisted=false、coverage_complete=false，所有截面full_market_claim_allowed=false。

### 七个锚点截面结果

| 股票 | 锚点数据日 | U03成交额门排名/结果 | U06硬门排名 | 锚点后T+20收盘收益 | T+20窗口MFE/MAE |
|---|---|---|---:|---:|---:|
| 大众交通 600611 | 2024-07-16 | 23 / recommend 77.1 | 10（Top40） | +89.39% | +128.98% / -5.10% |
| 四川长虹 600839 | 2024-08-19 | 11 / raw首次进入 66.0 | 15（Top40） | +1.28% | +13.01% / -2.99% |
| 拓维信息 002261 | 2024-08-23 | 22 / raw首次进入 59.5 | 20（Top40） | +27.22% | +41.30% / -1.02% |
| 常山北明 000158 | 2024-09-18 | 2 / watch 59.7 | 14（Top40） | +152.35% | +195.73% / -2.52% |
| 日出东方 603366 | 2024-11-20 | 57 / recommend 80.0 | 74（不在Top40） | +27.44% | +93.43% / +6.57% |
| 葫芦娃 605199 | 2024-11-26 | 274 / 未进入U03 Top60 | 39（Top40） | +14.23% | +77.18% / -0.35% |
| 九阳股份 002242 | 2025-11-13 | 606 / 未进入U03 Top60 | 35（Top40） | -5.88% | +14.38% / -8.05% |

注：T+20结果以锚点收盘价为基准，未来20根有效交易日K线只用于独立结果评估；未计交易成本、滑点、涨跌停无法成交、组合容量等。MFE/MAE是未来区间最高/最低价相对锚点收盘价的最大有利/不利波动，不是可实现收益。

### 初步发现（仅限当前代理输入与当前规则）

1. U03在大众交通、四川长虹、拓维信息、常山北明、日出东方锚点进入扫描Top60；葫芦娃、九阳股份未进入。U03对四川长虹和拓维信息在锚点日为首次进入raw，不等于candidate/recommend；大众交通、日出东方锚点为recommend；常山北明锚点为watch。
2. U06硬门Top40在大众交通、四川长虹、拓维信息、常山北明、葫芦娃、九阳股份锚点命中；日出东方锚点硬门排名74，未进入Top40。U06分数与分箱未解释/不报告，因为QTrade缺历史换手率和流通市值，填0仅用于让单元测试路径可运行，不能用于评价质量。
3. 常山北明在2024-08-22首次进入U03 Top60，2024-08-27出现candidate；大众交通2024-07-11首次进入U03 Top60，7月15日candidate、7月16日recommend；日出东方2024-11-15首次进入U03 Top60，11月19日recommend。此类提前量只描述当前规则反事实，不能证明历史系统当时扫描/发现。
4. 葫芦娃与九阳股份说明U03成交额Top60存在漏过妖股组的可能，而U06硬门能捕捉其中部分；但U06分数缺字段，不可把硬门命中直接当作高质量妖股识别。
5. 四川长虹T+20仅+1.28%，说明锚点进入U03/U06并不意味着后续持续上涨；七股样本不能代替足够正负样本和样本外验证。

### 尚未闭环

- 这170个截面全部是代理可用时间；不是严格PIT或公众可核验发布时间重建。
- 4,422只覆盖集不等于完整A股历史股票池；缺退市、停牌、ST、历史板块成分的完整逐日成员证据。
- U01历史板块/概念成员、U10完整公告版本、U11舆情首次传播、U12完整历史公司关系、U13 3/5/10/20日资金序列、历史筹码分布尚未覆盖七股。
- 当前仓库的U10/U11/U12/U14/U28证据包主要覆盖前四只；U13只有少量单日资金观察，不能组成多周期资金序列；葫芦娃、日出东方、九阳股份的多单元证据仍缺。
- 尚未建立交易成本/滑点/涨跌停可成交模型、组合持仓路径、purged walk-forward和最终留出集。
- 本次没有修改main、生产状态库、shared_pool、生产schedule或真实交易行为。


## 十二、七股多单元同as_of回放与未来证据隔离（2026-12-23）

### 执行回执

- GitHub Actions Run 51209933444，SUCCESS；最新回执artifact 17611341870。
- 7个目标锚点 + 605199盘后追踪，共8个as_of切片；每个切片七只目标股7/7齐全；U10/U11/U12/U13各自独立调用，共32次test-mode单元运行。
- Artifact：17611341870，seven-stock-multiunit-anchor-replay.zip；报告同时保存各单元本次run_id、coverage、consumed_fact_refs、可选缺失项及UnitStore本地证据行。
- U03/U06仍使用单独的170个唯一as_of代理回放Run 51202798407；其4,422只QTrade覆盖集不能证明完整A股历史股票池。

### 单元输入/状态

- U10读取historical_bulletins：七股中按as_of可用的公告证据为2—5只；缺少匹配原文的股票保持missing，任一公告源失败则状态partial。
- U11读取historical_theme_evidence：只把可核验新闻/题材证据写入history sidecar，不把新闻等同历史板块成分或社媒热度；没有历史boards_concept/boards_industry，故不生成板块分数，状态partial/insufficient_data。
- U12读取historical_company_profile：公司报告/业务背景进入history sidecar；QTrade历史nmc、PE、PB缺失时状态partial，不把无风险标记解释为无风险。
- U13读取historical_fund_flow：历史供应商/龙虎榜点观察单独写入history sidecar，不自动混入实时排名；历史分钟数据缺失、turnover/nmc缺失时状态partial。单元不会把成交额或价格变化冒充主力净流入。
- 所有写入只发生在各单元state.test.sqlite；不写生产state.sqlite、不发布shared_pool、不修改生产schedule。

### 未来证据排除检查

9/9自动检查通过：
1. 葫芦娃11-30风险公告未回填至11-27锚点，12-02 09:35追踪时可见。
2. 葫芦娃12-02 09:32题材/市场复盘未回填至11-27，12-02 09:35追踪时可见。
3. 葫芦娃12-02 09:32供应商资金流估算未回填至11-27，12-02 09:35追踪时可见。
4. 日出东方11-20 18:08:16超充主题/公司反证仅在11-21 09:35可用。
5. 日出东方龙虎榜首次发布时间未知，按首次核验日排除于2024-11-21截面。
6. 九阳股份11-14 17:32:38龙虎榜晚于11-14 09:35决策时点，未进入该截面。

葫芦娃盘后追踪中，U13读取到供应商口径3/5/10日估算净流入分别为8312.96/15150.41/14706.95万元，20日缺失；这些数值只在12-02 09:35之后可用，不是11-26锚点的已知信息。供应商分类不代表真实账户身份或全市场净流入。

### 结果边界

- 32次单元运行全部完成，但U10/U11/U12/U13均为partial或insufficient_data是预期结果，说明缺失证据没有被补0或伪装完整。
- U10/U13的排序范围严格限定为七股样本，不能解释为全市场TopN；U03/U06另有4,422只QTrade覆盖集代理结果。
- 当前代码test-mode消费公开历史证据，不证明小艺在历史时点真实采集/消费；所有QTrade行情仍为PROXY_RECONSTRUCTION。
- 尚未完成U01历史板块成员、完整U11社媒首发、U13连续3/5/10/20资金序列、U14点时全市场/退市证券、U28三只新增样本、交易成本/滑点/涨跌停成交模型、purged walk-forward和最终留出集。
- PR #38保持Draft/open/未合并main；没有修改生产调度、生产状态库或真实交易行为。


## 十三、延迟入场代理与OutcomeLabel面板（2026-12-23）

### 修复原因
旧forward_outcomes用数据日D收盘价作为入场，但策略as_of是下一交易日09:35；entry早于decision，不能当可执行交易收益。该问题未污染策略特征输入，但会高估/低估实际可执行收益，因此旧收益数字不再引用。

### 新口径
- 信号：D日收盘数据按代理假设在D+1 09:30可用，策略as_of=D+1 09:35。
- 入场：缺少09:35分钟成交数据时，以D+1收盘价作为延迟入场代理；不宣称它是09:35成交价。
- T+1/T+3/T+5/T+10/T+20：从入场日后的下一交易日收盘开始计算。
- outcome_start/outcome_end明确为Asia/Shanghai交易日15:00；label_available_at为结果结束后的下一交易日09:30。
- 结果标签与策略特征完全分离；标签只进入独立proxy_outcome_labels.jsonl，不写validated OutcomeLabel ledger，不进入U26。

### 重跑回执
- Run 51208775853 SUCCESS；代码SHA 0669108a084e3bce24cf14f14cc78cec048a1b8e；170个唯一as_of、287个股票—交易日样本，U03/U06各170次mode=test均success。
- 生成1,435条PROXY_RECONSTRUCTION标签：T+1/T+3/T+5/T+10/T+20各287条；PIT时间校验1,435 accepted、0 rejected；evaluation_as_of=2026-11-20T23:59:59+08:00。
- Artifact 17611770304，含seven_stock_t20_t20_proxy_replay.json与proxy_outcome_labels.jsonl。
- PIT CI Run 51209768053 SUCCESS（68项分组测试）；U28 isolated tests Run 51209768209 SUCCESS（107/107）。

### 七股锚点结果

| 股票 | 锚点数据日 | U03金额门/箱体 | U06硬门排名 | T+3 | T+5 | T+10 | T+20 |
|---|---|---|---:|---:|---:|---:|---:|
| 大众交通 | 2024-07-16 | 23 / recommend 77.1 | 10 | +25.82% | +45.70% | +103.48% | +91.60% |
| 四川长虹 | 2024-08-19 | 11 / raw 66.0 | 15 | +4.13% | +2.07% | +9.30% | +1.45% |
| 拓维信息 | 2024-08-23 | 22 / raw 59.5 | 20 | -0.27% | -1.06% | +0.62% | +28.27% |
| 常山北明 | 2024-09-18 | 2 / watch 59.7 | 14 | +12.38% | +26.41% | +75.03% | +159.37% |
| 日出东方 | 2024-11-20 | 57 / recommend 80.0 | 74（未进Top40） | +27.62% | +51.49% | +32.82% | +18.21% |
| 葫芦娃 | 2024-11-26 | 274 / 无U03箱体 | 39 | +33.10% | +61.08% | +22.02% | -0.13% |
| 九阳股份 | 2025-11-13 | 606 / 无U03箱体 | 35 | -11.42% | -15.61% | -14.13% | -15.20% |

这些是延迟收盘入场代理下的价格路径，不是策略净值/胜率；未计交易成本、滑点、涨跌停成交、仓位与止损。U06历史换手率/流通市值缺失，硬门排名不等于资金评分；U03成交额排名不等于主力净流入。要测实际09:35入场必须补分钟级价格数据。


## 十四、Qlib第二数据集七股价格路径复核（2026-12-23）

- Qlib导出Run 51220086566 SUCCESS，Artifact 17616250194；7只目标股各42根日线（T-20至T+21），合计294根；ZIP SHA256 3ae548fa13b810a0d186df6867968acfe7c21e9fb615ae3eacf3c99d8087bfa8，JSON SHA256 1b6a52142e5e28e033fe0cbcace90447ce1eacfdbdd4476392b3ce226683d26d。
- 与QTrade七股回放Run 51208775853 / Artifact 17611770304逐一对齐信号日、D+1收盘延迟入场及入场后T+1/T+3/T+5/T+10/T+20。共35组；收盘收益、MFE、MAE在保留两位小数后全部一致（最大绝对差0.00个百分点）。
- 3个重叠锚点（大众交通、拓维信息、四川长虹）OHLC、成交量、成交额、前收盘交叉核验匹配；其余四股无QTrade锚点原始字段对照，但有完整42根价格路径与QTrade outcome labels对齐。
- 首轮Qlib 41根窗口不够支持延迟入场T+20，已按E-64修订为42根并加断言；首轮Artifact 17616180553不用于T+20。
- **边界**：两套数据集的上游独立性未审计，故称价格路径一致性而非独立源证明；Qlib source_available_at未知，仍为PROXY_RECONSTRUCTION；没有证明小艺当时采集/消费；七股价格导出不替代全市场U03/U06扫描；财务PIT修订顺序未完成审计，不进入U12评分。


## 十五、U06历史换手率/股本字段缺口（2026-12-23）

- Qlib导出Run 51220692028 / Artifact 17616346297确认：7只目标股均有circ_mv、total_mv，但turnover_rate、turnover_rate_f、float_share、free_share四字段均缺失。
- 官方Tushare daily_basic文档（https://tushare.pro/document/2?doc_id=32）给出：circ_mv单位万元；float_share/free_share单位万股；turnover_rate与turnover_rate_f分别按流通股和自由流通股计算；更新窗口15:00—17:00。该文档说明字段语义/单位，不证明Qlib归档包含这些字段或历史item级可用时间。
- U06需要的nmc可使用circ_mv（万元）；turnover仍UNKNOWN。不得用成交额/市值或volume/circ_mv伪造换手率。未补到可靠换手字段前，U06只报告硬门排名，不把部分分数当完整分数。
- 后续优先验证另一个历史日线/每日指标来源，或通过授权数据源补齐daily_basic；严格区分公开重建与当时真实归档。


## 十六、AkShare历史换手率与U13 002467量价记录交叉核验（2026-12-23）

- AkShare Run 51222117371 SUCCESS；Artifact 17616512749；7只目标股各42根，共294根，换手率全部非空；JSON SHA256 6f12fb0e1b584813955edb3434a8a17d0a98a655723f1ee8182b4137570ae20f。
- Qlib/AkShare 7只目标股日期42/42对齐；OHLC、成交量原始值×100、成交额全部匹配；AkShare与QTrade的T+1/T+3/T+5/T+10/T+20共35组收盘收益、MFE、MAE两位小数全部一致。
- 7只锚点换手率：600611 27.11%、002261 9.22%、600839 7.60%、000158 22.20%、603366 21.87%、605199 3.67%、002242 3.85%。Qlib circ_mv按Tushare字段定义为万元口径，可作为U06 nmc目标字段。
- 002467在2026-12-21的AkShare换手率38.04%与U13实际回执38.04068%差0.00068个百分点；成交额差0.03元；涨幅差0.002个百分点（AkShare仅两位小数显示）。U13当日量价代理字段得到外部高度一致性核验，但主力净流入/龙虎榜仍缺。
- **不夸大**：7只目标股的换手率补齐不等于4,422只/5,490只全市场覆盖；当前只能做target-only U06诊断，不能报告全市场U06分数/排名。数据仍为PROXY_RECONSTRUCTION。


## 十七、U06七股条件评分诊断（2026-12-23）

- Run 51222872409 SUCCESS；Artifact 17616557279；JSON SHA256 2f689d47330a0143c46348e6876c814b3418f1bd64c932f9737822e5cea61942。
- 先用QTrade 4,422证券代理全市场硬门排名（change_pct/amount筛选与排序、Top40），仅对rank<=40目标执行U06DemonRadar.analyze；U06代码直接在mode=test下调用，不执行UnitBase.run，不写状态库。
- 6/7目标通过Top40门并获得条件分数：大众交通79.9 recommend（rank10）；拓维信息49.6 watch（rank20）；四川长虹47.1 watch（rank15）；常山北明71.6 recommend（rank14）；葫芦娃43.0 watch（rank39）；九阳股份39.7 pending（rank35）。
- 日出东方rank74，未进入Top40，明确不评分。首轮单股隔离时得到的76.2 recommend是移除上游门后的假设结果，按E-71降级，不作为实际U06输出。
- **边界**：该诊断使用实际U06 analyze评分逻辑，但每次只传单个目标行，rank来自QTrade 4,422证券代理全市场；不是UnitBase完整运行，也不是全市场U06分数排名。仍属PROXY_RECONSTRUCTION。


## 十八、U28真实单元接入共享PIT适配器（2026-12-23）

- 新增 `tests/test_u28_pit_adapter.py`，不使用替身策略单元，而是实例化现有 `U28PreLayout(mode=test)`，通过 `PITBacktestEngine.prepare` 和 `run_unit_with_pit` 完成适配器调用。
- 输入为一条as_of前来源可用的合成 `market_all` 事实；`max_scan=0`、`broad_kline_budget=0`，只验证U28的全市场快照写入和私有test状态，不调用实时K线源。
- 验证了U28回执unit_id/mode/status、冻结as_of、网络关闭、证据模式、非历史真实消费声明及test Store回读。
- PIT CI Run 51228466088 SUCCESS；PR validation Run 51228472695 SUCCESS；U28 isolated suite Run 51228472701 SUCCESS（108/108）。
- 首轮失败Run 51228373882为测试临时目录未创建，修复夹具后通过；不是U28生产代码故障。
- 该项仅是接口联通和隔离测试，不代表U28历史盲测、全市场覆盖、生产运行或策略有效性已完成。下一步必须提供带时间证据的历史market_all快照和逐日K线/观察事件，按STRICT_ARCHIVED、PUBLIC_RECONSTRUCTION、PROXY_RECONSTRUCTION分级回放。

### U05/U06跨单元复用验证补充

- 在同一测试文件中新增U05Ecosystem与U06DemonRadar独立调用共享PIT adapter的回归；每个单元分别生成参数SHA匹配的manifest，独立运行自己的mode=test状态库。
- 两单元均消费同一as_of market_all事实，但各自输出、回执和test store独立；确认回放不发布shared_pool且不允许实时网络。
- PIT push Run 51229044135 SUCCESS；PR validation Run 51229051618 SUCCESS；U28 isolated suite Run 51229051537 SUCCESS（109/109）。
- 当前已验证U05、U06、U28三个真实业务单元复用同一adapter接口；U01/U02/U03/U04/U07及其他单元仍需逐一补适配输入和独立测试，不能由三个样本推断全单元均已接入。


### U01/U02/U03 adapter接入验证（2026-12-23）

- U01Leader与U02SecondLeader通过PIT manifest分别消费market_all、boards_concept、boards_industry及带时间元数据的板块成员/K线source fixtures；两单元各自独立mode=test运行。
- U03OldLeader通过PIT manifest分别消费market_all与历史K线source fixture；验证真实U03 UnitBase运行、来源fixture消费、网络阻断和test状态隔离。
- PIT push Run 51229571944 SUCCESS；PR validation Run 51229579144 SUCCESS；U28 isolated suite Run 51229579179 SUCCESS（111/111）。
- 当前明确通过adapter合成接入测试的业务单元：U01、U02、U03、U05、U06、U28。U04、U07及其他单元未据此宣称已接入。
- **迁移缺口**：现有七股U03/U06历史回放脚本仍直接构造ReplayContext，尚未统一调用PITBacktestEngine.prepare与run_unit_with_pit。必须把脚本输入转为EvidenceRecord/manifest后再运行，避免测试入口与正式研究脚本走两套时间证据门。
