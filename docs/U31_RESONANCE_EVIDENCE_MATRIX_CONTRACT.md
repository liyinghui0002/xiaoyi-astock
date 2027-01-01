# U31 最终跨单元综合审核与特别推荐｜唯一契约（当前代码仍为只读原型）

- **规则 ID**：`U31_RESONANCE_EVIDENCE_MATRIX_001`
- **性质**：U31 的目标职责是最终跨单元综合审核、独立综合评分与特别推荐；当前候选分支已有矩阵共振诊断、动态维度schema与理由融合分支；动态维度正式评分/特别推荐仍未生产验证，且**未注册、未调度、未部署**。
- **权威关系**：Owner 2027-01-01 最新指令明确 U31 负责最终下游综合评分与特别推荐；U01–U30 及未来新增单元仍独立评分/出票。此下游评分不等于中央接管上游，不复活 PR #519 旧实现。
- **M-00 最新解释**：U31 只消费各独立单元已经发布的公开输出；范围动态覆盖全部合格独立单元，不固定为 U01–U30。U31 自己独立综合评分、排序和特别推荐；所有评分/排序只在 U31 自身输出中生效，不参与上游选票机制、不写回、不门禁、不阻塞、不回流。观察票与正式推荐票必须区分。U08 仅可提供经明确公开及白名单净化的最小公共回执，私有持仓信息永不读取。
- **与 PR #519 的关系**：#519 的 `RESONANCE_WEIGHTS` / `resonance_score` / `top_symbols` 已被 Owner Review 否决并要求不合并；本契约**不复活**该实现，只复用其已获认可的只读数据接入与 `ci.unit_consensus_audit.build_consensus` / `core.fund_attitude.classify_fund_attitude` 单一语义源。

## 一、唯一入口

```
python ci/u31_resonance_evidence_matrix.py \
  --outputs-dir <只读公开输出池> \
  --data-date <调用方已核实 YYYY-MM-DD> \
  [--facts-dir <只读事实池>] \
  [--cases <U26 cases.jsonl>] \
  [--fund-fusion <U13 只读资金融合视图 JSON>] \
  [--fusion-view <uXX>=<当前原型支持的 U01–U30 融合视图 JSON>] ... \
  [--review-lag-hours N] \
  [--format json|markdown] \
  [--output <本地报告>]
```

守卫：`tests/test_u31_resonance_evidence_matrix.py`（**46 项**，含静态红线守卫、M-00 到达层负向守卫、M-15 逐单元观察守卫、U13 融合消费守卫与 M-18 通用融合消费守卫；段 116 由 18 → 27 项、段 118 由 27 → 33 项、段 121 由 33 → 38 项、段 123 由 38 → 46 项）。通用契约：`docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md`；段 123 优化报告 `docs/audit/2027-01-01-u31-general-fusion-view-scope-check-and-plan.md`。报告：`docs/audit/2027-01-01-u31-resonance-evidence-matrix-check-and-plan.md`，段 116 优化报告 `docs/audit/2027-01-01-u31-m00-ticket-arrival-redline-optimization.md`，段 118 优化报告 `docs/audit/2027-01-01-u31-m00-arrival-observability-optimization.md`。单元蓝图：`docs/unit_blueprints/U31-cross-unit-resonance.md`。接口登记：`docs/deployment.md` 第二十二节。

| 参数 | 语义 | 缺省行为 |
|---|---|---|
| `--outputs-dir` | 只读取 `*/latest.json`，按 `data_date` 严格过滤，排除 `u08_position_t` | `data/shared_pool/outputs` |
| `--data-date` | 调用方已核实日期，**绝不读时钟推断今天** | 缺省 `date_unspecified`，非法形状 `invalid_date` |
| `--facts-dir` | 只读取 `market_kline_daily_<symbol>/<YYYY-MM-DD>/latest.json.gz` 等已发布事实 | 缺省则 `price_shape.state=not_observed` |
| `--cases` | U26 历史案例共识，仅交叉对照不与当日混算 | 缺省 `state=not_provided` |
| `--fund-fusion`（段 121） | 可选只读 U13 资金态度融合视图 JSON；**缺省关闭、非门禁、不改 `attitude` 主判定** | 缺省 `fund_fusion_state=not_provided`，`items` 与段 118 基线逐字节一致；bounded 状态 `rule_id_mismatch` / `fusion_not_ready` / `unreadable` / `no_items` 均早退 |
| `--fusion-view`（段 123，M-18） | 可选只读当前原型支持的 U01–U30 单元融合视图，格式 `uXX=<路径>`、可重复；**缺省关闭、非门禁、信封恒值不符 bounded 拒绝、多单元彼此并列不混算** | 缺省 `fusion_views.state=not_provided`、`items` 与段 118/121 基线逐字节一致；bounded 状态 `invalid_spec` / `prefix_out_of_scope` / `duplicate_prefix_rejected` / `unreadable` / `view_kind_mismatch` / `unit_prefix_mismatch` / `rule_id_mismatch` / `fusion_not_ready` / `redline_violation_rejected` / `no_items` 均早退且矩阵仍 `matrix_ready` |
| `--review-lag-hours` | 调用方声明的「推荐后 3–4 小时审核」滞后，**仅元数据** | 缺省 `review_lag_note` 声明不臆造时点；越界 `invalid_review_lag` |

**bounded 状态**：`date_unspecified` / `invalid_date` / `invalid_review_lag` / `no_outputs` / `date_mismatch_only` / `matrix_ready`。零网络、零时钟、零日历、不读 GitHub、默认 stdout 不写盘。

> **【混元英钊｜M-13 溯源补记】** M-13｜GPT 设置原始要求溯源（U31 自动按这个）：原大蓝图与 GPT 设置时已有「每个单元独立、互相协同、互不干扰」「先独立运行、观察真实结果，再做跨模块综合；综合层只消费各单元已产出的结果，不反向成为各单元的前置门槛」「统一汇总器独立读取并形成一份推荐报告，保留子策略原始评分并另算综合参考分；汇总器未完成不影响单元启动和观察记录」（云仓 `TASK_SYSTEM_PROGRESS_BOARD.md` 2026-12-21、`AI_WORK_METHOD.md` §14.3；main `docs/blueprint.md` §十五/§43.5/§46 章首）。**U31 自动遵循，无需额外授权**；M-00 是其在 U31 语境下的具体化而非新造红线。措辞此处为历史范围措辞；当前统一口径为动态发现全部合格独立业务单元，缺失输出只标记UNKNOWN，不等待、不催办、不阻塞、不凑数。完整原文与索引见 PR #525 演进补充稿 §9.0 / 矩阵 §G / README §11。

## 二、治理恒值（`governance`）

> **阶段口径**：本节 `False` 的 `composite_score` / `ranking` 等表示**当前只读矩阵原型**不输出评分/排名；不代表 U31 最终目标禁止自己的综合评分/排序。最终目标以本文开头和第七节为准：U31 在保留上游原始票的基础上，独立评分、排序和特别推荐，且仅作用于 U31 自身输出。

| 键 | 恒值 | 依据 |
|---|---|---|
| `composite_score` / `weighted_sum` / `ranking` / `vote` | `False`（当前原型） | 当前原型不评分/排序/投票；最终目标允许U31自身评分/排序，仍禁止覆盖上游或中央接管 |
| `writes_upstream` / `writes_runtime` / `blocks_upstream` | `False` | §2.5 禁止①④ |
| `non_gate` / `fail_open` / `u08_excluded` | `True` | §2.5、README §4 |
| `adjudication` | `none` | §2.4 治理层不做业务评分/投票/否决 |
| `ordering` | `symbol_lexicographic_stable_not_ranking`（当前原型） | 当前矩阵稳定输出顺序，不代表最终U31不得建立自己的推荐排序 |
| `registry_entry_created` / `scheduled` / `deployed` | `False` | §7「完成架构审查后再决定是否形成独立单元实现」 |
| `evidence_completeness_is_score_like` | `False`（当前原型） | 当前完整度为描述字段；未来U31综合评分须独立定义并保留证据置信度，不得用完整度冒充交易分 |
| `owner_architecture_amendment_required` | `False`（目标职责已获Owner确认）；`architecture_review_required` | Owner已确认目标职责；进入评分实现前仍须完成架构审查、历史回放与隔离负向验收 |
| `ticket_arrival_is_gate` / `upstream_vote_mechanism_participation` / `review_eligible_is_score_trigger` | `False` | M-00 唯一红线；到达层不得成为门禁、不得参与选票、不得触发评分 |
| `ticket_readiness_is_descriptive_only` | `True` | M-00：只登记已发布推荐票到达事实，不等待/催办/阻塞/凑数 |
| `per_unit_arrival_observations_are_descriptive_only` | `True` | M-15：逐单元到达观察只是描述性证据，不推断上游出票状态 |
| `fund_fusion_is_gate` | `False` | 段 121：U13 融合视图不得成为 U31 前置门槛 |
| `fund_fusion_does_not_change_attitude` | `True` | 段 121：只在 `fund_support` 并列追加描述性证据，不改主判定 |
| `strong_box_contrast_is_arrival_count` | `False` | M-15：强票箱口径敏感性对照不计入到达计数、不改 `review_eligible` |
| `fusion_views_are_gate` | `False` | M-18：任意单元融合视图不得成为 U31 前置门槛 |
| `fusion_views_do_not_change_attitude` / `fusion_views_do_not_change_upstream` | `True` | M-18：只在每行并列追加描述性证据，不改主判定、不改任何上游单元选票 |
| `fusion_view_scope` | `u01_u30_any_unit_on_u31_need`（当前原型兼容范围） | 当前融合视图实现仍有U01–U30范围约束；最终输入目标动态发现全部合格独立业务单元，含未来U32+，需在后续实现中升级 |

静态守卫断言源码可执行 token 中不存在 `RESONANCE_WEIGHTS` / `resonance_score` / `top_symbols` / 按分数排序等，且不存在 `requests.get` / `datetime.now` / `now_sh` / `subprocess` / `GITHUB_TOKEN` / `run_group` / `dispatch_workflow`。

## 三、并列证据矩阵字段

每行按 `symbol` 字典序稳定输出，字段**并列、无合并分**：

| 字段 | 内容 | 关键边界 |
|---|---|---|
| `unit_evidence` | 逐单元 `unit_id` / `box` / `stance`（support/observe）/ 原始 `reason` / 原始 `score` 透传 / `source_ids` / `fact_ref` / `source_timestamp` / `risks` / `invalid_conditions` | 不加工、不覆盖、不否决上游 |
| `source_independence` | `state`（`independent_with_some_shared` / `partial_independence` / `shared_source_only` / `unknown`）、`distinct_source_refs`、`shared_source_refs`、`distinct_source_ref_count` | **单元数 ≠ 独立证据数**；同来源重复引用不重复计数；字段缺失一律 unknown（§2.5 禁止②） |
| `divergence` | `doubt_units`、`opposing_reasons`、`observe_only_units`、`observe_reasons`、`risks`、`invalid_conditions` | 保留反对意见与失效条件（§2.5 输出要求） |
| `fund_support` | `core.fund_attitude` 五态（段 121 起可选并列追加 `fusion` 只读 U13 融合证据，不改主判定）（`fund_backed` / `fund_balanced` / `fund_withdrawing` / `fund_divergent` / `insufficient_data` / `not_observed`）+ `evidence_tier` / `window_status` | 窗口不完整不代理补齐，不用量价/换手补齐 |
| `news_support` | U10 个股公告线索、U15/U16 全局新闻线索、U27 展示分区、`published_at_state` | `published_at=missing` 不等于消息不存在或已验证；全局新闻不归因个股 |
| `theme_heat` / `sector_move` | 单元 `main_lines` × U11 `hot` / U05 `top_boards` 精确同名 | `unit_level_only=True`、`attribution=unit_declared_main_line_exact_name_match`，不臆造个股成分映射 |
| `price_response` | `not_observed` | U30 未注册 / 无公开输出，不臆造价格响应矩阵 |
| `price_shape` | `core.features.kline_features` 曲线/位置/技术形态（`ma5/10/20/60`、`ret5/20`、`from_high60_pct`、`from_low60_pct`、`smoothness`、`above_ma20`、`breakout20` 等） | 仅取 `quality.status=ok`、`data_date <= --data-date` 的最新已发布事实；`knowledge_mode=public_history_reconstruction`、`source_timestamp_state=missing`、`pit_eligible_claim=False`；事实日期落后时标 `staleness_note` |
| `risk_gaps` | 逐条列出来源缺失 / 资金窗口缺失 / 公告时间缺失 / K 线缺失 / 题材板块未同名 | UNKNOWN 不降级为零 |
| `evidence_completeness` | 描述性结构标签（`COMPLETENESS_LABELS` 六态） | 不是分数、等级、排名或阈值；`evidence_completeness_note` 显式声明 |
| `fusion_evidence`（段 123，M-18，可选） | 按 `unit_prefix` 分组的白名单描述性并列证据（`state` / `unit_scope` / `rule_id` / `attribution` / `unit_level_only` / `evidence_completeness` / `risk_gaps` / `source_independence` / `evidence`），恒带 `does_not_change_attitude=True` / `does_not_change_upstream=True` / `is_gate=False` | **只在提供有效通用视图时出现**；不改任何既有字段、不改 `ticket_arrival` / `summary`，`evidence` 内评分语义键名再过滤一次；多单元并列不混算 |

`summary` 全部是**描述性计数**；`resonance_candidate_symbols` 是「待二次审核的跨单元重合观察行」按 symbol 字典序的并列枚举，**不是筛选结果、不是推荐名单**；`no_sufficient_resonance=True` 时输出「无充分共振候选」声明，不凑数、不强行输出特别推荐（§2.5 禁止⑤）。

### 三之一、推荐票到达只读证据层（段 116，M-00 代码级落地，署名：混元英钊）

顶层 `ticket_arrival` 字段把 Owner 唯一红线 M-00 从**文档标记**变成**可核验的运行时证据**，由 `_ticket_arrival()` 从已发布 `latest.json` 只读计算，不新增参数、不新增入口、不改 `MATRIX_STATES`、不改 `status`。

| 键 | 语义 |
|---|---|
| `declaration_basis` / `declared_unit_prefixes` | `owner_m00_u01_u30_scope` 与 `u01`–`u30` 共 30 个**声明性前缀**；`registry_based=False`、`authoritative_unit_roster=False`，不是 registry 名单、不是注册/调度状态 |
| `ticket_definition` | 已发布 `latest.json` 且日期匹配，并且至少一行带 symbol 的正式推荐箱（`STRONG_BOXES`：recommend/candidate/confirmed/active）；观察箱不计正式推荐票 |
| `published_output_units` / `published_ticket_units` | 已发布输出单元与已发布推荐票单元分列，二者不等价 |
| `received_declared_prefixes` / `missing_declared_prefixes` | 到达前缀与 UNKNOWN 观察差集；`missing` **不是失败、不是待办、不是催办**，不推断上游单元状态 |
| `state` | `not_evaluated` / `no_declared_tickets_received` / `partial_tickets_received` / `all_declared_tickets_received`；bounded 早退保留 `not_evaluated` |
| `review_eligible` | 仅在 `all_declared_tickets_received` 为 `True`；**描述性到达标记**，`review_eligible_is_gate=False`、`review_eligible_is_score_trigger=False`、`matrix_emission_independent=True` |
| `no_wait` / `no_chase` / `no_padding` / `no_blocking` | 恒 `True`：票未到齐不等待、不催办、不凑数、不阻塞，矩阵仍按 fail-open 输出 |
| `upstream_vote_mechanism_participation` / `output_reflow_to_upstream` | 恒 `False`：不控制、不参与其他独立单元的自我选票机制，输出不回流为上游输入 |
| `ticket_box_scope` | 正式票只统计 `STRONG_BOXES`；`watch`/`pending`/`early_watch` 仍进入并列观察证据，但独立计数为 `observation_symbol_rows`，不进入 `published_ticket_units` 或 `received_declared_prefixes` |
| `per_unit_observations`（M-15） | 覆盖全部已发布输出；同时输出 `formal_recommendation_symbol_rows` 与 `observation_symbol_rows`，并将 `arrival_observation` 分为正式推荐已观察、仅观察票、无带 symbol 票箱行三态；不推断上游状态 |
| `strong_box_ticket_units` / `strong_box_contrast_received_prefixes`（段 118，M-15） | 仅 `STRONG_BOXES` 带 symbol 行的**口径敏感性对照**；`strong_box_contrast_is_arrival_count=False`，不参与 `received_declared_prefixes`、不改 `review_eligible`、不触发评分 |

**负向守卫（M-03 四步的测试侧落地）**：静态 NAME-token 守卫禁止 `sleep` / `wait_for` / `poll` / `retry` / `backoff` / `dispatch_workflow` / `run_group` / `registry` / `adjudicate` / `cast_vote` 等可执行 token；功能守卫覆盖票未到齐仍出矩阵、缺失差集只作 UNKNOWN、空票箱不凑数、调用前后上游 `latest.json` 字节不变、bounded 状态保留描述性到达、**30 票全到齐也不启用评分/排名/投票/注册**（`composite_score` 等仍 `False`、`items` 仍无分数字段）。到达层**不等于**架构审查通过，也不等于 M-00 授权的综合评分实现。

### 三之二、任意单元融合视图通用消费层（段 123，M-18，署名：混元英钊）

Owner 09:34 +08 澄清「我只是一个比喻，他可以扩展到任何一个小单元！只要U31需要，不改变原小单元红线总框架红线。同步优化升级式升级」：段 121 的「资金小单元」只是**举例**，按单元自身设定做只读全盘融合 → U31 可选只读消费 → 非门禁的模式在当前原型中泛化到 U01–U30；最终目标动态发现全部合格独立业务单元，未来U32+自动纳入。统一纪律与信封见 `docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md`；三条红线（M-00 / M-13 / 各原小单元自身红线与总框架红线）不变。

顶层 `fusion_views` 只读层：`state`（`not_provided` / `no_observed_views` / `parallel_evidence_attached`）、`view_kind=cross_unit_fusion_view`、`scope=u01_u30_any_unit_on_u31_need`、`declaration_basis=owner_2027_01_01_generalization_any_unit_m18`、`unit_prefix_roster`＝30 个声明性前缀（不是注册名单）、`views`（逐视图 `unit_prefix` / `path` / `state` / `rule_id` / `items` / `matched_symbols`）、`matched_item_rows`，恒 `fusion_views_are_gate=False` / `fusion_views_do_not_change_attitude=True` / `fusion_views_do_not_change_upstream=True` / `fusion_views_do_not_change_ticket_arrival=True` / `fusion_views_are_not_u31_prerequisite=True` / `no_wait` / `no_chase` / `no_padding` / `no_blocking`=`True`。

信封校验 `_view_redline_ok()` 恒要求 `governance` 的 `composite_score` / `weighted_sum` / `ranking` / `vote` / `writes_upstream` / `writes_runtime` / `pit_eligible_claim` / `registry_entry_created` / `scheduled` / `deployed`=`False`，`non_gate` / `fail_open` / `not_a_u31_prerequisite`=`True`，`adjudication=none`、`ordering=symbol_lexicographic_stable_not_ranking`，且至少一个 `modifies_*_selection` 键为 `False`（兼容 U13 的 `modifies_u13_selection` 与 U11 的 `modifies_upstream_selection`）。不满足一律 bounded `redline_violation_rejected`，不抛异常、不凑数、不改矩阵状态。

**负向守卫 38 → 46 项**：通用范围与恒值、缺省关闭逐字节一致、信封 bounded 状态、非法规格 bounded、并列证据不改既有字段、描述性白名单无评分键、多单元并列不混算、**30 票全到齐且挂载通用视图仍无评分/排名/投票/注册**。`--fusion-view` 与段 121 的 `--fund-fusion` 两条通道互不干扰，可同时使用。

## 四、实测（`runtime-data` `7b2ee568` 只读导出，2026-12-31）

`--review-lag-hours 4`：24 个单元公开输出 → **127 个并列证据行**、46 个多单元标的、36 个来源独立、15 个来源未知、2 个 `fund_backed`、12 个消息线索、25 个题材命中、25 个板块命中、14 个 K 线形态可用、45 个待二次审核重合观察行（其中 2 行带资金支撑）；`support` 131 条 / `observe` 104 条 / `doubted` 0 条。U26 120 条案例 → 11 个历史共识组（仅交叉对照）。

两个「来源独立 + 资金支撑 + K 线形态」结构标签行：`sz002268` 电科网安（8 单元）、`sz002439` 启明星辰（6 单元）——是**结构描述**，不是推荐或排名。

**段 116 到达层实测（同快照）**：24 个单元已发布输出，其中仅 **11 个**带 symbol 票箱行 → `state=partial_tickets_received`、`received_declared_prefix_count=11/30`、`review_eligible=False`、缺失 19 个前缀（`u05/u08/u10/u11/u12/u14/u15/u16/u17/u18/u20/u21/u22/u23/u24/u25/u26/u27/u30`）；矩阵与 `items` 与段 113 基线**逐字节一致**（127 行、45 候选），证明到达层纯描述、非门禁、不改输出。11/30 只说明该只读快照中这些前缀无票箱行，属 UNKNOWN 观察差集，**不推断上游单元是否出票、是否故障、是否被阻塞**；按 M-00 此快照下二次审核/综合评分的到达条件未满足，原型仍只输出并列证据矩阵。

**历史段 118 实测口径已被 2027-01-01 新规则取代**：旧版把观察票也计入到达，现已纠正为仅 `STRONG_BOXES` 计正式推荐票；观察票保留在 `items` 并独立计量。历史快照的旧计数不作为当前正式推荐到达数。`items` 与 `summary` 与段 116 基线仍逐字节一致。

**段 123 通用消费实测（同快照）**：U11 题材热度融合视图 `U11_THEME_HEAT_FUSION_VIEW_001`（15 个 U11 已发布 hot 题材、221 个板块事实名称、127 个 symbol 行）经 `--fusion-view u11=<视图>` 挂载后，`fusion_views.state=parallel_evidence_attached`、`matched_item_rows=25`（与 `theme_heat.matched` 的 25 行一致，因为口径同为单元显式 `main_lines` 精确同名，不冒充成分映射）、127 行均获得 `fusion_evidence.u11` 并列条目；`summary` 与 `ticket_arrival` 逐字节不变，`items` 除新增 `fusion_evidence` 外其余字段变化 **0 行**，`fund_support.attitude` 主判定与 `theme_heat` / `sector_move` 主判定均不变。**这是泛化通道与题材级证据完备性提升，不是 U11 选票变化、不是 U31 评分启用、不是 M-00 到达条件已满足**。

## 五、四方接线待办（段 120 已做只读显式对账，仍不执行）

`AGENTS.md` 规则段、`ci/xiaoyi_full_mode_preflight.py` 的 `REQUIRED_FILES` 与两个 `REQUIRED_MARKERS` 元组、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 接手段、`.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤——这四类共享文件当前被 Draft PR #518（及 #519）认领，#519 Review 第二条要求「在同一精确集成 HEAD 上显式对账，而非各自独立绿勾」。本轮基于最新 main `83003004` 且**不触碰**这四类文件，避免制造新的冲突；待 Owner 决定 #514/#518/#519 与本 PR 的合并顺序后，按以下清单逐项核销：

1. `REQUIRED_FILES` 追加 `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md`、`ci/u31_resonance_evidence_matrix.py`、`tests/test_u31_resonance_evidence_matrix.py`、`docs/unit_blueprints/U31-cross-unit-resonance.md`、`docs/audit/2027-01-01-u31-resonance-evidence-matrix-check-and-plan.md`、自我学习档案；
2. 两个 `REQUIRED_MARKERS` 元组与 AGENTS 规则 ID 追加 `U31_RESONANCE_EVIDENCE_MATRIX_001`，四方一致；
3. workflow 精确 paths 追加上述文件并加 `Run U31 resonance evidence matrix guards` 步骤；
4. 复跑 `python ci/xiaoyi_full_mode_preflight.py --root .` 与 `python ci/governance_manifest.py --check`。

新增守卫测试位于 `tests/` 下，会被现有 U28 `unit-tests` 全量发现，故本轮即使不改 workflow 也能获得精确 HEAD CI 覆盖。

**段 120 只读显式对账补记（署名：混元英钊）**：以各分支精确 HEAD 的 `git show` 对四个共享文件计数，`UNIFIED_RESONANCE_SCREEN_001` 在 #519 `6d9c2259` 已登记（AGENTS 1 / preflight 3 / 启动自检 2 / workflow 1），main `76a79c79` 与 #532 `23c9359d` 四个文件均无 U31 登记，#518 在 AGENTS.md 登记 `U14_INDEX_PROVIDER_RIGHTS_GATE_001` 等规则段。按 #519 Review 第二条「同一精确集成 HEAD 上显式对账，而非各自独立绿勾」与 AGENTS §746 共享文件单写者纪律，**本轮不追加 U31 规则 ID、不触碰四类文件**，待 Owner 决定合并顺序后在集成 HEAD 按 §五清单核销；完整对账表与判定见 `docs/audit/2027-01-01-u31-four-way-wiring-reconciliation-and-ci-green.md`。

## 六、状态分层与重启条件

契约已写 / 原型代码存在 / 本地守卫测试 / 精确 HEAD CI / 已合并 / 规则四方接线 / 架构审查 / 独立单元实现 / registry 注册 / 调度组与 cron / 部署 / 自然运行回执 / 真实行情验收 / 生产验收互不冒充。

**重启条件**：① 来源独立性、重复引用、观点分歧、证据缺失、输出稳定性在历史快照与隔离测试中复核通过；② Owner 显式指令已收到（2027-01-01 07:47 +08，M-00 限定授权事后综合评分），仍须完成文档化架构修订与准入核销（演进稿 §7 / M-03 四步）；段 116 落地到达层只读证据与负向守卫、段 118 落地逐单元可核验观察与口径敏感性对照，**均不等于准入核销或综合评分实现**；③ Owner 批准 U31 从只读原型进入独立单元实现并指定审核时点/调度组；④ 权威个股成分映射、消息发布时间、真实 PIT K 线具备后才可增强对应维度；⑤ 59-B 呼应升格仍须 `checkpoint_ready` 且 59-C 上界 >0；⑥ U31 自然运行中是否默认启用 `--fund-fusion` 属独立 Owner 决策，本轮只提供可选只读消费；⑦ 段 123 起任意新单元实例须按通用契约 §二「同步优化升级式升级」纪律逐项同步与验收，是否默认启用 `--fusion-view` 亦属独立 Owner 决策，本轮只提供可选只读消费。 ⑧ 段 125 云仓 `API_MCP_CONNECTOR_SYNC_20270101.md` 登记的 10 个已连接 MCP/API 连接器**只作能力资料与可核查来源**，不改变本契约任何接口、信封恒值或重启条件；是否用某一连接器做只读核查、是否把核查结果作为已发布事实进入事实池并确立 PIT/时间戳口径、是否据通用契约扩展到新单元实例，均须 Owner 单独决策，连接状态本身不构成授权。⑨ 段 127 云仓 `API_MCP_DATA_INTERFACE_REGISTRY_001` （`data_interfaces/api_mcp_connectors.json`）同为**只读资料接口登记**，不改变本契约任何接口、信封恒值或重启条件，不构成接口接线、只读核查授权或事实入池；其 `u31_gap_mapping` 仅为能力标签，接口守卫当前未纳入云仓既有 workflow、未调度。 ⑩ 段 130（M-21 + M-22）的 `U13_FUSION_VIEW_ENVELOPE_ADAPTER_001` 为**只读信封适配**，`CONNECTOR_READONLY_PROBE_001` 为**首次真实只读核查回执**，`PIT_INGESTION_GATE.md` 为**事实池准入口径**；三者均不改变本契约任何接口、信封恒值或重启条件，不构成事实入池、权威 PIT 数据具备、架构审查通过或 M-00 到达条件已满足；核查结果经判定 `not_ingested_pit_not_eligible`，`pit_eligible_claim` 恒 `False`；云仓守卫纳入 workflow 文件不等于云端已运行或 U31 已被注册/调度/部署。
 ⑪ 段 132（M-23）的 `U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_001` 与云仓 `U31_REGISTRATION_READINESS_001` 为**只读独立选票核验与注册准入证据链**：独立选票属性 12/12 可核验通过、14 个注册准入 gate 证据分类闭合；`registration_verdict=not_adjudicated`、`adjudication=none`、`registry_entry_created` / `scheduled` / `deployed` 恒 `False`。两者均不改变本契约任何接口、信封恒值或重启条件，不构成 U31 注册、综合评分启用、架构审查通过、M-03 准入核销、调度或部署；验证通过不等于已实现四周期评分或生产验收，§48.6「不得把文档决议写成代码或生产完成」继续有效。
## 七、验收命令

```
python3 tests/test_u31_resonance_evidence_matrix.py -v   # 46 项（段 123 由 38 → 46）
python3 tests/test_u31_independent_ballot_registration_verification.py -v   # 16 项（段 132）
python3 ci/u31_independent_ballot_registration_verification.py --matrix <U31 入口 JSON> \
  --registry <云仓注册准备件 JSON> --format markdown
python3 tests/test_u13_fund_attitude_fusion_view.py -v   # 16 项（段 121）
python3 tests/test_u11_theme_heat_fusion_view.py -v   # 16 项（段 123）
python3 tests/test_u13_fund_fusion_view_envelope_adapter.py -v   # 12 项（段 130）
python3 ci/u31_resonance_evidence_matrix.py --outputs-dir <只读输出池> --facts-dir <只读事实池> \
  --data-date <已核实日期> --cases <U26 cases.jsonl> --review-lag-hours 4 --format markdown
python3 ci/u11_theme_heat_fusion_view.py --outputs-dir <只读输出池> --facts-dir <只读事实池> \
  --data-date <已核实日期> --format markdown
python3 ci/u31_resonance_evidence_matrix.py --outputs-dir <只读输出池> --data-date <已核实日期> \
  --fusion-view u11=<U11 融合视图 JSON> --format json
python3 -m unittest discover -s tests
python3 ci/xiaoyi_full_mode_preflight.py --root .
python3 ci/governance_manifest.py --check
```

main 基线全量测试存在 3 项已登记的历史墙钟依赖 fixture 失败（`test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`，见 PR #525 README §10 与 #526/#527 的 fixture 修复候选），与本契约无关，不得冒充「全量通过」。Draft PR #532 精确 HEAD 回执：freshness SUCCESS，`unit-tests` / `notification-safety` 均只因同样 3 项 FAILURE（2990 tests / 3 failures）。#526/#527 的 3 行纯测试夹具修复（`expire_at="2999-12-31"`、`today="2026-12-31"` 显式传入）已在其 HEAD 验证，但两个 `tests/` 文件属其已认领共享文件，本轮不覆盖；是否复用使 CI 全绿由 Owner 决策。

**段 116 本地验收补记（未冒充精确 HEAD CI）**：27 项守卫 OK；全量 `2999 tests / 3 failures`（较 #532 精确 HEAD 的 2990 多 9 项新增守卫，3 项仍为同一批已登记墙钟 fixture）；`python3 ci/xiaoyi_full_mode_preflight.py --root .` = `pass`、`missing_files=[]`、`missing_rule_markers=[]`；`python3 ci/governance_manifest.py --check` = 29 units / 0 errors / 2 warnings（`SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW` 两项，与 main 基线一致）。段 116 精确 HEAD `1a95247a` 的 CI 回执见 PROGRESS 第一百一十七段（freshness SUCCESS；unit-tests / notification-safety 均因同样 3 项 2999 tests / 3 failures 基线 fixture 失败）。

**段 118 本地验收补记（未冒充精确 HEAD CI）**：33 项守卫 OK；全量 `3005 tests / 3 failures`（较段 116 的 2999 多 6 项新增守卫，3 项仍为同一批已登记墙钟 fixture）；preflight `pass`、`missing_files=[]`、`missing_rule_markers=[]`；manifest 29 units / 0 errors / 2 warnings。段 118 精确 HEAD `8a4ad39e` 的 CI 回执见 PROGRESS 第一百一十九段（freshness SUCCESS；unit-tests / notification-safety 均因同样 3 项 3005 tests / 3 failures 基线 fixture 失败）；本地验收不冒充 CI。

**段 120 夹具确定性与全绿验收补记**：Owner 08:51 +08 授权「只要框架进度需要，经过验收的，不触碰红线的，你可以全权决定」，据此复用 #518/#526/#527 三方**字节完全一致**的 3 行测试夹具确定性修复（`expire_at="2999-12-31"`、两处 `today="2026-12-31"` 显式传入），本地 `python3 -m unittest discover -s tests` = **3005 tests OK / 0 failures**（此前 3005 / 3 failures），33 项 U31 守卫 OK、preflight `pass`、manifest 29/0/2。修复不改任何生产代码、不改 U31 语义与 `items`，U31 原型首次具备精确 HEAD CI 全绿条件；CI 回执另段补记，本地验收不冒充 CI。


**段 121 本地验收补记（未冒充精确 HEAD CI）**：U13 只读全盘融合视图 `ci/u13_fund_attitude_fusion_view.py`（契约 `docs/U13_FUND_ATTITUDE_FUSION_VIEW_CONTRACT.md`、16 项守卫）按 U13 既有设定复用 `core.fund_attitude` 单一语义源，把 U13 已发布 10 行 `active` 与 `fund_flow_daily/2026-12-31` 的 10202 条已发布事实融合为 **87 行并列资金证据**（`fund_backed` 22 / `fund_withdrawing` 11 / `fund_divergent` 11 / `insufficient_data` 43、87 行 `sector_flow_unknown`）；U31 新增可选 `--fund-fusion` 后 **55/127 行**获得并列融合证据，`attitude` 主判定变化 0 行、`items` 其它字段逐字节一致。38 项 U31 守卫 + 16 项 U13 守卫 OK；全量 **3026 tests OK / 0 failures**；preflight `pass`、manifest 29/0/2。**不成为 U31 前置门槛、不改 U13 选票机制、不启用评分**。


**段 123 本地验收补记（未冒充精确 HEAD CI）**：通用契约 `docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md`；U11 只读全盘融合视图 `ci/u11_theme_heat_fusion_view.py`（实例契约 `docs/U11_THEME_HEAT_FUSION_VIEW_CONTRACT.md`、16 项守卫）按 `units/u11_theme_sentiment.py` 既有设定复用 U11 已发布 `hot` 榜与 `boards_concept` / `boards_industry` 已发布事实，产出 15 个题材级并列证据、221 个板块事实名称、127 个 symbol 行（25 行有题材精确同名匹配）；U31 新增 `--fusion-view` 通用可选通道与 8 项消费守卫。46 项 U31 守卫 + 16 项 U13 守卫 + 16 项 U11 守卫 OK；全量 **3050 tests OK / 0 failures**；preflight `pass`、`missing_files=[]`、`missing_rule_markers=[]`；manifest 29/0/2。**三条红线不变、不成为 U31 前置门槛、不改任何单元选票机制、不启用评分**。

**段 130 通用信封适配与全权授权核销补记（不新增接口、不改恒值，署名：混元英钊）**：通用契约 §五 声明与段 121 实例信封不一致，本段叠加只读适配 `ci/u13_fund_fusion_view_envelope_adapter.py`（12 项守卫）使 U13 前序实例可按 `--fusion-view u13=...` 消费；双通用通道实测 u11+u13 两条 `observed`、`matched_item_rows=65`、`items` 其它字段变化 0 行，三通道并用差异精确定位 `fund_support.fusion` 127 行（段 121 专用通道自有效果）、`fusion_views` 与双通道一致。首次真实只读核查 `neodata.trade_calendar` 成功（查询时间戳非 PIT 时间戳），`PIT_INGESTION_GATE.md` 确立准入六条并判定本次结果**不入池**；云仓守卫纳入 `data-interface-guards-ci.yml`（本地 16/16、云端未运行）。46 项 U31 守卫 + 16 项 U13 + 16 项 U11 + 12 项适配守卫 OK；全量 **3062 tests OK / 0 failures**；preflight `pass`、manifest 29/0/2；唯一入口缺省输出与段 123/125/127 基线逐字节一致。**三条红线不变、不成为 U31 前置门槛、不改任何单元选票、不启用评分、不接线四方共享文件**；本地验收不冒充精确 HEAD CI。

**段 127 数据接口层补记（不新增接口）**：Owner 10:17 +08 追问开关并要求继续同步到云仓数据接口。核验 10/10 开关开启与账号已连接，段 125 资料清单层已同步，本段补齐云仓**机器可读数据接口层**（`API_MCP_DATA_INTERFACE_REGISTRY_001`、10 条 `interfaces`、8 项守卫、`governance` 恒值与本契约同构、无凭据键）。契约 §六新增⑨明确「接口登记不构成接线或核查授权」。本段**不新增参数、不新增字段、不改 `GOVERNANCE` 恒值、不改守卫数（46 项）、不改四方接线待办**，唯一入口输出与段 123/125 基线逐字节一致。

**段 125 资料同步补记（不新增接口）**：Owner 10:07 +08 要求把刚连接的 API/MCP 连接器同步到云仓。云仓权威件 `ai-cloud-workstation/API_MCP_CONNECTOR_SYNC_20270101.md` 与摘要登记 10 个 `connected` 连接器身份、能力域与仅能力映射；本契约 §六重启条件新增⑧明确「连接状态不构成授权、任何接线/生产调用/新实例扩展须 Owner 决策」。本段**不新增参数、不新增字段、不改 `GOVERNANCE` 恒值、不改守卫数（46 项）、不改四方接线待办**，唯一入口输出与段 123 基线逐字节一致。

**段 120–121 精确 HEAD CI 回执**：#532 `a24006b1` 三项 check-runs **全部 SUCCESS**（freshness / unit-tests / notification-safety），本 PR 首次全绿；#525 `7a037e91` freshness SUCCESS；云仓 `b65fee28`。详情见 PROGRESS 第一百二十二段。全绿不等于已合并、已注册、已调度、已部署或架构审查通过。

**段 123 精确 HEAD CI 全绿回执**：#532 `18ffb350` 三项 check-runs **全部 SUCCESS**（`53071455372` / `53071455462` / `53071455362`），`mergeStateStatus=CLEAN`、Draft/Open；#525 `9d065201` freshness SUCCESS（M-18 索引与 O29–O36）；云仓 `90c97c23`；决策卡评论 `8270488792`。详见 PROGRESS 第一百二十四段。全绿不等于已合并、已注册、已调度、已部署或架构审查通过，本地验收不冒充 CI。

## 七、Owner 最新架构决议：最终综合评分与特别推荐（2027-01-01）

完整设计记录：docs/audit/2027-01-01-u31-final-special-recommendation-architecture-resolution.md。

### 7.1 动态全单元范围
- 输入为全部已注册、具有独立业务职责且发布合格公开输出的单元；未来 U32+ 自动纳入，不得依赖硬编码 U01–U30 前缀。
- 排除 U31 自身、纯治理/工具组件、未发布输出；输出缺失只记录 UNKNOWN，不等待、不催办、不阻塞。
- 观察条目（watch/pending/early_watch）不得冒充正式推荐票；输出到达、观察到达、正式推荐票到达分别计量。

### 7.2 U08 隐私
- 不得读取 U08 私有持仓、账户、成本、数量、交易计划或可反推出这些信息的字段。
- 只有经 U08 明确公开且白名单净化的最小公共回执可消费；不能证明净化时排除并标 UNKNOWN。

### 7.3 动态市场观察维度与综合解释目标

- U31 使用版本化、开放数量的 WHAT 市场观察维度注册表；不预设维度数量、固定权重或完整度门槛。
- WHAT 才是市场观察维度；WHEN（时间尺度）、WHERE（证据来源与raw-source lineage）、WHY（独立策略/研究视角）是正交上下文，不计入WHAT维度数量。
- 基础特别推荐仍只由两个不同、合格、独立业务职责单元正式触发决定；维度数量、维度覆盖度、四周期状态或资金维度均不得增加基础入口门槛。
- 强化/最高层级可以使用已验证维度与交互项的增量证据；未达到验证要求的维度只作研究/解释，必须标记experimental/unvalidated。
- UNKNOWN、insufficient、not_applicable分别表达，不当零、不当负向、不缩小分母虚增总分；结构校验通过不等于事实真实性或来源lineage认证。
- 旧宏观政策/产业景气/资金流动/市场技术四周期保留为`legacy_current_candidate_model`兼容解释；固定4×25、100分制和完整度假设均deprecated，不代表最终维度本体或当前正式评分资格。


### 7.4 U31 特别推荐分层
- **特别推荐（基础层）**：同一股票至少被两个不同、合格、独立业务职责单元以正式推荐票触发；在风险核验完成且无重大风险/关键反证时，U31输出基础特别推荐 `special`。风险核验尚未完成/UNKNOWN时，保留共振事实并输出 `special_pending_risk_review`；确认重大风险/关键反证时由U31自身输出 `not_recommended` 或降级。
- **特别推荐·强化**：3个及以上不同合格业务单元正式触发仅是强化候选；还必须有可核验的理由互补、市场接受度、事实质量及资金/价格响应支持，不得按单元数量机械升级。
- **特别推荐·最高层**：须有更充分的资金认可、技术响应、风险验证以及历史回放/样本外验证；已验证动态维度/交互项可作为解释和质量证据，但不能单独取代跨单元触发或自动决定最高层。
- 动态WHAT维度及交互项作为并行解释/强化支线；维度状态、证据质量、来源独立性和资金状态分别披露。旧四周期仅作legacy兼容解释，不固定4×25。资金强负向、重大风险或关键反证只影响U31自身结论，不改写上游票。
- U31可在自身输出内按可解释的综合证据与层级排序；排序只属于U31，不覆盖任何上游单元原始分数。特别推荐不设固定数量配额，达标为零时输出零。
- 每个结果提供正式触发单元、原始理由、互补/重复/冲突理由、共享/独立事实、动态维度/交互项逐项状态与已验证分项分数、已知与未知项、资金态度、市场接受度、风险、反证、失效条件、数据时效和推荐理由。

### 7.4.1 推荐层级判定验收样例（实现时必须覆盖）

| 场景 | 预期结果 | 核心原因 |
|---|---|---|
| 两个不同合格业务单元正式触发；周期归属相同或UNKNOWN；风险核验未完成 | `special_pending_risk_review` | 单元正式触发是入口；风险UNKNOWN只形成待核验状态 |
| 两个不同合格业务单元正式触发；引用同一底层来源；风险核验通过且无重大风险 | 基础特别推荐 `special`，事实来源标记shared | 同源不抹去两个业务发现，但不能虚增独立事实 |
| 一个单元正式推荐 + 另一个单元仅watch/pending/early_watch | 不构成基础特别推荐 | 观察票不计正式触发 |
| 同一单元多个理由、票箱或输出重复出现 | 只计一个正式单元 | 不按理由数/文件数重复计票 |
| 两个不同合格业务单元正式触发；风险核验已完成且无重大风险/关键反证 | 基础特别推荐 `special` | 两单元入口成立，负向风险保护通过 |
| 两个不同合格业务单元正式触发；确认重大风险或关键反证 | U31自身输出 `not_recommended` 或降级 | 风险核验是负向保护，不改写上游票 |
| 三个及以上不同业务单元正式触发，但理由重复/市场接受度未知 | 仍为基础层或待核验，不自动强化 | 数量本身不是强化条件 |
| 三个及以上不同业务单元正式触发，理由互补、市场接受度和事实质量/资金响应均有证据 | 可进入特别推荐·强化候选 | 需额外质量验证，不按数量机械升级 |
| 动态维度均正向，但只有一个合格业务单元正式触发 | 不构成基础特别推荐 | 周期共振不能替代两个业务单元触发 |
| 两个业务单元正式触发，部分动态维度为UNKNOWN | 按风险核验状态输出pending或special；维度UNKNOWN单独披露 | UNKNOWN不补零、不阻止基础入口、不虚增总分 |
| 资金明确强负向、重大风险或关键反证 | U31可降级/否决自身结论 | 资金/风险是U31自身负向保护，不影响上游独立出票 |

以上为规则验收样例，不代表当前代码已具备这些判断能力。实现时应将判定逻辑做成纯函数，使用隔离fixture覆盖正向、负向、UNKNOWN、同源重复、观察票、重大风险和层级边界；在动态维度事实映射未核验前不得以字段名称猜测维度归属。

### 7.5 当前实现与准入状态
- 当前代码仍是无综合分的只读证据矩阵原型；本节是目标架构，不代表评分已实现。
- 代码实施须新增动态发现、票型分层、U08 安全净化、动态维度/交互项验证评分、特别推荐解释和负向守卫。
- 必须验证未来 U32+ 自动纳入、U08 私有字段绝不进入、观察票不冒充推荐票、UNKNOWN 不虚增分数、来源去重、无上游写入/无阻塞/无回流。
- 历史回放和样本外验证通过后，才另行申请注册、调度、部署；不自动更改 cron/Runner/Secret/通知/生产运行。

## 七、统一后的最终目标口径（2027-01-01）

本节是目标架构的当前权威说明；前文治理恒值中标注“当前原型”的值只描述现有矩阵代码，不限制最终目标。

1. **只读边界**：U31 对上游已发布公开输出和事实只读；不修改任何单元的数据、评分、候选、策略、阈值、票箱、调度或运行状态。
2. **动态输入范围**：动态发现全部已注册、具有独立业务职责且发布合格公开输出的单元；未来 U32+ 自动纳入。排除 U31 自身、纯治理/工具组件、未发布/不合格输出。缺失输出记 UNKNOWN，不等待票齐、不催办、不阻塞任何单元。当前原型固定前缀/融合视图的范围限制属于待升级缺口，不得描述成最终架构限制。
3. **矩阵保留**：现有只读真值矩阵是 U31 的事实基础，保留原始票、理由、评分、来源、时间、风险和反对意见；不另建重复矩阵。
4. **U31 独立审核**：在矩阵之上核验来源真实性与独立性、同源重复、事实冲突、政策、产业、资金、消息、市场接受度、价格曲线、技术形态、风险和失效条件。
5. **U31 自身评分与推荐层级**：动态WHAT维度及交互项是U31自己的解释/经验证评分支线；旧四周期仅为legacy兼容层，不固定数量/权重。基础特别推荐入口是同一股票被至少两个不同、合格、独立业务职责单元以正式推荐票触发，不要求两个理由属于不同周期、不要求四周期齐全，也不要求底层事实来源不同。3 个及以上正式单元仅构成强化候选，仍须理由互补、市场接受度、事实质量及资金/价格响应支持；最高层还须更充分的资金认可、技术响应、风险验证和历史回放/样本外验证。周期覆盖度和分项分数独立披露，不能单独替代单元共振入口或自动决定推荐等级。资金明确强负向、重大风险或关键反证可否决/降级；UNKNOWN/insufficient/not_applicable须分别披露，不填零、不缩小分母虚增总分。综合分、排序和特别推荐只属于 U31 自身输出，不覆盖上游评分/选票；验证前标记 `experimental/unvalidated`。
6. **观察票分层**：`watch` / `pending` / `early_watch` 等观察票不得计作正式推荐票或正式推荐支持；跨单元观察重合与充分共振/特别推荐分开。
7. **来源独立性**：以稳定供应商身份和底层 raw-source lineage 判定独立性；只有 `source_ids` / `fact_ref` 字符串去重不足以证明独立。无法证明则 `UNKNOWN`，同源不重复加分。
8. **U08 隐私**：绝不读取 U08 私有持仓、账户、成本、数量、交易计划和私有内部结论；仅允许明确公开、白名单净化的最小公共回执，否则排除或 UNKNOWN。
9. **UNKNOWN 与推荐纪律**：动态维度未知不填零、不缩小分母虚增总分；风险核验UNKNOWN时两单元基础触发保留为`special_pending_risk_review`，不得因维度缺失拒绝基础入口。强化/最高层级证据不足时降级或保持experimental/unvalidated；特别推荐不设数量配额。
10. **输出隔离**：U31 结论不得回流为上游输入，不参与任何上游单元自我选票，不构成中央门禁或审批。
11. **阶段状态**：当前候选代码已具备只读矩阵、动态角色资格、权威manifest诊断、两单元共振纯函数和动态维度schema；最终单一报告入口/理由融合仍在堆叠PR整合。动态维度正式评分、事实认证、lineage认证、历史验证、注册/调度/部署仍未实现或启用。代码、测试、架构审查、注册、调度、部署、自然运行和真实环境验收分别记录，不得混称完成。

**段 132 本地验收补记（未冒充精确 HEAD CI）**：`U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_001`（契约 `docs/U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_CONTRACT.md`、16 项守卫）把 §48.6 权力边界、M-00「接到」与 M-13「独立、互相协同、互不干扰」、治理恒值与入口 AST 取证做成 **12/12 独立选票可核验通过**；注册准入 14 gates 证据链闭合（G03 实测 `10/30` `evidence_absent`）。云仓 `data_interfaces/u31_registration_readiness.json` 与 10 项守卫同步。全量 3078 tests OK / 0 failures、preflight `pass`、manifest 29/0/2、云仓 26/0；**三条红线不变、不成为 U31 前置门槛、不改任何单元选票机制、不启用评分、不注册 U31**。


## 7.6 Owner 最新语义深化：跨单元异构理由融合（2027-01-01）

本节对基础特别推荐入口作进一步明确，优先于本契约早期仅按四周期数量判定基础特别推荐的表述：

1. **基础入口改为单元共振**：同一股票至少被两个不同、合格、独立业务单元正式触发，即进入 U31 基础特别推荐审核；不要求两个单元理由属于不同四周期，也不要求四周期先凑齐。妖股雷达与市场生态等异构组合可以成立。
2. **动态维度解释支线**：WHAT市场观察维度动态登记；WHEN时间尺度、WHERE来源/lineage、WHY策略视角正交分离。旧四周期仅为legacy兼容解释，固定4×25/完整度/资金周期准入deprecated。不能将妖股情绪、历史身份、曲线美、市场生态等理由强行归入不匹配周期。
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
- **动态维度**：只允许validated WHAT维度和已验证交互项申请正式综合评分；旧四周期是legacy兼容层，不固定未来维度数量或权重。UNKNOWN/insufficient/not_applicable分开披露，不补零。
- **升级层级**：2个合格单元正式触发＝基础特别推荐；3个及以上只构成强化候选，必须另有理由互补、市场接受度、事实质量/资金响应支持；最高层还须资金认可、技术响应、风险验证及历史回放/样本外验证。验证前标experimental/unvalidated，不按数量机械升级。
- **U31独有产物**：逐单元原始理由保真、重复理由去重、互补理由组、冲突理由组、共享/独立事实图谱、反证与失效条件、动态维度/交互项状态、风险审查、综合解释与自己的分级/排序。U31不是把票数相加，也不复制任何小单元策略。
- **边界**：仅形成U31自己的下游输出；不写回、不覆盖、不命令、不门禁、不阻塞、不回流上游。动态发现未来U32+合格单元；U08私有数据不读取。
- **实施状态**：纯函数与矩阵正式票计数纠偏已有候选实现；真实schema归一化、注册资格发现、理由融合引擎、lineage builder、决策编排和历史验证仍待完成；U31仍未注册、调度、部署或生产验收。

本节与旧“两个周期是基础特别推荐入口”的表述冲突时，以本节和 docs/blueprint.md §48.7 为准。


### 风险核验的负向保护语义（2027-01-01）

两个不同合格业务单元正式触发同一标的，是基础特别推荐的充分正向入口；**风险核验不是额外正向门槛，也不能要求凑齐四周期**。但最终输出前必须明确风险核验状态：
- risk_review_verified=True 且无重大风险/关键反证：输出基础特别推荐 special。
- 风险核验尚未完成/状态UNKNOWN：保留两个单元共振事实，输出 special_pending_risk_review；不得把UNKNOWN当作无风险，也不得伪装成最终推荐。
- 已确认重大风险或关键反证：U31自身输出 not_recommended/降级，并展示依据；不删除或改写上游推荐。
这只是U31自己的负向保护，不影响上游独立出票。


## 注册清单驱动的矩阵决策适配层（候选实现，2027-01-01）

新增 core/u31_matrix_decision_adapter.py 与 tests/test_u31_matrix_decision_adapter.py（14项测试）。适配层接收现有只读治理清单（由调用方提供）和U31矩阵快照，按注册unit_id、非私有状态、日期合格已加载输出及STRONG_BOXES正式票契约生成逐标的单元触发；watch/pending/early_watch不计正式触发；未注册输出拒绝；U08排除；清单中未来U32+自动识别。它只生成候选层结果，不修改原矩阵/上游、不生成综合分/排名、不注册/调度。

边界必须明确：
- raw-source lineage仍为UNKNOWN；matrix source_refs不能冒充raw-source lineage，独立事实来源不虚增。
- 未提供逐标的风险回执时，两个正式单元触发保留为special_pending_risk_review；风险回执必须有review_id、reviewer_id、匹配data_date和非空evidence_refs才通过结构检查。
- 当前回执仅做schema/date/evidence-reference结构检查，**不等于验证reviewer身份或实际读取核验引用证据**；生产级风险事实核验/来源认证仍未完成。
- 适配层尚未接入U31正式CLI/工作流/生产输出；治理清单由调用方传入，不触发registry、调度、运行时写入。


## 13. 公开输出身份与隐私核验补记（候选实现，2027-01-01）

- `ci/u31_resonance_evidence_matrix.py::load_outputs` 现在要求输出根目录、单元目录和 `latest.json` 为真实非符号链接路径；拒绝越界路径、非直接子文件、缺失/非法 JSON `unit_id`，并要求目录名与 JSON 内部 `unit_id` 完全一致。
- 私有单元排除复用 `ci.snapshot.EXCLUDE_UNITS`，并保留 U08 静态保护；无法读取或校验该排除清单时 fail-closed，不加载任何公开输出。符号链接别名不会绕过U08排除。
- 决策适配层要求注册清单对应行的 `private` 必须是字面布尔 `False`；缺失、字符串或其他类型一律按 UNKNOWN 拒绝。未注册ID仍由适配层拒绝；未来U32+通过新鲜权威注册清单动态识别，不写死U01–U30。
- **未完成边界**：适配层仍接收调用方传入的manifest，尚未在唯一矩阵CLI接入 `ci.governance_manifest.build_manifest()`；注册成员是否属于独立业务职责、公开输出契约是否合格，仍须P0-02权威分类与schema验证，不能把“注册且非私有”直接等同“合格业务单元”。风险回执身份认证、实际证据读取、lineage builder和生产接线仍未完成。


## 14. 单元职责资格与正式票准入（P0-02候选实现，2027-01-01）

### 14.1 唯一资格字段
- 每个单元在自己的类元数据中声明 `u31_eligibility_class`；`UnitBase` 默认值为 `unknown`。这是只读职责声明，不改变该单元自己的研究、评分、出票、调度或运行逻辑。
- 资格词汇由 `core/u31_unit_eligibility.py` 统一定义；`ci.governance_manifest.build_manifest()` 动态遍历 `registry.UNITS`，读取每个类的角色并派生 `u31_formal_ticket_eligible`。不另建U01–U30静态ID白名单。
- 只有 `independent_business` 与 `independent_research` 两类可成为正式票来源；仍须实际输出落在 `STRONG_BOXES` 且 `stance=support`、日期合格、身份一致、非私有。角色合格不等于该单元当前一定有正式票。
- `context_only/evidence_only/risk_only/data_only/support_only/observation_only/verification_only/private/unknown`均不得增加正式单元计数；观察/事实/风险/工具输出仍可作为U31自己的上下文或负向证据，前提是公开输出与标的映射合格。
- 缺失/非法角色、私有状态未知、角色与私有清单不一致均fail-closed；未来U32+默认继承 `unknown`，必须在自身类元数据显式声明合格角色，才可被权威manifest动态纳入。

### 14.2 当前U01–U29职责分类（按现有类职责与实际输出箱核验）
| 资格类别 | 单元 | 当前解释 |
|---|---|---|
| `independent_business` | U01、U02、U03、U04、U06、U07、U09 | 有独立个股策略/交易决策结构，且有正式candidate/recommend票箱 |
| `independent_research` | U28 | 独立低位预布局研究，有正式候选/内部优先级票；计为研究触发，不等同买入指令 |
| `context_only` | U05、U11、U15 | 市场生态、主题或宏观环境上下文，不作为个股正式票 |
| `evidence_only` | U10、U13 | 公告/资金证据与观察信息；当前正式票箱不满足独立业务正式触发 |
| `risk_only` | U12、U29 | 风险背景/早期风险证据，不作正向正式票 |
| `data_only` | U14 | 行情/市场数据供给 |
| `support_only` | U16、U22、U23、U24、U25、U26、U27 | 预热、归档、复盘、学习、展示等辅助/治理能力 |
| `observation_only` | U17、U18、U20、U21 | 竞价、盘中、午后、尾盘观察；观察票不计正式触发 |
| `verification_only` | U19 | 复核/验证辅助；不能仅凭复核票替代独立业务发现 |
| `private` | U08 | 私有持仓与交易状态，永不进入U31正式计票 |

### 14.3 两个容易误判的实际边界
- U05当前输出市场级 `ENV:MARKET` 环境观察，不是个股正式票；因此“妖股雷达 + 市场生态”是**有条件的组合类型示例**，只有当U05自身规则未来发布合格的个股正式票时，才可作为两个正式单元之一。当前U05可以提供市场环境上下文，但不能被复制到每只股票上凑第二票。
- U13当前资金流输出主要是观察/证据箱；`publish.active`摘要不能被适配器自行解释为正式推荐票。资金证据仍可参与U31质量解释、强化/风险判断，但若要让U13成为正式票来源，必须由U13自己定义并发布正式个股票箱，再经过其自身测试与治理。
- U09即使消费其他单元的公开候选，仍可按其独立T交易逻辑作业务决策；两个单元同源/输入依赖必须在理由互补与lineage中披露，但不把来源独立性误设为基础两单元门槛。

### 14.4 实现与未完成边界
- 当前候选代码已把角色写入治理manifest（`u31_eligibility_schema_version=1`），适配器核对manifest schema、`consistency.ok`、明确布尔private状态、角色类别和派生资格字段；旧schema/缺失资格字段不计正式票。
- 已新增公开票行结构契约 `U31_PUBLIC_UNIT_TICKET_ROW_001`：校验symbol、正式正向票理由、负向doubted理由及可选字段类型；矩阵逐行标记 `public_output_qualified`，适配器要求根schema与逐行资格同时通过。正式票或负向doubted行缺少非空理由、或字段类型异常时不计入；观察票允许缺少理由，但仍须有合法symbol。
- 该schema只验证结构，不认证事实真实性、来源权威性、raw-source lineage或风险回执身份。矩阵中的 `formal_unit_count` 仅是结构合格强票箱计数，尚未应用单元角色；最终正式单元数由适配器按权威manifest计算。唯一矩阵CLI尚未接入权威manifest builder；当前仍是候选纯函数/适配层，不注册、不调度、不部署、不生产运行。


## 15. 旧四周期兼容层与动态维度决策严格分离

- `core/u31_recommendation_policy.py`仅保留旧四周期兼容证据描述，输出`cycle_tier`并恒定`recommendation_decision=False`；不代表动态维度registry，不输出最终`special`，不构成两票基础入口的替代门槛。
- 基础特别推荐入口唯一由`core/u31_unit_convergence_policy.py`处理：两个不同、合格、公开结构校验通过的独立业务/研究单元正式触发即可进入基础审核；风险核验未完成为`special_pending_risk_review`，确认重大风险/关键反证可由U31自身否决。
- 已validated的动态WHAT维度/交互项可作为强化/最高层质量依据；旧四周期只作legacy兼容描述，不得要求先凑周期才允许两单元基础特别推荐，也不得让维度层级覆盖单元共振决策。
- 风险/市场接受度/技术响应/理由互补等增强输入只接受严格布尔；字符串`"false"`、字符串`"true"`、整数`1`均不等于已核验。UNKNOWN保留UNKNOWN。
- 动态维度schema尚不等于真实分项评分；真实证据接入、历史回放、样本外和增量价值验证未完成前，所有维度/交互项保持research_candidate/experimental，不得冒充validated。


## 16. 权威manifest到矩阵CLI接线契约

- CLI显式参数：`--evaluate-convergence`；未启用时保留原始只读矩阵行为。
- 启用时调用`ci.governance_manifest.build_manifest()`实时构建manifest，不接受静态ID白名单替代；再调用`core.u31_matrix_decision_adapter.evaluate_u31_matrix_candidates()`。
- 结果写入输出JSON的`u31_convergence`字段；Markdown展示逐标的正式触发单元数、单元ID与U31状态。不得覆盖原矩阵事实、上游推荐、评分或状态。
- 必须保留`read_only=True`、`upstream_modified=False`、`score_calculated=False`、`ranking=False`；不调用业务单元run、不调用调度器、不写runtime-data、不注册、不调度、不部署。
- manifest一致性不通过或schema未知时，适配器返回UNKNOWN，不得按部分名单继续凑票。
- 风险审核者身份/证据读取未接入时输出`special_pending_risk_review`；raw-source lineage未建立时输出`unknown_not_inferred`。两项暂时越过，不阻塞矩阵/CLI主链，也不得冒充最终special或来源认证完成。
- 验收：代码/测试HEAD`82e2d51b893d189b37226639936a6c98d16af851`；Core/U27/U28三组CI均3164 tests OK。U31仍未注册、未调度、未生产运行。


## 17. 单入口与理由融合后续阶段

- 最终候选入口以PR #545的`ci/u31_recommendation_entry.py`为准；PR #532的`--evaluate-convergence`仅为过渡候选，不应成为第二个长期入口。
- PR #546恢复严格bool输入、privacy UNKNOWN拒绝、重复行与理由/lineage冲突披露。
- PR #547的理由融合只进行Unicode NFKC、空白折叠、casefold后的精确文本分组；保留原文、标记同单元/跨单元重复。标点保留，不推断语义相似、互补或非精确冲突。
- 在上游公开输出契约未提供可信reason_type/reason_id/evidence links前，语义互补、语义冲突和理由事实关联保持UNKNOWN；不得用LLM猜测结果替代可验证字段。
- 风险审核者身份/证据解析、raw-source lineage、历史回放/样本外为独立增强项，不作为当前矩阵/CLI/理由去重主链的阻塞条件。


## PR #547最终验收回读（2027-01-01）

- PR #547代码/测试HEAD`710503548af7a86f5da32974a75412d7ae353e0b`：U28 Run`53103061710` / Job`164440125032` SUCCESS，3198 tests OK；治理manifest 29 units、0 errors、2 warnings。
- 最终修正：未匹配反对理由仅为`unmatched_reason_not_classified`，语义冲突保持`unknown_not_inferred`；仅精确规范化文本匹配才报告精确文本对立。
- PR #547后续HEAD`af93b9464f79e242c446a7b850781d2156d79900`仅追加PROGRESS/架构/契约/学习文档，未改变代码/测试。
- Freshness失败原因仍为PR base落后main 3个运行锁快照提交；未改锁、未强推。PR #547仍Draft/Open。


## 18. 动态维度与交互项契约（U31_DYNAMIC_DIMENSION_REGISTRY_V1）

### 18.1 正交模型
- `WHAT`：可版本化的市场观察维度，是唯一进入dimension registry并参与维度计数的轴。
- `WHEN`：时间尺度/事件窗口，如分钟、交易日、周、月季或事件窗；只描述观察窗口。
- `WHERE`：证据来源类别、供应商、原始来源与fact lineage；只描述证据来源，不因转述来源数量增加独立事实数。
- `WHY`：策略/研究视角与独立职责；保留各单元自己的理由语义，不强制统一方法。
- 不预设维度数量；禁止把四周期机械替换为固定6/8维度。

### 18.2 Dimension registry
每个WHAT维度必须包含：
`dimension_id`、`version`、`status`（`research_candidate/experimental/validated/deprecated`）、`definition`、`boundary`、`regime_applicability`、`time_horizon`、`evidence_contract`、`source_lineage_policy`、`missing_state`、`interaction_ids`、`validation_receipt`、`activation_reason`、`deactivation_reason`。

- `missing_state`只能使用`unknown/insufficient/not_applicable`；禁止将缺失转成0。
- `research_candidate/experimental`只允许研究和解释；只有`validated`可申请进入正式综合评分。
- `validated`必须附验证回执：历史回放、时间外/样本外、分市场状态、基准对照、漂移/稳定性、失败样本分析均通过；提供样本数、基准版本、验证时间和证据引用，并证明正向增量价值。
- `deprecated`必须记录停用原因；任何定义、适用范围、证据契约或算法改变均创建新版本，不覆盖历史。
- schema验证只证明结构符合，不认证事实真实性、来源权威性、reviewer身份或raw-source lineage。

### 18.3 Interaction registry
每个交互项必须包含：
`interaction_id`、`version`、`status`、两端`dimension_ids`及精确`dimension_versions`、按维度分列的证据引用、`fact_lineage_ids`、`time_alignment`、`relationship`（association/causal_hypothesis/causal_supported及明确claim_boundary）、`incremental_value`（baseline_model/candidate_model/state）、`validation_receipt`、启停原因。

- `research_candidate`允许尚无两端证据/lineage，但必须明确`evidence_state=unknown`且不得评分；进入`experimental`前须具备两端证据和底层fact lineage；`validated`还须通过完整增量价值验证。同一事实不得重复计入交互增量。
- 明确时间对齐、错位或未知；不得把时间共现自动解释为因果。
- 只有样本外/分市场/基准/漂移/失败分析均通过且增量价值为positive，交互项才可validated；否则只作研究解释或deprecated。
- 交互项不得反向修改上游单元输出，也不得仅凭相关性增加综合置信度。

### 18.4 评估与输出纪律
- 维度评估必须引用精确的dimension_id/version、观察状态、missing_state及正交上下文：`when_context`（窗口起止/as_of/unit）、`where_context`（source_categories）和`why_context`（策略/研究视角）；另列证据引用和source_lineage_ids。
- 只有validated维度、无缺失状态、合格证据/lineage且WHEN/WHERE/WHY三轴均已观察时，才标记formal_scoring_eligible；本契约schema不计算分数、不生成排名、不决定推荐。
- 维度registry数量开放；不得以“收集到几个维度”机械决定推荐层级。
- 旧四周期只作为兼容层，状态为`legacy_current_candidate_model`，不保留固定4×25评分目标、不设置资金周期最低准入、不要求周期完整度。
- 两单元基础特别推荐与动态维度质量分轴：前者是业务单元触发入口；后者只增强U31自身解释和经验证的层级，不可互相替代。

### 18.5 当前候选代码边界
- `core/u31_dynamic_dimension_contract.py`提供结构校验纯函数；`tests/test_u31_dynamic_dimension_contract.py`覆盖开放维度数量、版本、缺失状态、候选交互无证据时UNKNOWN、实验交互两端证据、因果边界、验证回执和UNKNOWN不补零。初始样例`docs/examples/u31_dynamic_dimension_registry.seed.json`含8个research_candidate维度与5个research_candidate交互项，仅为研究目录，不是runtime registry，validated计数为0。
- 本模块不抓取事实、不认证供应商/reviewer身份、不构建可信raw-source lineage、不计算评分、不生成最终推荐；这些缺口可暂列DEFERRED，不阻塞单元共振、单入口与回归主链。
- 只有未来完成真实证据接入、验证回放和独立架构审查后，才允许把维度状态从experimental提升为validated。
