# U31「继续优化推进」｜M-00 到达差集逐单元可核验化与票箱口径敏感性对照报告

- **段号**：第一百一十八段（`U31_M00_ARRIVAL_OBSERVABILITY_001`）
- **触发**：Owner 2027-01-01 08:34 +08「继续优化推进」（断点续传）；沿用 07:45 +08 Owner 授权、唯一红线 M-00、M-13「U31 自动遵循 GPT 设置原始要求」、M-14 到达层可核验落地
- **署名**：**混元英钊**
- **性质**：只读核查 + 原型阶段**可回溯性优化** + 口径显式化 + 负向守卫 + 一览表/记录/接口同步；**不是**架构审查、不是 M-03 准入核销、不是综合评分实现、不是注册/调度/部署

## 一、断点续传四步对账（只读）

| 步 | 回读 | 结论 |
|---|---|---|
| ① PROGRESS 顶部段 | 第一百一十七段（段 116 精确 HEAD CI 回执与并发主线同步收口） | 最新段为本轮起点；待决策 7 项与四方接线待办不变 |
| ② 蓝图书节结构 | `docs/blueprint.md` §48.5 段 115/116 续节；PR #525 `docs/blueprint-evolution/` 四份候选稿（head `c6366839`，4 files，Draft/Open） | 大蓝图仍未合并、main 权威母版未改；M-14 已登记 |
| ③ 关键词命中文件 | 唯一契约、单元蓝图、deployment 第二十二节、唯一入口、守卫、自我学习箱 | 守卫 27 项；`ticket_arrival` 只有聚合字段，无逐输出可回溯表达；`PICK_BOXES` 口径未在到达层声明 |
| ④ 已核实入口复跑 | `python3 ci/u31_resonance_evidence_matrix.py --outputs-dir <只读输出池> --facts-dir <只读事实池> --data-date 2026-12-31 --cases <U26 cases.jsonl> --review-lag-hours 4 --format json` | 24 单元 → 127 行 / 46 多单元 / 45 待审核重合观察行、`11/30`、`partial_tickets_received`，与段 113/116 基线一致 |

实时只读回读：main 已并发前移至 `31090ae3`（`reports: 自动运行产出 2027-01-01T00:34Z`，仅 `reports/notifications/outbox/.worker.lock`），本地 #532 head `8e5364a2` behind 1；#532 `8e5364a2`（12 files）、#525 `c6366839`（4 files）、#518 `edcb71e5`、#519 `6d9c2259`、#526 `834dcf4d`、#527 `c2df9a02` 均 Draft/Open；开放 PR 38（37 Draft）；`runtime-data` 快照仍 `7b2ee568`。

## 二、发现的优化缺口（M-15）

段 116 把 M-00 从文档标记变成可核验的运行时证据，但存在两个残留缺口：

1. **聚合计数不可回溯**：`received_declared_prefix_count=11/30` 与 19 个 `missing_declared_prefixes` 只能说明「该快照中这些前缀无带 symbol 票箱行」，无法回溯到具体 `*/latest.json`，也无法区分「已发布输出但票箱为空 / 票箱字段不在声明枚举 / `data_date` 不匹配被跳过」。`published_output_units=24` 与 `published_ticket_units=11` 的 13 个差额是黑箱，容易被误读成「上游 13 个单元未出票或故障」——这正是 M-00 双负向纪律要防止的误读。
2. **票箱口径未显式声明**：到达层用 `PICK_BOXES`（含 `watch` / `pending` / `early_watch` 观察类），而 `STRONG_BOXES` 只含 `recommend` / `candidate` / `confirmed` / `active`。口径未声明时，「已发布推荐票」可能被理解成只算强票箱；也没有敏感性对照说明两种口径的差额来源。

**优化目标**：把 `11/30` 从聚合计数升级为**逐已发布输出可回溯的描述性观察**，并显式声明口径与对照，同时严格保持 `items`/`summary`/`status`/到达计数不变。

## 三、落地设计（唯一入口内，不新增接口）

| 新增键 / 常量 | 语义 | 红线约束 |
|---|---|---|
| `ticket_box_scope` | `scope=published_latest_json_pick_box_rows_with_symbol`、`box_naming_source=PICK_BOXES`、`same_source_as_evidence_matrix=True`、`includes_observe_boxes=True`、`strong_box_only=False` + note | 与证据矩阵 `items` 同源，口径不因本层改变，不写 registry/调度 |
| `per_unit_observations` | 每份已发布输出一条：`unit_id`、`declared_prefix`、`prefix_is_declared`、`observed_pick_box_rows`（box→行数）、`symbol_bearing_pick_box_rows`、`arrival_observation` 二态、`upstream_ticket_state_inferred=False` | 覆盖全部 `documents_loaded`；不推断上游出票/故障/被阻塞；不含评分/排名/门禁字段 |
| `observation_is_upstream_ticket_status_claim` | 恒 `False` | M-00 双负向纪律的可核验表达 |
| `strong_box_ticket_units` / `strong_box_contrast_received_prefixes` / `_count` / `_is_arrival_count` / `_note` | 仅 `STRONG_BOXES` 带 symbol 行的**描述性口径敏感性对照** | 不参与 `received_declared_prefixes`、不改 `review_eligible`、不触发评分、不是排名或推荐强度判定 |
| `GOVERNANCE` 增 2 恒值 | `per_unit_arrival_observations_are_descriptive_only=True`、`strong_box_contrast_is_arrival_count=False` | 守卫可直接断言 |
| `LIMITATIONS` 增 1 条 | 逐单元观察的口径纪律 | 与契约 §二/§三之一一致 |

实现要点：`_ticket_arrival()` 内复用 `_items()` 与 `PICK_BOXES` / `STRONG_BOXES`，`out = dict(TICKET_ARRIVAL_BASE)` 浅拷贝后对新增 list/dict 字段一律**重新赋值**而非原地 append，避免污染模块级常量；不改 `MATRIX_STATES`、`TICKET_ARRIVAL_STATES`、`status`、`items`、入口参数、registry、调度、cron。

## 四、实测与验证

- **逐单元可回溯（同 `7b2ee568`）**：`per_unit_observations` **24 条**＝`documents_loaded=24`＝`published_output_units`；**11 条** `symbol_bearing_pick_box_rows_observed` 与 `published_ticket_units` 逐项一致；**13 条** `no_symbol_bearing_pick_box_rows_in_published_output`（如 `u10_announcement` / `u11_theme_sentiment` / `u22_close_archive` 等，其 `observed_pick_box_rows={}`），仍列入 `published_output_units`，不作未出票/故障推断。
- **口径敏感性对照**：`strong_box_ticket_units=10`、`strong_box_contrast_received_prefix_count=10`（`u01/u02/u03/u04/u06/u07/u09/u13/u19/u28`），与到达 11 的差额来自 **`u29_early_risk`**（`pending` 12 行，`STRONG_BOXES` 命中 0）。对照**不改** `received_declared_prefixes`、`review_eligible` 或 `items`。
- **输出不变性**：`state=partial_tickets_received`、`11/30`、`review_eligible=False`、缺 19 前缀不变；`items` 与 `summary` 与段 116 基线**逐字节一致**（127 行、46 多单元、45 待审核重合观察行、2 `fund_backed`、14 K 线形态）。
- **验收**：`python3 tests/test_u31_resonance_evidence_matrix.py` **33 tests OK**（27 → 33，新增 6 项）；`python3 -m unittest discover -s tests` **3005 tests / 3 failures**（较段 116 的 2999 多 6 项新增守卫，3 项仍为同一批已登记墙钟 fixture：`test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`）；`ci/xiaoyi_full_mode_preflight.py --root .` = `pass`、`missing_files=[]`、`missing_rule_markers=[]`；`ci/governance_manifest.py --check` = 29 units / 0 errors / 2 warnings（与 main 基线一致）。精确 HEAD `8a4ad39e` 的 CI 回执见 PROGRESS 第一百一十九段（freshness SUCCESS；unit-tests / notification-safety 均因同样 3 项基线 fixture 失败，3005 tests / 3 failures）；本地验收不冒充 CI。

## 五、一览表、记录、接口与合并状态同步

| 位置 | 变更 |
|---|---|
| `PROGRESS.md` | 新增第一百一十八段（触发、对账、M-15、实测、验证、待决策、状态分层）与第一百一十九段（精确 HEAD CI 回执） |
| `docs/blueprint.md` | **新增 §48.5 段 118 续节**（M-15 索引与一览表登记）；不改写段 115/116 续节历史结论 |
| `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md` | 守卫 33 项、§二 2 个恒值、§三之一 3 行新键、§四段 118 实测、§六重启条件②、§七验收与本地回执 |
| `docs/unit_blueprints/U31-cross-unit-resonance.md` | 一览表守卫 33 项、§5 实测、准入清单 #1、**新增 §6.4** |
| `docs/deployment.md` 第二十二节 | 接口登记补段 118 报告、守卫 33 项、3005 tests、到达观察层说明 |
| 本报告 | `docs/audit/2027-01-01-u31-m00-arrival-observability-optimization.md` |
| 自我学习箱 | `docs/self_learning/2027-01-01-u31-m15-arrival-observability-guards.md` |
| 大蓝图标记 | PR #525 演进补充稿 §9 新增 **M-15** 索引行与 O17–O20 已核销优化；矩阵 §G、README §11、审计稿 §8 同步；head `c6366839` → **`c53296af`**（4 files，Draft/Open） |
| 云仓摘要 | `ai-cloud-workstation` 分支 `docs/owner-u31-redline-optimization-marks-20270101` HEAD `4a79dd1e`，新增 `docs/self_learning/2027-01-01-u31-m15-arrival-observability-summary.md` |

**不新增接口**，唯一入口仍为 `ci/u31_resonance_evidence_matrix.py`；四方接线待办按契约第五节清单维持不变（#518/#519 认领共享文件，本轮不触碰）；PR #525 / #532 均 Draft/Open，**未合并、未注册、未调度、未部署**，未复活 #519 加权排序。

## 六、状态分层与待 Owner 决策

只读核查 / M-15 标记 / 到达观察层代码 / 33 项守卫 / 本地验收 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充。

**双负向**：`strong_box_contrast` 不等于到达计数修订或推荐强度判定；`per_unit_observations` 与 `11/30`、13 条无票箱行、19 个缺失前缀**不等于**审核已发生、评分已启用、M-03 已核销，也不等于上游单元未出票或系统故障。

**待 Owner 单独决策项（不因本轮变化）**：① 3–4 小时审核真实时点与 cron 组；② 是否修订 main 权威母版并整合 SYS-01；③ #519 加权版本处置；④ U31 从原型进入独立单元实现/注册/调度/部署（须架构审查 + M-03 四步准入核销）；⑤ 59-B 呼应升格；⑥ 权威 PIT K 线与个股成分映射、消息发布时间、板块资金快照恢复；⑦ #526/#527 的 3 行 fixture 修复是否复用使 #532 精确 HEAD CI 全绿；⑧ 是否需要把「推荐票」口径由 `PICK_BOXES` 收紧为 `STRONG_BOXES`（本轮只做对照、不改口径，属架构修订级决策）。
