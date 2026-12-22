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
| Missed Curve / omission audit | U07 遗漏对照体/曲线美 | 已有跨单元候选对照与曲线扫描 | 吸收漏选原因分类、点时决策快照、后续曲线结果回标；未核验的疑似漏选也先进入研究箱，不等核验后才记录 |
| Position-T Engine | U08 Position-T | 已有独立持仓路径与分时观察基础 | 吸收5m/30m来源校准、持仓快照diff、T状态机、多周期T；只影响对应持仓标的的T状态，不锁其他单元 |
| Candidate-T Engine / early-pool handoff | U09 Candidate-T | 已有非持仓候选订阅和独立观察 | 优先吸收早期观察池宽入口、候选来源链、next-bar结果标签；不能只消费最终qualified样本 |
| Company/event/news intake | U10 公告情报 | 已有公告抓取和分类 | 吸收event intake/lifecycle、available_at与披露时间区分、公司主体历史映射；单源不可用时保留缺口记录 |
| Topic/social/event graph | U11 题材/产业链/舆情 | 已有板块热度代理；社会讨论核验待补 | 吸收关系图与事件状态版本；未经核验社交信息可观察、不可升级成事实 |
| Company risk & capital exit | U12 风险档案 | 已有ST、市值、PE/PB、跌停等基础风险扫描 | 吸收独立公司风险档案、多风险域、历史事件与严重度；风险并列提示，不扣策略分、不自动黑名单 |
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

## 5. 建议吸收顺序（不增加中央调度）

| 优先级 | 增量 | 对应单元 | 做法 | 不作为门禁的边界 |
|---|---|---|---|---|
| P0 | 当前事实身份/消费引用闭环 | U14及所有消费者 | 继续完成现有fact lineage试行并做真实Runner回执验证 | 只记录事实版本，不要求所有单元等待同一版本 |
| P1 | 早期观察池→Candidate-T宽入口 | U01–U07 → U09 | 让raw/watch/candidate及策略观察池样本有独立research入口 | 不要求先成为recommend/qualified才记录 |
| P1 | 事件/关系生命周期 | U10/U11/U12/U01/U02/U03 | 复用事件与关系边，保存状态历史和来源引用 | 关系/舆情缺失只标unknown |
| P1 | T数据与结果路径 | U08/U09/U18/U20/U21 | 标准5m bar、日内状态、多周期观察、next-bar结果标签 | 仅对应T子任务降级，不锁选股或其他标的 |
| P2 | 漏选与历史身份 | U03/U07/U23–U26 | 漏选原因、历史身份、曲线结果和点时回放 | 未核验样本先保留，后续升级 |
| P2 | 数据源可信度与漂移观察 | U10/U11/U13/U14 | 来源家族、schema变化、覆盖率、源时间与代理口径 | source trust是证据标签，不是全系统白名单门禁 |
| P2 | 策略版本与学习评估 | U23–U26 | walk-forward、环境分层、错误复发和版本对比 | 评估结果不自动改策略，不要求全局通过才运行 |

## 6. 当前立即执行的工作

1. 先完成现有P0事实身份/消费收据的完整仓库测试和真实Runner跨单元验证；不因这项验证未完成而暂停其他文档/模块工作。
2. 下一项优先开发P1早期观察池到Candidate-T的宽入口。先只增加独立研究样本入口和回执，不改原有Candidate-T评分/推荐阈值。
3. 之后补事件/关系生命周期，再建设标准5分钟bar和Candidate-T结果回标。
4. 每项增量均在独立分支实现；同步本仓 `PROGRESS.md` 与 `docs/blueprint.md`，并记录测试/运行证据。
5. 不合并、不改main，除非后续单独完成验证并获得明确合并授权。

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
