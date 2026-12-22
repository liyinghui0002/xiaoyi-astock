# PIT回测机制单元：严格点时证据、反事实重建与自学习隔离

- 建立日期：2026-12-23
- 所属：小艺A股系统自学习研究路径（U26可读取结果）
- 定位：独立研究机制，不注册为U29，不加入U01–U28调度，不拥有选股/交易决策权
- 当前版本：research.pit_backtest v0.4
- 状态：基础证据门、代码时点门、标签隔离、网络阻断与回归测试已实现；策略单元适配、历史数据归档、全市场幸存者偏差控制和完整样本外验证仍在建设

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
- `core/replay.py`：禁止`require_collected_by_asof=False`绕过；不再以source_timestamp替代source_available_at；拒绝无时区时间；增加严格归档/公众历史重建/代理重建三种显式模式，逐条回执记录消费证据来源；不把归档检查夸大为历史实际消费证明。
- `tests/test_pit_backtest_engine.py`与`tests/test_replay_context.py`：覆盖事后采集、未来可用时间、naive时间、未来代码、date_only代理、标签隔离、哈希篡改、重复版本、网络访问阻断等。

## 八、尚未完成的关键工作

- 通用UnitBase适配器已由独立fixture单元验证；U03/U06的真实历史数据包、精确K线source fixture和全市场universe尚未接入，尚未进行真实七股严格/公众历史逐日重放。
- 尚未完成点时universe/退市证券/历史ST/历史板块成员的统一快照schema与覆盖门。
- 尚未接入原始公告修订版本、舆情首次发布时间、资金字段供应商原始定义和3/5/10/20日资金窗口。
- 尚未完成成本/滑点/涨跌停成交模型、组合持仓路径、purged walk-forward和样本外统计。
- 进程内网络阻断适用于受信任测试适配器；不受信任代码必须放到OS/容器网络与文件系统沙箱。
- 当前CI通过只证明引擎边界测试通过，不证明历史数据齐备或策略有收益优势。

## 九、接下来执行顺序

P0：
1. 先跑本分支PIT引擎与ReplayContext安全测试，修复全部失败。
2. 将七股QTrade结果在研究档案中明确降级为事后探索，不再列为盲测成绩。
3. 为历史行情建立source availability分级：真实源端时间、可核验官方发布时间、保守下一交易时段代理、未知；不能统一写收盘15:00。
4. 先选一个交易日构造STRICT_ARCHIVED、PUBLIC_RECONSTRUCTION、PROXY_RECONSTRUCTION三种对照fixture，证明三种模式输出不同证据等级。

P1：
5. 将U03、U06作为首批适配器，保留原参数/原代码SHA和逐级漏斗输出；每个as_of单独生成manifest。
6. 取得完整点时universe后再评估TopN；缺历史全市场数据时只做目标股单股研究，不做全市场漏选结论。
7. 接入U01板块成员、U10公告、U11题材舆情、U13资金和U12公司事实时，均按同一时间契约各自留证。
8. U26只消费带证据等级的回测回执，学习结论先作为候选规则，不能自动改写生产策略。

## 十、验收标准

- 任一未来来源、未来代码、事后归档冒充历史已知、无时区、缺失可用时间、未来标签进入特征、重复版本、哈希篡改、实时网络访问，都必须被拒绝或明确降级。
- 相同manifest/代码/参数重复执行得到相同run输入指纹。
- 报告可回读所有被接受/拒绝的证据和原因。
- 任何“严格盲测”必须同时满足：严格归档数据、历史代码版本、点时universe、独立未来标签、完整运行回执；否则按相应证据等级命名，不升级称谓。
