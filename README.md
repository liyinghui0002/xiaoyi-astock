# xiaoyi-astock ｜ 小艺 A股选股＋做T 联合系统

> 全新重建版（v2.0 起步）。依据《A股选股＋做T联合系统｜纯业务构思大蓝图》建设。
> 仓库性质：**公共仓库**（私有运行额度受限，用公共仓库协作与中转）。
> **红线：本仓库不含任何密钥、Token、用户持仓等私有数据。运行数据全部在本地 `data/`（已被 .gitignore 排除）。**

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

## 独立PIT回测机制（研究路径，2026-12-23）

- 新增`research/pit_backtest/`，由小艺自学习研究路径使用；不注册为U29，不进入U01–U28生产调度，不改策略参数。
- 明确区分STRICT_ARCHIVED、PUBLIC_RECONSTRUCTION、PROXY_RECONSTRUCTION三种数据证据模式，以及historical_code/current_rules_counterfactual两种代码版本模式。
- 回测特征必须有独立source_available_at；不再用data_date/source_timestamp替代。事后下载只可作为公众历史反事实重建，不能证明系统当时已知。
- 未来收益标签独立存储，不传入策略函数；执行回调阻断常见socket网络入口；输出manifest与策略结果SHA。
- `core/replay.py`已拒绝require_collected_by_asof=False、缺时区时间及source_timestamp回退。详细规范、验收边界和未完成项见`docs/self_learning/2026-12-23-pit-backtest-mechanism.md`。
- 基础引擎、U26 OutcomeLabel消费端及U03/U06测试模式代理适配已完成；七股T-20至T+20逐日代理回放已成功，但全部170个截面均为PROXY_RECONSTRUCTION，不能证明历史系统当时已知/消费，也不能证明全A覆盖或策略收益优势。

### PIT回测机制验证回执更新（2026-12-23）

- 版本更新为v0.2，新增独立`source_published_at`校验和`UniverseSnapshot`；缺失点时股票池或不包含退市证券的active-only池不能标为全市场完整。
- Actions Run 51198119093 / Job 158134024822，精确SHA `46be16af8f54d39256fba85d3ae5020a3c519aca` SUCCESS：41项测试全部通过（PIT引擎25、ReplayContext 11、同步单元回放2、证据时间完整性3）。
- 仍未接入真实U01/U03/U06单元适配器；41/41只证明机制边界和现有回放兼容性，不证明历史数据完整或策略有效。

### PIT回测机制v0.3：接入现有单元隔离回放

- 新增`research/pit_backtest/xiaoyi_adapter.py`：先验证PIT manifest SHA、运行代码SHA、参数SHA，再把已通过的历史事实与source fixture映射给ReplayContext；只允许UnitBase `mode=test`，使用`state.test.sqlite`，禁止发布shared_pool。
- `core.replay`现在显式支持strict_archived/public_reconstruction/proxy_reconstruction；public reconstruction允许事后采集，但必须有来源可用时间依据，回执明确不能证明历史实际消费。
- `core.clock`在回放上下文中使用as_of虚拟时钟；`core.unit`观察箱事件时间按as_of记录，真实workflow运行时间仍单独记录。
- Actions Run 51198956970 / Job 158136804924，精确SHA `d6b2ab828412c2c39b1f1c1ed387dc320f50a7bc` SUCCESS：47/47测试通过（25 PIT引擎、15 ReplayContext、2同步回放、3证据时间完整性、2 UnitBase适配器）。
- 已通过fixture单元验证通用适配器，不等于U03/U06真实历史数据已接通；U26仍需迁移到独立OutcomeLabel账本，旧最新K线标签逻辑不能作为合格PIT学习结果。

### U26自学习标签迁移到PIT OutcomeLabel（2026-12-23）

- U26已移除自行请求最新新浪K线并将其误作推荐后续表现的路径；只消费独立`pit_outcomes.jsonl`中通过时间校验的OutcomeLabel。
- OutcomeLabel必须匹配`case_id`、股票代码和推荐`published_at`；label_available_at未到、时间不匹配、版本冲突或账本哈希不符时保持pending。
- Outcome账本追加式、label/record双哈希、重复写入幂等；U26只把带`validated_pit_outcome`证据等级的success/fail视为终态。
- 测试库使用`cases.test.jsonl` / `pit_outcomes.test.jsonl`，与生产案例库分离；旧U26无证据等级的成功/失败记录不再被信任。
- 新输出published_at改为带Asia/Shanghai时区的ISO时间；旧无时区输出不会被强行补时区，缺时间案例保持pending。
- 最终Actions Run 51199828043 / Job 158139771735，tested SHA `d849e749c9e6a4982437313abec764ee020b4709` SUCCESS，53/53测试通过。真实OutcomeLabel数据生成与生产账本填充尚未完成。


### 七股T-20至T+20代理回放（研究分支，2026-12-23）

- 七股分别覆盖锚点前后各20个交易日，共287个股票—交易日样本、170个唯一数据截面；U03/U06各170次测试模式运行全部成功。
- Actions Run 51202798407 / Job 158149797015 SUCCESS；代码SHA 615fea8108fd774eb42ae8a2547d3700622c72de；artifact 17609201220，SHA256 31fd80d55fc7c32f5c6ef89af3c3dea05d7bc75a5aa6e60b1fb33d8b38f1de69。
- 所有截面均为PROXY_RECONSTRUCTION：QTrade没有历史source_available_at；按数据日后下一交易日09:30作为显式代理可用时间、09:35作为决策截面。STRICT_ARCHIVED=0、PUBLIC_RECONSTRUCTION=0。
- U06只报告硬门排名，不解释分数/分箱，因为历史换手率与流通市值缺失。QTrade覆盖4,422只证券，不具备完整退市/ST/历史板块成员证明。
- 七股锚点结果、逐日信号、独立T+5/T+10/T+20结果及证据边界见 docs/self_learning/2026-12-23-pit-backtest-mechanism.md。该结果是当前规则反事实代理研究，不是严格盲测或小艺历史真实消费证明。
- U01历史板块、U10/U11公告舆情、U12完整公司档案、U13 3/5/10/20日资金序列、历史筹码分布、交易成本与样本外验证仍待补齐；PR #38保持Draft、未合并main。


## 七股点时回测与多单元证据研究（2026-12-23）

- 独立研究PR：[#38](https://github.com/liyinghui0002/xiaoyi-astock/pull/38)，当前Draft/open，未合并main；不进入U01–U28生产调度，不改生产策略或生产状态库。
- PIT机制区分STRICT_ARCHIVED、PUBLIC_RECONSTRUCTION、PROXY_RECONSTRUCTION及historical_code/current_rules_counterfactual；来源可用时间、采集时间、单元实际消费回执分开记录。
- U03/U06七股T-20至T+20代理回放：修订后Run [51208775853](https://github.com/liyinghui0002/xiaoyi-astock/actions/runs/51208775853) SUCCESS；170个唯一as_of、287个股票—交易日样本，生成1,435条延迟入场代理OutcomeLabel（T+1/3/5/10/20各287条，1,435 accepted / 0 rejected）；Artifact 17611770304。入场按决策日收盘延迟代理，不是实际09:35成交价；标签不进入正式学习账本。QTrade覆盖4,422只，非完整A股历史股票池。
- U10/U11/U12/U13各自读取可选历史证据fact，在七股样本7个锚点+605199盘后追踪执行32次独立test-mode调用；最新复核Run [51209933444](https://github.com/liyinghui0002/xiaoyi-astock/actions/runs/51209933444) SUCCESS；9/9未来证据排除检查通过，Artifact 17611341870。各单元partial是因公告/板块/估值/分钟资金缺口而正确降级。
- 葫芦娃3/5/10日供应商资金估算只在2024-12-02 09:32发布，故只在12-02 09:35追踪截面可用，不能回填11-26锚点；20日数据缺失。
- PIT CI [51209768053](https://github.com/liyinghui0002/xiaoyi-astock/actions/runs/51209768053) SUCCESS（68项分组测试）；U28研究回归 [51209768209](https://github.com/liyinghui0002/xiaoyi-astock/actions/runs/51209768209) SUCCESS（107/107）。
- 详细证据矩阵：`docs/self_learning/2026-12-23-seven-stock-multiunit-evidence-matrix.md`；PIT规范与逐日结果：`docs/self_learning/2026-12-23-pit-backtest-mechanism.md`；总体架构见`docs/blueprint.md`第27章。
- 严格归档数据、完整点时universe、历史板块/舆情/资金源、实际09:35分钟成交价、交易成本与样本外验证仍未完成；旧的signal-day-close收益已按E-62降级，当前延迟入场结果仍是代理研究，不是严格盲测，也不证明历史系统当时真实发现或消费。


- Qlib七股第二数据集核验：Run [51220086566](https://github.com/liyinghui0002/xiaoyi-astock/actions/runs/51220086566) SUCCESS，Artifact 17616250194，7股×42根=294根；与QTrade T+1/T+3/T+5/T+10/T+20共35组收益/MFE/MAE两位小数全部一致。仅为PROXY_RECONSTRUCTION价格路径一致性，不证明历史消费或策略有效。窗口修复见E-64。

- U06历史换手率缺口：Qlib七股归档有circ_mv（万元），但turnover_rate/turnover_rate_f/float_share/free_share均缺失；当前不伪造换手率或完整评分，见E-65。

- U06七股目标样本换手率已由AkShare/Eastmoney补齐（294/294日）；Qlib circ_mv提供nmc。Qlib/AkShare/QTrade三套价格路径35组前向结果两位小数一致，且002467 U13 12-21换手/成交额与AkShare高度一致；仍不是全市场U06完整排名，见E-69。

- U06七股条件评分：6/7通过4,422证券代理全市场Top40门并获得条件分数（大众交通79.9 recommend、常山北明71.6 recommend、拓维信息49.6 watch、四川长虹47.1 watch、葫芦娃43.0 watch、九阳股份39.7 pending）；日出东方全市场排名74未评分。该诊断调用U06 analyze但不是完整UnitBase运行或全市场评分，见E-71。


### U28共享PIT回测适配器接入（研究分支）

- 真实U28PreLayout已通过共享PIT adapter的合成as-of回归：PIT Run 51228466088、PR Run 51228472695 SUCCESS；U28 isolated Run 51228472701 SUCCESS（108/108）。
- 该测试只证明接口与mode=test隔离，不代表历史真实发现能力或生产验收。细节见 `docs/self_learning/2026-12-23-pit-backtest-mechanism.md` 第十八节。

- 同一PIT adapter已进一步由U05市场生态与U06妖股雷达独立复用，U05/U06/U28三单元接口回归在Run 51229051537中109/109通过；其余单元仍按自身数据契约逐步接入。

- PIT adapter已扩展到U01龙头、U02补涨龙、U03老龙头；与U05/U06/U28共6个真实业务单元完成合成接口测试。PIT Run 51229571944、PR Run 51229579144、U28 isolated Run 51229579179均SUCCESS（111/111）。注意：U03/U06既有七股回放脚本仍需从直接ReplayContext迁移到manifest adapter，不能把单元测试等同脚本迁移完成。
