# U31 全权决定推进｜3 行夹具确定性修复使精确 HEAD CI 全绿 + 四方接线显式对账

- **段号**：第一百二十段（`U31_FIXTURE_DETERMINISM_AND_FOUR_WAY_RECONCILIATION_001`）
- **触发与授权**：Owner 2027-01-01 08:51 +08「继续优化推进，只要框架进度需要，经过验收的，不触碰红线的，你可以全权决定」。据此在三项条件同时满足的范围内自主决定两项推进；**不写 main、不合并、不注册、不调度、不部署、不改 U31 语义、不复活 #519 加权排序**。
- **署名**：**混元英钊**

## 一、授权范围的三项判定

| 条件 | 本轮如何满足 |
|---|---|
| 框架进度需要 | ① 长期挂着的 2 项基线 FAILURE 使 #532 精确 HEAD 从未全绿，是原型验收的阻塞项；② 契约 §五「四方接线待办」是唯一明确列为框架内待核销的清单 |
| 经过验收 | ① 本地全量 3005 tests OK / 0 failures + 精确 HEAD CI 双重验收；② 只读对账以各分支精确 HEAD 的 `git show` 为证据，可复核 |
| 不触碰红线 | ① 只改 3 行**测试夹具确定性修复**，与 #518/#526/#527 三方字节一致，不改生产代码、不动 `registry.py`/调度组/cron、不改 M-00 到达层与 `items`；② 四方接线**不执行**，只产出对账报告，避免违反 #519 Review 第二条 |

**明确不在本轮范围内**：3–4 小时审核时点/cron 组（调度）、main 权威母版修订与 SYS-01 整合（不写 main）、#519 加权版本处置（Review 否决）、U31 独立单元实现/注册/调度/部署（须架构审查 + M-03 四步）、59-B 升格（须 `checkpoint_ready` 且 59-C 上界 >0）、权威 PIT K 线与个股成分映射（无权威数据源，无法验收）、推荐票口径收紧（架构修订级决策项⑧）。

## 二、断点续传四步对账（只读）

| 步 | 回读 | 结论 |
|---|---|---|
| ① PROGRESS 顶部段 | 第一百一十九段（段 118 精确 HEAD CI 回执，1 SUCCESS / 2 基线 FAILURE） | 最新段为起点；待决策项增至 8 项 |
| ② 蓝图书节结构 | PR #525 `docs/blueprint-evolution/` 四份候选稿（head `c53296af`、4 files、Draft/Open）；main 权威母版已登记 §48.5 段 115/116/118 续节 | 大蓝图未合并、main 母版未改 |
| ③ 关键词命中文件 | 契约 §五接线清单、§七验收、#518/#519/#526/#527 的文件清单与 fixture patch | 三个认领 PR 的 3 行修复**字节完全一致**；四方共享文件在 main 与 #532 均无 U31 登记 |
| ④ 已核实入口复跑 | `python3 ci/u31_resonance_evidence_matrix.py --outputs-dir <只读输出池> --facts-dir <只读事实池> --data-date 2026-12-31 --cases <U26 cases.jsonl> --review-lag-hours 4 --format json` | 与段 113/116/118 基线一致（24 单元 → 127 行 / 45 候选 / `11/30` / 24 条逐单元观察） |

实时只读回读：main 已并发前移至 `76a79c79`（`reports: 自动运行产出`）；#532 `23c9359d`、#525 `c53296af`、#518 `edcb71e5`、#519 `6d9c2259`、#526 `834dcf4d`、#527 `c2df9a02` 均 Draft/Open；开放 PR 38（37 Draft）；`runtime-data` 快照仍 `7b2ee568`。

## 三、推进一｜复用 3 行夹具确定性修复（全权决定）

### 判定

三个相互独立的认领 PR 给出**完全相同**的修复，说明这是已在其各自 HEAD 验收过的确定性修复，不是本轮新造的语义变更：

| PR | 分支 | 修复内容 |
|---|---|---|
| #518 | `fix/u14-provider-probe-workflow-gate-20261231`（`edcb71e5`） | 同下 3 行 |
| #526 | `feat/u26-short-horizon-learning-candidates-20270101-r2`（`834dcf4d`） | 同下 3 行 |
| #527 | `feat/u30-integrated-current-main-20270101-r2`（`c2df9a02`） | 同下 3 行 |

**修复（3 行，与三方字节一致）**：
1. `tests/test_calendar_clock.py` `test_override_force_closed`：`expire_at="2026-12-31"` → `"2999-12-31"`（去掉墙钟过期依赖）；
2. `tests/test_multi_ai_xiaoyi1_emit.py` `test_outputs_plan_strong_boxes_with_reason`：`plan_from_outputs(units=..., today="2026-12-31")` 显式传入；
3. 同文件 `test_outputs_emit_keeps_reason_in_extra`：同样显式传入 `today`。

`test_calendar_clock.py` 中另一处 `expire_at="2026-12-01"`（已过期覆盖用例）**不动**。

### 冲突与红线评估

- 三个认领方与本分支的这 3 行改动逐字节一致 → 合并时收敛为同一修复，**不制造新冲突**，反而消除了三方并存的差异来源；
- 不改任何生产代码、不改 `core/` / `units/` / `ci/` 非测试文件、不动 `registry.py` / `ci/run_group.py` / `ci/schedule_registry.py` / cron / Secret / Runner / 通知 / 交易 / `runtime-data`；
- U31 原型的 `GOVERNANCE` 恒值、`ticket_arrival` 到达层、`per_unit_observations`、`items`、`summary`、`limitations` 全部**逐字节不变**；
- 不合并 #518/#526/#527 中任何 PR，不写 main，不注册、不调度、不部署，不复活 #519 加权排序。

### 验收

`python3 -m unittest discover -s tests` = **3005 tests OK / 0 failures**（此前 3005 / 3 failures）；`python3 tests/test_u31_resonance_evidence_matrix.py` = 33 tests OK；`ci/xiaoyi_full_mode_preflight.py --root .` = `pass`、`missing_files=[]`、`missing_rule_markers=[]`；`ci/governance_manifest.py --check` = 29 units / 0 errors / 2 warnings（`SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW`，与 main 基线一致）。精确 HEAD CI 回执另段补记，本地验收不冒充 CI。

## 四、推进二｜四方接线只读显式对账（全权决定不执行接线）

按 `U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md` §五清单，用各分支精确 HEAD 的 `git show` 对四个共享文件做规则登记计数（关键词 `U31_RESONANCE` / `UNIFIED_RESONANCE_SCREEN` / `U14_PROVIDER_PROBE`）：

| 文件 | main `76a79c79` | #518 `edcb71e5` | #519 `6d9c2259` | #532 `23c9359d` |
|---|---|---|---|---|
| `AGENTS.md` | 0 | 0 | 1 | 0 |
| `ci/xiaoyi_full_mode_preflight.py` | 0 | 0 | 3 | 0 |
| `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` | 0 | 0 | 2 | 0 |
| `.github/workflows/test-pre-layout.yml` | 0 | 0 | 1 | 0 |

**#519 已登记内容**（`UNIFIED_RESONANCE_SCREEN_001`）：AGENTS.md §742–746 规则段；preflight `REQUIRED_FILES` 追加 3 个文件、两个 `REQUIRED_MARKERS` 元组各追加规则 ID；启动自检新增 §635 接手段；workflow 精确 paths 追加 3 条。**#518 在 AGENTS.md 登记 `U14_INDEX_PROVIDER_RIGHTS_GATE_001` 等规则段**，并改了 preflight / workflow（本次关键词未命中其 ID，属只读对账口径说明，不推断其未登记）。

**决定：本轮不接线**。理由：

1. #519 Owner Review 第二条明确要求「在**同一精确集成 HEAD** 上显式对账，而非各自独立绿勾」；在 #532 单独追加 U31 规则 ID 恰是「各自独立绿勾」；
2. 四个文件已被 #518/#519 认领，共享文件单写者纪律（AGENTS.md §746）要求写前写后回读 SHA，跨分支并行写入会制造集成冲突；
3. #519 的 `UNIFIED_RESONANCE_SCREEN_001` 加权排序已被 Review 否决，其四方登记是否保留属 #519 处置（Owner 决策项③），本轮不预判、不覆盖。

因此只把**可核销清单固化为可复核证据**：待 Owner 决定 #518/#519 与本 PR 的合并顺序、并在同一精确集成 HEAD 上对账后，按契约 §五 4 项清单逐项核销（`REQUIRED_FILES`、`REQUIRED_MARKERS` 与 AGENTS 规则 ID、workflow paths 与专项步骤、复跑 preflight + manifest）。本轮**不触碰**这四类文件。

## 五、状态分层与待决策

只读核查 / 全权决定判定 / 3 行夹具修复 / 本地全量全绿 / 四方只读显式对账 / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线执行 / 架构审查 / M-03 准入核销 / 综合评分实现 / 口径修订 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充。

**双负向**：CI 全绿不等于 #532 已合并、已注册、已调度、已部署或架构审查通过；只读对账不等于四方接线已核销，也不等于 #519 加权排序已解禁。`3005 tests OK` 只证明该精确 HEAD 的测试夹具确定性，不证明 U31 综合评分能力或 M-00 到达条件已满足。

**待 Owner 决策项（①–⑧ 不变，⑦ 已由本轮全权决定执行）**：① 3–4 小时审核真实时点与 cron 组；② 是否修订 main 权威母版并整合 SYS-01；③ #519 加权版本处置；④ U31 从原型进入独立单元实现/注册/调度/部署；⑤ 59-B 呼应升格；⑥ 权威 PIT K 线与个股成分映射、消息发布时间、板块资金快照恢复；⑦ ~~#526/#527 的 3 行 fixture 修复是否复用~~（本轮依授权已复用并验收）；⑧ 是否把「推荐票」口径由 `PICK_BOXES` 收紧为 `STRONG_BOXES`。


**精确 HEAD CI 全绿回执补记**：#532 `a24006b1` 三项 check-runs 全部 SUCCESS（本 PR 首次全绿），#525 `7a037e91` freshness SUCCESS，云仓 `b65fee28`；详见 PROGRESS 第一百二十二段。全绿不等于已合并、已注册、已调度、已部署或架构审查通过，本地验收不冒充 CI。
