# 小艺选股做T · 进度一览表（实时更新）

> 最后更新：2026-12-23 02:44（北京时间）｜U07/U09覆盖与回标修正、U10/U11/U12事件证据增强；128项专项CI通过，U12 v2.0.3全市场复验仍在执行。

> **更新约定**：每完成一个大框架 / 一个单元 / 一次架构级修复，本表立即更新并推送 GitHub。
> 最后更新：2026-12-23 01:55（北京时间）｜版本：v2.1.2 + GPT隔离分支事实谱系/候选T前瞻回标/共享bar完整度与源时间审计/U13可选供应商估算/adapter version provenance/单标的真实源探测

---

## 一、总体状态

- **仓库**：公共仓库 `xiaoyi-astock`（私有运行额度受限，改用公共仓库协作中转）
- **重建依据**：《A股选股＋做T联合系统｜纯业务构思大蓝图》（见 `docs/blueprint.md`）
- **架构阶段**：✅ v2 公共基座 + 共享信息数据池契约建成，示范单元跑通
- **单元进度**：27 / 27 均已有可运行单元框架与独立入口；这表示框架覆盖完成，不等于蓝图所有情报源、资金口径、前瞻回标和生产长期运行均已完成。真实行情隔离运行持续验收中。
- **本轮最新专项回执**：主分支 schedule Run 51028842698（18:01，北京时间）首次自动触发 watchdog/afterhours，5/5单元成功；runtime-data提交 e1d0ee16（112文件、6.6MB），main简报提交 a0f79b0。隔离全市场Runner 51037873816（代码head 1d9ffc）26个公开单元24 success、2职责/时段skipped、0 failed；U09共享bar 10/10、5m 100条/30m 60条；U14 5,582行、56/56页、对账差0。运行时代码/测试基线head 265ac62；fact-lineage CI Run 51040332745在该代码基线上通过，104项测试/26组；随后仅同步文档，未改运行时代码。
- **验证边界**：生产schedule仅首次实证成功，长期稳定性仍需连续交易日观察；全市场Runner为test隔离模式，未写生产库。Runner代码head 1d9ffc与代码/测试基线head 265ac62之间仅文档和测试文件变化，运行时代码未变；U09前瞻标签/U07跨日复盘在隔离新库中为0，真实成熟样本仍待积累。
- **调度粒度边界**：当前cron按8个业务时段组+watchdog映射，组内顺序启动；单元本身仍有独立锁、状态、回执和异常隔离。这是外部闹钟/分组启动器，不是中央策略调度；但尚非27个单元各自独立cron，后续按真实时段运行证据再细化。
- **U13优先级校准**：隔离分支已新增可选THS/Eastmoney适配器，代理路径保持原样；AkShare延迟导入、默认关闭，Eastmoney每轮默认抽样1只并用U13私有KV游标轮换。来源字段、来源家族、金额单位、数据日期/时间精度、同日/过期/未知状态分箱保留；所有供应商估算仍是unverified，不冒充交易所主力净流入。fixture fact-lineage CI已通过119项/28组；全市场隔离Runner也已成功，U13 v2.1.0发布25条、分钟请求10/10成功；U13生产路径供应商估算默认关闭；已完成600000单标的各一次THS/Eastmoney只读探测，结果仍unverified，未改评分/推荐阈值。

### 历史完成度快照（2026-12-22；后续状态以本文件最新日期追加记录为准）

- 27个单元均已具备代码入口，不应将“27/27框架覆盖”误写成“所有蓝图能力全部生产完成”。
- 最新全市场隔离Runner 51002895602：5,582只、56页、0失败、0重复、对账差0；26个公开单元24 success、2职责/时段skipped、0 failed。
- U06实际写入40条（27 watch、10 candidate、3 recommend），并匹配U11普通排名题材6只；U13同轮资金输入未被U06消费，隔离分支已将U13排在U06之前；main仍是U06先于U13，PR #31未合并，生产环境尚未验证该顺序。
- 已出现首次真实schedule事件并成功完成afterhours组；后续仍需观察多个交易日的准时触发、跨日状态恢复和持久化连续性。

## 二、里程碑

| 里程碑 | 状态 | 完成时间 | 说明 |
|---|---|---|---|
| M1 公共基座 core/（时钟/HTTP/数据源/特征/私有库/单元基座） | ✅ 完成 | 2026-12-21 | 含状态机、单实例锁、测试隔离、自检落库 |
| M2 共享信息数据池契约（facts + outputs） | ✅ 完成 | 2026-12-21 | 公共事实可回放；单元间唯一合法信息通道 |
| M3 供给单元 U14（公共行情采集） | ✅ 完成 | 2026-12-21 | 全市场去重对账、指数、板块，写 facts |
| M4 示范策略单元 U05（市场生态） | ✅ 完成 | 2026-12-21 | 只读 facts，独立结论，发布池 |
| M5 选股策略单元 U01–U04、U06、U07 | ✅ 完成 | 2026-12-21 | 六个策略全部只读共享池 facts，独立评分并发布到池；分数不够→pending 箱（不再污染 failed） |
| M6 做T双路径 U08 / U09 | ✅ 完成 | 2026-12-21 | U08 持仓私有不入池（无持仓时 skipped 并提示）；U09 订阅池中选股公开候选（subscribe_units 参数化） |
| M7 情报单元 U10–U13 | ✅ 完成 | 2026-12-21 | U10 公告抓取（对象=池中候选优先）；U11 板块题材热度；U12 风险档案（只提示）；U13 市场行为代理+隔离分支可选THS/Eastmoney供应商估算（默认关闭、未验证） |
| M8 时段观察单元 U15–U22 | ✅ 完成 | 2026-12-21 | 各时段独立（见 21:50 验证记录） |
| M9 复盘/学习/通知 U23–U27 | ✅ 完成 | 2026-12-21 | 复盘只读共享池 outputs，不直连私有库（见 22:05 验证记录） |
| M10 部署调度层（外部闹钟+状态中转） | 🟡 分组触发已运行，单元级cron细分待后续 | 2026-12-21 | 8个业务时段组+watchdog已接通；afterhours首次schedule 5/5成功并回读runtime-data。组内单元独立锁/状态/回执/异常隔离；当前不是27条独立cron，也不引入中央业务调度；长期稳定性继续观察；U08永不上公共Runner |

## 三、27 单元状态表

| 编号 | unit_id | 名称 | 状态 | 备注 |
|---|---|---|---|---|
| U01 | u01_leader | 龙头选股策略 | ✅ v2 完成 | |
| U02 | u02_second_leader | 补涨龙/替补龙策略 | ✅ v2 完成 | |
| U03 | u03_old_leader | 老龙头复活策略 | ✅ v2 完成 | |
| U04 | u04_ambush | 潜伏机会策略 | ✅ v2 完成 | |
| U05 | u05_ecosystem | 市场生态策略 | ✅ v2 完成 | 只读共享池 facts，结论已入池 |
| U06 | u06_demon_radar | 妖股情报雷达 | ✅ v2 框架/接线 | U11题材实际匹配6只；U10公告、U12风险、U13资金代理为可选旁证；社媒/谐音梗/传闻核验待接源；U13→U06同轮顺序修复待真实复验 |
| U07 | u07_omission_scan | 遗漏对照体/曲线美扫描 | ✅ v2.1.1覆盖口径修正 | 仅当U01/U02/U03/U04/U06五套同日输出全部fresh时才确认遗漏；缺失/过期输出标unknown_incomplete_strategy_output_coverage，不再误报遗漏；跨日回标只消费已确认遗漏 |
| U08 | u08_position_t | Position-T 持仓做T | ✅ v2 完成 | 持仓为私有数据，不发布到池 |
| U09 | u09_candidate_t | Candidate-T 非持仓做T | ✅ v2.1.1前瞻回标范围修正 | 仅对已具备intraday last_time/last_price基线的eligible观察做后续分钟回标；research-only早期观察不再反复请求分钟源；真实跨运行成熟标签仍待持续积累 |
| U10 | u10_announcement | 公告/公司事件/政策情报 | ✅ v2.0.1公告抓取/事件身份/版本/首次可用时间 | 同一event_id+event_version重复采集保留最早available_at/first_observed_at，每轮更新observed_at；128项CI通过；公告正文核验和完整公司历史仍待补 |
| U11 | u11_theme_sentiment | 题材/产业链/社会舆情 | ✅ v2.0.1板块热度/可选U10事件关联 | 同日U10公告按股票代码关联到板块领涨股，标记observed_same_symbol_same_market_date及unverified_listing；不改题材分数；社媒讨论/传闻核验仍待补 |
| U12 | u12_risk_profile | 公司历史与风险档案 | ✅ v2.0.3周度快照/监管股权公告观察箱已落库 | 同日U10监管/股权类公告线索发布为announcement_watch，并在本单元以标准watch箱持久化、report可回读；仍标unverified_listing，不自动升为high_risk或改变评分；历史诉讼/监管/曾用名档案仍待接入 |
| U13 | u13_fund_flow | 资金行为与市场资金数据 | 🟡 v2.1隔离分支/代理+可选供应商估算 | 保留原代理；新增THS排行一次/轮、Eastmoney每轮默认1只轮换；AkShare可选依赖、默认关闭；所有供应商记录unverified；AkShare 1.20.88版本留痕；fixture CI通过119项/28组；单标的THS/Eastmoney只读探测各1次成功，但未提升信任等级 |
| U14 | u14_market_feed | 公共行情采集与快照 | ✅ v2 框架/全市场采集 | 真实隔离Runner 5,582只、56页、0失败/重复、对账差0；Sina rank全市场source_timestamp仍missing（不伪造） |
| U15 | u15_premarket | 盘前外部市场回顾 | ✅ v2 完成 | GPT复验：CLI隔离与4指数真实来源均通过；源时间存在跨市场不同步，已记录 |
| U16 | u16_prewarm | 交易日预热 | ✅ v2 完成 | GPT复验：CLI隔离、缺事实降级、U14真实market_all消费均通过；注册ID已统一 |
| U17 | u17_auction | 集合竞价观察 | ✅ v2 完成 | |
| U18 | u18_intraday_scan | 盘中动态扫描 | ✅ v2 框架/隔离运行 | 最新全市场Runner真实行情输入下运行成功；生产自然盘中准时触发仍未验证 |
| U19 | u19_review | 二次扫描与复核 | ✅ v2 完成 | 只读池 outputs，意见不删候选 |
| U20 | u20_afternoon | 午后动态观察 | ✅ v2 完成 | |
| U21 | u21_close | 尾盘观察 | ✅ v2 完成 | |
| U22 | u22_archive | 收盘归档与当日复盘 | ✅ v2 完成 | 归档+回放 |
| U23 | u23_daily_review | 每日策略复盘 | ✅ v2 完成 | 只读池 |
| U24 | u24_weekly_eval | 每周策略效果评估 | ✅ v2 完成 | |
| U25 | u25_monthly_review | 每月复盘与升级研究 | ✅ v2 完成 | |
| U26 | u26_self_learning | 自我学习与案例知识 | ✅ v2 完成 | |
| U27 | u27_notify | 推荐展示与用户通知 | ✅ v2 完成 | |

## 四、v2 相比 v1（repo/astock）的关键修复

见 `ERRORS.md` E-01～E-15：状态机、raw 只记一次、旁挂箱、唯一键含 strategy_id、
共享池契约替代直连私有库、测试隔离、自检落库、coverage 必填、参数锁死修复、单实例锁、
全市场去重对账、时钟统一上海时区等。

## 五、验证记录

- 2026-12-21 22:20：E-16 修复——发现并修复"raw 二次写入"缺陷（record_finding 增加只记一次保护；清洗 445 条脏事件并修复 supersedes 链）；修复后全系统重跑 24 success + 3 合理 skipped（u17 非竞价窗口 / u08 无持仓 / u26 无新案例），自检 27/27 通过。缺陷与防错规则已登记 ERRORS.md E-16。
- 2026-12-21 22:05：M9 完成，27/27 全部建成。U23 统计 6 策略当日产出+风险重叠（u01 与 U12 高风险标记重叠已告警）；U24 首次效果评估 19 条（u01_leader 均收益居首，样本极小已标注）；U25 月度框架就绪（accumulating=true）；U26 沉淀 12 个推荐案例（success/fail/pending 分级）；U27 生成首份当日简报 reports/daily_brief_2026-12-21.md。全系统 27 单元终跑通过、自检 27/27。
- 2026-12-21 21:50：M8 完成。U15 外盘快照（道指+1.23%/纳指+1.92%/标普+1.46%/恒指+0.95%，情绪偏暖）；U16 预热清单 51 只（候选+关键价位+公告要点）；U17 竞价单元在非竞价时段正确 skipped（严格窗口设计）；U18/U20/U21 盘中/午后/尾盘三单元全部以复盘模式跑通当日数据（replay=true 标注）；U19 复核 19 条（确认/存疑分级，不改写原结论）；U22 归档当日 facts 3 类 + 22 份单元输出索引。全 22 单元自检通过。
- 2026-12-21 21:35：M6/M7 完成。U09 订阅 6 个选股单元公开候选 51 只、评估 10 只入箱；U10 对池中候选抓公告 12 只 96 条；U11 覆盖 221 个板块题材热度；U12 全市场扫描 5582 只标记风险 60 条；U13 资金代理口径（10 只分时均价偏离核验）全部发布到池；U08 无持仓正确 skipped（私有数据不入池）。全 14 单元自检通过。
- 2026-12-21 21:20：选股组 U01/U02/U03/U04/U06/U07 全部完成并实跑（written 24/16/42/16/40/17，kline 覆盖率 0.98–1.0，结论全部发布到池）；U07 已实现"遗漏判定"（对照池中其他单元公开候选）；未达门槛样本进 pending 箱不污染 failed；全单元自检通过、raw 零重复。
- 2026-12-21：u14 全市场采集 5582 只（去重后与官方总数对账 gap=0），facts+池发布成功；u05 只读 facts 产出生态结论并发布；二次运行状态机 `watch: first_entry → stay`；`--test` 模式写入独立测试库/测试池，未污染生产库；自检全部通过。

---

## 六、小艺修复记录（2026-12-22 上午，北京时间）

> 独立接手诊断三大问题（定时不启动 / 盘中单元进不去 / 行情不完整），根因、证据与修复详情见
> `docs/self_learning/2026-12-22-fix-schedule-intraday-marketfeed.md`（自我学习箱）。

- **E-22 修复**：u18 盘中真实模式 KeyError('change_pct')（sina_quotes 无该字段，夜间 replay 掩盖）。本地修复前后对照：10:19 failed → 10:25 success（replay=false 真实盘中，alerts=5）。
- **E-23 修复**：u14 改按 symbol 稳定排序分页。前后对照：5203 只/gap=379/partial → 5582 只/gap=0/dup=0/success。双环境（本地 + GitHub Runner 50952729370）复现同一根因。
- **E-24 落地**：新增 watchdog 兑底（每小时 cron 7 * * * 1-5 + ci/run_group.py catchup_plan + snapshot 中转当日回执）；顺带抽取 run_units 外围异常隔离（同 gpt 分支 E-19 方向）。GitHub Runner 真实验证与 schedule 恢复观察待后续交易日确认。
- **行情源事实修正**：新浪/腾讯八项探针双环境 8/8 通过；Runner 上 u01/u02/u06/u09/u11/u13/u19/u20 均 success、kline 覆盖 0.98–1.0。“不能获取行情”的真实表现是 u14 盘中漂移漏股（E-23）+ u18 崩溃（E-22），非数据源不可达。

### 修复后继续推进（同日上午）

- **S-03 交易日历落地**：core/calendar.py——交易所官方 2026 休市日历 + 周末规则 + 未登记年份动态探测降级；ci/run_group 接入真实交易日判定；6 项单测通过（今天/周末/7 个节假日/7 个节后首日）。
- **S-06 复盘回放落地**：cli.py replay <run_id>——只读生产库还原当时结论、证据快照、引用 facts（超出保留窗口标注 unavailable）；本地端到端验证：u18 run 8 events + market_all 快照（gap=0）完整还原。
- **S-01 行情源冗余落地**：core/sources.tencent_quotes 批量快照备用源（涨跌幅一致性校验通过）；u14 增加 sina 排行不可达→按最近全市场名单用腾讯快照重建的降级链（模拟故障验证 5582/5582 只全量重建，quality 正确标注）。
- **E-25 治理**：main 两个泄漏测试文件（import 未合并分支模块）移除，unittest 恢复全绿。

## 七、GPT 独立核验补充（2026-12-22 00:00，北京时间）

> 本节为对 GitHub 代码、Actions 运行记录、runtime-data 状态快照及当日简报的交叉核验；保留上文小艺原始建设记录，不覆盖历史结论。

### 已核实的实际进展

- **27 个单元代码均已存在**：units/ 下可见 U01–U27 对应实现文件；注册表与执行入口已纳入仓库。
- **生产运行状态确有持久化**：runtime-data 分支包含 26 个非私有单元的 state.sqlite、共享池 outputs 事件流及 2026-12-21 行情/板块 facts；U08 持仓做T未上传，符合“私有持仓不进入公共 Runner/仓库”的设计。
- **实际产出可回读**：reports/daily_brief_2026-12-21.md 已生成，含主线龙头、补涨替补、老龙头、妖股雷达、公告、复核、每日复盘等单元输出；共享池对应 outputs/events.jsonl 存在。
- **部署工作流已存在且启用**：.github/workflows/scheduled-run.yml 已配置交易日 cron 与手动触发；工作流状态为 active。
- **手动运行有成功证据**：当前可见的两次 Actions 运行均为 workflow_dispatch，状态 success；最近一次运行的 restore、分组运行、runtime-data 回传、简报提交、回执上传步骤均成功。简报时间为北京时间 23:34–23:37。

### 需要修正的状态口径（避免把配置当成实跑）

- **定时自动触发尚未验证**：目前可见的两次 Actions 运行事件均为手动 workflow_dispatch，没有查到 schedule 事件运行记录。因此 M10 应表述为“定时工作流已配置并启用；手动运行链路已验证；自动 cron 触发待首个 schedule 回执验证”，不能仅凭 cron 配置写成自动定时已实证运行。
- **主分支版本**：main 当前为 v2.1.2。PR #1（dev/registry-align-and-feed-order）仍 open、未合并；其描述包含注册表/执行顺序/测试隔离与交易日历修复（v2.1.3），并报告 14 项单测通过、全量测试 25 success + 2 skipped、自检 27/27。以上属于 PR 分支报告，不应记为 main 已上线。
- **数据源边界仍存在**：主力资金净流入、龙虎榜、社媒舆情尚无可用公开源；U13/U11/U06 相关字段需继续明确代理口径或缺失，不能按真实主力资金/全量舆情能力宣传。
- **时间口径提醒**：本次观察到的运行产出集中于 2026-12-21；它证明该日的运行与持久化，不代表之后每个交易日已自动持续运行。

### 当前核验结论

**代码建设：27/27 已有实现；运行产出：有真实运行和持久化证据；手动 Actions 链路：已验证成功；自动定时：配置已启用但尚无 schedule 事件证据；PR #1 的 v2.1.3：未合并、未进入 main。**

下一次交易日应优先核对 Actions 是否出现 event=schedule 的成功运行，并检查对应分组回执与 runtime-data 时间戳，再把自动运行状态升级为“已验证”。


---

## 八、2026-12-22 10:42（北京时间）最新Runner核验与现状同步

> 核验基准：main HEAD `60b889b8c135cd9031353c291f36fd7ca5fa1f2b`；Runner run `50955919479` / job `157306492473`。本节只记录可回读证据，不把规划写成已完成。

### 8.1 本轮实际运行结果

- 触发类型：`workflow_dispatch`，watchdog分组；本次Job success。
- 本轮执行17个单元，日志中17个单元均为success；这不是27个单元同轮全量运行证明。
- U14：5582只，unique_symbols=5582，market_count_reported=5582，gap=0。
- U18：真实盘中模式 `phase=intraday`、`replay=false`；扫描12只，quote_fail=0、minute_fail=0、alerts=10，success。
- snapshot save成功：102个文件、5.4MB，写入runtime-data提交 `5f9ff087`；CI回执artifact上传成功。
- E-26（snapshot.py直接运行导入路径）修复后的Runner保存闭环已通过；此前首次Runner失败不再是当前状态。

### 8.2 新发现：同轮事实截面不一致

- watchdog顺序中U05先于U14。
- U05回执消费到 `symbols=5130`；随后U14才产出 `symbols=5582`、`unique_symbols=5582`、`gap=0`。
- 说明单元各自success并不代表消费同一事实版本。此项列为蓝图P0：增加fact版本/时间/来源质量与consumed_fact_ids追踪；后续通过可观测事实版本和单元局部降级解决，不增加中央调度或全局阻塞门禁。

### 8.3 自动调度状态必须如实区分

- 最近读取的96条Actions运行：workflow_dispatch 5、pull_request 78、push 13、schedule 0。
- 因此watchdog手动dispatch已验证；schedule自动触发仍未验证。E-24继续观察，待出现真实event=schedule运行并核对分组回执、状态回传与远端读回。
- 不能用workflow active、cron配置存在或手动dispatch成功替代自动调度证据。

### 8.4 27个单元的建设状态与业务能力边界

- 代码/注册层：U01–U27均已有实现；本轮只执行17个单元，U08真实持仓数据仍按私有数据边界不上公共Runner。
- U13当前资金观察以成交活跃度/分时均价偏离等代理指标为主，尚不能等同主力真实净流入、龙虎榜和席位变化的完整证据体系。
- U06/U11已有行情与板块热度雷达，但动态社媒、热梗、传播链与传闻核验仍需补源。
- U08/U09已有分钟数据做T观察基础；标准5分钟K线聚合、结构识别与历史证据链仍需专项核实/建设。
- U10公告实际披露时间解析、U12公司历史事件档案仍需深化；U26需补漏选、误报、失败归因、市场环境分层和策略版本效果评估。
- 以上是能力边界/待深化项，不代表相关单元不存在或当前全部不可用。

### 8.5 大蓝图新增与后续优先级

已在 `docs/blueprint.md` 新增第十六章，补充事实版本追踪、生产者/消费者时间关系、5分钟做T、资金证据分层、社会热点情报、公告与公司历史、U26学习深化、schedule验收口径和分阶段路线图。

| 优先级 | 后续工作 | 状态 |
|---|---|---|
| P0 | 共享事实版本/时间/来源质量/单元消费引用 | 新增规划，未实现 |
| P0 | schedule真实触发与远端回执闭环 | watchdog手动链路已验证；schedule待观察 |
| P1 | 标准5分钟K线与做T结构 | 待专项建设 |
| P1 | 资金证据分层及龙虎榜等可用源 | 待扩展 |
| P2 | 社会热点/舆情/热梗与传闻核验 | 待扩展 |
| P2 | 公告实际披露时间与公司历史档案 | 待扩展 |
| P2 | U26漏选/误报/环境分类/版本效果学习 | 待深化 |

### 8.6 避雷避坑规则补充

1. 盘后replay通过不能代替真实盘中运行；回执必须明确 `replay`。
2. 动态排序分页必须使用稳定键并做全市场对账；去重不等于无漏采。
3. watchdog必须有跨运行持久化回执；同时区分dispatch与schedule。
4. 每个单元必须记录所消费事实的版本与时间，避免同轮新旧数据混用。
5. 数据源降级必须记录备用名单基准日和质量局限。
6. Job success必须逐单元拆解；snapshot/restore/upload/远端回读也要纳入验收。
7. 任何未完成蓝图能力都标记为规划/待建设，不因代码文件存在就写成业务能力完整。

**当前总状态**：27/27单元实现文件存在；本轮watchdog 17/17成功；U14全市场5582/5582对账通过；U18真实盘中模式成功；snapshot 102文件回传成功；schedule自动触发仍待真实事件验证；新增P0/P1/P2能力均为后续规划，未冒充已实现。


---

## 九、2026-12-22 P0事实身份与消费追踪（隔离分支试行）

- **问题来源**：10:42 Runner证据显示U05消费5130只旧事实，随后U14产出5582只完整事实；两个单元success不代表消费同一事实截面。
- **分支**：`gpt/p0-fact-lineage-20261222`，基于main `d73a7afa8f78015ac1604a7d5acf83861720b07a`，Draft PR #31（未合并）。
- **已提交**：
  - `core/facts.py`：新事实增加稳定 `fact_id` 和SHA-256 `fact_version`；旧事实读取时兼容计算，不迁移旧文件；以contextvars隔离收集消费引用。
  - `core/unit.py`：单元回执与事件快照记录 `consumed_facts`。
  - `ci/run_group.py`：分组CI回执携带消费引用。
  - `tests/test_fact_lineage.py`：身份稳定、内容变化产生新版本、读取去重、旧事实兼容4项测试；新增 `.github/workflows/fact-lineage-tests.yml` 专项测试工作流（分支push/PR触发）。
- **已验证**：四项事实身份/消费追踪专项测试已在GitHub Actions Runner通过（run `50959476378` / job `157318122374`，4/4 PASS）；分支文件已从GitHub回读核对。
- **未验证**：完整仓库全量测试、真实Runner跨单元消费版本闭环。专项测试工作流已实际运行并通过，但这不等于生产数据端到端验证。
- **边界**：未改main；未合并PR；未改变U05/U14业务判断或运行顺序；未引入中央调度、全局门禁。
- **下一步**：补齐完整仓库测试与Runner证据后再决定合并；同时继续观察schedule真实触发与runtime-data回执中转。


---

## 十、2026-12-22 旧GPT单元回顾与小艺27单元对照

- **参考仓库**：旧GPT `liyinghui0002/a-share-independent-system`，参考其历史实现及分支 `gpt/ashare-p82-candidate-t71-multihorizon-t72-20261220`；该仓只作为能力参考，不是当前建设底座。
- **当前底座**：小艺 `liyinghui0002/xiaoyi-astock`，当前工作仍在隔离分支 `gpt/p0-fact-lineage-20261222`，Draft PR #31；没有修改main。
- **盘点范围**：小艺main的U01–U27共27个单元文件；旧GPT参考分支递归树325个文件，包含策略、T、事件/关系、风险、数据采集、点时回放、学习与测试模块。
- **对照结论**：小艺已覆盖旧系统主要业务职责。应优先吸收的是早期观察池→Candidate-T宽入口、Candidate-T next-1/3/6-bar结果回标、Position-T 5m/30m来源校准与多周期T、事件/关系生命周期、漏选原因与反向样本、公司历史风险事件链、point-in-time replay/walk-forward、source trust/provider drift。
- **不重复造轮子**：五策略、妖股雷达、遗漏扫描、Position-T、Candidate-T、公告、舆情、风险、资金、行情、盘前至尾盘观察、日周月复盘、U26学习和U27展示已有对应单元；优先深化现有单元，不再平行创建同职责单元。
- **门禁避坑**：缺源只影响对应字段；未核验线索先保留；风险/市场环境/二次复核不否决策略；T新鲜度未知不停止采集与非T策略；关系缺失标unknown不淘汰候选；漏选先留样后核验；学习只提案不控制运行；生产验收未完成不成为开发总闸。
- **详细矩阵**：`docs/GPT_LEGACY_UNIT_COMPARISON_20261222.md`。
- **下一步**：P1先做U01–U07到U09的早期研究样本宽入口，保留现有Candidate-T评分和推荐阈值不变；再补事件/关系生命周期与标准5分钟bar/T结果回标。
- **边界**：本次只新增对照文档并同步蓝图/一览表；未从旧仓复制业务代码，未修改小艺main，未合并PR #31，未引入中央调度或全局门禁。


---

## 十一、2026-12-22 Candidate-T早期观察样本宽入口（隔离分支实现）

- **根因**：U01/U02/U03/U04/U06/U07内部均有个股watch箱，但共享池publish只输出recommend/candidate；U09仅读取这两类，因此早期观察样本无法进入Candidate-T研究。U05的watch是ENV:MARKET市场整体背景，不是个股样本，明确排除。
- **代码改动**：六个个股策略单元仅在publish增加精简watch列表（symbol/name/score）；U09保留原recommend/candidate读取逻辑，再补读watch-only样本。已有recommend/candidate归属不被watch覆盖；异常watch条目忽略。
- **未改动**：评分公式、阈值、行情过滤、分时数据读取、U08持仓私有边界、core公共基座、单元锁、registry、运行时段、调度器。
- **测试状态**：新增 `tests/test_candidate_t_watch_input.py`，覆盖watch-only进入研究箱、既有recommend优先、异常watch忽略；PR检查Runner run `50961711313` / job `157325470283` 已通过：事实追踪4/4、Candidate-T入口3/3。首次run `50961619141` 发现一处测试断言字段名错误，已只修测试、不改U09空输入逻辑。后续Runner run `50961827938` / job `157325860415` 已完成七个触及单元compileall成功，事实追踪4/4、Candidate-T入口3/3通过；Runner run `50961935108` / job `157326218498` 已完成：七个触及单元compileall通过、模块导入冒烟通过，事实追踪4/4、Candidate-T入口3/3通过。CLI接真实共享池的单元运行和真实盘中生产验证仍未执行。
- **部署边界**：只提交到 `gpt/p0-fact-lineage-20261222`；main未修改、PR #31未合并。该功能仅扩大研究样本，不代表T信号、买卖建议或自动交易。


### U09完整运行链路验证补充（2026-12-22）

- 新增 `tests/test_candidate_t_runtime.py`，从CLI入口执行 `run u09_candidate_t --test`，不再只调用 `analyze()`。
- 使用临时根目录、真实 `facts.write_fact/read_fact`、真实共享池 `pool.publish/read_output`、真实UnitBase.run/SQLite/selfcheck/输出发布；仅将分钟行情函数替换为确定性测试回包。
- 验收断言：watch样本进入Candidate-T候选；回执含market_all消费引用；selfcheck通过；state.test.sqlite与shared_pool-test产物存在；生产state.sqlite和shared_pool产物不存在。
- 验证结果：Runner run `50962371372` / job `157327673492` Success；事实追踪4/4、watch入口3/3、CLI完整运行1/1通过。回执status=success、published_to_pool=true、selfcheck.ok=true、market_all消费引用存在；state.test.sqlite与shared_pool-test输出存在，生产state.sqlite与shared_pool输出未创建。


## 2026-12-22｜六个选股策略单元隔离运行验证（已通过）

- 新增U01/U02/U03/U04/U06/U07完整CLI测试，逐个验证真实UnitBase生命周期、watch发布、测试库/测试池隔离。
- 使用临时测试目录与固定行情/K线替身，不触碰生产运行数据；真实数据源与盘中验证仍独立安排。
- 最终Runner `50963226839` / job `157330498819` Success；六个单元均经真实CLI入口 `run <unit_id> --test` 完整运行并发布watch样本，测试库/测试池写入成功，生产库/生产池未创建。使用临时事实、固定行情/K线替身；不代表真实行情API或盘中生产验收。


- 首轮Runner暴露测试夹具分数落箱问题（U01/U02/U06通过，U03/U04/U07未进入watch）；通过调整合成行情/K线样本使其自然落入各单元原有watch区间，未修改策略代码、正式参数或分箱阈值。最终提交复验已通过Runner `50963226839`。


- U09多来源边界补测：重复股票来源归属、单个订阅来源缺失但其他来源继续工作两项测试已通过Runner `50963385245` / job `157331040036`。只测试，不改变策略逻辑。


- 腾讯分时真实接口只读探针Runner `50963557499` / job `157331631485` Success：返回121条tick（09:30至11:30），末笔价格有效；响应未提供prev_close与可核验交易日期。仅证明接口可达/可解析，不代表实时性验收；独立工作流不写生产库/共享池，不触发交易，也不作为其他单元运行门槛。


- 腾讯分时探针首次Runner因ci脚本直接执行的导入路径问题失败（E-28，与E-26同类）；已按历史修复方式加入仓库ROOT到sys.path。修复后Runner `50963557499` 实际请求成功，121条tick解析通过；prev_close与交易日期缺失作为数据限制保留。



## 2026-12-22｜U05市场生态单元独立运行扩展（隔离测试）

- **建设目标**：在U01/U02/U03/U04/U06/U07与U09已有CLI隔离运行覆盖之外，继续让U05市场生态单元通过真实CLI入口独立跑通。
- **实现**：新增 `tests/test_ecosystem_runtime.py`，使用合成 `market_all`、`indexes`、`boards_concept`、`boards_industry` 事实；通过 `cli.main(["run", "u05_ecosystem", "--test"])` 执行完整UnitBase生命周期。
- **检查范围**：验证U05成功回执、消费事实引用、selfcheck、ENV:MARKET环境观察输出、测试SQLite与测试共享池写入，以及生产SQLite/生产共享池未创建。
- **数据边界**：全部输入均标记为 `synthetic-test-fixture`，不请求真实行情、不代表大盘真实性或生产运行验收；真实数据不是当前单元启动条件。
- **工作流**：`.github/workflows/fact-lineage-tests.yml` 已纳入U05的compile/import与CLI运行测试；由隔离分支push触发Runner。
- **提交**：测试 `dfae6fea229afbd25da636dad991ef91ed2cc4dd`；工作流 `eab3a55bb04a81edf096de0ee6112b7a8e67e621`。
- **状态**：代码与工作流已提交；GitHub Actions Runner结果待回查。未修改U05业务评分/阶段判断，未触碰main，未合并PR #31，未引入中央调度或全局门禁。


- **首轮Runner纠正记录**：run `50964760768` 的compile/import及前四组测试通过，U05运行测试仅在断言 `payload.watch` 时失败。回读U05源码确认其公开契约是 `market_stage/emotion_phase/breadth/top_boards/fact_ref`，并非将内部boxes.watch原样发布；这是新增测试对既有发布契约理解错误，不是U05业务运行失败。已将断言改为核验现有公开契约，未改U05业务代码。修正提交 `d4f465f5bc37fda21e8f61e6902f7c036c6f72d6`，复验待回查。


- **U05复验结果**：修正后的Runner `50964842016` / job `157335835809` Success；compileall、模块导入、事实追踪4项、Candidate-T watch输入5项、U09 CLI 1项、六策略CLI 1项、U05 CLI 1项全部通过。日志回读确认U05测试通过；本轮只证明合成事实下的隔离CLI生命周期，不代表真实大盘或生产验证。


## 2026-12-22｜U10公告情报单元独立运行扩展（Runner待验）

- 新增 `tests/test_announcement_runtime.py`，通过真实CLI入口 `run u10_announcement --test` 执行U10完整生命周期。
- 使用合成 `market_all` 事实与固定公告响应替身；验证事实消费引用、公告分类/发布、回执、自检、测试库/测试池写入及生产路径未创建。
- 公告HTTP来源被测试替身隔离；本轮不验证新浪公告接口可达性、公告实际披露时间或生产真实性。
- 工作流已纳入U10 compile/import与运行测试。提交：测试 `550cef357965748c1a6ddb2d1d8d5f7c00caf8b4`，工作流 `38268e90f5444922854b03a2321e32ee20eb187f`；Runner `50964938676` queued，结果待回查。
- 不修改U10关键词分类、关注对象优先级、公告业务判断；不触碰main，不合并PR #31，不引入中央调度/全局门禁。


- **U10 Runner验收结果**：Runner `50964978785` / job `157336299922` 的compile/import与运行测试步骤均Success；日志回读确认 `test_u10_runs_from_cli_and_publishes_mocked_bulletin_evidence` 通过。U10在合成market_all与固定公告响应下完成CLI运行、公告分类、事实消费回执、selfcheck、测试库/测试池发布和生产路径隔离。该结果不验证外部公告源、真实披露时间或生产行情。


## 2026-12-22｜U11题材/产业链/社会舆情单元独立运行扩展（Runner待验）

- 新增 `tests/test_theme_sentiment_runtime.py`，通过真实CLI入口 `run u11_theme_sentiment --test` 执行完整UnitBase生命周期。
- 输入为合成market_all、boards_concept、boards_industry事实，分别覆盖题材热度watch、退潮exit和普通板块raw路径。
- 验证成功回执、实际事实消费引用、selfcheck、板块覆盖统计、theme_sentiment共享池发布、测试SQLite/测试池存在且生产SQLite/生产池未创建。
- 数据边界：全部为合成测试事实；当前单元描述中的社媒讨论/传闻核验尚未接入。本轮不要求真实行情、社媒或舆情接口，不代表真实性/生产验收。
- 工作流已加入U11 compile/import与CLI运行测试。测试提交 `8ff575aada18fa05e309ece56689f0e34ed05042`；工作流提交 `e810dbd4d527eba58d5f21864fad0acf24cf601f`；Runner待回查。
- 未修改U11评分、hot_min/fade_max阈值、排序和发布契约；不触碰main、不合并PR #31、不引入中央调度或全局门禁。


- **首轮Runner测试侧纠正**：Runner `50965198761` / job `157337028752` compile/import与此前全部测试通过，U11完整CLI测试已完成单元执行、发布和前述字段断言；仅最后一条测试错误地假设CLI回执存在嵌套 `result.coverage`，而coverage已在回执顶层验证。已删除这条无依据的冗余断言，不改U11业务代码/回执契约。修正提交 `39297bf2af38051c4cb2fdf79f0bd5d1c8335d70`，复验待回查。


- **U11修正后Runner验收**：Runner `50965252195` / job `157337206314` 全部完成且Success；compileall、模块导入和“事实追踪及单元运行测试”步骤均Success。U11测试随该工作流通过。修正后验证仍使用合成板块事实，不代表社媒/舆情真实数据或大盘生产验收。


## 2026-12-22｜U12公司历史与风险背景单元独立运行扩展（Runner待验）

- 新增 `tests/test_risk_profile_runtime.py`，通过真实CLI入口 `run u12_risk_profile --test` 执行完整生命周期。
- 使用合成market_all公司快照，覆盖ST风险提示、小市值、PE/PB异常和接近跌停提示，并保留正常样本作为对照。
- 验证成功回执、market_all事实消费引用、selfcheck、扫描/风险计数、risk_profile共享池发布及测试/生产数据库隔离。
- 数据边界：测试样本为合成快照；历史诉讼、处罚、曾用名等档案源尚未接入，本轮不验证这些资料真实性，也不将资料缺失解释为无风险。
- 工作流纳入U12 compile/import与CLI运行测试。测试提交 `9c332a9c68c329baeebeacb6c240dcba0c4166f1`；工作流提交 `9973a89fd128f372d330f2e5dda4067be0152d2d`；Runner待回查。
- 未修改U12风险阈值、风险提示逻辑或不否决原则；不触碰main、不合并PR #31、不引入中央调度/全局门禁。


- **U12 Runner验收结果**：Runner `50965375757` / job `157337618501` Success；compileall、模块导入和完整测试步骤全部Success。U12合成公司快照下的CLI运行、风险提示发布与测试/生产路径隔离验证通过；不代表历史诉讼/监管档案源已接入或生产真实性验收。


## 2026-12-22｜U13资金行为单元独立运行扩展（Runner待验）

- 新增 `tests/test_fund_flow_runtime.py`，通过真实CLI入口 `run u13_fund_flow --test` 执行完整生命周期。
- 使用合成market_all快照和固定分钟行情响应，验证成交额排序、分钟均价偏离代理计算、事实消费引用、coverage、自检、fund_flow共享池发布及测试/生产路径隔离。
- 数据边界：分钟行情响应由测试替身提供，不请求真实接口；资金指标仍按U13既有代理口径标注，不冒充主力净流入/龙虎榜数据。
- 工作流纳入U13 compile/import与CLI运行测试。测试提交 `86e96121cdd9c96e66b65bc4f13bcd7942eb4099`；工作流提交 `cd1fe96e5a0050483ddb2ff77fe2b02991339054`；Runner待回查。
- 未修改U13成交额排序、分钟采样数量、VWAP偏离计算和代理指标定义；不触碰main、不合并PR #31、不引入中央调度/全局门禁。


- **U13 Runner验收结果**：Runner `50965468165` / job `157337918221` Success；compileall、模块导入与完整测试步骤全部Success。U13在合成market_all和固定分钟行情响应下完成CLI运行、均价偏离代理计算、fund_flow发布及测试/生产路径隔离验证；不代表真实分钟行情源可用或资金主力口径真实。



## 2026-12-22｜U08 Position-T持仓做T独立运行扩展（Runner待验）

- 新增 `tests/test_position_t_runtime.py`，通过真实CLI入口 `run u08_position_t --test` 执行完整UnitBase生命周期。
- 使用临时目录中的合成私有持仓文件、合成market_all事实和固定分钟行情响应替身；验证持仓读取、做T观察/候选输出、事实消费引用、coverage、自检、回执及共享池脱敏发布。
- 明确验证成本、数量、可卖数量等私有持仓字段不进入共享池；测试SQLite/测试池存在，生产SQLite/生产池不创建。
- 不修改U08做T公式、参考价计算、风险提示或阈值；分钟数据由固定测试回包提供，不代表真实分钟行情源/盘中生产验收。
- 工作流已纳入U08 compile/import与CLI运行测试；测试提交 `c3dad4be134af1b148d42dcd1ff337733b4fe6e9`，工作流提交 `885c62f90a5245de231dcb4590b2cad59cbb3de1`。Runner `50965877990` / job `157339287996` 与PR检查Runner `50965885152` / job `157339287996`均Success；最新工作流变更对应PR检查Runner `50965910886` / job `157339366916` Success。日志回读确认U08 CLI完整运行用例通过（1/1），此前事实追踪、Candidate-T、六策略、U05及U10–U13运行用例也全部通过。
- U08私有持仓仍不上公共Runner；本次仅在Runner临时目录生成合成持仓，不读取用户真实持仓、不写生产数据、不触碰main、不合并PR #31。



## 2026-12-22｜U14公共行情采集与共享事实池独立运行扩展（Runner待验）

- 新增 `tests/test_market_feed_runtime.py`，通过真实CLI入口 `run u14_market_feed --test` 执行完整UnitBase生命周期。
- 以固定合成行情页、指数、行业/概念板块响应替身验证分页终止、股票去重、市场总数对账、四类facts写入、事实引用发布、coverage、自检与回执。
- 验证测试SQLite/shared_pool-test存在，生产SQLite/生产shared_pool不创建；不请求真实外部行情源，不写生产事实。
- 不修改U14分页、去重、来源优先级、腾讯fallback或质量判断规则；本测试只验证当前代码在确定性输入下能完整运行。
- 工作流纳入U14 compile/import与CLI运行测试；测试提交 `48072de11474e7094905b58c664d68dedb47ea13`，工作流提交 `1d83222b95f66c90435ce062e4761d1e353b898b`；Runner `50966123300` / job `157340063503` Success；日志回读确认U14完整CLI运行用例1/1通过，且事实追踪、Candidate-T、六策略、U05、U08–U13运行用例全部通过。



- **U14首轮测试断言校准**：Runner `50966033325` / job `157339761628` 的compile/import和既有测试均通过，U14已完成运行及发布；仅新增测试将publish字典键误写为facts kind导致末尾断言失败。已回读U14源码，按既有 `market_all/indexes/industry/concept` publish键修正测试，登记E-31；不改U14业务代码。修正提交 `13454653d8856347f40aede4d9ef796f138bb2b1`，Runner `50966123300` / job `157340063503` Success，日志回读确认U14 CLI用例1/1通过；E-31已关闭。



### U14真实公开来源只读探针（独立工作流，待回执）

- 新增 `ci/probe_market_feed_sources.py` 与 `.github/workflows/market-feed-source-probe.yml`，独立检查新浪全市场分页、市场总数、五个指数快照、行业板块、概念板块。
- 探针只请求公开数据并打印来源状态、返回数量、少量样本与源时间；明确不写state、不写facts、不写共享池、不触发任何策略或交易。
- 各来源独立捕获失败；单源不可用不掩盖其他来源结果。探针结果只证明本次接口可达/可解析，不直接证明全市场覆盖、盘中时效或生产数据质量。
- 脚本提交 `d01c504b5418d9e138405464e766a14917bc6de4`，工作流提交 `572abbe960c5786d46646ddb845ab34971d272cc`；Runner `50966178254` 已启动，当前Job `157340246723` 仍在运行，真实来源结果待回读。



### U14真实数据端到端隔离采集（Runner待验）

- 在只读接口探针通过后，新增 `ci/run_market_feed_live_test.py` 与 `.github/workflows/market-feed-live-test.yml`，通过真实CLI `run u14_market_feed --test` 调用当前公开行情源。
- 使用GitHub Runner临时工作目录，真实采集market_all、指数、行业/概念板块并写入临时测试facts与测试共享池；强制核验生产state.sqlite和生产shared_pool输出不存在。
- 回执输出全市场采集数量、官方总数、差额、分页成功/失败数、数据来源、板块/指数覆盖、fact_id和样本ticktime。
- 该流程不使用用户真实持仓、不写仓库runtime-data、不写生产数据库/生产共享池、不触发下游策略或交易；Runner结束后临时数据随环境销毁。
- 脚本提交 `378aad2e9137b96bf6330c108f0542067347e925`（该首次提交未进入建设分支，见E-32），建设分支有效脚本提交 `bdd6a05449abe6d36db8e6f3361411997779d1aa`，工作流提交 `3dd45a072f81a9e35b34ed1e21c21c60ac45c5f4`。Runner `50966424830` / job `157341071453` Success；真实U14 CLI status=success，market_all 5582/5582、gap=0、56页成功/0失败，指数5、行业49、概念172；fact_id均生成，selfcheck与共享池发布成功，测试库/测试池存在，生产库/生产池不存在。

- **U14真实端到端Runner入口修复与复验**：首轮Runner `50966320080` 因脚本提交未进入该工作流checkout分支而在执行前失败，未请求行情、未运行单元；已将同一脚本重新提交到建设分支 `bdd6a05449abe6d36db8e6f3361411997779d1aa`。修复后Runner `50966424830` / job `157341071453` Success，真实采集5582/5582、gap=0、56页成功/0失败、指数5、行业49、概念172；测试写入与生产路径隔离全部通过，E-32关闭。

- **分支误投恢复记录（E-33）**：U14 live-test脚本的首次文件创建意外落入main；已删除main上的该文件并回读确认main路径不存在，建设分支文件存在。main文件树已恢复，但提交历史留下误加/删除两条记录，未强制改写历史；后续每次文件写入后立即核验目标分支ref和文件路径。


## 当前独立CLI运行覆盖（2026-12-22）

- **14/27个单元已完成完整CLI隔离运行验证：U01–U14全部通过。** 每个单元使用自身真实CLI入口和UnitBase生命周期；根据单元特性使用合成事实/固定来源响应，核验回执、自检、事实消费、状态保存、共享池发布和测试/生产隔离。
- U14另完成真实公开来源端到端采集：5582只市场快照与来源报告总数5582对账一致，gap=0；56页成功、0页失败；指数5、行业板块49、概念板块172。
- **尚未完成完整CLI隔离运行验证：U15–U27（13个单元）**。不以此阻止U01–U14继续运行，也不把14/27夸大为全系统完成。
- 数据时效边界：U14此次完整采集记录的样本ticktime为11:34:59，Runner采集时间约11:49（北京时间）；市场分页源未提供可核验交易日期，指数时间样本约11:35。该结果证明真实来源全量采集链路可用及总数对账，不证明秒级实时性或连续盘中刷新；需后续独立验证刷新延迟、时间连续性和跨时段表现。


### U15盘前外部市场回顾单元（CLI隔离测试与真实数据Runner待验）

- 回读 `units/u15_global_review.py`、`core/sources.gb_global()`、UnitBase及现有CLI测试契约；保持原有外盘指数均值/情绪分档规则，不修改阈值与业务结论。
- 新增 `tests/test_global_review_runtime.py`：通过真实CLI `run u15_global_review --test` 使用4个固定合成指数样本，覆盖情绪汇总、watch/raw写入、共享池发布、回执、自检和测试/生产路径隔离；另覆盖外部来源异常时partial降级、不崩溃。
- 新增 `ci/run_global_review_live_test.py` 与独立工作流 `.github/workflows/global-review-live-test.yml`：在Runner临时目录直接调用当前新浪外盘公开来源，真实执行U15 CLI测试模式，回读指数样本、时间、情绪、测试库/池写入与生产路径隔离；无真实数据时保留失败证据，不影响合成CLI测试。
- 新增测试提交 `7fbb269ec6dad06726bd5f55078a3014f76ae1d4`，CI更新提交 `9196102b5f050f40b65d94484c3f2922ea1078e2`，真实数据脚本提交 `74dfe01415a92813ddc6903dc6e04ccc220e7fe9`，独立工作流提交 `4de6bd86daff7ac9e581d492c29bf731db1c59f7`。Runner结果待回读。


- U15首轮Runner问题定位：四个合成指数平均涨幅实际为+0.775%，低于既有+1.0%偏暖阈值，正确分类为“中性”；只修正测试预期（E-34），不动业务阈值。真实来源Runner在发请求前因ci脚本未加仓库根目录而无法import cli，按E-26/E-28既有方案修复sys.path（E-35）。修正提交分别为 d0a03650edc110c32b96aada17f6f57b9d2c326a、5543d62f1b77b1d6663a206a335020940eb8bac0；U15合成CLI Runner 50967054381 与真实来源Runner 50967186720 均Success，E-34/E-35已关闭。


- **U16首次CLI启动发现注册表ID错配（E-36）**：实际实现/UNITS注册ID为 u16_prewarm，但 registry.PLANNED 写成 u16_warmup，导致CLI返回not_implemented。已将规划表键修正为 u16_prewarm，并同步修正测试与真实数据Runner；U16业务代码未改。修复提交 registry ac71625fb3b0212c76aaad884b3f0496d3ce73ea、测试 4083722afbefbbfe2684f55603a77696bb7743f2、真实数据Runner e9dfa58590acca38ecd0f0ddbb46c88624137e1b，等待Runner复验。

- **U16测试断言修正（E-37）**：U16完整CLI已成功生成watch并发布，测试却误把store内部raw初始事件数当作receipt.written.raw契约；已只删除该冗余断言，保留watch、事实消费、发布、自检及隔离断言，不改业务代码。修正提交 6e764b538117a9cc1c04e3d00ae1e4fd47ccb9ac，待Runner复验。


### U16交易日预热单元（隔离CLI与真实行情集成已通过）

- 新增 tests/test_prewarm_runtime.py：真实CLI run u16_prewarm --test，使用合成market_all与上游公开输出，验证候选汇总、关键价位、公告分类、facts消费、watch发布、缺事实时insufficient_data降级及测试/生产隔离。
- 修复registry.PLANNED中U16标识与类实际unit_id错配：统一为 u16_prewarm，E-36关闭；测试中raw初始事件计数断言与UnitStore计数契约不符，已删除冗余断言，E-37关闭。未改U16业务规则。
- 合成CLI Runner 50967523548 / job 157344642616 Success，U16两项测试通过。
- 新增 ci/run_prewarm_live_test.py 与独立工作流 prewarm-live-test：先由U14真实采集市场快照，再将测试候选写入test共享池，执行U16真实CLI test模式。
- 真实数据集成Runner 50967401214 / job 157344243049 Success：U14采集5582行、data_date=2026-12-22、source=sina_rank、fact_id=market_all:2026-12-22:73e820003198bd7d；U16消费同一fact_id与fact_version，watchlist生成2条（安徽凤凰、纬达光电），selfcheck和发布成功，两个单元的测试库/测试输出存在，生产库/生产输出均未创建。上游候选是标明的测试夹具，行情字段来自真实U14采集；这不是两只股票的真实策略推荐或盘前结论。


## 当前独立CLI运行覆盖（2026-12-22 11:57，北京时间）

- **16/27个单元完成完整CLI隔离运行验证：U01–U16全部通过**；U15、U16为本轮新增。U17–U27仍待逐个验证，不将27个既有实现文件等同于27个已复验单元。
- U15：合成CLI测试Runner 50967054381 Success；真实公开外盘来源Runner 50967186720 与含源时间回读的Runner 50967646807 Success。真实取得道琼斯+0.45%、纳斯达克+0.52%、标普500+0.66%、恒生指数约+0.19%（不同采样回执中恒指有轻微波动），当次平均+0.47%，既有规则判为中性；测试池写入成功，生产路径未创建。
- U15源时间样本：道指/标普为 2026-12-22 05:44:04，纳指为 09:19:24，恒指标注 hk realtime。时间字段为源端原值、时区/刷新口径未统一，不能视为同一时刻截面；当前只记录，不擅自修改既有平均算法或阈值。后续需按源时区、交易时段、采集时间与延迟逐步规范。
- U16：合成CLI Runner 50967523548 Success；真实行情集成Runner 50967401214 Success。U14真实采集5582行，data_date=2026-12-22，fact_id=market_all:2026-12-22:73e820003198bd7d；U16消费同一fact_id/fact_version，生成2条测试watch清单（安徽凤凰、纬达光电），发布与selfcheck通过，U14/U16测试库和测试输出存在，生产库/生产输出未创建。上游候选为明确标记的测试夹具，行情事实来自真实采集，不代表真实策略推荐。
- E-34/E-35已通过U15修正后Runner关闭；E-36/E-37已通过U16 CLI及真实数据集成Runner关闭。
- 下一批按U17集合竞价、U18盘中动态扫描、U19二次扫描继续推进；仍保持各单元独立，不增加中央调度或全局门禁。


### U17集合竞价观察单元（CLI隔离运行与真实行情源探针通过）

- 新增 tests/test_auction_runtime.py，通过真实CLI run u17_auction --test，测试时将交易阶段明确替身为auction，固定两只合成股票竞价开盘/昨收，验证高开+5%、低开-5%、候选订阅、market_all事实引用、发布、自检、测试/生产隔离；另验证非竞价时段正确skipped且不请求行情。
- Runner 50967821731 / job 157345644082 Success；U17两项CLI用例通过。该测试验证竞价业务路径与窗口外降级，不代表本次真实竞价窗口运行。
- 新增只读来源探针 ci/probe_auction_quote_source.py；Runner 50967883242 / job 157345850767 Success。新浪行情源对安徽凤凰（bj920000）、纬达光电（bj920001）均返回open、prev_close、price、source_date、source_time字段。
- 本次探针采样时间约北京时间11:59，源时间均为11:34:59，约滞后24分钟；只能证明接口可达及字段可解析，不证明竞价窗口实时性。U17真实竞价时段的端到端验证待下一个交易日9:15–9:30窗口，不伪造本次auction实跑结论。
- 当前完整CLI隔离运行验证累计 **17/27（U01–U17）**；U18–U27继续逐个推进。


### U18盘中动态扫描单元（合成CLI与真实行情集成Runner待验）

- 回读U18当前代码及E-22历史根因/修复：真实新浪快照没有change_pct字段，必须保留现有现价/昨收换算与基准回退逻辑；不改涨幅阈值、异动规则或VWAP偏离规则。
- 新增 tests/test_intraday_runtime.py：真实CLI run u18_intraday_scan --test，模拟intraday模式并故意提供不含change_pct的新浪快照，验证现价/昨收换算、delta、分钟VWAP偏离、watch发布、自检与测试/生产隔离；另验证afterhours回放不请求实时快照。
- 新增 ci/run_intraday_live_test.py 与独立工作流 intraday-live-test：先用U14真实采集market_all，再将两条明确标记的测试候选写入test共享池，执行U18真实CLI test模式并调用真实新浪快照、腾讯分钟接口，回读实际source_timestamp、涨幅换算、分钟数据、coverage与生产隔离。
- 本轮不把非竞价窗口数据冒充竞价，也不把回放结果冒充盘中；U18真实来源合成CLI Runner 50971646016 / job 157358222810 Success，三项测试通过（推荐日+3交易日成功/失败、未成熟pending重试、终结案例不重复、空历史skipped）；真实K线Runner 50971608868 / job 157358104144 Success：两只真实日线均取得，最新日2026-12-21早于pick_date 2026-12-22，首次pending=2、第二次pending_retry=2，仍不生成虚假收益；私有cases.jsonl有4次尝试/2个唯一案例，公共池只发布摘要，生产路径未创建。E-44关闭。


### U19二次扫描与独立复核单元（合成CLI与真实数据集成Runner待验）

- 回读U19业务代码：只读market_all、boards_concept与上游公开outputs，使用腾讯分钟数据做分时重心/量价/板块共振第二意见；不改写上游策略输出，不否决原候选。
- 新增 tests/test_double_check_runtime.py：合成三类样本覆盖确认/存疑/不看好分档、分钟结构、量价、板块共振、facts消费、共享池发布、自检、上游输出保持不变、缺market_all时降级与测试/生产隔离。
- 新增 ci/run_double_check_live_test.py 与独立工作流 double-check-live-test：U14真实采集market_all和boards_concept，测试候选作为明确标记的上游输入，U19实际调用腾讯分钟接口并发布独立复核意见；不写生产库/生产池、不改上游候选。
- Runner待回查。


- **U18真实运行发现并修复源时间追踪缺口（E-38）**：首次真实U18 Runner已成功获取新浪快照和腾讯分钟数据（2只股票、quote_fail=0、minute_fail=0、phase=noon、replay=false），但事件source_timestamp因只读ticktime而缺失。现改为优先读source_timestamp，再读ticktime，最后兼容date+time；新增持久化断言。不改E-22换算、VWAP与阈值。修复提交a5432eb48eda452692908e9efc06d629ad36fdc4，测试提交f9357faf2a0523d1e3441340f5aca87f68218b26，等待复验。


## U18–U19真实数据复验结果（2026-12-22 12:04，北京时间）

- **U18 E-38已关闭**：修复source_timestamp读取后，合成CLI Runner 50968493508与真实U18 Runner 50968488886 / job 157347814225 Success。真实U14 market_all 5582行，U18在noon阶段replay=false扫描浦发银行、平安银行；quote_fail=0、minute_fail=0；两只股票源时间均持久化为2026-12-22 11:30:00，分钟末笔时间1130，VWAP分别10.482/11.733，测试库/池写入成功，生产路径不存在。没有显著异动告警，说明本轮观察结果平稳，不是单元没有运行。
- **U19真实数据集成通过**：Runner 50968399216 / job 157347521723 Success；U14真实采集market_all与boards_concept两类facts，U19消费同一轮fact_id/fact_version，并实际请求腾讯分钟数据。浦发银行、平安银行各返回121条分钟记录，half_day_rising均为true，minute_fail=0，复核结果均为确认；浦发银行复核分65分（分时上移但量价条件不满足），平安银行80分（分时上移且量价条件满足）；测试数据库/测试池发布成功，生产库/生产池未创建。候选来自明确标记的测试夹具，不代表正式选股推荐；U19只给第二意见，不修改上游结果。
- **当前完整CLI隔离运行覆盖：19/27（U01–U19）**。U18/U19均已通过合成CLI测试；U18另完成真实U14→U18数据链路，U19完成真实U14事实+腾讯分钟数据链路。U20–U27继续推进。


### U20午后动态观察单元（合成CLI与真实分钟数据集成Runner待验）

- 回读U20现有逻辑：午后成交量占比、午盘后价格变化、收盘后/非午后replay标记；不修改原有40%量能和+1.0%拉升阈值。
- 新增 tests/test_afternoon_runtime.py：真实CLI run u20_afternoon_watch --test，模拟afternoon阶段验证午后量能占比、午盘后涨跌、信号发布；模拟noon阶段验证replay=true、没有午后分钟数据时不生成假信号。
- 新增 ci/run_afternoon_live_test.py 与独立工作流 afternoon-live-test：U14先采真实market_all，测试候选从test共享池输入，U20调用真实腾讯分钟接口；根据实际执行时段标注afternoon/replay，不强制伪造午后阶段。
- Runner待回查。


### U20午后动态观察单元（合成CLI测试通过，真实数据Runner运行中）

- 合成CLI Runner 50968771433 / job 157348753685 Success；两项测试覆盖午后量能占比/午盘后涨跌计算，以及noon阶段replay=true且没有午后分钟数据时不产生虚假信号。
- 真实数据Runner 50968822199 / job 157348913532 正在执行：先采集U14真实market_all，再由U20真实CLI test模式调用腾讯分钟接口；按实际时间判断afternoon或replay，结果待回读。


## 当前独立CLI运行覆盖更新（2026-12-22 12:06，北京时间）

- **20/27个单元完成完整CLI隔离运行验证：U01–U20全部通过**。U20合成测试Runner 50968771433 / job 157348753685 Success；真实U14→U20集成Runner 50968822199 / job 157348913532 Success。U20在noon阶段明确标记replay=true，真实腾讯分钟源无失败但没有午后分钟条目，因而不产生午后信号；不是漏跑，也不是伪造信号。
- U21–U27继续推进；U21重点检查真实分钟数据不含14:30之后尾盘数据时，不得把上午最后8条误判为尾盘。


- **U21发现尾盘误判并修复（E-39）**：测试暴露noon阶段只有上午tick时，原实现仍取最后8条tick并误判尾盘拉升。根因是未按14:30时间窗口过滤。现仅用14:30后tick，且数量足够才计算尾盘变化；不改阈值。修复提交9dae2c297c37ca74d26e63b2baa4593b9f1405df，等待Runner复验。


### U21尾盘观察单元（合成CLI已通过，真实分钟数据Runner待验）

- U21首轮测试暴露E-39：noon阶段只有上午tick时，原实现将最后8条误作尾盘；修复为只筛14:30及之后的分钟tick，且足够数量后才计算尾盘变化/量能。既有阈值不变。
- 修复后Runner 50969190154 / job 157350113761 Success；两项测试通过：真实尾盘样本正确识别拉升/跳水，上午-only样本不再生成尾盘信号。
- 新增 ci/run_tail_watch_live_test.py 与独立工作流 tail-watch-live-test：先由U14真实采集market_all，再用测试候选触发U21，实际请求腾讯分钟接口；若处于14:30前，只能报告无尾盘tick，不得输出虚假尾盘模式。Runner 50969314056 / job 157350525434 Success：U14真实采集5582行，U21调用腾讯分钟源minute_fail=0；phase=noon/replay=true，浦发银行和平安银行源时间均11:30:00，tail_chg/tail_vol_spike均null、pattern均null、尾盘拉升/跳水计数0、published_signals为空；测试库/测试池发布成功，生产路径未创建。E-39关闭。


### U22收盘归档单元（合成CLI与真实事实归档Runner待验）

- 新增 tests/test_close_archive_runtime.py：真实CLI run u22_close_archive --test，验证market_all/boards_concept/boards_industry事实目录、多个上游公开输出归档、私有证据快照、公共归档摘要、缺事实降级与测试/生产隔离。
- U22私有归档明细保存在本单元事件evidence_snapshot中；共享池只发布facts类型清单、归档日期与输出数量摘要，不复制其他单元私有SQLite。
- 新增 ci/run_close_archive_live_test.py 与独立工作流 close-archive-live-test：先运行U14真实行情/板块采集、U15真实外盘回顾，再运行U22真实CLI test模式归档；同时验证真实facts日期、fact索引、U14/U15公开输出副本与生产路径隔离。
- 合成CLI Runner 50970182078 / job 157353394725 Success；真实集成Runner 50970187458 / job 157353416704 Success。U14采集真实market_all与boards_concept；U19真实分钟复核输出confirmed=2；U23汇总当日recommend=1、candidate=1、confirmed_by_u19=2、risk_overlap_units=1，且U01昨日/今日candidate差分+1。U23只读共享池历史，没有访问其他单元私有库；测试数据库/测试输出存在，生产路径不存在。E-42关闭。


## 当前独立CLI运行覆盖更新（2026-12-22 12:09，北京时间）

- **21/27个单元完成完整CLI隔离运行验证：U01–U21全部通过**。U21合成CLI Runner 50969190154与真实U14→U21分钟集成Runner 50969314056均Success；E-39尾盘时间过滤问题已关闭。
- U22收盘归档已通过：合成CLI Runner 50969527254 / job 157351250962 Success；真实归档Runner 50969527361 / job 157351251884 Success。U14真实market_all/boards_concept/boards_industry三类facts均按2026-12-22归档；U14/U15/U01三个公开输出被纳入U22私有归档副本；共享池仅发布摘要（facts类别清单、归档日期、输出数量），未公开私有归档明细。U14/U15/U22测试数据库与输出存在，生产路径未创建；E-40关闭。
- U23–U27待推进。


## 当前独立CLI运行覆盖更新（2026-12-22 12:10，北京时间）

- **22/27个单元完成完整CLI隔离运行验证：U01–U22全部通过**。U22完成合成CLI、真实U14/U15事实归档与公开输出快照验证。
- U23–U27尚待逐个推进；不以剩余单元未完成阻断前22个单元持续运行。


- **E-41注册表规划ID全量对齐**：回读发现除已修U16外，U15/U19/U20/U21/U22/U24/U26/U27的PLANNED键也保留旧名。已统一所有PLANNED键与实际UnitBase.unit_id，并新增registry contract test防止回归；不改单元业务逻辑。提交 registry c510344712b83873884aa46161b1778078d573b1、test 8c24db5d2f259667f67af37d9588879004090f86、workflow 3008930201bb93fcd151463a2d21db7dcd7f4266，等待Runner复验。


### U23每日策略复盘单元（合成CLI与真实池历史集成Runner待验）

- 新增 tests/test_daily_review_runtime.py：真实CLI run u23_daily_review --test，验证追加式共享池历史的今日/昨日数量对比、U19确认数汇总、U12风险标记重叠、空历史零基线输出与测试/生产隔离；不读取其他单元私有SQLite。
- 新增 ci/run_daily_review_live_test.py 与独立工作流 daily-review-live-test：先U14真实采集market_all/boards_concept，再用明确标记的测试策略输出和风险提示建立共享池历史，U19实际调用腾讯分钟源发布第二意见，最后U23只读池历史生成日报统计。
- 合成CLI Runner 50971035036 / job 157356217209 Success，三项测试通过（推荐日+3交易日收益、当前日推荐pending、空历史skipped）；真实日线Runner 50970895193 / job 157355752957 Success，2只真实K线均返回、kline_fail=0，但最新交易日2026-12-21早于测试推荐日2026-12-22，故evaluated=0、pending=2、ranking为空。没有把推荐前走势冒充推荐后收益。E-43关闭。


- **U23首轮Runner导入失败（E-42）**：历史events.jsonl夹具的换行转义在生成源码时被展开，导致字符串字面量断裂；尚未执行U23业务。已在测试与真实Runner中修正为显式\\n，不改业务逻辑。修正提交test 7a7c37903495c4be43d9e8fb458bfa21fcae9b78、runner aa947c1020b6b11e083d6434456628b084146860，等待复验。

- **注册表ID一致性复验**：Runner 50970182078 / job 157353394725 Success，test_registry_contract断言PLANNED与UNITS集合一致、每个类unit_id与键一致；E-41关闭。
- **U23合成CLI复验**：Runner 50970182078同一Job内test_daily_review_runtime两项用例均通过（今日/昨日差分、U12风险重叠、U19确认数、空历史基线、测试/生产隔离）；E-42的语法修正测试侧已通过，真实U23集成Runner 50971247339 / job 157356909878 Success；三项测试通过：跨月与规则版本计数、单月accumulating=true、空历史skipped；测试状态库/测试池输出成功，生产路径未创建。U25输入为共享池公开历史，不要求外部行情源。


## 当前独立CLI运行覆盖更新（2026-12-22 12:15，北京时间）

- **23/27个单元完成完整CLI隔离运行验证：U01–U23全部通过**。U23已完成合成CLI测试、U14/U19真实数据驱动的共享池历史汇总；注册表契约测试通过，E-41关闭。
- U24每周策略效果评估、U25月度复盘、U26自我学习、U27推荐展示与用户通知仍待推进。


### U24每周策略效果评估单元（合成CLI与真实日线Runner待验）

- 新增 tests/test_weekly_review_runtime.py：真实CLI run u24_weekly_review --test，使用多策略历史推荐和固定日线样本验证去重、跨策略归属、N日收益计算、策略排名、best_unit、无历史时skipped与测试/生产隔离。
- 新增 ci/run_weekly_review_live_test.py 与独立工作流 weekly-review-live-test：在测试共享池注入明确标记的历史候选，U24真实调用新浪日线K线接口，回读样本日线、基准收盘、最新收盘、收益、source_timestamp与策略排名；只写test数据库/池。
- Runner待回读。


- **U24真实数据发现收益基准错位（E-43）**：新浪30日K线按日期升序，最新到2026-12-21；原代码用固定数组第4项与最新收盘计算收益，甚至把2026-12-22当天推荐误写成推荐后收益。现改为按pick_date精确定位，取后续第N个交易日；数据尚未成熟时只记pending、不计入排名。保留horizon_days与策略排名规则。修复提交5dd27b610eb35f06bdf7e56d20338802899731a、测试提交8c97abe8f6d7fb0124b18a79fd96fa08292bb3cb；合成CLI Runner 50971035036与真实日线Runner 50970895193均Success，E-43关闭。


## 当前独立CLI运行覆盖更新（2026-12-22 12:20，北京时间）

- **24/27个单元完成完整CLI隔离运行验证：U01–U24全部通过**。U24已完成真实新浪日线源验证，并修正推荐日期对齐；尚未成熟的当日推荐正确保持pending。
- U25月度复盘、U26自我学习、U27展示通知仍待推进。


### U25月度策略复盘与升级研究单元（合成CLI测试待Runner复验）

- 新增 tests/test_monthly_review_runtime.py：真实CLI run u25_monthly_review --test，验证跨月记录计数、策略活跃交易日、rule_version演进统计、单月积累中状态、无历史时skipped及测试/生产隔离。
- U25的数据输入是共享池公开历史，不直接调用外部行情接口；当前系统刚开始积累，单月/单日记录必须明确标注accumulating，不得虚构月度胜率或升级结论。
- Runner待回读。


## 当前独立CLI运行覆盖更新（2026-12-22 12:22，北京时间）

- **25/27个单元完成完整CLI隔离运行验证：U01–U25全部通过**。U25月度复盘已验证跨月统计与数据积累期降级。
- U26 A股案例学习、U27推荐展示/通知为最后两个待验证单元。


### U26 A股案例学习单元（合成CLI与真实日线pending重试Runner待验）

- 回读U26发现与U24相同的推荐日对齐问题，并发现pending案例被永久标记done、无法随未来日线到达而重验。现修正为按pick_date精确匹配后续N个交易日；未成熟pending保留并在后续运行重试，success/fail或已成熟中性结果才终结。
- 新增 tests/test_learning_runtime.py：覆盖成功/失败标签、推荐日+3交易日收益、当日推荐无后续日线时pending、后续日线到达后pending升级为success、最终案例不重复沉淀、私有cases.jsonl与公共摘要隔离、空历史skipped。
- 新增 ci/run_learning_live_test.py 与独立工作流 learning-live-test：测试池注入当日候选，U26真实调用新浪日线；若最新日线早于推荐日，必须pending并在第二次运行重试，cases.jsonl留在私有单元目录。
- Runner待回读。


## 当前独立CLI运行覆盖更新（2026-12-22 12:25，北京时间）

- **26/27个单元完成完整CLI隔离运行验证：U01–U26全部通过**。U26已完成合成成功/失败样本、真实新浪日线、未成熟案例重试和私有案例库隔离。
- 仅剩U27推荐展示与用户通知单元待完整CLI验证。


### U27推荐展示与用户通知单元（合成CLI与真实公开输出集成已通过）

- 新增 tests/test_display_runtime.py：真实CLI run u27_display --test，验证按ORDER汇总共享池公开输出、生成reports/daily_brief文件、共享池发布、自检、空池skipped与测试/生产隔离；注入U08私有哨兵字段验证简报绝不包含U08持仓/私有数据。
- 新增 ci/run_display_live_test.py 与独立工作流 display-live-test：U14真实采集、U15真实外盘、U11真实题材facts、U12真实风险facts、U19真实分钟复核、U23每日复盘后运行U27；上游候选用明确标记的测试输入，U27只消费公开池输出。
- 合成CLI Runner 50971915129 / job 157359102144 Success，两项测试通过；真实公开输出集成Runner 50971915253 / job 157359102997 Success：U14真实采集5582只股票，U15外盘指数、U11题材、U12风险、U19真实分钟复核与U23日报均成功发布；U27汇总7个公开单元，生成938字符简报，关键章节齐全；U08私有哨兵未进入简报。U27测试库/测试池发布成功，生产数据库/生产输出不存在。


## 最终独立运行覆盖（2026-12-22 12:28，北京时间）

- **27/27个单元均完成完整CLI隔离运行验证：U01–U27全部通过。** 每个单元通过真实CLI入口、UnitBase生命周期、状态/回执/自检及测试/生产路径隔离检查；各单元仍独立运行，不依赖中央调度。
- 真实公共数据已接入并跑通多条链路：U14全市场5582只股票、56页、总数差0；U15外盘指数；U16消费U14 market_all；U18新浪快照+腾讯分钟；U19腾讯分钟第二意见；U20/U21午休回放无虚假午后/尾盘信号；U22归档U14/U15事实；U23汇总U19历史；U24/U26真实新浪日线按推荐日期正确pending并等待后续交易日；U27汇总真实公开输出并排除U08私有数据。
- 真实性边界仍按实际数据逐步提高：U17真实竞价窗口尚待下一个交易日9:15–9:30；U15源时间未统一；U11社媒讨论/传闻核验源未接入；U12历史诉讼/监管处罚/曾用名明细待接入；U24/U26的真实推荐后收益需等推荐日期之后的足够交易日。
- 所有Runner均在临时test目录执行，未写生产SQLite/生产共享池。当前仅验证运行与数据链路，不代表正式实盘策略收益或自动交易已验收。


## 真实大盘接入体检（2026-12-22 12:35，北京时间）

- 已启动并回读14条真实数据/集成工作流：U14市场源探针与全市场采集、U15外部指数、U16预热、U17报价字段探针、U18盘中扫描、U19二次复核、U20午后观察、U21尾盘观察、U22收盘归档、U23日报、U24周评、U26案例学习、U27展示，以及独立市场源探针；14/14 Runner均Success。
- U14真实新浪市场列表返回5582行、报告总数5582、分页失败0；真实板块返回行业49、概念172。注意列表快照本身未提供统一源时间，不能仅凭该字段宣称5582只股票同一秒刷新。
- U15外部市场4个指数成功入池；各指数源时间不完全一致，需保留分源时间。
- U17只验证新浪报价接口可达、报价字段可解析：两只候选样本返回报价，source_timestamp=2026-12-22 11:34:59；这不是9:15–9:30真实竞价窗口验收。
- U18/U19/U20/U21使用真实U14市场事实及真实腾讯分钟接口，样本quote_fail/minute_fail均为0；午休期间最新分钟数据停在11:30，不能视为13:00后的实时刷新。
- U24/U26真实新浪日线成功返回；最新日线2026-12-21，推荐日2026-12-22，故正确pending、不虚构收益。
- U27真实集成汇总7个公开单元、生成938字符简报，市场/题材/风险/二次复核/日报章节齐全，U08私有哨兵未输出。
- 另新增 ci/run_all_market_live_test.py 与 all-market-live-test.yml：先真实运行U14，再通过既有ci/run_group.py以mode=test运行全部公开单元（26个）；U08持仓单元因真实持仓属于私有数据，明确不在公共Runner加载。该全公开单元真实行情烟雾测试正在运行，待回读逐单元回执。
- 所有上述工作流均在隔离测试模式，不写生产SQLite/生产共享池，不下单。13:00开盘后仍需再次验证分钟行情是否恢复刷新；当前通过的是源可达/数据链路，不是实盘交易验收。


### 全部单元真实大盘烟雾测试回执（2026-12-22 12:42，北京时间）

- 全公开组Runner `50973622410` / job `157364737914` Success：26/26公开单元全部有回执，24 success、2 skipped、0 failed；missing=0、unexpected=0。U14真实刷新market_all 5582只，56页成功、分页失败0、重复0、对账差0；U01/U02/U03/U04/U07真实新浪K线成功，kline_fail=0；U09/U13/U18/U19/U20/U21真实腾讯分钟接入成功，minute_fail=0；U05消费5582只全市场事实；U10公告源成功；U11/U12读取真实市场/板块事实；U22/U23/U24/U25/U26/U27均完成各自生命周期并发布公开摘要/历史结果。
- 两项skipped均有明确原因：U16在全组顺序中先于策略单元执行，空白测试工作区尚无策略候选；U17在12:39午间运行，时段为noon，正确跳过集合竞价业务。U16另有独立真实预热Runner `50973099413` / job `157363012674` Success：真实U14 5582行，U16 watchlist=2、公告输入可用。U17报价源只读探针 `50973106092` / job `157363034059` Success，2只样本报价字段可解析，源时间11:34:59；真实9:15–9:30竞价逻辑仍待下一个交易日窗口。
- U08真实分钟单元单独Runner `50974120994` / job `157366400670` Success：先采真实U14，再使用临时合成持仓（浦发银行100股）调用U08，positions=1、analyzed=1、minute_fail=0；公共池只发布脱敏观察结论，成本/数量未发布；test DB/池存在，生产DB/输出不存在。真实用户持仓没有被读取或上传。
- 全部公开组生产SQLite=0、生产共享池输出=0；所有结果留在GitHub Runner临时测试环境。
- 午间真实快照的时间边界：U14全市场rank源未提供逐股source_timestamp，虽然采集时间为12:38且数量对账一致，不能声称5582只报价同秒刷新；独立报价样本时间11:34:59，腾讯分钟末笔11:30。13:00后需重新测source_timestamp/last_tick_time是否推进到13:00之后。


### 2026-12-22 调度与共享池安全复核（保持运行行为不变）

- 复核范围：`.github/workflows/scheduled-run.yml`、`ci/run_group.py`、`core/pool.py`、`core/facts.py`，并回顾 `ERRORS.md` 中 E-26/E-28（入口路径）、E-30/E-31/E-34/E-37/E-41/E-46（测试契约/注册契约误判）、E-32/E-35/E-42（Runner入口/脚本问题）、E-33/E-45（误写main分支）等历史案例。
- 当前事实：分组内 `run_units()` 仍按列表顺序逐个启动；U14行情采集被放在需要其数据的组内单元之前，现有顺序具有数据供给意义。共享池 `outputs/<unit_id>/` 按单元分目录，单元之间读取公开事实/输出；`core.pool.publish()` 的线程锁仅保护当前Python进程，不构成跨Runner分布式锁。
- 工作流当前使用同一 `xiaoyi-runtime` concurrency group，`cancel-in-progress: false`。GitHub官方当前支持 `queue: max`（最多100个pending），但启用后会把所有触发按等待顺序排队；对盘中刷新任务可能产生过期任务积压，且队列满仍会拒绝新任务。当前检查到的最近Actions记录主要是分支测试运行，未取得足够证据证明生产定时触发曾被pending替换。
- 安全决策：本轮不启用 `queue: max`，不改全局并发策略，不并行化 `run_units()`，不改共享池锁/写入方式。原因是尚未完成按触发类型区分“必须保留的一次性任务”与“可合并的刷新型任务”，也尚未证明各单元写入/状态目录在多进程下无冲突。贸然改动可能把漏触发问题变成过期行情回放或共享文件竞争。
- 可继续推进的低风险方向：先补充可观测性（记录每个单元排队前/启动/结束时间、耗时、共享事实版本/采集时间、跳过原因），建立基线；再基于真实耗时与目录写入审计，逐个识别可并行的独立单元。保持现有启动入口、顺序和业务逻辑不变，先做测试覆盖，再逐项启用。
- 回滚原则：任何调度优化先在隔离分支、测试模式和独立Runner验证；若出现回执缺失、单元未启动、数据时间倒退、生产/测试路径串写或共享池事件损坏，立即回滚该项优化，不影响现有主线运行。


## 2026-12-22｜12:51 调度与共享池安全复核同步

- 已同步本轮安全复核：分组内单元仍按既有顺序启动；共享池读取无需单元间逐个向U14排队请求，但同一组的启动仍是串行执行。
- 当前不启用 `queue: max`，不并行化 `run_units()`，不修改共享池写入锁和生产调度行为；先取得真实耗时、触发类型和写入目录证据，再决定局部优化。
- 本轮不改任何单元业务逻辑、评分阈值、启动入口或生产运行规则；只更新进度记录，避免为减少等待而引入启动回归或过期行情积压。
- 详细技术依据、历史错误回顾、风险与回滚原则见 `docs/blueprint.md`「2026-12-22 调度与共享池安全复核（保持运行行为不变）」。
- 分支：`gpt/p0-fact-lineage-20261222`；main未修改；PR #31保持Draft/未合并。
- 本轮文档提交后的Actions测试当时仍处于queued，未标记为通过；须以之后回读的Runner结果为准。




## 2026-12-22｜单元级回执可观测性补强（隔离分支试行）

- 在 `gpt/p0-fact-lineage-20261222` 分支扩充 `ci/run_group.py`：每个单元回执记录queued/start/finish时间、总耗时毫秒、启动时交易阶段，并保留原始run_id、规则版本、状态、跳过原因、错误、notes和完整consumed_facts。
- 事实引用携带fact_id/fact_version/data_date/collected_at/source_timestamp/source/quality_status；明确区分采集时间与行情源时间，缺失源时间继续标记missing，不以采集时间替代。
- 新增 `tests/test_ci_receipt_observability.py`，专项Actions工作流已加入该测试；**等待Runner验证，尚未标记通过**。
- 未改单元业务逻辑、启动顺序、共享池行为、生产调度或main；未并行化运行组，PR #31保持Draft。
- 下一步：先读回Actions测试日志；通过后再执行测试模式多单元分组，核验实际JSON回执字段与时间边界。


### E-47工作流换行错误修复回执

- 首次新增测试触发Runner `50978029271` 失败，回读发现YAML中出现字面量 `\\n`，未进入Job执行；已修复为真实换行，并将根因、修复和预防规则登记到 `ERRORS.md` E-47。
- 修复后的工作流文件已回读确认新增测试路径和命令各占独立行；**等待新的Actions回执，尚未判定通过**。


### 单元级回执追踪测试结果（2026-12-22）

- Runner `50978099186` / job `157379358569` Success：编译、27个单元导入、原有测试及首轮回执测试通过。
- 扩展为真实JSON落盘与回读断言后，Runner `50978184056` / job `157379636528` Success；新增测试验证queued/start/finish/elapsed、phase、skip reason、run_id、rule_version、fact_version、collected_at、source_timestamp及notes均进入最终CI JSON回执。
- 本轮新增测试1项通过；全工作流26组测试命令共49个测试用例均通过。E-47工作流换行问题已修复并关闭。
- 当前验证为隔离测试和模拟单元回执序列化；尚未用新版本在真实多单元行情组中生成一份完整实盘时段回执。下一步在test模式验证实际单元组回执字段，不改生产调度。


## 2026-12-22 盘中多时点真实行情观察（临时测试）

- 已获用户明确授权，在默认分支 main 新增轻量触发工作流 `.github/workflows/temporary-intraday-live-observation.yml`，提交：`63c3a23bbb0d93b046c2789c7b9d2e2562ef9299`。
- 工作日北京时间启动点：13:22、13:32、13:36、13:41、13:45、13:48、14:00、14:10、14:22、14:25、14:28、15:00、15:10；cron已换算为UTC。
- 触发器只负责检出隔离分支 `gpt/p0-fact-lineage-20261222` 并运行 `python ci/run_all_market_live_test.py`；不检出main业务代码、不修改单元逻辑、不接触U08私有持仓，继续使用测试隔离。
- 已回读验证main上的工作流文件内容。**目前只确认文件已提交，尚未拿到该工作流的schedule运行回执；GitHub schedule可能延迟或漏触发，首轮实际触发待验证。**
- 每轮重点核对U14真实行情新鲜度、U18盘中模式、事实版本与source_timestamp、单元耗时/状态/跳过原因，以及测试/生产数据隔离。发现问题按单元最小差异修复。


## 2026-12-22 盘中真实行情回执与事实来源字段修正

- 回读真实行情Runner 50977974701 / job 157378957939 与 50977998141 / job 157379029563：两轮均Success。第二轮日志确认交易日2026-12-22、phase=afternoon、U14采集5582只、56页成功、失败页0、重复0、对账差0；26个公开单元均有回执，24 success、2 skipped、0 failed，U08私有持仓排除，missing/unexpected均为空。
- 第二轮U14运行13:07:18–13:07:59；U18运行13:09:01–13:09:11，phase=afternoon、replay=false、12只股票、quote_fail=0、minute_fail=0、alerts=13，已发布12条观察。所有结果写入测试隔离空间；生产SQLite与生产共享池输出为空。
- 真实回执发现测试摘要的real_market_fact.source显示null：脚本错误地从事实顶层读取source，而真实契约将source放在market.quality.source。已在隔离分支修正为读取quality.source，并同时输出quality_status与source_timestamp；不改变行情采集和单元业务逻辑。
- 新增回归测试验证source从quality读取、quality_status保留，并且source_timestamp仍为missing时不得用collected_at冒充。Runner 50979492397 / job 157383879950 Success；日志确认新增测试test_live_market_summary_reads_source_from_quality_and_keeps_missing_source_time通过。
- 仍待解决的事实缺口：上述真实回执中的market_all.source_timestamp仍为missing；但indexes.source_timestamp已有真实时间（13:08:38）。U14 market_page()保留了来源字段ticktime，而U14写入market_all时仍显式传missing。尚需验证ticktime格式、覆盖率及跨股票时间差，再决定是否新增逐行源时间或聚合时间口径；禁止用采集时间填充。
- 补充验证：新浪列表接口的ticktime样例为时分秒（如10:58:59），不包含日期；因此不应仅凭采集日把它拼成来源完整时间戳。U14合成CLI测试现已断言逐行ticktime保留、事实级source_timestamp继续missing；Runner 50979695846 / job 157384547414 Success，U14测试通过。接口字段样例参考：https://github.com/xiuerhuahuazi/sina-hq-crawler/blob/master/docs/api-exploration-report.md。

- 本轮针对脚本变更触发的两轮all-market Runner 50979466615、50979480236当时仍在运行，未提前判定结果。下一轮回读其最终状态和日志；盘中schedule首个时点13:22尚未到达，定时回执仍待验证。
- 当前所有业务修改仍在gpt/p0-fact-lineage-20261222；main仅保留用户授权的轻量闹钟，PR #31保持Draft，不合并，不提前建设中央调度或中央治理。


## 2026-12-22 13:22｜两轮全市场真实行情Runner完成回读

- 腾讯备用源时间解析路径已做独立验证：`tencent_quotes()`在完整字段可生成逐股票日期时间；新增合成测试`test_tencent_quote_adapter_preserves_full_source_timestamp`，Runner `50980572819` / job `157387420284` Success。未改变U14主源，未将腾讯时间填入新浪行情行；E-50仍开放，等待真实备用源/覆盖率证据。

- Runner `50979466515` / job `157383794396` 与 `50979480236` / job `157383839543` 均最终Success；每轮覆盖26个公开单元，24 success、2 skipped、0 failed，missing_units与unexpected_units均为空，U08私有持仓排除。
- 两轮U14均真实采集新浪全市场5582只，56页成功、失败0、重复0、对账差0；指数5条、行业板块49条、概念板块172条。U14来源`sina_rank`，数据日2026-12-22。
- 两轮U18均在afternoon阶段真实运行（replay=false），12只样本，quote_fail=0、minute_fail=0、alerts=12，写入12条观察。运行窗口分别13:18:40–13:18:49、13:19:00–13:19:11。
- 两轮均确认测试隔离：production_state_dbs=[]、production_shared_outputs=[]；U14/U18及其他公开单元写入test模式。
- 两个skipped均有业务时段/职责原因：U16预热单元无watchlist候选，只做准备清单、不产生新推荐（仍发布准备清单）；U17集合竞价单元在afternoon时段按设计跳过，只在9:15–9:30窗口运行。不是异常失败。
- 两轮market_all.source_timestamp仍为missing；indexes有真实来源时间，U14行级ticktime保留但只含时分秒，当前不提升为事实级完整时间戳。
- 13:22计划时点后再次查询schedule事件，暂未看到自然schedule run。触发器仍active，但本次定时触发尚未验证；不得用push Runner替代schedule证据。

- 盘中触发器首个计划点13:22（UTC 05:22）后，在北京时间13:24/13:25回查仍无`schedule`事件；文件位于main且workflow active，暂未定位配置错误。GitHub官方提示schedule在高负载下可能延迟或丢弃，继续观察13:32及后续点，不将push测试Run当作schedule回执。

## 2026-12-22 13:34｜下游源时间字段语义统一（E-51，验证待回执）

- 新增core.sources.quote_source_timestamp()：仅接受完整日期时间或明确date/time组合；time-only ticktime不再伪装成source_timestamp。
- 修正U01/U02/U03/U04/U06/U07/U08/U09/U12/U13/U16/U17/U18/U19/U20/U21，以及U10/U15/U22/U23/U24/U25的源时间字段写入。策略评分、筛选、阈值和推荐逻辑未改。
- 新增规范化测试；U18测试验证完整日期时间被保留、只有ticktime时source_timestamp为missing；U08私有持仓隔离测试也增加时间字段断言。
- 最终代码提交触发的fact-lineage Runner 50982166241与all-market Runner 50982166226截至13:34仍queued，尚未取得最终通过回执。
- GitHub Actions最新分支push触发18个工作流同时queued；多文件逐项提交触发大量工作流扇出，是本轮队列积压的重要诱因。后续将批量更新文档并使用[skip ci]避免无代码文档提交再次触发全量测试；不关闭现有工作流。
- E-50仍开放：新浪主源全市场事实级source_timestamp仍missing；E-51修正的是下游字段语义，不能替代源端时间证据。

- 13:36计划触发点后仍未查到自然schedule事件；最新代码验证Run 50982166241与all-market Run 50982166226仍queued。E-52已记录本轮逐文件push导致18工作流扇出；文档提交现用[skip ci]并验证未新增push runs，后续代码改动合并成最小批次，避免继续堆积队列。

- E-51专项CI现已通过：Runner 50982671014 / job 157394245065 Success；修正U15旧测试后，规范化时间测试、U08私有隔离、U15、U18及其余runtime测试通过。全市场真实隔离Runner 50982166226仍在运行，尚未最终验收26个公开单元。


## 2026-12-22 13:41｜E-51专项修复与全市场真实隔离Runner验收

- 时间戳专项CI Runner 50982671014 / job 157394245065 Success；规范化测试、U08私有隔离、U15外盘、U18盘中及其余runtime测试通过，编译/导入通过。
- 全市场真实隔离Runner 50982166226 / job 157392593500 Success：26个公开单元24 success、2按职责/时段skipped、0 failed；missing_units/unexpected_units均为空。U14采集5582只、56页成功、失败0、重复0、对账差0；U18下午真实模式replay=false，12只、quote_fail=0、minute_fail=0、alerts=12；生产DB/生产共享输出均为空。
- 两个skipped已确认：U16无watchlist候选只生成准备清单；U17下午时段按设计跳过，集合竞价只在9:15–9:30运行。
- 真实源探针：Sina rank样本ticktime仅有13:36:44时分秒，market_count=5582；指数报价有13:36:48/50完整时间。Sina HQ对2只指定股票返回完整source_timestamp=2026-12-22 13:34:56；Tencent分钟源返回158个tick，最后时间13:36。已证实全市场rank缺少源时间是源端限制，不能伪造。
- E-51已修复验证；E-50调整为源端数据能力待办，保持market_all.source_timestamp=missing；E-52工作流扇出队列已消化。
- 临时盘中schedule在13:22/13:32/13:36/13:41后均未查到自然schedule事件；13:41时push触发的18个工作流已全部结束，故不能再单纯归因于队列拥堵，继续检查GitHub schedule配置/平台延迟。配置active不等于定时触发成功。

- 盘中schedule发现明确配置限制：原单workflow包含3–4分钟间隔，不符合GitHub Actions最短5分钟规则。已在main拆成两套临时观察workflow，保留全部13个原定北京时间点，每套内部间隔≥5分钟；两套均checkout隔离分支、test模式。主组commit be6bdba28f10643ac3d68363836b53424dea0294，补充组commit 17bbc6a3ef5c7322d7e3d0c190423958e57434be。13:45/13:48自然触发回执待验证。

- U08单独的真实分钟行情隔离测试Runner 50982166251 / job 157392593849 Success：合成持仓1条、分析1条、minute_fail=0；持仓明细未发布共享池，只发布脱敏观察结论；test DB/输出存在，production DB/输出不存在。
- 双工作流cron拆分已部署main，但13:45补充组、13:48主组计划点后尚未取得自然schedule事件；13:50回查main HEAD 17bbc6a3的schedule runs仍为空。14:00是下一主组观察点，修复仍待自然回执验证。


## 九、2026-12-22 14:05｜U09分钟窗口观察小步试验（隔离分支）

- 建设底座仍为 `liyinghui0002/xiaoyi-astock`，仅修改隔离分支 `gpt/p0-fact-lineage-20261222`；PR #31保持Draft/open/未合并，main业务代码未改。
- 先回读E-27与E-40相关经验：watch来源是可选补充；recommend/candidate归属优先级不变；共享池只发布精简结论；完整证据保存在单元私有事件库。此次没有重复实现watch入口。
- U09新增1/3/6个分钟tick间隔的回看证据：用最新tick与向前第N个tick价格比较，保存基准/末端时间、价格、变化率及解释标签。明确标记为回顾性分钟tick变化，不是未来收益、不是预测，也不生成交易信号。
- 数据不足标记`insufficient_ticks`；价格/时间格式无效标记`invalid_tick_data`；源序列倒序标记`invalid_tick_order`；不排序、不补值、不伪造日期。
- 不改U09候选筛选、排序、评分公式、recommend/candidate阈值；不改U08私有持仓单元；不向共享池发布分钟完整证据。
- 专项CI Run `50986020167` / job `157405129431` Success：编译、27单元导入、事实追踪4项、回执可观测性2项、U09入口8项（含新增分钟窗口边界）、U09完整CLI运行1项及其余已配置runtime测试均通过。CLI测试从U09私有events表回读minute_window_observations；同时断言共享池公开摘要不含evidence。
- 首轮CI Run `50985866397` / job `157404633712`失败原因已定位：测试错误地从共享池公开摘要读取evidence，混淆私有事件证据与公开摘要；按E-40原则改为回读U09私有事件库。没有扩大共享池公开字段。
- 全公开单元真实行情隔离Runner `50986012568` / job `157405110949`截至本次文档更新仍在运行；真实市场运行结果未确认，不写成通过。
- 当前阶段仅完成“历史分钟序列观察值”试验；未来跨运行的1/3/6根K线前瞻结果回标尚未实现，需另行设计append-only样本键、观测窗口成熟条件与重试逻辑。


## 2026-12-22 14:15｜全市场真实行情隔离Runner最终回执与盘中schedule复查

- 全市场真实行情隔离Runner `50986012568` / job `157405110949` 已完成，job conclusion=success；本次实际checkout代码SHA `2f484804d3aee39b97e1b2452f5dafda3ec1555b`，没有使用历史Runner结果代替本轮证据。
- U14真实行情采集成功：market_all 5,582只，56页成功、0页失败、0重复、unique_symbols=5,582、market_count_reported=5,582、reconciliation_gap=0；source=sina_rank，data_date=2026-12-22，collected_at=14:01:48，源端无完整source_timestamp，仍如实标记missing。
- 全部26个公开单元均有回执：24 success、2 skipped、0 failed；missing/unexpected均未见，U08私有持仓单元不纳入公共Runner。U09 Candidate-T本轮success，U18 Intraday Scan本轮success。U16因无watchlist候选跳过、U17因当前afternoon时段不执行集合竞价职责而跳过，属于职责/时段结果，不是功能失败。
- U14在分组运行阶段再次被调用并成功；全组回执覆盖了共享事实的再次采集与消费。生产状态数据库列表为空、生产共享输出列表为空，test shared pool存在；本轮为真实行情+test隔离运行，不等于生产模式长期验收。
- 盘中自然schedule复查：main HEAD仍为`17bbc6a3ef5c7322d7e3d0c190423958e57434be`；两套临时观察workflow均为active，主组workflow ID `463424770`、补充组ID `463449745`，cron配置保留13个北京时间计划点并且各自间隔≥5分钟。但仓库Actions列表当前仅见5条历史workflow_dispatch运行，`event=schedule`查询为0，未发现两套临时workflow的自然schedule运行。配置active不代表触发成功；当前不能把问题归因于业务单元、U09优化或队列，根因仍待查。
- PR #31继续Draft/open/未合并；本轮只在隔离分支同步记录，不改main业务代码、不改既定启动时间。后续重点：查清GitHub schedule未产生事件的原因/平台行为，并在下一个可观察交易日按计划点核对实际触发、排队、启动和单元耗时；同时继续检查U09/U18与上游事实/共享池的联合链路，不把单元成功误读为生产链路已长期稳定。


### 联合链路回执补充（2026-12-22 14:00隔离Runner）

- U09本轮读取全市场market_all事实（fact_id `market_all:2026-12-22:618c92e3bbf91ba6`），订阅U01/U02/U03/U04/U06/U07六个策略单元；输入33个候选、实际评估10个，minute_fail=0，写入watch 10条与recommend 10条。该回执证明本轮U09与上游事实及六策略候选池发生了实际数据连接；不等于未来收益回标已实现。
- U18本轮读取market_all事实，afternoon、replay=false，覆盖12只，quote_fail=0、minute_fail=0，写入watch 12条、alerts=13；其本轮耗时约11秒。该结果属于隔离测试模式的真实行情观察，不等于生产盘中每个既定启动点都已自然触发。
- U16回执明确watchlist=0，strategy_units列出七个上游策略单元并生成准备清单；因此是上游候选尚未形成时的无样本/跳过状态，不应据此判定预热单元功能不合格。U17回执明确phase=afternoon，集合竞价职责仅在9:15–9:30运行，故当前时段skipped是时段约束，不是故障。
- 以上按整体链路区分“有输入并完成处理”“无上游候选”“不在职责时段”三种情况，不能将所有skipped合并为单元失败。


### E-55范围复核补充（2026-12-22）

- 进一步检查原有主调度workflow `.github/workflows/scheduled-run.yml`：文件在main，workflow ID `462675744`，API状态同样为active，且原本就配置多组schedule cron（包括每小时第7分钟watchdog）；但当前仓库Actions运行列表中的5条记录全部是`workflow_dispatch`，仓库级`event=schedule`查询仍为0。
- 本轮全市场Runner `50986012568` 的事件类型是`push`，不是schedule；它的Success只能证明push触发的隔离Runner执行成功，不能证明定时调度层工作正常。
- 由于旧主调度与两套新观察workflow均active、都位于默认分支main，而schedule事件在仓库级查询为0，问题范围更像是仓库/平台的schedule事件生成或注册层，而不是某个新workflow的单独cron配置；这只是基于当前证据的定位方向，仍不能宣称根因已确认。
- 官方文档确认schedule只在默认分支workflow文件存在时触发、默认运行于默认分支，且高负载时可能延迟或丢弃；这能解释延迟风险，但不能单独解释目前整个仓库0条schedule事件。后续保持cron不变，避免反复编辑重置观察窗口；下一个交易日继续查自然事件。若持续无事件，整理workflow ID、默认分支SHA、cron和0事件证据，交由有权限者向GitHub Support核查。


### 调度关联Actor排查（2026-12-22）

- Git历史显示原主调度文件`.github/workflows/scheduled-run.yml`最近一次涉及cron的提交为`482b2ad9795f05cea29d52066354d5dd41d62f22`；commit author/committer身份字符串为`xiaoyi-work <xiaoyi-work@users.noreply.github.com>`，不是当前用户账号。GitHub官方排障文档说明：即使workflow仍enabled且手动dispatch可运行，如果关联actor账号被suspend、deleted或deprovisioned，schedule也可能停止；有写权限的用户提交cron变更可重新激活。当前未能核实`xiaoyi-work`账号状态，因此这是一个需核查的风险点，不是已确认根因。
- 两套临时观察workflow的cron提交`be6bdba28f10643ac3d68363836b53424dea0294`与`17bbc6a3ef5c7322d7e3d0c190423958e57434be`的author/committer均为`liyinghui0002`；该账号近期成功提交main变更。它们仍无schedule事件，因此旧workflow关联actor风险不能单独解释整个仓库的零schedule事件。
- 未擅自改动原主调度workflow的cron或生产启动时刻。若后续证据确认旧workflow关联actor失效，需要用户明确授权后，才以保持所有原定时刻不变的方式调整cron提交actor/重新激活；在此之前继续观察新workflow自然触发并保留当前配置。


## 2026-12-22 14:20｜U09分钟窗口证据端到端联合验收补强

- 发现原全市场Runner只核对U09状态和minute_fail，没有读取U09私有events验证新增1/3/6分钟窗口证据是否真实落库；原CLI测试mock整个`_intraday`，未经过分钟源适配器与窗口计算。这是验收链路缺口，不是据此判定U09功能失败。
- `ci/run_all_market_live_test.py`新增只读SQLite回查：当U09本轮success且有watch输出时，按run_id读取U09私有events，统计1/3/6窗口状态，检查记录数与watch数量一致、每条证据都有三个窗口状态；若U09无候选/跳过，则标记not_exercised，不作为失败。
- `tests/test_candidate_t_runtime.py`改为mock `sources.tencent_minute`的tick输入，真实经过`_intraday`与`_tick_window_observations`，并验证1/3窗口observed、6窗口insufficient_ticks、证据写入私有events及共享池仍只发布精简摘要。
- 提交 `a31098f7e4c56ad993f13ca4fcf4306c58368886`；专项CI push Run `50988315931` / job `157412564983` Success，PR Run `50988325709` / job `157412600094` Success，编译、导入和工作流内全部runtime测试通过。
- 新全市场真实行情隔离Runner `50988315973` / job `157412564835`正在执行，尚未取得最终回执；本条只记录代码和专项CI已验证，不提前宣称真实行情下窗口证据端到端已通过。


## 2026-12-22 14:22｜E-56腾讯分钟tick时间格式修复（CI与真实复验待回执）

- 新全市场Runner `50988315973` / job `157412564835`结构性验收成功，但回读U09私有events发现10条watch记录的1/3/6窗口全部为`invalid_tick_data`；故只确认字段/证据落库，未确认有效窗口计算。
- 根因已通过现有腾讯分钟源探针确认：Runner `50982166320` / job `157392595272`读取158个tick，首个时间`0930`、末个时间`1336`；源适配器保留HHMM格式，U09此前只接受HH:MM或HH:MM:SS。
- 隔离分支提交 `be798469c267115915d4154a07f6c8d2e9131491`：补充解析HHMM/HHMMSS；测试使用HHMM样本经过`_intraday`、窗口计算、私有事件落库与回读；Runner新增data_quality_ok/data_quality_failures，并将source_unavailable与minute_fail分开，避免误判依赖缺失。
- 当前新专项CI Run `50989248167`、新全市场Runner Run `50989248046`正在执行；另一个旧逻辑全市场Runner `50989108464`也在执行。最终以包含修复的`be798469` Runner回执为准，不能用旧逻辑Runner替代。


## 2026-12-22 14:28｜E-56修复后真实全市场联合复验通过

- 精确运行：全市场真实行情隔离Runner 50989248046 / job 157415601844，head SHA be798469c267115915d4154a07f6c8d2e9131491，run/job均completed/success。
- 全市场行情：market_all 5,582行，Sina分页56/56成功，0失败，5,582唯一symbol，0重复，reported count 5,582，对账差0；data_date 2026-12-22，采集时间14:22:35。
- 26个公开单元：24 success、2职责/输入条件skipped、0 failed。U16因watchlist=0合理跳过；U17当前phase=afternoon，集合竞价只在09:15–09:30运行，合理跳过。U08私有持仓单元未进入公共Runner。
- U09：38个候选输入、10个实际评估、10条watch、1条candidate、8条recommend；minute_fail=0。Runner按run_id只读回查私有events，10条watch的1/3/6窗口各10条全部observed；data_quality_ok=true、data_quality_failures=0、source_unavailable=0、missing_window_evidence=0、invalid_window_status=0。
- U18：12条watch/12条alerts，quote_fail=0、minute_fail=0，replay=false。
- 隔离：生产state DB列表为空、生产shared outputs列表为空，test shared pool存在；未把测试输出写入生产库。
- 结论：E-56的HHMM解析兼容修复已通过专项CI和修复后真实行情端到端验证。该结论只覆盖本次隔离Runner与采集时段；盘中定时schedule自然触发仍需单独观察，不能由push Runner Success替代。


## 2026-12-22 14:31｜U11依赖自检声明审查（E-57，待修复）

- 全市场Runner `50989248046`中U11成功消费板块数据并完成221个板块覆盖；代码回读发现`uses_facts`只声明`market_all`，但`analyze()`实际读取`boards_concept`和`boards_industry`。动态`consumed_facts`虽记录三类事实，UnitBase selfcheck只按uses_facts检查，因此声明不完整。
- 这是依赖可观测性缺口，不是本轮U11运行失败，也不否定U11板块代理能力。拟最小补齐uses_facts并增加板块事实缺失负向测试；不改评分/排序/阈值/输出。已先登记E-57，代码修改尚未执行。


## 2026-12-22 14:47｜配套小单元联合链路增量

### A. 题材情报 → 妖股雷达 → 公告 → 用户简报

- U11补齐板块事实自检声明：uses_facts覆盖market_all、boards_concept、boards_industry；专项CI Run 50991382920 Success，正/负向CLI测试验证三类依赖均被检查，缺少板块事实时仅U11自检失败，不影响其他单元。
- U11发布热点板块的board_code/kind/lead_symbol/lead_name/chg_pct/lead_chg_pct；U06按领涨股票代码匹配U11热点，写入theme_context与pool:u11_theme_sentiment证据来源。匹配仅作证据补充，不修改U06评分公式、阈值、分类或推荐。
- 盘中组顺序调整为U14→U11→（U01/U02）→U06→U09/U13→U18/U19，确保同一轮先生成板块事实与U11输出，再供U06消费；U06仍兼容U11未运行、无热点或无匹配股票的独立运行。
- 全市场真实隔离Runner 50992769055 / job 157426992140 Success，head 959b323139f9cdcc9adc33bbb7c922df03c88b79：market_all 5,582行；26个公开单元24 success、2职责/条件skipped、0 failed；U11覆盖221个板块（172概念、49行业）；U06 u11_output_available=true，但本轮U11 hot_themes=0、matched=0，故真实行情下的正向匹配本轮not_exercised，不能判定链路失败。U10公告单元12个标的fetch_ok=12/fail=0、96条公告；U27简报覆盖14个公开单元。生产state DB与生产shared outputs均为空，test共享池存在。
- 合成CLI集成测试覆盖U11热点领涨股与U06候选匹配，并断言匹配前后U06原评分完全一致；无U11输出时U06仍成功运行。专项CI Run 50992672814 Success。

### B. 资金行为 → 二次复核 → 每日复盘 → 用户简报

- U19新增可选读取U13 active公开摘要，按股票代码匹配后将成交额/相对分时均价代理证据写入fund_flow_context，并记录pool:u13_fund_flow来源；不改变U19复核评分、确认/存疑阈值或原策略结论。
- U19仅接受与当前market_all.data_date相同日期的U13输出；U13缺失、跨日过期或没有匹配标的时继续独立复核，状态分别记录，不阻断U19。U06对U11输出也增加同日校验，避免跨日旧题材证据混入当天妖股证据。
- U13在既有盘中组顺序中先于U19；U19的公开复核结果继续供U23每日复盘汇总，U27简报包含U23结果。
- 合成CLI测试覆盖U13匹配与无U13输出两条路径，并核验资金代理字段及来源；fact-lineage Run 50993636481 Success。独立真实U19 Runner 50993434910 / job 157429143892 Success：2个真实候选、2确认、minute_fail=0；本Runner未提供U13输出，回执明确fund_flow_output_available=false、fund_flow_matches=0，证明U19不依赖该可选输入也能完成复核。全市场真实Runner 50993434926仍在运行，待核验同轮U13→U19是否出现真实代码匹配。

### C. 边界

- 两条链路均为共享池只读、证据旁挂；任何单元不覆盖上游结果，不因缺少可选配套输入而拒绝运行。
- 本轮全部修改仅在隔离分支gpt/p0-fact-lineage-20261222；PR #31保持Draft/Open/未合并；main未改动。
- main仓库级event=schedule查询仍为0；push Runner Success不能替代盘中自然schedule触发验收。


## 2026-12-22 14:50｜两条配套链路全市场真实联合复验通过

- 精确Runner：50993434926 / job 157429143969，head SHA 6d60227d0ab9e2ac64108048c4122b1baec7dd03，run/job均completed/success。
- U14真实market_all：5,582行，source=sina_rank，quality_status=ok，采集时间14:46:57。
- 26个公开单元：24 success、2职责/条件skipped、0 failed；missing/unexpected均为空；U08私有持仓单元未运行；生产state DB与生产shared outputs均为空，test shared pool存在。
- 题材链路：U11 success，板块221（172概念/49行业）；U06 success、预筛36只，读取到同日U11输出（u11_output_available=true），但hot_themes=0、theme_context_matched=0。本轮真实正向匹配not_exercised；合成CLI正向匹配测试已覆盖，不判定功能失败。
- 公告/展示链路：U10 success，12个标的fetch_ok=12、fetch_fail=0、96条公告；U27 success，简报覆盖14个公开单元。
- 资金/复核/复盘链路：U13 success，top_n=25，minute_ok=10、minute_fail=0；U19 success，targets=10、confirmed=8、doubted=2、minute_fail=0，读取到同日新鲜U13输出（fund_flow_output_available=true、fund_flow_output_fresh=true），但本轮10个复核对象与U13 active名单没有代码重合（fund_flow_matches=0）。因此真实资金旁证匹配本轮not_exercised，不判定功能失败；合成CLI测试已覆盖匹配路径。U23 success，confirmed_by_u19=8；U27已将每日复核纳入简报。
- 结论：U11→U06→U10→U27与U13→U19→U23→U27两条共享池联合链路的真实全市场执行、依赖新鲜度与下游消费均通过；本轮没有正向匹配输入的两条边明确记为not_exercised。此结果仅覆盖本次隔离Runner与采集时段，不替代生产盘中自然schedule验收。


## 2026-12-22 14:58｜每日/每周/每月复盘结果的联合接入

- U25月度复盘现在按月读取共享池公开历史：U24周评的评估/待验证/日线失败和最新排名；U19公开的确认/存疑条目数；U26案例学习的新增案例与成功/失败/待验证统计。只读共享池，不读取其他单元私有数据库；不计算U19确认率，因为公开输出没有完整分母；不自动改写任何策略权重。
- U25将这些配套数据写入linked_reviews、coverage与source_ids，且按目标月份过滤，避免把其他月份的结果混入。
- U27展示出口新增U26案例学习、U24每周评估、U25每月复盘三个独立区块；只有共享池中确实存在对应输出才显示，缺失时不阻断简报。私有U08持仓数据仍不进入简报。
- 专项fact-lineage push Run 50994711575 / PR Run 50994718728均Success，覆盖编译、导入和U25月度复盘运行测试；U27真实展示Runner 50994711445 Success，生成简报覆盖7个当时可用的真实公开输出，U08私有数据排除。U27合成CLI测试额外覆盖U26/U24/U25同时存在时的9区块展示与私有哨兵排除。
- 全市场真实隔离Runner 50994711482仍在执行；待其回执确认U25当轮读取U24/U19/U26的实际数据量及U27的当轮简报覆盖，不提前宣称全链路真实复验完成。


## 2026-12-22 15:31｜U06配套证据链扩展（CI待回执）

- 隔离分支提交 `969c92414470f7965fadf8ef98d6152c5d1e7c49`：U06新增可选同日读取U10公告摘要、U11 top/hot题材、U12风险档案；只写入evidence/source_ids，不改评分/排序/阈值/业务分箱。
- U10共享输出增加每股最多5条公告标题/链接/分类；U12使用已有high_risk摘要；U11 top板块独立于hot阈值发布，避免未达hot门槛的有效题材线索消失。
- 新增U06集成测试覆盖U10+U12正向命中、无可选输出仍独立运行、分数不变；另覆盖U11 top-only题材。
- Push CI Run 51001269281（fact-lineage）与51001269289（all-market-live-test）已排队，尚未完成；后续按run/job回读，不以queued或代码写入代替验证。


## 2026-12-22 15:36｜U06配套链路CI回执与主调度延迟证据

- fact-lineage Run `51001666824` / job `157456000055` Success；日志明确`test_demon_theme_integration.py` 3项测试全部通过，覆盖U10公告+U12风险匹配、U11 hot匹配、U11 top-only匹配，以及评分不变和缺少可选输出时独立运行。
- 新增测试已纳入`.github/workflows/fact-lineage-tests.yml`的PR paths与执行命令；之前的Run 51001269281虽Success，但未执行该新增测试，不作为它的验证依据。
- 全市场隔离Runner `51001269289`仍in_progress，尚未验证U06在真实市场样本下是否出现U10/U11/U12代码匹配。
- 新发现主调度自然事件：Run `51001463829` / job `157455335751`，event=schedule，workflow `xiaoyi-scheduled-run`，main SHA `17bbc6a3`，run/job Success；事件cron=`20 1 * * 1-5`（北京时间09:20），但GitHub实际创建/启动时间为北京时间15:34，晚约6小时14分。执行时phase=afterhours，U17按职责skipped，U14采集5,582只、56页成功、对账差0。说明自然事件并非完全没有，但严重延迟导致原定竞价任务错过时段；不能称为盘中验证成功。


## 2026-12-22 15:40｜U12周度风险证据接入U06盘中观察

- 依赖审查发现U12固定周五15:40运行，U06只接受同日输出，导致该配套边在既有时序下无法被后续交易日消费。没有改动U12启动时间。
- U12现额外发布persistent_risk，只保留ST/市值/估值等持续性风险flags，排除当日跌停动态标记；U06接受7个自然日内的持久风险快照，并在证据中标注matched_prior_snapshot、snapshot_date、age_days。过期/未来/无匹配仍降级，不阻断U06。
- 不改变U06评分、排序、阈值、分箱，也不把U12风险作为否决条件。
- 提交 `18a673fbe806ee4db3fab902993fc38dfb7fd910`；fact-lineage Run `51002373181` / job `157458323573` Success，U06配套集成测试4/4通过（含周五快照到周一4日龄读取）。
- 全市场真实隔离Runner `51002373151`和U27展示Runner `51002373106`截至本次回读仍in_progress，尚未取得最终回执。


## 2026-12-22 15:43｜U06接入U13资金代理旁证

- U06新增可选读取同日U13 active摘要，按股票代码关联成交额（amount_yi）与价格相对分时均价偏离（price_vs_vwap_pct），写入fund_flow_context与source_ids；U13是代理口径，不能解释为主力净流入。
- 既有盘中组U13排在U06之后，故当前轮U06不一定有U13输出；下一次同日刷新可消费前一轮U13结果。无输出/跨日/无匹配均降级，不阻断U06，不改评分/排序/阈值。
- 专项CI Run `51002895667` / job `157460026258` Success；U06配套测试5/5通过，U12风险运行测试也验证persistent_risk排除当日跌停动态标记。
- 全市场真实隔离Runner `51002895602`仍在执行，待确认本次真实U06是否消费到U13匹配。


## 2026-12-22 16:08｜U06同轮资金旁证时序修复（隔离分支）

- 回读全市场真实行情隔离Runner `51002895602` / job `157460026115`：completed/success；5,582只市场快照、56页成功、0失败、0重复、对账差0；26个公开单元24 success、2职责/时段skipped、0 failed；U09的1/3/6分钟窗口各10条observed，数据质量失败0。
- 该Runner中U06（15:44:58–15:44:59）先于U13（15:45:09–15:45:18）运行。U06实际匹配U11普通排名题材6只，hot匹配0；U13随后发布25条资金观察（分钟请求10成功、0失败）。因此U06当轮的U13输出不可用是明确的运行顺序问题，不是资金代理字段或U06独立分析失败。U19同轮有2只资金代理匹配，说明U13输出本身已能被后续单元读取。
- 最小修复：仅调整 `ci/run_group.py` 的intraday清单顺序，将U13移到U06之前；不改变单元独立入口、周期、评分、阈值、业务结论或共享池权限。
- 回归保护：在 `tests/test_demon_theme_integration.py` 增加同轮顺序契约测试，要求U13与U06各出现一次且U13先运行；原有测试继续覆盖U06在U13输出缺失时仍可独立运行，以及有资金代理输入时只增加旁证、不改变分数。
- 提交：`b2c80c4f9d7a08ed28a0e542b9b6c9fc80f969b5`（运行顺序修复）；`4625b41d9d48bfc4d4a84e25d4bae9952f422450`（回归测试）。
- 验证：fact-lineage push Run `51007046571` / job `157473736861` completed/success；编译、导入和工作流内runtime测试成功；`test_demon_theme_integration.py` 6/6通过，其中新增顺序契约测试通过。
- 尚待：修复后的下一轮真实行情Runner回执，确认U06实际读取到同轮U13输出并记录匹配数量。当前仅专项CI验证了顺序，不把旧Runner结果冒充修复后的真实联验。
- 当前改动仅在 `gpt/p0-fact-lineage-20261222`；PR #31保持Draft/open/未合并；main业务代码未改；U08持仓私有数据仍排除在公共Runner之外。


## 2026-12-22 16:12｜U10公告时间语义与采集留痕增强（隔离分支）

- 根因/边界：新浪公告列表适配器当前只返回公告标题、URL、公告ID，未取得源端披露时间。不能把抓取时间或market_all日期伪装成公告披露时间。
- 最小增强：U10新增`retrieved_at`，由统一上海时钟记录本系统采集时间；证据、coverage和共享池publish输出均保留该字段；`source_timestamp`继续明确为`missing`，不猜测披露日期。
- 测试：扩展`tests/test_announcement_runtime.py`，验证coverage和共享池发布中采集时间存在，公告标题和分类正常。
- 提交：单元`70e44a9a2a81825da66b6c5f78b81cdb05478297`；测试`d59dd924e208aa24c1510b13945b9eee88b604d8`。
- CI：fact-lineage Run `51007561983` / job `157475455920` 的编译、导入和运行测试步骤已Success；日志确认U10 CLI完整生命周期测试通过（1/1）。全市场隔离Runner `51007561986` / job `157475455947` 仍运行中，待回读最终结果。
- 不改公告分类、候选关注优先级和风险判断；不把采集时间用于事件排序冒充披露时间；不触碰main，不合并PR #31，不增加中央调度/全局门禁。


## 2026-12-22｜U10公告列表披露日期字段补齐（隔离分支，CI待回执）

- 来源复核：新浪公告列表页在每条公告链接旁显示日期；公告详情页也显示公告日期字段。此前适配器只提取链接标题/URL/ID，丢弃了列表行日期。
- 最小增强：core/sources.py仅从公告链接所在的同一HTML表格行提取publish_date；不跨行借用日期，不将日期字段冒充完整source_timestamp。U10共享池输出同步保留每条公告的publish_date。
- 测试：新增同一行日期提取与日期缺失降级测试；原U10 CLI测试继续验证无日期时保留missing。首轮CI Run 51008156785暴露正向日期测试未提取；已将行结束标记定位改为从链接起点搜索并增加辅助函数断言，最终CI待回执。
- 真实来源证据：新浪公告列表页与公告详情页均可见公告日期；当前尚未取得GitHub全市场Runner最终回执，真实行情覆盖待确认。
- 本次变更仅限隔离分支；不改公告分类/策略评分/候选逻辑，不触碰main或PR合并。


## 2026-12-22 16:13｜U13→U06修复后真实全市场联合复验通过

- Runner：51007561986 / job 157475455947，head SHA 70e44a9a2a81825da66b6c5f78b81cdb05478297，run/job completed/success。
- 行情：market_all恢复5,582只，新浪分页56/56成功、0失败、0重复、对账差0；source=sina_rank。
- 单元：26个公开单元全部出现，24 success、2按职责/时段skipped、0 failed；U08私有持仓排除；production_state_dbs=[]、production_shared_outputs=[]，本轮写入test隔离目录。
- U13：success，发布25条资金观察，分钟请求10成功、0失败。
- U06：success，读取到同轮U13输出（u13_output_available=true），真实匹配1只；另读取U11普通题材上下文6只。证明将U13前置于U06后，真实同轮消费链路已出现正向匹配。
- U10：success，12个标的fetch_ok=12、fetch_fail=0，获取96条公告；retrieved_at留痕。该Runner使用U10日期解析前一提交70e44a9，尚未包含本轮最新publish_date解析代码，不能据此宣称日期解析已真实验证。
- U09：1/3/6分钟窗口各10条observed，数据质量失败0。
- 边界：这是真实行情事实驱动的隔离test Runner，不是生产state/shared_pool写入或自然schedule准时性验收。自动schedule仍单独跟踪。


## 2026-12-22 16:20后：大蓝图 × GPT旧单元对照复核与U09宽入口补强

- 对照依据：`docs/blueprint.md` 第7.2节、`docs/GPT_LEGACY_UNIT_COMPARISON_20261222.md` 第2/3/5/6节，以及隔离分支当前U01–U09代码、共享池契约和全市场Runner。
- 发现：U09虽读取六个策略单元的watch/candidate/recommend，但在进入分钟评估前会直接丢弃未达到涨幅/成交额/振幅阈值的早期观察样本；同时未校验订阅输出data_date，可能把旧交易日策略输出与当前market_all混合。U09公开输出此前也未发布watch摘要。
- 本轮修复：订阅输出必须与当前market_all的data_date一致；缺失/过期来源分别计数。保留多策略来源引用；未达到日内T条件的早期watch样本进入U09私有watch历史并发布精简watch摘要，标注not_eligible_yet及具体原因，不调用分钟源、不打分、不升级candidate/recommend。达到条件的样本继续原评分和1/3/6分钟观察逻辑。
- 全市场Runner同步区分研究观察样本与已具备分钟评估条件的T样本，只对后者检查分钟窗口证据；二者数量分别对账。
- 回归测试扩展：覆盖低涨幅早期样本留存、过期策略输出排除、同日样本分钟观察、共享池精简摘要和test/production隔离。
- 不改U09既有评分公式、阈值、排序、推荐规则；不改U08持仓路径；不增加中央调度/全局门禁。
- 状态：代码和测试已写入隔离分支，等待专项CI及全市场隔离Runner回执；真实盘中验证不是开发前置条件。


### U09宽入口首轮CI问题回溯（2026-12-22）
- Run 51009952618：编译/导入通过，测试暴露旧单测mock输出未包含共享池契约必有的data_date；已将fixtures补齐日期，明确测试数据与生产输出契约一致。
- Run 51010068260：U09上游输入8项测试全部通过；CLI生命周期测试在追加模拟minute-source-unavailable事件时触发events唯一键冲突，因为新宽入口已为该symbol写入watch事件。现将模拟源缺失标的改为独立symbol，避免测试夹具与被测业务事件冲突。
- 上述两次失败均发生在测试契约/夹具层，不是策略评分、行情源或生产数据库故障；修复后等待新PR CI回执。


## 2026-12-22｜U07遗漏归因与U27早期观察展示配套补强

- 对照旧GPT遗漏审计能力和小艺实际代码，发现U07此前只检查其他单元recommend/candidate，遗漏其他五套策略已经写入watch的样本，可能产生假遗漏；同时把U09、U18等下游观察输出也混入“其他单元已发现”的判断范围。
- U07现在只对照五套独立选股策略U01/U02/U03/U04/U06，并纳入recommend/candidate/watch三类公开箱；保留具体策略与箱体引用。U09等下游单元不会掩盖策略遗漏。
- U27新增Candidate-T专门展示区，区分已进入日内T评估与尚未达到T条件的早期研究观察，显示保留原因；不把早期观察标成交易信号。
- 新增U07归因测试两项；U27展示测试增加早期观察样本。规则版本分别升级到v2.1.0。
- 与U09宽入口形成链路：五策略watch→U07准确识别策略覆盖→U09早期研究留存→U27用户可见。各单元仍独立运行，不互相否决。
- 状态：代码已写入隔离分支，等待专项CI；U09宽入口全市场隔离Runner `51010328198`仍在运行，以其真实回执确认U09数据日期过滤与早期样本留存。


### U07点时对照补充（2026-12-22）
- U07不仅限定五策略输出，还按当前market_all.data_date过滤上游公开结论；昨天的watch不会把今天的候选误判为已被策略发现。缺失/过期策略输出分别写入coverage，不阻断其他当日新鲜来源。
- 新增过期watch回归测试；与策略watch纳入、下游U09/U18排除测试共同覆盖U07遗漏判定边界。


## 2026-12-22 16:30｜U09宽入口、U07遗漏归因、U27展示专项验证

- U09规则版本v2.1.0：同日上游输出校验、过期输出隔离、早期watch样本保留为not_eligible_yet、同股多策略source_refs、公开精简watch摘要；原T评分/阈值/推荐规则不变。
- U07规则版本v2.1.0：遗漏审计只比较五套策略U01/U02/U03/U04/U06的recommend/candidate/watch；只消费与market_all同data_date的输出；coverage记录fresh/stale/missing；U09/U18下游输出不掩盖策略遗漏。
- U27规则版本v2.1.0：简报专门展示U09 T评估结果与早期研究观察数量/原因。
- 专项CI：Run 51010941948、51010949824均completed/success，覆盖编译、导入、U07归因测试、U09入口/生命周期测试、U27简报测试。
- U27展示隔离Runner：51010630362 completed/success。
- U09宽入口全市场隔离Runner：51010328198仍in_progress（包含U09宽入口，但不含后续U07/U27增量）；包含U07/U27改动的最新全市场Runner 51010895285仍in_progress。两者未取得最终机器摘要前，不宣称真实全市场端到端验收通过。
- U07/U09/U27代码与测试基准提交1a6f2eb326b46736b55141063c0dec42aced24bc；随后文档同步提交945e82fed9ee6c785c5361b39eb7bfd88caab52a。PR #31 Draft/Open/未合并；main HEAD仍17bbc6a3ef5c7322d7e3d0c190423958e57434be。


## 2026-12-22｜U09跨组依赖时序修复（隔离分支）

- 全市场真实行情隔离Runner `51010895285` / job `157486635046`已完成：run/job completed/success，26个公开单元均有回执、failed_units为空；生产state DB与生产shared outputs均为空。
- 关键发现：U09在16:31:34先于daily组运行，source_coverage fresh仅U01/U02/U06，missing为U03/U04/U07；随后U03（16:32:12–16:33:55）、U04（16:33:55–16:34:03）、U07（16:34:03–16:34:15）均成功产出，本轮未见U09后置刷新。因此这是跨组时序/消费缺口，不是U09自身运行失败。U09自身1/3/6窗口各10条observed、minute_fail=0、source_unavailable=0、missing_window_evidence=0。
- 最小修复：保留U09原intraday位置，在daily组U07之后、U10之前增加U09一次刷新，使六个订阅单元的当日公开输出均已具备后再消费。各单元仍独立；上游缺失时U09仍可独立运行。没有改cron时间、评分、阈值、推荐规则或共享池契约。
- 新增回归测试：验证U09仍在intraday组，且daily组顺序为U07→U09→U10，防止未来再次把消费者放在生产者之前。
- 事实版本边界：本轮日志已记录market_all的fact_id/fact_version，但source_timestamp仍为missing；同data_date不等于同快照。共享池全量输出的事实引用契约尚未完成盘点，本轮不贸然改公共pool契约。
- 当前状态：代码/测试/文档已写入隔离分支，待专项CI和修复后真实全市场Runner回执；不得提前宣称修复验收完成。PR #31保持Draft/open/未合并，main不变。


### U09全量验收顺序补充

- 全量隔离验收组（`--group all`）现在将U09安排在daily组U03/U04/U07之后执行一次；U09仍保留在intraday组，供真实盘中早期观察。这样全量验收验证最终六源消费，不因去重保序而只执行早期一次。
- 修复后全市场Runner将核对U09 `source_coverage`六源状态与最终回执；修复前Runner不作为本次后置刷新通过证据。


## 2026-12-22｜阶段推进：共享输出证据链（代码已提交，验证待回执）

- 27个单元的基础框架与主要独立入口已具备；下一阶段不再盲目增加策略模块，而是增强共享层的可追溯性与跨单元协作验收。
- 首轮盘点发现：`facts`已有fact_id/fact_version和消费追踪；`pool.outputs`旧契约只记录unit_id/published_at/data_date/run_id/rule_version/payload，缺少发布者本轮消费事实与上游输出引用。
- 已在隔离分支增加共享输出lineage：`pool.read_output/read_all_outputs/read_output_history`记录消费者实际读取的公开输出；`UnitBase.run`把消费事实和输出引用一起写入本单元回执与本次公开输出；CI分组回执增加consumed_outputs及计数。
- 新增`tests/test_pool_lineage.py`覆盖lineage写入、读取去重、历史/全量读取登记、旧输出兼容和旧publish调用兼容；workflow已纳入该测试。
- 不修改任何单元策略算法、评分/阈值/排序、启动时间；不访问其他单元私有数据库；不将U08持仓放入公共池；不改main、不合并PR #31。
- 状态：代码和测试已进入隔离分支；专项CI与真实行情全市场Runner待新提交触发并回读。旧Runner `51013371658`的head早于本轮谱系改动，不可作为本轮验证证据。


### 2026-12-22｜共享输出谱系专项验证回执

- 最新代码/测试提交：`99608b18517da78022240015ac7ec48431455e93`；fact-lineage CI Run `51014997086`、`51014989049`均completed/success。编译、导入和全部工作流内runtime测试成功；`test_pool_lineage.py` 3/3通过，`test_display_runtime.py` 2/2通过，U06→U13真实合成消费测试新增断言通过。
- 首轮CI Run `51014455932`/`51014465928`曾失败，根因是测试错误地断言U27不应读取U08公开输出引用；测试夹具将哨兵内容写入共享公开池，U27读取公开输出列表，但谱系只保存U08输出的元数据引用、不复制payload。已修正为检查lineage引用不包含哨兵/私有payload，后续CI通过。不是发现U08真实持仓泄露。
- 全市场真实行情隔离Runner `51014732756`，head `c0fde5732d3fb587f15b0e5e842401b7b7ad0a3a`，初次回查时仍in_progress，随后于16:52:33完成success；机器摘要与U09六源消费回执见下方后续验证记录。该head包含core/pool.py、core/unit.py和run_group.py谱系实现及U09全量后置顺序，但早于逐输出lineage_audit脚本。
- 发现原all-market workflow push path未包含`core/unit.py`，已补入触发路径，确保UnitBase基座变化会触发全市场隔离Runner。


### 2026-12-22｜全市场消费谱系审计增强与稳定回执字段

- `ci/run_all_market_live_test.py`新增`output_lineage_audit`：对本轮每个公开单元回执检查`consumed_outputs`字段；对每个成功发布的输出核对latest记录run_id与本轮回执一致、lineage.status=tracked、事实/输出引用结构有效，拒绝payload被复制进消费引用。回归测试覆盖tracked正向与untracked/run_id错配反向。
- 真实隔离Runner `51014732756` completed/success：5,582只、56/56页、26/26公开单元、24 success、2职责/时段skipped、0 failed；U09六源全部fresh，消费引用6条，U07后置运行顺序正确；U06实际读取U11/U13，U13匹配1只。该Runner回执已验证实际消费者引用，但早于机器审计脚本。
- 发现早期phase skip在进入analyze前返回，原先不带consumed_facts/consumed_outputs字段；为保证回执契约稳定，UnitBase初始回执现在固定包含两类空数组。新增`test_unit_lineage_receipt.py`覆盖该路径，fact-lineage Run `51015736517` completed/success。
- 带机器谱系审计的全市场Runner `51015640290`（head `9f11b9902080fcfc744672d6612563660b42cb8e`）截至本次回查仍in_progress；更早的`51015374667`也仍在执行。不得把前一轮成功替代最新机器审计结果。


### 2026-12-22｜全量验收同一行情事实版本约束

- 运行Run `51015640290`的回执显示：U16预热单元消费`market_all` fact_version `ea691b...`；U14重复采集阶段关联`c653c5...`；后续策略/盘中单元消费`b7fe9c...`。这些事实业务日期都为2026-12-22，但版本不同，证实全量Runner因U14重复运行而出现同日不同快照。
- 修复仅作用于`GROUPS[all]`与全市场隔离Runner：U14在全量组首位且仅运行一次；移除Runner单独预热U14的第二入口；U09仍只在U07之后执行一次。生产各组和cron触发时间不变。
- 新增`market_fact_version_audit`：除U14生产者自身可能读取旧事实外，所有消费`market_all`的单元必须引用全量Runner当前U14生成的同一`fact_version`；即使data_date相同，版本不一致也失败。
- 新增正反向测试：单一版本通过，同一data_date但两个fact_version拒绝；新增全量组顺序断言U14首位且唯一、U09在U07之后。
- 专项CI `51016882741`、`51016892906` completed/success；带单一快照版本审计的全市场Runner `51016828692`截至本次回查仍in_progress。
- 限制仍在：新浪`sina_rank`未提供源端时间戳，`source_timestamp=missing`继续如实保留；fact_version只能识别本系统采集的事实内容版本，不能替代源端行情时间。


### 2026-12-22｜单一market_all事实版本全市场复验通过

- 最新全市场隔离Runner `51016828692` completed/success，head `967202cdb755f56ada114189aa68c22ea127bad5`。全量组先运行U14一次，U16及后续消费者均读取同一个`market_all` fact_version：`06894ba70f180204b96b06403a0e9da8e2c3758538fea92ac49d94b1f791d3d7`；`market_fact_version_audit.ok=true`，唯一消费版本数=1。
- 市场事实：5582行、56/56页、0失败、重复0、对账差0；26/26公开单元有回执，24 success、2按职责/时段skipped、0 failed，U08私有持仓仍排除。
- 输出谱系：25/25本轮发布输出通过run_id和lineage核对；110条消费引用；缺失、错配、untracked、malformed均为0。
- U09：六个订阅策略来源全部fresh，missing/stale=0；26条watch事件，其中10条T eligible、16条研究观察；1/3/6窗口各10条observed，minute_fail=0。
- 隔离：production_state_dbs=[]、production_shared_outputs=[]、test_shared_pool_exists=true。
- 结论：E-66跨组U09后置刷新、E-67共享输出谱系、E-68全量重复U14导致同日快照分叉，均已在隔离全市场Runner中得到对应验证。生产自然schedule长期稳定性与源端source_timestamp仍未验证/解决。

## 2026-12-22｜源时间精度与Candidate-T多周期bar同步增量

- `core/sources.py`：新浪`market_page`保留`source_time`及`source_time_precision=time_only`；完整`source_timestamp`仍按严格规则返回missing，避免用系统采集日拼接。
- `units/u14_market_feed.py`：`market_all`质量摘要新增source_time_rows/source_time_missing/source_time_precision，帮助量化覆盖，不改变市场事实质量判定或策略输入。
- `core/sources.py`新增`aggregate_intraday_bars`，U09为每个已进入T评估的候选附带5m/30m OHLC bar；仅使用腾讯分时分钟tick，保留原始time-only精度、tick_count及累计量额语义，不生成虚假的成交量增量或源端日期。
- `units/u09_candidate_t.py`将两类bar放入既有intraday evidence；不改变Candidate-T候选入口、评分、阈值、排序和推荐。
- 新增/扩展测试：新浪time-only映射、完整时间戳拒绝/接受、5m/30m聚合、乱序拒绝、U09 evidence bar输出。CI workflow已纳入回归。
- 提交链：`399fce4`、`9bab048`、`92b1664`、`74cb8a6`、`8fa206b`、`818f55b`、`4408fda`、`83bc04e`。
- 验证状态：代码已写入隔离分支；CI尚待运行回执。5m/30m当前是候选级分钟tick聚合，不是全市场完整bar历史服务；U09跨运行1/3/6分钟前瞻结果回标、U07跨日遗漏反向复盘仍是并行下一批。

### 2026-12-22｜源时间精度与Candidate-T 5m/30m bar专项CI验证通过

- 最终head `ba0276f0767a4e9c1ae1779d73889490927a9f14`；fact-lineage workflow Run `51019580661` completed/success（同一head另一个Run `51019574080`亦success）。
- compile touched units、import touched units及工作流内runtime测试均通过；新增/扩展测试通过：U09 5m/30m bar输出、OHLC聚合、乱序tick拒绝、Sina time-only字段保留与完整source_timestamp拒绝升级。
- 首轮Run `51019326423`失败：测试样本只包含09:30、09:31、09:35，三条均属于同一个30m桶；测试误期望两个桶。修正测试预期为一个桶，未改生产聚合逻辑；后续head CI通过。
- 本轮只证明合成测试和专项CI通过；尚未证明真实全市场Runner中的候选bar覆盖、生产自然schedule或跨日成熟回标。

### 2026-12-22｜真实全市场行情隔离Runner补充验证（代码head 92b1664）

- all-market-live-test Run `51019173559` completed/success，job `157514517185`，运行head `92b166490a9fcf25a8918fc6611f6c079672a4a8`。该head已包含源时间精度与U09候选5m/30m聚合代码。
- U14采集5,582只，56页成功、0页失败；source_time_rows=5,582、source_time_missing=0、精度为time_only；完整source_timestamp仍missing，符合不伪造源端日期的规则。
- 全量26个公开单元均有回执：24 success、2 skipped；U08私有Position-T排除；production_state_dbs=[]、production_shared_outputs=[]。
- market_fact_version_audit.ok=true，所有下游消费者使用同一market_all fact_version；谱系机器审计未发现mismatched output run_id、untracked published outputs或malformed lineage。
- U09本轮success：82个输入候选、10个进入日内T评估、16个研究观察；六个策略来源全部fresh，missing/stale=0；minute_fail=0。此回执证明候选与分钟数据链路实际运行，但Runner日志没有输出bar条数，因此5m/30m bar具体数量仍待增加机器审计后确认。
- 本次是17:13–17:15北京时间的真实行情输入、test隔离运行，不代表生产库写入、自然schedule准时触发或长期运行稳定性。

### 2026-12-22｜Candidate-T多周期bar机器覆盖计数

- U09 coverage新增`bar_profile_symbols`、`bars_5m_count`、`bars_30m_count`和`bar_time_precision`，将候选级bar实际形成数量带入Runner回执，避免只凭minute_fail=0推断bar已经形成。
- fact-lineage Run `51020362223`已在head `83ab96fb0315c9404f6d7f0dcb4516c4b264caf7` completed/success。
- all-market-live-test Run `51020362399`同head仍在运行；待回执后才能写入真实候选bar数量。

## 2026-12-22｜U09前瞻回标与U07跨日遗漏复盘同步接入

- `units/u09_candidate_t.py`：新增跨运行前瞻回标。只处理同交易日先前watch事件，按原观察最后分钟价/时间计算实际后续1/3/6分钟回报；只有目标时长真正成熟才写标签，使用`history`旁挂箱追加，不覆盖原始观察。重复标签按原观察事件ID和已成熟区间去重；乱序tick、跨日、无源数据不标。
- `units/u07_omission_scan.py`：新增跨日遗漏复盘。读取历史raw遗漏事件，与当前全市场快照及当日五套策略公开输出比较，追加后续价格变化、是否被策略补发现、经过日历天数；原始遗漏事件保持不变。当前快照暂缺的标的只计入pending，不伪造表现。
- 新增`tests/test_forward_review.py`；扩展`tests/test_omission_scan_attribution.py`；CI workflow显式执行两组回归。
- fact-lineage Run `51022776455`，head `660abdc4f4006bbe2ee292cd4af824a4713234bb`，completed/success；前瞻1/3/6分钟成熟标签、乱序拒绝、U07跨日回看及策略补发现判定测试通过。
- 首轮CI Run `51022450068`失败，根因为U09新历史解码逻辑遗漏`json`导入；已补导入并由后续head CI验证通过。没有改动原始观察、评分阈值、排序或推荐逻辑。
- 全市场bar机器证据：Run `51020362399` completed/success；U09 10/10候选形成bar profile，5m共100条、30m共60条，minute_fail=0。此为17:21左右真实行情的test隔离运行。
- 最新head `660abdc`的all-market-live-test Run `51022776401`仍在执行；其完成后补充真实行情回执。前瞻结果标签必须等待后续盘中运行成熟，U07跨日复盘必须等待后续交易日，不将合成测试当作真实成熟样本。

### 2026-12-22｜U09/U07反馈链路CI回执补充

- fact-lineage Run `51023573665`，head `b7d0ebed03222c205d6358b2824f0cfda2fc9645`，completed/success；`test_forward_review.py` 4项通过，`test_omission_scan_attribution.py` 4项通过，完整专项工作流通过。
- U09前瞻回标进一步补上无新候选时的历史待回标扫描：从当日历史watch事件提取唯一标的，独立拉取当前分钟数据，避免上游当天没有新候选时反馈链断掉。
- U09只采用最新有效的同日分钟观察作为回标基准；research-only事件缺少分钟基准时向前寻找最近有效观察。长时间数据缺口（超过目标间隔+1分钟）不生成标签，特别避免跨午休误标。
- 测试过程发现两处测试层问题并修正：第一处FakeStore缺少symbol列；第二处首轮新增逻辑缺少json导入。修正后最终CI通过；另外新增午休长间隔拒绝测试。
- 当前真实all-market Runner `51023547716`（head `cc023b52b390c43a54e0544a1f88746844ffeb5b`）仍在执行；生产自然schedule与真实前瞻/跨日成熟结果仍待后续时段验证。

## 2026-12-22｜反馈链隔离全市场回执与HTTP数据源异常归一化

- all-market-live-test Run `51023547716`，head `cc023b52b390c43a54e0544a1f88746844ffeb5b`，completed/success：26/26公开单元有回执，24 success、2 skipped、0 failed；U08私有持仓排除；生产state DB与生产共享输出均为空。
- 本轮U14采集5,582只、56/56页成功、对账差0；U09 82个候选输入、10只T评估、10/10形成bar profile，5m 100条、30m 60条，minute_fail=0；六个策略来源fresh。U07预筛9只遗漏候选，K线覆盖率1.0。
- U09 `forward_label_events=0`、U07 `cross_day_reviewed=0`：test隔离库是全新状态库，没有前一轮/前一交易日历史，故不产生真实成熟标签；这不是功能失败。
- 另一轮全市场Runner `51023302675`失败，根因是U26请求新浪K线收到空/非JSON响应，`fetch_json`直接抛出JSONDecodeError，超出U26已有FetchError降级捕获。修复`core/httputil.py`：坏JSON/空响应统一转FetchError，保持合法JSON返回不变；新增`test_httputil_json_boundary.py`三项测试，Run `51024238249` completed/success。
- 为保证公共HTTP边界改动也经过真实行情隔离回归，all-market workflow已将`core/httputil.py`纳入触发路径；修复后Runner Run `51024416247`正在执行。

### 2026-12-22｜HTTP JSON边界修复后全市场Runner最终回执

- Run `51024416247`，head `6eac5616ae650dae86229c5f0bd0f3b40aa7791a`，completed/success。
- 26/26公开单元回执齐全：24 success、2 skipped、0 failed；U08私有持仓排除；market_fact_version_audit与output lineage audit均通过；生产state DB和生产共享输出为空。
- U14 5,582只，reported count一致、reconciliation_gap=0、quality_status=ok；新浪55页成功/1页失败，第28页由腾讯2批fallback成功补齐100只。time-only源时间5,482行，fallback 100行没有源时间字段；完整source_timestamp仍missing。
- U09 82候选、10只T评估、16研究观察；10/10候选bar profile，5m 100条、30m 60条，minute_fail=0；六个策略来源fresh；分钟窗口审计26/26事件通过。
- U07本轮遗漏预筛9只，K线16/16成功，coverage=1.0；跨日review=0因test数据库没有历史raw事件。
- U09 forward_label_events=0因test数据库没有先前watch观察；本轮验证新逻辑不破坏Runner，不代表真实前瞻样本已成熟。
- U26此前坏JSON导致失败的问题，经`fetch_json`归一化为FetchError后，本次全市场Runner failed_units=[]；说明来源格式异常回到单元已有降级路径。此结论仅针对本次隔离运行，不等同生产长期稳定性。


## 2026-12-22｜多线同步：共享bar事实、源时间证据、跨日遗漏复盘边界

- **U09共享bar事实层**：候选5m/30m OHLC不再只嵌在U09事件里；可用候选bar写入facts/intraday_bars/<data_date>，携带market_all fact_version、来源、time-only精度。没有可用bar时不写空事实；无新候选时若历史待回标标的仍有分钟数据，也可继续写入bar事实。
- **bar质量边界**：新增每桶tick覆盖状态、重复时间戳去重、累计量额增量状态。第一根bar无基线、桶不连续（含午休/长缺口）、累计值重置/缺失时不计算增量；NaN/Inf价格剔除；乱序tick仍拒绝整段bar。
- **U14源时间审计**：新增完整日期时间、time-only、missing三类逐行分类及provider分组统计，避免将“有ticktime”误写成“有完整source_timestamp”。
- **U07跨日复盘**：当前价格缺失/非正数、日期无效时保持pending，不写history、不消费原始raw复盘键，后续完整快照仍可补审。
- 专项CI与真实全市场Runner已自动触发；当前已看到早期head的fact-lineage Run 51032109716 success、市场源隔离Runner 51032109802仍in_progress；更新后的bar与时间分类测试及最终head Runner仍待完成。未把旧head成功冒充最新head验证。


## 2026-12-22｜共享bar与源时间精度真实行情隔离回执

- all-market-live-test Run 51032478751，head ad94ecd2，completed/success：26个公开单元全部有回执，24 success、2 skipped、0 failed；U08私有持仓排除；production_state_dbs=[]、production_shared_outputs=[]。
- U14本轮5,582行行情，source_time_audit.full_datetime=0、time_only=5,582、missing=0；本轮只有Sina rank行，不能把time-only解释为完整源端日期时间；market_all source_timestamp仍missing。
- U09 10只T评估候选均形成共享intraday_bars事实，shared_bar_fact_symbols=10，fact_version=6e952c7889086350b837a3547a98aca4d1219021e8569246f88f36ed9e1afbe9；5m 100条、30m 60条，minute_fail=0。bar事实引用本轮market_all版本，日期继承data_date，源时间精度保留time_only。
- U09 forward_label_events=0，U07 cross_day_reviewed=0：隔离库无此前运行/前一交易日样本，仍不能报告真实前瞻收益或跨日复盘结果。
- fact-lineage Run 51032721966，head 96cc8fa3，completed/success；覆盖共享bar事实审计、源时间三类分类、累计量额相邻桶保护、首bar基线、午休缺口、累计重置、重复tick去重、NaN价格及U07无效价格pending测试。
- 全市场机器审计已加入source_time_audit和u09_shared_bar_fact_audit；Run 51033233779仍in_progress，待其完成后回读审计字段。不得以Run 51032478751代替新增机器审计验证。


## 2026-12-22｜共享bar事实与源时间精度全市场机器审计最终通过

- all-market-live-test Run 51033233779，head 665ba70f，completed/success。
- U14市场事实：5,582行、56/56页成功、失败0、重复0、对账差0、quality_status=ok；source_time_audit.ok=true，5,582条time_only、full_datetime=0、missing=0，来源全部为Sina rank。market_all source_timestamp继续missing，不把time-only或collected_at冒充完整日期时间。
- U09共享bar事实审计：ok=true，预期10只/实际10只/唯一10只，data_date=2026-12-22，bar fact与market_all fact_version完全一致；malformed=[]；5m 100条、30m 60条。
- U09分钟窗口审计：26/26事件通过，1/3/6分钟回看窗口各10条observed，minute_fail=0；注意这是同一观察窗口内的回看变化，不是跨运行forward label。
- 全市场：26/26公开单元有回执，24 success、2职责/时段skipped、0 failed；U08私有路径排除；market_fact_version_audit.ok=true、唯一消费版本数=1；output lineage 25/25、110条引用、错配/untracked/malformed均0。
- 隔离：production_state_dbs=[]、production_shared_outputs=[]、test_shared_pool_exists=true。
- U09 forward_label_events=0、U07 cross_day_reviewed=0是隔离库无历史观察/前一交易日样本的预期结果，真实成熟效果仍需盘中跨运行和后续交易日积累。
- 同一代码线上的独立工作流（市场源探测、腾讯分钟只读探测、竞价报价源探测、盘中/预热/展示/学习/复盘等）已多项completed/success；各自只证明对应隔离入口或来源可用，不替代生产自然schedule验收。


## 2026-12-22｜U18消费U09共享bar，保持分钟源独立fallback

- U18新增可选读取intraday_bars：仅在bar fact的data_date、quality.market_fact_version与当前market_all完全一致，且单标的market_fact_ref.fact_version也匹配时复用。
- 复用profile从5m/30m bars的累计量额计算VWAP，bar high/low构建日内区间，保留time-only来源精度；事件source_ids会标注fact:intraday_bars。
- 若bar事实缺失、过期、版本错配、没有可用累计量额/VWAP或bar结构不完整，则逐标的回退tencent_minute；coverage分别记录shared_bar_symbols_used与minute_fetch_symbols。
- 不修改GROUPS["intraday"]和生产cron。生产intraday顺序本来就是U09在U18前；全量隔离Runner把U09放在U18后，因此全量Runner会自然测试fallback，不强迫单元等待。
- 首轮U18专项CI Run 51034756962/51034811759失败，根因是新增evidence引用fact_ref但初始化漏加；修复提交5495832398183ac817ad033e6173c7d2b6b1d0c7后，fact-lineage Run 51034993533 completed/success，U18旧实时/复盘测试及新增共享bar版本校验测试均通过。
- U18独立真实行情隔离Runner Run 51034993596与全市场Runner Run 51034993592仍in_progress；未完成前不宣称真实运行回归通过。


### U18独立真实行情回退路径验证

- intraday-live-test Run 51034993596 completed/success：U14采集5,582行；U18 afterhours replay=true，扫描2只，quote_fail=0、minute_fail=0。
- 本轮无可复用intraday_bars事实，coverage显示shared_bar_fact_usable=false、shared_bar_symbols_used=0、minute_fetch_symbols=2；两只标的均按原腾讯分钟源成功回退。
- isolation确认U14/U18 test DB与test输出存在，生产DB和生产输出不存在。
- 该Runner验证了共享bar缺失时的独立fallback；共享bar复用路径由fact-lineage Run 51034993533中的CLI测试验证。全市场Runner Run 51034993592仍在执行。

## 2026-12-22｜bar分钟覆盖与源时间证据口径优化

- `core/sources.py`：bar的coverage_status按不同分钟数计算，不再按tick条数；增加observed_minute_count/expected_minute_count。当前/前一bar任一不完整时，不发布volume_delta/amount_delta，状态为partial_bar。
- `ci/run_all_market_live_test.py`：共享bar审计现在检查5m/30m周期、分钟覆盖、bucket连续性和delta是否有完整bar证据；发现partial bar仍带observed delta会判malformed。
- `core/sources.py`与`units/u14_market_feed.py`：source_time_rows/source_time_missing改为从统一precision audit计算，full_datetime和time_only均计为有源时间证据；missing只计真正没有任何源端时间证据的行。
- 专项测试：fact-lineage Run `51037930353` completed/success；覆盖同一分钟不同秒重复采样、partial bar delta拒绝、共享bar审计反例、腾讯完整timestamp无source_time字段统计。全市场Runner Run `51037873816`仍in_progress。
- 首轮测试失败已定位：一次是旧测试仍期待不完整bar输出observed delta，更新为新契约；另一次是共享bar审计测试夹具缺少新必需的coverage元数据，补齐夹具后通过。均为测试契约同步问题，未发现新的生产单元崩溃。
- 真实全市场bar复核待Run `51037873816`完成；专项CI通过不替代全市场隔离Runner，也不代表生产自然schedule长期验证。


## 2026-12-22｜bar覆盖/源时间统计修正全市场最终回执

- all-market-live-test Run `51037873816`，代码head `1d9ffc2114309b59db845740074aba3975372400`，completed/success。
- 26/26公开单元有回执，24 success、2 skipped、0 failed；U08私有持仓排除；生产状态数据库与生产共享输出均为空。
- U14 5,582行，56/56页成功、失败0、重复0、对账差0；source_time_rows=5,582、source_time_missing=0；source_time_audit为full_datetime=0、time_only=5,582、missing=0，全部来自Sina rank。
- U09共享bar审计ok=true，10/10标的唯一，data_date和market_all fact_version完全匹配，malformed=[]；5m 100条、30m 60条。
- U09分钟窗口26/26通过，minute_fail=0；U09前瞻成熟标签0、U07跨日复盘0是隔离新库没有前序观察/前一交易日历史的预期结果。
- production_state_dbs=[]、production_shared_outputs=[]。该回执验证隔离全市场数据路径，不代表生产自然schedule长期运行。
- fact-lineage Run `51037930353` completed/success：同一分钟多秒重复不冒充完整bar、partial bar不产生observed delta、共享bar审计反例、腾讯完整timestamp无source_time字段统计测试通过。


## 2026-12-22 17:00后回查记录（北京时间）

### A. 主分支生产schedule实跑

- Run：`51028842698`，event=`schedule`，main代码head=`17bbc6a3ef5c7322d7e3d0c190423958e57434be`；watchdog于18:01:45启动，识别交易日且`phase=afterhours`，catchup_plan=`[afterhours]`。
- 本轮只运行afterhours组：U14、U22、U23、U26、U27，5/5 success；不能把这次写成27个单元同轮全跑。
- U14：5,582只、56/56页、0失败、0重复、对账差0；行业49、概念172。
- U22归档24份公开输出；U23统计6个策略单元、推荐8、候选27、U19确认14；U26新增15案例，日线15/15可读，状态success=5、fail=1、pending=9；U27生成15单元简报。
- 状态快照回传runtime-data：commit `e1d0ee16fed89810f5a8c2a0cbaa56015fc497de`，112文件/6.6MB；GitHub Actions回执artifact `ci-receipts-51028842698`上传成功；main简报commit `a0f79b06f13df9e87818b6e9e00410569c1fa49b`。
- runtime-data回读确认26个公开单元SQLite状态库、25个公开输出；U08私有持仓库未进入公共Runner。结论：首次自动schedule、生产模式运行和状态持久化回传均有直接证据；长期周期稳定性仍待后续交易日。

### B. 隔离全市场Runner与当前HEAD核对

- all-market Run `51037873816`，运行代码head=`1d9ffc2114309b59db845740074aba3975372400`：26/26公开单元有回执，24 success、2职责/时段skipped、0 failed；U08按私有数据边界排除；production_state_dbs=[]、production_shared_outputs=[]。
- U14：5,582行、56/56页、对账差0；source_time分类为time_only=5,582、full_datetime=0、missing=0。Sina rank没有完整源端日期时间，`source_timestamp=missing`仍保持真实，不用采集时间伪造。
- U09：82个候选输入，10个进入T评估、16个研究观察；六个策略订阅源fresh；分钟窗口1/3/6各10条observed；共享bar 10/10标的、5m 100条、30m 60条，market_all fact_version一致。
- 输出谱系25/25通过，110条消费引用；缺失、错配、untracked、malformed均为0；全量消费者只引用一个market_all版本。
- U09 forward_label_events=0、U07 cross_day_reviewed=0：这是隔离新库缺少前序运行/跨日历史样本的结果，不是功能不存在，也不能冒充真实收益验证。
- 本轮运行时代码/测试基线HEAD=`265ac62b100b3d8666e1a4ac089811bbf4580c0f`；其后文档同步提交未改运行时代码；PR #31仍Draft/Open、未合并。与全市场Runner代码head相比，后续提交只改ERRORS/PROGRESS/README/blueprint及Candidate-T测试文件，没有改运行时代码。当前HEAD的fact-lineage Run `51040332745` success，104项测试、26组。

### C. U18共享bar顺序判断（不做错误重排）

- 生产intraday组的顺序是U09在U18之前；U18可在事实日期、market_all版本和单标的引用全部匹配时复用U09共享bar。
- 全市场隔离组刻意让U18先于daily组中的U09，目的是验证共享bar尚未产生时，U18仍能逐标的回退Tencent minute；这不是生产调度顺序错误。
- `tests/test_intraday_runtime.py`已覆盖有效共享bar复用与未覆盖标的fallback；本轮不为追求全市场Runner的shared_bar_symbols_used>0而改生产顺序，不引入中央调度。

### D. 旧GPT对照表复核后的能力边界与下一步

- 已有并通过本轮验证：五套策略与U07遗漏扫描、U08/U09双T路径框架、U09早期观察池、候选级5m/30m bar、事实/输出消费谱系、U14全市场采集、U18共享bar可选复用与fallback、复盘/学习/展示链路。
- 仍是明确缺口：U13没有官方主力净流入/龙虎榜数据源，继续只称资金行为代理；U11缺社媒/热梗/传播链与传闻核验；U12缺完整历史诉讼/监管处罚/曾用名档案；U10真实披露时间解析仍需深化；U03历史身份/题材沿革需要补证。
- 下一阶段优先顺序：先做事件/公司/题材关系的可追溯生命周期（U10/U11/U12与U01/U02/U03按需消费）；再做point-in-time回放、漏选原因分类和真实跨日反馈；数据源扩展必须先核口径和来源独立性。所有增量继续隔离分支、局部验证，不加全局门禁，不提前做中央调度。

## 2026-12-23 01:18｜U13可选多源资金证据第一阶段（隔离分支）

- 新增 core/capital_flow.py：可选AkShare包装器，分别适配THS个股资金排行与Eastmoney个股资金流历史；AkShare延迟导入，不是核心强制依赖。
- U13版本升至v2.1.0；原成交额/换手/涨跌幅/均价偏离代理保留，score仍为None；供应商估算只进入 evidence.vendor_flows[]，不与代理指标相加、不改排序或推荐阈值。
- THS每轮只请求一次排行；Eastmoney每轮默认只抽样1只候选，通过U13自己的state KV游标轮换。可调抽样上限，但未观察源端限流前不建议增加。
- 每条记录保存供应商、来源家族、原始字段/值、归一化CNY金额、字段语义、数据日期、源时间精度、与market_all日期是否一致、验证状态和上游独立性状态。日期缺失不补造，date-only只标trading_date；采集时间不冒充源时间。
- AkShare依赖单独列入 requirements-optional-capital-flow.txt；默认 vendor_flow_enabled=false，未安装依赖或来源失败时原代理路径继续运行。
- 新增 tests/test_capital_flow_sources.py 及U13 CLI集成测试，覆盖单位解析、THS/Eastmoney映射、来源日期精度、代码错配、过期、单源失败隔离、轮换游标、缺依赖降级及代理数值不变。
- 本轮CI首次发现 core/capital_flow.py 一处文件编辑换行转义错误，已修正；U09/U10/U19/U23/U06 fixture均发现跨日后固定日期与pool.publish当前日期错配或时钟别名未同时patch；已逐项动态化/固定publisher时钟，保留所有生产日期校验。E-80至E-85均已记录，最终CI全套通过。
- 当前fact-lineage CI：Run 51123365541（push）与51123382158（PR）均completed/success，代码/测试SHA=706ca56，116项测试、28组；compile/import与全部单测通过。其后仅改全市场workflow触发路径和文档，运行时代码未变。全市场隔离Runner Run 51123739414在当前HEAD=0965778排队，等待真实行情回执。
- 边界：本轮包含fixture测试和600000单标的各一次只读真实源探测；仅证明该次端点可访问和字段映射，不代表全市场覆盖、长期稳定或字段可信。U13生产路径仍默认关闭，没有改main、没有合并PR #31、没有改评分/推荐阈值和其他单元。

### 2026-12-23｜U13供应商估算fixture CI与全市场隔离Runner最终回执

- fact-lineage Run 51125341990（push）与51125364649（PR）均completed/success，代码/测试SHA 23df1f48cb4ba3f4cdb94268f692bee4e098261f；117项测试/28组全部通过，U13 source tests 10/10、U13 CLI tests 3/3；adapter_version字段测试通过。
- 全部28组单测合计117项通过；其中U13原CLI/缺少可选依赖fallback 3/3，core/capital_flow来源适配测试10/10（含adapter_version留痕）；U09/U10/U19/U23/U06跨单元日期fixture修复均通过。
- 本轮CI先后发现并修复E-80至E-85：U09/U10/U19/U23/U06的固定日期、publisher时钟别名问题；未修改业务日期校验、资金证据契约或策略评分。
- 为避免新增core/capital_flow.py未触发全市场验收，all-market-live-test.yml新增该文件路径触发条件；all-market Run 51123739414在SHA 0965778c30d7563150a90a064387ee85db5616b4 completed/success；加入adapter_version字段后的复验Run 51125259195在SHA bedcb7b54ba40cb175b94f544bb42e66d601088c completed/success：26个公开单元24 success、2职责/时段skipped、0 failed；U13成功发布25条、10/10分钟请求成功且供应商源disabled；U09 1/3/6分钟窗各10条、共享bar 5m 100/30m 60；U14 5,582行、56页；production_state_dbs=[]、production_shared_outputs=[]；U08私有持仓排除。
- PR #31仍Draft/Open、未合并；没有修改main。
- 验证边界：119项fixture/单测通过不代表真实THS/Eastmoney接口已全面验证；本轮只做600000单标的各一次只读探测，字段口径与上游独立性仍未验证。U13供应商默认关闭，生产U13供应商源仍未启用（仅做过单标的只读探测）；adapter_version代码基线all-market Run 51125259195已成功，但仍是test隔离模式，不等于生产schedule。

### 2026-12-23｜U13供应商版本留痕与THS上游schema风险补强

- AkShare optional pin由旧GPT参考版本更新为1.20.88（PyPI 2026-12-21发布）；适配器当前使用stock_fund_flow_individual_ths与stock_fund_flow_individual_hist_em，source-specific命名已在AkShare当前导出表核对。
- 每条vendor evidence与vendor_flow_audit新增adapter_version，避免升级后无法回溯字段映射版本；source tests新增版本留痕用例。
- THS即时排行历史上有13列/字段名漂移问题（AKShare issues #5130/#5777）；现有provider调用异常隔离，THS失败不阻断Eastmoney尝试或U13原代理。
- 最新fact-lineage Run 51125341990（push）/51125364649（PR）success，117项/28组；U13 source tests 10/10，U13 CLI tests 3/3。
- adapter_version代码基线SHA bedcb7b54ba40cb175b94f544bb42e66d601088c的all-market Runner 51125259195 completed/success：26个公开单元24 success、2职责/时段skipped、0 failed；U13 25条watch、10/10分钟请求成功、vendor_flow disabled_by_default；U09 1/3/6分钟窗各10条，5m 100/30m 60；U14 5,582行/56页；production_state_dbs=[]、production_shared_outputs=[]。此前Run 51123739414已验证默认关闭供应商时26个公开单元24 success/2 skipped/0 failed，U13 25条watch、10/10分钟请求成功、生产库与共享输出均未写入。
- U13生产路径仍未启用THS/Eastmoney；已完成单标的只读探测，供应商数据继续unverified，不改变评分、排序或推荐阈值。

### 2026-12-23｜U13 adapter_version版本的全市场隔离复验最终回执

- all-market-live-test Run 51125259195 / Job 157881220086 completed/success，运行时代码SHA bedcb7b54ba40cb175b94f544bb42e66d601088c。
- 26个公开单元全部有回执：24 success、2职责/时段skipped、0 failed；U08私有持仓排除。
- U13 v2.1.0 success，发布25条watch，minute_ok=10/minute_fail=0；vendor_flow.enabled=false、status=disabled_by_default、records=0，确认adapter_version新增字段未影响默认代理路径，未发起THS/Eastmoney请求。
- U09 1/3/6分钟窗各10条观察，source_unavailable=0、minute_fail=0；共享bar 10/10标的唯一、5m 100条/30m 60条、malformed=[]。
- U14 5,582行/56页；来源时间全部time_only，full_datetime=0、missing=0。
- isolation：production_state_dbs=[]、production_shared_outputs=[]；真实行情事实+test隔离模式，不是生产schedule。

### 2026-12-23｜U13单标的THS/Eastmoney真实只读探测及精度复验

- 首轮只读探测Run 51127037325 / Job 157887453020 completed/success：AkShare 1.20.88；对600000只发起THS排行1次、Eastmoney历史1次，retries=0、writes=[]。THS返回5,215行、匹配600000一只、有效金额1条；Eastmoney单标的历史1条有效。
- THS字段“净额”原值1.42亿，归一化142,000,000 CNY；来源日期/源时间均missing。
- Eastmoney字段“主力净流入-净额”原值-36,066,679.0，归一化-36,066,679 CNY；data_date=2026-12-22。首轮发现AkShare把日线日期序列化为2026-12-22T00:00:00，原解析器误标full_datetime。
- E-87修复：午夜ISO日期现在标trading_date，source_timestamp=missing。复探Run 51127684943 / Job 157889725333 completed/success；Eastmoney状态source_date_present_uncompared，THS日期仍missing；Artifact 17577785021已生成。
- 两供应商字段口径不同且方向相反，不可相加、平均、投票或互相证明正确；两条记录均保持unverified、upstream_independence_unconfirmed。
- all-market Runner 51127497594 / Job 157889080393 completed/success（代码SHA a55e332794a909e6cc481a0480fd7510881e3a0f）：26公开单元24 success/2 skipped/0 failed；U13 25条watch、10/10分钟请求成功、vendor_flow默认关闭；生产库/共享输出均未写入。
- fact-lineage Run 51128936970（push）/51128949072（PR）completed/success，119项测试/28组；core/capital_flow来源测试12/12，U13 CLI测试3/3；覆盖午夜ISO trading_date和非午夜full_datetime精度边界。
- 验证边界：单标的单次请求只证明这次端点可访问与字段映射；不能证明全市场覆盖、长期稳定、字段定义正确、上游独立性或真实主力资金。生产U13仍默认关闭供应商源，不改评分/推荐阈值。

### 2026-12-23｜U13时间精度边界回归测试最终回执

- fact-lineage Run 51128936970（push）和51128949072（PR）均completed/success，测试/代码head=ade2d6dd36f5a349d8f2f744e45e72df5d137ad2；28组共119项通过。
- U13来源适配测试12/12通过：午夜ISO日线日期保持trading_date/source_timestamp=missing；非午夜明确源时间保留full_datetime；source_date_present_uncompared不伪造expected_market_data_date。
- U13 CLI集成测试3/3通过；全市场隔离Run 51127497594在运行时代码SHA a55e332上已completed/success。
- 真实供应商只读probe Run 51127684943 success，Artifact 17577785021；单标的结果仅作映射/精度证据，字段语义与上游独立性仍unverified。


## 十一、2026-12-23｜U10公告事件身份与时间语义（隔离分支，CI待回执）

- 根据蓝图及旧GPT对照表的P1-2事件生命周期能力，先从U10公告入口做最小增量：新增`core/event_lifecycle.py`，对每条新浪公告列表记录生成稳定`event_id`与内容版本`event_version`。
- U10保留原始bulletins、原分类、风险提示和发布结构；仅附加事件身份、版本、主体股票代码、公告日期精度、观察/可用时间、事件状态与核验状态，不覆盖既有字段。
- 时间口径：源公告仅给日期时标记`date_only`，`source_timestamp`仍为missing；`available_at/observed_at`只代表系统首次观察到本次列表记录的时间，不冒充公告披露时刻。
- 核验口径：列表页记录标记`unverified_listing`，不能当作公告正文已读取或事件内容已独立核验；没有公告ID时使用股票代码+标题+链接+日期生成确定性备用身份。
- 测试新增稳定身份/内容版本变化、date-only不升级完整时间戳、缺ID确定性回退，并扩展U10 CLI发布断言。新增测试已纳入fact-lineage工作流。
- 当前提交已推送到`gpt/p0-fact-lineage-20261222`（PR #31 Draft）；fact-lineage CI Run `51129431195` / Job `157895926011` completed/success；日志回读确认U10公告CLI测试与新增事件生命周期3项测试均通过，整套工作流共29个测试文件组、122项测试通过。全市场隔离Runner Run `51129398537`仍在执行，尚未把U10变更记为全市场验证。**当前是隔离代码与测试通过，真实全市场复验待回执，生产接入未发生。**
- 未改U10策略评分、候选筛选、公告分类逻辑；未改U11/U12、其他单元、main或生产数据；未引入全局事件门禁。


## 十二、2026-12-23｜U10→U11/U12事件证据关联（隔离分支）

- 新增core/event_relations.py：只读取U10公开共享池输出，要求公告payload为announcement且其market_all fact_ref.data_date与当前单元读取的market_all日期一致；缺输出、日期不一致或日期未知时分别标记unavailable/stale_or_date_unknown，不推断关系。
- U11对板块领涨股与U10公告主体股票代码完全匹配时，附加related_events及source output/run引用；关系状态为observed_same_symbol_same_market_date。不会把“领涨股公告”推断成整条产业链公告，也不改变题材热度分数/排序/阈值。
- U12对同一股票代码附加公告事件引用、版本和核验状态；公告线索不替代监管处罚/诉讼正文，不改变风险标记、排序或策略资格。
- 两单元均通过共享池只读接口读取U10，UnitBase自动记录consumed_outputs；没有U10输出时仍按原逻辑运行。
- 新增U11/U12 CLI集成夹具，覆盖同日事件关联及保留unverified_listing状态；代码已推送隔离分支。当前U11/U12最新CI和全市场Runner需以最新HEAD对应回执为准；较早U10事件版全市场Runner 51129398537 / SHA a5a5558e1a33 已completed/success，26公开单元24 success、2职责/时段skipped、0 failed；该回执不覆盖本节后续U11/U12关联改动。
- 没有修改main、没有合并PR #31；不改变五策略、U06、U07、U08/U09的评分/推荐逻辑，不新增中央调度或全局门禁。


## 十三、2026-12-23｜U10首次可用时间修正与U11/U12关联验证

- 修正U10事件时间语义：同一event_id+event_version跨重复采集时，available_at/first_observed_at从U10自身追加式事件历史回读并保留最早时间；observed_at记录本轮采集。新内容版本独立拥有首次观察时间。
- 历史回读为可选增强：无历史、解析失败或store不可用时使用当前观察时间继续采集，不阻断U10；按事件ID+版本键区分修订版本。
- 新增测试覆盖同版本重复观察、历史记录乱序时取最早时间、缺ID确定性身份、date-only精度、同日关系匹配与过期/缺失不关联。
- fact-lineage Run 51133236174 / Job 157909230211 completed/success；日志回读确认29组共125项测试通过，新增first-seen和历史恢复测试均在执行日志中。
- U11/U12关联代码版本SHA 6f17aee86e6030997ca2698da292d7ee8c7b0863 的全市场隔离Runner Run 51132230304 completed/success；U11单独关联版本Run 51132154120也completed/success。最新包含U10首次可用时间修正的全市场Runner Run 51133224908仍在执行，待最终业务产物回读后再更新状态。
- 当前所有改动仍在gpt/p0-fact-lineage-20261222 / PR #31 Draft；main未修改、PR未合并。没有改变策略评分、推荐阈值、U12风险判断或单元启动条件。


## 十四、2026-12-23｜U07遗漏判断覆盖完整性修复

- 发现原U07逻辑仅凭“其他策略输出中没有该股票”就设置omitted_by_others=true，即使五套策略中有单元缺输出或输出过期，也会把无法判断的样本误报为确认遗漏。
- 修正后仅当U01/U02/U03/U04/U06五套策略输出全部存在且data_date与当前market_all一致时，才可确认遗漏；如果任一策略输出缺失/过期，则omitted_by_others=null、omission_status=unknown_incomplete_strategy_output_coverage，仍保留原始研究样本。
- 已有任一策略公开箱实际出现该股票时，仍标记observed_by_strategy；下游U09/U18输出仍不参与五策略遗漏判断。
- coverage新增omission_unknown_count与omission_coverage_complete；跨日复盘仅处理已确认遗漏，避免把覆盖缺口样本错误回标为漏选。
- U07 rule_version提升至v2.1.1。fact-lineage Run 51133886117 / Job 157911494135 completed/success，29组/126项测试通过；新增完整五策略fresh覆盖才确认遗漏的正向测试，原下游输出/过期输出场景改为unknown。
- 首次代码提交Run 51133871980因旧测试仍断言“部分策略缺失时也算遗漏”而失败；这是预期暴露旧测试错误口径，更新回归测试后Run 51133886117通过。失败根因和纠正已写入ERRORS.md。
- 全市场隔离Runner Run 51133851996仍待最终回执；当前没有改策略评分、候选阈值或五策略本身，没有修改main或合并PR #31。


## 十五、2026-12-23｜U09前瞻回标只跟踪具备基线的观察样本

- 发现U09无新候选时会从历史watch记录寻找待成熟回标对象，但原筛选未排除research-only观察记录；这些记录没有intraday last_time/last_price基线，后续无法形成可计算的next-1/3/6-bar路径，却仍会触发分钟源请求。
- 修正后仅对eligible且有last_time/last_price基线的历史观察继续请求后续分钟数据；not_eligible_yet或缺少基线的research-only样本继续留在观察池，不产生无效分钟请求、不影响其他候选。
- U09 rule_version提升至v2.1.1。fact-lineage Run 51134477435 / Job 157913600797 completed/success，29组/127项测试通过；新增测试确认research-only和无基线记录被排除，仅成熟基线样本进入待回标列表。
- 全市场隔离Runner Run 51134496986针对U09最新版本SHA cebc7df20ef14fd73c7a8337859d001a2f6a0129仍在执行；真实跨运行标签成熟度仍需连续盘中积累。
- 不改变Candidate-T早期观察入口、做T评分、推荐阈值、Position-T私有持仓或五策略输出；不因缺少回标基线删除研究样本。


## 十六、2026-12-23｜U07全市场回执与U10→U11/U12运行顺序边界

- 全市场隔离Runner Run 51133913669 / Job 157911588183，检出SHA b3ff02a6f563d14e4b84999b7b1595ba3a022525，completed/success：26个公开单元全部出现，24 success、2按职责/时段skipped、0 failed；U08私有持仓排除；production_state_dbs=[]、production_shared_outputs=[]。
- U07真实行情隔离回执：18个预筛标的K线18/18成功；五套策略U01/U02/U03/U04/U06均fresh、stale=[]、missing=[]；omission_coverage_complete=true、omitted_count=9、omission_unknown_count=0。这里9只是该次快照的研究遗漏数，不等于9个真实可交易漏选或策略失败。
- U09同次运行：82个策略来源候选，10个达到日内T评估条件，16个保留research_watch，3个分钟源不可用；5m bars 70条、30m bars 42条；forward_label_events=0，说明隔离运行没有成熟前序标签，不代表功能失败。
- U11在全市场组中先于daily组U10执行，因此该次receipt的announcement_context_status=unavailable；这是测试组按独立时段顺序运行的结果，不代表U11接线失效。U11 CLI fixture已证明当U10同日输出已存在时能关联；生产intraday后续轮次在daily U10产出后可读同日事件。U12位于weekly组、晚于daily U10，receipt显示announcement_context_status=matched，但该次风险标的无同代码事件，linked_risk_symbols=0。
- U09最新v2.1.1全市场隔离Runner Run 51134496986 / SHA cebc7df20ef14fd73c7a8337859d001a2f6a0129仍在执行；待回执后补充，不以旧SHA替代。


## 十七、2026-12-23｜U09 v2.1.1最新全市场隔离复验通过

- Run 51134496986 / Job 157913665010，检出SHA cebc7df20ef14fd73c7a8337859d001a2f6a0129，completed/success。
- 26个公开单元全部出现，24 success、2按职责/时段skipped、0 failed；U08私有持仓排除；生产状态库/生产共享输出均为空。
- U09 receipt rule_version=v2.1.1；候选82、eligible评估10、research_watch16；分钟源不可用0；5m bars 100、30m bars 60；1/3/6分钟窗口各10条observed，缺失/非法窗口证据0；共享bar审计ok=true，10/10唯一标的。
- forward_label_events=0 / matured=0：该隔离库没有可成熟的前序同日观察样本，属于样本条件不足；不把0误报为功能失败或真实效果为零。
- 该Runner验证了U09基线过滤后全市场运行与分钟窗口输出未受损；不代表真实生产定时任务长期运行已验收。


## 十八、2026-12-23｜U10/U11/U12事件证据字段版本统一

- U10公告事件身份/首次可用时间、U11题材事件引用、U12风险公告旁证均属于可见证据输出结构变化，三单元rule_version统一提升至v2.0.1；不改变策略评分、风险阈值或推荐资格。
- 新增规则版本回归测试，确认U10/U11/U12均发布v2.0.1。fact-lineage Run 51135564922 / Job 157917409622 completed/success，29组/128项测试通过。
- 同一代码版本SHA cd309ae45d8a8d0efc6a47e1f96aefd799d6728c 的全市场隔离Runner Run 51135503127仍在执行；待终态后回读U10/U11/U12真实receipt与共享池消费链。


## 十九、2026-12-23｜U12增加未核验监管/股权公告独立观察箱

- 在原high_risk/persistent_risk快照之外，新增announcement_watch：对同日U10公告中category为监管/股权的事件单独列出股票代码、名称、事件版本、来源、available_at和verification_status。
- 观察箱覆盖尚未触发U12快照风险阈值的公司；这类事件只作为待核验线索，不加入high_risk、不改变风险分数/阈值/策略资格，不把公告列表当作监管处罚或诉讼事实。
- U12 rule_version提升至v2.0.2；新增集成测试覆盖一个已触发ST风险的标的和一个未触发快照风险但存在股权公告线索的标的，并核验股票名称映射及unverified_listing保留。
- fact-lineage Run 51136431050 / Job 157920420721 completed/success，29组/128项测试通过；U12事件观察箱CLI测试通过。
- 早期Run 51136069983/51136270511暴露了新功能中把market_all的rows列表误当字典，以及fixture把第二条事件误挂到第一只股票的两个问题；前者改为row_by_symbol索引，后者将fixture拆成两个独立symbol。最新Run 51136431050通过。
- U12全市场隔离Runner Run 51136258324仍在执行；真实数据下是否存在监管/股权事件匹配需回执确认，不能用fixture通过代替真实事件覆盖。

- U12最新全市场隔离Runner Run 51136258324 / Job 157919821288，检出SHA 5ddea2cb5afe7e62a8b07ac4aa213ed725505389，completed/success；26公开单元24 success/2 skipped/0 failed；U10/U11/U12分别运行v2.0.1/v2.0.1/v2.0.2。
- 真实隔离数据中U12 flagged_total=60/5582；announcement_context_status=matched；announcement_watch_symbols=5、announcement_watch_events=7；announcement_linked_risk_symbols=0，说明这7条是未核验独立观察线索，没有被错误提升为已确认风险；U12输出已发布共享池。
- isolation回读production_state_dbs=[]、production_shared_outputs=[]；本次没有写生产数据库/生产共享输出。U11本次先于daily U10运行，故早期intraday receipt仍可能unavailable；U12晚于U10，成功读取同日输出。后续U11轮次可读取已产出的同日U10事件。


## 二十、2026-12-23｜U12公告观察箱持久化修正（v2.0.3）

- 复核发现U12 v2.0.2虽将announcement_watch写入共享池payload，但UnitBase本地持久化只接受core/store.py定义的标准box；自定义box名announcement_watch会被record_finding拒绝，导致报告中不可回读。
- 修正为本地标准watch箱保存，公开共享池仍使用announcement_watch字段；因此同一线索可在U12自身report与下游共享池分别读取，不把未核验线索混入risk/high_risk。
- U12 rule_version提升至v2.0.3；回归测试断言receipt.written.watch=2，并重新实例化test-mode单元回读report.watch=2。
- fact-lineage Run 51138906083 / Job 157929044677 completed/success，29组/128项测试通过。
- U12 v2.0.3全市场隔离Runner Run 51138750983仍在执行；待回读真实watch持久化数量后补充。此前v2.0.2全市场Run 51136258324只证明共享池发布和观察统计，不能倒推本地watch箱已经落库。
