# U31 跨单元综合审核与特别推荐｜单元蓝图（只读矩阵原型阶段）

> **状态**：`CODE_READY（实现已由PR #571合入main，2027-01-02）`；U31仍**未注册、未调度、未部署、未生产验收**。本蓝图是实施登记，**不替代main `docs/blueprint.md`**；代码合并不构成生产准入或Owner授权。

## 1. 定位

用户 2027-01-01 表述：在独立业务单元发布各自输出后，做**跨单元最终综合审核**；不要求所有单元输出齐全，把「多单元共振/重合、资金支撑、消息面支撑、板块异动支撑、曲线/位置/技术形态」并列对照，审核时点约推荐后 3–4 小时。

演进稿定义（§2.5）：U31 是**全系统最终综合审核与特别推荐单元**，只读接收全部合格独立业务单元已发布的公开结论、理由和证据引用；动态发现未来U32+，不固定U01–U30，不要求所有单元输出齐全。

**阶段顺序**：保留现有只读证据矩阵作为事实基础；完成历史快照/隔离测试、动态单元发现、正式票与观察票分层、U08隐私、来源独立性及UNKNOWN纪律验证后，进行架构审查，再实现U31自身综合评分与特别推荐。当前原型不输出总分/排名；这是当前阶段限制，不是最终目标禁止。

**红线**：不复活 PR #519 的旧 `RESONANCE_WEIGHTS` / `resonance_score` / `top_symbols` 中央加权排序实现。当前 U31 原型无总分、无排名；最终目标允许 U31 自己综合评分/排序/特别推荐，但只在 U31 自身输出内生效，不控制或覆盖任何上游单元。

## 2. 一览表

> **统一口径（2027-01-01）**：只读是上游输入边界，不是 U31 自我判断边界。最终输入动态发现全部已注册且发布合格公开输出的独立业务单元，未来 U32+ 自动纳入；不硬编码 U01–U30、不等票齐。U31 自己评分、排序、特别推荐；不写回、不覆盖、不门禁、不阻塞、不回流上游。当前代码仍为只读矩阵原型，目标评分尚未实现。

| 项 | 内容 |
|---|---|
| 单元 ID | `u31_cross_unit_resonance`（**目标 ID，未写入 registry/PLANNED**） |
| 目标职责 | 最终综合审核、四周期独立评分、推荐排序与特别推荐；当前先保留只读证据矩阵原型 |
| 逻辑责任域 | 不新增域；按 §2.6 六域，U30/U31 均须各自独立准入后才纳入映射 |
| 输入 | 公开输出池 `*/latest.json`（按已核实 `data_date` 严格过滤）、已发布 `market_kline_daily_*` 事实、可选 U26 案例库 |
| 输出 | 并列证据矩阵（JSON / Markdown），stdout 或调用方指定的本地报告 |
| 调用方参数 | `--data-date`（必填）、`--facts-dir`、`--cases`、`--review-lag-hours`、`--format`、`--output` |
| 唯一入口 | `ci/u31_resonance_evidence_matrix.py` |
| 唯一契约 | `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md` |
| 守卫 | `tests/test_u31_resonance_evidence_matrix.py`（38 项；段 116 18→27、段 118 27→33、段 121 33→38 含 U13 融合消费守卫） |
| 注册/调度 | 均无；不写 `registry.py`、`PLANNED`、`ci/run_group.py`、`ci/schedule_registry.py`、cron |
| 审核时点 | `--review-lag-hours` 仅元数据；现有 cron 最晚 `afterhours` UTC 7:10 / `watchdog` UTC 7:45，18:10–19:10 北京无对应组，须 Owner 单独指定 |

## 3. 用户列举维度的落地映射

| 用户维度 | 落地字段 | 权威来源 | 状态/局限 |
|---|---|---|---|
| 多单元共振 / 重合 | `unit_evidence` / `unit_count` / `strong_units` | 24 个单元公开票箱；`ci.unit_consensus_audit.build_consensus` 语义 | 单元数不等于独立证据数；U26 案例仅交叉对照 |
| 资金支撑 | `fund_support` | `core.fund_attitude.classify_fund_attitude` + U13 `flow_windows` | 五态；窗口不完整 `insufficient_data`，不代理补齐 |
| 消息面支撑 | `news_support` | U10 `symbols`、U15/U16 `global_news`、U27 `source_sections` | `published_at=missing` 不推断消息时点；全局新闻不归因个股 |
| 板块异动 / 话题热度 | `sector_move` / `theme_heat` | U05 `top_boards`、U11 `hot` × 单元 `main_lines` 精确同名 | `unit_level_only=True`，不臆造个股成分映射 |
| 曲线 / 位置 / 技术形态 | `price_shape` | `core.features.kline_features` + 已发布 `market_kline_daily_*` | `public_history_reconstruction`、`source_timestamp=missing`、`pit_eligible_claim=False` |
| 价格响应（§2.5 提及） | `price_response` | U30 未注册/无公开输出 | `not_observed`，不臆造 |
| 观点分歧 / 风险缺口 | `divergence` / `risk_gaps` | U19 `doubted`、U29 `watch/pending`、`risks`、`invalid_conditions` | 保留反对理由与失效条件，不覆盖上游 |

## 4. 去重与复用

- 复用 `ci.unit_consensus_audit.build_consensus`（U26 历史共识语义）、`core.fund_attitude`（资金五态单一语义源）、`core.features.kline_features`（U07 已用的纯计算技术特征）；静态守卫固化复用事实。
- 复用 PR #519 已获认可的**只读数据接入**部分；**不复用**其 `RESONANCE_WEIGHTS` / `resonance_score` / `top_symbols` / 按分排序。
- 不重复 U19（个股级二次复核，输出确认/存疑）、不替代 U27（展示各单元自己的结果）、不覆盖 U23–U26 学习链、不建立中央业务评分/投票/否决/跨单元强制门禁；允许未来 U31 在自身输出内独立综合评分/排序，不得覆盖上游。
- U08 私有持仓与做 T 输出排除；`market_all` 恒排除（专用嵌套分支）；不读 GitHub、不读 Secret、不发网络请求。

## 5. 实测（`runtime-data` `7b2ee568`，2026-12-31，`--review-lag-hours 4`）

24 单元 → 127 并列证据行、46 多单元、36 来源独立、15 来源未知、2 `fund_backed`、12 消息线索、25 题材命中、25 板块命中、14 K 线形态、45 待二次审核重合观察行（其中 2 行带资金支撑）；support 131 / observe 104 / doubted 0；U26 120 案例 → 11 历史共识组（仅交叉对照）。两个「来源独立 + 资金支撑 + K 线形态」结构标签行：`sz002268`（8 单元）、`sz002439`（6 单元）——结构描述，**不是推荐或排名**。

38 项守卫 OK（段 121 后）；段 120 复用三方一致的 3 行夹具确定性修复后全量全绿，段 121 新增 U13 融合视图 16 项守卫与 U31 5 项消费守卫 → **3026 tests OK / 0 failures**，与本原型语义无关。

## 6. 准入清单（须 Owner 逐项核销）

| # | 门槛 | 当前 |
|---|---|---|
| 1 | 历史快照 / 隔离测试验证来源独立性、重复引用、观点分歧、证据缺失、输出稳定性 | 38 项守卫已覆盖，待独立架构审查 |
| 2 | 「不合并总分、不排名」是否修订 | **Owner 显式指令已收到（2027-01-01 07:47 +08，M-00）**：授权读取全部合格独立业务单元已发布公开输出后的下游事后综合评分（不要求所有单元输出齐全，未来U32+动态纳入），限定不得控制/参与独立单元自我选票机制；**文档化架构修订与实现准入未完成**，原型仍无总分/无排名；不复活 #519 中央加权排序 |
| 3 | 架构审查通过后才决定独立单元实现 | 待 Owner |
| 4 | registry / 六域映射正式纳入 | 未纳入 |
| 5 | 审核时点与调度组（推荐后 3–4 小时） | 无对应 cron；`--review-lag-hours` 仅元数据 |
| 6 | 权威个股成分映射 / 消息发布时间 / 真实 PIT K 线 | 均缺，标 UNKNOWN，不臆造 |
| 7 | 自然运行回执 / 真实行情验收 / 生产验收 | 均未发生 |

## 6.2 Owner 唯一红线（M-00，2027-01-01 07:47 +08，署名：混元英钊）

- U31只读取全部合格独立业务单元已发布的公开输出，并在U31自身输出内综合评分/排序/特别推荐；**不能控制、也不能参与其他独立单元的自我选票机制**。
- 时序边界：只消费已发布推荐票、输出在其后、不反向牵引/提前干预/阻塞出票。权力边界：评分只作用于 U31 自身下游审核输出、不写回上游、不改单元评分/候选/推荐状态/策略参数/阈值/调度、不投票覆盖、不建跨单元门禁、输出不回流为上游输入。
- 权威口径与标记索引：演进补充稿头部红线块与 §9、矩阵 §G、接手 README §11、审计稿 §8；主仓登记表见 `docs/blueprint.md` 段 115 续节。
- **GPT 设置原始要求溯源（M-13）**：M-13｜GPT 设置原始要求溯源（U31 自动按这个）：原大蓝图与 GPT 设置时已有「每个单元独立、互相协同、互不干扰」「先独立运行、观察真实结果，再做跨模块综合；综合层只消费各单元已产出的结果，不反向成为各单元的前置门槛」「统一汇总器独立读取并形成一份推荐报告，保留子策略原始评分并另算综合参考分；汇总器未完成不影响单元启动和观察记录」（云仓 `TASK_SYSTEM_PROGRESS_BOARD.md` 2026-12-21、`AI_WORK_METHOD.md` §14.3；main `docs/blueprint.md` §十五/§43.5/§46 章首）。**U31 自动遵循，无需额外授权**；M-00 是其在 U31 语境下的具体化而非新造红线。措辞历史措辞曾固定为U01–U30推荐票；当前统一为动态发现全部合格独立业务单元已发布公开输出，未来U32+自动纳入，不要求票齐；缺失只标记UNKNOWN，不等待、不催办、不阻塞、不凑数。完整原文与索引见 PR #525 演进补充稿 §9.0 / 矩阵 §G / README §11。

## 6.3 推荐票到达只读证据层（段 116，M-00 代码级落地，署名：混元英钊）

- **新增顶层字段** `ticket_arrival`：`DECLARED_TICKET_PREFIXES` = `u01`–`u30`（Owner M-00 声明性前缀，`registry_based=False`、`authoritative_unit_roster=False`）；`ticket_definition` 要求已发布 `latest.json` 的 `data_date` 与调用方核实日期一致且至少一行带 symbol 的票箱行，空票箱不算票、不凑数。
- **状态**：`not_evaluated` / `no_declared_tickets_received` / `partial_tickets_received` / `all_declared_tickets_received`；`review_eligible` 仅票全到齐为 `True`，但恒 `review_eligible_is_gate=False`、`review_eligible_is_score_trigger=False`、`matrix_emission_independent=True`；`no_wait/no_chase/no_padding/no_blocking=True`，`upstream_vote_mechanism_participation/output_reflow_to_upstream=False`。
- **不改**：`MATRIX_STATES`、bounded 早退语义、`status`、`items`、治理恒值中的评分红线、唯一入口参数、registry/调度/cron、上游文件。**不新增接口**，仍为 `ci/u31_resonance_evidence_matrix.py`。
- **负向守卫**：9 项新增（静态 NAME-token 禁等待/催办/轮询/派发/registry/投票路径；功能覆盖票未到齐仍出矩阵、差集只作 UNKNOWN、空票箱不凑数、上游 `latest.json` 字节不变、bounded 状态、30 票全到齐仍无评分/排名/投票/注册）。
- **实测（同 `7b2ee568` 快照）**：24 单元已发布输出、11 单元带票箱行 → `partial_tickets_received`、`11/30`、`review_eligible=False`、缺 19 前缀；`items` 与段 113 基线逐字节一致。11/30 只描述该快照，不推断上游出票状态；按 M-00 此快照下二次审核到达条件未满足，原型仍只做并列证据研究。
- **层级**：到达层是 M-00 的**可核验证据**，不是架构审查通过、不是准入核销、不是综合评分实现、不是门禁。

## 6.4 到达差集逐单元可核验化与票箱口径敏感性对照（段 118，M-15，署名：混元英钊）

- **缺口**：段 116 的 `11/30` 只是聚合计数，无法回溯到具体已发布输出文件；`PICK_BOXES` 含 `watch`/`pending`/`early_watch` 观察类 box 的口径也未显式声明，容易被误读成「上游未出票」。
- **落地**：`ticket_arrival` 新增 `ticket_box_scope`（口径声明、与 `items` 同源、`strong_box_only=False`）、`per_unit_observations`（逐已发布输出的 box 行数 / 带 symbol 行数 / 二态观察标签 / `upstream_ticket_state_inferred=False`）、`strong_box_ticket_units` 与 `strong_box_contrast_received_prefixes`（描述性口径敏感性对照）；`GOVERNANCE` 增 `per_unit_arrival_observations_are_descriptive_only=True`、`strong_box_contrast_is_arrival_count=False`；`LIMITATIONS` 增一条口径纪律。
- **实测（同 `7b2ee568`）**：24 条逐单元观察＝24 份已发布输出；11 条 `symbol_bearing_pick_box_rows_observed`、13 条 `no_symbol_bearing_pick_box_rows_in_published_output`；强票箱对照 **10/30**，与 11 的差额来自 `u29_early_risk`（12 行全为 `pending`）。`received_declared_prefixes`、`review_eligible`、`items`、`summary` 与段 116 基线逐字节一致。
- **守卫 27 → 33 项**：口径声明同源、观察覆盖每个已发布输出、观察不推断上游状态且无评分/门禁字段、强票箱对照不改到达计数、bounded 早退观察为空不凑数、30 票全到齐观察仍描述性且无评分。**不新增接口、不新增调度入口**。

## 6.5 夹具确定性修复与四方接线只读对账（段 120，署名：混元英钊）

- **授权判定**：Owner 08:51 +08「只要框架进度需要，经过验收的，不触碰红线的，你可以全权决定」；三项条件同时满足才自主决定。
- **推进一**：复用 #518/#526/#527 三方**字节一致**的 3 行测试夹具确定性修复（`expire_at="2999-12-31"`、两处 `today="2026-12-31"` 显式传入），不改生产代码、不改 U31 语义、`items` 逐字节不变；本地全量 **3005 tests OK / 0 failures**，原型首次具备精确 HEAD CI 全绿条件。
- **推进二**：对 `AGENTS.md` / preflight `REQUIRED_FILES` 与两个 `REQUIRED_MARKERS` / 启动自检段 / workflow 精确 paths 做**只读显式对账**：#519 `6d9c2259` 已登记 `UNIFIED_RESONANCE_SCREEN_001`（1/3/2/1），main 与 #532 四个文件均无 U31 登记。按 #519 Review 第二条「同一精确集成 HEAD 显式对账」与共享文件单写者纪律，**本轮不接线、不触碰四类文件**，只固化可核销清单。
- **边界**：不写 main、不合并、不注册、不调度、不部署、不复活 #519 加权排序；CI 全绿不等于已合并或架构审查通过，只读对账不等于四方接线已核销。详见 `docs/audit/2027-01-01-u31-four-way-wiring-reconciliation-and-ci-green.md`。

## 6.6 U13 资金证据可选只读消费（段 121，署名：混元英钊）

- **背景**：Owner 08:57 +08 授权「对于 U31 需要的，可以扩展同步到其他单元；比如 U31 需要资金验证，但资金小单元目前还没做到，先帮其按这个小单元的设定综合全盘融合设定去完善」。
- **按 U13 既有设定融合**：新增 `ci/u13_fund_attitude_fusion_view.py`（契约 `docs/U13_FUND_ATTITUDE_FUSION_VIEW_CONTRACT.md`、16 项守卫），复用 `core.fund_attitude` 的 `classify_fund_attitude` / `build_symbol_attitudes` / `classify_sector_flow_alignment` 与 `units.u13_fund_flow_windows` 窗口聚合，把 U13 已发布 `active` 行与 `fund_flow_daily` 已发布事实融合为并列资金证据；PIT 纪律、UNKNOWN 不补零、同源不重复计数。实测 87 行、`fund_backed` 22、87 行 `sector_flow_unknown`。
- **U31 侧**：新增 `--fund-fusion <视图 JSON>` 与 `_fund_fusion_map()`，缺省关闭时 `items` 与段 118 基线逐字节一致；启用时只在 `fund_support` 并列追加 `fusion`（`fund_fact_attitude` / `source_independence` / `evidence_completeness` / `risk_gaps` / `is_gate=False` / `does_not_change_attitude=True`），**不改 `attitude` 主判定**、不改 `ticket_arrival`、不触发评分/排名/投票/注册。实测 55/127 行获得并列证据。
- **红线**：`fund_fusion_is_gate=False`、`fund_fusion_does_not_change_attitude=True`；不改 `units/u13_fund_flow*.py` / `core/fund_attitude.py` / registry / 调度 / cron，不写回上游、不成为 U31 前置门槛（M-13）、不参与 U13 自我选票（M-00）。守卫 33 → 38 项。

## 6.7 「比喻」泛化到任意小单元与通用融合视图消费（段 123，M-18，署名：混元英钊）

- **授权澄清**：Owner 09:34 +08「我只是一个比喻，他可以扩展到任何一个小单元！只要U31需要，不改变原小单元红线总框架红线。同步优化升级式升级」——段 121 的「资金小单元」只是举例；当前原型适用 U01–U30 任意单元；最终目标动态适用全部合格独立业务单元，触发＝「只要 U31 需要」，三条红线（M-00 / M-13 / 各原小单元与总框架红线）不变。通用纪律与统一信封见 `docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md`。
- **泛化首例**：`ci/u11_theme_heat_fusion_view.py` + `docs/U11_THEME_HEAT_FUSION_VIEW_CONTRACT.md` + 16 项守卫。按 U11 既有设定复用 `hot` 榜与 `boards_concept` / `boards_industry` 已发布事实；15 题材 / 221 板块名称 / 127 symbol 行、25 行题材精确同名匹配（与 `theme_heat.matched` 一致）、102 行 `not_observed`；题材级全盘并列，symbol 级只按单元显式 `main_lines` 精确同名挂载，`unit_level_only=True`、`does_not_claim_component_mapping=True`，不冒充成分映射、不重造热度公式。
- **U31 通用可选消费**：`--fusion-view <uXX>=<路径>`（可重复）、顶层 `fusion_views` 只读层、`_view_redline_ok` 信封恒值校验、白名单 `fusion_evidence`（`evidence` 内评分语义键名二次过滤）；`GOVERNANCE` 增 `fusion_views_are_gate=False` 等 4 键。缺省关闭逐字节一致；bounded 状态 `redline_violation_rejected` / `view_kind_mismatch` 等只登记不改矩阵。实测 127 行获并列条目、`matched_item_rows=25`，`items` 其它字段变化 0 行、`summary` / `ticket_arrival` 逐字节一致、主判定均不变。守卫 **38 → 46 项**（8 项通用消费守卫，含 30 票全到齐且挂载通用视图仍无评分/排名/投票/注册）。
- **精确 HEAD CI 回执**：#532 `18ffb350` 三项 SUCCESS（freshness / unit-tests / notification-safety），#525 `9d065201` freshness SUCCESS，云仓 `90c97c23`；决策卡 `8270488792`。详见 PROGRESS 第一百二十四段，全绿不等于已合并或架构审查通过。
- **红线与边界**：`--fund-fusion` 兼容通道原样保留；不成为 U31 前置门槛、不改任何单元选票机制、不启用评分；不新增接口以外的调度入口、不注册、不调度、不部署、不复活 #519 加权排序。后续任意单元实例按通用契约 §二 六步纪律逐段同步与验收。

## 7. 边界与状态分层

不改 `registry.py`/`PLANNED`/单元代码/评分/阈值/调度组/三层白名单/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel；零网络/零时钟/零日历；默认 stdout 不写盘。

演进稿候选 / main 权威母版 / 只读核查 / 契约已写 / 原型代码 / 本地守卫 / 精确 HEAD CI / 已合并 / 四方规则接线 / 架构审查 / 独立单元实现 / 注册 / 调度 / 部署 / 自然运行 / 真实行情验收 / 生产验收互不冒充。**双负向**：并列证据矩阵与「待二次审核重合观察行」不等于推荐、筛选结果或买卖建议；`unknown` / `insufficient_data` / 无充分共振候选不等于资金不认可、消息不存在或单元判断错误。

## 7. Owner 最新职责定案：最终综合审核与特别推荐

U31 的最终目标不是停留在并列证据矩阵，而是成为**全系统最终综合审核与特别推荐单元**。U31 读取所有独立业务单元已经发布的合格公开输出，独立综合评分，并只在 U31 自身输出中给出特别推荐和排序。

- **全量动态范围**：全部已注册独立业务单元及未来新增 U32+；不固定 U01–U30。U31 自身和纯治理/工具组件不作为业务推荐来源。
- **上游独立性**：每个上游单元继续独立研究、独立评分、独立出票。U31 不改变上游任何评分、策略、阈值、候选、票箱、调度，不写回、不门禁、不等待、不催办、不阻塞、不回流。
- **四周期 100 分制**：宏观政策、产业景气、资金流动、市场技术各 25 分；四周期用于多维审核，不要求四项全部共振才能特别推荐。
- **基础特别推荐**：同一股票至少被两个不同、合格、独立业务职责单元以正式推荐票触发，即进入基础特别推荐审核；不要求两个理由映射到不同周期，不要求四周期齐全，也不要求底层事实来源不同。单元身份/职责独立性决定是否算两个单元；事实来源独立性另行评估，不得混为一谈。
- **推荐层级递进**：基础层由两个不同合格业务单元正式触发决定；3+业务单元仅是强化候选，还须理由互补、市场接受度、事实质量及资金/价格响应支持；最高层须更充分的资金认可、技术响应、风险验证与历史回放/样本外。3/4或4/4周期覆盖只能作为并行质量证据，不能单独决定或自动升级推荐层级。
- **资金优先但不误设门槛**：资金正向提升置信度/强化层级；明确强负向资金、重大风险或关键反证可使U31自身降级/否决；资金 UNKNOWN 不冒充不认可，须披露并限制最高层级。基础两单元正式触发不强制包含资金周期。
- **独立证据与置信度**：跨单元重合和来源独立性用于验证，不把单元数当独立来源数；同一底层来源重复引用不重复加分。反对意见、风险和失效条件必须并列。
- **观察票分层**：watch/pending/early_watch 是观察，不等于正式推荐票；正式推荐票和观察条目不得混计。
- **U08 隐私**：私有持仓、账户、成本、数量、交易计划绝不读取；仅允许经明确公开及白名单净化的最小公共回执。
- **UNKNOWN 纪律**：未知值不填零、不作为正向支持、不通过缺失维度归一化虚增总分。两个合格业务单元正式触发可在部分周期UNKNOWN时进入基础审核；周期覆盖不足时披露UNKNOWN并限制强化/最高层级，不得伪造完整总分。
- **回测纪律**：首版评分映射和推荐层级阈值经历史回放、样本外验证和失败案例校准；验证前标 experimental/unvalidated。
- **当前状态**：以上是已确认的目标架构；现有代码仍为只读矩阵原型，四周期评分和特别推荐尚未实现，未注册/调度/部署/生产验收。

## 8. 动态范围与实施缺口

- 当前原型的 `DECLARED_TICKET_PREFIXES`、`--fusion-view` 前缀校验仍是 U01–U30 声明性范围，不是权威注册名单；最终架构须改为从权威注册表动态发现合格独立业务单元，不能把固定前缀当作永久范围。
- 动态发现只纳入已注册、独立业务职责明确且有合格公开输出的单元；排除 U31 自身、治理/工具组件、未发布/不合格输出。缺失只记 UNKNOWN，不等待、不催办、不阻塞。
- 观察票 `watch/pending/early_watch` 与正式推荐票分开统计；观察重合不等于正式推荐支持，更不等于特别推荐。
- 来源独立性需使用稳定供应商身份和底层来源 lineage；无法证明时 UNKNOWN，不以字符串引用数量替代独立性。
- U08 私有数据完全排除；只有公开白名单净化的最小公共回执可以考虑进入矩阵。
- 四周期各25分是目标设计，不是已验证模型，作为并行解释/评分支线；基础特别推荐由两个不同合格业务单元正式触发决定，不以2/4周期作入口。3+业务单元仅构成强化候选，仍须理由互补、市场接受度和事实质量/资金响应支持；四周期覆盖本身不自动升级推荐等级。未知不补零、不按已知维度重算虚增；回测和样本外验证前标 experimental/unvalidated。
- 特别推荐无固定数量配额；未达到证据、资金、风险和验证条件时允许零推荐。
- 当前只读矩阵原型已具备的测试不等于上述目标能力已经实现；动态范围、评分、特别推荐及注册/调度/生产验收均需分别完成。

## 9. 独立选票可核验证与注册准入证据链（段 132，M-23，署名：混元英钊）

- **主体澄清**：Owner「有31改U31」＝本节针对 U31 单元本身；U01–U30 与未来新增单元仍独立研究/评分/出票。
- **独立选票 12/12**：`ci/u31_independent_ballot_registration_verification.py` 的 C01–C12 从 `GOVERNANCE`、入口 AST、U31 契约与 §48.6 文本取证，实测 `independent_ballot_verification_passed`、0 unknown、forbidden token hits=none；恒值 `upstream_vote_mechanism_participation=False`、`does_not_interfere_upstream=True`、`final_ballot_form_implemented=False`。
- **注册准入 14 gates**：`evidence_observed 2` / `evidence_absent 4`（含 G03 M-00 到达 `10/30`）/ `declared_only_not_implemented 4`（四周期、特别推荐、动态发现、U08 公共回执）/ `not_observed 3` / `not_adjudicated 1`；`registration_verdict=not_adjudicated`，证据状态是分类不是裁决。
- **边界**：§48.6 优先级最高，「不得把文档决议写成代码或生产完成」不变；本段不注册 U31、不改 registry/cron/调度/部署、不启用综合评分、不干预任何上游选票机制；重启条件 7 条见主仓唯一契约 §四。
- **云仓**：`data_interfaces/u31_registration_readiness.json` 与 `U31_REGISTRATION_READINESS_SYNC_20270101.md` 为并列只读登记，不改 `runtime-data`、不落地凭据。


## 7.6 Owner 最新语义深化：跨单元异构理由融合（2027-01-01）

本节对基础特别推荐入口作进一步明确，优先于本契约早期仅按四周期数量判定基础特别推荐的表述：

1. **基础入口改为单元共振**：同一股票至少被两个不同、合格、独立业务单元正式触发，即进入 U31 基础特别推荐审核；不要求两个单元理由属于不同四周期，也不要求四周期先凑齐。妖股雷达与市场生态等异构组合可以成立。
2. **四周期保留为并行解释/评分支线**：宏观政策、产业景气、资金流动、市场技术仍各 25 分，服务综合解释、评分、置信度和层级增强；不再作为抹杀异构发现的唯一入口。不能将妖股情绪、历史身份、曲线美、市场生态等理由强行归入不匹配周期。
3. **单元数与证据数分离**：同一单元多理由、多票箱、多输出只算一个正式单元触发；两个单元引用同一新闻/底层来源，仍可记录为两个不同策略单元发现，但事实独立性标记 shared，不得冒充两份独立事实或抬高证据质量。
4. **独立性拆成多轴**：单元身份/职责独立、理由方法独特、事实供应商独立、raw-source lineage 独立、时间窗独立、结果非复制，分别记录，不合并成一个来源计数。
5. **理由保真与提炼**：保留各单元原始理由、理由类型、版本、时间、证据引用和风险；U31只做去重、互补、冲突识别和综合解释，不重写或覆盖上游结论。
6. **观察票不计正式触发**：watch/pending/early_watch 等仍可作为观察背景，不能补足两个正式单元触发。
7. **风险否决属于U31自身输出**：重大风险、关键反证、标的错配、证据过期可使U31降级/否决，但绝不删除或修改上游原始票。
8. **层级递进**：2个合格单元正式触发进入基础层；3个及以上单元仅是升级候选，仍须理由互补、市场接受度、资金/事实质量等增强条件；最高层还须强资金、技术响应、风险审查和历史回放/样本外验证。不能按单元数量机械升级。
9. **动态范围和隐私**：从权威注册表发现全部合格独立业务单元及未来U32+；U31自身、治理工具组件排除；U08私有数据不读取，仅可用明确公开白名单净化的最小公共回执。
10. **状态**：架构候选已补充；新增纯函数单元共振策略与测试已写入PR #532分支，尚未接入矩阵真实输入/输出，尚未获得本轮精确HEAD CI回执。不得宣称实际运行能力完成。

详细架构见 docs/U31_CROSS_UNIT_SYNTHESIS_ARCHITECTURE.md。


## 7.7 与实际矩阵字段的接线纠偏（2027-01-01）

- 当前矩阵原型的 unit_count / units 是所有带标的票箱（包含正式票与观察票）的描述性单元覆盖数；不能把它直接当正式触发数。
- 新增 formal_unit_count / formal_unit_ids / observation_only_units：正式数只从 STRONG_BOXES（recommend/candidate/confirmed/active）计算，观察单元单独保留。
- resonance_candidate_symbols 的基础交集观察改为要求 formal_unit_count >= 2，避免一个正式单元 + 一个 watch 单元被误识别为正式多单元共振。
- 新增回归场景：U01正式推荐 + U03仅watch，移除其他正式/反对单元后，formal_unit_count=1、候选为空。
- 这只是矩阵原型的正式票/观察票计数纠偏；它仍未完成权威注册资格校验、动态U32+发现、跨单元理由语义融合、真实来源lineage构建，也未把 unit-convergence 纯函数接入矩阵。
- 既有四周期纯函数保留为周期支线；新 unit-convergence 纯函数是跨单元入口。二者职责不同，后续由编排层分别调用，不能继续把“四周期两个周期”当作唯一基础入口。


## 语义精确化补充

“两单元正式触发”不是仅进入观察队列：在两个不同合格业务单元均正式触发、输入资格有效、且没有重大风险/关键反证否决时，U31基础层直接输出 special（基础特别推荐）。风险/资格校验是最终输出的必要保护，不得再额外要求先凑两个四周期。若存在重大风险或关键反证，U31可输出 not_recommended 并说明原因；上游原始推荐仍完整保留。


## 12. Owner 最新统一口径：跨单元异构理由融合（2027-01-01）

- **基础特别推荐**：同一股票至少两个不同、合格、独立业务职责单元正式触发，且无重大风险/关键反证否决，即输出基础特别推荐。妖股雷达+市场生态等异构理由组合成立；不要求两个理由落在不同四周期，不要求四周期齐全，不要求底层事实来源不同。
- **正式票纪律**：仅正式推荐票计数；watch/pending/early_watch不计。相同单元多个理由/票箱/输出只计一个单元；未注册、治理/工具组件、未发布、过期、不合格输出不计。
- **独立性分轴**：业务单元身份/职责独立性判断是否为两个单元；理由方法独特性判断是否有互补增量；供应商、raw-source lineage、时间窗独立性判断事实质量。不同单元共用底层事实不抹去两个业务发现，但必须标记shared，不能虚增独立事实/置信度。
- **四周期**：宏观政策、产业景气、资金流动、市场技术各25分，作为并行解释、评分、风险和强化层支线；不能成为基础特别推荐唯一入口。周期UNKNOWN不补零、不缩小分母虚增总分。
- **升级层级**：2个合格单元正式触发＝基础特别推荐；3个及以上只构成强化候选，必须另有理由互补、市场接受度、事实质量/资金响应支持；最高层还须资金认可、技术响应、风险验证及历史回放/样本外验证。验证前标experimental/unvalidated，不按数量机械升级。
- **U31独有产物**：逐单元原始理由保真、重复理由去重、互补理由组、冲突理由组、共享/独立事实图谱、反证与失效条件、四周期状态、风险审查、综合解释与自己的分级/排序。U31不是把票数相加，也不复制任何小单元策略。
- **边界**：仅形成U31自己的下游输出；不写回、不覆盖、不命令、不门禁、不阻塞、不回流上游。动态发现未来U32+合格单元；U08私有数据不读取。
- **实施状态（2027-01-02）**：基础两单元共振决策、动态manifest资格发现、矩阵适配/只读入口、公开票行schema与box/stance二次校验、typed reason元数据/精确文本去重、本地事实快照SHA-256核对和权威registry/schedule只读观察已合入main；动态WHAT评分、语义互补/冲突、reviewer身份/证据正文、raw-source真实性、历史回放/样本外和跨仓自动同步仍待完成。U31未注册、未调度、未部署、未生产运行。

本节与旧“两个周期是基础特别推荐入口”的表述冲突时，以本节和 docs/blueprint.md §48.7 为准。


### 风险核验的负向保护语义（2027-01-01）

两个不同合格业务单元正式触发同一标的，是基础特别推荐的充分正向入口；**风险核验不是额外正向门槛，也不能要求凑齐四周期**。但最终输出前必须明确风险核验状态：
- risk_review_verified=True 且无重大风险/关键反证：输出基础特别推荐 special。
- 风险核验尚未完成/状态UNKNOWN：保留两个单元共振事实，输出 special_pending_risk_review；不得把UNKNOWN当作无风险，也不得伪装成最终推荐。
- 已确认重大风险或关键反证：U31自身输出 not_recommended/降级，并展示依据；不删除或改写上游推荐。
这只是U31自己的负向保护，不影响上游独立出票。


## 注册清单驱动的矩阵决策适配层（已合入main，PR #571，2027-01-02）

已合入 core/u31_matrix_decision_adapter.py 与 tests/test_u31_matrix_decision_adapter.py（32项适配器测试）。适配器只读调用`ci.governance_manifest.build_manifest()`，动态读取真实registry、单元角色/隐私状态/治理一致性，并重新校验公开票行schema、source_refs、正式票box与stance；未来U32+按manifest动态发现。它不修改原矩阵/上游、不注册/调度、不产生生产输出。

边界必须明确：
- raw-source lineage仍为UNKNOWN；matrix source_refs不能冒充raw-source lineage，独立事实来源不虚增。
- 未提供逐标的风险回执时，两个正式单元触发保留为special_pending_risk_review；风险回执必须有review_id、reviewer_id、匹配data_date和非空evidence_refs才通过结构检查。
- 当前回执仅做schema/date/evidence-reference结构检查，**不等于验证reviewer身份或实际读取核验引用证据**；生产级风险事实核验/来源认证仍未完成。
- PR #571已把只读候选入口/矩阵CLI接线合入main；不运行上游单元、不触发调度、不写runtime-data，也不等于正式scheduled workflow或生产输出。


## 10. 输出身份与隐私核验补记（2027-01-01）

U31矩阵读取器复用 `ci.snapshot.EXCLUDE_UNITS`，只读取真实直接子目录中的非符号链接 `latest.json`；要求目录名与JSON内部 `unit_id` 完全一致。U08私有目录和符号链接别名均拒绝；隐私排除清单不可用时fail-closed。决策适配器要求注册清单中的 `private` 是明确布尔 `False`，缺失或类型异常按UNKNOWN拒绝。当前仍未完成业务职责资格、公开输出schema权威验证和manifest唯一入口接线；详见唯一契约第13节及P0-02任务。


## 11. 正式票来源资格（P0-02候选实现）

U31只把显式声明为 `independent_business` 或 `independent_research` 的单元作为正式票来源候选；每张票还必须满足正式票箱、support stance、日期/身份/隐私与公开输出契约。其余职责类别可提供上下文、事实、风险或观察，但不能增加正式单元数。单元类默认 `u31_eligibility_class="unknown"`；未来U32+须在自身类元数据声明，不靠固定ID白名单。

当前角色审计：U01/U02/U03/U04/U06/U07/U09为独立业务策略；U28为独立研究；U05市场生态、U11主题、U15宏观为上下文；U10公告、U13资金为证据；U12/U29风险；U14数据；U16/U22–U27辅助；U17/U18/U20/U21观察；U19复核；U08私有排除。

**重要例外**：U05当前只发布市场级 `ENV:MARKET` 观察，不是个股正式票；U13当前资金输出也不是正式recommend/candidate票箱。它们可以贡献上下文/资金证据，但不能被U31改解释成第二张正式票。若要改变资格，必须由相应单元自己升级其输出契约和测试，U31不得替它改写。

资格字段只声明职责，不改变任何单元自己的研究/评分/出票行为。候选矩阵已加入 `U31_PUBLIC_UNIT_TICKET_ROW_001` 结构校验（正式正向票与负向doubted均须有非空理由，观察票可无理由但须有合法symbol）；它不验证事实真实性、raw-source lineage或审核者身份。权威manifest到唯一矩阵CLI的生产接线仍待完成。


## 12. 历史四周期兼容层（不属于当前评分支线）

`core/u31_recommendation_policy.py`仅保留旧`cycle_tier`结果的兼容解释，恒定`recommendation_decision=False`；旧四周期/25分制不作为当前评分支线、固定权重或推荐门槛。当前WHAT研究维度开放演化，WHEN/WHERE/WHY是时间、来源血缘和解释上下文。基础特别推荐仍由不同合格正式业务/研究单元的共振决策确定，两个不同合格单元正式触发即可进入风险核验；风险核验未完成保持`special_pending_risk_review`，已确认重大风险/关键反证由U31自身否决。

严格布尔验证适用于风险、市场接受度、技术响应、理由互补、事实来源独立性和历史验证；非bool值一律视为未核验。动态WHAT正式评分、历史回放和样本外验证仍未完成，未验证层级不得包装为最终推荐。

## 13. 动态维度与全局自我学习系统边界

U31的研究维度开放演化，不永久固定为四周期。WHAT定义实际研究维度，WHEN/WHERE/WHY分别作为时间、证据来源/血缘和研究解释元信息；维度只有通过完整历史回放、样本外、市场状态分层、基线对照、漂移和失败分析后才可正式评分。旧四周期保留兼容，不作为固定4×25模型或基础推荐门槛。

全局自我学习系统纵贯现有和未来所有单元。U31只向该系统提供自身研究档案，学习系统可按需只读索取；不向其他业务单元分发，不接受写回/控制。完整契约见`docs/U31_SELF_LEARNING_SYSTEM_INTERFACE.md`。当前无跨仓运行时拉取器。


## 14. 历史统一集成候选状态（2027-01-01，已由PR #571接替）

当前唯一集成候选为小艺PR #554（Draft/Open，未合并）。该分支已将权威manifest内部构建、只读矩阵入口、正式票资格适配、精确文本理由去重、动态维度结构校验和全局自我学习只读接口收敛到一条候选线。

- 唯一入口：`ci/u31_recommendation_entry.py`，内部构建权威manifest；输出仍明确 `score_calculated=false`、`ranking=false`、`registered=false`、`scheduled=false`、`deployed=false`。
- 理由融合：当前只按规范化后完全相同的文本去重；不同表达的语义互补、冲突和因果关系均不推断。
- 动态维度：`core/u31_dynamic_dimension_contract.py`只校验WHAT维度、版本、证据契约、来源策略、WHEN/WHERE/WHY上下文和验证回执结构；不认证事实、不计算评分。当前测试文件25项。
- 风险与事实：风险回执仅结构/date/evidence-reference检查，不代表reviewer身份已认证或证据正文已实际读取。矩阵新增`fact_id`/`fact_version`对本地不可变事实快照的SHA-256核对；只证明内部fact引用与内容一致，不认证供应商/采集器身份或raw-source来源真实性。
- 底层适配器不再接受自报 `risk_review_verified` / `major_risk` / `key_counterevidence` 布尔参数，可信身份与证据验证器接入前风险回执只能pending。当前代码/测试HEAD、CI与分支新鲜度以PR #557实时元数据和正文回执为准，不在单元蓝图内固定复制易过期SHA。
- 未完成：动态评分/维度交互与增量价值验证、历史回放/样本外、可信raw-source lineage、风险reviewer身份与证据核验、生产注册/调度/部署。任何一项不得由文档、结构校验或候选CI成功替代。
- U31仍只向下游交付自己的业务结果；内部研究资料只向全局自我学习系统开放并由其按需只读索取；不向上游或其他业务单元写回/控制。当前没有跨仓自动拉取器或后台同步运行证据。

- 风险回执修正：未认证的自报 `major_risk/key_counterevidence=True` 只进入 `unverified_risk_signals`，维持 `special_pending_risk_review`，不直接生成已确认veto；可信reviewer身份和证据内容验证尚未接入。
- 评分准入防误报：结构完整只表示字段齐全；在可信验证回执、事实真实性和raw-source lineage认证未接入前，`formal_scoring_eligible`恒False。自报认证布尔值不被信任；`structurally_validated`与正式评分资格分开计数。


## 15. 当前main实现状态（2027-01-02）

- PR #571已合并；代码验证基线（PR #572合并后、PR #573文档同步前）为`af5a66e7380e4d67f7df36d4f0203fae3738808b`。U31专项测试223项，Core 3,323 tests / OK，manifest 29/0/2。
- 已实现：两个不同合格业务单元正式触发的基础共振政策；权威manifest动态资格发现；只读矩阵/推荐入口；公开票行schema、box/stance、身份/日期校验；typed reason元数据与精确文本去重；本地事实快照SHA-256内容核对；registry/schedule只读观察。
- 尚未实现：动态WHAT正式评分与历史样本外验证；语义互补/冲突推理；可信reviewer身份/证据正文认证；供应商/采集器/raw-source真实性；跨仓运行时同步；自然市场验收。
- 当前仍未注册、未调度、未部署、未生产运行。风险核验未获得可信认证前保持`special_pending_risk_review`，不得自报布尔值通过。
