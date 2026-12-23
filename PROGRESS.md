# 小艺选股做T · 进度一览表（实时更新）

> **更新约定**：每完成一个大框架 / 一个单元 / 一次架构级修复，本表立即更新并推送 GitHub。
> 最后更新：2026-12-23（北京时间）｜版本：main仍为v2.1.2；PIT回测机制与七股多单元验证在PR #38 Draft分支（未合并）

---

## 一、总体状态

- **仓库**：公共仓库 `xiaoyi-astock`（私有运行额度受限，改用公共仓库协作中转）
- **重建依据**：《A股选股＋做T联合系统｜纯业务构思大蓝图》（见 `docs/blueprint.md`）
- **架构阶段**：✅ v2 公共基座 + 共享信息数据池契约建成，示范单元跑通
- **单元进度**：U01–U27为正式单元；U28为独立研究观察单元（不计入正式27单元生产调度）——终跑 25 success + 2 正确 skipped（u17 非竞价窗口 / u08 无持仓）
- **当前系统结论（示例输出）**：市场阶段=震荡，情绪周期=高潮，涨停154家（详见池中 outputs/u05_ecosystem）

## 二、里程碑

| 里程碑 | 状态 | 完成时间 | 说明 |
|---|---|---|---|
| M1 公共基座 core/（时钟/HTTP/数据源/特征/私有库/单元基座） | ✅ 完成 | 2026-12-21 | 含状态机、单实例锁、测试隔离、自检落库 |
| M2 共享信息数据池契约（facts + outputs） | ✅ 完成 | 2026-12-21 | 公共事实可回放；单元间唯一合法信息通道 |
| M3 供给单元 U14（公共行情采集） | ✅ 完成 | 2026-12-21 | 全市场去重对账、指数、板块，写 facts |
| M4 示范策略单元 U05（市场生态） | ✅ 完成 | 2026-12-21 | 只读 facts，独立结论，发布池 |
| M5 选股策略单元 U01–U04、U06、U07 | ✅ 完成 | 2026-12-21 | 六个策略全部只读共享池 facts，独立评分并发布到池；分数不够→pending 箱（不再污染 failed） |
| M6 做T双路径 U08 / U09 | ✅ 完成 | 2026-12-21 | U08 持仓私有不入池（无持仓时 skipped 并提示）；U09 订阅池中选股公开候选（subscribe_units 参数化） |
| M7 情报单元 U10–U13 | ✅ 完成 | 2026-12-21 | U10 公告抓取（对象=池中候选优先）；U11 板块题材热度；U12 风险档案（只提示）；U13 资金代理口径（局限已标注） |
| M8 时段观察单元 U15–U22 | ✅ 完成 | 2026-12-21 | 各时段独立（见 21:50 验证记录） |
| M9 复盘/学习/通知 U23–U27 | ✅ 完成 | 2026-12-21 | 复盘只读共享池 outputs，不直连私有库（见 22:05 验证记录） |
| M10 部署调度层（外部闹钟+状态中转） | ✅ 完成 | 2026-12-21 | GitHub Actions 按时段分组触发；runtime-data 分支中转状态；U08 永不上公共 Runner；见 docs/deployment.md |
| M11 PIT点时回测研究机制 + 七股多单元证据回放 | 🧪 PR #38 Draft分支验证通过，未合并 | 2026-12-23 | PIT时间门禁、OutcomeLabel账本、U10-U13独立历史证据fact、32次单元运行、9/9未来证据排除；详见本表第23节 |

## 三、27个正式单元 + U28研究单元状态表

| 编号 | unit_id | 名称 | 状态 | 备注 |
|---|---|---|---|---|
| U01 | u01_leader | 龙头选股策略 | ✅ v2 完成 | |
| U02 | u02_second_leader | 补涨龙/替补龙策略 | ✅ v2 完成 | |
| U03 | u03_old_leader | 老龙头复活策略 | ✅ v2 完成 | PR #38研究分支完成七股T-20至T+20、170个as_of代理回放；不是严格归档或完整历史股票池 |
| U04 | u04_ambush | 潜伏机会策略 | ✅ v2 完成 | |
| U05 | u05_ecosystem | 市场生态策略 | ✅ v2 完成 | 只读共享池 facts，结论已入池 |
| U06 | u06_demon_radar | 妖股情报雷达 | ✅ v2 完成 | PR #38研究分支完成七股T-20至T+20、170个as_of代理回放；不是严格归档或完整历史股票池 |
| U07 | u07_omission_scan | 遗漏对照体/曲线美扫描 | ✅ v2 完成 | |
| U08 | u08_position_t | Position-T 持仓做T | ✅ v2 完成 | 持仓为私有数据，不发布到池 |
| U09 | u09_candidate_t | Candidate-T 非持仓做T | ✅ v2 完成 | 候选来源=池中各单元公开输出 |
| U10 | u10_announcement | 公告/公司事件/政策情报 | ✅ v2 完成 | PR #38分支新增historical_bulletins可选fact；七股样本历史回放partial，不影响main生产逻辑 |
| U11 | u11_theme_sentiment | 题材/产业链/社会舆情 | ✅ v2 完成 | PR #38分支新增historical_theme_evidence；无历史板块/社媒快照时只存无分数history，不生成热度排名 |
| U12 | u12_risk_profile | 公司历史与风险档案 | ✅ v2 完成 | PR #38分支新增historical_company_profile；缺历史nmc/PE/PB时partial，不把无标记解释为无风险 |
| U13 | u13_fund_flow | 资金行为与市场资金数据 | 🧪 历史源候选审查 + PR #38证据适配 | 新增historical_fund_flow可选fact；历史点观察独立入history；葫芦娃3/5/10日估算仅12/02盘后可用，20日缺失；不代表真实主力净流 |
| U14 | u14_market_feed | 公共行情采集与快照 | 🧪 候选扩展审查 | QTrade 4,422只覆盖用于PR #38研究代理回放；历史source_available_at、退市/ST/板块成员完整点时universe仍缺，不能声称全市场严格回测 |
| U15 | u15_premarket | 盘前外部市场回顾 | ✅ v2 完成 | 外盘源（sina gb_*）已验证 |
| U16 | u16_warmup | 交易日预热 | ✅ v2 完成 | |
| U17 | u17_auction | 集合竞价观察 | ✅ v2 完成 | |
| U18 | u18_intraday_scan | 盘中动态扫描 | ✅ v2 完成 | |
| U19 | u19_review | 二次扫描与复核 | ✅ v2 完成 | 只读池 outputs，意见不删候选 |
| U20 | u20_afternoon | 午后动态观察 | ✅ v2 完成 | |
| U21 | u21_close | 尾盘观察 | ✅ v2 完成 | |
| U22 | u22_archive | 收盘归档与当日复盘 | ✅ v2 完成 | 归档+回放 |
| U23 | u23_daily_review | 每日策略复盘 | ✅ v2 完成 | 只读池 |
| U24 | u24_weekly_eval | 每周策略效果评估 | ✅ v2 完成 | |
| U25 | u25_monthly_review | 每月复盘与升级研究 | ✅ v2 完成 | |
| U26 | u26_self_learning | 自我学习与案例知识 | 🧪 PIT标签消费与多AI逐单元研究池并行 | PIT OutcomeLabel安全消费端与U26统一multi_ai_selection_pool JSONL研究池并行；按unit_id保存/筛选AI逐单元输出，unit_research_only并拒绝用户推荐；test/normal隔离；外部AI共享池读取、自动逐单元运行、对照报表及OutcomeLabel联动待实现 |
| U27 | u27_notify | 推荐展示与用户通知 | ✅ v2 完成 | |
| U28 | u28_pre_layout | 低位反复异动与资金预布局观察 | 🧪 独立研究观察（自动入口已启用） | Top80+全市场快照事件队列；独立watch观察箱、candidate中间层、recommend优先复核箱；推荐默认阈值62且非买入信号；本轮新增代码与测试已由PR #37 Actions Run 51193429043验证成功（unit-tests job success）；PR #37已于2026-12-23合并main（squash `bd8abb5f8f6e4a0f39440856b64022f243cc6ba9`）；CI通过，生产真实观察及跨workflow SQLite回读仍待验收；工作日10:25独立cron/watchdog/dispatch已合入main；等待首次生产schedule回执及跨workflow状态回读 |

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

- **总体定时自动触发已有历史证据**：main既有schedule事件Run 51088419018、51088593849成功触发；Run 51123534306虽为schedule事件，但其单元组skipped，不能算单元运行成功。**U28专属10:25 cron是在PR #33合入后才进入main**，以上旧run均早于U28 cron，因此U28自身仍待首个10:25 schedule回执。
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

**当前总状态**：原有U01–U27单元实现文件存在；新增U28研究原型已注册并通过合成数据单测，但尚未纳入生产定时分组、尚未完成真实历史回放；本轮watchdog 17/17成功；U14全市场5582/5582对账通过；U18真实盘中模式成功；snapshot 102文件回传成功；schedule自动触发仍待真实事件验证；其他P0/P1/P2能力按规划状态管理。


---

## 九、2026-12-23 U28低位反复异动与资金预布局观察原型

- **新增独立单元**：units/u28_pre_layout.py，注册为u28_pre_layout；不改动U03/U04/U06/U07既有策略代码和评分。
- **观察逻辑**：500根日K（约两年）滚动位置、近60日多轮量价异动、异动间隔、量能相对自身20日均量、异动后回撤承接、最近异动时间。
- **数据边界**：输入为market_all与新浪日K；默认最多扫描80只并按当日成交额降序抽样，coverage明确报告抽样范围；可能漏掉成交额较低的最早期信号。日K默认请求500根，若源返回不足则显式暴露。
- **独立性**：有自己的UnitBase状态、测试/生产隔离、回执、自检和共享池摘要；不读取其他单元私有库。暂不加入ci/run_group.py生产定时分组，避免未经验证改变既有运行链。
- **评分边界**：研究排序分不进入现有选股评分，不输出买入信号；只能称“疑似资金关注增强/预布局观察”，不能称已确认主力吸筹。
- **测试**：新增tests/test_pre_layout_signal.py，覆盖多轮异动、单次异动不足、历史截断和数据不足。500日（约两年）窗口修订后的全仓GitHub Actions运行 `51139036470` / Job `157929494876` 成功，11项测试全部通过（U28 5项 + 交易日历既有测试6项）；初版测试语法错误已登记并修复于 ERRORS.md E-27。
- **学习文档**：docs/self_learning/2026-12-23-pre-layout-radar.md，记录规则、验证计划及至少20个成功+20个失败样本要求。
- **未完成**：尚未做常山北明2024/2026、大众交通和失败案例的真实历史逐日回放；尚未证明提前识别能力；未加入定时调度。


---

## 十、2026-12-23 常山北明000158一年期point-in-time回放

- **运行证据**：最终复跑 GitHub Actions run `51140798946` / Job `157935676539` 成功；报告artifact `changshan-000158-point-in-time-replay`（artifact ID `17580813941`）。
- **数据覆盖**：新浪日K 1,023根，2022-09-30至2026-12-22；评估期2025-12-23至2026-12-22；每个交易日仅使用截至当日的500根日K。
- **结果**：首次watch 2026-01-12（44.9分，后续60日-21.43%，误报/过早预警）；首次candidate 2026-09-01（61.5分，早于11-18下一次+10%异动约50个交易日，但60日最大不利波动-26.08%）；2026-11-18再次candidate（65分），早于11-26连续强势阶段约6个交易日。
- **统计**：评估期61个信号日，分布在5段；连续信号日不可当作独立样本。
- **边界**：这是U28单股定点回放，不是完整全市场扫描；runtime-data仅有12-21/22两日market_all事实，没有历史全市场每日快照，故无法复原历史Top80抽样及U03/U04/U06/U07完整排名。K线由当前历史接口下载，仍可能有供应商修订/复权口径影响。
- **下一步**：至少20成功+20失败案例，补齐历史全市场数据后再回放其他单元；不因单票调整阈值，不接生产调度。


---

## 十一、2026-12-23 多单元协同预布局历史回放审计

- **用户新增协同维度**：公司背景/资产/主营与股权关系、附加概念/所属板块、做T系统3/5/10/20日资金流出比例与资金态度、价格位置、历史筹码集中度、官方公告/政策、公开网络消息/传闻；所有单元必须在同一as-of截面独立提供证据。
- **已执行审计**：回读main、U28研究分支、runtime-data递归树、U01/U03/U04/U07/U09/U10/U11/U12/U13/U22/U26输出事件及关键代码。
- **硬缺口**：runtime-data仅有2026-12-21/22的market_all和boards facts；U13仅当日Top25成交额+前10分时VWAP代理，无3/5/10/20日资金序列；U10公告列表时间戳当前使用采集日；U11社媒/传闻未接入；U12缺历史资产/公司关系点时档案；历史筹码分布facts不存在；facts/pool与UnitBase尚无完整历史as-of消费接口。
- **公开点时样例**：已在审计文档记录大众交通2024-07-17/29/30资金结构变化、拓维信息2024-08-07/21/23资金/龙虎榜节点、四川长虹2024-08-19/23封单/龙虎榜节点、常山北明2026-09资金流向节点；均明确供应商估算口径和时间边界。
- **状态**：仓库/代码/运行归档审计完成；少量公开证据抽查完成；四股完整多单元point-in-time回放未执行。原因是缺历史全市场facts、历史资金序列、筹码数据、消息首次可得时间和ReplayContext；不能用当前数据补成历史。
- **下一步P0**：建设只读ReplayContext（as_of、fact_id、output_id、来源首次可得时间、单元消费receipt）；U13补3/5/10/20日可追溯资金序列；补公告/新闻/政策首次可得时间；历史筹码无源时标UNKNOWN；再让U01/U03/U04/U07/U09/U10/U11/U12/U13/U22/U26按日独立并行运行。
- 研究报告：`docs/self_learning/2026-12-23-multiunit-point-in-time-replay-audit.md`。本轮没有修改生产策略、生产调度或main。


---

## 十二、2026-12-23 单元专属历史证据回查与ReplayContext第一阶段

- **新增只读回放底座**：`core/replay.py`，支持单元ID绑定、精确as_of、事实/公开输出时点过滤、消费引用回执、来源fixture白名单。
- **防未来数据**：历史模式拦截实时HTTP回源；仅接受带 `source_available_at` 和 `collected_at` 的精确来源fixture；默认要求事实在as_of前已被系统归档，公开发布时间和系统采集时间分开校验。
- **执行隔离**：`UnitBase.run(replay_context=...)` 仅允许 `mode="test"` 且ReplayContext.unit_id与被运行单元一致；各单元仍各自写入自己的test sqlite，不写生产库。
- **单元专属证据包**：新增U10公告、U11题材、U12公司档案、U13资金四份来源索引；`scripts/stage_unit_replay_evidence.py` 将各包分别写入 `data/units/<unit_id>/replay/evidence.json`，不写shared_pool。
- **四股初步回查**：大众交通600611、拓维信息002261、四川长虹600839、常山北明000158；当前证据为点状公开资料，资金仍不足3/5/10/20日完整序列，筹码历史分布缺档。
- **重要时点纠偏**：常山北明2026-09-16互动记录在2026-09-17 18:27公开，必须从9月16日截面排除；四川长虹2024年年报2025-04-26公开，不得回填2024-08，使用2023年年报2024-04-26版本。
- **未完成**：U01/U02/U03/U04/U06/U07/U09的全市场历史输入和当时输出链仍缺；U22缺历史日归档；U26缺完整发现—观察—候选—推荐—淘汰历史链。四股完整多单元逐日盲测未执行。
- **CI**：Actions run `51148153411` / Job `157961210142` 成功，19/19通过；后续run `51148878435` / Job `157963760746` 成功，20/20通过；扩展run `51149022421` / Job `157964278561` 再次成功，20/20通过。同步冒烟覆盖U06妖股雷达、U10公告、U11题材、U12公司档案、U13资金、U22收盘归档六个真实单元，统一as_of=`2024-08-23T15:05:00+08:00`，各自私有test库保存结论与消费回执，回放不向shared_pool发布；U10缺原始披露时间标missing，U22使用as_of而非系统当前日期。E-32、E-33已按日志修复并回读验证。


### 十二-A. 2026-12-23 全单元消费者未来数据拒绝测试

- 新增测试：`test_all_consumer_units_reject_future_facts_outputs_and_sources`。
- 对注册表中26个历史回放消费者单元逐个以同一 `as_of=2024-08-23T15:05:00+08:00` 运行；注入2024-08-24的未来facts、未来outputs，且不提供实时源fixture。
- 验收：26/26均未消费任何未来fact/output；历史HTTP请求无fixture时被阻断；未向shared_pool发布；每个单元保留自己的test数据库和ReplayContext回执。
- 明确排除：U08 Position-T（私有持仓输入不得在公共Runner合成）和U14 MarketFeed（实时事实生产者，不是历史回放消费者；历史回放应读取已归档facts）。
- Actions run `51149544696` / Job `157966150066` SUCCESS；全套21/21通过。
- 该测试是全注册表消费者的“未来数据拒绝/隔离”验证，不代表26个单元已用真实四股历史数据成功重建当时判断。


### 十二-B. 历史证据包时间审计与U13纠错

- 反向审计发现U13大众交通case（as_of=2024-07-17）误放入2024-07-29资金记录，属于明确未来数据泄漏；已移至as_of=2024-07-30的独立case，不再污染7月17日截面。
- 新增大众交通2024-07-19、07-25资金/龙虎榜公开点观察；证券时报页面显示07-19 17:21、07-25 17:42发布时间，记录了换手、成交额、营业部龙虎榜净额及供应商主力资金估算，严格区分两种口径。
- U10/U11/U12/U13四个私有证据包补齐 `collected_at=2026-12-23`；这些资料可用于“当时市场公开信息”的重建，但由于系统在2024年没有采集回执，不能声称小艺当时已消费。
- 新增 `scripts/validate_replay_evidence.py` 与 `tests/test_replay_evidence_temporal_integrity.py`：检查source_available_at、collected_at及case as_of顺序；明确排除的后续披露保留为排除证据。
- CI已加入证据包变更与校验器变更触发路径；Actions push run `51151659648` / Job `157973500478` SUCCESS，22/22；PR run `51151680067` / Job `157973576966` SUCCESS，日志确认22/22。


### 十二-C. U13资金窗口研究计算器与数据源能力审计

- 新增U13专属研究 helper：`units/u13_fund_flow_windows.py`，不改现有U13生产排序、参数或调度。
- 按完整交易日记录计算3/5/10/20日净额、净额/成交额加权比例、正负天数与方向；缺任意交易日返回insufficient_data，不用0填补。
- 双模式：`system_collected_by_asof`要求source_available_at与collected_at都不晚于as_of；`public_history_reconstruction`仅用于事后公开历史信息重建，不能证明系统当时已消费。
- 数据源审计：AKShare东方财富个股资金流单次近100交易日；同花顺iFinD get_money_flow_step支持1d/30m/5m历史区间但需授权；Fuyao资金流接口当前文档注明仅限同花顺AI客户端，未开放端外调用；上交所Level-2历史产品是逐笔/委托行情，不等于“主力资金”分类。
- 数据源能力与字段契约记录在`docs/self_learning/2026-12-23-u13-fund-flow-data-source-review.md`。
- Actions run `51152345221` / Job `157975894885` SUCCESS，29/29通过；后续强化时间精度与fixture后，run `51153045852` / Job `157978317274` SUCCESS，31/31通过。新增日期级source timestamp按当日收盘后处理、collection不得早于publication的校验。
- 尚未取得四票目标期完整逐日资金源数据或确认iFinD授权；3/5/10/20真实历史序列仍未构建。


### 十二-D. U10/U12公司公告与历史资产关系补充

- U12大众交通：补入2023年年报披露的交通汽服、金融投资、房产酒店、大数据四产业，以及大众汽车租赁、客运/出租、小贷、酒店、上海数讯等控股参股主体；上海数讯的数据中心/数据专线等业务作为独立公司资产与业务关系证据。
- U12四川长虹：补入2023年年报已公开的长虹美菱、长虹华意、长虹佳华等主要控股参股公司与业务分部，并登记2023年集团收入、归母净利润和经营现金流；没有使用2024年年报后见数据。
- U10/U12常山北明：补入2024-04-29资产置换预案，拟置出常山恒新纺织，拟置入能源投资、交投新能源、城控数科、智慧产业股权；2024-08-23截面只标记“筹划中、待审批、结果不确定”，不误写为交易完成。2024年11月完成交割属于未来信息。
- 以上证据均补source_available_at与collected_at；当前采集时间为2026-12-23，仅能用于公开历史信息重建，不能证明系统2024年已采集。
- 证据包时间校验与全套CI已通过：Actions run `51153518037` / Job `157979981074` SUCCESS，31/31。


## 八、2026-12-23 U11/U14历史回放证据审计补充

- U11：已回读实现并补充历史题材证据边界。当前概念成分名单不能回填历史；公司年报合作关系与市场概念成员资格分开记录；社媒/传闻原始发布时间和核验链缺失则UNKNOWN。
- U14：已核实上交所官方历史行情产品包含Level-1快照、日K/分钟K及Level-2逐笔数据；深交所官网存在历史行情入口。尚未取得授权数据文件、复权因子版本及沪深全市场每日快照，不能宣称全市场历史回放完成。
- 证据包：`units/replay_evidence/u11_theme_sentiment.json`、`units/replay_evidence/u14_market_feed.json`；审计报告：`docs/self_learning/2026-12-23-u11-u14-historical-data-source-audit.md`。
- 状态：研究证据补齐/数据源能力核验完成；四股完整多单元as-of回放仍未执行；生产策略、参数、调度和main均未改动。


## 2026-12-23：U11 / U14 历史证据补充

- U11：新增大众交通2024-07-16、拓维信息2024-08-15、四川长虹2024-08-19的点时主题线索；常山北明2024-08-23只保留已公开的资产置换预案线索。二手市场题材、公司互动、官方公告分级；盘中/盘后截断；历史板块成分和社媒首发仍UNKNOWN。
- U14：扩充历史行情来源能力与复权风险说明；东方财富/新浪/腾讯历史日线接口可作为候选源，上交所历史数据需申请且覆盖有限。未下载固定哈希原始行情文件，未恢复全市场每日快照。
- 证据均为2026-12-23事后回收，不证明系统当时已采集。完整多单元全市场盲测仍未执行。
- 详细审计：`docs/self_learning/2026-12-23-u11-u14-evidence-gap-review.md`。


- **E-38已修复并验证**：首次CI Run 51155170847 / Job 157985719388因测试仍期望4个而失败；修正为5个并加入U14归属断言后，Run 51155473550 / Job 157986778686 SUCCESS，31/31通过。


- U11/U14新增证据包后的暂存回归：初次Runner 51155246526因测试仍断言4个证据目录而失败（30/31通过）；后续版本同步加入U14目录预期，Runner 51155464217 / Job 157986745185 SUCCESS，31/31。失败原因及防复发规则登记ERRORS.md E-38。


## 2026-12-23：U14全市场历史数据候选源审查

- 发现并审查候选A：noblechang/a-share-data FREE_DATA_v0，GitHub Release API声明raw tar 927,546,368 bytes及SHA256；发布者称基于BaoStock、AKShare审计，含沪深退市股日K、证券状态、复权因子等。未下载资产，哈希未独立复算。
- 发现并审查候选B：insogao/a-stock-quark，发布者称含沪深北全市场日线/分钟线、复权因子、证券主表、ST/停牌/涨跌停及筹码参考表；数据在夸克网盘，需Quark CLI及用户扫码授权。本轮未连接/下载。
- CIIS官方上交所历史数据服务列明日终数据及Level-1/Level-2历史产品、覆盖日期和订阅价格；仅上交所，不能单独恢复沪深全市场。
- 本轮未完成二进制下载、哈希复算、schema抽查、四股双源对账或回放。详细报告：`docs/self_learning/2026-12-23-u14-full-market-dataset-source-audit.md`。


- U14候选数据源证据包和U11行业分类边界更新后的验证：Run 51156365858（U14 JSON）、Run 51156402251（U11 JSON）、Run 51156479576（数据源审计报告）均SUCCESS；最新报告Run的Job 157990248874日志明确显示31 tests，OK。此验证只证明证据暂存/时间完整性测试通过，不证明外部数据集已下载或数据质量已验收。



## 2026-12-23：U14新增QTrade日线候选C审查

- 新增候选：Hugging Face `panxy1019/qtrade`，数据集卡片声明4,422只证券、2016-10-24至2026-11-20、约1,083万行Parquet日线；Viewer可见OHLCV、amount、复权因子、交易状态、ST及上市状态字段。
- 关键限制：数据集明确`historical_pit_certified=false`、`historical_available_at=null`；当前可见样例仅为sh.600000。不能用交易日代替历史可得时间，也不能据此证明小艺当时采集/消费。
- 本轮仅完成公开卡片/Viewer审查，未下载文件、未复算SHA、未验证退市覆盖/逐日全市场完整性/四股样本/双源对账。仍处于SOURCE_FOUND/DOC_REVIEWED，不能进入ASOF_READY。
- 证据包与审计报告已更新；无生产策略、调度、shared_pool或main变更。


## 2026-12-23：U14新增Hugging Face历史日线候选审查

- 新增候选C：panxy1019/qtrade（Hugging Face，数据发布commit 382b312页面标记verified）。发布页/README列出约432MB Parquet、10,829,478行、4,422只证券、2016-10-24至2026-11-20历史日线，含OHLCV、证券状态、ST、复权字段；另有18日shared_close与质量表。
- 关键限制：数据集明确historical_pit_certified=false、historical_available_at为空；source_observed_at是2026年批次采集时间。停牌行价格沿用停牌前值，后复权存在缺失；不能把它当作历史当时可得数据或全市场完整横截面。
- 已审查README、Dataset Viewer样本行、文件目录、SHA256SUMS清单和license标识；未下载Parquet、未独立复算文件SHA、未核对四目标股票覆盖及退市证券完整性。license标识为research-and-evaluation，使用授权范围待确认。
- 该候选可优先作为日线研究/历史公共信息重建备选，不可证明小艺当时采集/消费；无分钟、题材、资金流、筹码或消费receipt。四股完整多单元盲测仍未执行。
- 详细审查已追加至units/replay_evidence/u14_market_feed.json和U14全市场数据源审计报告。


| 2026-12-23 | U14补充审查Hugging Face `joshuaxql/qlib_data`候选：Tushare来源声明、2010-2026日线及历史股票池/行业/财务目录；manifest与zip尚未下载，许可和逐日点时字段未核验。仅DOC_REVIEWED，未进入回放。审计见 `docs/self_learning/2026-12-23-u14-qlib-dataset-candidate-audit.md`。 |


| 2026-12-23 | U14发现a-stock-quark公开Quark分享入口及按年日线文件：2024.parquet约23.1MB；网站声明含退市全市场及参考表。AI agent自动同步仍需Quark CLI扫码。本会话未取得文件，未下载/哈希/schema/对账；下一步先取得2024日线小样本。详见 docs/self_learning/2026-12-23-u14-public-quark-share-review.md。 |



## U14下载通道恢复记录（2026-12-23）

- Qlib候选文件页显示manifest与zip的发布者SHA256/Xet hash；这些只是托管页声明，尚未下载或本地复算。
- 容器直链下载失败，本地Python网络请求报DNS解析失败；临时GitHub Actions中转没有run/artifact回执，已回滚临时workflow/job。
- 当前仍未下载Qlib/qtrade/GitHub Release二进制，未复算SHA、未验证schema/覆盖、未执行四股回放。详细记录见U14审计与E-39。


## U14后续闭环：QTrade与Qlib二进制实测下载、哈希和四股交叉核验（2026-12-23）

### QTrade（BaoStock来源候选）
- 通过研究分支Actions Runner下载2023—2026四个年度Parquet分片，逐个独立SHA256复算通过；总计4,156,680行。2023：1,070,124行/50,286,082字节；2024：1,070,124行/52,949,555字节；2025：1,074,546行/53,860,276字节；2026：941,886行/49,743,709字节。
- instrument_coverage 4,422行与formal_coverage 12行均下载并复算SHA通过。四个目标证券各覆盖2016-10-24至2026-11-20、2,449条日线；常山北明含9条停牌记录，其余三只为0；四只样本st_rows均为0。此表不等于已证明4,422只覆盖所有退市证券。
- 四个as_of截面各得到246个有效交易日的一年窗口；OHLCV/成交额/前收盘与第二源核验：大众交通、拓维信息、四川长虹由AKShare Eastmoney匹配；常山北明由AKShare Sina回退源匹配。均在设定容差内。
- QTrade明确historical_pit_certified=false且historical_available_at为空；只能做公共历史行情重建，不得证明历史系统当时已知/消费。license为research-and-evaluation，当前只限内部研究，不再分发。

### Qlib/Tushare（历史行情+PIT候选）
- 下载manifest 12,892,895字节及cn_data.zip 883,089,271字节；两者SHA256独立复算通过。Actions Run 51161591065 / Job 158008003286 SUCCESS。
- manifest：2010-01-04至2026-09-30、4,067个交易日；基础信息5,557只、日线5,490只、PIT 5,527只；44,572,513条PIT记录、163项季度指标；71,487个文件、解压后2,957,288,869字节。涨跌停数据14,080,289行，其中2,324行缺少上下限之一。
- 已按manifest逐项复算目标股票日线字段、日历、all.txt、st.txt、行业文件、stock_basic.csv、四只股票pit.data/pit.index及内部checksum。四个as_of日线与QTrade OHLC、成交量、成交额交叉匹配；Qlib成交量为手，按100股换算，成交额由VWAP×手数×100还原。
- Qlib四只目标股票在各自as_of均在历史all股票池、当日无ST区间；历史行业区间可查。PIT按Tushare ann_date和同日update_flag最大值保留修订，并按as_of过滤未来公告：600611最新可见公告2024-04-30/2024Q1；002261为2024-08-20/2024Q2；600839为2024-04-26/2024Q1；000158为2026-08-29/2026Q2。未来记录均按as_of排除。
- 重要边界：基础信息5,557只与日线5,490只、PIT 5,527只存在覆盖差异（67只基础信息与日线计数差），需继续逐日核验原因；本轮只对目标相关文件逐项复算文件级SHA，不宣称71,487个文件全部逐一校验。数据卡MIT标识不代表Tushare上游数据再分发权已独立确认；仅内部研究，不再分发。

### 初步价格结构观察（仅作历史特征输入，不是买卖结论）
| 股票/截面 | 一年区间位置 | 20日均成交额 / 前60日均值 | 20/60/120/240日收益 |
|---|---:|---:|---|
| 大众交通 2024-07-16 | 100.0% | 6.05倍 | +68.4% / +76.3% / +64.4% / +58.1% |
| 拓维信息 2024-08-23 | 12.8% | 0.77倍 | +4.5% / -8.1% / -27.4% / -24.6% |
| 四川长虹 2024-08-19 | 28.2% | 0.79倍 | +7.3% / -6.6% / -1.7% / +16.7% |
| 常山北明 2026-09-16 | 5.2% | 1.00倍 | -2.5% / -8.6% / -28.3% / -47.7% |

- Qlib涨跌停价显示前三个目标截面日最高价触及涨停价；常山北明截面日未触及涨停。成交额/量能只代表交易活跃度，不能替代U13真实资金净流入或筹码集中度。
- 小艺隔离单元/回放CI Run 51160709093：31/31通过。当前只完成公共历史行情/财务PIT样本重建与四股对账，完整全市场多单元盲测仍未执行；历史系统消费receipt缺失的单元标记NOT_PROVEN。


## U28历史覆盖回放与采样门审计（2026-12-23）

- Run 51163103113 / Job 158013236389 SUCCESS；QTrade 2022—2026五个年度分片5,226,804行，逐文件对照SHA256SUMS复算通过，25列schema通过。
- 用as-of及之前K线调用小艺现有U28函数，并按当日成交额重建top80；未来行情仅用于独立forward outcome标签，不参与信号输入。
- 600611：首次watch 2024-04-09提前98天、rank346；首次candidate 2024-05-09提前68天、rank839，top80漏扫；candidate后60日收益+243.4%。600839：2023-09-13提前341天watch、rank5，20/60日收益+42.8%/+18.4%，但最高分46未达candidate门槛。002261：2024-02-28提前177天candidate、rank55可采样，但其后120日收益-30.7%、240日+164.9%，路径有深回撤。000158：2025-09-05提前376天watch、rank279；2026-08-03提前44天candidate、rank824；as-of rank1192，top80漏扫，candidate后60日收益-20.7%。
- top80截面candidate数6/10/10/1，watch数30/35/34/17；取消top80、仅保留3,000万元门槛的宽扫描产生290—369个candidate、1,058—1,543个watch，噪声过大。
- 结论：保留active top80路径，新增研究方向为低位轮转扫描+U28私有持久观察池；不直接全量日扫，不下调生产阈值。需先做负样本和阈值敏感性测试。完整报告见 docs/self_learning/2026-12-23-u28-qtrade-universe-replay.md。
- 仅为QTrade覆盖4,422只证券的公共历史重建，不是全A完整数据，也不是小艺当时采集/消费或完整多单元盲测证明；QTrade PIT未认证，消费receipt缺失。



## 新增常山北明一年前截面（2025-12-23）

- Run 51163689959 / Job 158015259968 SUCCESS；在既有四个目标截面之外，新增2025-12-23全市场重建。QTrade覆盖池当日3,712只达到上市/可交易/已知非ST/成交额≥3,000万元条件；常山北明成交额排名772，不在Top 80。
- U28截至当日得分36、近60日仅1次事件、low_position=0.421、drawdown=-50.08%，状态`early_signal_incomplete`，不是候选。去掉Top80但保留3,000万元门槛后，1,822只完成历史分析、92个candidate、1,172个watch；常山北明仅为watch，排序828。
- 更早的2025-07-21曾出现candidate，成交额rank24可进入Top80；但后续20/60/120/240日收益约+4.4%/+2.1%/-10.1%/-49.9%，是失败候选。不能把“提前出现过一次信号”当成有效预判。
- 2025-12-23单日截面并未发现候选；2026-09-16截面则为score62.3、rank1192、Top80未扫描。以上均为QTrade公共历史重建，不是小艺当年消费回执。


## U28全市场事件队列原型与时间戳校验（2026-12-23）

- 研究分支新增全市场快照异动队列：私有SQLite保存5分钟slot快照、事件和待K线队列；同slot 20日基线，60个观测交易日统计；原始快照180天保留，事件历史持续留存；每轮最多额外复核10只K线，队列未处理完不丢弃。
- 原型门槛：amount≥3,000万元、同slot活动比≥1.6、日涨幅≥max(4%,0.55×涨停幅度)。它绕开top80排名门，但仍不能覆盖amount低于3,000万元或慢速无明显上涨的预布局。
- 补充时间完整性：ticktime统一成Asia/Shanghai完整ISO source_timestamp；检查collected_at≥source_timestamp；当前ST/*ST或当前状态/时间戳不可信时，不将旧事件重新发布到active_watchlist；历史事件保留。
- 新增2025-12-23常山北明基线：rank772、score36、非candidate；其2025-07-21曾rank24、candidate，但后续240根收益-49.9%、最大回撤约-50.2%，作为已采样假阳性负例。
- U28测试Run 51166371265 / Job 158024605523 SUCCESS，39/39。该实现仅研究分支，不改main/生产调度；下一步监控20日基线预热、队列积压和K线预算，再决定是否另加慢速低位轮转池。



## U28独立运行入口补充（2026-12-23，已合入main）

- ci/run_group.py新增prelayout独立组，仅运行u28_pre_layout；GROUPS[all]包含该组，但U28不加入intraday/daily/close/afterhours组。
- 新增10:25 UTC+8 schedule、watchdog在10:25—11:30窗口补跑、workflow_dispatch选项和tests/test_u28_independent_schedule.py。
- PR #33已于2026-12-23合入main（merge `86d47df146ef81477223b9bf4895bd4fd168828a`）；默认分支现包含独立10:25 schedule、prelayout组、watchdog补跑和workflow_dispatch。首次生产schedule回执仍待观察。



## U13/U14 Hugging Face数据候选并行审查（2026-12-23）

- U13新增ellendan/a-share-21候选：MIT卡片、9,782,068行、声明2021-2025-02-27、4.23GB；可见资金流字段含DDE、净流率、主动/被动特大/大/中单买卖、换手和股本市值。仅DOC_REVIEWED，未下载/验SHA/校准字段单位/定义；前复权、无可信available_at，不得当作真实主力资金。
- U14新增zcxi/suju候选：CC-BY-4.0；卡片8,327,981行/179MB，Viewer 34,420,746行/627MB；000001样本价格约3400疑似指数/代码命名空间冲突。标记REJECT_PENDING_RECONCILIATION，不进入回放。
- 另记录ellendan/a-share-21作为2021-2025-02辅助行情/状态源候选；不能覆盖2025-07和2026目标截面。
- 下一步只做小样本下载、SHA、schema、目标代码和独立源对账，不先下载全量4.23GB。


- U14新增ellendan/a-share-prices：页面声明10,946,343行、2.79GB、2005-01-04至2026-03-03、不复权价，含OHLCV/涨跌停价/成交额/股本市值；但主板范围、2025-04后缺ST/停牌标记且仅保留未停牌记录，不能替代全市场/完整交易状态。页面SHA仅为声明，未下载复算。


## U28独立自动观察推进状态（2026-12-23，已合入main）

- **定位**：U28仍为独立研究观察单元，不计入U01–U27正式生产单元；不改U03/U04/U06/U07评分，不进入其他单元组，不得影响其他单元。
- **独立入口**：上述`prelayout`独立组、工作日10:25（UTC+8）cron、watchdog 10:25–11:30补跑及workflow_dispatch入口已随PR #33合入main（merge `86d47df`）。
- **持久化路径**：U28自己的`data/units/u28_pre_layout/state.sqlite`；`ci/snapshot.py`会复制各单元`state.sqlite`到`runtime-data`快照，明确排除`state.test.sqlite`。新增测试验证U28状态文件会被纳入快照且测试库/U08私有目录不被复制。
- **已验证**：调度隔离CI Run 51176304162 / Job 158058869042 SUCCESS，42/42；最新研究测试Run 51177883147 / Job 158064383853 SUCCESS。
- **尚未验证**：默认分支已启用schedule配置，但尚无首次U28 schedule生产run回执；真实market_all新鲜度、U28私有SQLite跨workflow回读、20日同时间槽基线预热、队列积压与连续运行稳定性仍待验收。不得把“定时配置已合入”写成“连续观察已验收”。
- **下一步**：首次工作日10:25自动触发后核对run/job日志、U28状态库快照与下一轮restore回读；检查market_all日期/采集时间、20日同槽基线预热和pending队列；不要求用户每天手动启动。
- **本轮推进（2026-12-23）**：发现watchdog原先只要存在`prelayout`组回执就认定已运行，可能把`insufficient_data`、过期`market_all`或全市场快照零写入误判为完成；且watchdog自己补跑成功后没有把结果计入`prelayout`完成记录。已在PR #36修复并于2026-12-23合入main（merge `9ff5ccbf5356409793c6a175527f9837e1e4513f`）：必须核验U28单元success、`fact_date`为当日、`broad_path_status`为ready/warming_up且`broad_snapshot_rows_written>0`；watchdog补跑成功也会登记为完成，避免重复跑。新增4项回归测试；Actions Run 51187464230 / Job 158097616416 SUCCESS，49/49通过。生产schedule及跨workflow状态恢复仍待验收。

- U28运行状态快照隔离回归补充：新增`test_u28_private_state_is_in_runtime_snapshot_but_test_and_u08_data_are_not`，验证U28生产`state.sqlite`与config进入runtime-data打包、`state.test.sqlite`不进入、U08私有持仓目录排除。Actions Run 51185141916 / Job 158089565169 SUCCESS。该项是打包逻辑测试，不等于已发生真实U28生产跨workflow回读。


## U28启用与合并回执（2026-12-23）

- 用户已明确授权合并并启用。PR #33由Draft转Ready后，发现main新增`tests/test_pre_layout_signal.py`造成同路径冲突；以main最新HEAD为父提交重建研究分支快照，合并双方时间戳/ST回归测试。
- 第一次合并CI暴露测试方法缩进错误，已按日志修复；最终Actions Run 51186030183 / Job 158092647739 SUCCESS、Run 51186040815 / Job 158092682219 SUCCESS，均45/45。
- PR #33 squash merge成功，merge commit `86d47df146ef81477223b9bf4895bd4fd168828a`；main现已包含U28独立组、10:25 cron、watchdog、dispatch和状态快照规则。
- PR #36经用户授权转Ready并squash merge成功，merge commit `9ff5ccbf5356409793c6a175527f9837e1e4513f`；main已包含当日有效全市场快照写入判定、补跑成功回执去重及4项回归测试。
- 当前仍待首次schedule生产运行回执及跨workflow SQLite回读；不得将CI 45/45等同于生产连续运行验收。

## U28观察箱与推荐箱增强（2026-12-23，已合并main）

- 保留U28原有Top80量价路径、全市场快照事件队列、私有SQLite表及定时入口，不改其他单元评分和调度。
- `watch`观察箱新增接收全市场快照的先行异动线索，即使尚未完成K线评分也先以未评分观察项留痕；原有`candidate`仍作为中间候选层。
- 新增`recommend`推荐箱：仅从已满足U28候选条件的项目中，按独立可配置阈值（默认62分）筛出本单元优先复核对象；每条记录附带推荐范围、证据、风险和失效条件。该推荐仅代表U28内部优先跟踪/补证，不代表跨单元确认或买入信号。
- 新增回归测试覆盖：快照先行线索进入观察箱、候选达到推荐阈值进入推荐箱、低于阈值不进入推荐箱。PR #37 Actions Run 51193429043 / Job 158118047391 SUCCESS；PR #37已于2026-12-23 squash merge main，merge commit `bd8abb5f8f6e4a0f39440856b64022f243cc6ba9`。生产真实观察、首次schedule回执及跨workflow SQLite恢复仍待验收。

## 十二-J. 独立PIT回测机制基础建设（2026-12-23）

- **定位**：小艺自学习研究路径中的独立回测机制，不注册U29，不加入U01–U28调度；U26未来只消费带证据等级的回测回执，不自动改写生产策略。
- **新代码**：`research/pit_backtest/engine.py`新增EvidenceRecord、StrategyVersion、OutcomeLabel、PITBacktestEngine；实现STRICT_ARCHIVED/PUBLIC_RECONSTRUCTION/PROXY_RECONSTRUCTION数据分级、历史代码/当前规则反事实区分、证据时间和哈希校验、未来标签隔离、策略回调网络阻断、manifest与输出SHA。
- **ReplayContext纠偏**：`core/replay.py`禁止`require_collected_by_asof=False`绕过；不再用`source_timestamp`替代`source_available_at`；naive时间戳不再自动补+08:00；回执不把“归档检查”夸大为“单元已消费证明”。
- **新增测试**：`tests/test_pit_backtest_engine.py`覆盖数据模式、事后采集、未知/未来可用时间、未来代码、date_only代理、标签时序、值哈希、重复版本、manifest篡改和网络阻断；`tests/test_replay_context.py`增加旧绕过口和时间回退回归。
- **当前验证状态**：workflow `PIT backtest mechanism CI`已创建，等待Actions针对本分支精确HEAD运行；在读取run/job/测试数量前不报通过。
- **明确未完成**：U01/U03/U06单元适配、点时全市场universe/退市/ST/历史板块成员、公告/舆情/资金多源时间线、成本与涨跌停成交模型、purged walk-forward和样本外评估。
- **前轮结果降级**：QTrade七股Run 51196297580只保留为事后探索；因当时使用`require_collected_by_asof=False`、人为把历史日期15:00写成source_available_at、使用2026代码基线且缺完整点时universe，不能称严格盲测/历史系统能力证明。详见E-66与机制说明。

### 十二-J验证回执补充（2026-12-23）

- PIT机制已升级v0.2：增加`source_published_at`与`UniverseSnapshot`，覆盖来源发布时间先后、点时universe、退市证券纳入及完整市场声明门槛。
- **精确验证**：Actions Run `51198119093` / Job `158134024822`，测试SHA `46be16af8f54d39256fba85d3ae5020a3c519aca`，SUCCESS，41/41：PIT引擎25、ReplayContext 11、同步多单元回放2、证据时间完整性3。
- 代码当前仅在研究分支`gpt/pit-backtest-mechanism-20261223`，未合并main；未改生产策略或调度。U01/U03/U06自动适配、真实历史数据入库和walk-forward仍待推进。

### 十二-J. PIT回测机制v0.3：现有小艺单元适配与虚拟时钟

- 新增`research/pit_backtest/xiaoyi_adapter.py`：对manifest SHA、实际运行代码SHA和单元参数SHA进行一致性校验；把通过证据门的事实/来源fixture映射到ReplayContext，调用现有UnitBase。
- 适配器只允许`mode=test`，不写生产`state.sqlite`，不发布shared_pool；每个单元仍保留自己的测试状态库与回执。
- ReplayContext增加显式public_reconstruction/proxy_reconstruction模式：事后采集可用于公开历史反事实，但必须有可核验source_available_at及来源依据；每条消费记录明确标记实际历史单元消费未获证明。
- 修复历史运行时钟：回放中的策略时间、观察箱event_time固定到as_of；workflow started/finished仍是实际运行时间。单元阶段判断按as_of，不再依赖今天运行时刻。
- **精确CI**：Run `51198956970` / Job `158136804924`，tested SHA `d6b2ab828412c2c39b1f1c1ed387dc320f50a7bc` SUCCESS，47/47（PIT引擎25、ReplayContext 15、同步回放2、证据完整性3、UnitBase适配器2）。
- **尚未完成**：U03/U06真实历史输入包与K线fixture接入、点时全市场universe/退市ST/历史板块成员、U10/U11公告舆情、U13资金序列、U26 OutcomeLabel账本迁移、成本和样本外walk-forward。通用适配器通过fixture验证，不等于真实七股盲测完成。

### 十二-J. PIT回测机制v0.4：U26只消费合格OutcomeLabel

- 新增`research/pit_backtest/outcome_ledger.py`：未来标签独立追加账本，校验case_id、信号/结果/标签可用时间，label_id与record_sha256双哈希，重复写入幂等，冲突版本显式返回。
- U26已移除最新新浪K线回拉推算历史收益；只从OutcomeLabel账本读取成熟标签，并要求case_id、symbol、signal_as_of与推荐记录published_at一致。无标签或未成熟保持pending，后续可重复检查。
- U26只有`evidence_level=validated_pit_outcome`的success/fail才视为终态；旧版本无证据等级的成功/失败不再信任。
- 测试/生产状态隔离：`cases.test.jsonl`与`pit_outcomes.test.jsonl`独立于生产文件。新pool输出published_at带Asia/Shanghai时区；旧无时区记录不猜时区，保持pending。
- **精确CI**：Run `51199828043` / Job `158139771735`，tested SHA `d849e749c9e6a4982437313abec764ee020b4709` SUCCESS，53/53（PIT引擎25、ReplayContext 15、同步回放2、证据完整性3、UnitBase适配器2、U26/OutcomeLabel 6）。
- **仍未完成**：真实OutcomeLabel自动生成/写入生产账本、历史推荐published_at回补、U03/U06严格归档/公开可用时间历史数据回放、完整点时universe/退市/板块/资金/公告数据、交易成本和样本外walk-forward。U26目前是安全消费端，账本没有数据时不会编造学习结果。


## 十二-J. 七股T-20至T+20 U03/U06逐日代理回放（修订：延迟入场标签，2026-12-23）

- **回放范围**：大众交通600611（2024-07-16）、四川长虹600839（2024-08-19）、拓维信息002261（2024-08-23）、常山北明000158（2024-09-18）、日出东方603366（2024-11-20）、葫芦娃605199（2024-11-26）、九阳股份002242（2025-11-13）；每只股票锚点前后各20个交易日，共287个股票—交易日样本、170个唯一数据日。
- **数据与运行**：QTrade 2022—2026五个年度分片5,226,804行，SHA逐文件校验，覆盖4,422只证券；修订后Run 51208775853 / Job 158169875192 SUCCESS；代码SHA 0669108a084e3bce24cf14f14cc78cec048a1b8e；U03/U06各170次mode=test运行全部success；artifact 17611770304（含回放报告与proxy_outcome_labels.jsonl）。
- **时间纪律**：QTrade声明historical_pit_certified=false且historical_available_at=null；170个截面全部PROXY_RECONSTRUCTION，STRICT_ARCHIVED=0、PUBLIC_RECONSTRUCTION=0。每个数据日D的收盘数据仅按显式假设在下一交易日09:30可用，策略as_of为下一交易日09:35。信号日收盘价早于决策时点，旧版前向收益因此按E-98降级为retrospective，不作为可执行收益。
- **修订后的入场/标签规则**：缺少09:35分钟成交价时，以决策所在交易日收盘价作为延迟入场代理；T+1/T+3/T+5/T+10/T+20从入场后的下一交易日收盘开始计算；label_available_at为结果结束后下一交易日09:30。它不是实际09:35成交价，实际入场仍需分钟数据。
- **OutcomeLabel代理面板**：共1,435条PROXY_RECONSTRUCTION标签，T+1/T+3/T+5/T+10/T+20各287条；PIT时间验证1,435 accepted、0 rejected；evaluation_as_of=2026-11-20T23:59:59+08:00。标签只写独立artifact，不写validated OutcomeLabel ledger，不进入U26学习。
- **锚点结果**（延迟收盘入场代理；百分比，不含成本/滑点）：

| 股票 | 锚点数据日 | U03金额门排名/结果 | U06硬门排名 | T+3 | T+5 | T+10 | T+20 |
|---|---|---|---:|---:|---:|---:|---:|
| 大众交通 | 2024-07-16 | 23 / recommend 77.1 | 10 | +25.82% | +45.70% | +103.48% | +91.60% |
| 四川长虹 | 2024-08-19 | 11 / raw 66.0 | 15 | +4.13% | +2.07% | +9.30% | +1.45% |
| 拓维信息 | 2024-08-23 | 22 / raw 59.5 | 20 | -0.27% | -1.06% | +0.62% | +28.27% |
| 常山北明 | 2024-09-18 | 2 / watch 59.7 | 14 | +12.38% | +26.41% | +75.03% | +159.37% |
| 日出东方 | 2024-11-20 | 57 / recommend 80.0 | 74（未进Top40） | +27.62% | +51.49% | +32.82% | +18.21% |
| 葫芦娃 | 2024-11-26 | 274 / 未进U03扫描框 | 39 | +33.10% | +61.08% | +22.02% | -0.13% |
| 九阳股份 | 2025-11-13 | 606 / 未进U03扫描框 | 35 | -11.42% | -15.61% | -14.13% | -15.20% |

- **T+20波动区间**：MFE/MAE分别为大众交通+129.92%/-4.71%，四川长虹+9.50%/-5.99%，拓维信息+34.81%/-5.57%，常山北明+176.36%/+2.76%，日出东方+75.82%/+0.23%，葫芦娃+61.08%/-1.92%，九阳股份+3.94%/-16.43%。
- **结果解释边界**：这是七只目标股、当前规则反事实、QTrade代理日线下的价格路径观察，不是组合净值或策略胜率；未计交易成本、滑点、涨跌停可成交、停牌、仓位与止损；U06缺历史换手率/流通市值，故只报告硬门排名，不解释分数；U03成交额排名不是主力净流入或真实资金承接。
- **旧结果处理**：Run 51202798407的单元运行回执仍可作为历史代码运行证据，但其以D日收盘价入场的前向收益数字已被本次延迟入场结果替代；错误原因与修复见ERRORS E-98。首轮sqlite3.Row中断仍见E-93。
- **分支边界**：仅研究分支与PR #38 Draft；未合并main、未修改生产状态库、shared_pool、schedule或真实交易行为。

## 二十三、2026-12-23 PIT机制与七股多单元回测同步进展

- **当前工作分支**：gpt/pit-backtest-mechanism-20261223；本轮多单元回放所用代码SHA 310c10567e5b688f700c86f0913e3fb48bd2f36d（后续提交仅同步文档与PR说明）。
- **PR #38**：Draft/open/未合并；main未变更；没有修改生产schedule、生产state.sqlite或shared_pool。
- **旧七股回测结论已纠正**：Run 51196297580因事后采集、伪造15:00可用时间、当前代码回放历史等问题，降级为RETROSPECTIVE_EXPLORATION_ONLY，登记ERRORS.md E-66；不得引用为盲测成绩。
- **PIT基础机制**：STRICT_ARCHIVED/PUBLIC_RECONSTRUCTION/PROXY_RECONSTRUCTION；historical_code/current_rules_counterfactual；来源发布时间、可用时间、采集时间、单元实际消费receipt分离；OutcomeLabel独立追加账本、未来标签不可见、U26只消费证据标签。
- **U03/U06回放**：七股T-20至T+20，170个唯一as_of截面，修订后Run 51208775853 SUCCESS；生成1,435条延迟入场代理OutcomeLabel（五个期限各287条，时间验证全通过），但不进入正式学习账本。使用QTrade 4,422只覆盖集代理数据，不是完整A股历史股票池，也不证明历史系统当时已采集。
- **U10/U11/U12/U13多单元回放**：七股7个锚点+605199盘后追踪，共8个as_of切片、32次独立mode=test运行；最新复核Run 51209933444 SUCCESS；每切片7/7目标代码齐全；9/9未来证据排除检查通过；artifact 17611341870。
- **单元partial是正确降级**：U10部分公告原文缺失；U11缺历史板块成员/社媒快照，只存无分数题材证据；U12历史nmc/PE/PB缺失；U13分钟/完整资金序列缺失，历史点观察不混入排名。
- **未来数据隔离样例**：葫芦娃11/30风险公告、12/02 09:32题材复盘、12/02 09:32资金流估算均未回填11/27锚点；只在12/02 09:35追踪时可见。其3/5/10日供应商估算分别8312.96/15150.41/14706.95万元，20日缺失。日出东方未知发布时间龙虎榜排除；超充主题/公司反证在11/21 09:35可用；九阳11/14 17:32龙虎榜不进入11/14 09:35截面。
- **验证**：PIT CI Run 51209768053 SUCCESS（68项分组测试）；U28 isolated tests Run 51209768209 SUCCESS（107/107）；时间完整性Run 51206029385 SUCCESS；多单元Run 51207116237 SUCCESS。
- **尚未完成**：STRICT_ARCHIVED/PUBLIC_RECONSTRUCTION来源下的正式OutcomeLabel自动生成与账本回写、实际09:35分钟成交价、U01历史板块成员、U11社媒原始首发、U13全七股连续3/5/10/20日资金序列、U14完整点时股票池和严格归档行情、U28新增三只股票历史观察、交易成本/滑点/涨跌停成交、purged walk-forward及最终留出集。
- **下一步**：补实际09:35分钟价格与严格/公开证据级OutcomeLabel来源，再接U01/U14历史点时输入；逐步扩大样本；保持所有研究回放只写test state，不改生产调度。


## Qlib七股第二数据集价格路径交叉核验（2026-12-23）

- **导出分支**：gpt/qlib-seven-stock-export-20261223；最新Run 51220086566 SUCCESS；Artifact 17616250194；7只目标股×42根交易日（T-20至T+21）=294根。
- **数据完整性**：Qlib manifest/archive SHA校验通过；archive 883,089,271字节，SHA256 50d6fbb35634eb858f0e665e4811cbcbdcaccfba1d1e0084e8b7227deae17757。导出JSON SHA256 1b6a52142e5e28e033fe0cbcace90447ce1eacfdbdd4476392b3ce226683d26d。
- **交叉结果**：对比QTrade七股回放Run 51208775853 / Artifact 17611770304，T+1/T+3/T+5/T+10/T+20共35组，收盘收益、MFE、MAE在两位小数精度全部一致；3个重叠锚点的OHLC、成交量、成交额、前收盘核验均匹配。
- **关键窗口修正**：首轮41根窗口不足以验证延迟入场后的T+20；已改为T-20至T+21共42根并加硬断言。首轮Artifact 17616180553不用于T+20；最新42根Artifact才可用于T+20复核。根因与修复见E-64。
- **解释边界**：这是历史价格路径跨数据集一致性，不证明上游来源完全独立，也不证明小艺当时已采集/消费。Qlib源可用时间未知，所有记录仍为PROXY_RECONSTRUCTION；导出只含七只目标股窗口，不替代4,422只覆盖集全市场扫描，也不证明策略有效。
- **下一步**：将42根Qlib输入作为第二价格源，接入PIT OutcomeLabel比较/复算流程；之后再评估U03/U06目标行情fixture一致性。Qlib PIT财务摘要在修订顺序/update semantics完成审计前，不进入U12评分。


## U06换手率字段缺口复核（2026-12-23）

- Qlib最新导出Run 51220692028 / Artifact 17616346297；七股42根K线完整，circ_mv/total_mv可用。
- 可选turnover_rate、turnover_rate_f、float_share、free_share四字段在7/7目标股全部缺失。官方Tushare daily_basic字段定义与单位已核对，但当前Qlib归档未包含这些字段。
- U06仍不报告完整评分；circ_mv可按万元口径提供nmc代理，但不能据此推导换手率。缺口与处理见ERRORS E-65。
- 下一步：独立查验带历史turnover_rate与float_share的公开来源，再按source_available_at和as_of分级；未完成前不填0、不冒充完整。


## 七股AkShare换手率与Qlib市值字段补齐（2026-12-23）

- AkShare/Eastmoney历史日线Run 51222117371 SUCCESS，Artifact 17616512749；7只目标股×42根=294根，换手率294/294非空。
- Qlib/AkShare七股42根日期全部对齐；OHLC、成交量（原始量×100）、成交额全部匹配；与QTrade的T+1/T+3/T+5/T+10/T+20共35组收益/MFE/MAE全部在两位小数后匹配。
- 七股锚点换手率：大众交通27.11%、拓维信息9.22%、四川长虹7.60%、常山北明22.20%、日出东方21.87%、葫芦娃3.67%、九阳股份3.85%；Qlib circ_mv可提供万元口径nmc。
- 002467 12-21 AkShare换手率38.04% vs U13记录38.04068%，成交额差0.03元，涨幅6.47% vs 6.468%。
- **U06边界**：目前只有7只目标股补齐turnover+nmc，不能重算全市场U06分数/排名；下一步先做target-only partial诊断，再评估U14增加Eastmoney历史turnover可选来源。见E-69。


## U06七股条件评分诊断（2026-12-23）

- 运行：U06 target-only conditional diagnostic Run 51222872409 SUCCESS；Artifact 17616557279；JSON SHA256 2f689d47330a0143c46348e6876c814b3418f1bd64c932f9737822e5cea61942。
- 方法：先使用QTrade 4,422证券代理全市场硬门排名，只有rank<=40目标才进入U06评分；随后调用实际U06DemonRadar.analyze（mode=test，直接函数调用，不执行UnitBase.run、不写state.sqlite/state.test.sqlite/shared_pool）。评分字段来自AkShare换手率与Qlib circ_mv。
- 结果（条件重建分数，不是历史实际运行回执）：

| 股票 | 全市场硬门排名 | 条件分数 | U06箱体 |
|---|---:|---:|---|
| 大众交通 | 10 | 79.9 | recommend |
| 拓维信息 | 20 | 49.6 | watch |
| 四川长虹 | 15 | 47.1 | watch |
| 常山北明 | 14 | 71.6 | recommend |
| 日出东方 | 74 | 未评分（未进Top40） | — |
| 葫芦娃 | 39 | 43.0 | watch |
| 九阳股份 | 35 | 39.7 | pending |

- **解释边界**：6只通过QTrade代理全市场Top40门，获得U06条件分数；日出东方虽在单股隔离假设下可得到高分，但全市场硬门排名74，真实全市场流程不会评分，故正确排除。该分数调用了实际U06 analyze方法，但没有UnitBase完整运行，也不是全市场分数排序；所有数据仍为PROXY_RECONSTRUCTION。
- 首轮忽略Top40上游门的孤立分数已按E-71降级，不引用其日出东方recommend结果。


## 2026-12-23 U28接入共享PIT回测适配器（首个真实单元联通）

- 新增 `tests/test_u28_pit_adapter.py`：使用真实 `U28PreLayout`，通过 `PITBacktestEngine.prepare` 生成点时manifest，再由 `run_unit_with_pit` 调用 `mode=test`。
- 合成输入只提供as_of前可用的 `market_all`，设置 `max_scan=0`、`broad_kline_budget=0`，确保本测试验证公共快照历史与U28私有test store，不触发日K网络请求。
- 验证：PIT push Run 51228466088 SUCCESS；PR validation Run 51228472695 SUCCESS；U28 isolated Run 51228472701 SUCCESS，108/108。
- 首轮Run 51228373882失败根因是测试替身的 `unit_dir` 只返回路径、未创建目录，SQLite无法打开；已在测试夹具创建目录后修复。不是U28生产代码故障。
- 边界：只证明合成PIT输入到U28现有分析入口可运行、test状态隔离和回放时钟/网络边界；不证明历史真实发现、全市场历史证据完整、策略有效或生产schedule稳定。
- 新增U05市场生态、U06妖股雷达的共享adapter独立回归：两者分别以自己的UnitBase(mode=test)、同一as_of公共market_all事实、独立manifest/参数SHA执行；PIT Run 51229044135 SUCCESS，PR Run 51229051618 SUCCESS，U28 isolated suite Run 51229051537 SUCCESS（109/109）。
- 新增U01龙头、U02补涨龙、U03老龙头的真实UnitBase PIT adapter回归：U01/U02通过板块成员与K线source fixture，U03通过历史K线source fixture；与U05/U06/U28合计6个业务单元已有adapter合成接入测试。PIT Run 51229571944 SUCCESS；PR Run 51229579144 SUCCESS；U28 isolated Run 51229579179 SUCCESS（111/111）。
- **状态更新（2026-12-23）**：U03/U06七股代理回放脚本与U10–U13多单元锚点回放脚本均已改走逐单元manifest adapter；U10–U13锚点workflow Run 51231598054 SUCCESS。U03/U06代理回放仍待Run 51231598152完成。下一步补U04/U07各自PIT adapter历史输入，并扩展U28多阶段历史证据与盲测。

### 2026-12-23 多AI反馈入口与PIT U26协调（PR #38，未合入main）

- 与PR #39同步新增 `core/ai_feedback.py`、`tests/test_ai_feedback.py`，并在本分支PIT版U26保留同一 `submit_ai_feedback()` / `read_ai_feedback()` 私有入口，避免后续PIT标签升级时丢失多AI意见入口。
- U26的PIT OutcomeLabel消费逻辑与AI反馈账本职责分离：反馈不进入标签特征、不自动形成胜负标签、不改变各单元判断。
- 本分支PIT CI与U28 isolated tests已验证：Run 51231608004 / 51231607888（SHA 22e3c320...）SUCCESS；随后更高HEAD Run 51231634817 / 51231634909（SHA 52904725...）SUCCESS。PR #38与#39的U26/PROGRESS存在文件重叠，后续集成必须内容级合并，不可整文件覆盖。


### 2026-12-23 U03/U06七股回放入口迁移（PR #38，未合入main）

- `scripts/replay_seven_stock_pit_proxy.py` 已将U03/U06执行从脚本直接构造 `ReplayContext` 改为逐单元 `EvidenceRecord → PITBacktestEngine.prepare → run_unit_with_pit`；每个单元使用自己的参数哈希与manifest，保留 `PROXY_RECONSTRUCTION` / `current_rules_counterfactual` 标记。
- U03的K线fixture也进入该单元manifest证据清单；U06不伪造不存在的K线fixture。结果报告新增各单元manifest SHA。
- 验证：U03/U06七股代理回放Run `51231598152` SUCCESS；170个唯一as_of、U03/U06各170次mode=test执行全部success；产物Artifact `17620486512`（含报告与1,435条proxy OutcomeLabel）。所有数据仍为PROXY_RECONSTRUCTION，不是严格归档盲测。
- `scripts/replay_seven_stock_multiunit_anchor.py` 中U10–U13也已改为逐单元manifest adapter，证据按各自历史fact分项冻结；首次入口CI暴露换行转义错误E-72，已修复并等待修复后精确HEAD的锚点回放回执。

- E-72记录：U10–U13锚点脚本首轮PIT adapter迁移的字面量换行转义错误；修复提交 `4b59914af7d329627a327a27003e4b6960c6b517`；后续U10–U13锚点回放Run `51231598054` SUCCESS。

- E-73记录：U03/U06与U10–U13的PIT adapter首次迁移因重新生成fact_id/collected_at而被正确拒绝；已修复为沿用原始fact元数据（U03/U06提交 `458252c8bda6c5f03e0572ac02c8d71889e02a94`；U10–U13提交 `8c439c728b702de9af173d0fde067fabe2c2a490`），U10–U13锚点回放Run `51231598054` SUCCESS；U03/U06代理回放Run `51231598152` SUCCESS。

- U26反馈账本追加校验：`content_sha256`作为存储元数据由系统生成；test模式使用独立 `ai_feedback.test.jsonl`，不污染正式反馈文件。新增回归测试覆盖读回后幂等重提及test/normal文件隔离。
- E-74记录：U03/U06迁移后报告仍引用旧 `u03_ctx`；已改从PIT adapter回执读取网络边界并记录manifest SHA，修复提交 `22e3c3203416e33e6432aa68a812064deb2cea04`；U10–U13锚点回放Run `51231598054` SUCCESS，U03/U06代理回放Run `51231598152` SUCCESS。


### 2026-12-23 U28跨单元PIT研究入口（PR #38，未合入main）

- U28新增 `run_cross_unit_pit_study()`：允许U28在mode=test下指定任意其他mode=test单元，按目标单元自己的manifest/代码SHA/参数SHA调用统一PIT adapter；只传递manifest批准的公共证据，不读取目标单元私有数据库。
- 每次研究在U28自己的 `cross_unit_studies.test.jsonl` 追加记录（研究ID、目标单元、as_of、manifest SHA、状态、run_id、错误）；单个目标单元失败留下记录并返回，不阻断后续目标。
- 回归覆盖U28分别研究U05/U06、故意制造一个代码SHA错误后仍能继续研究U06、JSONL多行追加/回读和目标单元状态隔离。
- 精确HEAD `1c29514fa8a980f932adbcc8973783f102127124`：U28 isolated tests Run `51232917695` SUCCESS（116 tests）；PIT CI Run `51232917719` SUCCESS。E-75已关闭。
- 边界：这是研究入口，不是中央调度/评分/否决器；当前仅test模式可调用，不写生产状态，不自动改写U05/U06结论。


### 2026-12-23 多AI逐单元选股研究池补充（PR #38）

- 与PR #39同步：U26私有统一研究池按unit_id保存其他AI按U01–U28相同小单元逻辑产生的独立选股研究输出；每条记录包含unit_run_id/as_of/模型策略版本/selection_output/evidence。
- 研究池与shared_pool公共输入、PIT OutcomeLabel账本、业务单元私有状态及用户推荐池分离；AI不得向用户做买卖推荐，不投票、不融合、不覆盖单元判断。
- 外部AI自动读取shared_pool、逐单元运行调度、结果自动采集和差异/OutcomeLabel分析尚未接通。

### 2026-12-23 外部多AI逐单元研究池（PR #38，未合入main）

- 与PR #39同步：外部AI只读授权shared_pool公共事实，按小艺适用选股单元逻辑逐单元独立分析，不向用户做推荐；研究输出由U26统一multi_ai_selection_pool按unit_id索引，不写shared_pool、不覆盖单元私有判断。
- 记录契约要求unit_id、unit_run_id、strategy_version、as_of、submitted_at、output_scope=unit_research_only、selection_output；拒绝非空user_recommendation；保留原始意见、候选、多空理由、证据引用与fact_ids。
- 外部AI只读接入、自动运行编排、自动采集、逐单元对照报表及OutcomeLabel联动尚未接通。

### 2026-12-23 多AI逐单元研究池最终测试回执

- 当前实现：`core/ai_feedback.py`按unit_id存储/筛选AI逐单元研究输出；校验provider/model/model_version、unit_id、unit_run_id、strategy_version、as_of、submitted_at、selection_output、output_scope；拒绝面向用户的recommendations/buy/sell/order指令；内容SHA回读校验、重复幂等、冲突拒绝。
- U26统一池路径：`multi_ai_selection_pool.jsonl`；test模式隔离 `multi_ai_selection_pool.test.jsonl`。PR #39测试Run `51235486716` SUCCESS；PR #38 unit tests Run `51235510492` SUCCESS、PIT CI Run `51235510495` SUCCESS。
- 这仅验证存储、隔离、筛选和完整性；外部AI读取shared_pool的授权连接、逐单元逻辑执行、自动采集，以及U23–U26同as_of差异/漏选/OutcomeLabel比较仍未接通。


## E-101 OutcomeLedger追加去重完整性修复（2026-12-23）

- 已修复追加时只信任已有label_id、不校验label_id/record_sha256的问题；新增fail-closed验证和fcntl排他锁。
- 精确HEAD `d732cd7e035eb6619b1eadd3d21699fdc8ebf6db`：PIT 73项、U28/unit-tests 117项均SUCCESS。
