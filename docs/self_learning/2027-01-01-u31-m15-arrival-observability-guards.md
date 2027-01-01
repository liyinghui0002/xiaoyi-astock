# 自我学习箱｜U31「继续优化推进」M-00 到达差集逐单元可核验化与口径对照（2027-01-01）

> **署名：混元英钊**。触发：Owner 08:34 +08「继续优化推进」（断点续传）；沿用 07:45 +08 Owner 授权、唯一红线 M-00、M-13「U31 自动遵循 GPT 设置原始要求」、M-14 到达层可核验落地。
> 本档案汇总段 118 的困难 × 解决思路 × 解决办法 × 防复发；只做只读核查、原型可回溯性优化与记录，不改生产行为、不替代 main 权威母版。

## 一、本轮交付

| 对象 | 内容 | 状态 |
|---|---|---|
| 到达观察层代码 | `ci/u31_resonance_evidence_matrix.py`：`TICKET_ARRIVAL_BASE` 新增 `ticket_box_scope` / `per_unit_observations` / 强票箱对照字段，`_ticket_arrival()` 构建逐输出观察，`GOVERNANCE` +2 恒值、`LIMITATIONS` +1 条 | 已完成 |
| 负向守卫 | `tests/test_u31_resonance_evidence_matrix.py` 27 → **33 项**（新增 `TicketArrivalObservationGuards` 6 项） | 33 tests OK |
| 唯一契约 | `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md` §二 / §三之一 / §四 / §六 / §七 | 已同步 |
| 单元蓝图 | `docs/unit_blueprints/U31-cross-unit-resonance.md` 一览表、§5、准入清单 #1、新增 §6.4 | 已同步 |
| 一览表/记录/接口 | PROGRESS 第一百一十八段、`docs/blueprint.md` §48.5 段 118 续节、`docs/deployment.md` 第二十二节、优化报告、云仓摘要 | 已同步 |
| 大蓝图标记 | PR #525 演进补充稿 §9 新增 **M-15** 索引行与 O17–O20；矩阵 §G、README §11、审计稿 §8 同步；head `c53296af` | 已同步 |
| 精确 HEAD CI | #532 `8a4ad39e`：freshness SUCCESS；unit-tests / notification-safety 均因同样 3 项基线 fixture 失败（3005 tests / 3 failures）；#525 `c53296af`：freshness SUCCESS | 见 PROGRESS 第一百一十九段 |
| 合并 / 注册 / 调度 / 部署 / 生产验收 | 均未由本档案宣称完成 | 待 Owner 决策 |

## 二、困难 × 解决思路 × 解决办法 × 防复发

### 困难 1｜`11/30` 是聚合黑箱，无法回溯到具体 `latest.json`
- **现场**：段 116 到达层只有 `published_output_units=24` / `published_ticket_units=11` / `received=11/30` / 19 个缺失前缀，13 个差额无法解释。
- **解决思路**：先做只读逐单元票箱分布核查（不改代码），确认差额的真实构成，再决定是否需要代码级可回溯性优化。
- **解决办法**：`per_unit_observations` 每份已发布输出一条，登记 `observed_pick_box_rows`（box→行数）、`symbol_bearing_pick_box_rows`、`arrival_observation` 二态，覆盖全部 `documents_loaded`。
- **防复发**：守卫断言观察条数＝`documents_loaded`、观察单元集合＝`published_output_units`、正数观察集合＝`published_ticket_units`，三者可逐项对账。

### 困难 2｜13 个「已发布但无带 symbol 票箱行」易被误读成上游未出票或故障
- **现场**：`u10_announcement` / `u11_theme_sentiment` / `u22_close_archive` 等单元输出的是 `symbols` / `hot` / 归档结构，无 `PICK_BOXES` 行。
- **解决思路**：M-00 双负向纪律要求 UNKNOWN 不作状态推断；把「不推断」变成可核验字段而非只写在 note 里。
- **解决办法**：每条观察带 `upstream_ticket_state_inferred=False`，顶层 `observation_is_upstream_ticket_status_claim=False`，`LIMITATIONS` 增口径纪律；观察字段禁 `score/rank/weight/vote/error/blocked/failed/wait/chase/gate` 等键。
- **防复发**：新增 `test_per_unit_observations_never_infer_upstream_state`，逐条断言推断标志与禁词。

### 困难 3｜`PICK_BOXES` 含观察类 box，口径未声明会被理解成「只算推荐票」
- **现场**：`PICK_BOXES` 含 `watch` / `pending` / `early_watch`，`STRONG_BOXES` 只含 4 个强票箱；到达层复用 `PICK_BOXES` 与证据矩阵 `items` 同源，但顶层没有声明。
- **解决思路**：口径收紧属架构修订级决策，不应在本轮擅自改（会与 `items` 分裂）；应显式声明 + 给敏感性对照。
- **解决办法**：`ticket_box_scope` 声明 `same_source_as_evidence_matrix=True` / `includes_observe_boxes=True` / `strong_box_only=False`；`strong_box_ticket_units` 与 `strong_box_contrast_received_prefixes` 仅作对照，`strong_box_contrast_is_arrival_count=False`。
- **防复发**：`test_ticket_box_scope_is_declared_and_same_source_as_matrix` 断言口径常量与 `inputs.pick_boxes` 一致；`test_strong_box_contrast_does_not_change_arrival_count` 断言对照 ⊆ 到达且不改 `review_eligible`。

### 困难 4｜强票箱对照与到达计数的差额来源不明
- **现场**：对照 10/30 vs 到达 11/30，差 1 个前缀。
- **解决思路**：对差额做只读归因，但不把归因写成「故障」或「口径错误」。
- **解决办法**：核查确认差额来自 `u29_early_risk`（`pending` 12 行、`STRONG_BOXES` 命中 0），写入优化报告与契约 §四，明确「只是口径敏感性对照」。
- **防复发**：对照字段带 `_note` 声明不参与到达计数；是否收紧口径列为 Owner 决策项⑧，本轮不擅自修订。

### 困难 5｜`out = dict(TICKET_ARRIVAL_BASE)` 是浅拷贝，新增 list 字段有污染模块级常量风险
- **现场**：段 116 已用「重新赋值」方式处理 list 字段；本轮新增多个 list/dict 字段，若原地 `append` 会跨调用累积。
- **解决思路**：沿用既有约定，所有新增可变字段一律构造局部对象后整体赋值。
- **解决办法**：`observations` / `strong_units` / `strong_prefixes` 均为局部构造，`out[...] = ...` 整体赋值；`ticket_box_scope` 嵌套 dict 只读不改。
- **防复发**：`test_bounded_states_have_empty_observations` 与 `test_all_tickets_arrived_observations_stay_descriptive` 在不同调用形态下断言观察规模与描述性，间接覆盖累积污染。

### 困难 6｜静态守卫基于 tokenize 剥离 STRING/COMMENT，新增中文说明与字段名易误触发
- **现场**：`test_m00_no_wait_chase_poll_or_upstream_control_tokens` 检查 `NAMES`（NAME token）不含 `poll/retry/registry/adjudicate/cast_vote` 等；`test_no_composite_score_or_ranking_tokens` 检查 `_code_only()` 剥离字符串后的可执行代码。
- **解决思路**：新增内容全部为字符串字面量与不含禁用 NAME 的标识符。
- **解决办法**：新增标识符用 `upstream_ticket_state_inferred`、`strong_box_contrast_*`、`observed_pick_box_rows` 等；中文说明放字符串常量。
- **防复发**：改完立即跑 33 项守卫，静态守卫自动覆盖新增源码；本轮 33 tests OK。

### 困难 7｜main 再次并发前移，开工快照与当前主线分叉
- **现场**：开工回读 main 已是 `31090ae3`（`reports: 自动运行产出`，仅 `.worker.lock`），本地 #532 head `8e5364a2` behind 1。
- **解决思路**：延续段 116/117 的既有做法，按 `ci/repository_freshness.py` 祖先判定同步，不 rebase、不 force push、不改 PR base。
- **解决办法**：推送前以 `ort` merge 同步 `origin/main`，behind 回 0；开工基线数值作为历史事实登记，不改写。
- **防复发**：把「开工快照」与「当前主线」分两栏写进 PROGRESS 段，避免把历史数值误当成实时回执。

## 三、状态分层

只读核查 / M-15 标记 / 到达观察层代码 / 33 项守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充。

**双负向**：`strong_box_contrast` 不等于到达计数修订或推荐强度判定；`per_unit_observations`、`11/30`、13 条无票箱行与 19 个缺失前缀不等于审核已发生、评分已启用或 M-03 已核销，也不等于上游单元未出票或系统故障。
