# U30：跨板块轮动与多板块响应研究

- module_id: U30_CROSS_BOARD_RESEARCH
- capability_id: CAP_U30_CROSS_BOARD_RESEARCH
- task_id: U30-P0-CROSS-BOARD-RESEARCH-20261229

> **当前状态（2027-01-02）**：U30跨板块实现已由PR #568合入main；PIT outcome-only前向标签工具由PR #570合入main。U30仍未注册、未调度、未部署、未生产运行；P2成员数据许可/来源权利UNKNOWN，`pit_eligible=false`。代码合并不代表生产采集、自然运行或真实数据许可。
- unit_id: u30_cross_board
- 状态：独立研究原型；未注册、未调度、未生产运行。
- 设计原则：事实复用、职责互补、结论独立、结果并列、市场验证；不建立中央业务裁判。

## 1. 为什么需要U30

U01–U29已经覆盖当前领涨、补涨/替补、历史老龙头、低位潜伏、市场生态、题材/产业链、公告、公司风险、资金、行情、二次复核和复盘等职责。U30补的不是“再做一个龙头评分器”，而是把板块之间的时间关系、成分股交集和同一股票跨板块的市场响应作为一个独立研究对象。

需要回答的问题：

1. 板块A何时先出现异动、增强或资金关注？
2. 板块B/C是否在随后交易日启动、接力或扩散？还是只是同步波动？
3. 同一股票是否真实属于多个板块？成员关系在何时有效、数据是否完整？
4. 同一股票在A/B/C各自事件窗口中的价格、成交、相对强度、资金态度、承接和回撤如何？
5. 个股是否先于板块启动、在第二个板块启动时再次响应，或只在单一窗口偶然脉冲？
6. 原龙头仍强、开始分歧或尚未退潮时，是否已经出现新的竞争者和替补候选？
7. 这些发现相对U01/U02/U03/U04/U28原有研究，是否提供可证明的提前量和增量？

只有证明U30能带来可重复的提前发现、覆盖或证据增量，才值得从研究原型进入独立测试和生产评审。

## 2. 协作原则：逻辑分层，不设中央业务裁判

协作采用四层逻辑，不要求把现有单元物理合并，也不建立中央调度/治理/评分/投票中心。

| 层次 | 责任 | 主要承载 | 禁止事项 |
|---|---|---|---|
| 公共事实层 | 提供行情、资金、板块、公司、公告和风险事实 | U10–U14、U29、core.facts | 不替策略单元评分或推荐 |
| 事件与线索层 | 发现板块异动、生态变化、低位异动、叙事变化和跨板块关系 | U05/U06/U07/U11/U18/U28/U30 | 不因一个单元发现就强制其他单元跟随 |
| 独立研究层 | 各自从不同策略假设研究同一或不同标的 | U01–U09、U19、U28、U30等 | 不复制对方分数、候选排序或结论 |
| 复盘与交付层 | 对齐证据、保留分歧、跟踪结果和展示独立结论 | U19、U23–U27、core.pool | 不以投票、平均分或中央总分覆盖单元结论 |

自然协作路径是信息流，不是审批流水线：

1. 任一单元均可自主发现，不必先经过U30；U30也可自主扫描，不依赖U01/U02先发候选。
2. U13/U14提供可用资金和行情事实；U10提供公告、订单、政策和公司事件；U11提供题材、行业、产业链和热度线索；U12/U29提供公司背景与风险事实。
3. U01研究当前领涨，U02研究补涨/替补/接力，U03核验历史身份与复活，U04研究低位潜伏，U05研究市场生态，U06/U07保留妖股叙事和策略遗漏，U30研究跨板块时序与多板块响应。
4. U19或其他获授权研究者可以提出独立复核、质疑或替代假设；复核不是全系统批准门槛。
5. 各单元经授权公开摘要并列发布，其他单元可以引用事实但不能改写发布者的分数、箱体、推荐或风险。
6. U23–U26按各自权限和证据等级复盘；最终以市场表现验证，不由中央投票决定。

缺失某一事实只降低依赖该事实的局部证据质量，不阻断无依赖单元。任何单元都可以不采纳U30的结论。

## 3. U30的独立职责

U30唯一核心是研究板块之间的时间关系，以及个股对不同板块事件的真实响应。

### A. 板块事件时间轴

- 行业板块与概念板块分开记录。
- 观察异动、增强、分化、轮动接力、退潮和重新活跃；每次状态变化追加记录，不覆盖历史。
- 观察3/5/10/20交易日的涨跌、成交额、成交额占比、相对大盘强弱和板块内部扩散度；只有交易日、来源时间和覆盖足够时才计算窗口。
- 区分A先启动、B随后启动、A/B同步增强、A退潮而B接力等关系；不预设固定轮动周期、方向或必然持续时间。

### B. 完整成分股交叉映射

- 对事件板块获取可核验的成分股列表，保留provider total、页数、已取数量、缺失页、重复、代码映射、data_date和as_of。
- 只取前N只、涨幅榜或接口默认页必须标记partial，不得称为全量扫描。
- 同一股票跨多个板块的关系必须保留时间边界；当前成员不得回填历史成员。
- 当前成员快照只记录snapshot_date=collected_at日期；provider data_date未知时保持data_date=null，不得把采集日期伪装成行情数据日。即使页数和总数对齐，也不等于原子快照或历史PIT成员关系。

### C. 公司真实业务关系核验

复用U10/U11/U12/U29已有公告、题材、公司、子公司、参股、客户、产品、订单、项目、供应链和风险证据。关系按证据层级标注：

1. 主营/分部有正式披露；
2. 产品、订单、客户或项目有公开披露；
3. 子公司、参股或供应链关系；
4. 尚在拓展、意向或规划；
5. 仅市场标签、概念归类或传闻。

每条关系保留原始出处、时间、业务重要性和不确定性。多概念标签只扩大检索范围，不按概念数量加分；弱关联不得伪装成主营或已形成收入的业务。

### D. 个股跨板块响应矩阵

- 对同一股票按每个板块自己的事件窗口分别记录价格变化、成交额/占比、换手、相对强度、量价质量、回撤承接和板块退潮时的抗跌/转弱。
- 对照个股、所属板块和大盘的表现；观察股票是否先于板块启动、是否在第二个板块启动时再次响应、是否只是单一窗口脉冲。
- 当前原型仅在**该股票成员快照中的所有所属板块**均有与market_all.data_date完全相同且有效的板块涨跌幅时，才计算“个股涨跌幅 - 所属板块涨跌幅均值”的描述性差值；任一板块日期错位或涨跌幅缺失时，不以其余板块凑部分均值，差值保持UNKNOWN。它不是评分、因果归因或交易信号。
- 板块时间线的 `daily_return_delta_pp` 是最近两次已观察日涨跌幅之间的百分点差，不是板块累计收益变化，也不是资金强弱。状态只标记 `daily_return_accelerating` / `daily_return_decelerating` / `daily_return_unchanged`；如果中间缺失交易日，另列自然日间隔，不宣称两次观察相邻。正涨幅从5%降到1%属于日涨幅减速，不得描述成板块下跌或趋势转弱。
- 资金证据优先使用来源清楚且时间/单位/定义一致的事实。供应商分类估算、龙虎榜公开数据、成交额/换手代理和模型推断必须分层，不得直接相加或统称真实主力资金。
- U30消费逐日资金事实时，只取不晚于market_all.data_date的最新记录，并显式标记`same_market_date`、`alignment_status`、`age_calendar_days`、`source_time_quality`与`pit_eligible`。旧日期资金事实可以作为历史背景展示，但不得伪装为当日资金态度；同日数据若缺source_available_at仍保持source_time_quality=unknown、pit_eligible=false。
- 同时观察价格阶段、历史涨幅、成交密集区、潜在抛压、流动性、解禁减持和其他风险，避免把“低位”本身当作利好。

### E. 新老龙头动态竞争

- 把当前领涨者、补涨/替补候选、历史老龙头、低位潜伏和U30自主发现的新候选放在相同as_of与市场阶段下并列研究。
- 原龙头仍强时就持续寻找下一阶段竞争者；原龙头转弱时加快观察，但不等它崩塌才开始发现。原龙头重新获得资金认可时，允许重新竞争。
- U30输出交叉候选、早期观察和竞争证据；U01独立判断当前领涨，U02独立判断替补/接力，U03独立判断历史身份与复活。U30不得单方面宣布全市场唯一龙头。
- 行业经营龙头不自动等于股价领涨龙头；历史老龙头不自动继承当前地位；不同板块可以同时拥有各自领涨股。

## 4. 与现有单元的边界：复用事实，不重复建设

| 单元 | 独立负责 | U30复用/交换 | U30不重复建设 |
|---|---|---|---|
| U01 | 当前领涨与板块带动 | 当前领涨证据作为竞争参照 | 普通龙头评分和阶段身份裁定 |
| U02 | 补涨、替补、接力 | 扩散路径和独立响应线索 | 普通补涨算法和接力评分 |
| U03 | 历史老龙头身份与复活 | 历史阶段证据 | 历史身份档案 |
| U04 | 低位潜伏 | 低位早期线索 | 低位形态/潜伏评分 |
| U05 | 市场生态 | 情绪、广度、轮动环境 | 市场整体生态判定 |
| U06/U07 | 妖股叙事与遗漏扫描 | 非传统热点、策略遗漏线索 | 第二套妖股雷达/全市场扫描 |
| U10/U11/U12/U29 | 公告、题材/产业链、公司背景和风险 | 原始事实与业务关系证据 | 第二套公司档案、新闻或风险采集 |
| U13/U14 | 资金和行情事实供给 | 来源、单位、时间和质量明确的事实 | 第二套资金/行情采集 |
| U18/U28 | 盘中异动与低位预布局 | 事件触发和早期异动摘要 | 第二套盘中扫描/低位预布局 |
| U19 | 独立二次扫描与复核 | 复核意见、资金态度及证据分歧 | 跨单元中央审批器 |
| U23–U26 | 复盘、效果评估与案例学习 | U30正负样本、提前量、误报/漏报归因 | 第二套学习库或Outcome账本 |
| U27 | 展示和通知 | 经授权的各单元独立结果 | 中央合并推荐或自动交易 |
| U08 | 用户私有持仓做T | 不读取、不订阅、不导出 | 任何公共跨单元持仓映射 |

复用判定顺序：先核对现有函数、事实字段、数据源、调用关系、测试和生产回执；能力已存在但未接线，优先补最小接线；已实现待验证，优先补证据；只有确认不存在且职责无法归入现有单元，才新增实现。文件名相似不等于功能重复，功能相似也不意味着独立判断应被合并。

## 5. 证据契约与时间边界

每条证据至少保留：

- data_date、as_of、source_timestamp、source_available_at、collected_at；
- source、vendor、flow_definition、amount_unit、coverage_status；
- pit_eligible、fact_ref、规则版本、run_id和消费回执（存在时）；
- 分页覆盖、缺失字段、供应商限制和失效条件。

source_timestamp、source_available_at和collected_at含义不同，不得互相推断或伪造。market_all.data_date缺失时as_of保持UNKNOWN，不借用板块事实日期；缺失值显式UNKNOWN。供应商估算资金、公开龙虎榜、量价代理和模型推断不能混算。

### 当前板块成员来源

- U14的boards_industry/boards_concept使用Sina provider node；该node可能区分大小写，必须原样保留，不可误当Eastmoney BK代码。
- core.sector_membership复用core.sources.market_count(node)与market_page(node=...)，按股票代码排序分页，校验采集前后总数、分页覆盖、唯一代码和名称；异常fail-closed。纯分析层也拒绝重复/非法成员快照，避免外部传入不合格快照绕过采集层校验。
- 当前适配器coverage_status=complete仅表示页数/总数/去重校验通过；snapshot_atomic=false，分页期间成员仍可能变化。
- source_timestamp/source_available_at缺失，pit_eligible=false；没有历史有效区间，不能用今天成员回填过去。
- 真实Sina成员接口已在2026-12-29对四个节点完成当前时点探测，并验证21只成员的两页分页与41只板块超限拒绝；这不代表长期稳定性、全部节点覆盖或历史PIT已验证。
- 数据使用许可仍未核实：新浪公开用户协议对内容读取/复制、站外整理展示及商业使用设有限制；新浪智研平台提供API Key正式接入，官方说明其MCP/API不支持商用。网页接口可访问不等于取得长期抓取、存档或再分发授权。当前不启用定时抓取/长期快照，先确认具体非商业自用范围和书面许可要求。

### 历史事实与回放

- 普通观察模式按market_all的as_of日期读取归档板块事实，并排除collected_at晚于as_of的记录；这是系统曾经观察到的历史快照序列，不等于严格PIT回测。
- replay模式只消费ReplayContext允许的as_of事实；来源可用时间缺失时应被拒绝，不绕过时间校验。
- 当前U14板块事实缺可信source_available_at/source_timestamp，严格历史回放不能证明当时可用。
- PR #38的独立PIT backtest研究分支尚未合并且严重落后当前main；U30不依赖、不复制其分支实现。未来如主线具备稳定PIT接口，再按接口契约接入。

## 6. 当前原型输出与明确限制

当前代码只提供：

- board_event_watch：同一板块多个已归档日期的观察时间线；保留最近两次已观察日涨跌幅差值。只有两次观察经 `core.calendar` 验证为相邻交易日时才标记 `daily_return_accelerating/decelerating/unchanged`；跨过缺失交易日时标记 `observed_return_delta_nonconsecutive_sessions`，日历未知时标记 `observed_return_delta_calendar_unknown`，非交易日观察日期标记无效。差值仍保留为原始描述值，但不冒充相邻交易日加速度；不把日涨幅减速等同板块累计转弱。
- cross_board_watch：同一采集日，来自总数对齐的当前成员快照的交叉成员，以及market_all响应和相对板块均值差值。
- coverage：历史观察日期、成员分页覆盖、缺失情况和PIT限制。

当前不输出recommend、不生成统一分数、不投票、不覆盖其他单元结论。board_event_watch使用entity_type=board，cross_board_watch使用entity_type=stock。输出数量有上限，避免将全部板块或成员写入单元观察箱。


### P3增量：当前成员的K线响应诊断（非PIT）

- 新增纯函数 build_current_member_kline_response_matrix，输入显式提供的当前成员交集、U14逐股日K事实和基准日K事实，计算3/5/10/20个**基准已观察交易日间隔**的个股收益、基准收益及超额收益百分点。
- 每个窗口要求基准有N+1个有效收盘价，个股必须覆盖完全相同的基准观察日期；重复日期、缺日、无效收盘价、来源可用时间缺失或可用时间超出as_of均保持UNKNOWN。
- 只接受U14明确标注的 public_history_reconstruction 日K，并要求 trade_date_only_conservative_eod 时间精度标记。该标记是保守日终代理，不是经验证的供应商实际发布时间。 此外，source_available_at 必须逐字匹配该bar交易日 `YYYY-MM-DDT15:00:00+08:00`，只检查日期不足以证明时间代理契约。
- 输出显式标注 membership_basis=current_snapshot_only、historical_membership_verified=false、pit_eligible=false；绝不把当前板块成员关系回填到历史窗口。 成员快照日期必须与研究 as_of 完全一致；缺失、过期或未来快照均返回 UNKNOWN，禁止将错日成员集混入响应计算。
- 窗口按基准事实中实际观察到的日期计数，不宣称独立交易日历完整；超额收益只是描述性价格差，不是资金承接、因果轮动、龙头确认或交易信号。
- 该函数目前是可独立测试的研究诊断工具，尚未接入U30自动分析/生产事实读取；没有可授权、可验证的当前成员快照时不得调用或生成成员结论。


未来目标输出可扩展为board_event_watch、cross_board_map、early_watch、candidate、leader_competition、invalidated/failed_cases及append-only history；这些均属后续阶段，不代表当前代码已经实现。

## 7. 分阶段建设与验收

| 阶段 | 内容 | 验收重点 | 当前状态 |
|---|---|---|---|
| P0 | 对照U01–U29、registry、core.facts、core.pool、数据源、开放PR和历史回执去重 | 明确复用/待接线/待验证/真实缺口 | 静态审查完成；并行PR仍需持续核对 |
| P1 | 板块事件时间线与成员适配器边界 | 日期、分页、总数、重复、来源质量、case-sensitive node | mock测试通过；4个真实节点及2页/超限保护已验证；许可与长期稳定性未验证 |
| P2 | 成员时间来源与有效区间schema（不含采集/持久化） | provider_data_date、source_timestamp、source_available_at、collected_at、first_seen_at/last_seen_at、valid_from/valid_to；禁止由采集时间推断成员生效时间 | 新增纯函数 evaluate_membership_temporal_provenance 与15项schema回归测试；当前Sina快照仍UNKNOWN/NON_PIT；许可未核实，持续采集/归档/持久化仍暂停 |
| P3 | 个股跨板块响应矩阵 | 事件窗口对齐、相对强度、资金/量价质量、响应可重复性 | U13公开3/5/10/20窗口只读消费端已接线；U14 K线响应矩阵现已通过PR #467接入分析链路，只读manifest索引的个股K线与上证基准事实，不取数/回填；当前U14 manifest只含股票、缺sh000001日K基准，真实矩阵窗口保持UNKNOWN；公开历史重建与保守EOD代理不构成严格PIT，完整资金—价格矩阵未成立 |
| P4 | 新老龙头并列竞争与动态状态历史 | 提前发现、状态变更、保留分歧、无唯一裁判 | PR #359已合入并通过当时精确HEAD CI；公开候选角色状态逻辑已实现，但U30未注册/未运行，真实运行态历史尚未产生 |
| P5 | 严格PIT历史回放与原U01/U02/U03/U04/U28对照 | 提前量、误报/漏报、关系准确率、最大不利波动、样本外表现 | 共享PIT引擎、OutcomeLedger和DataMode-aware adapter已分别由PR #391/#396/#403合入main；PR #399已分离replay event_time/collected_at并修复ReplayContext as_of映射；未移植旧U26身份键/生产接线。前向结果标签生成器仅作为独立outcome-only研究helper，代理入场不证明真实成交，`pit_eligible`仍为false；P2/P3可信PIT数据资格仍未满足 |
| P6 | 独立mode=test试运行 | 独立状态目录、来源质量、连续运行和回执完整 | PR #364已通过CI执行U30CrossBoard(mode=test)合成fixture生命周期两次（临时state.test.sqlite/POOL_TEST）；首次newly_observed、二次role_expanded；1638 tests / OK。证明U30类本身可在合成输入下完成隔离运行、读取公开U13/U01/U02/U03输出并两次发布；不是实时数据/自然调度/生产运行；U30仍未注册/调度 |
| P7 | 生产接线评审 | 证明增量价值、权限/隐私/数据质量、CI与Owner单独批准 | 未开始 |

验收不能只看“找到几个后来上涨的股票”。至少评估提前量、全市场覆盖、成员关系准确性、响应可重复性、误报/漏报、风险收益、最大不利波动、样本外稳定性和失败样本。PIT不合格或数据不足时标记UNKNOWN/partial/NON_PIT，不补造事实。

## 8. 明确不做

- 不建设中央调度、中央治理门禁、中央评分、中央投票或唯一龙头裁决。
- 不物理合并、改名或重写U01–U29；不把逻辑分层变成新的大运行器。
- 不重复建设U10–U14已有的公司/产业、资金和行情事实采集；不复制U19复核或U26学习账本。
- 不把多概念标签、单日涨幅、低价、低市值或历史荣誉作为龙头充分条件。
- 不把供应商估算净流入说成真实主力资金，不把partial成员列表说成全量。
- 不读取U08持仓、其他单元私有数据库、未授权AI意见或凭据。
- 不因文档或代码提交自动注册U30、修改生产调度、评分、阈值、通知或交易。

## 9. 来源与迁移说明

本细化蓝图选择性吸收了旧PR #305的有效U30职责设计（事件时间轴、完整成员交集、真实业务关系、跨板块响应、新老龙头竞争、独立协作和P0–P7验收），没有整体合并其陈旧分支，也没有覆盖当前main。根据当前main实际接口，成员来源修正为U14同源Sina node，并补充非原子分页、严格时间证据、真实环境未验证等限制。

最终原则：底层事实尽量复用，研究职责明确分工，分析结论彼此独立，发现结果充分共享，最终由市场表现验证，而不是由中央投票决定。


## 10. 一次性Sina成员探针（真实执行成功）

为解除P1真实接口验证阻塞，独立分支新增 ci/probe_sina_sector_membership.py。它只针对已从Sina目录确认存在的固定node new_blhy（玻璃行业），page_size=20、max_pages=2；逻辑请求上限4次（count-before、最多两页、count-after），底层最多12次传输尝试（沿用core HTTP客户端每请求最多3次尝试）。必须显式传入 --confirm-read-only-sina-probe 才发起网络请求；无确认时仅输出confirmation_required且network_requested=false。成功或失败均只输出脱敏JSON摘要，不输出成员代码/名称、不写本地文件、不写runtime-data、不触发调度。mock测试覆盖确认门、固定node/参数、错误脱敏和请求预算。

真实执行回执：2026-12-29，GitHub Actions Run 52525614553 / Job 162505847548，SUCCESS，执行固定node new_blhy。供应商总数19、抓取19、1页、coverage complete、前后数量核对一致；采集时间为2026-12-29T20:58:41.164060+08:00。data_date=null、snapshot_atomic=false、pit_eligible=false、source_time_quality=unknown。该证据只说明当前时点该单一板块成员端点成功返回并通过数量核对，不证明历史PIT、其他板块覆盖或长期稳定性。临时workflow已在成功运行后删除，未接入生产workflow或schedule。

## 11. 行业与概念板块真实源扩展验证

在首次 new_blhy（玻璃行业）19/19 成功后，又对独立节点执行限量只读验证：
- 行业目录：49个板块可读；new_mtc 节点目录报告6只，成员接口6/6、1页、数量核对一致（Actions Run 52526552192）。
- 概念目录：172个板块可读；gn_sqrl 节点目录报告7只，成员接口7/7、1页、数量核对一致（Actions Run 52526669080）。
- 三节点（new_blhy 19、new_mtc 6、gn_sqrl 7）均为coverage complete / count_reconciled_non_atomic；不输出成员详情、不持久化。
- 所有快照 data_date=null、snapshot_atomic=false、pit_eligible=false、source_time_quality=unknown。仅证明当前时点两个目录类型下三个节点可取数，不证明所有节点、跨页板块、长期稳定性或历史PIT。
- 临时workflow已在运行后删除，未接入生产调度。

## 12. 跨页成员分页真实验证

另选概念节点 gn_hssl（目录报告21只），通过真实新浪成员分页接口验证 page_size=20 / max_pages=2：实际返回21只、2页，reported_total=21、fetched_count=21、coverage complete、count-reconciled。Actions Run 52527427660 / Job 162511944028 SUCCESS。该结果证明当前接口的两页分页路径至少对一个21只板块可用；data_date仍null、快照非原子、PIT不合格。临时workflow已执行后删除。

## 13. 大板块超限保护真实验证

概念节点 gn_hnzm 的目录报告41只。在 page_size=20、max_pages=2 的限制下，适配器只调用1次成员总数接口，返回 sina_sector_members_page_limit_insufficient，成员分页调用为0（Actions Run 52527819787 / Job 162513277643 SUCCESS）。证明超出页数上限时 fail closed，不返回部分成员。临时workflow已删除。不得为追求覆盖率直接扩大请求上限；先审查供应商许可和频控。


## 15. 数据源许可审查与采集暂停边界（2026-12-30）

- 公开条款来源：新浪财经《用户协议》数据使用规范第6.1、6.2节（https://finance.sina.com.cn/roll/2021-05-12/doc-ikmxzfmm2033220.shtml；移动版：https://finance.sina.cn/2021-05-12/detail-ikmxzfmm2033220.d.html）。可见条款对未经书面许可的内容读取/采用、商业用途、站外整理展示及其他非法获取行为设有限制；获得许可后仍受许可范围、展示和转发条件约束。此处仅记录条款风险，不替代法律意见或对具体个人自用行为作最终法律判断。
- 新浪智研平台帮助页（https://zyhub.finance.sina.cn/help）说明其以API Key开放REST/JSON数据服务；官方新浪财经MCP Server说明（https://github.com/sinafinance/mcpserver）明确MCP/API不支持商用。官方正式接入渠道与公开网页端点不是同一授权路径。
- 因此，四节点真实探测只证明接口在探测时可响应，不证明已获长期抓取、批量存档、站外展示、再分发或商业使用许可。不得因GitHub Actions runner成功而推定许可。
- 当前决策：保持U30研究原型与一次性只读探测证据；不增加自动定时采集、不扩大分页/请求预算、不把成员响应写入runtime-data或生产状态。长期快照P2暂停在许可核验门外。
- 可继续的无数据写入工作：设计纯schema/测试，明确 collected_at、provider_data_date、snapshot_date、source_timestamp、source_available_at、first_seen_at、last_seen_at、valid_from、valid_to；provider日期/可用时间缺失时保持UNKNOWN，不能由采集时间推断成员生效时间，也不能将当前快照倒填历史PIT。
- P2恢复条件：明确适用的数据产品/API、许可主体、允许的个人/非商业用途、保存期限、展示/导出/再分发限制、调用频率及服务条款；如无法确认，改用明确授权的数据源或只保留用户手动导入且授权清楚的数据。


## 14. P2时间来源schema-only校验（不启用采集或持久化）

新增`core.sector_membership.evaluate_membership_temporal_provenance`纯函数，并由`sina_sector_board_members`在返回当前快照时调用。它只验证显式元数据，不写文件、不落库、不发网络请求，也不验证使用许可。

- 时间戳必须是完整、带时区的ISO时间；日期-only、无时区、clock-only和未知值不能冒充精确来源时间。
- 仅在provider_data_date有效且不晚于as_of、source_timestamp ≤ source_available_at ≤ collected_at ≤ as_of、快照原子性为真、source_time_verified为真且来源质量非unknown/unverified/proxy时，才继续判断PIT。
- 必须有provider valid_from；valid_to必须明确，或由`valid_to_open_ended=true`明确声明开放区间。first_seen_at/last_seen_at只表示系统观察边界，绝不替代provider有效区间。
- 当前Sina成员端点仍返回provider_data_date/source_timestamp/source_available_at/valid_from缺失、snapshot_atomic=false、source_time_verified=false，因此temporal_provenance.status保持unknown且pit_eligible=false。
- 即使未来时间字段通过，仍不等于获得数据许可；持续采集、归档、站外展示或再分发必须单独完成许可核验与Owner审批。该schema通过不自动启用P2。


## 15. P2 schema边界补充

provider_data_date为空时只允许回退到明确的data_date字段；来源质量标记含unverified、proxy或estimated时，即使布尔字段被误设为true，也保持UNKNOWN。该规则只提高fail-closed一致性，不改变当前Sina数据缺少可信时间证据的事实。


## 16. U13已聚合资金窗口的公共输出消费（不重复聚合）

U30通过UnitBase提供的`ctx["pool"].read_output("u13_fund_flow", mode=self.mode)`读取U13最新公开输出，并由`read_u13_flow_window_summary`纯函数校验目标日期、3/5/10/20交易日窗口、供应商合同、CNY单位、完整交易日数量及连续性日序列。U30不调用`aggregate_fund_flow_windows`、不读取U13私有SQLite、不另写资金聚合。

**共享接口现状已于2026-12-30改变：** PR #354 已合入main，合并提交为 `56192f6fd4aeb2b849d698d6432307289312b9a8`。公共池净化器现在只在`flow_windows`父路径下放行数字期限键`3/5/10/20`，并对子字段、provider_contract、continuity及daily_direction_sequence执行父路径限定白名单；既有`1m/5m/15m/30m/60m/1d/5d/intraday/daily`路径继续保持。未知期限和未授权嵌套字段仍被过滤。

U30回归测试已从“净化后期限不可见、应返回UNKNOWN”更新为“真实调用`pool.safe_public_payload`后四个期限完整保留，消费端返回available/complete_descriptive”。Unit级测试也通过净化后的公开payload模拟`pool.read_output`，而不是绕过公共净化边界直接传入未净化对象。

**PIT限制仍然存在且不因白名单合入而改变：** U13公开摘要未暴露`knowledge_mode`及逐窗`source_available_at`/`collected_at`，故U30仍强制`pit_eligible=false`、`source_time_quality=not_exposed_by_u13_public_summary`；不能由`published_at`或`target_date`推断PIT。U13 active仅发布前10条，未进入该列表的跨板块股票标记`not_in_u13_published_active_top10`，不从私有库补数。

U30跨板块实现与公共池嵌套白名单已由PR #568合入main；当前main全仓Core 3,323 tests / OK，manifest 29/0/2。U30仍未注册、未调度、未生产运行；成员快照非原子、来源时间未知、PIT=false；新浪持续采集/持久化仍因许可未核实而暂停。

## 17. r16最新主线迁移与真实公共输出消费回归（2026-12-30）

- PR #354 已合入main，合并提交 `56192f6fd4aeb2b849d698d6432307289312b9a8`；共享白名单不再是U30阻塞项。
- 旧PR #350/r15 HEAD `505bfe51242f42b5f2ae20249c15b4da2bf69ba1` 相对新main为29 ahead / 6 behind；新main的增量包含`core/pool.py`与`tests/test_pool_flow_windows_public.py`，与旧PR重叠，故未直接合并。
- r16从新main `56192f6fd4aeb2b849d698d6432307289312b9a8`创建，只迁移九个U30专属文件；compare为9 ahead / 0 behind，文件清单严格限定于U30代码、测试和专属文档。
- 已修正原本验证“窗口被净化剥除”的过时测试，改为验证公共净化器保留3/5/10/20窗口并由U30消费端成功解析；Unit级测试也使用净化后的公开输出。
- U30仍未注册、未调度、未生产运行。成员快照仍非原子、来源时间未知、PIT=false；新浪持续采集/持久化仍因许可未核实而暂停。U13公开窗口的逐窗来源/采集时间和knowledge_mode仍未公开，资金窗口可消费不等于严格PIT合格。


## 18. P4跨单元龙头竞争观察与来源授权双门（2026-12-30）

### P4实现边界
U30新增纯函数`build_leader_competition_watch`，仅消费U01龙头、U02补涨龙、U03老龙头的**公开输出**，以及U30自身同日完整交叉成员观察。调用入口通过`ctx["pool"].read_output`读取上游公开输出，并通过`read_output_history("u30_cross_board", limit=1)`读取上一版U30公开观察快照。没有读取任何上游私有SQLite/私有事件表。

- U01/U02/U03上游输出必须含与U30 `as_of` 完全相同的`payload.fact_ref.data_date`，否则整份来源跳过；不使用系统发布日替代行情事实日。
- 仅保留策略角色标签：U01当前龙头策略候选、U02补涨策略候选、U03复活策略候选、U30同日交叉板块成员观察。U03标签明确写明“not_verified_identity”，不把策略筛选结果当作历史龙头身份事实。
- 只计算角色集合变化：`newly_observed`、`persisting`、`role_expanded`、`role_narrowed`、`role_changed`；缺席对象只发出一个周期`not_present_in_current_public_outputs`标记，下一周期自动退役。
- 不比较、平均或合并U01/U02/U03分数；不投票、不产生中央排名、不修改其他单元的分箱/评分/推荐，也不把“多单元出现”解释为独立AI共识或龙头确认。
- 公开输出复用`watchlist`已有白名单字段，输出`source_units`、`source_boxes`、`unit_role`、`first_seen`、`last_seen`、`status`和`evidence_refs`；不改共享`core/pool.py`。

### P2采集双门
成员实时查询除`enable_member_lookup=true`外，还必须显式提供`membership_data_use_authorized=true`。默认两项均关闭；即使打开，也只允许最多2个板块、每板块page_size≤20、max_pages≤2。该参数是执行保护，不替代真实数据许可审查；许可未核实前不得启用。回放模式始终不发实时请求。

### 当前阶段状态
P4纯函数、公开输出消费和状态变化回归已由PR #359合入main；精确HEAD `9befe2c4c71a28094c401077da280f07d044b76a` 全量CI 1572 tests / OK，Freshness 7 ahead / 0 behind。P4代码/测试通过，但真实运行态历史尚未产生，因为U30仍未注册、未运行。P2数据许可与来源时间仍未解决；P5严格PIT回放/反事实评估、P7生产接线评审仍未开始。P6合成fixture的mode=test隔离烟测已由PR #364通过CI，但真实运行态历史仍未产生。


## 19. P4精确HEAD合并回执（2026-12-30）

- PR #359已合入main，merge SHA `7f63da209c9d114fe61f14d6919f40ce9b7beb31`；source HEAD `9befe2c4c71a28094c401077da280f07d044b76a`。
- Full-mode CI Run `52648028637` / Job `162926099571`: SUCCESS，1572 tests / OK；preflight 21/21文件、109/109规则标记；manifest 29 units / 0 errors / 2 warnings。
- Freshness Run `52648028662` / Job `162926099322`: SUCCESS，base_behind_main=0、head_ahead_base=7、head_behind_base=0、reasons=[]。
- 新增回归覆盖同日公开角色聚合且不比较score、日期错配拒绝、角色扩张/收窄、一次性缺席标记、同日交叉成员门、公共池watchlist净化兼容及成员查询双门。
- P4代码/测试已合并；U30尚未注册/运行，未形成真实运行态历史。P2许可仍未核实；P5/P7未开始。P6 U30CrossBoard合成fixture mode=test隔离烟测已通过CI，但U30真实数据/自然运行态历史仍未产生。


## 20. P5严格PIT回放：复用共享机制，不建平行引擎（2026-12-30）

### 已发现的既有实现
仓库已有Draft PR #38（Research: add fail-closed point-in-time backtest mechanism），提供共享的PITBacktestEngine、EvidenceRecord、UniverseSnapshot、StrategyVersion、OutcomeLabel、run_unit_with_pit适配器及ReplayContext证据读取。U30的P5路线应复用这一套共享机制，不再合并独立的U30 PIT回测引擎或重复的通用时间校验器。

### 当前阻塞与复用边界
- PR #38当前HEAD `52fb8cfe135a8949e25241e0c6f25e1f050b6aa5`，base `fe87b9cc9e9bc578a86ea241f0def27126b9611d`；相对当前main `c8a1e57d83e1c3cce8cdebc31b917ef8d4efd166` 比较270 ahead / 1433 behind，44个变更路径，并与当前core/replay、facts、unit、pool、U26、U10-U13及最近的U13窗口白名单/多AI更新存在重叠。PR为Draft、mergeable=false，不能整支合并。
- 现有review/issue回执还要求修复OutcomeLabel账本append去重时对已有行的完整哈希校验、并发锁，以及迁移全局ERRORS编号和保留当前main U26 v2.1 case identity；这些均未视为完成。
- U30未来适配映射：历史成员快照→UniverseSnapshot/EvidenceRecord（含有效区间和全市场覆盖）；U13 3/5/10/20窗口→EvidenceRecord；U14市场/板块/K线事实→EvidenceRecord；U30运行→mode=test的run_unit_with_pit，固定strategy code SHA/parameter SHA/decision cutoff，并只读消费U01/U02/U03/U13公开输出。
- 当前Sina成员快照非原子且provider_data_date/source_available_at/valid_from/valid_to缺失；U13窗口公开摘要缺逐窗source_available_at/collected_at/knowledge_mode；U14事实也缺完整PIT来源可用时间合同。因此STRICT_ARCHIVED不可用，PUBLIC_RECONSTRUCTION也不能凭data_date推断source_available_at，P5真实回放仍阻塞。

### 防重复实施决策
探索分支 `feat/u30-p5-pit-replay-readiness-gate-20261230` 曾试做U30本地证据门，但在发现PR #38后不提交、不合并，避免产生第二套PIT权威；该分支未进入main、未经过精确HEAD CI，不是已验收实现。后续只在共享PIT引擎经当前mainline选择性集成并通过测试后，开发U30适配器和PIT样本，不复制engine/ledger/replay。


## 22. P6 U30CrossBoard mode=test全生命周期烟测（2026-12-30）

- PR候选分支新增`tests/test_u30_isolated_mode.py`，真实调用`U30CrossBoard(mode="test").run()`两次；不是只调用analyze。
- 通过临时unit_dir、临时POOL_TEST和临时POOL隔离数据库/公共池；用合成market/board事实和经pool.publish净化的U13/U01/U02/U03公开输出。
- 第一次运行验证U30公开watchlist状态newly_observed；更新U02输出后第二次运行读取上一版U30公开历史并产生role_expanded。
- 断言state.test.sqlite存在、state.sqlite不存在、shared_pool-test存在、normal shared_pool不存在；回执mode=test、published_to_pool=true、消费输出引用可追溯。
- 测试未通过精确HEAD CI前只标候选；通过后也仅证明隔离生命周期，不代表生产真实运行或P5严格PIT。U30不注册、不调度、不触发Sina网络查询。


## 23. P6 U30CrossBoard精确HEAD合并回执（2026-12-30）

- PR #364已合入main，merge SHA `8ec2e37cfdac54ac87db188b01281edfb3cb239a`；source HEAD `212c5f9da45a33c2f82a7991593de300d59b00e7`。
- Full-mode CI Run `52650898999` / Job `162935614909`：SUCCESS，1638 tests / OK；Freshness Run `52650899076` / Job `162935615233`：SUCCESS。
- CI通过合成输入实际实例化`U30CrossBoard(mode="test")`并运行两次：首次`newly_observed`，二次`role_expanded`；仅写临时state.test.sqlite和shared_pool-test，不生成normal state.sqlite或normal shared_pool。
- 合成fixture、不触网、不启用成员查询；不代表真实数据源或生产运行。P2许可/P5 PIT仍阻塞，U30未注册/未调度，P7未开始。


## 本轮阶段状态校准（2026-12-30）

- P2：成员源许可与可信时间字段仍未满足，自动采集/长期归档暂停。
- P3：PR #400已合入main，U13每窗knowledge_mode和逐日source_available_at/collected_at已通过显式pool白名单公开；PR #405已合入main在U30读端逐窗验证时间门禁并区分system/public重建；U30仍保持pit_eligible=false，P2/U14资格未满足。K线响应矩阵仍是显式输入的非PIT诊断，未自动接线。
- P4：PR #359已合入并通过当时精确HEAD测试；真实运行态历史尚未产生。
- P5：共享PIT引擎PR #391、OutcomeLedger PR #396和事件时间修复PR #399均已合入main；PR #403已合入main，DataMode映射与EvidenceRecord重验已通过精确HEAD CI，P2/P3严格PIT资格仍未满足。
- P6：PR #364的U30CrossBoard(mode=test)合成数据隔离生命周期烟测已合入并通过CI；不代表自然数据或生产运行。
- P7未开始；U30仍未注册、未调度、未生产运行。


## 24. P3 U13逐窗时间证据公开契约（PR #400已合入，2026-12-30）

- U13聚合器原本已逐日验证并保存`source_available_at`、`collected_at`，但窗口公开摘要没有把两者放入`continuity.daily_direction_sequence[]`，也未在每窗保留`knowledge_mode`。
- PR #400已将已验证元数据输出，并通过core/pool.py精确白名单放行；未知嵌套键、自由文本和未批准horizon继续过滤。公式、provider、单位、窗口长度和数据请求预算不变。
- `public_history_reconstruction`允许`collected_at > as_of`，仍明确标识为事后公开重建，不等于系统当时已知。
- 即使PR合入，U30仍保持`pit_eligible=false`，因为P2成员源许可/有效区间、U14历史来源覆盖等仍未解决。

## 25. P5 finding事件时间与实际入库时间分离（PR #399，2026-12-30）

- PR #399已合入main，merge `cd641ff510577b11817886951a23c5ec18a17de9`。
- replay findings的`event_time`和`first_entry_time`使用`ReplayContext.as_of`；`collected_at`保持实际写入时刻；普通运行与runlog墙钟时间不变。
- 精确HEAD Full-mode Run `52681726063` / Job `163037167241`：2328 tests / OK；Freshness Run `52681726020` / Job `163037167098` SUCCESS。
- 只修复事件时间语义，不代表adapter、DataMode映射、P2/P3数据资格或U30生产回放完成。


## 26. P5当前main DataMode适配器（PR #403，2026-12-30）

- 不把旧分支的`evidence_mode`关键字原样传入当前ReplayContext；先重验manifest、StrategyVersion、EvidenceRecord及universe evidence。
- STRICT_ARCHIVED使用collection cutoff；PUBLIC/PROXY仅在各自availability_basis/assumption_ref验证通过后允许事后采集时间，并仍要求source_available_at不晚于as_of。
- unit仅在mode=test运行，runtime code SHA/parameter SHA必须匹配，并在运行期间禁用socket网络。
- PR #403已合入main（merge `cb954a56ebb1ae24190b7a036235820a7fc6732f`，源HEAD `60c91476b91361db38423db3f5d5b8fac62ce912`）。PIT engine 25 tests、adapter 14 tests、U13 26 tests、pool 1 test、receipt 9+6+2 tests、全量2356 tests均通过；U28 pre-layout全量2356 tests通过，manifest 29 units / 0 errors / 2 warnings；Freshness Run `52684875837` 与复核Run `52684960205` SUCCESS。；不代表P2/P3严格PIT资格或生产接线完成。


## 27. U30消费U13逐窗时间证据（PR #405已合入main，2026-12-30）

- 复用U13公开的3/5/10/20窗口，不重算资金窗口；逐窗读取knowledge_mode，逐日复核source_available_at、collected_at和as_of。
- system_collected_by_asof要求采集时间不晚于as_of；public_history_reconstruction允许事后采集但明确降级标识；混合模式/缺失时间/无时区/来源晚于as_of均fail-closed。
- U30将知识模式与source_time_quality写入股票级窗口摘要和coverage；pit_eligible仍固定false，不能绕过P2成员快照许可/原子性及U14历史来源门槛。


## 28. P3 U30逐窗时间证据消费端合并回执（PR #405，2026-12-30）

- PR #405已合入main，merge `805f844b997d70aba8b8fc621d3e5180316ca87b`。
- U30按时区验证逐日source_available_at/collected_at，明确区分system_collected_by_asof和public_history_reconstruction；混合模式/缺失时间/时间顺序错误fail-closed。
- 精确HEAD全量2363 tests / OK，U30专项58 tests / OK，manifest 29/0/2，Freshness SUCCESS。
- pit_eligible仍固定false；P2许可/成员快照原子性与U14历史来源覆盖仍未解决。

## 29. P3 U14日K响应矩阵只读接线（PR #467，2026-12-31）

- **接线**：新增 `read_u14_kline_facts_for_members`，仅从现有 `market_kline_daily` manifest 的精确 `fact_kind` 读取当前交集股票事实及 `sh000001` 基准事实；不发网络请求、不回填、不写事实、不新建采集器。U30 的 `optional_facts` 声明增加 `market_kline_daily`。
- **输出**：`analyze_u30_inputs` 现在发布 `price_response_matrix` 和矩阵覆盖状态；股票/基准K线错误分别留痕。矩阵只作描述性诊断，不进入watch箱、评分、排名、推荐或跨单元裁决。
- **回放边界**：`replay != None` 时跳过当前成员K线读取，避免把当前快照用于历史回放；`pit_eligible`恒为false。
- **真实数据缺口**：U14当前 `_collect_history` 的 universe 来自 `market_all` 股票列表，不包括 `INDEX_SYMBOLS`；当前runtime-data快照没有 `market_kline_daily_sh000001`。因此当前基准状态为 `benchmark_fact_missing`，所有窗口保持UNKNOWN，不用指数实时快照伪造日K基准。
- **时间口径**：沿用U14当前 `source_available_at=交易日15:00` 的保守EOD代理字段，并明确 `conservative_eod_proxy_not_verified_publication_time`；这不是供应商真实发布时间，不满足严格PIT。后续若切换来源，必须新增独立来源时间合同，不得将历史回填伪装成当时可得。
- **状态**：代码/测试接线候选PR #467；不注册U30、不启用P2成员查询、不改U14采集器、不调度、不生产运行。P2许可与成员快照原子性、U14指数日K来源/时间/单位资格、P5严格PIT、P7生产评审仍未完成。


## 30. U13/U14资金—价格窗口同周期互验（2026-12-31）

本节只补齐已有U13资金窗口与U14价格窗口之间的显式交叉核验；不重算资金、不复制行情采集、不改变任一上游策略评分、分箱或推荐。

### 30.1 复用入口与适用范围
- 资金侧只读消费U13公开输出中的3/5/10/20交易日窗口，继续使用 `read_u13_flow_window_summary` 已有的完整性、供应商合同、CNY单位、逐日来源/采集时间和as_of校验。
- 价格侧只读消费U14现有 `market_kline_daily` manifest索引的个股/基准日K，由既有 `build_current_member_kline_response_matrix` 计算，不新建行情请求或回填。
- 本轮互验仅覆盖U30同日完整跨板块成员交集，且U13该股票必须出现在公开active前10窗口中；未覆盖股票、未公开窗口和无成员交集均保持UNKNOWN，不从U13私有库补数。
- U13每个N日资金窗口的逐日交易日期，必须与U14价格窗口 `observed_dates[1:]` 完全相同；U14的第一个观察收盘价仅作为N个价格收益区间的起点，不要求U13存在该日资金记录。两端as_of必须等于同一目标日，成员快照也必须同日。

### 30.2 互验口径
- 只有U13窗口为 `complete_descriptive`、U14窗口为 `complete_observed_window`，资金/价格日期序列完全对齐、来源时间质量可识别且关键数值有效时，才标记 `comparable_descriptive`。
- 资金方向依据U13净额符号及其既有供应商合同；价格分别比较个股绝对收益方向和相对基准超额收益方向。两项价格比较分别输出，不互相覆盖。
- 描述性关系标签为 `concordant`、`divergent`、`mixed`、`partial_concordance` 或 `neutral`；标签仅描述方向关系，不计算总分、不排序、不投票，也不改变U01–U29任一单元的原始结果。
- 任一日期、交易日序列、窗口覆盖、资金合同、价格收益或来源时间质量不合格，逐窗输出 `insufficient_evidence` 和明确原因，不补零、不用邻近窗口代替、不把UNKNOWN解释成资金流出或价格走弱。

### 30.3 输出与证据等级
- U30研究结果分别保留每个期限的资金净额/方向/供应商合同/逐日知识模式，以及个股收益/基准收益/超额收益/观察日期；同时给出资金—绝对价格和资金—相对强度两组方向关系。
- U30公开跨板块观察项分别标明数据日期、板块依据、资金依据、技术依据、风险和失效条件。来源未覆盖时必须显式UNKNOWN。
- 当前U14日K仍是 `public_history_reconstruction`，并使用保守EOD时间代理；当前成员关系也不是历史PIT成员关系。因此本互验固定标记 `descriptive_non_pit` / `pit_eligible=false`，不能用于声称当时可得或严格历史回测。
- U13供应商资金仍是分类估算口径，不等于交易所逐笔资金或真实机构账户。资金与价格同向不证明因果，方向背离也不自动否决任一独立策略。

### 30.4 验收与生产边界
- 专项回归覆盖：四个期限完整同向、资金与价格反向、交易日错位、价格窗口缺失、来源时间质量未知，以及公开观察项分别呈现资金/技术/板块依据。
- 本轮实现只在U30研究原型和合成fixture内验证；不注册U30、不加入调度、不启用成员实时查询、不修改cron/Runner/Secret/通知/交易或runtime-data。PR精确HEAD CI通过也不等于自然运行或生产验收。
- 真实基准日K、成员数据许可/原子快照、来源真实发布时间和严格PIT仍是独立未解决项。缺少任一依赖时，允许不产生可互验股票。


### 30.5 来源引用必须由可比较证据支撑（2026-12-31）

- U30观察项可以显示每期限的UNKNOWN及具体原因，但只有逐项窗口记录中实际存在 `status=comparable_descriptive` 时，才把U13资金窗口和U14日K列为本条股票的有效来源ID/证据引用；不能只信任汇总计数。
- 若互验结果为 `insufficient_evidence`、没有实际可比较窗口，或只存在占位验证对象/陈旧汇总计数，不得将U13/U14写入股票级有效来源引用；应保留UNKNOWN原因。
- 该规则防止“读取过/尝试过某来源”被误写成“该来源已为本股票提供可用证据”。不改变上游策略结论，也不把部分窗口覆盖伪装成完整互验。
- 回归测试：`test_u30_watchlist_does_not_claim_u13_u14_sources_without_comparable_windows`；必须验证即使汇总计数误报为4、但没有实际可比较窗口时，也不出现U13/U14有效来源ID或证据引用，且资金/技术依据仍显式UNKNOWN。


## 31. U30只读消费U13行业板块资金事实（2026-12-31）

### 31.1 复用边界
- U13既有公共事实 `sector_fund_flow_industry_daily` 是唯一行业资金输入；U30只声明为optional fact并通过 `facts.read_fact` 读取，不复制Eastmoney抓取、不读U13私有SQLite、不自行聚合行业资金窗口。
- 只把与U30目标交易日完全相同的行业板块行映射到同代码的行业板块上下文；概念板块没有该事实时标记not_applicable，不拿行业数据冒充概念数据。
- 同一板块/日期重复行、事实日期错位、质量状态非ok、净额非CNY、flow_definition不匹配、首次观察/采集时间缺失或顺序错误，一律不消费。

### 31.2 时间和口径
- 仅接受U13明确提供的 `first_observed_at`、`source_available_at`、`collected_at`，且首次观察等于source_available_at、source_available_at不晚于采集时间、采集时间不晚于目标日结束。
- 该端点没有可靠供应商发布时间；`source_available_at`在此是系统首次观察上界，不得描述为供应商实际发布时间或严格PIT。
- 净额必须保留CNY单位和 `eastmoney_sector_order_size_classification_estimate` 估算定义；只显示方向/金额，不与个股金额相加、不计算占比、不生成评分。

### 31.3 输出与失败语义
- U30在既有板块依据文本中并列显示板块当日涨跌幅与行业资金估算净额，并显示首次观察时间；只有存在实际合格行时才添加 `fact:sector_fund_flow_industry_daily` 来源ID。
- 缺失/过期/不合格时，行业资金明确UNKNOWN；不回退到上一日、不补零、不因概念板块缺少行业资金源而判错。
- U13采集失败分类仍由U13负责；U30只消费事实及其有限质量信息，不重试、不修改源端抓取行为。

### 31.4 验收
- 行为测试覆盖：同日有效行业行进入板块上下文和观察依据；缺少首次观察时间、事实日期错位、重复行均不进入来源引用。
- 该消费端测试只证明隔离fixture下的读取与资格检查；真实行业资金覆盖仍取决于U13下一次自然运行写入同日合格事实。U30不注册、不调度、不触发U13或U14运行。


## 32. 多策略独立角色并列与结果类型线索（2026-12-31）

### 32.1 复用策略输出
- U30在既有U01/U02/U03基础上，只读增加U04潜伏策略与U28低位预布局策略的公开输出消费；所有来源必须有与目标日相同的 `payload.fact_ref.data_date`。
- U04的recommend/candidate/watch分别保留为低位潜伏策略自己的角色；U28的recommend保留为“本单元内部优先复核”，candidate/watch/early_watch分别保留原始预布局角色。
- U01当前龙头、U02补涨替补、U03历史老龙头再激活仍保留各自身份语义；U03策略输出不证明历史龙头身份。
- 不读取任何单元私有SQLite，不从其他单元复制分数，不跨单元排序/求和/平均/投票，不修改源单元的箱体或建议。

### 32.2 结果类型线索（并列，不是中央评级）
- 出现U04或U28原始低位策略角色时，附加“低位观察”类型线索。
- 只有U01或U02的同日recommend策略角色，才附加“潜在龙头”类型线索；U03再激活角色不能单独触发该标签。
- 没有上述类型线索的独立候选/观察或跨板块关系项，归入“重点观察”。
- “中位启动”当前不自动生成：必须先有可用的板块历史价格位置/指数K线与合格资金证据；U14指数历史日K和严格时间资格尚未满足，不能用板块当日涨跌幅代替价格位置。
- 多种类型可以同时出现；类型由原始来源角色直接映射，不按分数、不按来源数量、不做多数表决。统一输出类型为 `cross_unit_strategy_watch`，避免低位策略结果被误标为龙头竞争结论。

### 32.3 验收
- 同一股票同时出现在U01 recommend、U04 recommend、U28 early_watch时，U30保留三个独立来源与原角色，并并列标注“低位观察、潜在龙头”；候选类型和无中央投票范围不变。
- 上游输出日期不是目标日时必须排除；来源缺失不以其他单元的分数或旧结果补齐。
- 当前代码仍是U30研究原型；该映射的合成fixture测试不证明U04/U28在同一真实交易日均有有效生产公开输出。


## 33. 2026-12-30/31真实公开输出核对（只读快照）

### 33.1 独立策略公开输出
runtime-data只读HEAD `5f21798405bec49b5cfd6a93d4ea6352890a5d28` 中，U01/U02/U03/U04/U28五份公开输出的 `data_date` 与各自 `payload.fact_ref.data_date` 均为 `2026-12-30`。离线按symbol并集核对得到74个唯一标的，其中15个至少出现在两个独立单元公开箱体中。按本蓝图角色映射，54个具有U04/U28低位策略角色、2个具有U01/U02同日recommend角色、19个落入重点观察回退类；类别允许重叠。**这只是公开输出静态交集审计，不是U30运行结果、不是独立盲测，也不是选股推荐。**
- U01：recommend 2、candidate 3。
- U02：recommend 0、candidate 4。
- U03：recommend 4、candidate 8、watch 15。
- U04：recommend 0、candidate 2。
- U28：recommend 10、candidate 21、watch 31、early_watch 0。

### 33.2 U13行业资金真实运行缺口
- 2026-12-30 afterhours自然回执：U13 Run `u13_fund_flow-20261230230145-b8f8f7`，status=partial，`run_mode=same_day_afterhours_replay`，`sector_fetch_status=board_list_failed`，`sector_linkage_fact_available=false`，行业板块覆盖0、联动标注0、未知47。
- 2026-12-31 premarket自然回执：U13 Run `u13_fund_flow-20261231075328-c89401`，`run_mode=stale_or_nontrading`；前10公开窗口3/5/10/20日各9/10完整；行业板块采集未可用。该模式不是新的行业采集成功证据。
- runtime-data树中未发现 `sector_fund_flow_industry_daily` 事实。因此U30新增消费端目前只能输出UNKNOWN，不能产生真实行业资金依据。PR #476只补充诊断/时间质量合同，不应被描述成已修复本次自然运行的板块列表失败。

### 33.3 U14与U30实际边界
- runtime-data当前快照可见186份个股 `market_kline_daily` 最新事实，但无 `market_kline_daily_sh000001` 基准事实；U13/U14资金—价格同周期真实互验仍不成立。
- runtime-data未发现U30公开输出；U30仍未注册、未调度、未自然运行。成员数据许可/完整同日成员快照也未获准/未验证。
- 上述事实只用于明确当前阻塞，不得回填为U30结果或通过合成fixture替代。


## 34. U10/U11事件与题材公开输出可连接性审计（2026-12-31）

为避免U30重复采集公告/题材事实，本轮只读检查runtime-data公开输出与U10/U11当前发布契约：

- U10 `u10_announcement` 同日公开输出含12个 `symbols[]` 项，字段只有symbol/name/categories/published_at，payload级 `fact_ref` 指向market_all；不含公告标题、原文URL、逐条公告来源或原文证据。U30可把它视为“公告类别线索”，不能把类别标签当作已核验订单/政策/监管事实，也不能生成可追溯原文事件。
- U11 `u11_theme_sentiment` 同日公开输出含2个 `hot[]` 项，字段只有name/score；payload级仅有一个primary `fact_ref`。U11内部hot集合来自concept+industry合并列表，单项没有board_code/kind/逐项fact_ref，且一个primary fact_ref不足以证明每个hot项的来源类型和日期。U30不能仅凭板块名称/热度分数把它强行映射到行业或概念事件。
- U12/U29在该runtime-data快照中没有对应latest公开输出；本轮不据此推断单元故障，也不从私有库补读。
- 因此本PR不消费U10/U11的弱可连接字段作为正式板块事件证据，不改U10/U11输出schema、不重复抓取公告/题材、不把缺少原文或板块代码的标签升级为事实。后续如需接入，须由对应单元在独立职责内提供最小、逐项、可追溯的公开证据引用（U10逐公告标题/URL/发布时间/类别；U11逐板块board_code/kind/data_date/fact_ref），再由U30只读连接。


## 35. 板块事件历史窗口覆盖核对（2026-12-31）

runtime-data只读树中的 `boards_industry` 与 `boards_concept` 事实目前仅见 `2026-12-28`、`2026-12-29`、`2026-12-30` 三个日期。当前 `build_board_event_timeline` 只比较最近两次已观察日涨跌幅，输出日涨幅变化百分点及自然日间隔；它不是板块累计收益，也不是3/5/10/20交易日窗口。

- 三个日期即使数量为3，也必须由交易日历确认覆盖连续，不能自动当作完整3交易日窗口。
- 5/10/20日板块窗口目前没有足够历史事实；成交额占比、内部扩散度和相对大盘强弱也不能从单日快照推断。
- 因此当前U30不得把日涨幅加速度当作板块启动阶段或中位启动依据；不得把缺少窗口解释为板块不强。
- 后续只有在同一板块代码、同一来源合同、交易日完整、来源时间可识别且大盘基准覆盖合格时，才可逐窗增加板块表现；缺任一依赖仍UNKNOWN。

## 36. 板块事件只接受质量合格快照（2026-12-31）

- `flatten_board_facts` 保留每份板块事实的质量状态；`build_board_event_timeline` 只允许明确标记 `quality_status=ok` 的事实参与同日去重、日涨幅变化描述和成员查询候选。
- 明确标记 `degraded`、`unknown` 或其他非 `ok` 的快照仍计入原始快照覆盖，但不参与事件时间线；覆盖中单独记录 `board_event_quality_excluded_snapshots`。
- 纯函数入口自身采用fail-closed：缺失质量字段与 `unknown` 一律排除；测试fixture也必须明确声明 `quality_status=ok` 才能进入时间线。真实事实经flatten后会把缺失质量映射为 `unknown`。
- 该规则只提高板块事件证据门槛，不推断交易日连续性，不把日涨幅变化升级为累计收益/板块启动，也不改变策略评分、注册或生产状态。

## 37. U13/U14互验日期、算术与来源链闭合（2026-12-31）

- U14每一期限必须满足 `first_date == observed_dates[0]`、`last_date == observed_dates[-1] == as_of`，并继续与U13逐日资金日期序列精确对齐；任一窗口元数据矛盾只将该期限降级为 `insufficient_evidence`。
- 互验入口重新验证 `excess_return_pp == stock_return_pct - benchmark_return_pct`，考虑四位小数舍入允许绝对误差不超过0.00011个百分点；超差时该期限不得参与方向判断。
- U13引用透传公开输出真实的 `published_at/run_id/rule_version`（有值才写），并保留可用 `payload.fact_ref`；U14引用透传实际个股与基准 `market_kline_daily` fact_id/fact_version/data_date/collected_at/source_timestamp。缺失字段直接省略，不生成 `missing` 或 `fact_manifest` 占位来源。
- U30自身纯函数生成的策略角色引用只记录可证明的 `unit_id/box/data_date/rule_version`，不伪造运行ID或发布时间。
- 板块事件时间线只接受 `quality_status == "ok"`；缺失质量字段与明确 `unknown/degraded` 同样排除。此门禁独立于flatten的字段默认值，防止未来调用方漏传质量元数据。
- 上述检查均为研究描述性证据门槛，不改变29个单元职责、资金/技术策略评分、注册/调度/生产状态，也不把U14非PIT历史重建升级为严格PIT。

## 38. U14个股/基准日K按单事实质量准入（2026-12-31）

- U30读取U14日K时，成员股事实与基准事实分别要求 `quality.status == "ok"` 且 `knowledge_mode=public_history_reconstruction`；缺失或非ok时，该事实不进入价格矩阵，相关期限保持UNKNOWN。
- 不因整个滚动manifest的 `quality.status=partial` 一概拒绝所有成员事实：manifest的partial可能只是全市场滚动覆盖尚未完成；但每个被消费的成员/基准事实必须独立通过自己的质量检查。manifest只用于确认事实类型/成员索引，不替代单事实质量。
- 当前runtime-data只读快照（`5f21798405bec49b5cfd6a93d4ea6352890a5d28`）中U14最新输出日期为2026-12-30，`market_kline_daily` manifest质量为partial、source_timestamp缺失，且没有 `market_kline_daily_sh000001` 基准路径；因此不能形成真实U13/U14互验。该观察不证明所有个股子事实均不合格，只说明当前缺基准且manifest覆盖不完整。
- 新增负向测试分别覆盖成员事实质量partial与基准事实质量partial；该规则只提高U30消费门槛，不修改U14采集、universe、调度或策略。



## 39. U13/U14逐项血缘闭合与manifest身份一致性（2026-12-31）

U30只有在以下引用全部真实、完整且可回读时，才可把某期限标记为 `comparable_descriptive`：

- U13公开输出引用必须包含真实 `run_id`、`rule_version` 和可解析的完整系统发布时间 `published_at`（仓库当前保存为上海本地时间字符串，不强制要求显式时区偏移）；发布时间日期必须与本次 `as_of` 一致。缺任一字段，该期限降为 `insufficient_evidence / u13_output_ref_unresolved`。
- U14个股与基准两份事实引用必须分别包含真实 `fact_id`、64位十六进制 `fact_version`、精确的逐标的 `kind=market_kline_daily_{symbol}` / 基准 `kind=market_kline_daily_sh000001`、同一 `as_of` 的 `data_date` 和可解析的完整采集时间（允许仓库`core.clock.now_iso()`生成的上海本地无偏移字符串）；`fact_id`前缀必须与`kind`一致。缺失或错配任一字段不得升级互验结果。
- 读取U14 K线时，manifest entry中的 `fact_ref.fact_id/fact_version/kind/data_date` 必须与实际读取到的事实逐字段一致；仅凭symbol与fact_kind命中不够。manifest身份缺失、版本错配或日期错配时，该成员/基准事实保持不可用，不回退到未索引事实。
- `source_timestamp=missing` 不因上述身份闭合而升级为供应商真实发布时间；价格数据仍是公开历史重建，保留 `pit_eligible=false`。
- 对外`source_ids`必须从已验证的实际`evidence_refs[].kind`派生，个股与基准分别保留`fact:market_kline_daily_{symbol}`和`fact:market_kline_daily_sh000001`；不得用通用`fact:market_kline_daily`掩盖具体事实身份。`source_ids`与`evidence_refs`必须指向同一批已通过准入的事实，不能只在展示层补写来源。

负向回归必须覆盖U13的run_id/published_at/rule_version缺失、U14个股/基准引用缺失、首个观察日元数据缺失、manifest事实版本错配。此门禁只提高研究证据质量，不代表U13行业资金恢复、U14基准来源可用、PIT合格或U30生产准入完成。



## 40. 2026-12-31午间自然回执复核（runtime-data只读）

本节仅记录最新自然公开运行的真实状态，不把回执覆盖或个股资金窗口完整误读为U30可互验：

- runtime-data HEAD：`0510a2d995374bf0dbe1d2b2a9b2c9eab9b40035`。
- 最新watchdog自然回执：`data/logs/ci_watchdog_20261231_123735_017242_52902601713.json`，workflow Run `52902601713`，`group=watchdog`、`mode=normal`、`phase=noon`、`status=done`。
- U13回执Run `u13_fund_flow-20261231123735-aae95f`，`live_intraday`、目标日2026-12-31：51个标的被跟踪、43个有历史覆盖、8个未覆盖；优先目标10/10覆盖，28个标的的3/5/10/20日窗口均完整。**但U13公开输出前10活跃标的中，每个期限只有4项complete、2项unit_unverified、4项insufficient_data**，不能把全体覆盖计数替代逐标的窗口资格。
- U13时间证据：full timestamp记录0、date-only记录3360、unclassified记录5762；cross-source sign检查0。行业联动仍失败：`sector_fetch_status=board_list_failed`、`sector_linkage_fact_available=false`、行业板块覆盖0、标注0、未知51、当次行业查询失败2。
- 同一watchdog中的U19复核Run `u19_double_check-20261231123856-02068f`：`sector_flow_available=false`、`sector_flow_failure_category=provider_transport`、快照行0、行业查询失败10、联动标注0。它是独立单元的诊断回执，不等于U13行业资金恢复。
- U14最新公开输出Run `u14_market_feed-20261231105612-bbac68`，data_date 2026-12-31；`market_all`质量ok，`indexes`源时间存在，但`market_kline_daily`滚动manifest质量仍为partial、source_timestamp=missing。runtime-data中未发现`market_kline_daily_sh000001`，也未发现`sector_fund_flow_industry_daily`事实。
- runtime-data中仍没有U30公开输出；因此没有自然U30结果、没有合格的U13行业资金—U14基准价格同周期互验，也不能生成中位启动结论。

本次只读复核没有触发运行、探针、重试或数据写入。U13个股窗口局部完整、U14存在部分个股K线，均不能替代行业资金事实、指数基准K线、逐项血缘闭合和U30自然回执。缺口继续保持UNKNOWN/不可互验。



## 41. 精确HEAD回归失败复盘与证据引用修正（2026-12-31）

本轮PR CI曾暴露两类测试口径问题，均在研究分支内修正，不涉及真实来源探针或生产事实写入：

- 时间字段：U30最初将U13 `published_at` 与U14 `collected_at` 按必须带时区的时间解析；但仓库 `core.clock.now_iso()` 实际返回上海本地无偏移字符串。receipt-lineage精确HEAD检查因此失败。现改为要求完整、可解析、日期与as_of一致的系统时间字符串；不伪造时区偏移，也不把系统采集时间升级为供应商源时间。新增本地无偏移时间正向回归。
- 事实身份：U14实际K线事实的kind是逐标的 `market_kline_daily_{symbol}`，基准为 `market_kline_daily_sh000001`，不是通用manifest kind。U30互验引用与source_ids必须保留这两个实际事实身份。更新测试fixture与source-id断言，并新增直接断言确保evidence_refs保留个股/基准kind。
- 当前已完成的上一精确代码HEAD `80f131cbbab52018825f9d07691300c13acbc95e`：U30专项85 tests / OK；全仓库2900 tests / OK；receipt-lineage Run `52903832215` / Job `163784744495` SUCCESS；unit-tests Run `52903832123` / Job `163784744207` SUCCESS；branch freshness Run `52903832134` / Job `163784744536` SUCCESS，compare 17 ahead / 0 behind。
- 上述CI只证明该精确HEAD的沙箱测试；当前分支随后有一笔仅增加本节第39节source-id文档规则的文档提交，必须对新HEAD重新跑CI，不能沿用父HEAD的绿色状态。

修复后仍不证明U13行业资金恢复、U14指数基准可用、PIT合格、U30自然运行或生产准入完成。


## 42. 交易日历闭合与非工作日工程推进（2026-12-31）

U30的3/5/10/20日价格响应窗口不能仅凭基准K线“有N+1条记录”就称为N个交易日。若个股和基准同时漏掉同一个交易日，旧的逐行对齐仍可能把不完整窗口误报为完整。

本节收紧为：

- U30通过既有统一服务 `core.calendar.is_trading_day()` 校验基准窗口内每个自然日；逐日状态必须可知，且交易日集合必须与观测的N+1个收盘日期完全相同。
- 观测日期落在周末/休市日时拒绝该窗口；漏掉日历确认的交易日时标记 `insufficient_observed_sessions / benchmark_missing_calendar_session`；日历状态未知时保持 `UNKNOWN / exchange_calendar_unknown`。不在U30复制交易日历、不用周一至周五硬编码、不用数据行数替代交易日完整性。
- 价格窗口只有在 `session_basis=exchange_calendar_verified` 时，才允许进入U13/U14逐期限互验；否则该期限为 `insufficient_evidence`。这只提高描述性窗口的日期完整性，不改变 `pit_eligible=false`，也不把公开历史重建变成PIT。
- 非工作日工程验证使用仓库已版本化的交易日历、固定历史日期夹具和隔离单测；不调用实时行情接口、不生成或覆盖生产runtime-data、不生成生产主报告、不触发生产组。真实供应商质量、当日数据新鲜度和自然运行仍留待交易日证据。
- 非工作日不阻断无行情依赖的代码审查、契约/负向测试、历史回放和隔离修复；反过来，测试通过也不得被表述为真实数据恢复或自然运行验收。

本节新增负向覆盖：周末日期混入、2027-01-01元旦休市日混入、日历交易日缺失、日历返回UNKNOWN、互验输入缺少已验证日历基准。测试夹具按 `core.calendar.list_trading_days()` 生成交易日期，不再用连续自然日伪装交易日。


## 31. U30板块事件观察间隔与交易日连续性（2026-12-31）

- 观察只保留`quality_status=ok`的板块快照；degraded/unknown/missing质量不能参与事件加速/减速。
- 两次观察必须由`core.calendar.is_trading_day`验证为有效交易日，且闭区间恰有2个交易日，才允许标记`daily_return_accelerating/decelerating/unchanged`。
- 跨过缺失交易日时仍保留两点差值，但状态为`observed_return_delta_nonconsecutive_sessions`；日历未知为`observed_return_delta_calendar_unknown`；非交易日观察为`observed_date_not_trading_day`。
- 两条观察但任一日涨跌幅缺失时为`observed_change_unavailable`，不得误报为单次观察。
- 输出`observation_interval_trading_sessions`、`observation_sessions_consecutive`、`delta_interpretation_status`供消费者明确区分；不改变U30评分/推荐，也不注册或调度U30。


## 41. U13逐日方向序列与连续性统计一致性（2026-12-31）

- U30读取U13已聚合窗口时，除校验正/负/平天数总和与逐日序列一致外，还必须复核三个方向比例是否等于对应天数除以窗口长度（按U13四位小数精度）。
- 最长正/负连续天数、末尾正/负连续天数，必须从同一逐日方向序列重新计算并与U13发布字段一致；净方向末尾连续天数必须按窗口净额方向复核。
- 任一统计与逐日序列矛盾，该期限标记 `window_contract_incomplete`，不得继续进入U13/U14互验。U30只复核公开字段，不重新聚合原始资金、不修正U13输出。
- 回归覆盖比例错配、连续天数错配、净方向与末尾连续天数错配；该校验仅提高消费端内部一致性，不提升source timestamp、供应商真实性或PIT等级。


## 42. U13净额两位小数舍入后的方向歧义（2027-01-01）

- U13先用未舍入窗口净额计算`direction`与`net_direction_trailing_streak`，公开`net_amount`再舍入至两位小数；小额正/负净额可能公开为`0.00`而方向仍为`net_inflow`/`net_outflow`。
- U30不得从舍入后的零值反推原始方向。金额为零且方向非`balanced`时，输出`window_contract_incomplete`及`net_direction_sign_unverifiable_after_rounding`；不修正上游、不把方向歧义当成方向错误。
- 金额为零且方向为`balanced`时，仍按逐日序列检查连续统计；非零净额继续验证方向与净额符号一致。
- 该规则仅降低不可独立验证窗口的证据等级，不修改U13生产聚合、评分、PIT、注册或调度。

### 30.6 混合行业/概念成员的相对表现不得合并成单一均值（2026-12-31）

- 同一股票可能同时属于行业板块与概念板块；两类指数/板块具有不同成分定义和编制口径，不得把两者日涨跌幅直接平均后作为一个“所属板块均值”。
- U30逐板块输出同日个股相对该板块涨跌幅差（百分点），保留每个板块独立上下文。
- 只有成员板块全部同日、涨跌幅均有效且板块kind一致时，才保留兼容字段 `relative_to_board_mean_change_pct`，并明确为同类板块的描述性均值；混合kind时置空，状态为 `mixed_board_kinds_not_aggregated`。
- 缺任一板块同日事实时仍整体置空，不对部分板块求均值。逐板块差值也只有个股与该板块均有同日涨跌幅时才输出。
- 该规则不生成排名/评分，不判断因果，也不改变U01–U29策略输出；回归覆盖混合kind不聚合与同kind兼容均值。

### 30.7 同一板块同一观察日重复快照禁止成员并集（2026-12-31）

- 成员交集构建按 `(kind, board_code, snapshot_date)` 识别快照身份；同一身份在输入中出现两次或以上时，该身份下所有快照整组排除。
- 不得把同一板块不同采集时刻的成员列表取并集，也不得擅自选择其中一份作为代表；因为输入未提供可证明的快照版本/原子替代关系。
- 其他唯一板块快照仍可独立参与研究；相同board_code但不同kind（行业/概念）属于不同身份，不互相误伤。
- coverage增加重复身份数及被排除快照数，避免把“complete分页”误读成“唯一、原子、时间一致快照”。
- 该规则不升级snapshot_atomic、source_time_quality或PIT资格；当前非原子成员仍只是同日研究候选，不是历史有效成员事实。

### 30.8 跨板块成员快照的采集时刻与原子性单独标注（2026-12-31）

- 各板块成员端点分别分页获取；即使每个板块分页总数前后相同，也不能据此推断多个板块在同一时刻形成原子联合快照。
- 交集结果保留每个板块的 `collected_at`、单板块 `snapshot_atomic` 与 `temporal_provenance_status`；同时输出跨板块原子性状态、采集时间一致性状态。
- `same_collection_date`只代表日期一致，不代表采集时刻一致；跨板块联合快照原子性固定为false，除非未来供应商提供可验证的共同快照令牌/版本合同并另行实现验证。
- 当前Sina端点仍为`count_reconciled_non_atomic`，应标为`non_atomic_current_snapshot_candidate`；不得把它提升为已验证成员关系或PIT事实。
- 价格响应矩阵继承上述成员完整性字段，并明确写入限制；当前成员只能作为非PIT研究候选。

### 30.9 原子性布尔值与采集时间必须保留UNKNOWN三态（2026-12-31）

- `snapshot_atomic`只接受明确布尔值；true、false、缺失/非法必须分别保留，禁止把缺失转换成false。
- `collected_at`必须是带时区的可解析时间后才能参与采集时刻一致性判断；缺失、无时区或非法格式统一标记`collection_timestamp_missing_or_invalid`。
- 聚合状态区分`all_individual_board_snapshots_atomic`、`non_atomic_current_snapshot_candidate`和`snapshot_atomicity_unknown`。
- 即使每个单板块快照均为atomic，也不自动意味着跨板块联合快照atomic；`membership_cross_board_snapshot_atomic`仍固定false。

### 30.10 龙头竞争角色必须继承成员交集完整性（2026-12-31）

- U30龙头竞争观察不得仅凭“成员日期相同且关联板块不少于两个”赋予普通跨板块成员角色。
- 明确非原子成员交集使用`u30_non_atomic_cross_board_membership_candidate`；缺失/非法原子性使用`u30_cross_board_membership_integrity_unknown`。
- 只有显式`membership_cross_board_snapshot_atomic=true`且各板块原子性状态一致时，才使用`u30_same_date_atomic_cross_board_member_watch`。
- 输出`membership_evidence_status`供后续审查；U30角色仍为研究观察，不代表正式龙头身份、历史PIT或交易信号。

### 30.11 龙头竞争连续性与缺席判断必须双重校验（2026-12-31）

- 每条观察保留上次事实日期、两次观察之间的交易日数及连续性状态；同一事实日期重复运行只能标为`same_observation_date_rerun`，不得冒充跨日持续。
- 只有上次和本次均为已确认交易日，且闭区间恰有两个交易日，才标记`consecutive_trading_sessions`；缺日、非交易日或日历未知分别保留状态。
- “未出现在本次公开摘要”仅在此前贡献该角色的所有U01/U02/U03来源均提供本次同日有效输出、且相关角色箱结构有效时成立；来源缺失或日期错配只标为`not_observed_due_to_source_coverage_gap`。
- U30成员交集缺席无法仅凭空列表确认成员覆盖，因此不能单独据此判定退出。
- 缺席标记按不同事实日期计周期；同一事实日期重复运行保留标记，只有后续不同日期且来源覆盖完整时才退役。
- 所有状态均为公开输出观察连续性，不代表股票地位、正式龙头身份、交易信号或真实业务退出。

- 只有`consecutive_trading_sessions`且角色集合相同时，状态才允许为`persisting`；同日重跑改为`same_date_rerun`，跨缺口重见改为`reobserved_after_gap`，日历未知或前次日期缺失分别降级，不再把“最近两次输出角色相同”直接描述为连续持续。

- 若先前只是`not_observed_due_to_source_coverage_gap`，恢复完整来源后的第一个新事实日必须先形成确认缺席标记；不能把未确认缺席直接当作已完成的一周期并立即退役。退役只允许发生在“已确认缺席标记”之后的下一个不同事实日，且来源覆盖完整。


### 30.13 U30诊断矩阵的共享池发布契约（2027-01-01）

- `price_response_matrix` 与 `fund_price_cross_validation` 不再只停留在 `analyze_u30_inputs()` 的内存结果；`U30CrossBoard.analyze()` 将两者显式挂入公开 `publish` payload。
- 价格矩阵同时保留逐板块 `board_context`、`relative_comparison_status` 与逐板块超额差，避免混合行业/概念均值修正只在内存中生效。
- `core.pool.safe_public_payload()` 仅开放明确的矩阵字段、3/5/10/20窗口键和受控嵌套字段；未知字段仍剔除。
- `UnitBase.run → pool.publish → safe_public_payload → read_output` 端到端测试验证诊断矩阵与龙头观察连续性元数据实际可被消费者读取，同时验证未授权字段仍被过滤。
- 该发布契约不改变U13/U14来源、不提升PIT、不产生综合分数/排名/投票/交易信号，也不注册或调度U30。


### 30.14 前向结果标签生成器（2027-01-02）

- 复用已合入main的PITBacktestEngine、OutcomeLabel、DataMode和成熟度校验；只新增独立 `research/pit_backtest/outcome_labels.py` 纯函数，不复制引擎/账本/adapter。
- 决策时间冻结在次交易日09:30–09:35；无分钟成交执行证据时只使用该日收盘价作为明确的代理入场，`entry_execution_is_proxy=true`、`actual_fill_proven=false`。
- 结果窗口从随后交易日09:30开始，计算1/3/5/10/20交易日收益、MFE、MAE；标签成熟时间为结果区间结束后的下一交易日09:30。
- 交易日历必须递增且唯一；缺失中间bar不跳过；时间戳无时区、价格非有限/非正、OHLC不一致均fail-closed。
- 输出严格outcome-only，`not_passed_to_strategy=true`；不修改策略features、权重、阈值、推荐或交易行为。该helper不证明真实成交、source_available_at或provider许可，U30 `pit_eligible`仍保持false。


## 当前main合并状态（2027-01-02）

PR #568已合并U30跨板块成员/龙头连续性/缺失区间/混合板块相对完整性/资金价格证据与公共池白名单；PR #570合并的PIT前向结果标签仅为outcome-only研究工具，`actual_fill_proven=false`、`not_passed_to_strategy=true`。U30尚未注册、调度或生产运行，P2数据许可与source_available_at仍未核实，`pit_eligible=false`。
