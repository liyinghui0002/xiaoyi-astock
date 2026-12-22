# GPT旧A股小单元与小艺27单元对照及可吸收能力（2026-12-22）

## 0. 目的与仓库边界

本文件只把旧GPT A股仓库 `liyinghui0002/a-share-independent-system` 作为历史能力参考，不把它重新设为建设底座，不从旧仓库向小艺复制整套架构。

- 当前建设底座：`liyinghui0002/xiaoyi-astock`。
- 当前记录所在隔离分支：`gpt/p0-fact-lineage-20261222`，Draft PR #31；未合并、未改小艺main。
- 旧GPT代码参考：`a-share-independent-system` 的历史实现及 `gpt/ashare-p82-candidate-t71-multihorizon-t72-20261220` 参考分支。该分支的功能存在不等于已进入旧仓main，更不等于已在小艺上线。
- 小艺当前代码盘点：main 的 `units/` 有 U01–U27 共27个独立单元文件；本文件对比的是代码职责与已有能力，不把“文件存在”写成全部功能已经完整验收。

## 1. 总结结论

旧GPT系统最值得吸收的不是更多策略名称，而是五类深化能力：

1. **早期观察样本到Candidate-T的宽入口**：不只把最终合格候选交给T观察，低位、洗盘、老龙头、曲线等早期观察样本也能持续跟踪。
2. **T观察的多周期与结果回标**：5分钟/30分钟结构、日/周/月多周期观察、下一根/后续多根bar结果回标；不把研究路径冒充成交/P&L。
3. **事件与关系的生命周期**：题材/公司关系、事件线索、核验、状态变化和历史版本可追溯。
4. **漏选与失败样本反向学习**：不仅复盘推荐成功，也记录漏选、误报、数据缺口、策略未发现的好曲线。
5. **点时证据和来源口径**：source trust、freshness、available_at、point-in-time replay、walk-forward防未来数据泄漏。

小艺已经有相当多对应基础，尤其五策略、Candidate-T/Position-T、妖股雷达、遗漏扫描、公告、舆情、风险、资金、行情、盘前至盘后观察、复盘和学习等27个单元。下一步是补深层证据链和入口，不是重复造同名单元。

## 2. 旧GPT单元/能力与小艺当前27单元对照

| 旧GPT能力/模块 | 小艺对应单元 | 当前对照判断 | 可吸收的增量 |
|---|---|---|---|
| Leader独立引擎、相对强度/量能/板块/催化证据 | U01 龙头 | 已有独立龙头策略和K线特征基础 | 增加策略输入证据覆盖报告、关系边证据与点时版本引用；不增加统一总分否决 |
| Catch-up/补涨、龙头扩散与产业链关系 | U02 补涨/替补龙 | 已有补涨候选识别 | 吸收 source-backed relation graph 和 leader-linkage证据；关系缺失时保留普通候选并标“关系未知”，不因此阻断 |
| Legacy Leader Revival、历史身份与曲线恢复 | U03 老龙头复活 | 已有历史涨幅/回撤/均线等形态筛查 | 增加历史身份注册表、曾用名/历史题材和复活事件链；档案未命中仍保留形态观察 |
| Latent Setup、低位结构/洗盘/局部拐点 | U04 潜伏 | 已有低位箱体、波动、量能和均线特征 | 吸收低位资金异动、吸收/承接、缩量洗盘等多类独立证据，不要求所有长周期共振先出现 |
| Market Ecology、情绪周期、题材扩散和市场风格 | U05 市场生态 | 已有涨跌家数、涨跌停、情绪阶段等生态判断 | 吸收market regime多维拆分和point-in-time replay；环境只调整观察优先级，不给策略否决权 |
| Demon Radar、非传统题材/游资/热梗 | U06 妖股雷达 + U11题材舆情 | 已有行情异动与名称联想线索；U11已有板块代理热度，社媒核验仍需深化 | 吸收social attention intake、topic attention pipeline、事件传播和核验状态；传闻始终单列为lead |
| Missed Curve / omission audit | U07 遗漏对照体/曲线美 | v2.1.1已修正：只有五套同日策略输出全部fresh才确认遗漏；输出覆盖不完整时保留unknown研究样本 | 后续补充更细漏选原因分类、点时决策快照和成熟跨日曲线回标；不能把缺失/过期策略输出误报为确认遗漏 |
| Position-T Engine | U08 Position-T | 已有独立持仓路径与分时观察基础 | 吸收5m/30m来源校准、持仓快照diff、T状态机、多周期T；只影响对应持仓标的的T状态，不锁其他单元 |
| Candidate-T Engine / early-pool handoff | U09 Candidate-T | 已有非持仓候选订阅和独立观察 | 优先吸收早期观察池宽入口、候选来源链、next-bar结果标签；不能只消费最终qualified样本 |
| Company/event/news intake | U10 公告情报 | v2.0.1公告抓取/分类/稳定event_id与event_version；date-only精度；同版本跨轮次保留最早available_at并更新observed_at | 后续补公告正文核验、主体历史映射和跨源事件关联；列表项仍为unverified_listing，date-only不升级为完整时间戳；单源不可用只记录缺口 |
| Topic/social/event graph | U11 题材/产业链/舆情 | v2.0.1板块热度代理；同日U10公告与板块领涨股精确代码关联，保留事件版本/核验状态/输出引用；不扩大为产业链事实 | 后续补官方产业链映射、社媒讨论和传闻传播链；领涨股公告不能泛化成整个板块事件，未经核验线索不可升级为事实 |
| Company risk & capital exit | U12 风险档案 | v2.0.3风险快照+同日监管/股权公告独立观察箱；本地标准watch箱持久化、report可回读，公开payload为announcement_watch | 后续补历史诉讼/监管/曾用名档案；公告列表不等于监管事实核验，风险只提示，不扣策略分、不自动黑名单 |
| Capital behavior / source agreement | U13 资金行为 | 已有成交额、换手、分时均价偏离等代理指标 | 吸收多源资金证据分层、来源独立性、资金行为持续性/承接/吸收；严禁把代理指标写成真实主力净流入 |
| Data adapters / capture gateway / market context | U14 行情采集 | 已有全市场、指数、板块事实采集和分页修复 | 吸收typed capture receipts、source trust、schema drift、市场广度覆盖和统一事实消费版本；当前P0 fact lineage优先完成 |
| Multi-horizon T | U08/U09 + U18/U20/U21 | 当前小艺单元分时观察为主，多周期T深度待专项核实 | 吸收1d/1w/1M观察层，与5m/30m日内T分开保存，不混为同一交易信号 |
| Overnight/external context | U15 盘前外部市场回顾 | 已有盘前外部环境职责 | 吸收外部市场上下文的来源/时间/影响范围标签；只做背景，不作为所有策略入口门槛 |
| Prewarm candidate and announcement context | U16 交易日预热 | 已有候选预热与关键价位准备 | 吸收预热结果的快照版本、候选来源和公告引用；预热失败不影响独立选股单元 |
| Auction snapshot | U17 集合竞价 | 已有竞价窗口判断和候选竞价观察 | 吸收竞价快照与盘前候选版本关联；错过竞价窗口只标skipped，不影响其他周期 |
| Intraday anomaly scan | U18 盘中扫描 | 已有实时/盘后回放分流和量价异动扫描 | 吸收短窗口tick压力/吸收线索及source family标记；异常源失败只影响该项证据 |
| Independent second check | U19 二次复核 | 已有独立复核，不覆盖原策略结论 | 吸收独立证据差异报告、复核来源独立性；复核结果只附加确认/存疑，不否决原结论 |
| Afternoon capital return | U20 午后观察 | 已有午后量能占比和价格重心观察 | 吸收按时段切片的量价/资金变化序列和可回放快照 |
| Tail-session structure | U21 尾盘观察 | 已有尾盘职责 | 吸收收盘竞价边界、尾盘量价证据和次日待验证事件链 |
| Close archive / event journal | U22 收盘归档 | 已有收盘事实与单元输出归档 | 吸收append-only event journal、每个策略独立生命周期、回放指针 |
| Daily review | U23 每日复盘 | 已有日复盘 | 增加漏选、误报、未触发、数据缺口与策略版本分组，而非只复盘推荐结果 |
| Weekly review | U24 每周复盘 | 已有周复盘 | 增加walk-forward分段表现、市场环境分层与错误复发对照 |
| Monthly review | U25 月度复盘 | 已有月度复盘 | 吸收evidence decay视图、策略版本对比、样本覆盖率和置信区间，不把指标报告变成准入门槛 |
| Self-learning / case loop | U26 A股系统学习 | 已有独立学习单元 | 吸收学习案例沙箱、提案与验证记录、版本前后对照；学习只提出改进，不自动改策略/阻断运行 |
| Reporting / notification | U27 展示通知 | 已有推荐展示和通知职责 | 吸收多通道独立回执、幂等事件ID和“API accepted不等于手机送达”的状态口径 |

## 3. 旧GPT系统最有价值的跨单元模块

以下不是新的中央调度器，而是可以被单元按需调用的独立工具/证据能力：

### 3.1 Evidence / Event / Relation
- `event_graph`、`event_intake`、`event_lifecycle`：事件有稳定身份、状态版本、来源、原始证据和历史转换。
- `relation_producer`：将官方公司/行业关系变成可追溯关系边；关系缺失是未知，不应使策略退出。
- `strategy_lifecycle`、`pool_runtime`、`candidate_pool_catalog`：观察池按(strategy_id, pool_id, symbol)独立维护进入、停留、降级、退出和重新进入事件。
- `research_journal`：把候选T观察、T反馈、事件和策略观察作为追加式样本保存，不覆盖原判断。

### 3.2 T观察与结果反馈
- `t_data_pipeline` / `t_freshness_policy`：把原始分钟数据、标准bar、来源校准和数据新鲜度拆开。
- `multi_horizon_t_engine`：1d/1w/1M观察与日内5m/30m观察分层。
- `candidate_t_outcomes`：用观察时间之后的连续bar生成next-1/3/6-bar路径标签；标签是价格路径研究，不是假成交或收益。
- `holdings_snapshot_diff`：只指出哪些持仓标的需要重新评估，不清除历史T记录。

### 3.3 反向学习与质量视图
- `missed_curve_audit`：将“策略没选中但后来走出好曲线”的样本按当时可得信息回溯；区分未进入候选、候选上限、策略未达标、数据缺失、关系图缺口和扫描范围缺口。
- `regime_replay` / `validation_replay` / `walk_forward_purging`：检查历史时点是否只使用当时已可得信息，减少未来函数与样本泄漏。
- `evidence_decay` / `evidence_decay_view`：显示证据随时间老化，不直接替策略改分。
- `source_trust` / `provider_drift` / `data_contracts`：记录源的家族、字段口径、覆盖、时间戳、漂移和历史故障。

## 4. 必须避免的旧系统门禁化倾向

旧代码中有一些严格校验适合保护“某个结论是否可升级为高可信结论”，但不适合成为整个单元或整个系统的启动条件。移植时统一改成以下原则：

1. **局部质量，不全局阻断**：一个源缺失，只把依赖该源的字段标为missing/unknown；其余来源、策略和单元继续工作。
2. **分层保留，不因未达高等级而丢样本**：verified / corroborated / provisional / unverified lead / unknown分别保存。未达verified不等于删除或不展示。
3. **风险提示不否决策略**：公司风险、指数环境、来源冲突和复核存疑并列呈现；不暗扣分、不自动黑名单、不阻止策略输出。
4. **freshness未知不停止采集**：T信号相关字段可标freshness_unknown，但原始行情、历史回放、非T选股、其他股票仍继续。
5. **日历未知只影响时间敏感动作**：未知交易日时不执行依赖“当前交易时段”的T观察；行情采集、历史测试、公告整理、学习和文档工作照常。
6. **关系缺失不等于候选失败**：产业链/题材关系没有核验时保留普通候选，并标relation_unknown。
7. **Candidate-T入口不只接最终合格样本**：早期潜伏、洗盘、老龙头和曲线观察样本进入research observation；是否形成较高等级T观察另记，不以高门槛阻断样本留存。
8. **漏选记录先留痕后核验**：疑似漏选先写入unverified review queue，后续有足够点时结果才升级为verified missed curve；不能因尚未达到完整证据要求而不记录。
9. **测试分级而非开发总闸**：单测、模块测试、集成测试、生产实跑分别记录；某项生产验收未完成，不阻止不依赖它的其他单元建设。
10. **学习提案不自动变更生产规则**：U26可提出、回放、比较和建议；策略版本变更独立记录，不让学习单元成为运行许可控制器。

## 5. 复核后的建议吸收顺序（2026-12-22）

| 优先级 | 增量 | 对应单元 | 做法 | 不作为门禁的边界 |
|---|---|---|---|---|
| P0（并行观察，非门禁） | 生产分组调度连续性与单元独立性 | U01–U27 / deployment | 现有8个时段组+watchdog已首次跑通afterhours；逐组观察多个交易日的准时性、状态恢复与独立回执 | 不要求27个单元同轮成功；单元失败不得阻断其他单元；不建设中央策略调度 |
| P1-1 | 多源资金证据与来源独立性 | U13 | 在现有成交额/换手/均价偏离代理之外，按可选适配器接入THS/Eastmoney候选来源；记录source_family、field_semantics、data_date、source_time_precision、coverage与失败原因 | provider estimate与activity proxy分开；来源未验证不称真实主力净流入；缺源不阻断U13；不改评分/推荐阈值 |
| P1-2 | 事件/公司/题材关系生命周期 | U10/U11/U12/U01/U02/U03 | 保存事件线索、主体、关系边、发布时间/可用时间/生效时间、核验状态和版本历史 | 关系缺失只标unknown；不阻断候选或其他单元 |
| P1-3 | T观察结果路径 | U08/U09/U18/U20/U21 | 保留已完成的5m/30m候选bar，继续补跨运行1/3/6分钟结果回标，并将日/周/月观察与日内T分开 | 研究标签不等于成交、胜率或P&L；不依赖真实持仓才能保留非持仓候选 |
| P2 | 社媒、热梗与传闻核验 | U06/U11 | 增加社媒线索、传播链、原始出处和核验状态 | 传闻保持lead，不升级为事实 |
| P2 | 历史身份与风险时间线 | U03/U10/U12 | 补曾用名、历史题材、诉讼/监管/处罚事件和as-of状态 | 历史资料不完整时保留unknown，不伪造完整覆盖 |
| P2 | 漏选归因与点时回放 | U07/U23–U26 | 对疑似漏选分类、保留决策快照、跨日回标和walk-forward | 未核验样本先进入研究箱，不以缺样本否定功能 |
| P2（后置） | 单元级cron拆分 | deployment | 在分组触发连续稳定后，按真实时段把触发器拆细到单元；继续复用单元自身锁/状态/回执 | 不以拆cron为由引入中央策略调度或全局门禁 |

## 6. 当前执行顺序

1. **先做U13多源资金证据**：审查THS/Eastmoney适配器的字段定义、来源家族、交易日、时间精度、覆盖率和限流行为；先做可选采集与证据分箱，代理路径继续工作。
2. **再做事件/关系生命周期**：为U01/U02/U03/U10/U11/U12提供可追溯的公司、题材、公告和风险关系；所有关系作为可选旁证。
3. **继续积累T与漏选结果**：U09的前瞻标签、U07跨日漏选依赖生产持久化和后续交易日样本；不能用隔离空库的0计数宣称失败，也不能用合成样本宣称真实命中。
4. **并行观察分组schedule**：当前是8个时段组+watchdog，已证明afterhours首次自动触发；继续观察各组，不提前建设中央调度。每单元cron拆分后置。
5. 所有增量继续隔离分支、最小差异、局部测试和回读；不调整原策略评分/推荐阈值，不合并PR #31，不改main。

## 7. 证据边界

- 小艺main的U01–U27文件名和职责已通过GitHub仓库树及对应源码抽查确认；上一轮Runner证据显示27个单元有实现文件，但一次watchdog实际执行的是17个单元，不能说27个同轮全成功。
- 旧GPT参考分支存在325个文件，包含策略引擎、T引擎、事件/关系、风险、回放、学习和测试模块；该参考分支不是小艺代码，也不是旧GPT main自动上线的证明。
- 本次比较是功能与代码结构对照，不代表每个旧模块均通过当前环境重新运行。


## 8. 2026-12-22 16:20后实际落地状态回写

本节更新第2/5/6节中优先增量的实际状态，避免把“建议吸收”长期留在待办栏而不回写。

| 旧GPT增量能力 | 小艺实际落地状态（隔离分支） | 尚未完成 |
|---|---|---|
| U07遗漏审计纳入watch及准确比较策略范围 | 已改为只比较U01/U02/U03/U04/U06的recommend/candidate/watch；排除U09/U18下游输出；只消费与market_all同data_date的策略输出；保存来源箱引用 | 疑似漏选的跨日结果回标、原因分类和点时历史仍待做 |
| Candidate-T早期观察宽入口 | U09已消费六个订阅单元的watch/candidate/recommend；未达当日T涨幅/成交额/振幅条件的watch保留为not_eligible_yet；不调用分钟源、不评分、不升候选/推荐；过期上游输出不混入当前行情 | 跨运行next-1/3/6分钟bar结果回标、5m/30m标准bar、多周期观察仍待做 |
| 多策略来源关系 | U09保留同一symbol的全部source_refs，主归属优先recommend/candidate | 正式事件/公司/题材关系图与版本生命周期仍待做 |
| 用户简报可见性 | U27已专门展示U09早期观察与已进入日内T评估两类数量和原因 | 真实生产推送送达回执仍按通知渠道单独核验 |

本轮代码与测试均位于gpt/p0-fact-lineage-20261222 / Draft PR #31；没有修改main、没有合并PR。U09专项CI已通过；全市场Runner待回执；U27展示隔离Runner已通过，U07专项归因由fact-lineage CI覆盖。


### 验证状态回写（2026-12-22 16:30）

- U09早期研究入口、同日上游数据日期校验、source_refs及U27简报展示：专项CI 51010941948、51010949824 Success；U27隔离展示Runner 51010630362 Success。
- U07只比较五套策略并纳入watch、排除下游输出、排除过期上游结果：专项CI 51010941948、51010949824 Success。
- 全市场真实行情联合Runner 51010895285仍在执行，不能用专项CI或U27单元Runner代替全链路验收。


## 9. 2026-12-22 17:00后实跑证据回写

### 9.1 当前对照表的状态校准

- 本表是旧GPT能力与小艺U01–U27的逐项对照，不是早期七单元验收表；小艺仍是当前建设底座，旧GPT仓库只提供历史能力参照。
- 当前运行时代码/测试基线head为`265ac62b100b3d8666e1a4ac089811bbf4580c0f`，Draft PR #31未合并；此后提交仅同步文档，未改运行时代码或测试逻辑。主分支生产schedule运行与隔离分支全市场Runner必须分开统计。

### 9.2 对照能力的实证

| 旧GPT能力组 | 小艺当前证据 | 当前判断 |
|---|---|---|
| 五策略与遗漏审计 | U01/U02/U03/U04/U06五策略独立输出；U07按五策略公开箱做遗漏比较，排除U09/U18下游观察 | 业务框架已接通；真实跨日漏选改善率仍待积累 |
| 早期观察池→Candidate-T | U09六源订阅，隔离Runner输入82、T评估10、research watch 16；当前代码含跨运行回标逻辑与合成测试 | 入口已落地；真实成熟回标事件仍待生产连续运行 |
| 5m/30m T结构 | U09共享bar 10/10标的，5m 100条、30m 60条，版本与market_all匹配 | 候选级bar已验证；不代表全市场分钟覆盖 |
| Position-T / Candidate-T | U08私有持仓路径独立；U09不依赖是否持仓 | 双路径职责已区分；U08真实用户持仓不进入公共Runner |
| U18共享bar可选复用 | 生产intraday顺序U09先于U18；有效bar复用与逐标的fallback有专项CLI测试 | 保持现有顺序；全市场隔离组先跑U18是为验证fallback，不是生产缺陷 |
| 事实与输出来源追踪 | 全市场Runner 25/25发布输出谱系通过、110条消费引用、单一market_all版本 | P0数据血缘已具备机器审计 |
| 复盘与学习 | 主分支schedule Run 51028842698中U23/U26成功；U26累计15案例，success5/fail1/pending9 | 学习闭环开始出现真实成熟样本，但仍需多交易日观察 |

### 9.3 17:00后运行证据

- 主分支自动schedule Run `51028842698`：18:01 watchdog自动识别afterhours并执行U14/U22/U23/U26/U27，5/5成功；U14 5,582只、56/56页、对账差0。
- 生产状态回传runtime-data commit `e1d0ee16fed89810f5a8c2a0cbaa56015fc497de`，112文件/6.6MB；回读确认26个公开单元SQLite状态库、25个公开输出；main简报commit `a0f79b06f13df9e87818b6e9e00410569c1fa49b`。
- 隔离全市场Run `51037873816`：26个公开单元24 success、2 skipped、0 failed；U09 bar审计通过；U14 source_time为time_only 5,582条，完整时间戳0。该Runner不写生产状态库。
- 代码/测试基线HEAD `265ac62b100b3d8666e1a4ac089811bbf4580c0f`的fact-lineage Run `51040332745`成功，104项测试/26组；其后仅有文档同步，运行时代码未变。
- U09 forward_label_events=0、U07 cross_day_reviewed=0来自隔离新库无前序/跨日样本，不等于相关功能未实现。

### 9.4 下一轮合理优化顺序

1. **U13多源资金证据优先**：先做来源适配与口径审计，不把单一供应商字段包装成真实主力资金；代理路径继续运行。
2. **事件/公司/题材关系生命周期**：U10/U11/U12维护事件和关系版本，U01/U02/U03按需消费；缺失只标unknown。
3. **U09/U07真实结果反馈**：在生产持久化中积累跨运行T标签与跨日漏选样本，分开研究标签、成交与P&L。
4. **社媒/历史情报补深**：U11传播链和传闻核验、U12历史风险、U10披露时间、U03历史身份。
5. **分组调度连续观察**：8组+watchdog继续按时段验收；后续可拆单元cron，但不引入中央策略调度。

### 9.5 U13资金来源的旧GPT代码复核

- 小艺当前units/u13_fund_flow.py实际消费market_all与tencent_minute，主要输出成交额、换手率、涨跌幅和价格相对分时均价偏离；这些是资金行为代理，不是主力净流入或龙虎榜资金。
- 旧GPT参考分支gpt/ashare-p82-candidate-t71-multihorizon-t72-20261220（审计SHA 71e52a748b663ff84353a2a6743fbfb7e24f78c1）有AkShare适配：THS stock_fund_flow_individual_ths即时排行、Eastmoney stock_fund_flow_individual_hist_em个股日历史；旧requirements锁定AkShare版本。
- 但旧GPT自己的source_trust登记把THS/Eastmoney来源标为reviewed_unverified，尚无可直接继承的source attestation；Tencent flow parser标记endpoint_retired_none_match。所以旧代码证明“有适配器”，不证明字段语义、来源独立性或实时精度已验证。
- 小艺当前core/sources.py仍以Sina/Tencent为主，仓库未发现AkShare依赖清单。安全移植方式是可选/lazy adapter：保留activity_proxy，新增独立provider_flow_estimate；分别记录上游source_family、原始字段、单位、data_date、retrieved_at、source_time_precision、coverage和失败原因；不把不同供应商的字段直接求和或合成“真实主力净流入”。
- provider缺失、超时、空表、字段漂移或时间不明时，只让该来源标记unavailable/unverified，U13继续输出已有代理证据；不阻断其他单元，不改变评分和推荐阈值。先用fixture覆盖单位换算、代码映射、日期/时间缺失、重复行、部分覆盖和来源家族去重，再做限量只读实源烟测。

### 9.6 调度粒度与生产边界

- ci/run_group.py按cron映射8个时段组和watchdog；组内逐个启动单元，但各单元仍有自己的锁、时段校验、状态库、回执和异常隔离。这是外部闹钟/分组启动器，不是中央策略调度。
- 当前不是27个单元各自独立cron。先观察分组schedule多交易日稳定性，之后再按真实职责拆分单元级触发器；不因此新增中央业务门禁。
- U13先于U06的顺序修复仅在隔离分支；main仍是U06先于U13。PR #31未合并，首次生产schedule运行的是afterhours组，并未覆盖U06/U13同轮消费；因此该顺序尚未生产验证。

## 10. 2026-12-23｜U13资金来源对照后的实际落地

旧GPT参考分支的THS与Eastmoney个股资金流适配器已被复核，但其source_trust登记仍为reviewed_unverified、independence_status=different_endpoint；Eastmoney Push2在旧Runner曾出现IP限流，Tencent旧fund-flow端点已退役。因此本轮只吸收“适配能力和证据结构”，不吸收旧系统的未验证来源等级，也不复制其跨源一致性准入门槛。

小艺隔离分支当前新增：
- core/capital_flow.py：AkShare可选包装器、THS一次排行采集、Eastmoney按标的历史采集、中文金额单位解析、代码映射/错配拒绝、日期精度与状态归一化。
- U13 v2.1.0：旧成交额/换手/涨跌幅/均价偏离仍为activity proxy；供应商估算独立放入evidence.vendor_flows[]，不相加、不改变score/排序/推荐阈值。
- Eastmoney每轮默认抽样1只，并使用U13自身state KV游标轮换；THS每轮一次排行，减少重复请求。
- 供应商记录保留provider_family、原始字段、金额单位、data_date、source_timestamp、source_time_precision、status、verification和independence_status。date-only只表示交易日精度；无日期保持missing；采集时间不冒充源时间。
- AkShare延迟导入且默认关闭；依赖单列requirements-optional-capital-flow.txt。来源缺失、限流、错误或代码不匹配不能阻断原代理路径。可选依赖固定1.20.88，实际安装版本写入vendor evidence；THS即时接口的13列/字段漂移历史已纳入异常隔离（AKShare issue #5130/#5777）。
- 新增fixture和U13 CLI集成测试；测试通过只证明映射、分箱和隔离契约，不证明真实THS/Eastmoney服务当前可达或字段可信。

当前状态：隔离分支实现并通过fact-lineage CI Run 51123365541（push）/51123382158（PR），117项测试、28组；all-market Run 51123739414 completed/success：26个公开单元24 success、2职责/时段skipped、0 failed；U13 25条发布、10/10分钟请求成功，供应商源默认关闭；U09 1/3/6分钟窗和共享bar审计通过，U14 5,582行/56页；生产库/生产共享输出均未写入。没有启用真实供应商请求，没有改小艺main，没有合并PR #31。
adapter_version代码基线的all-market Run 51125259195也completed/success，U13默认关闭供应商时25条watch和10/10分钟请求成功，未写生产库/生产共享输出。
单标的真实只读探测（600000）中THS净额+1.42亿元、Eastmoney主力净流入-净额-36,066,679元，字段口径不同且方向相反；仅作为未验证供应商估算分箱保存。午夜ISO日线日期精度修复后，Run 51127684943复探成功。
午夜日期精度修复后的all-market Run 51127497594也completed/success：26个公开单元24 success/2 skipped/0 failed，U13默认代理路径10/10分钟请求成功；fact-lineage Run 51127684969及单标的真实源复探Run 51127684943均通过。
U13时间精度边界最新fact-lineage Run 51128936970/51128949072通过，119项/28组；来源fixture 12/12覆盖午夜ISO日线日期与真实非午夜源时间的区别。


## 10.1 2026-12-23｜U10事件生命周期第一步的落地校准

- 旧GPT对照能力为event_intake/event_lifecycle与available_at/披露时间区分。小艺本轮没有移植完整旧GPT事件图，也没有宣称完成公司/题材关系图；只在U10公告列表入口先建立稳定身份与内容版本。
- 新增`core/event_lifecycle.py`，以来源+股票代码+公告源ID生成稳定`event_id`；源ID缺失时以股票代码、标题、链接、公告日期生成确定性备用身份。标题/链接/日期变化会形成新的`event_version`，但源ID存在时不改变事件身份。
- U10保留原始公告列表和原输出，同时向内部证据与共享池摘要附加事件身份、版本、日期精度、观察时间、事件状态及核验状态。
- `available_at/observed_at`仅代表系统观察到列表记录的时间；公告日期只标`date_only`；公告正文未抓取/未核验时保持`unverified_listing`。不把公告列表当作完整事件事实。
- 新增单测覆盖稳定身份、版本变化、date-only时间语义和缺ID回退；U10 CLI测试覆盖发布字段。fact-lineage CI Run `51129431195` / Job `157895926011` completed/success；日志回读确认新增事件生命周期3项测试及U10公告CLI测试通过，整套工作流29组/122项测试通过。全市场隔离Runner Run `51129398537`仍在执行，因此暂不宣称全市场验收完成。
- 下一步不是扩大到全系统事件图，而是先核验U10在真实公告列表重复采集时的去重/版本表现，再以相同契约为U11题材事件与U12风险事件设计可选关系边；不改策略分数，不让关系缺失阻断候选。


## 10.2 2026-12-23｜U10事件证据向U11/U12的最小衔接

- 新增core/event_relations.py，按当前market_all data_date校验U10公开公告输出；只接受同日且带稳定event_id的公告列表记录，输出source_output_id/source_run_id、event_version、日期精度、available_at和verification_status。
- U11仅在公告主体股票代码与题材板块lead_symbol完全一致时添加事件引用，关系标记为observed_same_symbol_same_market_date；不把单个领涨股公告扩大成板块产业链事实。
- U12仅对相同股票代码的风险档案附加公告引用；不把未核验公告升级为处罚/诉讼事实，不改风险阈值、排序或策略候选资格。
- 两单元从共享池只读读取U10，缺少/过期U10输出时维持原功能；UnitBase记录实际消费的公开输出引用。
- 新增U11/U12完整CLI集成测试覆盖同日关联及unverified_listing保留。U10事件身份第一阶段既有专项CI Run 51129431195（122项）和全市场隔离Runner Run 51129398537（26公开单元24 success/2 skipped/0 failed）；本轮U11/U12新增代码的CI/全市场复验另行记录，不借用旧回执。


## 10.3 2026-12-23｜U10首次可用时间与U11/U12证据关联验收

- U10首次可用时间按event_id+event_version回读本单元历史，重复采集不覆盖最早available_at/first_observed_at；observed_at每轮更新，公告内容修订形成独立版本和独立首次观察时间。
- U11只关联板块领涨股代码与公告主体代码完全一致的事件；U12只给同代码风险档案附加公告引用。两者都要求market_all data_date一致，且保留unverified_listing状态。
- fact-lineage Run 51133236174 / Job 157909230211：29组/125项测试通过；覆盖首次观察时间、历史乱序取最早时间、date-only精度、缺ID回退、同日关系匹配与过期/缺失不关联。
- U11/U12代码SHA 6f17aee86e6030997ca2698da292d7ee8c7b0863 的全市场隔离Runner Run 51132230304 completed/success；该Runner为真实行情事实+test隔离模式，不写生产库。含U10首次可用时间修正的最新全市场Run 51133224908仍待最终回执。
- 这些变更仍是证据旁注，不改变策略分数、风险阈值、候选/推荐资格；不把公告列表升级为正文核验，不引入全局门禁。


## 10.4 2026-12-23｜U07漏选判断与旧GPT遗漏审计能力对齐

- 旧GPT遗漏审计强调对照范围完整、点时快照和漏选原因。复核发现小艺U07此前在部分策略输出缺失/过期时仍会给出确认遗漏，属于覆盖不完整导致的假阳性。
- U07现仅在五套策略U01/U02/U03/U04/U06当日输出全部fresh时确认遗漏；任一缺失/过期则保留unknown研究样本；下游U09/U18输出仍不参与遗漏判定。
- 跨日复盘仅处理已确认遗漏；新增覆盖未知计数与完整性字段，U07规则版本v2.1.1。
- fact-lineage Run 51133886117 / Job 157911494135 completed/success，29组/126项测试通过；覆盖完整正向场景、部分覆盖unknown、stale输出unknown及下游输出不参与判断。
- 真实全市场隔离Runner Run 51133851996仍待回执；当前没有宣称全市场长期漏选效果已验证。策略评分/阈值与其他单元未改变。


## 10.5 2026-12-23｜Candidate-T前瞻回标的基线就绪过滤

- Candidate-T早期research watch仍完整保留；但只有已经进入eligible评估且具备intraday.last_time/last_price基线的观察，才进入后续分钟回标请求。
- 无基线/未达到日内适配条件的研究样本不会被删除，也不会反复触发无法产生标签的分钟源请求。
- U09 rule_version v2.1.1；fact-lineage Run 51134477435 / Job 157913600797 completed/success，29组/127项测试通过。
- 最新U09全市场隔离Runner Run 51134496986仍在执行；真实跨运行标签成熟度仍待盘中样本积累。

- 最新全市场隔离Runner Run 51134496986 / Job 157913665010，精确SHA cebc7df20ef14fd73c7a8337859d001a2f6a0129 completed/success：26公开单元24 success/2 skipped/0 failed；U09 1/3/6窗口各10条observed、minute_fail=0、共享bar审计10/10通过。forward_label_events=0是无成熟前序样本，不代表功能失败。

- U10/U11/U12事件证据结构统一标记rule_version v2.0.1；规则版本回归测试已纳入fact-lineage Run 51135564922 / Job 157917409622，29组/128项测试通过。全市场最新Runner Run 51135503127仍待终态，不提前宣称最新版本全市场复验完成。


## 10.6 2026-12-23｜U12未核验公告观察箱与风险结论分层

- U12 v2.0.2新增announcement_watch，独立列出同日监管/股权类公告线索，即使标的未触发ST/估值/市值等快照风险阈值也保留待核验线索。
- 观察箱不并入high_risk/persistent_risk，不改变风险阈值、评分或策略候选资格；每条保留来源、事件版本、available_at和unverified_listing状态。
- fact-lineage Run 51136431050 / Job 157920420721 completed/success，29组/128项测试通过；覆盖已触发快照风险与未触发快照风险两种主体。
- 全市场隔离Runner Run 51136258324仍待最终回执；真实公告事件覆盖和正文核验仍未完成。

- U12 v2.0.2全市场隔离Runner Run 51136258324 / Job 157919821288 completed/success：26公开单元24 success/2 skipped/0 failed；真实隔离数据中U12同日U10上下文matched，5个股票/7条监管股权类线索进入独立announcement_watch，0条被提升为high_risk关联；生产库/生产共享输出为空。正文核验仍待后续数据源能力。


## 10.7 2026-12-23｜U12公告观察箱持久化回读

- U12 v2.0.2曾只证明announcement_watch共享池发布；复核发现自定义box名不在UnitStore标准枚举中，未落入本地报告。v2.0.3改用标准watch箱持久化，本地report.watch与共享池announcement_watch分别可回读。
- 观察线索仍保留unverified_listing，不进入high_risk/persistent_risk，不改变风险阈值或策略资格。
- fact-lineage Run 51138906083 / Job 157929044677 completed/success，29组/128项测试通过；receipt.written.watch=2，report.watch=2。
- U12 v2.0.3全市场隔离Runner Run 51138750983仍在执行，真实行情落库回读待回执。
