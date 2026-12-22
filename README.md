# xiaoyi-astock ｜ 小艺 A股选股＋做T 联合系统

> 全新重建版（v2.0 起步）。依据《A股选股＋做T联合系统｜纯业务构思大蓝图》建设。
> 仓库性质：**公共仓库**（私有运行额度受限，用公共仓库协作与中转）。
> **红线：本仓库不含任何密钥、Token、用户持仓等私有数据。运行数据全部在本地 `data/`（已被 .gitignore 排除）。**

## 核心原则（来自总蓝图）

1. **单元独立**：28 个小单元各自独立启动、独立周期、独立私有存储、独立回执、独立自检恢复；无中央调度器、无中央门禁。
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
units/           28 个业务单元（逐个建设，见 PROGRESS.md）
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

U28 独立运行并维护自己的观察记录，识别长期调整后多轮量价异动与回撤承接变化。当前为研究原型，不进入定时生产分组，不构成买入信号；规则与验证边界见 docs/self_learning/2026-12-23-pre-layout-radar.md。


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


## U06 妖股情报雷达：叙事发现与资金承接

- U06原有独立量价雷达继续保留；下一阶段规则见 `docs/self_learning/2026-12-23-u06-narrative-fund-loop.md`。
- 新增研究方向：市场外叙事/谐音梗/社会热点传播、公司真实业务与附会概念拆分、资金3/5/10/20日态度和分歧承接；叙事先行与资金先行两条路径独立发现。
- **状态说明**：目前规则已定义，代码、社媒源、完整历史资金序列和盲测尚未完成；不代表U06已具备完整妖股提前预测能力。


## 龙头与妖股回退盲测续接（2026-12-23）

- 第一阶段公开历史点证据与当前U01/U03/U06入口审计见 `docs/self_learning/2026-12-23-leader-demon-replay-progress.md`。
- U06三只样本证据索引见 `units/replay_evidence/u06_demon_radar.json`，通过同一时间校验器后才能进入历史重建；所有记录明确标记事后采集，不代表系统当时已消费。
- 第一阶段已确认U06现有量价路径对低成交额连续涨停存在硬门槛漏检风险，且没有完整市场外叙事发现能力；U01/U03因缺历史全市场与板块/单元回执，真实历史输出仍为UNKNOWN。
- 七只股票完整多单元point-in-time盲测未完成；不改生产阈值、main或调度。



## 历史回执缺失时的强制反事实重建规则（2026-12-23）

- 历史真实输出回执缺失，只能限制“当时系统实际是否发现/推荐”的事实结论；绝不能阻断反事实策略能力回放。
- 必须并行执行实际历史回执审计与反事实能力重建。冻结原代码/原参数，恢复as_of可得行情、板块、K线、资金、公告、舆情，逐单元重跑并定位漏斗失败环节。
- 主数据源缺失时必须尝试替代源、历史归档、交易所/公司披露及标注清楚的代理数据；未能恢复的字段登记DATA_CAPABILITY_GAP，继续其他可跑样本。
- 分开报告ACTUAL_SYSTEM_OUTPUT、ORIGINAL_COUNTERFACTUAL_REPLAY、PROXY_REPLAY、ENHANCED_EXPERIMENT；不得把增强策略发现冒充原策略能力。
- 强制流程：docs/self_learning/2026-12-23-counterfactual-replay-required.md。

### 龙头与妖股反事实回放：全市场历史数据恢复启动（研究分支）

- 新增研究脚本 `scripts/replay_leader_demon_baostock.py` 和隔离workflow `.github/workflows/replay-leader-demon.yml`，先以2024-11-13为单日验收点，调用BaoStock历史日期证券列表及不复权日K，重建当日历史A股池并逐级计算U03成交额Top60、U06涨幅/成交额Top40硬门槛。
- 首次Actions run 51195041851虽为workflow success，但输出历史证券池0行；回查发现证券代码正则多转义，**该次运行判为无效，不计入回测成果**。
- 已修正正则，并加入历史股票池非空、日行情覆盖率至少90%、三只妖股目标行均存在的fail-closed质量门；证据artifact即使质量门失败也保留。
- 修正后run 51195087214正在执行；加入质量门后的run 51195346706已排队。尚无有效历史市场结果，不提前宣称U03/U06已发现或漏选任何目标。
- 该路线仅做事后公开历史重建，不证明小艺当时采集/消费；不改生产参数、生产状态、main或调度。BaoStock官方接口说明见 https://github.com/baostock/baostock/blob/master/docs/pythonAPI.md。

### 七股回退盲测：QTrade覆盖集反事实重放路线

- 新增 `scripts/replay_leader_demon_qtrade.py`，按七只固定样本的关键as_of日期恢复QTrade历史日线，逐日重建覆盖集market_all；原样运行U03/U06的test模式单元，U03通过精确K线fixture回放，U06只解释涨幅/成交额硬门槛和Top40。
- 该路线使用已校验SHA的2022–2026年度Parquet分片，覆盖约4,422只证券；不声称完整A股覆盖。涨跌幅由原始收盘价/前一有效收盘价推算，成交额可用；历史换手率、流通市值缺失，因此U06评分/推荐层级不作结论，U01因历史板块成员缺失暂标DATA_CAPABILITY_GAP。
- 首次QTrade workflow run 51195881432因研究分支缺少加载器文件 `scripts/replay_qtrade_u28_universe.py` 而导入失败；已将main同SHA版本纳入研究分支，加载器缺失问题已由run 51195997624验证修复；该次随后暴露无前收盘价行问题，最终修正run 51196297580通过。失败run不计入策略成果。
- `source_available_at`按历史收盘时点作回放截止代理，不能当成原始归档时间；`collected_at`记录本次事后下载时间。所有结果只属于public_history_reconstruction，不证明系统当时实际消费。


## 新增业务构思与单元细化蓝图（2026-12-23）

- 总体业务构思统一见 docs/blueprint.md 第21章。
- U10/U11/U12公司全景与情报职责细化：docs/unit_blueprints/U10-U11-U12-company-intelligence.md。
- U13/U08/U09资金周期、价格筹码与做T细化：docs/unit_blueprints/U13-U08-U09-fund-price-chip-research.md。
- 多单元同标的研究、生命周期、反向盲测：docs/unit_blueprints/multiunit-company-case-and-lifecycle.md。
- 以上是构思/职责细化，不等同于代码和生产能力已完成；各单元继续独立运行、独立保存判断，开放扩展新维度，不引入中央门禁或统一评分。

### 七股QTrade反事实回放：首轮数据与单元回执

- Actions run 51195997624已完成5个年度Parquet分片的SHA校验，共5,226,804行；七个目标日覆盖集约4,117–4,176只证券，七只目标股均有目标日行情。
- U03入口成交额Top60排名：大众交通23、四川长虹11、拓维信息22、常山北明2、日出东方57、葫芦娃274、九阳股份606。
- U06入口涨幅/成交额Top40排名：大众交通10、四川长虹15、拓维信息20、常山北明14、日出东方74（未进Top40）、葫芦娃39、九阳股份35。
- 首轮实际单元运行6/7日期成功；葫芦娃2024-11-26因覆盖集含无前收盘价的新上市记录，派生change_pct为null，原U03/U06比较时报TypeError。已在研究脚本中排除无法计算涨跌幅的行并记录数量，run 51196297580已通过，七日14次U03/U06单元回执全部success。
- 结果只代表QTrade覆盖集的公开历史反事实重建；U06分数因换手率/流通市值缺失不解释；U01仍缺历史板块成员。不得把这些结果说成系统当年真实发现/推荐。


## 七股历史反事实回放最新状态（2026-12-23）

- QTrade 2022–2026五年数据分片已通过SHA校验，合计5,226,804行；七个目标日期覆盖约4,117–4,176只证券。
- Actions Run 51196297580 / Job 158127801157 SUCCESS：七个日期U03/U06原参数反事实运行均成功。入口排名和数据边界见 PROGRESS.md 十二-J。
- 结果仅代表QTrade覆盖集，不等同完整A股全市场或历史真实系统输出；U01历史板块成员、U06换手/流通市值、资金/筹码/叙事等仍待补充。BaoStock全市场路线并行继续。

### 七股第一批U03/U06回放完成（2026-12-23）

- 最终成功run：51196297580 / Job 158127801157；质量门3/3通过；artifact ID 17606200856，SHA256 `6998f3cb5f400082869aaced81b917089b2998c3a703b0d374cc7faf19a3bd50`。
- 七个关键截面均完成U03与U06原参数mode=test回放。U03成交额Top60排名：大众交通23、四川长虹11、拓维信息22、常山北明2、日出东方57、葫芦娃274、九阳股份606。U06涨幅/成交额Top40排名：大众交通10、四川长虹15、拓维信息20、常山北明14、日出东方74、葫芦娃39、九阳股份35。
- U03实际评分箱：大众交通77.1、日出东方80.0进入recommend；四川长虹66.0、拓维信息59.5、常山北明59.7进入watch；葫芦娃和九阳股份在Top60之前被排除。
- U06只解释Top40硬门槛；历史换手率和流通市值缺失，分数/箱体不作结论。U01历史板块成员、U06叙事、U13多周期资金、筹码和T-20至T+20逐日窗口仍未完成。
- 该批是QTrade约4,422只证券覆盖集的公开历史反事实重建，不等于全A股，也不证明小艺当时真实采集/发现/推荐；ACTUAL_SYSTEM_OUTPUT仍为UNKNOWN。

- U26多AI独立反馈信息箱细化：docs/unit_blueprints/U26-multi-ai-feedback-learning.md（仅蓝图，尚未接通模型连接/自动采集）。
