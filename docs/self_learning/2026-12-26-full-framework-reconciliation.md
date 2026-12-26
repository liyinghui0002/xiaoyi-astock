# 全小艺选股实际大框架复核｜2026-12-26

## 审计口径与当前主线
- 业务基线：liyinghui0002/xiaoyi-astock main HEAD 60fad9ab91aa405b1891e1dc9e2535cefdc8caed；主仓公开、默认分支main。
- 云仓：liyinghui0002/ai-cloud-workstation，private；公共验证仓：liyinghui0002/a-share-cloud-runner-test，public。已实际读取GitHub仓库元数据确认可见性，不以仓库名称推断职责。
- 本次读取：docs/blueprint.md、docs/architecture.md、docs/deployment.md、docs/cross-repository-architecture.md、PROGRESS.md、ERRORS.md、28单元闭市矩阵、当前并行工作台账、U13历史资金源审计、Issue #61/#68/#74、开放PR及其HEAD/文件范围/Review。
- 本次为文档/代码候选与历史资料审计；未运行生产单元、未触发生产schedule、未读取U08私有数据、未合并PR、未修改生产配置。

## 大框架判断
- 业务目标仍为全市场选股+Position-T/Candidate-T+多时段观察+情报+复盘学习+用户展示；五类选股策略、妖股雷达、遗漏/曲线扫描保持独立发现、独立评分、独立历史。
- U01–U27正式业务单元，U28为独立研究观察单元；公共facts/pool是跨单元公开信息通道；各单元私有状态独立、失败隔离。U08持仓及私有状态不进入公共Runner/共享池。
- 资金行为优先，多维共振为基础，政策/资讯辅助；供应商资金分类、盘口快照、OHLCV代理不得包装为交易所真实主力账户。
- 协调层仅做登记、窗口、生产者/消费者顺序、回执对账、缺失补跑与状态汇总；治理层只读观测血缘、质量、版本、故障、案例成熟度与通知回执。不得变中央门禁、中央评分或交易决策。
- 闭市/周末可开发测试和允许的情报采集；非交易时段不发送行情通知。U27当前只生成简报，外发仍default-off。

## 已实现并在main的能力（本次回读）
- M1–M10公共基座、共享池、27正式单元及U28研究入口已在PROGRESS中有建成记录；此为代码/架构状态，不等于每单元持续生产健康。
- PR #77 U26案例持久化基础已合并；PR #114 U23/U24/U25多阶段复盘已合并；PR #115公共池递归净化已合并；PR #118 N3跨日回执保留已合并；PR #120 G1/G2只读治理观测已合并；PR #78 U13/U14资金/行情基础补强已合并。
- G1/G2为只读、continue-on-error；28 units manifest 0 errors/19 warnings是此前精确验证结果，不代表自然生产回执完整。
- U13主线已有个股资金历史与3/5/10/20交易日窗口基础；供应商估算、数据缺日/时点不明时保持UNKNOWN/partial。
- U14主线已有全市场快照/指数/板块采集及部分逐股日K历史轮转；source_timestamp必须来自同一来源可信完整时间，不能用采集日期伪造。
- U26案例跨workflow持久化代码已合入，但自然生产cases.jsonl生成和后续workflow restore/readback仍待验收。
- U23–U25代码已合入，真实normal运行、U24事实覆盖/样本成熟度、U25跨月成熟样本仍待自然回执。
- N3保留窗口已合入，真实runtime-data跨日save/restore回读仍待自然周期。

## 历史成果对账：U13板块资金能力
- 2026-12-23主仓自学习文档已审计资金数据源；Issue #61也已有U13资金能力拆分与行业/个股资金联动要求。
- 用户Library中的README_v443.md记录v4.4.3曾接入AKShare同花顺个股/行业/概念即时资金排行；test_confirm_v442.py包含个股历史资金流（AKShare stock_individual_fund_flow）、新浪个股/行业/概念资金排行、腾讯五档承接代理与板块复核。旧代码中的供应商口径、调用窗口和运行环境与当前主仓并不等价，不能直接宣称已具备当前U13历史板块适配器。
- 因此PR #131不是“首次研究板块资金源”，但其独立行业/概念历史日级适配器仍可能是新能力；需先对照旧代码可复用部分、字段口径、覆盖、历史时点和API真实连通，再决定保留/迁移/关闭。当前暂停生产接线，不自动合并或删除PR。
- 旧v4.4.2的资金窗口与即时板块排行不等于PIT历史板块资金序列；旧脚本也不能不经迁移就接入当前facts/pool。

## 当前开放PR与依赖
- #128 U13重复流水隔离/交易日窗口校验：Open、非Draft、mergeable；本轮补强E-140统一日历override，最终HEAD 4c8763d31c401c07d8b03b6942d6217dd6a63014，Run 51885112459 / Job 160413358462 SUCCESS，249 tests OK，manifest 28 units/0 errors/19 warnings；未独立Review、未合并，生产未验证。
- #130 U13 afterhours独立资金历史采集：Open、非Draft、mergeable；代码/测试SHA 4b9010b... Run 51876614777 / Job 160385932113，244 tests OK；最终HEAD仅文档追加；未独立Review、未合并。#128/#130均修改units/u13_fund_flow.py，必须串行集成、每次追main重测。
- #129 U14原始ticktime格式诊断：Open、非Draft、mergeable；本轮补强E-139非字符串ticktime防TypeError，最终HEAD 67741d4d71b03681f5f74372b6808f5f2e476c03，Run 51884967626 / Job 160412892730 SUCCESS，245 tests OK，manifest 28 units/0 errors/19 warnings；source_timestamp缺完整可信时间仍missing；未独立Review、未合并，真实行情未验证。
- #131 U13行业/概念板块历史资金适配器：Open、非Draft、mergeable；Run 51881503921 / Job 160401665974，249 tests OK；未真实API连通/全板块覆盖/生产接线；历史功能对账完成前暂停扩展。
- #121日历watch入口修复、#123 G3/G4、#124 U15周末全球资讯、#125 watchdog回执与live-test隔离、#126启动自检文档均Open未合并且没有独立Review。#123/#124/#125共同修改test-pre-layout.yml，必须串行集成并分别追main精确验证；#121相对独立。#126只涉及AGENTS/PROGRESS/自学习文档。
- 云仓PR #152任务索引/Issue claim集成Open未合并；公共只读沙箱118/118+118/118通过，但active index仍inventory incomplete/READY=0、生产D1/Worker未部署，未真实派发。
- 云仓PR #160治理回执同步Open/Draft未合并；本次云仓分支只改治理/进度文档，不代表云仓main已同步。

## 业务缺口与优先级（按用户业务价值）
### P0-A：U13资金证据闭环
先完成#128/#130串行独立审查与集成；核实U13个股历史资金3/5/10/20窗口在新main后的首个自然运行；板块历史适配器先对照v4.4.2/v4.4.3，再决定#131是否迁移复用；确认供应商字段单位、来源时间、交易日完整性、失败隔离与coverage。资金指标保持供应商估算，不做真实账户资金宣称。
### P0-B：U14市场事实完整性
先完成#129对真实自然回执的ticktime格式核验；继续补逐槽位快照历史、日线/分钟线覆盖、复权/停复牌/ST状态、市场广度与来源健康度。任何来源缺时间或缺覆盖均标partial/UNKNOWN，不造时间、不用其他源时间代填。
### P0-C：生产时序与新鲜输出
核对schedule→watchdog→group→unit→fact/output→runtime-data的完整链路；不能把workflow SUCCESS或历史latest当作当日业务完成。自然afterhours、U15周末global_collect、U27新鲜简报与跨日runtime-data恢复必须各自有run_id/fact_date/source时间证据。
### P0-D：U26/U23-U25真实学习闭环
代码基础已在main；下一步不是再造案例模块，而是等/核对自然生产cases.jsonl、后续workflow恢复、案例去重与成熟结果；U24 3/5/10/20/60前向窗口与相对指数覆盖、U25样本量成熟度需自然数据证据。学习只提建议，不自动调权。
### P1：轻量协调/治理与通知
G1/G2已在main；继续验收N3跨日回执真实恢复、G3 consumed_fact_ids自然血缘、G4案例成熟度/通知状态。U27不外发；任何发送worker/渠道/Secret/cron都需单独授权与quiet-window验证。
### P1/P2：其余策略与研究单元
U01–U07、U09–U12、U15–U22、U28保持独立；优先做真实输入覆盖、运行回执和候选质量评估，不重写已跑通策略。U28研究结果不得混为正式生产评分。

## 本轮下一步执行顺序
1. #128/#130串行审查与精确HEAD/Review回执；不自动合并。
2. #129真实ticktime回执诊断，未取得自然回执不改源时间语义。
3. 对照旧v4.4.2/v4.4.3与#131，形成复用/迁移/缺失判定。
4. 核对U26/N3/G3/U15/U27下一自然生产回执；预约检查点不能阻塞独立任务。
5. 所有变更分别回写主仓PROGRESS/ERRORS/自学习、Issue #61/#74和云仓任务板；写后回读SHA。

## 验收边界
本次为跨文档、历史脚本、主线与候选PR静态核查。已读取上述文件与PR元数据；未执行新单元测试、未验证真实外部API、未完成生产自然运行。候选CI成功仅代表候选HEAD隔离测试通过。不得将本审计写成生产验收或PR已合并。


## 历史四周期脚本与当前主仓的精确功能对照（2026-12-26补充）

### v3.7（Library：test_confirm_v37.py）
- 有个股动态资金流：AKShare stock_individual_fund_flow，提取主力净额/占比，最多取最近5个有效观测，计算正值天数和5日均值；数据缺失时独立返回available=false，不影响旧评分。
- 有申万行业日线指数数据与行业相对收益（行业价格周期），但检索的v3.7脚本没有行业/概念板块资金净流入历史序列。其资金评分主体仍包含OHLCV代理，不能视为完整真实资金行为系统。

### v4.4.2（Library：test_confirm_v442.py）
- 个股历史资金：AKShare stock_individual_fund_flow取最近5行；可选Tushare moneyflow回退，同样是个股，不是行业/概念历史流水。
- 板块即时资金：新浪MoneyFlow.ssl_bkzj_bk，分别用fenlei=0/1请求行业/概念；个股排行另用ssl_bkzj_zjlrqs；每类只请求page=1、num=100，属于供应商当前排名快照，不是逐日历史序列。
- 腾讯qt.gtimg.cn提供外盘/内盘成交方向代理和五档挂单；代码已明确不等于真实主力净流入。

### v4.4.3（Library：test_confirm_v443.py / README_v443.md）
- 已有实际函数fetch_ths_realtime_fund_flow()，调用AKShare stock_fund_flow_individual_ths、stock_fund_flow_industry_ths、stock_fund_flow_concept_ths，参数symbol=即时；行业/概念排行能映射净额、流入、流出、涨跌幅、领涨股。
- 该即时排行已用于17:30报告、09:45/10:23昨日涨停板块承接核验；精选股票14:23扫描还附加同花顺个股即时资金。另有申万一级/二级index_spot_sw快照，成交额仅是行业活跃度代理，不是资金净流入。
- v4.4.3离线自检覆盖映射/展示，但不证明外部AKShare接口在当前Runner仍连通；README也要求以probe实测为准。

### 与当前main及PR #131的关系
- 当前xiaoyi-astock main对stock_fund_flow_industry_ths、MoneyFlow.ssl_bkzj_bk均无匹配实现；说明旧代码能力尚未迁移回当前27单元架构，不等于没有历史成果。
- 旧v4.4.2/v4.4.3提供的是板块即时排名/快照；PR #131提供的是Eastmoney行业/概念历史日级资金流水适配器。两者不是同一数据产品，PR #131并非重复实现旧即时排名，但也不能替代旧即时排名。
- 决策：PR #131保持候选暂停，不再重复调查相同API。后续若要恢复即时板块资金，优先迁移v4.4.3已有适配/字段映射并补当前AKShare版本连通测试；历史日级序列是否接入U13，另按PIT来源时间、覆盖和供应商口径验收。不得把即时排名伪造成历史序列，不把板块金额与个股金额混加。

## 2026-12-26 10:42 +08｜本轮续作与状态校正
- 本轮完成Issue #143仓库侧续接、PR #152静态复核并释放会话claim；PR #152仍需独立Review，索引源快照仍陈旧/不完整/READY=0，生产D1/Worker未部署。
- U14 PR #129已修复E-139并通过245项测试；U13 PR #128已修复E-140并通过249项测试。两项均仅沙箱通过、未合并、未生产验证。
- #128/#130共享U13主文件，必须串行集成；#129独立，不因U13等待阻塞。
- 云仓PR #160候选分支已追加认领/释放账本、Issue #143静态复核、U14/U13阶段回执；尚未合并main。
- PR #132本身仍为Draft审计候选，待本轮文档校验后再决定是否Ready for review；本审计不等于生产验收。


## 2026-12-26 10:56 +08｜跨单元PR并行复核回执
- PR #121（日历公告监测入口）：HEAD cc6b877a8c52e36e863a47bbe6a1df835609d588，Run 51856734799 / Job 160322035822，244 tests OK；只修复直接脚本入口sys.path，不改schedule。官方公告源自然schedule访问仍待验。
- PR #123（G3/G4治理观察）：E-141修复weekly PR API误在每次scheduled-run触发的问题，现仅周五15:40北京时间weekly schedule或手动weekly normal启用；HEAD a36c85a14ee6868353a6140809f91046dd058972，Run 51885808890 / Job 160415612075，254 tests OK，28 units/0 errors/19 warnings。
- PR #124（U15周末全球情报）：E-142将公共池global_news/feed_statuses字段授权改为父结构专属allowlist，避免通用url/error/link/summary跨单元泄漏；HEAD fde240fc9bdc4730ad1641b64243c965d4134f78，Run 51886254759 / Job 160417022126，255 tests OK，28/0/19。
- PR #125（watchdog/test-live隔离）：E-143修正push.branches与实际head.ref不一致；E-144完整解析U14 source_timestamp、拒绝格式损坏和同日未来时间；HEAD aae9e63839ce4b804ee13323a5f325674e5de915，Run 51886812191 / Job 160418796332，267 tests OK，28/0/19。首轮测试失败分别为ROOT测试变量和测试夹具字段，已修复后最终HEAD通过。
- PR #128/#129分别为249/245项测试通过；#130为244项、#131为249项测试通过。以上PR均Open/未合并、无独立Review、仅沙箱/CI通过，不等同生产/真实市场验证。
- #123/#124/#125共享test-pre-layout.yml，必须逐个串行集成、每次合并后刷新后续分支并精确HEAD重测；#121仅改calendar-watch入口与测试，不改该workflow，可独立集成。#128/#130共享units/u13_fund_flow.py，同样串行；#129独立。
- PR #132本审计候选已Ready for review、未合并、无独立Review。PR #131保留候选暂停：旧v4.4.3即时板块资金适配器尚未迁移，历史日级板块资金适配器是另一能力，不再重复研究同一API。
- 云仓PR #152静态复核完成但仍待独立Review；PR #160候选分支56 ahead/0 behind，6份治理文档/账本文件变更，Draft未合并；active-task-index源快照仍陈旧/不完整/READY=0，未生产部署。


## U13 afterhours PIT复核补充（2026-12-26 13:40 +08，覆盖10:58旧结论）
- PR #130在market_all缺失/不可信时只恢复独立历史资金采集；行情rows为空、自动排名不运行、整体partial，不伪造市场基线。
- **E-145纠正**：旧代码把盘后as_of固定为15:00，然而历史资金记录在盘后实际采集（如18:00），导致collected_at晚于as_of，连前一交易日已经公开、但本轮盘后才采集的记录也被PIT过滤。不能把“防止同日未来数据”与“拒绝盘后采集的历史记录”混为一谈。
- 当前候选将afterhours知识时点as_of设为实际now_sh()采集时刻；分钟行情cutoff_time仍保持15:00。日期型source_available_at仍按当日23:59:59.999999解释，因此当天资金数据仍不会在当日盘后被提前纳入；此前交易日已公开且本轮采集的记录可按PIT规则进入窗口。
- 最新PR #130 HEAD 197c27731386a1586d14e1fd81daa2379db39c5f，Run 51904379428 / Job 160474990559 SUCCESS，244 tests，manifest 28 units/0 errors/19 warnings。首轮中间SHA测试曾因期望值/测试夹具不一致失败，最终精确HEAD已通过；不要把中间失败误写为最终HEAD失败。
- PR #130仍Open/未合并、无独立Review；与PR #128共享U13主文件，必须串行集成。


## 2026-12-26 11:00 +08｜PR #121依赖关系纠错
回读PR #121 changed_files仅为ci/watch_market_calendar.py与tests/test_calendar_watch.py，不修改test-pre-layout.yml；此前把#121与#123/#124/#125一起归类为共享workflow依赖是错误。现明确只有#123/#124/#125共享test-pre-layout.yml并需串行集成，#121可独立处理。


## 2026-12-26 13:47 +08｜跨窗口全局状态统一对账（本节覆盖前述旧快照）

### 当前主线与已完成能力
- 当前main HEAD仍为 `60fad9ab91aa405b1891e1dc9e2535cefdc8caed`。PR #78（U13/U14）、#77（U26）、#114（U23-U25）、#115（公共池净化）、#118（N3回执保留）、#120（G1/G2）均已合并，以上基础能力不得再次登记为新开发缺口。
- 27个正式单元及共享池/单元隔离是既有基座；U28为独立研究单元。后续主要补自然运行、跨workflow恢复、事实覆盖和生产证据，不重写已跑通单元。

### 最新候选状态（按当前HEAD刷新）
- #121 `cc6b877a...` Open/非Draft，Run 51856734799成功；无独立Review，可独立处理（不改test-pre-layout workflow）。
- #123 `d3d36621...` Open/非Draft，Run 51896530008成功，COMMENTED review；与#124/#125共享test-pre-layout.yml，三者串行集成。
- #124 `089c38bd...` Open/非Draft，Run 51888699136 / Job 160424797823，256 tests，28/0/19；COMMENTED review。U16 stale U15 latest guard已在此HEAD，周末自然global_collect及下一交易日传递仍待自然回执。
- #125 `74832ff9...` Open/非Draft，Run 51887965066成功，265 tests，COMMENTED review；与#123/#124串行。
- #126 `7a962155...` Open/Draft，Run 51883649305成功，无Review；启动规则文档候选，平台自动Hook未验证。
- #128 `e14fc658...` Open/非Draft，Run 51889146455 / Job 160426223001，250 tests，COMMENTED review；与#130共享U13主文件。
- #129 `67741d4d...` Open/非Draft，Run 51884967626成功，无Review；U14源时间格式诊断，不伪造timestamp。
- #130 `197c2773...` Open/非Draft，Run 51904379428 / Job 160474990559，244 tests，28/0/19；无独立Review。E-145已修正afterhours知识时点：PIT as_of采用实际采集时刻，分钟行情cutoff仍15:00，date-only source_available_at按日终处理，同日未公开记录仍排除。与#128串行。
- #131 `23a089c8...` Open/非Draft，Run 51881615084成功，249 tests；候选暂停。历史旧v4.4.3行业/概念即时排行与该PR日级历史流水是不同能力，不得错误合并成同一功能或把#131标成旧功能重复。
- #132 `9789bb33...` Open/非Draft，Run 51887317462成功，无独立Review；本PR为文档对账候选，不是生产验收。
- 依赖纠正：只有#123/#124/#125共享test-pre-layout.yml；#121独立。#128/#130共享units/u13_fund_flow.py；#129独立。

### 云仓最新状态（不能沿用旧HEAD快照）
- 云仓main HEAD `794e3db9e2a704278fedb868299364b827bd1a6b`。
- PR #152 HEAD `b787420096306c6ed9d7554ecbd745e7088c9f33`，Open/非Draft、mergeable=false。公共Runner Run 51875495422 / Job 160382368186对该精确私仓SHA只读检出并验证成功；私仓Actions仍有runner分配前失败。生产D1/Worker未部署，未真实派发。
- PR #160 HEAD `3e0b28aee7ca49d4b4bd172b63f547aeeb1059f2`，Open/Draft；相对云仓main 78 ahead/8 behind、diverged、mergeable=false；该HEAD无精确CI回执。不得引用旧的24/56 ahead状态。
- active-task-index源快照仍陈旧，inventory_complete=false、READY=0；人工回读不等于自动刷新。Issue #143/#145/#156/#157/#158仍Open，按各自验收条件继续，不把沙箱已完成事项重复列为代码缺口。

### 全局去重后的实际下一步
1. #128/#130串行审查/集成；#123/#124/#125串行；#121/#129独立推进。所有合并须由授权方决定，不自动合并。
2. U15自然周末采集/下一交易日传递、U13新代码首个自然交易日窗口、U27新简报不外发、U26 cases.jsonl恢复、U23-U25真实覆盖、N3 save/restore、G3/G4生产artifact设自然回执检查点；等待不阻塞独立任务。
3. #131保持候选暂停；旧即时排行优先复用v4.4.3字段映射，日级历史序列另行评估。
4. 不因main旧进度描述重复实现U26/U23-U25/G1-G2/N3或27单元基础架构。

本节是当前状态覆盖快照；前面较早时间戳的测试数量/PR状态保留作历史回执，不再作为当前HEAD状态。


## 云仓PR #160最终实时回读（2026-12-26 14:03 +08）
- 最新HEAD `3e0b28aee7ca49d4b4bd172b63f547aeeb1059f2`；main compare 78 ahead/8 behind，diverged、mergeable=false；该精确HEAD无CI。PR仍Draft/Open/未合并。
- 早期ahead/behind数字均为历史快照，后续以GitHub实时PR metadata为准。active-task-index source inventory未刷新，inventory_complete=false、READY=0。


## 2026-12-26 14:40 +08｜D5-D7最新回执覆盖
- C4/C6并非当前缺失：PR #137 HEAD b35e592c875ff56a9388cd9289083d537afd8904，Run51903089599，260 tests；C4来源分类/误判漏判/数据质量flags与C6仅供人工复核的learning_candidates已在候选实现，最低样本门槛5/2。PR #140堆叠于#137，HEAD f625f3306275772e4f1b50140bc804eee502224e，Runs51903172815/51903176761，266 tests，承接C5下游消费。
- PR #133 U27 outbox HEAD a94405bb52651cbdf61fd34265ee0169b6bb2501，Runs51896023962/51896023985，259 tests；跨日/畸形/缺day消息fail-closed，真实发送关闭。
- PR #125 watchdog HEAD74832ff9a43b824354de6e7f0867f6456ec9ef3c，Runs51887960117/51887965066，265 tests；重复必需回执已修复。
- PR #139写入血缘HEAD757d9d65915dabce74f7d8e858c1cdf405af4032，push/PR Runs51909800513/51909803530/51909803603，248 tests；E-146将date-only source_timestamp设UNKNOWN、clock-only设time_only。
- PR #123 G3/G4 HEADd3d36621df2dd67f6270981da15f6464d290ec00，Run51896530008，259 tests；consumed_fact_ids覆盖仍partial。#139先、#123后刷新。
- 共享文档写入顺序：PR132负责PROGRESS；PR136负责ERRORS/blueprint/D1-D9 self-learning，不再改PROGRESS；PR133需在前两者集成后刷新共享文档。
- 所有候选未合并main，CI不是生产验收；不自动合并、不改生产策略/阈值/Cron/Secrets/真实通知/U08。


## 2026-12-27｜全模式续接与多窗口父线复核

### 当前事实基线
- 当前main HEAD：`d810583ee42e29bfe7bc24710670941704ff9e7a`。启动前回读了AGENTS、PROGRESS、ERRORS、蓝图、跨仓库架构、部署说明和Issue/PR/Actions。
- main最新提交删除了`tests/test_watchdog_group_receipts.py`；PR #125当前差异含该测试文件及Watchdog修复，是现有唯一恢复/整合候选。禁止另建同功能PR或在#125整合前重复补写。
- #121当前HEAD独立修复calendar-watch直接入口sys.path，当前HEAD check SUCCESS；不涉及test-pre-layout共享workflow，生产公告源仍需自然schedule验收。

### 资金行情候选边界
- #130 E-150供应商来源时间晚于观察时刻保护已由公共Runner Run 52009532692 / Job 160808400295精确验证275 tests / OK；PR仍Open、未合并。
- #131最新HEAD f8d3cd0b7d11d0778c4e993994732440b4662ba6，Run 52010302531 / Job 160810863020精确执行264 tests / OK，Eastmoney/THS非有限数值回归均通过。THS即时与3/5/10/20日均为当前滚动快照；source_available_at未知，不具PIT资格；Eastmoney板块字典探针曾HTTP 502，方向一致率UNKNOWN。
- #144最新HEAD a3c77b8fd1d66c961aab94c9b288da94572c0b98，Run 52009353468 / Job 160807815965为269 tests / OK。#144已包含#129日期/ticktime严格解析实现；#129保留历史候选，不重复合并。

### 多窗口依赖图（按当前HEAD compare）
- #125→#139：diverged（ahead11/behind10），共享ci/run_group.py与tests/test_watchdog_group_receipts.py；#139旧父线CI不得当作基于#125最新HEAD的最终验收。先刷新#139，再刷新下游。
- #139→#142：ahead5/behind0；#139→#123：ahead12/behind0。两者当前代码均在#139 HEAD之后，但仍依赖#139最终刷新。
- #123→#124：diverged（ahead11/behind3），共享test-pre-layout.yml；先刷新#124并对精确HEAD重测。
- #124→#133：ahead8/behind0；#133→#143：ahead5/behind0。真实通知继续default-off、mock-only。
- #137→#140：ahead8/behind0；#132→#136：ahead25/behind0。
- #145 Qlib与#146 BaoStock是两条独立研究线，不视为生产接入；#121/#131/#144可独立审查，不因父线等待停工。

### 防重复与验收分层
- Issue #61主账、#68轻量治理交叉引用、#74 D1-D9复核追踪；三者不重复计数。
- 代码提交、静态审查、精确HEAD CI、公共Runner回执、自然schedule、生产数据真实性、生产验收必须分层记录。CI绿灯不等于合并/生产运行。
- 本轮未合并PR，未修改策略/评分阈值/Cron/Secret/Runner权限，未启用真实通知，未触碰U08私有数据。


## 2026-12-27｜U14研究线精确回执与全框架文档二次同步

- #145 Qlib当前代码HEAD `9b6f9603690ba8ce2a48450ba8d84f7dd4ff0179`，Run `52011819502` / Job `160815734655` SUCCESS；883,089,271-byte归档SHA通过，71,487/71,487文件manifest逐项通过；新增证券覆盖诊断已执行。64只stock_basic不在all.txt的证券均为2010年前退市，all.txt 3只缺日线；四只目标股票与QTrade样本匹配。退市历史覆盖PARTIAL、Tushare上游授权与系统PIT UNKNOWN。
- #146 BaoStock停牌探针Run `52011613378` / Job `160815250564` SUCCESS；17条停牌样本价格形态异常0、量额缺失17、非零量额0。workflow自身push路径已修正；当前文档HEAD `92a86a05d6ae1aefcd6159a6fd71801c942a9980`仅文档同步，脚本/workflow仍是受测Blob。BaoStock底层行情授权、source_available_at与系统PIT仍UNKNOWN。
- #121当前HEAD 244 tests/OK；#125当前HEAD PR/Push双事件各290 tests/OK。main缺少的Watchdog receipt专项测试由#125唯一候选恢复，不另建重复测试。
- #130 E-150文档最终HEAD `fb02d7445f672fac7a1240aaa074d6f6a6319c4f`已核对四个业务源码/测试Blob与受测HEAD完全一致（275 tests/OK）；#131文档最终HEAD `5673417ff37a13b9e0a0a501b648f03305e87590`已核对源码/测试Blob与受测HEAD一致（264 tests/OK）。
- 本轮仍不自动合并；不改变生产策略、评分阈值、Cron、Secret、Runner权限、真实通知或U08私有数据。所有CI与公共数据探针均不能替代生产自然运行、真实市场时点可得性或历史消费receipt。


## 2026-12-27｜豆包父线分叉解除与整链精确验收

本轮已完成此前登记的#125→#139及#123→#124父线刷新，并沿依赖链同步#142/#123/#124/#133/#143。所有compare均已回读为ahead/behind=正数/0：
- #125→#139 ahead1/0，Run 52012324092：295 tests/OK；
- #139→#142 ahead17/0，Run 52012530638：296 tests/OK；
- #139→#123 ahead24/0，Run 52012582139：316 tests/OK；
- #123→#124 ahead12/0，Run 52012732226：331 tests/OK；
- #124→#133 ahead9/0，Run 52012827242：347 tests/OK；
- #133→#143 ahead6/0，Run 52012880489：350 tests/OK，线程并发扩展批次与独立进程flock锁竞争回归均通过。

刷新策略：以最新父线树为基础，仅叠加子PR独有文件；对于共享文件按语义合并（#139 run_group与Watchdog测试；#124 test-pre-layout路径；#133 U27展示集成；#143 notification锁/测试），不复制父线代码、不另建重复PR。#142保留自己的facts快照不可变变化，#123保留G3/G4观察层变化。

验收边界：所有PR仍Open/未合并；U27通知providers全mock、双重opt-in默认关闭；生产schedule、真实通知送达、生产事实写入与真实行情消费均未验证。没有修改策略、评分阈值、Cron、Secret、Runner权限或U08私有数据。


## 2026-12-27｜U13 E-152盘后交易日窗口验收

- #130 E-152将as_of当天纳入窗口限定为：完整时间戳、Asia/Shanghai本地时间>=15:00、交易日历明确is_trading_day=True。盘中/date-only/非交易日/日历UNKNOWN仍不纳入或猜测；分钟行情cutoff保持15:00，缺market_all时overall仍partial。
- 精确代码/测试HEAD `aa8399a46067e8ce57e1d07759c10cc77b57adb1`，Run `52013283228` / Job `160820400499` SUCCESS，278 tests/OK，manifest 28/0/19；覆盖14:59:59、15:00、date-only和UTC/上海等价时间边界。
- 临时main-base触发公共Runner后，PR #130已恢复base到#128；当前#128→#130 ahead42/behind0、mergeable=true。当前文档HEAD `63d4887b8fda0df36aa8663ecdb11cf95ccd5e85`只追加学习回执，源码/测试Blob与精确受测HEAD一致。
- 沙箱通过可继续迭代；生产自然盘后和真实市场数据未验证，不设为当前开发门禁。


## 2026-12-27｜U13主线合并事实与当前PR状态校正

- 当前main HEAD `e197ce9ed6703a9431d9f82a509090d68649aec8`。PR #128于21:49:05合并（`4e66349ac0c872be1ec022d684627e5ccd5ac2ff`），PR #130于21:49:22合并（`e197ce9ed6703a9431d9f82a509090d68649aec8`），第二个merge commit第一父为#128 merge commit。该合并由其他窗口/仓库操作完成，本轮只回读确认。
- main当前U13代码/测试Blob与PR #130最终受测HEAD完全一致（278 tests/OK）：U13 fund flow、trading-day window和E-152盘后15:00交易日边界已进入main。生产自然盘后与真实市场数据质量仍待验。
- PR #121已关闭但未合并；其244 tests/OK只属于候选分支，calendar-watch脚本修复未进入main，不得误报生产修复。
- PR #139严格完整ISO来源时间验证当前HEAD 55f82，精确296 tests/OK；#142当前HEAD 4e875，compare对#139 ahead20/0，当前receipt-lineage 297 tests/OK；其核心/测试Blob与此前332 tests的完整单测回执一致。#123当前HEAD 551ba，ahead27/0、317 tests/OK；#124当前HEAD 6ed7fa，ahead13/0、332 tests/OK；#133当前HEAD d2fe，ahead10/0、348 tests/OK；#143当前HEAD 4514，ahead7/0、351 tests/OK。所有PR仍Open/未合并。
- U14 #144当前HEAD 5b696，271 tests/OK的代码/测试Blob与此前受测版本一致；已将main e197作为第二父刷新到分支，但GitHub mergeable_state仍显示dirty，需进一步回读确认，不可宣称clean。Qlib #145 71,487/71,487文件精确复测成功；BaoStock #146停牌探针17条样本精确复测成功；数据授权和系统PIT仍UNKNOWN。
- 当前PR #132 HEAD d7e749的精确Run 52014554698 / Job 160824471900 SUCCESS，283 tests/OK，manifest 28/0/19。PROGRESS由#132唯一维护；D1-D9仍由#136维护，需把#136父线刷新到#132最新提交。
- 不自动合并；不改变生产策略/评分阈值/Cron/Secret/Runner权限/真实通知/U08。CI成功与公共数据探针不替代生产自然运行、真实市场时点可得性、通知送达或历史消费receipt。



## 2026-12-27｜后续mainline合并与状态校正

- 当前main已依次合并#147日历脚本入口、#148 U14严格来源时间、#149 Watchdog回执隔离、#150事实写入血缘、#151同秒事实快照不可变、#152 G3/G4只读治理观测。
- 当前main HEAD：`6ccf517b5cd7c51df482fc230f64e232b0375091`。本轮CI分别为331、337、338、359 tests / OK；具体运行ID与artifact见PROGRESS.md最新检查点。
- #121/#125/#129/#139/#142/#123均已关闭为superseded，功能分别由#147/#149/#148/#150/#151/#152承接；旧PR和分支仅保留历史回溯，不再作为合并入口。
- #132只更新PROGRESS与学习回执；#136仍独占ERRORS/blueprint/D1-D9。共享文件单一写入责任继续有效。
- U13资金流可作盘后brief best-effort enrichment，不得成为afterhours硬门槛；U14分钟线、行业资金来源时间/单位未知时保持UNKNOWN，不进入生产评分。
- 生产自然schedule、真实市场数据、真实周度GitHub API和自然盘后回执仍待实际环境验证；沙箱通过不等于生产验收。
