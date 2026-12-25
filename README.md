# xiaoyi-astock ｜ 小艺 A股选股＋做T 联合系统

> 全新重建版（v2.0 起步）。依据《A股选股＋做T联合系统｜纯业务构思大蓝图》建设。
> 仓库性质：**公共仓库**（当前阶段私仓运行额度受限；协作与执行路径按实际额度、权限和任务需要选择）。
> **红线：本仓库不含任何密钥、Token、用户持仓等私有数据。运行数据全部在本地 `data/`（已被 .gitignore 排除）。**

> **AI 接手警醒（先读）**：本仓库是**小艺选股业务主仓**，但“公开仓库”不等于“整个系统的公共控制仓”。开始改代码、workflow、Runner 或调度前，必须分别核实业务源码仓、workflow/控制仓、实际执行环境、状态/结果写回位置及当前额度；不得凭仓库名称或公开/私有属性猜测。私仓额度限制是阶段性安排，额度恢复后重新评估，不写成永久禁令。**不得为了跨仓库架构调整而改变小艺现有正常运行机制。**详见 [跨仓库架构提醒](docs/cross-repository-architecture.md)。


## 核心原则（来自总蓝图）

1. **单元独立**：U01–U27为正式业务单元；U28为独立研究观察单元。各自独立启动、周期、私有存储、回执、自检恢复；无中央业务门禁。
2. **共享信息数据池**：公共事实（行情、资金、公告、题材、公司档案、历史快照）入池共享；**业务决定（评分、候选、观察状态、推荐、持仓）永不入池、永不互相改写**。
3. **双向参考、单向归属**：单元之间可以互相提供线索与证据；任何单元不得否决、覆盖、修改其他单元的业务结论。
4. **资金认可第一、多维共振、多周期观察**：见 `docs/blueprint.md`。
5. **风险只提示不否决**；**只给建议不自动下单**；**实盘与测试隔离**；**事件只追加不覆盖**；**不使用未来数据**。

## 目录结构

```
core/            公共基座（只提供公共事实能力与基础设施，不含任何业务判断）
  clock.py         统一上海时区时钟 / 交易日时段
  httputil.py      带重试、限速的 HTTP
  sources.py       数据源适配（新浪 / 腾讯，含数据日期标注）
  facts.py         公共事实快照（写入共享池 facts/，可回放）
  pool.py          共享信息数据池读写契约（单元间唯一合法的信息通道）
  store.py         单元私有事件库（状态机 + 追加式事件 + 转移校验）
  unit.py          UnitBase：运行 / 回执 / 自检落库 / 恢复 / 单实例锁 / 测试隔离
  features.py      量价技术特征（纯计算，无策略语义）
units/           27 个正式业务单元 + U28 独立研究观察单元（见 PROGRESS.md）
registry.py      单元注册表（仅命令行定位用，不是调度器）
cli.py           命令行入口
docs/            蓝图、架构契约、错误治理文档
PROGRESS.md      小艺选股做T 进度一览表（每完成一个大框架实时更新）
ERRORS.md        错误识别与错误治理处理方案（供接手 AI 避坑）
SUGGESTIONS.md   建议箱
data/            本地运行数据（不入库）
  units/<uid>/     各单元私有库 state.sqlite / state.test.sqlite / config.json
  shared_pool/     共享信息数据池（facts/ + outputs/）
```

## 快速开始

```bash
python3 -m cli list
python3 -m cli run u14_market_feed          # 先跑公共行情供给单元
python3 -m cli run u05_ecosystem
python3 -m cli run u05_ecosystem --test     # 测试模式：写 state.test.sqlite，不污染实盘库
python3 -m cli run u28_pre_layout --test     # 低位反复异动预布局研究单元（研究版）
python3 -m cli report u05_ecosystem
python3 -m cli selfcheck u05_ecosystem
python3 -m cli recover u05_ecosystem
```

## 状态

建设进度见 `PROGRESS.md`（实时更新）。已知问题与治理规则见 `ERRORS.md`。

- **2026-12-25 Issue #74 当前状态（2026-12-25 18:54 +08复核）**：当前main `60d4f51fe740f12debdd6a95a0da74f79740cced`；其相对上一轮基线仅多4条提交，compare files为空、树内容未变化（两次临时文档同步及其revert），故四条代码PR无需为这4条历史提交做无意义rebase；当前#76/#77/#78/#79分别ahead 33/32/25/27、behind均4。runtime-data `930048a99ba263db0087b4a24e10429717968d7f`。维修PR精确HEAD与日志已重新核对：#76 `8ed7fbd08d8e2adbb924606fb374383a910bdef6`（Run 51772715570 / Job 160053679722，80 tests OK；补U14 producer receipt缺失负例）；#77 `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`（Run 51769931907 / Job 160044591214，68 tests OK）；#78 `5774663b33c50f2f71fb90dbdf642e03a1d7ab72`（Run 51771912606 / Job 160051045998，89 tests OK；已同步#76 JSON隔离与测试触发路径）；#79 `b5c25410491ae70e03e0c6e0407be3e704ed5c08`（Run 51772978882 / Job 160054545950，83 tests OK；同步U14缺失producer receipt负例并保留G3字段）。四条均Open、非Draft、mergeable、base为当前main、未合并；共享代码交集已逐文件复核：#76/#78 HTTP与JSON隔离测试一致，sources保留P0 guards并叠加资金流适配；#76/#79 afterhours测试与U27展示完全一致，run_group保留G3字段；#77/#78 workflow保留全部测试路径并叠加U13/U14路径；按#76→#77→#78→#79集成，PROGRESS/ERRORS追加冲突待集成时统一处理；#75文档PR持续同步；其精确HEAD以PR元数据实时回读为准，避免README自指SHA过期。目前可见Review均为COMMENTED（提交账号为仓库所有者本人），无独立APPROVED，不将自审评论写成独立审查。#76已补U14生产者receipt/latest/fact新鲜度边界；#77已防止U26快照symlink逃逸；#78已拒绝跨provider/未知金额单位混合聚合；#79已结构化constructor/run/close异常并保留primary/cleanup根因。以上均是候选分支CI，不是main上线或生产验收。今日event=schedule共有8条自然Run，最新Run 51761559724 / Job 160017743166只执行U28 prelayout；16:54的Run 51758557429中U14 failed，17:00 daily Run 51759454895各单元success但不包含afterhours消费者，17:17仍是prelayout；截至18:49未见afterhours组receipt。runtime-data中U14 latest为12-25 16:02；16:53 intraday U14因空/坏JSON失败（JSONDecodeError），同组其他9单元成功，候选#76/#78已补JSON隔离，U22/U23/U26/U27 latest仍为12-24；U26生产cases.jsonl仍不存在。runtime-data的U26生产`cases.jsonl`仍404，latest仍为12-24；因新案例文件未生成，下一workflow restore尚不可验，不判为restore失败。19:07 Asia/Shanghai预约复核继续检查自然调度及T1–T5；18:56回读时该预约仍active，尚无run receipt。19:07 watchdog按现有代码应在当天afterhours组receipt缺失时补跑afterhours；若U26随组执行，其生产代码会先touch cases.jsonl，snapshot save再中转，下一独立workflow restore才算T1闭环。该预期尚待自然运行验证。
- **执行接力规则**：等待自然调度、CI、Review或外部回执时，登记 `WAITING_RECEIPT/next_check_at/fallback_route`，同时继续不依赖该回执的独立任务；回执到达后核验精确run/job/steps/logs与revision，更新原任务，再执行预先登记的next_action。预约不是任务完成，也不能成为停工理由。


## U28 低位反复异动与资金预布局观察（研究版）

U28 独立运行并维护自己的观察记录，识别长期调整后多轮量价异动与回撤承接变化。现有私有SQLite快照/事件队列继续保留；`watch`观察箱接收已评分观察项及全市场快照先行线索，`candidate`作为中间候选层，`recommend`为U28自己的优先复核推荐箱（默认分数阈值62，可配置），每条记录保留证据、来源时间、风险与失效条件。推荐只表示U28内部优先跟踪/补证，不代表多单元确认、买入信号或自动下单；PR #33已于2026-12-23合入main（merge `86d47df`），工作日10:25（北京时间）独立定时入口、watchdog补跑及手动入口已进入默认分支。PR #36已于2026-12-23合入main（merge `9ff5ccbf`）；watchdog现要求U28写入当日、时间戳有效的全市场快照才视为完成；缺源、过期数据或零快照写入会在10:25—11:30窗口继续补跑，成功的watchdog回执会抑制重复启动。首次生产schedule回执和跨workflow状态回读仍待验收；不构成买入信号；规则与验证边界见 docs/self_learning/2026-12-23-pre-layout-radar.md。


## 常山北明历史回放

- `scripts/backtest_changshan_000158.py` 按评估日截断K线，逐日调用U28真实信号函数；结果上传Actions artifact，不写生产池。
- `docs/self_learning/2026-12-23-changshan-point-in-time-replay.md` 记录信号日期、候选分层、后续收益/回撤、数据边界及未完成的全市场回放条件。


## 多单元协同历史盲测审计（2026-12-23）

- 用户新增要求：公司背景/资产/业务与概念映射、3/5/10/20日资金态度、价格位置、历史筹码结构、公告/新闻/政策与各单元输出在同一as-of时间截面协同验证。
- 审计报告：`docs/self_learning/2026-12-23-multiunit-point-in-time-replay-audit.md`。
- 本轮已完成仓库代码/运行归档审计及少量点时公开证据抽查；四股完整多单元回放未执行。runtime-data仅有2026-12-21/22全市场facts；U13尚无完整3/5/10/20日资金序列，U10公告首次披露时间和U12公司点时档案不足，历史筹码分布缺失。
- 不得把单股U28回放或点状公开网页样例称为完整系统协同盲测。下一步先补ReplayContext、历史事实和各单元消费receipt，再逐日重放。


## Point-in-time multi-unit replay (research branch)

- `core/replay.py` provides a read-only, unit-scoped `ReplayContext` with an exact `as_of` timestamp.
- During replay, facts and public unit outputs are read only from injected historical snapshots; source requests are served only from timestamped fixtures. Missing fixtures block network fallback.
- Historical unit execution must use `mode="test"`; it cannot write production unit state.
- Curated public evidence references are separated by owner under `units/replay_evidence/`. Run `python scripts/stage_unit_replay_evidence.py` to copy each pack into its owning private folder: `data/units/<unit_id>/replay/evidence.json`. No shared_pool or production state is written.
- Evidence packs contain partial public research only. They are not original archived system inputs and do not by themselves prove that a unit could have consumed the evidence at the historical time. Full blind replay still requires historical facts, per-unit outputs, and original collected_at receipts.

- During replay, a unit's candidate/observation findings and run receipts remain in that unit's own `state.test.sqlite`; cross-unit pool publication is suppressed. The replay receipt is persisted in the unit run detail and runlog.
- U10 announcement entries without a verified original publication timestamp now keep `source_timestamp="missing"`; collection date is not substituted as publication time.
- U22 close-archive replay uses the ReplayContext `as_of` date instead of the current wall-clock date.

- A 26-consumer adversarial test injects next-day facts and outputs at a shared as_of and verifies no unit consumes them; U08 private-position and U14 live fact-producer are intentionally excluded from historical consumer replay. Six units (U06/U10/U11/U12/U13/U22) also run independently on a shared synthetic as-of slice.

- Replay evidence packages now carry both `source_available_at` and `collected_at`; a chronology validator rejects source records later than the case as-of date and collection dates preceding publication. Historical public evidence collected in 2026 is not represented as something the system had consumed in 2024. The chronology guard passed in Actions push run 51151659648 and PR run 51151680067 (22/22 each).
- U13's Dazhong Transport evidence was corrected: the 2024-07-29 record is no longer attached to the 2024-07-17 case; it is placed in a later 2024-07-30 case. New 2024-07-19 and 2024-07-25 point observations were added with source timestamps.

- U13 research-only helper `units/u13_fund_flow_windows.py` computes complete 3/5/10/20 trading-day net flow and turnover-weighted ratios; missing sessions stay UNKNOWN. It does not change production U13 behavior. Source review documents AKShare's 100-trading-day limit, licensed iFinD historical flow, Fuyao's client-only API, and SSE historical Level-2 raw data boundaries. CI run 51152345221 passed 29/29; stricter timestamp edge-case run 51153045852 passed 31/31. Date-only source timestamps are conservatively end-of-day, and collection cannot predate source publication.

- U10/U12 evidence now includes Changshan's 2024-04-29 asset-swap proposal at the 2024-08-23 as-of (still pending/uncertain then, not completed), plus Dazhong and Sichuan 2023 annual-report subsidiary/segment facts. These were collected in 2026 and are public-history reconstruction only, not proof of contemporaneous system consumption. The evidence package and replay test suite passed Actions run 51153518037 (31/31).


## U11/U14历史证据审计（2026-12-23）

- U11历史概念成员与社媒传播证据包：`units/replay_evidence/u11_theme_sentiment.json`；当前概念成分接口和历史概念指数K线不能证明历史成员资格，缺失保持UNKNOWN。
- U14历史行情数据源与全市场快照缺口：`units/replay_evidence/u14_market_feed.json`；QTrade/Qlib公共历史文件后续已下载并完成研究级核验，但小艺当时的runtime-data全市场facts和消费receipt仍缺失。
- 详细审计：`docs/self_learning/2026-12-23-u11-u14-historical-data-source-audit.md`。本轮没有执行四股完整多单元盲测，没有修改生产策略或调度。


## U11 / U14 历史证据补充（2026-12-23）

- U11新增大众交通、拓维信息、四川长虹、常山北明的点时题材线索与明确UNKNOWN；盘中/盘后严格按原始发布时间截断，2026年回收资料不代表历史系统消费。
- U14补充东方财富/新浪/腾讯历史日线接口能力、上交所历史数据服务范围及前复权时变风险；该条为初审时未下载状态，后续QTrade/Qlib固定哈希历史数据已取得并验证，但仍未恢复小艺历史全市场每日快照。
- 审计报告：`docs/self_learning/2026-12-23-u11-u14-evidence-gap-review.md`。本轮不构成四股完整历史盲测或生产验收。


- E-38已关闭：U14证据包加入后修正暂存测试期望为5个归属单元；Run 51155473550 / Job 157986778686 SUCCESS，31/31通过，确认目录归属与shared_pool隔离断言正常。


## U14全市场历史行情候选源审查（2026-12-23）

- 新发现两个候选：noblechang/a-share-data FREE_DATA_v0（GitHub Release原始tar约884MiB，声明含沪深退市股日线/状态/复权因子）；insogao/a-stock-quark（夸克网盘Parquet，声明含沪深北全市场日线/分钟线及参考表）。
- 本轮只审查公开文档、同步脚本和Release资产元数据；未下载二进制、未复算SHA256、未核验schema，不能将候选数据视为已接入。
- 详细审查：`docs/self_learning/2026-12-23-u14-full-market-dataset-source-audit.md`。



## U14新增历史日线候选C（2026-12-23）

- 审查Hugging Face `panxy1019/qtrade`：数据集卡片声明4,422只证券、2016-10-24至2026-11-20、约1,083万行Parquet日线；字段含OHLCV、成交额、复权因子、交易状态、ST和上市状态。
- 初审阶段仅完成卡片/Viewer审查；后续已通过Actions Runner下载2022—2026分片并按SHA256SUMS复算，四股关键截面与第二源核对通过。数据集仍明确`historical_pit_certified=false`且`historical_available_at=null`，只能用于公共历史重建，不能证明历史系统可得/消费。


## U14新增历史行情候选（2026-12-23）

- 增加审查候选：panxy1019/qtrade（Hugging Face，约432MB Parquet，发布说明为4,422只证券、2016-10-24至2026-11-20日线）。
- 该数据集明确historical_pit_certified=false且historical_available_at为空；初审时授权/哈希/覆盖待验证，后续已完成2022—2026年度分片哈希与四股样本核对。仍不得用来证明历史系统可得/消费。
- 详见units/replay_evidence/u14_market_feed.json及docs/self_learning/2026-12-23-u14-full-market-dataset-source-audit.md。


## U14新增历史行情候选D（2026-12-23）

- 审查Hugging Face `joshuaxql/qlib_data`：页面声明Tushare来源，日线覆盖2010-01-04至2026-09-30，基础信息5,557只、日线5,490只，含历史股票池、行业、财务与公告日期；页面列出约883MB `cn_data.zip`和12.9MB `manifest.json`。
- 上述为初审阶段状态；后续Actions Run 51161591065已下载manifest与883MB cn_data.zip并独立复算SHA，核验目标日线、股票池、ST/行业和PIT样本。Tushare上游数据授权仍未独立确认，不得视为已获生产/再分发许可。详见 `docs/self_learning/2026-12-23-u14-qlib-dataset-candidate-audit.md`。


## U14公开Quark分享入口补充（2026-12-23）

- a-stock-quark数据门户现确认提供公开Quark分享入口（网站声称免费、无需注册），全市场日线按年存储；2024日线文件为23.1MB，包含1,313,795行。数据页还列有证券主表、ST区间、涨跌停、股本市值、历史行业和筹码表。
- 但本会话未能下载分享文件；AI agent同步路线仍要求官方Quark Drive skill扫码登录。未下载、未哈希、未schema验收、未四股对账。先以2024日线小样本为目标，不下载全量分钟数据。详细审计见 docs/self_learning/2026-12-23-u14-public-quark-share-review.md。



## U14下载通道恢复记录（2026-12-23）

- Qlib候选文件页显示manifest与zip的发布者SHA256/Xet hash；这些只是托管页声明，尚未下载或本地复算。
- 容器直链下载失败，本地Python网络请求报DNS解析失败；临时GitHub Actions中转没有run/artifact回执，已回滚临时workflow/job。
- 此段记录的是容器DNS/临时workflow失败的初始阶段；随后通过研究分支push触发的Actions Runner成功下载QTrade年度分片和Qlib archive并完成目标样本验证，详见PROGRESS、E-43及U28回放报告。Quark原始Parquet仍未下载。


## U14历史数据源实测状态（2026-12-23）

- QTrade：2022—2026五个年度Parquet分片、instrument_coverage和formal_coverage已下载并独立SHA256验证；四只目标股的as_of日线经Eastmoney/Sina核对匹配。
- Qlib/Tushare：manifest与883MB cn_data.zip已下载并独立SHA256验证；核验了目标日线、历史股票池、ST/行业区间及四只目标股PIT财务样本。
- 当前支持四股公共历史行情/财务PIT重建，不代表全市场每日universe完整，也不代表小艺当时已采集/消费。详细状态、Run ID、缺口和授权边界见units/replay_evidence/u14_market_feed.json及docs/self_learning/2026-12-23-u14-full-market-dataset-source-audit.md。


## U28 QTrade历史覆盖回放（2026-12-23）

- Run 51163103113 / Job 158013236389 SUCCESS：2022—2026五个年度Parquet共5,226,804行，按SHA256SUMS逐文件复算通过；调用现有U28信号函数并重建历史成交额top80。
- 发现采样门盲区：600611首次watch/candidate分别提前98/68天，但当日成交额排名346/839，top80未扫描；600839提前341天watch且排名5，可扫描；002261提前177天candidate且排名55，可扫描；000158提前376天watch、提前44天candidate，但排名279/824/as-of 1192，top80未扫描。
- 取消top80、仅保留3,000万元门槛的宽扫描产生每个截面290—369个candidate和1,058—1,543个watch，过于嘈杂。结论是保留原top80路径，另做低位轮转覆盖和单元私有观察池，不直接改成全量日扫。
- 信号后收益只作独立评价标签，未进入信号输入；四只目标存在假阳性与深回撤，不能将U28量价信号视为买入建议。详细报告：docs/self_learning/2026-12-23-u28-qtrade-universe-replay.md。



## 新增常山北明一年前截面（2025-12-23）

- Run 51163689959 / Job 158015259968 SUCCESS；在既有四个目标截面之外，新增2025-12-23全市场重建。QTrade覆盖池当日3,712只达到上市/可交易/已知非ST/成交额≥3,000万元条件；常山北明成交额排名772，不在Top 80。
- U28截至当日得分36、近60日仅1次事件、low_position=0.421、drawdown=-50.08%，状态`early_signal_incomplete`，不是候选。去掉Top80但保留3,000万元门槛后，1,822只完成历史分析、92个candidate、1,172个watch；常山北明仅为watch，排序828。
- 更早的2025-07-21曾出现candidate，成交额rank24可进入Top80；但后续20/60/120/240日收益约+4.4%/+2.1%/-10.1%/-49.9%，是失败候选。不能把“提前出现过一次信号”当成有效预判。
- 2025-12-23单日截面并未发现候选；2026-09-16截面则为score62.3、rank1192、Top80未扫描。以上均为QTrade公共历史重建，不是小艺当年消费回执。


## U28全市场事件队列研究实现（2026-12-23补充）

- 在原top80日K路径之外，研究分支增加全市场快照异动队列：按5分钟时间槽建立20日基线，事件写入U28私有SQLite，保留180天原始快照和持续事件历史，每轮最多10只K线复核；原top80路径保持不变。
- 已补齐Asia/Shanghai完整source_timestamp、collected_at先后校验和当前ST状态排除；Run 51166371265 / Job 158024605523 39/39通过。
- 该路径仍要求成交额≥3,000万元及明显正向涨幅，不能覆盖所有慢速吸筹/低成交额情形；已合入main；独立定时入口现已配置在默认分支，等待首次生产schedule运行回执。



## U28独立运行入口（已合入main，2026-12-23）

- U28已在registry注册；此前缺少独立运行分组/cron，只有测试和被其他入口手动调用的能力。
- 研究分支新增prelayout独立组、10:25（UTC+8）独立定时入口、watchdog补跑窗口及workflow_dispatch手动入口；U28不加入intraday/daily等其他策略组，失败隔离。
- 初始独立调度测试Run 51176304162 / Job 158058869042 SUCCESS（42/42）；PR #33合并时又补入main侧时间戳/ST测试，最终CI Run 51186030183和51186040815均45/45。PR #33已合入main；该10:25 U28 cron等待合并后的首个生产触发回执。



## U13/U14历史数据候选补充（2026-12-23）

- U13发现ellendan/a-share-21候选（2021-2025-02、约978万行、可见DDE/主动被动大中单字段），但资金字段定义、上游供应商和PIT时间未验证；只登记候选，不作为真实主力资金证据。
- U14发现zcxi/suju卡片与Viewer行数/体积冲突，且000001预览样本疑似指数，暂缓接受；ellendan/a-share-21可作为2023-2024辅助行情/状态源候选，但前复权且无PIT时间。
- 状态、局限和后续小样本验证步骤见U13/U14 replay_evidence与数据源审计报告。


- U14另发现ellendan/a-share-prices不复权主板日线候选（2005-2026-03、约1094万行、2.79GB，页面提供SHA声明）；但缺ST/停牌字段且只保留未停牌记录，不能代替全市场，文件尚未下载/复算SHA。


## U28自动观察状态（2026-12-23更新）

- U28独立组：`prelayout`，只启动`u28_pre_layout`；不属于U01–U27正式单元，不加入其他策略组。
- 计划触发：工作日10:25（北京时间）；watchdog在10:25–11:30窗口补跑；提供workflow_dispatch手动入口。
- 私有状态：`data/units/u28_pre_layout/state.sqlite`；现有`ci/snapshot.py`会将各单元`state.sqlite`纳入runtime-data快照（排除仅U08私有目录），不会上传`state.test.sqlite`。
- 运行状态：PR #33已合入main（merge `86d47df146ef81477223b9bf4895bd4fd168828a`），PR #36已合入main（merge `9ff5ccbf5356409793c6a175527f9837e1e4513f`）；默认分支已包含独立cron/组/watchdog/dispatch及当日有效快照写入完成判定。尚无U28 schedule生产run；首次自动触发后仍需验证market_all新鲜度、U28私有SQLite跨workflow回读、20日基线预热、队列积压与连续运行稳定性。

## U28启用状态更新（2026-12-23）

- PR #33已合入main：`86d47df146ef81477223b9bf4895bd4fd168828a`。工作日10:25（北京时间）独立`prelayout` schedule、watchdog补跑和workflow_dispatch入口已进入默认分支。
- 合并前修复main与PR同时新增`tests/test_pre_layout_signal.py`造成的冲突；合并保留双方测试，最终CI Run 51186030183与51186040815均SUCCESS，45/45。
- 当前状态为“默认分支已启用定时配置，等待首次schedule运行回执”，不能提前宣称连续自动观察已验收。

## 2026-12-25 10:50｜本轮并行接力复核增量

- 当前main仍为 `d144bfd71369099460d3bd0bdf15070fc773aac2`；runtime-data仍为 `769e6d55047dab81341ed9ae191dac752c446434`。Actions API按今日schedule过滤仅返回08:32 Run `51694664167`；截至10:50未见09:47、10:07、10:27、10:47新schedule/watchdog Run。08:32 workflow SUCCESS但业务watchdog=skipped、catchup_plan=[]、receipts=[]；runtime-data的U26目录仅有state.sqlite，无cases.jsonl。自然生产案例与后续workflow restore仍未发生/未证实。
- 当前PR HEAD已刷新：#76 `c847d8a4b94438cd47b0eca3c5c69cb68f91ac5b`（Run 51711497234 / Job 159856497044，76 tests）；#77 `de07c10dbdc2c383ae06f480295e3ef20762b045`（Run 51712033161 / Job 159858218475，65 tests）；#78 `ea131cb4a4fa04000ed53b6dc54ae28b0776daf1`（Run 51711762544 / Job 159857338518，76 tests）；#79 `e0dd55141580be47be028c90069684dd2e06f52e`（Run 51711502377 / Job 159856514160，76 tests）。四条Job steps均成功，日志分别为Ran 76/65/76/76 tests OK；均0 behind、mergeable=true、Open未合并、独立Review=0。
- 新增afterhours负例修复：#76分支提交 `76bd521760b07263cb664dace3291ede7bb54ff2` 加强guard，提交 `20f4fdd7afb2a8eb78c0b76989c7e73c0900d69e` 更新测试；#79分支提交 `cb0454ff58f82bfe8f70b9cff3efa0ba2c94e5b0` 与 `6b36572b648426717a3fdda620c78b197f9fe872` 同步同一规则。陈旧/未知章节仍可展示，但不能使afterhours验收返回fresh。#76新HEAD CI Run 51712241182已queued；#79新HEAD尚未发现精确HEAD CI，均登记WAITING_RECEIPT，不阻塞#77/#78工作。旧HEAD通过不代替新HEAD验证。
- #77：代码保证normal无新案例也touch生产cases.jsonl，test模式使用cases.test.jsonl；snapshot白名单只打包cases.jsonl，排除test文件。runtime-data当前U26目录仍无cases.jsonl；临时Git stage/restore测试不等于生产下一workflow真实恢复。
- #78：腾讯minute/query当前仅有sh600519单只单时点样本（2026-12-25 09:55:29，4576手、成交额698,464,089，换算VWAP约1526.36、价格偏差约0.09%）；仅支持该样本假设。科创板与深市样本、跨板块单位契约仍WAITING_RECEIPT，50% outlier/UNKNOWN护栏保留。
- 安全边界：不合并PR、不改生产策略/阈值/Cron/Secret、不启用真实通知、不访问U08私有持仓。所有CI与候选代码状态均不等于生产验收。


## 2026-12-25 10:51｜afterhours新HEAD测试夹具纠正

- 首轮补强CI失败（#76 Run 51712241182 / Job 159858898111；#79 Run 51712252181 / Job 159858935697），日志定位为测试夹具问题：默认fact_date设为UNKNOWN，正常fresh用例因此被guard拒绝；unknown负例漏定义brief变量。
- 已修正夹具：fresh正例默认当天fact_date + stale_input=false；unknown负例显式设置UNKNOWN并验证仍可展示但验收不fresh。
- #76新HEAD d4094c82531ef457602aba91d801db408a9edb4b / Run 51712435814 queued；#79新HEAD c449c1d513f4492f0da7aaf21f6bae8c2718e772 / Run 51712440025 queued。两个精确HEAD CI尚未完成，不提前宣称修复通过。
- 失败后已继续修正并排队新验证；无生产配置变更、无合并、无手动生产dispatch。


## 2026-12-25 10:52｜精确HEAD CI最终回执（修复后）

- 当前PR HEAD：#76 7512d8162fe582d03c0146405ab23674fba16069；#77 b1f91a8d94faafb4bcdc4dee8243328d5afa5585；#78 ea131cb4a4fa04000ed53b6dc54ae28b0776daf1；#79 712f8ad6b57808ecd01ce2634b910ff4feaaac42。
- 当前HEAD精确CI：#76 Run 51712453895 / Job 159859585698，76 tests OK；#77 Run 51712495191 / Job 159859715739，66 tests OK；#78 Run 51711762544 / Job 159857338518，76 tests OK；#79 Run 51712458518 / Job 159859600650，76 tests OK。各Job测试步骤及日志均回读，均Ran N tests / OK。
- 四条PR均0 behind、mergeable=true、Open/未合并、独立Review=0。#76/#79中间一次负例测试失败已记录，根因是测试夹具；修正后当前HEAD精确CI成功。
- #76/#79现要求U27各章节source manifest与source latest.json的published_at/data_date/fact_date/run_id逐项相等，stale_input与来源状态相符；stale/unknown可展示但不得令验收fresh。生产afterhours真实回执仍待自然运行。
- #77 runtime-data当前仍无cases.jsonl，仅有state.sqlite。normal无新案例物化空cases.jsonl、test文件隔离及快照白名单有候选CI/临时Git测试支持，但生产生成+后续workflow真实restore未闭合。
- #78单只茅台minute/query样本仅支持样本级手×100换算；科创板与深市样本、跨板块单位契约仍待。
- WAITING_RECEIPT：自然schedule/watchdog 11:07复查；U26真实cases.jsonl及后续restore待自然生产运行；#78跨板块样本待取得。等待不阻塞独立任务。


## 2026-12-25 16:27｜全盘续接状态（与PROGRESS同步）

- 最新main `d144bfd71369099460d3bd0bdf15070fc773aac2`；runtime-data `6101f3f31bc1a9cd1cc5eee88bf7c8759255cd87`，schedule Run `51751870745` / Job `159986407216`，workflow与快照回传成功。
- U28当日仍无prelayout业务receipt，latest仍为12-24；U28 latest/events/SQLite blob均未变化。U26生产cases.jsonl仍缺失。不得把workflow SUCCESS当作单元完成。
- #76–#79均有各自当前HEAD精确CI通过，但仍Open/未合并；U28自然运行、U26生产持久化、U13供应商单位跨板块验证和afterhours生产新鲜度仍待。
- 豆包T1–T5：T1未完成；T2/T3候选测试通过但未合入生产；T4没有真实外部AI身份/接受回执；T5仅文档候选。全局自学习与跨平台任务状态详见PROGRESS末尾2026-12-25 16:27复核记录。


## 2026-12-25 16:29｜U13供应商单位契约审查补充

- PR #78独立审查发现Tencent minute/query适配器保留原始累计量/累计额但未携带单位元数据；U13 VWAP对所有证券固定按手×100换算。
- 当前只有sh600519单只单时点样本支持该假设。50%异常值护栏不是单位验证；未知单位应保持VWAP UNKNOWN，不能推断。
- 具体源码blob、负例建议及跨板块验证矩阵已记录在PROGRESS与自学习文档，并评论PR #78。未改供应商代码、阈值或策略。


## 2026-12-25 16:31｜U26持久化/调度双根因补充

- 今日自然schedule清单无10:25 prelayout和15:10 afterhours；15:06 watchdog只补daily/close，16:02延迟schedule实际运行close（U14/U21），没有U26 receipt。
- main snapshot allowlist也未包含U26 cases.jsonl，PR #77候选已补入但未合并。生产文件缺失是“afterhours未运行 + allowlist缺项”两层，不把候选临时git测试说成生产restore。


## 2026-12-25 16:53｜最新运行与维修状态
- 当前main：`d144bfd71369099460d3bd0bdf15070fc773aac2`；最新自然schedule Run `51751870745`成功完成workflow和runtime-data快照回传，但U28最新业务输出仍停留12-24，U26生产`cases.jsonl`仍缺失。
- 当前维修主线PR #76/#77/#78/#79均为精确HEAD CI通过、Open未合并；旧#62/#63/#70/#71/#73基于旧main且已dirty，不作为当前集成路径。
- 当前验收仍分层：U28自然schedule/receipt/SQLite恢复待回执；U26自然afterhours/cases生成/runtime-data/下一workflow restore待回执；#78跨板块供应商单位待补证。详见`PROGRESS.md`。


## 2026-12-25｜维修PR集成顺序复核

- #76/#77/#78/#79均以当前main为base且各自精确HEAD CI通过，仍Open/未合并。
- 已逐项核对共享文件：#79在#76的afterhours检查基础上扩展receipt字段；#78的core/sources.py保留#76 schema guards并扩展Eastmoney适配器；#78工作流保留#77测试路径并增加U13/U14路径。
- 建议顺序：#76→#77→#78→#79；每步合并后回读共享文件并跑对应测试。当前只是审查建议，尚未合并。
- U28自然回执、U26生产cases.jsonl/下一workflow restore、U13跨板块供应商单位证据仍分层等待，不以PR CI替代生产验收。
- 全局自学习仓：#150/#151落后主干9提交且改动路径分离；#137/#139落后454提交，采取模块级提取，不盲目整支rebase。全局任务索引仍标记inventory incomplete。


## 2026-12-25 17:05 +08（Run 51759454895）｜自然运行恢复后的分组业务回执

- 最新自然schedule Run `51759454895` / Job `160010978744`，head/main SHA `d144bfd71369099460d3bd0bdf15070fc773aac2`，workflow SUCCESS；steps完整执行，非PRE_RUNNER。
- 实际运行参数：group=`daily`、mode=`normal`、phase=`afterhours`、trade_day=true。运行恢复了runtime-data中76份facts；分组receipt仅包含U03/U04/U05/U07/U10，五单元均status=success，fact_date=2026-12-25；日志没有U26/U28条目。
- 快照保存成功：164个文件、18.6MB，runtime-data新提交短SHA `31eb08a7`；完整分支HEAD回读为`31eb08a755753fca1415b769d0fecd579052e31b`。报告步骤显示“无新报告”；CI回执artifact ID `17838816568`，SHA256 `63b72b3bfeea58826ffb094776b3b8ee8f4c1bb3a9f83c582c8ef8a77f0705a8`。
- 本轮runtime-data树中U28 latest/events仍为12-24旧输出；U26 latest/events仍为12-24，生产`data/units/u26_learning/cases.jsonl`仍不存在。故该成功schedule只证明daily组五单元运行和快照保存成功，不代表U28 prelayout或U26 afterhours业务运行成功。
- 下一动作：保持U28/U26各自自然调度预约检查点；期间继续PR #76–#79审查/集成准备和全局自学习PR #152/#153迁移验证。不得用daily组成功替代U28/U26专属receipt，也不手动dispatch补造生产回执。
- 未执行：未手动dispatch/rerun、未修改cron/策略/Secret/通知、未合并PR、未写生产runtime-data；本次runtime-data保存由自然schedule自身完成。


## 2026-12-25 17:16｜维修与自学习并行状态

- 小艺维修PR #76–#79：共同base为当前main；四条精确merge-ref测试日志确认76/66/76/76项通过，均Open、mergeable、未合并且无正式Review。按共享文件依赖分步整合，不自动合并。
- 生产待验收：U28自然prelayout、U26自然afterhours/cases.jsonl持久化、#76/#79 afterhours业务receipt、#78跨板块单位契约。
- 全局自学习PR #152/#153/#154已在当前main上拆分迁移；最新Actions没有steps且日志不可取，状态为PRE_RUNNER_UNKNOWN，不归因代码失败。详见PROGRESS.md。


## 2026-12-25 17:18｜U28自然运行恢复

- U28自然schedule Run 51761559724 / Job 160017743166成功（实际延迟至17:17启动），写入68条观察/候选/内部推荐，并将5,584行全市场快照写入runtime-data。
- runtime-data commit：`930048a99ba263db0087b4a24e10429717968d7f`；U28 state.sqlite已随165文件快照保存。下一workflow恢复与SQLite完整性仍待验收；20日基线仍warming_up，不能标记完整生产验收。
- U26本轮未运行，cases.jsonl仍缺失；#76–#79和自学习#152–#154按各自依赖继续推进。


## 2026-12-25 17:20 +08｜U28/U26预约回执检查点确认

- U28预约 `6b2e2f83e3088191bf412ebeebc2ce78`：is_enabled=true、schedule_status=active、next_run_time=2026-12-28 10:40 Asia/Taipei、last_run=null。
- U26预约 `6b2e2f89cfdc81918efde2be04a4ca00`：is_enabled=true、schedule_status=active、next_run_time=2026-12-28 15:25 Asia/Taipei、last_run=null。
- 两项均为只读回执复核，不会手动dispatch或写生产数据；缺回执时记录WAITING_RECEIPT与fallback_route，继续其他无依赖任务。它们是预约检查，不是U28/U26业务已经运行的证据。


## 2026-12-25 17:22｜运行状态与下一检查点

- 当前main HEAD：`ec060450250005370177082320fd5dcf0b1a784f`。维修PR #76–#79保持Open/mergeable/未合并；精确merge-ref测试76/66/76/76通过，正式Review仍待处理。
- U28自然prelayout Run 51761559724成功：写入68条（watch37/candidate19/recommend12），80只K线成功，5584行全市场快照已保存，状态warming_up，基线未成熟。
- U26自然afterhours尚无当日receipt；runtime-data commit 31eb08a755753fca1415b769d0fecd579052e31b含U26 state.sqlite/latest/events但不含生产cases.jsonl，latest仍为2026-12-24。PR #77已实现候选修复并有66项测试通过，尚未合并。
- 17:47 Asia/Taipei预约只读复核U26自然afterhours/快照；不手动触发生产运行。等待不阻塞其他维修与自学习推进。


## 2026-12-25 17:28 +08｜自然运行与U26回执复核增量

- 当前main分支HEAD经GitHub branches API回读为 `d144bfd71369099460d3bd0bdf15070fc773aac2`；PR #75–#79的base_sha均为该提交，基线一致。此前README的 `ec060450...` 是文件blob SHA，不是commit SHA，已纠正口径。
- 自然schedule Run `51759454895` / Job `160010978744` 的真实日志显示：group=daily、mode=normal、phase=afterhours、trade_day=true；receipt仅含U03/U04/U05/U07/U10，均成功。该次不含U26，不能作为U26回执。
- 自然schedule Run `51761559724` / Job `160017743166` 为U28独立prelayout，业务receipt成功，runtime-data HEAD `930048a99ba263db0087b4a24e10429717968d7f`。U28状态已在前节记录；下一workflow restore仍待验证。
- runtime-data当前 `data/shared_pool/outputs/u26_learning/latest.json` 仍指向 `2026-12-24` / run_id `u26_learning-20261224224847-24fc85`；events.jsonl最后一条同为12-24。递归树确认U26目录只有state.sqlite，没有生产 `data/units/u26_learning/cases.jsonl`。
- U26状态：当日afterhours业务receipt未取得；生产cases文件及下一workflow restore未验收。预约17:47（Asia/Taipei）仍启用且尚未运行；预约不等于业务回执。下一自然检查点继续按U26合法afterhours schedule，不手动dispatch/rerun冒充自然运行。
- 本轮未修改生产调度/策略/Secret/权限/通知，未合并PR，未写生产runtime-data，未访问U08私有持仓。


## 2026-12-25 17:36 +08｜U13新浪资金源异常行隔离增量

- 继续审查小艺PR #78时发现新浪资金流排行/历史接口只验证顶层list，未验证每个元素为dict；异常元素会导致AttributeError穿透U13源级FetchError降级。
- 已在PR #78分支增加两处行级schema guard：`sina_moneyflow_rank_row_not_object`、`sina_moneyflow_history_row_not_object`，并新增两项非对象行回归测试。实现commit `9194663baaa6654e12ac9788a0201093b5fa8a7b`，测试HEAD `5a40cf67d7a5bc1a7cc4c8eeddabcbf7531c32a0`。Contents API回读确认写入；新HEAD尚无Actions Run，等待精确CI回执，不能沿用旧75 tests通过结论。
- PR #78仍Open/未合并；core/sources.py与#76共享，必须在整合时保留#76 P0 schema/JSON隔离修复，不并发合并。
- 自学习PR #152两个Job及#154一个Job最新HEAD CI均在Runner分配前失败：runner_id=0、runner_name空、steps=[]、日志BlobNotFound。分类为PRE_RUNNER_UNKNOWN/TESTS_NOT_RUN/ROOT_CAUSE_UNKNOWN，不归因代码测试失败；不重复空重试。
- U26 17:47（Asia/Taipei）自然回执预约仍待执行；此前已确认17:00 daily没有U26业务回执。预约未执行前不更新为完成。
- 未合并PR，未改生产调度/策略/Secret/权限/通知，未写生产runtime-data，未访问U08私有持仓。


## 2026-12-25 17:36 +08｜U13新浪异常行隔离精确CI验收

- PR #78独立审查发现新浪资金流排行/历史接口顶层list内若含非dict行，会因row.get/item.get抛出AttributeError，绕过U13源级FetchError降级。已增加两处行级schema guard及两项回归测试。
- 最新测试HEAD `5a40cf67d7a5bc1a7cc4c8eeddabcbf7531c32a0` 对应Run `51763777154` / Job `160024816121` SUCCESS；日志确认新增两项测试通过，全套78 tests / OK。该证据精确匹配HEAD。
- PR #78仍Open/未合并，独立Review与生产数据验收仍待完成；shared core/sources.py与#76依赖须按序整合，不能并发合并。新浪金额单位/方法未验证，东财字段属于供应商订单分类估算，不是实际主力账户流。
- 自学习PR #152两个Job及#154一个Job最新HEAD仍为PRE_RUNNER_UNKNOWN（runner_id=0、steps=[]、BlobNotFound），不把它们误记为测试失败或通过。U26 17:47自然回执预约仍待执行。
- 未合并PR、未改变生产调度/策略/Secret/权限/通知，未写生产runtime-data，未访问U08私有持仓。


### PR #76–#79共享文件整合顺序复核｜2026-12-25 17:38 +08

- 逐分支回读blob SHA确认：#76与#78的`core/httputil.py`不同（#76 b2e6c00…，#78 90d8316…），#78未携带#76 JSON异常归一化实现；两者`core/sources.py`也不同（#76 967fdf6…，#78 c32c71d…）。整合#78必须保留#76 FetchError/schema隔离。
- #77与#78的`.github/workflows/test-pre-layout.yml`不同（#77 8b24c47…，#78 00327d8…）；先保留#77 snapshot/receipt测试触发路径，再叠加#78 U13/U14测试路径。
- #76与#79的`ci/run_group.py`不同（#76 b030ee7…，#79 cf50ca5…），#79需在#76整合后刷新并保留G3 lineage增量。
- 建议顺序仍为#76→#77→#78→#79；不并发合并，不代表已授权合并。#78当前精确HEAD 78 tests通过，Review/Owner合并与生产验收仍待完成。


## 2026-12-25 17:40 +08｜PR #76–#79精确HEAD日志复核与自然调度接力

- 当前PR HEAD逐一回读并匹配精确SHA：
  - #76 `7512d8162fe582d03c0146405ab23674fba16069`：Run `51712453895` / Job `159859585698` SUCCESS；日志 `Ran 76 tests`。
  - #77 `b1f91a8d94faafb4bcdc4dee8243328d5afa5585`：Run `51712495191` / Job `159859715739` SUCCESS；日志 `Ran 66 tests`。
  - #78 `5a40cf67d7a5bc1a7cc4c8eeddabcbf7531c32a0`：Run `51763777154` / Job `160024816121` SUCCESS；日志 `Ran 78 tests`，包含新增新浪资金流异常行隔离测试。
  - #79 `712f8ad6b57808ecd01ce2634b910ff4feaaac42`：Run `51712458518` / Job `159859600650` SUCCESS；日志 `Ran 76 tests`。
- 四条PR均Open、非Draft、mergeable=true、未合并；正式Review仍为0。以上仅为精确分支HEAD测试回执，不等于main生产上线。共享文件依赖顺序维持#76→#77→#78→#79，不并发合并。
- 今日schedule事件回读：截至17:40 +08，最新自然schedule为Run `51761559724`（17:16，prelayout）；此前Run `51759454895`、`51758557429`虽workflow成功，但业务组为daily且未产出U26 receipt。17:47 U26自然回执预约仍待执行；不手动dispatch/rerun，不以预约代替业务回执。
- 当前main仍为 `d144bfd71369099460d3bd0bdf15070fc773aac2`；PR #75文档变更仅落在本PR分支，未合并。未改生产调度/策略/Secret/权限/通知，未访问U08私有持仓。


## 2026-12-25 17:42 +08｜afterhours自然补跑窗口规则复核

- main workflow `.github/workflows/scheduled-run.yml` blob `c060b7edcd8c590e4d550c212ebb66bc47c2fbd2`：afterhours cron 为 `10 7 * * 1-5`（Asia/Shanghai 15:10）；watchdog cron 为 `7,27,47 * * * 1-5`。
- main `ci/run_group.py` blob `c87f382f36de159a5c017f157778d52a85e3d85c`：afterhours组包含U14/U22/U23/U26/U27；`catchup_plan()` 在15:10–23:59若当天afterhours未运行，仍将afterhours列入补跑计划。
- 今日Actions自然schedule最新仍是17:16 prelayout Run `51761559724`；尚未观察到15:10 afterhours或其后watchdog实际补跑。17:47是下一自然watchdog检查点，预期核验实际schedule event、group=watchdog、catchup_plan是否含afterhours、五个单元receipt及runtime-data更新；这只是配置推导，不是未来运行成功承诺。
- 同时保留17:47只读预约，不能把预约、workflow success或watchdog success替代U26业务receipt。若自然补跑成功，再检查生产cases.jsonl和后续workflow restore；若未触发/未补跑，记录具体缺口并预约下一自然检查点，继续其他独立工作。
- 未手动dispatch/rerun，未改cron/生产配置/策略/Secret/权限/通知，未写runtime-data，未访问U08私有持仓。


## 2026-12-25 17:42｜本轮GitHub原始回读补证

- Actions API按 `event=schedule` 与当日创建日期检索，共8条自然schedule：Run IDs `51694664167`、`51743078963`、`51744383227`、`51749105909`、`51751870745`、`51758557429`、`51759454895`、`51761559724`；最新一条为17:16 prelayout。17:00附近的daily组Job `160010978744`完整执行且快照保存，但其业务receipt仅U03/U04/U05/U07/U10，不能作为U26 afterhours回执。17:16的prelayout Job `160017743166`也完整执行，输出为U28而非U26。
- runtime-data HEAD `930048a99ba263db0087b4a24e10429717968d7f`：`u26_learning/latest.json` blob `dc29bbec7be670ecb11a4968ba84e9ffe2493f82`仍指向2026-12-24 22:48:52 / run_id `u26_learning-20261224224847-24fc85`；`events.jsonl` blob `f68cf01c5b5332eb4622d1f103adebaa476519cf`末条仍为12-24；`state.sqlite` blob `0598500fa32bc1015de876fbfbb83529b937fff8`存在；生产 `cases.jsonl` 不存在。
- 17:42核查结论：**U26当日自然业务回执未取得**，案例文件生成与跨workflow restore未验收。17:47 watchdog是下一自然检查点，届时须以真实schedule run/job日志、实际group/catchup_plan、五单元receipt、runtime-data新commit及后续workflow恢复共同验收。若无补跑，记录缺口并预约下一个自然窗口；继续并行工作，不手动dispatch/rerun。
- T2同步：PR #78 HEAD `5a40cf67d7a5bc1a7cc4c8eeddabcbf7531c32a0` / Run `51763777154` / Job `160024816121` 精确CI 78 tests / OK；新浪非对象行schema guard已验证。跨板块/单位契约仍待补证，PR未合并、Review/生产验收未完成。
- 本次只读核查；未合并PR、未改生产调度/Secret/权限/策略/通知，未访问U08私有持仓。


## 2026-12-25 17:49 +08｜17:47自然watchdog复核（只读）

- GitHub Actions REST `event=schedule` 当日查询仍为76条总记录；最新自然Run仍是 `51761559724`（2026-12-25 17:16 Asia/Taipei，prelayout）。17:47目标窗口之后没有新schedule Run；因此本轮未出现可证明的自然watchdog事件，不能声称group=watchdog或取得实际catchup_plan。
- 代码配置仍显示watchdog cron `7,27,47 * * * 1-5`，`SCHEDULE_MAP`将其解析为watchdog；`catchup_plan()`在15:10–23:59且当天afterhours未完成时会将afterhours列入计划。但这是代码规则，不是本次执行回执。由于没有17:47 workflow/job，U14/U22/U23/U26/U27五个业务receipt均未产生/未取得。
- runtime-data分支HEAD仍为 `930048a99ba263db0087b4a24e10429717968d7f`。U26 `latest.json`仍为2026-12-24 22:48:52（run_id `u26_learning-20261224224847-24fc85`，blob `dc29bbec7be670ecb11a4968ba84e9ffe2493f82`）；`events.jsonl`最后记录仍为12-24（blob `f68cf01c5b5332eb4622d1f103adebaa476519cf`）；`state.sqlite`存在（blob `0598500fa32bc1015de876fbfbb83529b937fff8`）；生产 `data/units/u26_learning/cases.jsonl`在runtime-data tree中不存在。未发生U26新写入，因此没有可供下一独立workflow验证的新增文件/SQLite快照；restore连续性保持未验收，而不是判为恢复失败。
- **下一自然检查点：18:07 Asia/Taipei watchdog**（UTC 10:07）。到点后只读核对真实schedule event、workflow/job日志、实际group/catchup_plan、五单元业务receipt和runtime-data新HEAD；若U26产出cases.jsonl，再在其后的下一独立workflow检查restore文件与SQLite连续性。等待不阻塞T1–T5其他独立工作。
- 边界：没有手动dispatch/rerun，没有合并PR，没有修改cron/策略/Secret/权限/通知，没有写runtime-data，没有访问U08私有持仓。


## 2026-12-25 17:59 +08｜自然schedule缺失边界复核

- 仓库元数据确认 `xiaoyi-astock` Public、default branch=main；`xiaoyi-scheduled-run` workflow id `462675744` 状态active，不是disabled。
- 当日 `event=schedule` 仍只有8条自然运行，最新Run `51761559724`（17:16 Asia/Taipei）；17:47之后及17:59复核时均无新schedule事件。当前只能排除workflow被禁用，不能推断GitHub schedule平台根因、quota或权限根因；分类 `SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`。
- runtime-data HEAD `930048a99ba263db0087b4a24e10429717968d7f`；U26 latest/events仍为12-24，state.sqlite存在，生产cases.jsonl不存在。未发生新U26产出，下一workflow restore无法验收。
- Issue #74已追加本轮原始证据评论 `8062899218` 并回读。18:07 Asia/Taipei自然检查点已创建，Automation `6b2e3dd50b4881919fc9c0f6deca8973`；预约不是运行回执。
- 未手动dispatch/rerun、未合并PR、未改workflow/cron/生产策略/Secret/权限/通知、未写runtime-data、未访问U08私有持仓。


## 2026-12-25 18:07 +08｜18:07自然schedule复核与维修并行接力

- 18:07:19 Asia/Taipei直接查询Actions API：当日event=schedule仍只有8条，最新Run `51761559724`（17:16 prelayout）；18:07窗口无新Run。仓库Public/default main、`xiaoyi-scheduled-run` workflow active；仅能分类 `SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`，不能推断平台、quota或权限根因。
- runtime-data HEAD仍为 `930048a99ba263db0087b4a24e10429717968d7f`。U26 latest/events仍为12-24；state.sqlite存在；生产cases.jsonl不存在。没有U26新生产输出，下一workflow restore无对象可验，状态继续WAITING而非restore failure。
- PR #76–#79当前精确HEAD仍分别为 `7512d8162fe582d03c0146405ab23674fba16069` / `b1f91a8d94faafb4bcdc4dee8243328d5afa5585` / `5a40cf67d7a5bc1a7cc4c8eeddabcbf7531c32a0` / `712f8ad6b57808ecd01ce2634b910ff4feaaac42`，对应精确HEAD测试为76/66/78/76项成功；四条仍Open、未合并、无正式Review。测试只代表候选分支。
- PR #76新增独立COMMENT审查（review 6506562521）：要求澄清afterhours完成判定为何仅检查U22/U23/U26/U27，而afterhours组还包含U14；建议补U14缺失/failed负例或明确排除理由。未提交批准/拒绝，不合并。
- PR #77代码检查确认生产cases.jsonl白名单、无新案例时touch空文件、test模式隔离cases.test.jsonl；临时git snapshot/restore测试不能替代生产生成与下一自然workflow restore。
- PR #78仍仅有样本级Tencent手×100假设和provider-specific资金流估算；未形成跨板块单位契约，资金流不冒充真实主力账户净流。
- 安全边界不变：无手动dispatch/rerun、无合并、无生产配置/策略/Secret/权限/通知变更、无runtime-data写入、无U08访问。


### 18:09 +08｜Review计数更正
- PR #76 review `6506562521`已由GitHub Review API回读为 `COMMENTED`（review ID `PRR_kwDOWb5OA88AAAABg9JD2Q`，2026-12-25T10:08:36Z），不是“正式Review=0”。#76当前有一条COMMENTED审查，尚无APPROVED；#77/#78/#79本轮仍未见正式Review。四条PR仍Open/未合并。


## 2026-12-25 18:11 +08｜18:07自然watchdog最终复核（只读）

- Actions `event=schedule`按当前main精确HEAD `d144bfd71369099460d3bd0bdf15070fc773aac2`查询：目标18:07（UTC 10:07）之后没有新的schedule Run。今日已观察到的自然schedule仍为此前8条，最新可回读Run `51761559724` / Job `160017743166`；日志时间17:17–17:18 +08，`EVENT_SCHEDULE=25 2 * * 1-5`，实际 `group=prelayout`、`mode=normal`、`phase=afterhours`，仅U28成功（watch=37、candidate=19、recommend=12；broad_snapshot_rows_written=5584）。这不是18:07 watchdog，也不是afterhours业务组。
- 同日最近daily Run `51759454895` / Job `160010978744`实际group=daily，仅U03/U04/U05/U07/U10成功；不是U14/U22/U23/U26/U27。两条workflow的job steps均完成，日志可读；但目标18:07没有Run，因此没有该目标的workflow/job/steps/logs，也没有实际watchdog `catchup_plan`回执。静态代码计划不得冒充本次执行计划。
- 分类严格拆分：① `SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`：18:07自然schedule事件未出现，workflow active/default main/Public仅排除workflow disabled，不能推断平台/quota/权限根因；② `BUSINESS_NOT_RUN_OR_NOT_RECEIPTED`：目标watchdog及afterhours组未实际执行，U14/U22/U23/U26/U27均无本轮业务receipt；③ `DATA_NOT_MATERIALIZED`：runtime-data未出现本轮U26新数据；④ `RESTORE_NOT_TESTABLE_YET`：没有新cases文件/新SQLite快照可供下一独立workflow恢复验收，不等于restore失败。
- runtime-data分支文件回读仍为：U26 `latest.json` blob `dc29bbec7be670ecb11a4968ba84e9ffe2493f82`，data_date=2026-12-24、published_at=2026-12-24 22:48:52、run_id=`u26_learning-20261224224847-24fc85`、new_cases=15；`events.jsonl` blob `f68cf01c5b5332eb4622d1f103adebaa476519cf`末条同为12-24；`state.sqlite` blob `0598500fa32bc1015de876fbfbb83529b937fff8`存在，base64解码前缀为SQLite format 3；生产 `data/units/u26_learning/cases.jsonl`仍404不存在。未执行SQLite integrity_check或跨workflow restore，不能称完整性/恢复已通过。
- 下一自然检查点：**2026-12-25 18:27 Asia/Taipei（UTC 10:27）**，只读核对新的 `event=schedule`、真实group/catchup_plan/receipt和runtime-data HEAD；若出现U26 cases.jsonl，继续等下一条独立workflow验证同一cases文件与SQLite恢复。18:07检查未触发不是业务失败，也不暂停T1–T5其他READY工作。
- T1–T5并行接力：继续#76 afterhours U14成员验收边界、#77生产cases持久化实现/测试审查、#78 U13/U14供应商单位与样本覆盖、#79事实血缘审查；外部Review/生产回执等待独立登记，不让U26等待阻塞其他任务。#76已有1条COMMENTED（6506562521）而非APPROVED；#77/#78/#79尚未见独立批准。
- 安全边界：未手动dispatch/rerun，未合并PR，未改生产cron/策略/Secret/权限/通知，未写runtime-data，未访问U08私有持仓。


## 2026-12-25 18:19 +08｜PR #77/#78独立审查新增安全与数据质量边界

- PR #77 HEAD `b1f91a8d94faafb4bcdc4dee8243328d5afa5585`：COMMENT review `6506632832`指出snapshot._stage对U26 cases.jsonl的copy2默认跟随symlink，可能由U26白名单路径链接到U08私有文件而绕过目录排除。要求禁止symlink、resolve限制在单元目录内并补跨目录symlink负例。当前未修复/未合并。
- PR #78 HEAD `5a40cf67d7a5bc1a7cc4c8eeddabcbf7531c32a0`：COMMENT review `6506630978`指出Eastmoney CNY与Sina provider_native_unverified历史记录可能跨日期混入同一窗口，聚合器不校验单位却可能标complete。要求拒绝/分组混合单位并补负例。当前未修复/未合并。
- PR #76 COMMENT review `6506562521`仍待回应：afterhours组含U14，但消费者验收只检查U22/U23/U26/U27，需明确边界或补U14负例。
- 三条均为COMMENTED，不是APPROVED或REQUEST_CHANGES。CI通过不替代Review及生产验收。
- 生产边界不变：无runtime-data写入、无U08访问、无合并、无生产调度/策略/Secret/权限/通知变更。


## 2026-12-25 18:20 +08｜PR #79 G3错误血缘独立审查

- PR #79 HEAD `712f8ad6b57808ecd01ce2634b910ff4feaaac42`：COMMENT review `6506640112`指出UnitBase.run内部分析异常有error_type/error_frame，但run_group.run_units的构造异常/close异常只写error字符串，结构化错误字段会丢失；close异常还可能覆盖原run错误。建议统一异常归一化并补constructor/close负例，保留primary与cleanup错误。
- Review API回读为COMMENTED，不是批准/修改请求；尚未修复/未合并。
- #76/#77/#78/#79均有独立COMMENTED审查意见；逐条等待作者回应/新HEAD并复核修复与精确CI。未批准/合并任何PR。


## 2026-12-25 18:27 +08｜18:27自然watchdog复核

- Actions API按event=schedule筛选：截至18:27窗口无新schedule Run。今日最新自然Run仍为 `51761559724`（17:16 +08），Job `160017743166` SUCCESS；日志确认 `EVENT_SCHEDULE=25 2 * * 1-5`、实际group=`prelayout`、U28成功。不能将其当成watchdog/afterhours运行；无18:27 Run/Job/steps，因此没有实际catchup_plan或afterhours业务receipt。
- runtime-data HEAD仍为 `930048a99ba263db0087b4a24e10429717968d7f`。U26 latest/events仍为12-24 run `u26_learning-20261224224847-24fc85`、new_cases=15；state.sqlite存在，生产cases.jsonl不存在。
- U14 market_feed已于16:02:57 +08产出当日数据（run `u14_market_feed-20261225160210-2c7b26`，5584 symbols，quality=ok）；U22/U23/U26/U27仍指向12-24 22:48附近，缺少12-25 afterhours消费者回执。没有U26新生产cases文件，下一workflow restore无对象可验，WAITING/NOT_TESTABLE，不判成功或失败。
- 不推断quota/权限/平台根因；不手动dispatch/rerun、不合并、不改生产cron/策略/Secret/权限/通知、不访问U08。


## 2026-12-25 18:29 +08｜PR #76–#79四项独立审查意见候选修复回执

本轮在四条候选分支补齐修复和负例，均已精确HEAD CI成功；PR仍Open/未合并，Review均为COMMENTED、无APPROVED：
- #76 U14 producer receipt/latest/fact当日质量校验 + U22/U23/U26/U27消费者与U27简报来源新鲜度：HEAD `598a395bb2cacd2600333ddc7e2a7ca0202c4d8f`，Run `51770462504` / Job `160046349802`，79 tests OK。
- #77 snapshot拒绝symlinked units根目录/单元目录/白名单文件并限制resolve在单元目录，补U26指向U08私有文件/目录负例：HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`，Run `51769931907` / Job `160044591214`，68 tests OK。
- #78 强制provider/source/amount_unit/flow_definition契约，跨供应商/单位/定义窗口标mixed_provider_contract，Sina未知单位标unit_unverified并不输出净额；HEAD `cb3df6396ab5af614e0655ca333cd6f0d9751a7a`，Run `51770063991` / Job `160045017053`，81 tests OK。中间HEAD曾因旧fixture缺字段失败，修正fixture后新HEAD成功，保留失败记录。
- #79 run_group构造/关闭异常统一结构化error_type/error_frame，cleanup错误不覆盖primary，补constructor/close/双异常负例：HEAD `b4ce65f1f345d6b5a5c08e8b520a9e638ca0996e`，Run `51770150081` / Job `160045309849`，79 tests OK。
- 四条PR最终均Open、非Draft、未合并、mergeable=true；COMMENTED不是APPROVED。候选CI不代表main生产上线。U26真实生产cases.jsonl和下一workflow restore仍待自然回执。


## 2026-12-25 18:49 +08｜四项审查回应与Runner证据复核

- #76 afterhours边界：HEAD `8ed7fbd08d8e2adbb924606fb374383a910bdef6`，Run `51772715570` / Job `160053679722`，精确HEAD测试步骤SUCCESS，日志 `Ran 80 tests`。U14是producer，仍要求success receipt、run_id绑定latest、当日market_all且quality=ok；U22/U23/U26/U27是四个输出consumer。自然afterhours生产receipt仍待。
- #77 U26快照隔离：HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`，Run `51769931907` / Job `160044591214`，`Ran 68 tests` / OK。拒绝symlinked units根、unit目录和白名单文件，resolve必须留在unit目录；含U26 cases.jsonl/目录指向U08私有路径负例。runtime-data无生产cases.jsonl，跨workflow restore NOT_TESTABLE_YET；未访问U08。
- #78 U13单位契约：HEAD `5774663b33c50f2f71fb90dbdf642e03a1d7ab72`，Run `51771912606` / Job `160051045998`，`Ran 89 tests` / OK。跨vendor/amount_unit/flow_definition混合拒绝求和并置金额null；Sina native未验证单位保持unit_unverified。真实跨板块供应商契约样本仍待。
- #79 G3外围异常血缘：HEAD `b5c25410491ae70e03e0c6e0407be3e704ed5c08`，Run `51772978882` / Job `160054545950`，`Ran 83 tests` / OK。constructor/close/primary+cleanup双失败结构化回执通过；cleanup不覆盖primary；afterhours helper/tests与#76一致。
- 四条代码PR均Open/未合并；Review API只有作者本人COMMENTED，无独立APPROVED。候选CI不等于main上线或生产回执。
- #152 HEAD `862438c1207f25a1c5dce8ba7b3d113920c7e820`：Runs `51763317427`/`51763317400`，Jobs `160023370215`/`160023370055`；#154 HEAD `3503da1c2c49f5e9580382ebbb06a69db39d5752`：Run `51763259806` / Job `160023200365`。本轮Job steps均为空，日志下载返回BlobNotFound；无有效Runner/测试回执，分类PRE_RUNNER_UNKNOWN / TESTS_NOT_RUN / ROOT_CAUSE_UNKNOWN。旧HEAD结果不移植为新HEAD通过。
- 依赖顺序#76→#77→#78→#79；不合并、不改生产代码/调度/策略/Secret/权限/通知、不访问U08。等待自然afterhours、U26 cases/restore、跨板块样本及独立Review不阻塞其他READY任务。

## 2026-12-25 19:07 +08｜19:07自然watchdog首轮回读

- 19:07:02 +08查询GitHub Actions `event=schedule` 最新5条Run，最新仍为Run `51761559724`（17:16 +08，实际group=prelayout/U28）；截至本次查询未返回19:07新Run。该结果只表示当前API回读时尚未观察到新Run，不推断调度根因，也不把尚未出现的Run判为失败。
- runtime-data HEAD仍为 `930048a99ba263db0087b4a24e10429717968d7f`（17:18 snapshot）。U26目录经GitHub contents API回读仅有 `state.sqlite`，正式 `cases.jsonl`仍不存在；因此T1生产生成/保存/下一独立workflow restore仍WAITING_RECEIPT/NOT_TESTABLE。
- PR #75–#79仍Open、未合并、mergeable=true。精确当前HEAD：#75 `998d73b0d20fee2a8829504347c1816b3ae7ace9`；#76 `8ed7fbd08d8e2adbb924606fb374383a910bdef6`；#77 `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`；#78 `5774663b33c50f2f71fb90dbdf642e03a1d7ab72`；#79 `b5c25410491ae70e03e0c6e0407be3e704ed5c08`。
- 当前HEAD检查：#76/#77/#78/#79 unit-tests均completed/success（分别80/68/89/83 tests）；#75当前HEAD未发现check-run。Review API：#75无Review；#76–#79只有作者本人COMMENTED，无独立APPROVED。候选CI通过不代表生产上线。
- 19:07预约任务已提前于19:02完成并显示finished/disabled，不能再视为待执行；第二段19:27只读复核仍active，next=19:27 +08。保持不手动dispatch/rerun/cancel、不合并、不改生产配置、不访问U08。
- 当前处理：T1/T3继续等自然afterhours及业务receipt；T2真实VWAP异常和T4结构化错误候选均已通过当前HEAD CI但待审查/上线；T5文档同步在本分支持续更新。等待不阻塞其他独立工作。


## 2026-12-25 19:09 +08｜自动复核报告回读与审查闭环复核

- 重新读取19:07预约自动化的完整结果：该复核实际于19:02:20启动、19:04:40完成（run id `36b81344-0624-8327-acdf-67e9f14f7cd1`）。报告确认最新自然schedule Run `51761559724`虽phase标记afterhours，但实际group为`prelayout`，仅运行U28；不能把phase误认成group，更不能算U14/U22/U23/U26/U27业务回执。该Run workflow success、job success、U28 success均不替代目标组验收。
- 19:08:56再次直接回读Actions `event=schedule`最新20条，最新仍是Run `51761559724`；当前API回读未见19:07后新Run。runtime-data HEAD仍为`930048a99ba263db0087b4a24e10429717968d7f`，U26生产目录仍只有state.sqlite，cases.jsonl不存在。T1生产生成→snapshot→下一独立workflow restore仍WAITING/NOT_TESTABLE。
- 重新逐项回读PR #76–#79的完整讨论时间线，原COMMENT审查点均有候选修复回执：#76补U14 producer receipt缺失/failed/过期fact/错误fact结构负例（80 tests）；#77补cases.jsonl及目录symlink逃逸到U08的拒绝和隔离负例（68 tests）；#78补跨provider/amount_unit/flow_definition混合拒绝聚合、未知单位UNKNOWN及VWAP异常保护（89 tests）；#79补constructor/run/close结构化错误、primary+cleanup双异常和U14 producer负例（83 tests）。以上均为候选分支精确HEAD CI，不是生产上线。
- Review API仍只有仓库所有者本人对#76–#79提交的COMMENTED审查记录，未见独立APPROVED；#75无Review。不得将作者自己的COMMENTED作为独立批准。
- 再核对main：旧基线`d144bfd71369099460d3bd0bdf15070fc773aac2`至`60d4f51fe740f12debdd6a95a0da74f79740cced`比较结果ahead=4、behind=0、files=[]。这4条提交没有净文件变化，当前PR base仍显示d144旧SHA不构成文件冲突证据；不为纯历史差异rebase，不改写PR分支。
- 19:27只读复核仍active，next=19:27 +08。保持只读自然观察，不手动dispatch/rerun/cancel、不合并、不改Cron/Secret/策略/通知/runtime-data、不访问U08私有数据。
- 下一步并行：等待19:27复核检查新自然Run；其他工作继续保持PR候选代码和文档一致性，不重复修已通过的负例。若仍无目标组回执，登记为调度事件未观察/根因未知，不能凭空推断为权限、quota或业务失败。


补充E-54实证：读取自然Run 51761559724的原始Job日志，EVENT_SCHEDULE=`25 2 * * 1-5`（北京时间计划10:25），实际脚本17:17:00启动，延迟约6小时52分钟；实际group=prelayout、phase=afterhours、U28成功。phase不等于group。该样本支持schedule严重延迟现象，但不能单独确定19:07 watchdog未出现的具体原因；仍标记ROOT_CAUSE_UNKNOWN。详细证据和后续授权边界见ERRORS.md的E-54增量记录。


## 2026-12-25 19:11 +08｜19:07自然watchdog窗口复核（只读生产证据）

- GitHub Actions API按 `event=schedule`、创建日期 `2026-12-25` 回读：今日共8条schedule Run；最新仍为 `51761559724`（2026-12-25 09:16:49Z / 17:16:49 +08），其后截至19:11未观察到19:07 watchdog窗口对应的新Run。目标状态：`SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`。不推断quota、权限或平台根因。
- 最新自然Run `51761559724` workflow `xiaoyi-scheduled-run`、head `d144bfd71369099460d3bd0bdf15070fc773aac2`、Job `160017743166` SUCCESS；steps 1–9均完成。原始Job日志：`EVENT_SCHEDULE=25 2 * * 1-5`，该cron对应计划北京时间10:25，实际启动17:17:00 +08，延迟约6小时52分，输出 `group=prelayout`、`phase=afterhours`、`status=done`，仅U28 `u28_pre_layout` success。phase字段不能替代实际group；该Run不是watchdog，也不是U14/U22/U23/U26/U27 afterhours回执。
- 19:07目标窗口没有Run，因此没有该窗口的Job、steps、日志、EVENT_SCHEDULE、group、catchup_plan或业务receipt；不得填造或从其他Run移植。
- workflow元数据回读：`.github/workflows/scheduled-run.yml` state=active，默认分支main；静态watchdog cron为 `7,27,47 * * * 1-5`。配置存在与自然事件实际出现是两类证据。
- runtime-data HEAD：`930048a99ba263db0087b4a24e10429717968d7f`。最近可见watchdog日志 `ci_watchdog_20261225_150651.json`（15:04:45–15:06:51 +08）记录实际 `group=watchdog`、`catchup_plan=[daily, close]`；该历史Run含U14 producer receipt（5584 symbols、56 pages、quality status=ok），但没有U22/U23/U26/U27 receipts。它不是19:07窗口的替代证据。
- 业务latest逐项回读：U14为12-25 16:02:57、data_date=12-25、run `u14_market_feed-20261225160210-2c7b26`、quality=ok、5584 symbols；U22仍为12-24 22:48:47；U23仍为12-24 22:48:47；U26仍为12-24 22:48:52、new_cases=15、verified success=7/fail=1/pending=7；U27仍为12-24 22:48:52，brief为 `reports/daily_brief_2026-12-24.md`。U22/U23/U26/U27均无12-25新业务latest。
- U26 runtime-data：`data/units/u26_learning/state.sqlite`存在（blob `0598500fa32bc1015de876fbfbb83529b937fff8`）；生产 `data/units/u26_learning/cases.jsonl` 不存在。U26 events.jsonl最新仍为12-24 run `u26_learning-20261224224847-24fc85`。没有新生产cases.jsonl，本轮不启动也不宣称下一独立workflow restore验证；状态 `WAITING_RECEIPT / NOT_TESTABLE`，无case key/revision可核验。
- 后续：等待下一自然schedule窗口；若自然U26产出生产cases.jsonl，记录其case key/revision与文件SHA，再由下一独立workflow的restore日志/回执核验。等待不阻塞其他READY任务。
- 安全边界：未手动dispatch/rerun，未合并PR，未修改生产cron/策略/Secret/权限/通知，未访问U08私有持仓。本文档更新仅发生在PR #75候选分支；不是main生产部署。


## 2026-12-25｜T1–T5 PR共享文件集成兼容性复核

- 只读列出PR变更路径：#75=5、#76=9、#77=11、#78=16、#79=12。共享路径不自动等于冲突，已逐文件比较当前分支blob及关键内容。
- #76/#78：`core/httputil.py`与`tests/test_fetch_json_isolation.py` blob完全相同；`core/sources.py`虽不同，但`market_page`、`boards`、`tencent_minute`三个共享JSON隔离函数内容相同，#78在此基础上增加U13 Eastmoney/Sina资金流适配器，属于扩展版，集成时保留#78完整文件，不能用#76整文件覆盖。
- #76/#79：`tests/test_afterhours_liveness.py`与`units/u27_display.py` blob完全相同；`ci/run_group.py`有差异，#79保留相同afterhours验收逻辑并叠加G3 constructor/run/close结构化异常及cleanup_error字段。集成时以#79完整文件保留G3，不得用#76整文件覆盖。
- #77/#78：`.github/workflows/test-pre-layout.yml`不同；逐行核对#77全部paths均包含在#78，#78额外包含U13/U14相关触发路径，因此#78为触发路径扩展版。
- #76–#79均修改PROGRESS.md；#76/#77同时改ERRORS.md；这些文档冲突统一留到代码PR集成完成后由#75最后合并，避免早期文档覆盖。依赖顺序维持#76→#77→#78→#79→#75。
- 当前精确HEAD候选CI日志已回读：#76 80 tests OK、#77 68 tests OK、#78 89 tests OK、#79 83 tests OK；五个PR仍Open/未合并，未见独立APPROVED。以上是集成准备与候选CI，不是合并或生产验收。
- 安全边界：本轮仅读取PR变更路径、分支文件与CI日志；没有合并、rebase、改写代码分支、改生产配置或访问U08私有数据。


## 2026-12-25｜T2腾讯分时成交量单位补充抽样

- 只读查询腾讯公开分钟接口（`https://web.ifzq.gtimg.cn/appstock/app/minute/query?code=sh600519` 与 `...code=sh600000`），响应交易日均为2026-12-25。
- 贵州茅台（sh600519）14:42末条可用tick：price=1535.00、cum_volume=17965、cum_amount=2,750,156,618；按“手×100股”换算VWAP约1531.60，和价格量级一致。
- 浦发银行（sh600000）接口返回末条可用tick 11:07：price=10.94、cum_volume=196761、cum_amount=215,234,014；按“手×100股”换算VWAP约10.94，和价格量级一致。
- 这两个样本都属于沪市普通股票，只能作为两个沪市样本对“成交量按手计”的交叉支持；不是供应商正式单位契约，也不构成科创板/创业板/北交所验证。sh688256、sz300750本次接口抓取未能成功，不能补写为已验证。
- 因此#78仍保留单位假设标签与±50%离群保护；跨板块单位契约状态保持UNKNOWN，不扩大为全市场已验证。后续需要至少覆盖沪市、深市主板、创业板、科创板（及适用时北交所）的同步样本，并对照独立成交额/成交量口径后，才能考虑将单位声明升级为已验证。
- 本轮仅公开接口只读采样与文档更新；未改资金流算法、未放宽UNKNOWN、未写runtime-data、未合并PR。


## 2026-12-25｜PR与main当前基线差异复核

- 当前main HEAD为`60d4f51fe740f12debdd6a95a0da74f79740cced`。PR #76/#77/#78/#79相对该HEAD分别为33/32/25/27 ahead、均4 behind；PR #75为233 ahead/4 behind。不能只沿用PR原base SHA上的mergeable状态。
- 进一步比较旧共同基线`d144bfd71369099460d3bd0bdf15070fc773aac2`至当前main：4 commits ahead、0 behind、changed files=[]。说明这4个main提交没有文件树差异；但GitHub比较仍显示PR分支历史落后4提交。集成前仍须按依赖顺序重新检查PR base/mergeability和精确CI，不能仅凭changed files=[]直接合并。
- 当前PR状态仍Open/未合并；本轮不擅自rebase、更新base或合并。由Owner在独立审查和集成窗口授权后处理。


## 2026-12-25｜U26 runtime-data与afterhours组二次核验（19:20 +08）

- runtime-data分支树（248 paths）只包含`data/units/u26_learning/state.sqlite`，未包含正式`data/units/u26_learning/cases.jsonl`；共享池U26只有`events.jsonl`与`latest.json`。events最后一条published_at为2026-12-24 22:48:52，run_id=`u26_learning-20261224224847-24fc85`，new_cases=15、success=7、fail=1、pending=7、library_total=15。没有2026-12-25 U26案例生成回执。
- 当日最近watchdog日志`ci_watchdog_20261225_150651.json`实际started_at=15:04:45、finished_at=15:06:51 +08，group=watchdog、phase=afterhours、catchup_plan=[daily, close]；receipts只有U03/U04/U05/U07/U10/U14/U21，没有U22/U23/U26/U27。U14 producer receipt为5584 symbols、56 pages、quality/coverage状态ok。该日志不是目标afterhours业务组回执。
- 两个较早watchdog日志（04:19:06、08:32:56）均status=skipped、catchup_plan=[]、receipts=[]。
- main当前`ci/run_group.py`明确afterhours组成员为U14/U22/U23/U26/U27；`scheduled-run.yml`的schedule事件由EVENT_SCHEDULE映射组，workflow_dispatch的group默认值afterhours不能反推schedule事件组。最新Actions schedule Run仍为51761559724（北京时间17:16:49创建），job日志group=prelayout、phase=afterhours，只运行U28；截至19:19:57 +08没有新watchdog或afterhours自然Run。
- #77候选分支的U26实现会在无新案例时先touch正式cases.jsonl；snapshot.py白名单显式包含该文件，排除测试文件与U08私有数据。候选测试覆盖save→独立clone/restore、空文件、测试文件隔离及symlink隔离；但这些仅为候选分支单测，不是生产真实闭环。
- 结论：T1生产cases.jsonl生成、runtime-data快照保存、下一独立Workflow restore三步仍未验证；T3真实afterhours验收仍WAITING。预约19:27 +08复核保持启用，等待自然Run，不手动dispatch。


## 2026-12-25｜T1主线与#77候选差异根因定位

- 直接比较main与#77候选文件：main的`units/u26_learning.py`在`new_cases`为空时直接返回skipped，不创建cases.jsonl；只有存在新案例时才以append方式打开文件。main的`ci/snapshot.py`仅复制每个单元的state.sqlite/config.json，没有U26案例文件白名单。
- #77候选在U26增加按运行mode分离的`cases.jsonl/cases.test.jsonl`，并在分析开始时创建对应文件，即使无新案例也会留下空正式文件；snapshot增加U26正式cases.jsonl allowlist，并拒绝单元目录/文件symlink逃逸，排除测试文件与U08私有数据。
- 因此当前生产runtime-data缺少cases.jsonl与main代码机制一致，是可由#77候选修复的明确缺口，不是仅凭runtime-data缺文件推断运行故障。候选分支尚未合并部署，所以生产现状仍保持原样。
- 候选测试证明本地模拟save→独立clone/restore的文件保留路径；尚缺生产自然afterhours执行、实际snapshot commit包含该文件、下一独立workflow restore后的文件内容/哈希回读三个运行证据。T1不能提前关闭。


## 2026-12-25｜U14生产JSONDecodeError与#76候选修复映射

- runtime-data日志`data/logs/ci_intraday_20261225_165509.json`：group=intraday，started_at=16:53:46、finished_at=16:55:09 +08；U14 status=failed，error=`JSONDecodeError: Expecting value: line 1 column 1 (char 0)`。同组U01/U02/U06/U09/U11/U13/U18/U19/U20均success，说明异常被限制在U14单元，没有扩散为全组失败。
- 同日U14另有成功回执：watchdog 15:04:45–15:06:51、close 16:02:10–16:03:07；但不能用其他时段成功覆盖16:53这次真实失败。
- main U14已有针对`sources.FetchError`的分页、市场计数、指数、板块局部捕获与降级；但main的`core.httputil.fetch_json`会把空/非JSON响应的原始JSONDecodeError直接抛出，未进入这些FetchError分支。
- #76候选将空JSON、错误JSON、错误编码/类型等规范化为`FetchError`，诊断信息限制长度并保留content_type；新增测试覆盖空响应、HTML错误页、非JSON正文、JSONP、错误schema及content-type。故它与这条真实U14故障直接对应：使来源异常进入U14已有局部降级，而不是逃逸成整单元failed。
- 状态边界：#76候选精确HEAD的80 tests CI成功，但未合并部署；生产U14 JSONDecodeError尚未证明修复。需要部署后再观察相同来源异常是否转为FetchError并保持其它来源/单元运行，不能仅凭单测关闭。


### E-55运行证据补充（Actions原始Job日志回读）
- 对应自然schedule Run `51758557429` / Job `160008064950`，workflow job日志实际执行`ci/snapshot.py restore`成功（facts解压76份），随后`EVENT_SCHEDULE=5 2,3,5,6 * * 1-5`、`IN_GROUP`为空，由SCHEDULE_MAP映射为intraday；U14于16:54:05 +08失败，最终summary仍为group=intraday，snapshot save步骤随后启动。日志原文确认U14错误为JSONDecodeError，非仅runtime-data二次摘要。
- 该Run整体结论success只表示workflow步骤正常完成；业务receipt中U14 failed，不能把Actions绿色Run等同于U14业务成功。


## 2026-12-25 19:27 +08｜第二次预约watchdog回执复核

- 19:27:01、19:27:15、19:27:30 +08多次回读Actions `event=schedule`最新100条，最新仍为Run `51761559724`（17:16:49 +08）；未出现19:27 watchdog自然Run，也没有新的runtime-data快照提交，HEAD仍为`930048a99ba263db0087b4a24e10429717968d7f`。
- 预约只读复核自动化仍为enabled/active，next显示19:27，但截至19:27:30 last_run/latest_result仍为null；不能将预约设置本身当成已执行回执。
- runtime-data日志目录仍只有9份当日组日志：premarket、auction、intraday、close、daily、prelayout和3份watchdog；没有`ci_afterhours_*.json`。U26正式目录仍只有state.sqlite，没有cases.jsonl。
- 状态保持`SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`。本次只记录观测窗口，不推断GitHub具体丢弃原因；不手动dispatch、不改cron/Secret/生产配置。下一次继续利用后续自然事件或下一预约复核，同时不阻塞T1/T2/T4/T5其他工作。


## 2026-12-25 19:28 +08｜跨系统自学习与认领写回增量

- **GPT自学习PR #154**：严格布尔观察证据修复已完成。steps_observed/logs_observed只接受严格bool；字符串"false"、0、1、None均不能算作观察回执。精确SHA `05782facca5e1c4b8efbaa844296457c7df86c50`，复用公共只读Runner Run `51777774023` / Job `160069858715`，checkout SHA匹配，三组测试22+13+8=43项通过。PR仍Draft/Open/未合并，Review仍COMMENTED；不代表ChatGPT平台hook/daemon或自动规则晋升。
- **GPT任务认领PR #152**：已修复首次GitHub Issue GET与紧邻POST的preWrite GET均未检查Issue状态的问题；两处现在要求state=open，新增初次关闭及GET期间关闭负例，断言POST=0；worker fixture同步增加state=open。最新HEAD `9b50c8fe34deff2fa4ccdc62903522faf6fc7b97`，逐文件回读通过，精确HEAD CI尚待，状态WAITING_CI；PR仍Draft/Open/未合并。
- **小艺T1自然回执**：19:27窗口只读复核仍未观察到新event=schedule Run；runtime-data HEAD仍为 `930048a99ba263db0087b4a24e10429717968d7f`，没有当日afterhours组日志，U26生产cases.jsonl仍不存在，下一workflow restore为NOT_TESTABLE。不得把预约自动化卡片当成自然Run回执。
- 等待不阻塞独立任务；复用既有PR/Runner，不另造实现。未合并PR、未手动dispatch/rerun、未改生产cron/策略/Secret/权限/通知，未访问U08私有持仓。


## 2026-12-25 19:30 +08｜Issue #74 T1–T5 增量复核

- 19:29回读预约自动化 `Automation_24422985bb608191b0a88e76f66b4522`：仍enabled/active，计划时间19:27，但last_run/latest_result均null、run_history为空；预约配置不等于已执行回执。
- GitHub Actions `event=schedule`最新10条仍以Run `51761559724`为最新（17:16:49 +08，group=prelayout/U28）；截至19:29未观察到19:27后自然Run。runtime-data HEAD仍为`930048a99ba263db0087b4a24e10429717968d7f`，当日仅9份既有组日志、没有`ci_afterhours_*.json`；U26正式`cases.jsonl`在runtime-data仍为404/不存在。T1生产跨workflow闭环、T3真实afterhours验收继续WAITING，调度根因仍UNKNOWN。
- 复核审查意见后的精确代码HEAD：#77 `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`含U26案例文件/单元目录symlink隔离与save→独立restore负例；#78 `5774663b33c50f2f71fb90dbdf642e03a1d7ab72`含跨provider单位混合拒绝、Sina单位未验证拒绝测试；#79 `b5c25410491ae70e03e0c6e0407be3e704ed5c08`含constructor/close/primary+cleanup异常结构化测试。#76–#79精确HEAD的unit-tests均completed/success；这是代码测试证据，不是生产部署/业务验收。
- 当前PR状态：#75–#79均Open/未合并、mergeable=true；#75文档分支在本轮追加同步提交后HEAD继续前进，精确当前HEAD以GitHub实时PR页为准。#76–#79代码HEAD与精确HEAD CI状态见下方任务账本。#75当前HEAD未发现check-run。Review API目前仅有仓库所有者账号的COMMENTED记录，未见独立APPROVED；不将自审评论视为独立批准。
- 本轮未dispatch/rerun/cancel、未合并/rebase、未修改生产cron/Secret/策略/通知/runtime-data，未访问U08私有数据。后续按#76→#77→#78→#79→#75顺序继续；生产回执等待不阻塞代码审查、文档核对和PR独立验证。


## 2026-12-25 19:33 +08｜预约回执启动与并行继续

- 预约任务 `Automation_24422985bb608191b0a88e76f66b4522`已从无回执转为真实`in_progress`：run_id=`4a8f1576-8d94-8331-b97b-80a3575c1475`，scheduled_for=19:27 +08，started_at=19:31:42 +08，尚无completed_at/latest_result；不能提前写成完成。
- 同一任务已成功安排下一次只读检查：next_run_time=19:47 +08，enabled/active。当前in-progress回执与下一次预约分别记录，不相互覆盖。
- 等待该回执期间继续独立代码核对与文档同步；不dispatch/rerun/cancel自然workflow，不修改生产调度。


## 2026-12-25 19:35 +08｜PR与main基线差异再次核对

- 当前main HEAD=`60d4f51fe740f12debdd6a95a0da74f79740cced`；PR #75–#79的base仍显示旧SHA `d144bfd71369099460d3bd0bdf15070fc773aac2`，相对main均落后4 commits。
- 精确比较旧base→当前main：ahead=4、behind=0、changed_files=0，说明这4个main提交没有文件树差异；但PR的Git历史仍显示behind=4，不能将其改写成behind=0。
- 当前代码PR相对main比较：#76 33 ahead/4 behind（9 files），#77 32/4（11 files），#78 25/4（16 files），#79 27/4（12 files）；PR #75文档分支5个文件，ahead计数随本轮文档提交继续变化，behind仍4。
- 所有PR保持Open/未合并；本轮不rebase、不更新base、不合并。集成时仍按#76→#77→#78→#79→#75顺序复核精确HEAD、CI和独立Review。


## 2026-12-25 19:47 +08｜自然schedule与生产回执复核

- 当日可读到8条自然 `event=schedule` Run：#37 `51694664167`（Job `159801284520`，watchdog/skipped，08:32）；#38 `51743078963`（`159958346513`，premarket，14:54）；#39 `51744383227`（`159962502405`，watchdog，15:04）；#40 `51749105909`（`159977623692`，auction，15:40）；#41 `51751870745`（`159986407216`，close，16:02）；#42 `51758557429`（`160008064950`，intraday，16:53）；#43 `51759454895`（`160010978744`，daily，17:00）；#44 `51761559724`（`160017743166`，prelayout，17:17）。8条Run的workflow Job均completed/success，steps已逐项读取，日志均回读；最新自然Run仍为#44，未见afterhours schedule Run。
- 业务receipt不能用workflow绿色代替：#39 watchdog仅catchup daily/close，U14/U21等有receipt而U22/U23/U26/U27无；#41 close仅U14/U21成功；#42 intraday中U14 failed（空响应触发JSONDecodeError），同组其余9单元success；#43 daily成功；#44 prelayout仅U28成功。当天没有观察到afterhours组Run/receipt。
- runtime-data最新HEAD仍为 `930048a99ba263db0087b4a24e10429717968d7f`（由Run #44快照提交，17:18:09 +08）。U14 latest为16:02:57、data_date=12-25；U22/U23 latest为12-24 22:48:47；U26/U27 latest为12-24 22:48:52。U26正式 `cases.jsonl` 不存在；`state.sqlite` 存在（blob SHA `0598500fa32bc1015de876fbfbb83529b937fff8`）；U26 `latest.json` 与 `events.jsonl` 均停留在12-24，events最后run_id为 `u26_learning-20261224224847-24fc85`。因此分别记为：afterhours schedule event未观察到、当日afterhours业务receipt缺失、生产cases文件缺失、restore未测试（无新文件可证明后续独立workflow恢复），不得合并成一个“运行失败”。
- #76–#79精确HEAD仍分别为 `8ed7fbd08d8e2adbb924606fb374383a910bdef6`、`31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`、`5774663b33c50f2f71fb90dbdf642e03a1d7ab72`、`b5c25410491ae70e03e0c6e0407be3e704ed5c08`；对应Run/Job分别为 `51772715570/160053679722`（80 tests）、`51769931907/160044591214`（68）、`51771912606/160051045998`（89）、`51772978882/160054545950`（83），日志均显示OK。四条仍Open/未合并；Review仅COMMENTED，无APPROVED，不能当作独立批准。
- GPT PR #154当前HEAD `05782facca5e1c4b8efbaa844296457c7df86c50`。复用公共只读Runner Run `51777774023` / Job `160069858715`，只读checkout该SHA；日志显示SOURCE_SHA=EXPECTED_SHA，Python测试22+13+8=43项通过。私仓原生Actions Run `51777426142` / Job `160068715154` failure、steps=null、日志BlobNotFound，归类PRE_RUNNER_UNKNOWN/TESTS_NOT_RUN，不覆盖公共Runner的精确SHA测试回执。PR仍Draft/Open、Review COMMENTED、未合并；不是平台runtime hook或生产接入。
- 本轮未dispatch/rerun/cancel、未合并/rebase、未改生产cron/策略/Secret/权限/通知/runtime-data，未访问U08。下一checkpoint只读观察下一自然schedule/afterhours业务回执，并在cases.jsonl首次生成后再等待下一独立workflow验证restore；等待不阻塞PR独立审查与文档工作。


## 2026-12-25 19:52 +08｜T1–T5接力与T2腾讯快照单位修复

- 当前并行认领沿用 `gpt-xiaoyi-cloud-parallel-continuation-20261225-1812`（lease截至22:19 +08），不重复创建重叠claim。主线仍按#76→#77→#78→#79→#75。
- #76 T3 HEAD `8ed7fbd08d8e2adbb924606fb374383a910bdef6`：Run 51772715570 / Job 160053679722，80 tests OK。
- #77 T1 HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`：Run 51769931907 / Job 160044591214，68 tests OK。
- #78 T2新HEAD `d9e6c5e6a76b271b250cd71b0e3f6bf7b27cdf11`：Run 51780567872 / Job 160078822809，92 tests OK。新增3项腾讯快照成交量单位回归；688/689按股，其余沪深A股按手×100转股，输出显式volume_unit/volume_source_unit。依据与代码边界见PR #78评论8065061280。只修复qt.gtimg.cn快照，不改tencent_minute分时接口。
- #79 T4 HEAD `b5c25410491ae70e03e0c6e0407be3e704ed5c08`：Run 51772978882 / Job 160054545950，83 tests OK。
- 以上#76–#79均Open/未合并；正式Review仍仅COMMENTED、无独立APPROVED。候选CI不等于main生产上线。
- 19:47预约回执Run `d22b47af-e1f8-832d-b6cd-1c91a7ca2a4c`已完成（19:48:59启动、19:50:32完成）。19:07和19:47均未观察到自然watchdog schedule Run；最新自然Run仍为17:17的prelayout/U28。当天无afterhours生产receipt；U22/U23/U26/U27 latest仍为12-24；U26正式cases.jsonl不存在，下一workflow restore NOT_TESTABLE。调度根因维持SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN。
- 本轮未dispatch/rerun/cancel、未合并PR、未改生产cron/策略/Secret/通知/runtime-data，未访问U08私有数据，未交易。

### 后续并行项
1. 等待独立Reviewer APPROVED/Owner决策，不因CI success或mergeable=true自动合并。
2. 等待下一自然afterhours生产回执；按U14 producer与U22/U23/U26/U27消费者逐项核验新鲜度和run_id。
3. U26按生产cases生成→snapshot保存→后续独立workflow restore三段分别验收；等待期间继续其他独立PR/文档核对。


## 2026-12-25 19:56 +08｜下一预约回执状态确认

- 只读回读自动化任务“豆包任务20:07回执复核”，ID=`6b2e592d344c8191a2ff978f92898897`。截至19:56:36 +08，任务为enabled/active，计划时间20:17 +08；`last_run=null`、`latest_result=null`、run_history为空。故当前只证明预约已创建并启用，尚无执行回执，不能写成已运行/已完成。
- 现有认领沿用 `gpt-xiaoyi-cloud-parallel-continuation-20261225-1812`，Issue #74记录lease截至22:19 +08；不另建重叠claim。
- 复核PR #75–#79：均Open、未合并、mergeable=true；#76–#79精确HEAD CI分别80/68/92/83 tests success；#76–#79仍无独立APPROVED，COMMENTED记录来自仓库Owner。#75为文档同步PR。
- 生产等待项保持不变：19:07与19:47自然watchdog均未观察到schedule Run；U26正式cases.jsonl缺失，后续独立workflow restore仍NOT_TESTABLE；调度根因维持 `SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`。预约状态不替代自然生产回执。
- 下一检查点：20:17 +08回读该预约任务实际run/result，并复核20:07自然schedule窗口；若无自然Run，记录无事件而非failed/skipped。等待期间继续READY代码/文档工作，不手动dispatch/rerun/cancel，不合并PR，不改生产cron/策略/Secret/通知/runtime-data，不访问U08私有数据。


## 2026-12-25 20:00 +08｜T1持久化与私有数据隔离代码复核

- 只读复核PR #77精确HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`：`units/u26_learning.py`在mode=test时使用`cases.test.jsonl`，normal模式使用生产`cases.jsonl`；`core/unit.py::run`要求历史Replay必须mode=test，避免Replay写生产案例库。
- `ci/snapshot.py::_stage`已拒绝units根目录/单元目录/白名单文件符号链接，并对解析路径做单元目录内约束；U26 cases.jsonl→U08私有文件和U26目录→U08目录两种symlink负例均已加入测试。PR #77精确HEAD CI Run 51769931907 / Job 160044591214，68 tests OK，包含快照保存/下一workflow restore、空案例文件和symlink隔离测试。
- 这是候选代码静态回读与CI验证，不是生产U26 cases生成、runtime-data保存或下一独立workflow restore的真实回执；生产验收仍NOT_TESTABLE，PR仍Open/未合并。
- 本轮未修改代码、未运行生产单元、未访问U08私有数据。下一步继续等自然生产receipt，同时并行保持T2–T4和Review状态检查。


## 2026-12-25 20:00 +08｜下一检查点预约已建立并回读

- 20:17回执任务 `6b2e592d344c8191a2ff978f92898897`仍enabled/active，计划20:17 +08；截至本次回读尚无run/result。
- 为覆盖20:27自然watchdog并让等待不阻塞其他任务，另建立20:37一次性回执任务 `Automation_da14722562ec8191b967937b0e2d8eba`，已回读enabled/active、next_run_time=20:37 +08；尚未执行，不能记为完成。
- 两个预约分别检查20:07与20:27自然schedule事件、业务receipt、runtime-data/U26跨workflow链、PR #75–#79状态，并按证据同步Issue/PR文档。均不dispatch/rerun/cancel、不合并、不改生产配置、不访问U08私有数据。
- 等待期间继续独立代码审查；预约创建成功不等于自然schedule或生产验收成功。


## 2026-12-25 20:02 +08｜OPS-RECEIPT-001执行入口差异复核

- 回读main的`ERRORS.md`与`docs/self_learning/receipt-driven-parallel-progress.md`：OPS-RECEIPT-001要求先核验回执、等待不阻塞独立任务、禁止空转、同步Issue/PR/PROGRESS/学习案例并回读；规则明确自动化集成未完成不得伪称自动触发。
- 对比main与PR #77精确HEAD的`ci/receipt_progress.py`：main仍以`bool(acceptance_met)`宽松转换，且未强制`next_action`及等待时的`next_check/fallback_route`；PR #77候选版改为严格JSON boolean、必填next_action、等待必须有复查点与备用路线，并显式输出安全边界。PR #77对应测试在精确HEAD Run 51769931907 / Job 160044591214的68 tests中通过。
- 结论：候选分支已把OPS-RECEIPT-001从文档规则向可测试入口推进；main尚未合入，不能宣称全局入口已升级。自动接入总调度器也仍未验收。


## 2026-12-25 20:06 +08｜T3/T2/T4审查意见复核关闭候选项

- T3（PR #76）：afterhours验收边界已明确为U14 producer receipt必须存在且success、latest事实日期/run_id与receipt一致；U22/U23/U26/U27四个消费者另行按当日新鲜输出验收。负例覆盖缺失U14 receipt、U14 failed、U14 latest与receipt/当日事实不一致。精确HEAD `8ed7fbd08d8e2adbb924606fb374383a910bdef6`，Run `51772715570` / Job `160053679722`，日志确认80 tests OK。
- T2（PR #78）：U13每条资金记录必须有vendor/source/amount_unit/flow_definition；每个窗口必须保持同一provider contract，跨provider/定义混合时标记mixed_provider_contract且净额为null；非CNY或未验证单位标记unit_unverified且净额为null。回归覆盖Eastmoney+CNY与Sina未知单位混合、Sina未知单位窗口、缺失provider contract。腾讯快照成交量板块单位修复仍在同一候选HEAD。精确HEAD `d9e6c5e6a76b271b250cd71b0e3f6bf7b27cdf11`，Run `51780567872` / Job `160078822809`，日志确认92 tests OK（含混合单位/未知单位负例及688/689快照单位回归）。
- T4（PR #79）：构造、run、close外围异常统一经`_exception_fields`输出error/error_type/error_frame；close失败不覆盖原始run失败，作为cleanup_error单独保留。新增constructor failure与close failure结构化回执测试。精确HEAD `b5c25410491ae70e03e0c6e0407be3e704ed5c08`，Run `51772978882` / Job `160054545950`，日志确认83 tests OK，两个新增异常测试实际执行通过。
- 本次复核结论：此前T3 U14边界、T2跨供应商单位聚合、T4构造/关闭异常的COMMENT意见，在当前候选HEAD均已有对应实现与负例测试；可标记为“候选代码已响应/CI已验证”，但不代表独立Reviewer已APPROVED或生产已验收。PR #76–#79仍Open/未合并；U26生产案例生成、runtime-data snapshot与下一独立workflow restore仍NOT_TESTABLE。
- 未改生产cron/策略/Secret/通知/runtime-data，未dispatch/rerun/cancel，未合并PR，未访问U08私有数据，未交易。


## 2026-12-25 20:17 +08｜20:07自然watchdog复核

- GitHub Actions REST按`event=schedule`查询北京时间19:55–20:30（UTC 11:55–12:30），`total_count=0`；包含20:07目标窗口仍未观察到自然schedule Run。结论：`SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`。没有Run，因此没有可检查的Job、Steps、Logs或catchup_plan；不将无Run记为failed/skipped。
- 因无本次afterhours Run，无法从本次执行核验U14 producer及U22/U23/U26/U27 consumer业务receipt、runtime-data新鲜度，亦无法证明U26正式`cases.jsonl`生成→snapshot保存→下一独立workflow restore链。该生产链继续标记`NOT_TESTABLE`，不得以候选测试代替生产证据。
- PR状态（本轮重新读取）：#75文档同步前HEAD `79e4d544f076ed154c44639d600c078f9b2fcd9e`，#76 `8ed7fbd08d8e2adbb924606fb374383a910bdef6`，#77 `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`，#78 `d9e6c5e6a76b271b250cd71b0e3f6bf7b27cdf11`，#79 `b5c25410491ae70e03e0c6e0407be3e704ed5c08`；五项均Open、未合并、mergeable=true，均以main为base（不是Git stacked branch）。
- 精确HEAD对应CI：#75本轮未检出PR CI run；#76 Run `51772715570` success（此前日志80 tests OK）；#77 Run `51769931907` success（68 tests OK）；#78 Run `51780567872` success（92 tests OK）；#79 Run `51772978882` success（83 tests OK）。CI成功只证明候选代码测试，不等于独立批准或生产验收。
- 独立Review：#75无review；#76–#79目前均只有COMMENTED记录，未见APPROVED。依赖仍按#76→#77→#78→#79→#75推进，但PR base均为main，依赖顺序不是分支堆叠关系。未经授权不合并。
- 下一检查点：20:37预约复核（核实其真实run/result；同时看20:27自然watchdog窗口）。等待期间不手动dispatch/rerun/cancel，不改生产cron/策略/Secret/通知/runtime-data，不访问U08私有数据，不交易。
