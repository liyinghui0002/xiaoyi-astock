# U31「继续优化推进」｜M-00 唯一红线代码级可核验落地与口径一致化报告

- **段号**：第一百一十六段（`U31_M00_TICKET_ARRIVAL_REDLINE_001`）
- **触发**：Owner 2027-01-01 08:06 +08「继续优化推进」（断点续传）；沿用 07:45 +08 Owner 授权、唯一红线 M-00、M-12 口径一致化与 M-13「U31 自动遵循 GPT 设置原始要求」
- **署名**：**混元英钊**
- **性质**：只读核查 + 原型阶段可核验性优化 + 负向守卫 + 一览表/记录/接口同步；**不是**架构审查、不是准入核销、不是综合评分实现、不是注册/调度/部署

## 一、断点续传四步对账（只读）

| 步 | 回读 | 结论 |
|---|---|---|
| ① PROGRESS 顶部段 | 第一百一十五段（Owner 唯一红线 M-00、M-13 溯源、待决策 6 项） | 最新段为本轮起点；四方接线待办维持不变 |
| ② 蓝图书节结构 | `docs/blueprint.md` 段 112 续节 / §48.5 段 113、115 续节；PR #525 `docs/blueprint-evolution/` 四份候选稿（head `684f621e`，4 files，Draft/Open，clean） | 大蓝图仍未合并、main 权威母版未改；发现段 115 续节 M-00 仍含「全部完成之后」措辞 |
| ③ 关键词命中文件 | 契约、单元蓝图、deployment 第二十二节、唯一入口、守卫、自我学习箱 | 守卫 18 项；代码侧无「接到 30 单元推荐票」的可核验表达 |
| ④ 已核实入口复跑 | `python3 ci/u31_resonance_evidence_matrix.py --outputs-dir <只读输出池> --facts-dir <只读事实池> --data-date 2026-12-31 --cases <U26 cases.jsonl> --review-lag-hours 4 --format json` | 24 单元 → 127 行 / 46 多单元 / 45 待审核重合观察行，与段 113 基线一致 |

实时只读回读：main `83003004` 未前移；#532 head `b7cf8b78`（ahead 6 / behind 0、10 files、unstable）；#525 `684f621e`；#518 `edcb71e5`、#519 `6d9c2259`、#526 `834dcf4d`、#527 `c2df9a02` 均 Draft/Open；开放 PR 38（37 Draft）；`runtime-data` 快照仍 `7b2ee568`。

**并发 main 前移补记**：本轮开工回读 main 为 `83003004`；08:2x +08 main 前移至 `e7a562fd`（3 个 `reports: 自动运行产出`，仅 `reports/notifications/outbox/.worker.lock`），导致 #525 `207fdaf5` 的 freshness 判 `head_behind_base=3` 失败（Run `53061872071`）。按 `ci/repository_freshness.py` 的祖先判定，两分支各以 `ort` merge 同步 main（不 rebase、不 force push、不改 PR base），behind 回 0：#525 `c6366839`、#532 `222774c8`。开工基线数值属历史事实，不改写。

## 二、发现的优化缺口

1. **M-00 只在文档层，代码不可核验**：契约、单元蓝图、演进稿 §9/矩阵 §G/README §11/段 115 续节都写了「U31 只在自己接到前 30 个小单元（U01–U30）已发布推荐票之后再做综合评分/二次审核」，但唯一入口只有 `--review-lag-hours` 元数据，没有任何字段说明本次运行**是否接到票、接到几个、缺哪些**，也没有负向证据证明「票未到齐不等待、不催办、不阻塞、不凑数」和「不控制/不参与其他独立单元自我选票机制」。M-03 四步中的「隔离负向测试含不干预上游」此前只有 #519 加权排序与网络/时钟/dispatch 守卫，未覆盖 M-00 特有的等待/催办/凑数/写回/门禁路径。
2. **口径一致化补漏（M-12 延续）**：`docs/blueprint.md` 段 115 续节写「已发布推荐票**全部完成之后**」，易被读成「必须等齐 30 票」，与 Owner 第 5 轮纠正的「**接到**前 30 个小单元已发布推荐票」及 M-13「票未到齐不等待、不催办、不阻塞、不凑数」存在张力；PROGRESS / 契约 / 单元蓝图 / 自我学习箱已用正确措辞，仅此一处遗留。
3. **守卫数与验收命令陈旧**：契约、单元蓝图、deployment、段 113 续节、审计稿均登记 18 项守卫 / 2990 tests。

## 三、本轮落地（M-14 优化标记）

| # | 优化 | 落地位置 |
|---|---|---|
| O12 | 新增只读推荐票到达证据层 `ticket_arrival`：声明性 `u01..u30` 前缀（非 registry 名单）、严格票定义（已发布 + `data_date` 匹配 + 至少一行带 symbol 票箱行）、四态 `state`、`received/missing` 差集、`published_output_units`/`published_ticket_units` 分列 | `ci/u31_resonance_evidence_matrix.py` 的 `DECLARED_TICKET_PREFIXES`、`TICKET_ARRIVAL_BASE`、`_ticket_arrival()`、`build_matrix()`、`markdown_report()` |
| O13 | 治理恒值补强：`ticket_arrival_is_gate=False`、`ticket_readiness_is_descriptive_only=True`、`upstream_vote_mechanism_participation=False`、`review_eligible_is_score_trigger=False` | `GOVERNANCE` + 静态守卫 |
| O14 | 9 项负向守卫（M-03 测试侧）：静态 NAME-token 禁 `sleep/wait_for/poll/retry/backoff/dispatch_workflow/run_group/registry/adjudicate/cast_vote`；功能覆盖票未到齐仍出矩阵、差集只作 UNKNOWN、空票箱不凑数、上游 `latest.json` 字节不变、bounded 状态、**30 票全到齐仍无评分/排名/投票/注册** | `tests/test_u31_resonance_evidence_matrix.py`（18 → 27 项） |
| O15 | M-00 措辞一致化与 M-14 索引登记 | `docs/blueprint.md` 段 115 修正 + 段 116 续节；PR #525 演进稿 §9 同步 |
| O16 | 一览表/记录/接口/契约/单元蓝图/deployment/自我学习箱/云仓摘要同步 | 见 §五 |

**不做的**：不复活 `RESONANCE_WEIGHTS`/`resonance_score`/`top_symbols`；不新增总分/排名/投票/门禁；不改 `MATRIX_STATES`/`status`/`items`；不新增入口参数或接口；不写 `registry.py`/`PLANNED`/`ci/run_group.py`/`ci/schedule_registry.py`/cron；不触碰 #518/#519 认领的四方接线共享文件；不合并、不部署、不 dispatch。

## 四、实测与验证

- **入口复跑（同 `7b2ee568` 只读快照）**：`ticket_arrival.state=partial_tickets_received`、`received_declared_prefix_count=11/30`、`review_eligible=False`、缺失 19 前缀 `u05/u08/u10/u11/u12/u14/u15/u16/u17/u18/u20/u21/u22/u23/u24/u25/u26/u27/u30`；`published_output_units=24`、`published_ticket_units=11`、`undeclared_loaded_units=[]`。
- **输出不变性**：`items` 与段 113 基线**逐字节一致**；`status=matrix_ready`、127 行、46 多单元、45 待审核重合观察行、2 `fund_backed`、14 K 线形态、U26 11 历史共识组均不变 → 到达层纯描述、非门禁、fail-open。
- **纪律**：11/30 只说明该只读快照中这些前缀没有带 symbol 的票箱行，属 UNKNOWN 观察差集；**不推断**上游单元是否出票、是否故障、是否被阻塞；按 M-00 此快照下二次审核/综合评分的到达条件未满足，原型仍只输出并列证据矩阵。
- **验收**：`python3 tests/test_u31_resonance_evidence_matrix.py` 27 tests OK；`python3 -m unittest discover -s tests` 2999 tests / 3 failures（同一批已登记墙钟依赖历史 fixture：`test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`）；`ci/xiaoyi_full_mode_preflight.py --root .` = `pass`、`missing_files=[]`、`missing_rule_markers=[]`；`ci/governance_manifest.py --check` = 29 units / 0 errors / 2 warnings（`SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW`，与 main 基线一致）。 精确 HEAD `1a95247a` 的 CI 回执见 PROGRESS 第一百一十七段（freshness SUCCESS；unit-tests / notification-safety 均因同样 3 项基线 fixture 失败，2999 tests / 3 failures）；本地验收不冒充 CI。

## 五、一览表、记录、接口与合并状态同步

| 位置 | 变更 |
|---|---|
| `PROGRESS.md` | 新增第一百一十六段（触发、对账、M-14、实测、验证、待决策、状态分层）与第一百一十七段（精确 HEAD CI 回执） |
| `docs/blueprint.md` | 段 115 续节 M-00 措辞一致化补记；段 113 续节守卫数补注；**新增 §48.5 段 116 续节**（M-14 索引） |
| `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md` | 守卫 27 项、§二 4 个恒值、**新增 §三之一到达层**、§四实测、§六重启条件②、§七验收与本地回执 |
| `docs/unit_blueprints/U31-cross-unit-resonance.md` | 一览表守卫 27 项、§5 实测、准入清单 #1、**新增 §6.3** |
| `docs/deployment.md` 第二十二节 | 接口登记补到达层与段 116 报告、守卫 27 项、2999 tests |
| 本报告 | `docs/audit/2027-01-01-u31-m00-ticket-arrival-redline-optimization.md` |
| 自我学习箱 | `docs/self_learning/2027-01-01-u31-m00-ticket-arrival-redline-guards.md`（困难×解决思路×解决办法×防复发） |
| 云仓 | `ai-cloud-workstation` 摘要同步（候选，不替代主仓权威进度） |
| PR #525 演进补充稿 | §9 新增 M-14 索引行与 O12–O16 已核销优化登记；矩阵 §G、README §11、审计稿 §8 同步；head `684f621e` → `207fdaf5`（M-14 标记）→ **`c6366839`**（同步 main `e7a562fd` 后，4 files，Draft/Open，记录与标记，不改红线本体） |

**接口与合并状态**：唯一入口仍为 `ci/u31_resonance_evidence_matrix.py`，唯一契约仍为 `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md`；本轮**不新增接口**。PR #525 与 #532 均 Draft/Open，未合并、未注册、未调度、未部署；四方接线待办按契约第五节清单维持不变。

## 六、仍待 Owner 单独决策（不因本轮推进而变化）

1. 推荐后 3–4 小时审核的**真实时点与 cron 组**（现 `--review-lag-hours` 仅元数据，18:10–19:10 北京无对应组）；
2. 是否修订 main 权威母版并整合 SYS-01；
3. PR #519 加权版本处置（本轮未复活）；
4. U31 从只读原型进入**独立单元实现/注册/调度/部署**（须架构审查 + M-03 四步准入核销 + 负向测试）；
5. 59-B 呼应升格（`checkpoint_ready` 且 59-C 上界 >0）；
6. 权威 PIT K 线、个股成分映射、消息发布时间与板块资金快照恢复；
7. #526/#527 的 3 行 fixture 修复是否复用使 #532 精确 HEAD CI 全绿（两个 `tests/` 文件属其已认领共享文件，本轮不覆盖）。

## 七、状态分层

只读核查 / 优化报告 / M-14 标记与一览表登记 / 到达层代码 / 27 项守卫 / 本地验收 / 文档与接口同步 / **精确 HEAD CI** / 已合并 / 四方接线 / 架构审查 / 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 真实行情验收 / 生产验收互不冒充。

**双负向**：`ticket_arrival` 与 `review_eligible` 不等于审核已发生、不等于评分已启用、不等于 M-03 四步已核销；11/30 与 19 个缺失前缀不等于上游单元未出票或系统故障。
