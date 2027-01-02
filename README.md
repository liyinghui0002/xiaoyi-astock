# xiaoyi-astock ｜ 小艺 A股选股＋做T 联合系统

> 全新重建版（v2.0 起步）。依据《A股选股＋做T联合系统｜纯业务构思大蓝图》建设。
> 仓库性质：**公共仓库**（当前阶段私仓运行额度受限；协作与执行路径按实际额度、权限和任务需要选择）。
> **红线：本仓库不含任何密钥、Token、用户持仓等私有数据。运行数据全部在本地 `data/`（已被 .gitignore 排除）。**

> **AI 接手警醒（先读）**：本仓库是**小艺选股业务主仓**，但“公开仓库”不等于“整个系统的公共控制仓”。开始改代码、workflow、Runner 或调度前，必须分别核实业务源码仓、workflow/控制仓、实际执行环境、状态/结果写回位置及当前额度；不得凭仓库名称或公开/私有属性猜测。私仓额度限制是阶段性安排，额度恢复后重新评估，不写成永久禁令。**不得为了跨仓库架构调整而改变小艺现有正常运行机制。**详见 [跨仓库架构提醒](docs/cross-repository-architecture.md)。

## 所有 AI 的强制接手入口

本项目执行 `EVIDENCE_DRIVEN_PROGRESS_001`。任何 AI、任何新窗口或协作者开始执行任务前，必须先读取 [AGENTS.md](AGENTS.md) 与 [小艺全模式启动自检](docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md)，并运行：

```bash
python ci/xiaoyi_full_mode_preflight.py --root .
```

随后按自检清单读取当前远端 main、开放 PR/Issue、分支 HEAD、CI/Job 日志及真实运行回执；不得仅凭长期记忆、旧聊天或 README 快照判断当前状态。若 AI 宿主不会自动加载 `AGENTS.md`，必须把该文件配置为项目指令或显式提供给当前会话。**未获得仓库访问/文件内容的独立聊天窗口不会自动继承本仓库规则**，必须由宿主配置或用户提供入口文本；不得声称已自动加载。Preflight 只验证本地权威文件和规则标记，不代替 GitHub 实时状态或生产验收。



## 核心原则（来自总蓝图）

1. **单元独立**：当前已实现单元以 `registry.py:UNITS` 为准，数量由治理 manifest 动态计算；各单元按其职责分别属于正式业务、独立研究观察或早期风险观察等类型（后续新增单元以注册表和manifest为准）。各自独立启动、周期、私有存储、回执、自检恢复；无中央业务门禁。
2. **共享信息数据池**：公共事实（行情、资金、公告、题材、公司档案、历史快照）入池共享；**业务决定（评分、候选、观察状态、推荐、持仓）永不入池、永不互相改写**。
   - **U31例外边界说明**：U31可只读消费各独立单元已发布、经公开白名单净化的业务输出，并在U31自身输出中形成独立综合评分/排序/特别推荐；这不表示上游业务决定写入公共事实池，也不允许U31改写、覆盖、门禁或回流影响上游。
3. **双向参考、单向归属**：单元之间可以互相提供线索与证据；任何单元不得否决、覆盖、修改其他单元的业务结论。
4. **资金认可第一、多维共振、多周期观察**：见 `docs/blueprint.md`。
5. **风险只提示不否决**；**只给建议不自动下单**；**实盘与测试隔离**；**事件只追加不覆盖**；**不使用未来数据**。

## U31与全局自我学习系统

U31的业务特别推荐按既定报告路径交付；其研究档案、跨单元理由融合和证据关系只向全局自我学习系统开放，学习系统可按需只读索取，不向其他业务单元分发，也不向U31/上游写回。全局自我学习系统纵贯现有和未来所有小单元，负责理解、复盘和提出系统级优化建议，但不成为业务单元控制器。完整接口契约：`docs/U31_SELF_LEARNING_SYSTEM_INTERFACE.md`。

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
units/           已登记单元实现（数量以 registry.py:UNITS 为准；按各单元职责独立分类；见 PROGRESS.md 与 CI manifest artifact）
registry.py      单元注册表（仅命令行定位用，不是调度器）
cli.py           命令行入口
docs/            蓝图、架构契约、错误治理文档
                 （全系统接口入口唯一权威表见 docs/deployment.md 第十四节）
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

建设进度见 `PROGRESS.md`（每轮必须核对as_of与main SHA并回读GitHub实时状态）。已知问题与治理规则见 `ERRORS.md`。文档权威与旧分支处置见 `docs/DOCUMENT_AUTHORITY_INDEX.md`；隔离候选只以`docs/branch-quarantine-manifest.json`显式登记为准。

### 2027-01-02 当前U13/U14状态（最新运行数据日：2026-12-31）

- **U13资金窗口已构造，但覆盖仍不完整**：最新23:44 watchdog Run `52993070238`显示49个目标中48个有历史、1个未覆盖；3/5/10/20日每个周期完整28/49。Top10活动样本为4个东财净额窗口完整、3个新浪窗口因净额单位未验证而不可用、2个只覆盖19/20交易日、1个没有可用历史。较早23:15 afterhours Run `52988526245`为23/49完整，说明同一数据日的后续回补增加了5个完整窗口。旧文档中“尚无完整3/5/10/20序列”是2026-12-23历史快照，不代表当前代码/数据状态。
- **成交额分母仍不可用**：10/10活动样本均没有可认证的成交额分母，净额/成交额比例保持UNKNOWN。东财旧字段f64只是待核验候选，未取得本项目可回读的供应商正式定义或独立同股同日对账，不得将净额单位CNY误当成分母单位证明。
- **U13/U19板块接口路径已修复到代码主线**：PR #588把push2板块clist与个股stock/get改为/webguest路径；push2his日级资金历史不套用该前缀。PR #589新增手动双确认的只读路由探测，尚未执行，故当前Runner实时可达性和自然运行恢复仍待验证。
- **U14行情时间仍有缺口**：2026-12-31 market_all 5586条、数量对账gap=0，但源时间缺失；market_kline_daily为partial且源时间缺失。指数快照有15:35:58源时间，但不代表指数历史日K的PIT资格完整。
- **不要重复开发已有因子**：U13已经有日方向比例/连续性、净额斜率、momentum_shift及3/5/10/20日方向对照。市场层正流入占比、净流出集中度/离散度、来源相关性折扣和分钟主动资金流仍需独立数据证据后再研究；U14现有腾讯分钟数据是OHLCV，不是主动资金流。
- **当前CI与运行边界**：PR #588 3377 tests / OK；PR #589 3378 tests / OK；manifest 29/0/2。测试通过不代表端点实时可达或生产自然回执恢复。详细证据与后续顺序见 [U13/U14综合状态审查](docs/audit/2027-01-02-u13-u14-comprehensive-status-and-next-steps.md)。

### 2026-12-28 当前入口与状态（快照）
- **U27 通知已开启**：vars 双开关 + 6 项 secrets（SMTP/PushPlus）；渠道顺序 QQ SMTP→PushPlus→WeChat Official，首个 accepted 即停止。详见 `docs/deployment.md` 第十三节。
- **外部兜底触发器**：小艺Work cron（`20,30,50 8-16 * * 1-5`，Asia/Shanghai；每工作日27个计划槽位）dispatch watchdog，独立于 GitHub schedule 通道（E-163）。详见 `docs/deployment.md` 第十二节。
- **P4 决策**：公共仓与私仓都保留；现阶段以公共仓为主，2027-01-01 私仓额度重置后切回私仓，验收后再删除公共仓。
- 历史闭市/缺数据逐单元静态复核矩阵：`docs/self_learning/2026-12-25-closed-market-28-unit-matrix.md`（2026-12-25当时的28条registry快照；仅作历史审计记录，不代表当前单元总数；U08仅审查公共排除规则，动态全量闭市测试当时仍待执行）。

### 2026-12-25 当前整合状态（按GitHub回读）
- PR #76（数据源异常隔离与afterhours验收）已合并main，merge commit：`54c78a154a135ad7b135168c9a7794a649bb9eff`；合并前精确HEAD `8ed7fbd08d8e2adbb924606fb374383a910bdef6` 的CI为70 tests SUCCESS。
- PR #77（U26案例持久化/回执驱动）已合并main，merge commit：`9daf4b56eee4495f8809d3a8d62ad3cdfa94f493`；追平后精确HEAD `b0fada58141de0e8885860d07902ee103535a41c` 的Run `51784604780` / Job `160091723886` SUCCESS，96 tests。#78（U13/U14）已合并main，merge commit：`57c056cda7832fe6fb3a9f54957cc0026d727194`；追平后精确HEAD `3e75ccf90d8db7a9033fd8e1e96fe61716fa6824` 的Run `51784810160` / Job `160092388989` SUCCESS，128 tests。#79（G3事实身份与消费血缘）已合并main，merge commit：`460ad3807472bce374ba8ac04a8ac066a0bf00fd`；追平后代码/测试HEAD `6ef522c4f8955ca4ffb453e62a564d5205cff4d4` 的Run `51784988500` / Job `160092969288` SUCCESS，139 tests；最终HEAD仅追加进度与审计文档。
- PR #75已合并，merge commit：`9b5f76cfd6bc4e86d75e793510f10f6df7148934`；保留Issue #74只读审计与运行复核两份历史报告，未将其中旧状态覆盖当前总览。
- 最新独立盘后市场测试：Run `51784398273` SUCCESS，运行日期2026-12-25；但实际checkout为旧隔离分支 `gpt/p0-fact-lineage-20261222` / SHA `3da7ff0232f31030d0d81514fb4f26e900fe0235`，不是main。26个单元回执中无failed，U27简报纳入15个输出；U13 vendor_flow仍disabled_by_default（0条供应商资金记录），U26新增11个test案例均pending；`production_state_dbs=[]`、`production_shared_outputs=[]`。此为真实行情的test隔离演练，不是生产运行或持久化验收。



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

### 2026-12-25 20:40 +08 隔离运行最终回读

- 20:32–20:36期间仍运行的三个隔离schedule现均已完成：Run `51785618099` / Job `160094941172`、Run `51786011089` / Job `160096178477`、Run `51786104717` / Job `160096480237`全部SUCCESS。
- 三个Job均实际checkout `gpt/p0-fact-lineage-20261222` / SHA `3da7ff0232f31030d0d81514fb4f26e900fe0235`，均为`mode=test`，恢复2026-12-25 market_all快照5584 symbols；U14/U22/U23/U26/U27均success。
- U26每轮处理11个案例且全部pending。`written.total=0`统计的是UnitStore新增事件，不是cases.jsonl行数。根因是首次raw输入先插入raw，随后又尝试插入相同唯一键，导致首次插入成功但返回None；最小修复及回归测试见PR #85。
- 这三轮是隔离测试成功证据，不是afterhours生产workflow自然触发或U26生产案例跨workflow持久化证据。生产持久化仍待自然生产回执；不得用该缺口阻塞其他独立开发任务。


## 2026-12-25 原始发现箱回执计数修正（PR #85）

- 首次业务发现本身处于`raw`箱时，旧逻辑会先插入raw，再重复插入同一唯一键；数据库实际保留首次事件，但函数返回第二次插入的None，导致`written.total`少计。
- 最小修复为首次raw写入后直接返回事件ID；重复raw仍不重复写入。新增两项回归测试，覆盖首次写入计数和重复抑制。
- 不改评分、策略、生产调度、runtime-data或U08私有数据。验证状态以PR #85精确HEAD的Actions回执为准。


- 2026-12-26：PR #102已将UnitBase运行模式限制为normal/test，未知模式在创建单元目录/状态库前拒绝；闭市test放行规则不变。精确CI Run 51813088913 / Job 160182402395，150 tests OK。


### 2026-12-26 闭市测试/afterhours门禁更新
- 闭市mode=test放行、normal生产保护及test副作用隔离已由PR #97合入。
- UnitBase仅接受normal/test，未知mode在创建状态目录前拒绝（PR #102）。
- Afterhours要求当日可用market_all与同日receipt-bound输出；partial/stale/unknown来源允许带警告完成交付，缺事实/错日/缺输出/错run_id仍不完成（PR #103）。160项精确HEAD CI通过。


### 2026-12-26 统一时间与闭市独立运行改造（PR #104 已合并）
- 统一时间事实入口：`core.clock.market_context()`；通知、运行/测试、日历监测独立决策。
- U15周末外部市场指数快照入口：周六/周日08:00（北京时间）；仅在日历明确休市时保存于U15自身状态库，只在其后第一个A股交易日盘前展示一次，后续保留历史但不重复推送；日历未知不伪装成休市。
- 交易所公告监测：独立workflow每30分钟尽力轮询公开公告入口，仅记录待复核事项，不自动改日历、不发通知、不设全局门禁。
- PR #104已合并到main（merge `918bfff35f4e942ac54b4b72c2cd5100e1326909`）；周末U15调度和公告监测workflow已激活，首次实际调度回执仍需单独核验。


### 2026-12-26 U27陈旧/未知来源分区已合入main
- PR #105已合并，merge `0faaca7319400d21ffa2e3a41d4fdad78d21396d`；事实日期按fact_date→fact_ref.data_date→payload.data_date回退，已知过期优先标stale，fresh与stale/unknown分区展示。
- PR #105精确HEAD `34f2a6531a233c729dba6a4ab16ebe46433b8963` Run `51818493691` / Job `160199707120`：190 tests / OK。
- 旧PR #90已duplicate关闭；PR #67通知外发仍default-off，未启用渠道或Secret。


### 2026-12-26 U26同轮重复案例key修复已合入main（PR #108）
- 从旧PR #98移植最小差异到最新main；历史done集合与本轮seen集合分离，新增案例后立即更新seen。
- 精确代码/测试HEAD `eb90fa32b2fa42f4576d85295a03544e7d5a7518`，Run `51819071530` / Job `160201518054`：191 tests / OK。
- PR #108已合并，merge `3c5bcab681ed92ad4164d2e86a2c66d5ee2b689f`；旧PR #98已duplicate关闭。既有生产重复行不清理，等待下一次normal运行验证后续新增不再重复。


### 2026-12-26 Runner单元失败隔离回归已合入main（PR #112）
- 只为main已有的逐单元失败隔离契约增加四项专项测试，不改Runner业务实现或生产调度；精确HEAD CI待回执。

- PR #112 merge `9f75404fd7400184a22222dd63ce7e0123ca9467`；精确HEAD `ae8e8abbcb1c82e98fefd5843a72fe5efbddb6db` Run `51819382704` / Job `160202504350`：195 tests / OK；仅补Runner逐单元隔离测试，不改生产实现。


### 2026-12-26 全小艺模式多线并行状态
- 本轮复核发现U27/U26/Runner/Governance存在重复PR，已保留唯一刷新分支：#105/#108/#112合并，#90/#98/#99/#109关闭duplicate。
- 当前未完成线：#110 G1/G2需非阻塞观察和刷新；#89/#96共享Runner入口；公共池递归净化已由PR #115合入；U23-U25已由PR #114合入；#67通知worker候选已关闭且未合并；main仅生成简报、不主动外发。未来worker必须在worker与每个provider入口复核统一市场通知窗口，且保持default-off。
- 15:45生产cron候选#89/#111未经用户明确批准，不合并/不启用。详见`docs/self_learning/2026-12-26-current-main-parallel-workstream-ledger.md`。


### 2026-12-26 U23-U25日周月复盘层已合入main
- PR #114 merge `1777fd78a565d1d2b9c95dfa98ebc8154b29cfef`；精确HEAD `ef3372f856fb7e7d563d046ea40f8dc835e2b517` Run `51820808272` / Job `160207079493`：201 tests / OK。
- 只读公开共享池和U14公共日K，不读U08、不自动调权；生产真实历史覆盖率仍待验收。


### 2026-12-26 公共共享池lifecycle box递归净化已合入main（PR #115）
- canonical `pool.publish()`现在作为净化接入点；生命周期箱与非box摘要递归白名单，U08禁止写共享池，NaN/Infinity过滤。
- 端到端latest.json/events.jsonl、U23-U25字段保留、U28元数据、U08隔离和非有限数值测试已加入；功能/测试HEAD `e38a19159d4138c65b90dd73078a412327963791` Run `51822756648` / Job `160213292244`：208 tests / OK；PR已合并，merge `cdb30804e736980d880ec0965a7b033d80d5a39b`。


- CI回执跨日留存：最近14个A股交易日及其间周末/节假日；逐日calendar.status()并尊重临时override。日历未知或工作日休市未解释时回退30自然日。

### 2026-12-26 N3跨日CI回执保留已合入main
- PR #118 merge `9fe93d02fa8c2c34e2ad773f29f2f5aa7766befd`；功能/测试HEAD `e378aa0c1ad3d2030c4919a9ce6b5b3d82c16b0a` Run `51823848233` / Job `160216779112`：217 tests / OK。
- 最近14个A股交易日及其间周末/节假日的normal回执保留；逐日使用calendar.status()并尊重临时override；unknown/不完整时回退30自然日。


- G1/G2治理观测：从现有注册/调度派生只读manifest，聚合runtime-data最近14个交易日的净化回执；审计与摘要步骤非阻塞，不修改单元业务结论或发送通知。
- 公开runtime-data只保存字段白名单净化后的CI回执；Actions artifact只上传净化治理摘要，不上传原始异常日志。


### 2026-12-26 G1/G2只读治理观察已合入main
- main commit `14e2a9e3857bafe05b1dcbced018058e3ee70edf`；功能/测试HEAD `eba10d975498c54f98a4a8c686f904005e0db26e`，Run `51826455677` / Job `160225050842`：243 tests / OK。
- 单元/调度manifest和跨14交易日治理摘要均为只读观察；CI与scheduled-run步骤continue-on-error，不改cron、不增业务门禁、不改变Runner权限；只上传净化后的观察artifact。


## U29 上市公司异常经营与重大风险早期观察

- 运行入口：`python3 -m cli run u29_early_risk --test`（隔离测试状态）；已加入现有daily group并排在U10之后，无新增cron。
- 首期复用U10公告、U12风险档案、U13资金公开摘要与U14 market_all，不重复采集，不读取其他单元私有SQLite。
- 输出自己的pending/watch观察箱，供U26沿既有历史输出入口进行案例成熟度评估。
- 不新增中央门禁、强制依赖或生产调度；不自动否决其他单元，不作造假定性，不自动交易。
- 详细职责与长期建设路线见 `docs/unit_blueprints/U29-early-risk-watch.md` 和 `docs/blueprint.md` 第24章。


## 细化业务蓝图与协作契约
- `docs/blueprint.md`：系统总体业务蓝图（含公司全景与跨单元生命周期研究）。
- `docs/unit_blueprints/U10-U11-U12-company-intelligence.md`：公司档案、公告事件、板块产业链和社会叙事。
- `docs/unit_blueprints/U13-U08-U09-fund-price-chip-research.md`：多周期资金、价格/筹码及持仓/非持仓做T边界。
- `docs/unit_blueprints/multiunit-company-case-and-lifecycle.md`：同标的独立调查、生命周期、反向漏斗和历史盲测。
- `docs/unit_blueprints/U26-multi-ai-feedback-learning.md`：多AI独立研究回执、逐单元对照与隐私边界。
