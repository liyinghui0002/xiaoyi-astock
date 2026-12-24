# 小艺选股做T · 进度一览表（实时更新）

> **更新约定**：每完成一个大框架 / 一个单元 / 一次架构级修复，本表立即更新并推送 GitHub。
> 最后更新：2026-12-24 17:50（北京时间）｜版本：v2.1.2 + M11轻量治理观测分支候选（未合并）

---

## 一、总体状态

- **仓库**：公共仓库 `xiaoyi-astock`（私有运行额度受限，改用公共仓库协作中转）
- **重建依据**：《A股选股＋做T联合系统｜纯业务构思大蓝图》（见 `docs/blueprint.md`）
- **架构阶段**：✅ v2 公共基座 + 共享信息数据池契约建成，示范单元跑通
- **单元进度**：U01–U27为正式单元；U28为独立研究观察单元（不计入正式27单元生产调度）——今日（12-23）schedule 全天大面积丢失，全部计划组由 11:16 watchdog 补跑一次覆盖（Run 51236032767）；午后盘中组缺失已由手动 dispatch watchdog 补跑（Run 51265375568）；watchdog 已加密为每小时三次（E-54），下交易日验证恢复情况。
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
| M11 轻量协调与治理观测层（G1/G2/G3最小闭环） | 🟡 分支实现候选 | 2026-12-24 | PR #69只读manifest/receipt/fact治理摘要，PR #70补fact_id/version与consumed_facts；#69最新代码HEAD 9214547精确CI 58/58成功，#70 HEAD ddeebdc 60/60成功；均Ready未合并，生产观测待合并后验收 |

## 三、27个正式单元 + U28研究单元状态表

| 编号 | unit_id | 名称 | 状态 | 备注 |
|---|---|---|---|---|
| U01 | u01_leader | 龙头选股策略 | ✅ v2 完成 | |
| U02 | u02_second_leader | 补涨龙/替补龙策略 | ✅ v2 完成 | |
| U03 | u03_old_leader | 老龙头复活策略 | ✅ v2 完成 | |
| U04 | u04_ambush | 潜伏机会策略 | ✅ v2 完成 | |
| U05 | u05_ecosystem | 市场生态策略 | ✅ v2 完成 | 只读共享池 facts，结论已入池 |
| U06 | u06_demon_radar | 妖股情报雷达 | ✅ v2 完成 | |
| U07 | u07_omission_scan | 遗漏对照体/曲线美扫描 | ✅ v2 完成 | |
| U08 | u08_position_t | Position-T 持仓做T | ✅ v2 完成 | 持仓为私有数据，不发布到池 |
| U09 | u09_candidate_t | Candidate-T 非持仓做T | ✅ v2 完成 | 候选来源=池中各单元公开输出 |
| U10 | u10_announcement | 公告/公司事件/政策情报 | ✅ v2 完成 | 新浪公告源已验证可用 |
| U11 | u11_theme_sentiment | 题材/产业链/社会舆情 | ✅ v2 完成 | 板块热度可用；社媒待补源 |
| U12 | u12_risk_profile | 公司历史与风险档案 | ✅ v2 完成 | |
| U13 | u13_fund_flow | 资金行为与市场资金数据 | 🧪 历史源候选审查 | 新发现ellendan/a-share-21：2021-2025-02、9.78M行、含DDE/主动被动大中单字段；仅页面审查，未下载/验哈希/核字段口径；不得视为真实主力净流 |
| U14 | u14_market_feed | 公共行情采集与快照 | 🧪 候选扩展审查 | QTrade/Qlib已有研究级核验；新增ellendan/a-share-prices不复权主板日线候选（2005-2026-03，SHA待复算，缺ST/停牌）；ellendan/a-share-21资金字段候选；zcxi/suju冲突隔离；历史runtime facts/消费receipt仍缺 |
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
| U26 | u26_self_learning | 自我学习与案例知识 | ✅ v2 完成 | |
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


## 跨系统进度同步检查点｜2026-12-23 12:28 Asia/Shanghai｜SYNC-20261223-1228

> 本节将小艺A股业务进度与GPT全局自我学习系统对齐到同一审计时间点；两系统职责仍独立。这里同步的是事实、依赖、学习方法和未完成边界，不把两个系统的完成率强行写成相同。

### 本轮核对基准
- 小艺仓：liyinghui0002/xiaoyi-astock，默认分支最新可见提交 791feb9f3d461cf4f81526242fc7b384a019b030（2026-12-23 11:44:50Z；撤回误放到默认分支的U26 workflow/test文件）。本表写入前Blob SHA：cd7ec0a43798e9015f8f6083f357b404d0aa2200。
- GPT自我学习权威仓：liyinghui0002/ai-cloud-workstation，默认分支最新可见提交 9ca4fc9de93798ee60ea97a585acd48b043cc1d2（2026-12-22 06:10:05Z）；全局自我学习索引写入前Blob SHA：cdf19e3153e2ea15e5f7894a2895883273fdea71。
- 小艺main在12月23日继续推进；GPT自我学习main停留在12月22日，最新实践/实现内容主要仍在Draft PR中。此前两边没有在同一时间点完成状态交叉回写，构成进度板滞后，不代表两个系统的业务进展应当相同。

### 小艺当前真实状态（按main与在途PR分层）
- main已有：U01–U27正式单元框架；U28独立研究观察已合入；U28观察/候选/推荐箱增强已合入（commit bd8abb5f8f6e4a0f39440856b64022f243cc6ba9）；U28 schedule首次生产运行和跨workflow状态回读仍待验收。
- 在途重点：PR #42主线恢复/独立单元优化父线；PR #39大蓝图扩展；PR #51 U13/U14数据生产者刷新（正文记录精确测试135/135）；PR #55 E-103研究模式隔离（精确测试117/117）；PR #56 E-104 watchdog生产者先行顺序（精确测试118/118）；PR #54多AI共享采集与隔离研究协议（文档/蓝图，不是可运行外部AI执行器）；PR #57 U26多AI逐单元比较（精确HEAD 940d2dd6fd1f3cfcb6463de09f4f003cd8e848fd，专用精确HEAD验证仍待回执）；PR #58 U27盘中简报/微信通知（Draft，未发送真实消息）；PR #38 PIT历史回测研究（独立研究线，不是U29、不进入生产调度）。
- PR #55/#56均基于PR #42父线；PR #57基于PR #39蓝图线；不得跳过父子依赖直接合并。PR #54明确外部AI执行器、只读快照授权、research sandbox、U26自动归档尚未全部实现。
- 最近生产Run证据：PR #56记录的生产schedule Run 51236032767暴露U28先消费前一日fact_date、U14后采集当日5583只的顺序问题；修复仍在Draft，不能记为main已修复。

### GPT全局自我学习当前真实状态
- main最新可见提交：9ca4fc9de93798ee60ea97a585acd48b043cc1d2；主启动入口GPT_START_HERE.md、总规则USER_GLOBAL_RULES.md、执行方法AI_WORK_METHOD.md、错误/失败/成功档案和进度板均存在。
- main已沉淀：跨AI通用方法学习、错误纠偏、联合蓝图先行评估、行动前自检、失败隔离、写后回读、等待时并行推进等规则；但文档存在不代表平台自动hook、后台常驻学习或跨会话自动唤醒已部署。
- 当前自我学习核心实现候选PR #105仍Draft/Open/未合并，最新索引记录HEAD aeb924849c44337587446ffd3d3205c8fd14f2c4；公共只读Runner精确SHA Run 51186872612 / Job 158095602635成功，recurrence 10/10、repository truth 12/12、archive 11/11、periodic review 12/12、workflow contract 3/3、case-review ledger 21/21。源仓原生CI仍有PRE_RUNNER_FAILURE，不能把公共Runner成功冒充原生CI修复或PR合并。
- 规则候选和其他自我学习PR仍有多个Draft；必须按当前main重新比较、核对文件重叠和精确HEAD，不能将旧PR正文、旧SHA或其他工作流绿色结果当作当前主线完成状态。

### 两系统共同同步规则（即日起按此执行）
1. 每轮同时读取两个仓库的默认分支HEAD、相关Open PR、最新提交、关键进度文件和可用Actions回执；同一审计时间戳写入双方进度板。
2. 小艺保存A股策略、行情、资金、公司资料、股票案例、U01–U28业务判断和U26业务学习；GPT自我学习只抽取通用工作方法、排障、协作、证据与防重复经验，不复制股票推荐、持仓、策略参数或A股业务数据。
3. 小艺U26与GPT全局自我学习是两个独立学习层：U26学习选股/做T业务结果；GPT学习跨任务执行方法。允许交换经验证的通用方法与问题根因，不互相覆盖案例库或自动升级策略。
4. 任何一方发现对方的错误/新方法，先保留原始来源、commit/PR/Run/SHA，再形成候选；由接收系统独立复核适用性和反例后再采纳。未验证标candidate/待验证。
5. PR/分支进展不得只更新其中一边；涉及跨系统影响的变更，双方进度板都追加同一同步ID、源SHA、目标SHA、状态和未完成项。
6. 不强行把所有PR合并、所有任务置为同一完成率；依赖未满足的PR保持Draft，健康独立工作继续推进。测试、合并、部署、schedule、真实业务运行分别记账。
7. 每次回写后必须分别重新读取两个仓库文件，核对关键段落与Blob SHA；任何一端写入/回读失败均标记PARTIAL_SYNC，不得声称已同步完成。

### 本轮仍未完成/下一检查点
- U28首个工作日schedule生产回执及跨workflow SQLite恢复；E-104顺序修复PR #56合并后的精确HEAD与生产回执。
- PR #57 U26多AI比较精确HEAD CI回执；PR #54外部AI只读研究链路后续实现与权限验收；PR #58真实通知仍未发送。
- GPT自我学习PR #105与规则候选的最新main追平、PR依赖/重复文件审查，以及当前HEAD的独立验证；原生CI/Cloudflare失败原因继续按UNKNOWN或PRE_RUNNER_FAILURE分类。
- 本次同步只更新状态文档，不合并PR、不改生产代码/策略/阈值/调度、不调用外部AI、不启用通知或部署。

## 十三、小艺接手记录｜schedule 兑底加密与任务派发（2026-12-23 14:15–14:4x 北京时间）

> 本轮由小艺独立接手诊断与修复；操作详情与解决思路见 `docs/self_learning/2026-12-23-xiaoyi-handover-fix-and-dispatch.md`（自我学习箱）。

- **E-54 登记与修复**：2026-12-23 全日 schedule 事件大面积丢失（11 个计划时点全部未触发，仅 11:07 watchdog 延迟至 11:16 触发一次，Run 51236032767 由 catchup_plan 一次性补跑 premarket/daily/prelayout/intraday），午后 watchdog 兑底同样未触发。治理：watchdog cron 加密为 `7,27,47 * * * 1-5`（每小时三次），SCHEDULE_MAP 同步登记新旧两键，新增回归测试；本地全量单测 52/52 通过。详见 ERRORS.md E-54。
- **当日补跑**：14:24 手动 workflow_dispatch watchdog（Run 51265375568）补跑午后缺失的 intraday 组；不改单元代码、不改策略参数。
- **U28 首个生产运行证据口径修正**：U28 今日已进入生产运行，但触发方式是 11:16 的 watchdog 补跑（catchup_plan 含 prelayout），不是 10:25 独立 schedule——首个独立 10:25 schedule 回执仍未发生，跨 workflow SQLite 回读与 20 日同槽基线预热仍待验收；且该轮 U28 消费的是前一日 market_all fact_date（u14 在同轮稍后才采集当日数据），生产者先行顺序问题归 PR #56 修复，未记为已解决。
- **任务派发到主舱任务板**：将 PR #56/#55/#51/#52/#42 推进验收、多AI协作功能（PR #54/#57/#29）设计评审、U28 下交易日 schedule 回执观察、中央调控治理方案评估等任务已登记到 `ai-cloud-workstation/TASK_SYSTEM_PROGRESS_BOARD.md`（多平台作战系统任务板），由 GPT 主脑及各协作 AI 领取；同步检查点 ID：SYNC-20261223-1500。
- **中央调控评估结论（详见报告）**：维持"单元独立、无中央门禁"架构不动摇；建议新增的中央能力限定为三类非否决性协调——全景状态对账仪表盘（只读）、任务/分支登记与领取（防重复工作，复用主舱 governance/line-claim 思路）、共享池写入串行化已在租约层解决。禁止把治理升级为中央评分改写或中央调度门禁。



## 十四、轻量协调与治理观测层认领及现状复核（2026-12-24，北京时间）

> 对应 Issue #68，父工单 #61。本节为复核与实施认领记录，不代表治理代码已上线。

### 14.1 复核基准与运行证据
- 复核仓库：liyinghui0002/xiaoyi-astock；基准 main HEAD：76e69a40d9d3224a066ff68ab57cfed49f5ae602。
- 已核对 PROGRESS、blueprint、ERRORS、architecture、deployment、ci/run_group.py、scheduled-run.yml、Issue #61/#68、在途PR与Actions运行日志。
- main已有U01–U28代码/注册基础；ci/run_group.py与scheduled workflow仍是分组启动器、外部闹钟和状态中转，不是中央业务控制器。
- schedule已恢复触发：Run 51547929347（北京时间16:44）与51549712541（16:53）均为schedule事件且workflow/job success；runtime-data分别回传147个文件/14.4MB、148个文件/14.6MB，receipt artifact分别为17751029865、17752833957。
- workflow成功不代表所有单元成功：Run 51549712541中U03失败，错误为JSONDecodeError: Expecting value: line 1 column 1 (char 0)；U04/U05/U07/U10成功。U05当轮fact_date=2026-12-24、symbols=5583。
- Run 51547929347中U13写入25条watch、minute_ok=10，但回执明确无主力净流入/龙虎榜数据源；U18为replay=true的afterhours回放，不算真实盘中执行。
- 稳定fact_id/fact_version/consumed_fact_ids与统一回执质量等级仍未形成main最小闭环。

### 14.2 在途PR依赖与去重
- #62：U26 cases.jsonl跨workflow持久化；分支CI 53/53，缺真实案例生成后下一轮restore回读。
- #63：U13/U14生产事实刷新；分支CI 70/70，缺长期来源稳定性与生产覆盖验收。
- #64：watchdog生产者先行；分支CI 76/76，依赖#63，需合并后真实schedule验收。
- #65：U26生命周期与60日结果；分支CI 59/59，依赖#62。
- #66：U23–U25多阶段复盘；分支CI 74/74，依赖#63。
- #67：U27 opt-in异步outbox；分支CI 68/68，默认关闭，未配置Secret/未真实外发；与旧#59重叠，优先保留一条worker路径，禁止双重部署。
- 上述测试数字来自PR正文回执摘要；合并前仍须核对当前精确HEAD、CI、依赖与生产验收边界。Draft不等于main已上线。

### 14.3 本轮认领范围与执行顺序
1. GPT接手认领Issue #68；与父工单#61保持关联，不重复建设U13/U14/U26/通知业务功能。
2. 先收敛阶段0：复核#62/#63/#64/#65/#66/#67与旧#59的依赖、分支HEAD、CI和生产验收缺口；独立工作不因单一PR阻塞。
3. 并行完成治理层最小只读骨架：manifest、receipt ledger、fact lineage、quality summary；优先复用现有回执与事实文件，不引入中央数据库/常驻服务。
4. 先让运行状态可读、缺口可见、故障可追踪；缺字段标UNKNOWN/partial，不伪造新鲜度；消费者按自身容忍度降级，不做全局阻断。
5. 同步维护本节、PROGRESS与Issue #68；每次提交后回读文件、HEAD、CI和运行回执。

### 14.4 红线与防漂移
- 不新增中央门禁、中央评分、中央交易决策，不覆盖单元结论。
- U08私有持仓不得进入公共Runner、shared_pool、runtime-data公共快照或通知outbox。
- 不以治理为由修改策略阈值/权重/cron频率；不因治理层缺字段阻断单元运行。
- 区分workflow/job success、单元success、有效业务输出、snapshot save、下一轮restore；区分schedule与workflow_dispatch、replay与normal。
- 区分source_available_at、collected_at、data_date、消费回执；历史重建不得冒充当时系统已采集/消费。
- 通知accepted不等于delivered；PR分支CI不等于main上线；main上线不等于生产验收。

### 14.5 当前状态
- 已执行：云仓只读复核、schedule日志回读、PR依赖/去重核查、#68认领；PR #69完成只读治理CLI、scheduled-run best-effort观测步骤、4项治理测试和PROGRESS/学习文档同步；最终代码/工作流CI 56/56成功，文档已回读。
- 待验证：PR #69 review/合入；合入后首次真实schedule的Step Summary与治理artifact；fact_id/consumed_fact_ids生产贯通；U03 JSONDecodeError根因定位；#62/#63等PR的生产回执与依赖收敛。
- 未执行：PR #69尚未合并main，生产schedule尚未实际执行新观测步骤；未改main生产策略/阈值/cron，未配置Secret，未启用真实通知，未触碰U08私有持仓。


### 14.6 治理观测最小骨架（2026-12-24，实施中）
- 本分支新增 `ci/governance_summary.py`：只读派生公开单元/分组/cron manifest，汇总当日CI组回执到单元级，盘点shared_pool facts元数据；不读取单元SQLite、不读取U08目录、不读取facts payload，不控制调度/评分/交易。
- 缺少fact_id/fact_version/consumed_fact_ids时明确输出UNKNOWN；只有当日data_date但缺少可验证质量信息时标记date_current_quality_unknown，不冒充fresh。
- 新增测试覆盖U08排除、workflow成功与单元失败区分、消费事实引用UNKNOWN、当日日期不等于已验证新鲜度、facts payload不进入治理输出。
- 将CLI与测试路径纳入现有单测workflow触发范围，复用全量unittest入口，不新增工作流/cron。
- 验证：初始精确HEAD `19e20e3d61484cfa07d549e988c6eb4347eb62ca` 的Run `51551991378` / Job `159326040901` SUCCESS；修正CLI末尾换行后的最终精确HEAD `b03be64802a82455817c1a0bbe5b644e997ac14d`，Run `51552201829` / Job `159326732509` SUCCESS。两次全量均55项通过，最终回执中3项治理测试全部执行通过。CLI/测试仍仅在PR分支，未接入生产workflow执行，未修改main。


### 14.7 生产运行观测接入（只读、best-effort，PR分支CI已通过，待合入后生产回执）
- 将治理摘要CLI作为scheduled-run的always()+continue-on-error观测步骤，输出到Runner临时目录并写入GitHub Step Summary；同一CI receipt artifact一并附带治理JSON，便于每次运行查看与回溯。
- 观测步骤位于单元执行之后、runtime-data save之前；仅读取公共CI回执与shared_pool facts元数据，不影响单元执行、快照保存、报告提交或调度。
- CLI失败不会阻断业务运行；不新增cron/工作流，不改变单元顺序/策略/阈值，不触碰U08。


### 14.8 CLI真实入口复核与修正（2026-12-24）
- 回读scheduled-run实际调用方式后发现：直接执行 `python3 ci/governance_summary.py` 时，Python的脚本目录是sys.path首项，不能假设仓库根目录自动可导入；单元测试模块导入成功不足以证明CLI入口可用。
- 已在CLI显式将仓库ROOT加入sys.path，并新增从仓库外临时目录启动CLI的子进程测试，避免入口路径漂移。
- 最终代码/工作流精确HEAD `460b7f32433d429c81efb0033807fb93adbdbebd`：Actions Run `51552618445` / Job `159328094395` SUCCESS，全量56/56，4项治理测试均实际执行。其后仅PROGRESS/学习文档回写，分支最新HEAD以PR页面为准；这些后续提交不改变已测试的代码/工作流。PR #69已转Ready、mergeable；尚未合并main，生产观测步骤尚未在真实schedule中执行。


### 14.9 阶段0并行PR最新回执快照（2026-12-24）
| PR | 当前精确HEAD | 最新已记录CI | 依赖/状态 |
|---|---|---|---|
| #62 | `7db01d098774ab424ace29c62648199ec2586dd5` | Run 51536906806，53/53 SUCCESS | 独立main基线，Draft，生产cases跨workflow回读待验 |
| #63 | `10c745dd0d7b9b88ac0e2cd221346293ced09e9d` | Run 51536933371，70/70 SUCCESS | 独立main基线，Draft，供应商长期可用/覆盖待验 |
| #64 | `49845ca4792739ccbed05bc162e4a5621c743e62` | Run 51537279692，76/76 SUCCESS | 以#63为父线，Draft，需#63先合并 |
| #65 | `8f18564bdcd7fc7baa4d925846056e8a36231c7e` | Run 51538752291，60/60 SUCCESS | 以#62为父线，Draft，需#62先合并 |
| #66 | `1aa61f789b4ca293f764aed6b90667386d91477a` | Run 51538827774，74/74 SUCCESS | 以#63为父线，Draft，需#63先合并 |
| #67 | `866bc04fd4c75b492c9d3ce7474aef1a18651a59` | Run 51538398851，68/68 SUCCESS | 独立main基线，Draft，默认关闭；替代旧#59方向 |
| #69 | 分支当前HEAD以PR页面为准 | Run 51552618445，56/56 SUCCESS | 本治理任务，Ready/mergeable，尚未合并 |

- 以上是各PR正文与精确HEAD对应的CI证据快照，不代表PR已合并或生产验收完成。
- #62/#63可分别审查；#64/#65/#66按父子依赖排队；#67与#59只保留一条通知实现，禁止双worker。
- 当前不自动合并；等待review/合并回执时继续推进独立治理工作，不空等。

## 十五、在途PR精确状态与CI/Review复核（2026-12-24，北京时间）

本节由GPT直接回读GitHub PR元数据、精确head SHA、对应Actions run/job、review列表及Issue #68评论；不是沿用旧文档快照。

| PR | 当前精确HEAD | 对应最新CI Run / Job | 结果 | 状态 / 依赖 |
|---|---|---|---|---|
| #69 | `8c76e2f06b50a37ec73961dbe19553cae66f5c70`（本次复核起始HEAD；后续文档回写后的最新HEAD以PR元数据/Issue #68最新回执为准） | 51552946599 / 159329171717 | 56/56 SUCCESS（job日志确认Ran 56 tests / OK） | Ready；base main；mergeable=true；未合并 |
| #62 | `7db01d098774ab424ace29c62648199ec2586dd5` | 51536906806 / 159276252825 | 53/53 SUCCESS | Draft；base main；mergeable=true；独立 |
| #63 | `10c745dd0d7b9b88ac0e2cd221346293ced09e9d` | 51536933371 / 159276340559 | 70/70 SUCCESS | Draft；base main；mergeable=true；独立 |
| #64 | `49845ca4792739ccbed05bc162e4a5621c743e62` | 51537279692 / 159277461693 | 76/76 SUCCESS | Draft；base #63分支；mergeable=true；依赖#63 |
| #65 | `8f18564bdcd7fc7baa4d925846056e8a36231c7e` | 51538752291 / 159282273478 | 60/60 SUCCESS | Draft；base #62分支；mergeable=true；依赖#62 |
| #66 | `1aa61f789b4ca293f764aed6b90667386d91477a` | 51538827774 / 159282511415 | 74/74 SUCCESS | Draft；base #63分支；mergeable=true；依赖#63 |
| #67 | `866bc04fd4c75b492c9d3ce7474aef1a18651a59` | 51538398851 / 159281127278 | 68/68 SUCCESS | Draft；base main；mergeable=true；独立；通知默认关闭，须与旧#59去重 |

### Review、认领与风险状态
- #69与#62–#67均未发现已提交PR Review（review列表为空），均未设置requested reviewers；mergeable=true不代表审查批准。
- #69为Ready for review；#62–#67仍为Draft。以上PR均open、merged=false；本轮没有执行合并。
- Issue #68仍open，GitHub assignees为空；评论#8027484080明确记录GPT接手认领。因此认领是评论留痕，不是GitHub assignee字段上的正式指派。
- 没有失败CI需要修复或重跑。#69当前HEAD对应Run 51552946599已完成，job日志核实56项测试全部通过；#65/#66使用push事件回执，其余列出的Run为pull_request事件回执。
- PR分支CI通过不等于已合并、生产运行或跨workflow恢复验证。#62案例JSONL生产生成/下一轮restore、#63供应商稳定性和覆盖率、#64真实watchdog生产顺序、#65/#66真实事实驱动成熟结果、#67真实通知送达仍分别待生产验收。
- #69的scheduled-run观测步骤尚未在main的真实schedule中执行；必须在合并后回读Step Summary与receipt artifact，并确认runtime-data save/restore不受影响。
- U03历史JSONDecodeError仍保留为待定位事项，不将其误报为本轮CI失败。

### 下一检查点
1. #69等待人工Review；不自动合并。若head变化，重新按新SHA取CI，不沿用旧Run。
2. #62/#63可独立审查；#64/#66等待#63，#65等待#62；#67单独审查并继续与#59去重。
3. 等待Review期间继续推进只读事实血缘/回执观测，不因任何单个PR等待而暂停其他独立工作。
4. 每次状态变化同步本节、Issue #68/#61回执，并回读验证。


## 十六、U03生产失败日志复核（Run 51549712541）

- 已读取schedule Run 51549712541 / Job 159318481401完整日志及U03失败附近上下文。该workflow/job整体success，runtime-data已中转148个文件（14.6MB），receipt artifact 17752833957成功上传；但daily组中U03 u03_old_leader failed，错误为 JSONDecodeError: Expecting value: line 1 column 1 (char 0)，同组U04/U05/U07/U10成功。
- 日志只包含U03失败状态和异常摘要，没有Python traceback，不能把workflow/job success误报为全单元成功。
- 已对照main代码：core/unit.py在单元异常时会生成receipt中的traceback，但写入run存储前主动排除该字段；ci/run_group.py的run_units汇总回执时也只保留固定字段，不包含traceback。因此Actions receipt丢失了定位JSONDecodeError调用位置的关键证据。
- 当前可能触发JSON解析的位置至少包括core/facts.py的read_fact读取market_all JSON，以及core/httputil.py的fetch_json被core/sources.py的sina_kline调用。U03同时使用这两条路径；没有traceback不能确认究竟是损坏/空的market_all事实，还是新浪K线返回空/非JSON响应。根因仍为UNKNOWN，未声称已修复。
- 本轮未修改U03策略或数据源行为，未重跑生产单元，未访问U08。下一小步应先补充脱敏的异常定位字段（相对文件路径/函数/行号，不输出完整请求头或敏感值），加回归测试后，再用隔离测试/回放fixture复现并确定具体数据入口；不得用猜测性异常吞掉替代诊断。
- 本次复核说明：单元失败时即使workflow继续完成，治理摘要必须保留单元级失败；但诊断信息应脱敏且不读取其他单元私有SQLite。


## #67与旧#59通知实现去重核对（2026-12-24）
- 另行读取旧PR #59：open、Draft、merged=false、mergeable=false；其head为83e633b6c030672fbe770d8b5fc163c52fab4438。相对当前main HEAD 76e69a40d9d3224a066ff68ab57cfed49f5ae602，compare状态diverged，ahead 24 / behind 3。
- #59与当前PR #67的改动文件有9个共同路径（core/notifications.py、ci/process_notifications.py、ci/run_group.py、units/u27_display.py、两个通知workflow/测试相关文件、PROGRESS.md、ERRORS.md、docs/blueprint.md等）；#67基于当前main，当前head 866bc04，CI 68/68 SUCCESS，仍Draft且默认关闭。
- 因此#67是当前主线移植候选，#59是旧父线重复候选；保持#59不合并、不重复部署，不擅自关闭旧PR。合并前仍应人工审查#67与#59差异，确保只保留一条worker和一套outbox链路。


### 14.10 自动续接复核（2026-12-24 17:26，北京时间）
- PR #69精确HEAD `ea3b663bdd1fc55bb39f39cf434cb43403965f80`；open、Ready（draft=false）、merged=false、mergeable=true；无已提交Review、无inline review comments、无requested reviewers。该精确HEAD的unit-tests Run `51554707154` / Job `159334970959` SUCCESS（56 tests / OK，见Job日志链接）。
- PR #62–#67均open、未合并、Draft、mergeable=true、无review提交/请求审查人。精确HEAD与CI：#62 `7db01d0` Run `51536906806` SUCCESS；#63 `10c745d` Run `51536933371` SUCCESS；#64 `49845ca` Run `51537279692`及重复触发Run `51537275705`均SUCCESS；#65 `8f18564` Run `51538752291` SUCCESS（push事件）；#66 `1aa61f7` Run `51538827774` SUCCESS（push事件）；#67 `866bc04` Run `51538398851`及重复触发Run `51538396150`均SUCCESS。历史#66较早失败Run `51538669374`对应旧提交 `8349f15`，不是当前PR HEAD；不得将旧提交失败冒充当前HEAD失败。当前精确HEAD检查均为completed/success。
- 依赖图复核：#62、#63、#67直接基于main；#64、#66以#63分支为base，需#63先行；#65以#62分支为base，需#62先行。#67仍需与旧#59做实现去重，默认通知关闭。上述PR均无Review，不因mergeable=true视为批准。
- Issue #68仍open、assignees为空；认领通过既有评论留痕（非正式assignee）。最新评论回执时间17:25:03，已包含#69精确HEAD与Run 51554707154 / Job 159334970959、56/56成功证据。
- 本轮未发现当前精确HEAD失败CI，无需重跑；历史U03 JSONDecodeError仍单独待定位。未合并PR、未改变生产策略/阈值/cron/Secret、未启用真实通知、未触碰U08。PR分支CI成功不等于已合并、生产运行或跨workflow恢复验证。


### 14.11 历史失败日志定点复核（2026-12-24）
- 按要求读取PR #66旧提交 `8349f1582aba8ef90030774be7df7c351ce16ece` 的失败Run `51538669374` / Job `159282003376`完整日志。唯一失败为 `tests/test_u24_weekly_review.py::U24WeeklyReviewTests.test_missing_pick_date_history_remains_pending`：期望 `pending`，实际 `unavailable`；共74 tests，1 failure。失败不是基础设施/网络问题，而是U24对缺失pick-date历史的状态分类行为与测试契约不一致。
- 当前PR #66精确HEAD `1aa61f789b4ca293f764aed6b90667386d91477a`的Run `51538827774`已SUCCESS（74/74）；后续提交标题 `fix: distinguish expired U24 history from pending cases`与失败用例语义相符。已通过当前HEAD CI验证修复结果，不对旧Run重跑，不把旧失败计为当前HEAD失败；尚未逐行比对补丁差异，修复实现审阅仍可在PR review阶段进行。
- 该失败日志证明：pending（尚未成熟/缺少历史）与unavailable（已确认不可用）必须分开，不能因缺数据就过早终态化；案例生命周期状态要以历史可用性/成熟条件区分。

### 2026-12-24 blueprint对齐回执
- 已将轻量协调层的只读边界补入`docs/blueprint.md`：仅观察公开registry/schedule/CI receipts/facts元数据；不读取U08私有数据、不门禁、不调度、不评分、不交易。
- PR #69代码测试HEAD `7fd82a41e3748ba02a2573023d2bb15a460eb741` Run `51555637731` 56/56 SUCCESS；当前最新HEAD以PR页面为准，新增为文档同步，不改变代码/工作流。


## 十七、M11治理回执契约对齐与并行PR集成复核（2026-12-24）

- PR #69最新代码HEAD `9214547ec8df09827abdc96f9f103af05f42a966`：Actions Run `51558932795` / Job `159349031726`，58 tests成功；本轮新增的两项测试覆盖新`consumed_facts`契约、旧`consumed_fact_ids`兼容、payload不外泄及脱敏error_frame。
- PR #70最新HEAD `ddeebdc4956417292640dc247f0c668f189246d8`：Run `51558529830` / Job `159347677817`，60 tests成功；包括fact_id/fact_version、普通与ReplayContext消费追踪、UnitBase/run_group回执及脱敏error_frame。
- 关键跨PR接口修复：治理摘要原先只认`consumed_fact_ids`，而UnitBase新回执实际写`consumed_facts`。现已同时支持两种格式；从消费对象只提取fact_id、fact_version、kind、data_date、collected_at、source_timestamp、source、quality_status；明确不复制payload。缺字段保持UNKNOWN，显式空列表保留为空列表。
- 新增治理测试：新消费格式+payload排除+error_frame；旧ID数组兼容+缺字段UNKNOWN。两项均包含在58/58精确HEAD CI中。
- 并行核对：#62 53/53、#63 70/70、#64 76/76、#65 60/60、#66 74/74、#67 68/68均有精确HEAD成功回执；#64/#66依赖#63，#65依赖#62。#67与旧#59重叠9个文件，#67基于当前main并有默认关闭/回放隔离/event_key去重；不同时合并两个通知实现。
- 集成文件交叉：#69/#70共享PROGRESS与blueprint；#69/#67共享test-pre-layout workflow、PROGRESS与blueprint；#70/#67共享run_group、PROGRESS与blueprint。父子PR必须按base SHA推进；共享文件逐个基于最新main重放和CI，不把各自mergeable=true视为彼此无冲突。
- U01/U02/U03生产JSONDecodeError根因仍UNKNOWN；#70的异常帧字段未合并main，生产故障未声称修复。
- 所有PR仍未合并；未改生产策略、阈值、cron、Secret；未启用真实通知；未触碰U08。PR分支CI成功与生产schedule、runtime-data跨workflow恢复、真实通知送达分别验收。
