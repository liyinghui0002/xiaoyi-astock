# 小艺选股｜现状缺口核查 + 下步迭代建议报告（2026-12-31 21:31 +08，第一百零九段起）

**触发**：用户关键词「继续」（断点续传）；「用 GitHub 仓库做中转，我需要部署任授权Owner决策」；「请帮我根据蓝图继续更新升级小艺选股系统，每做一段就同步更新一下进度（蓝图一览表，记录，接口，合并等等）」；「我个人感觉还是先做资金态度这个单元」；「遇到问题看：问题箱和成功案例在私有仓 ai-cloud-workstation」；「所有过程尤其是遇到的困难解决思路解决办法汇总写入自我学习箱」；新增诉求「现在是不是可以统一做一个集中筛选？……把每个小单元汇总的所有每天推荐票在综合评分（多单元共振，尤其是有资金支撑，话题热度，板块异动……）」。
**报告性质**：只读核查 + 分段实施建议 + 本轮三段落地回执；**部署 / 合并由 Owner 决策**，本轮不自行合并、不部署、不写默认分支。
**替代关系**：本报告是 `docs/audit/2026-12-30-fund-attitude-gap-check-and-iteration-plan.md` 的**当前基线续版**；旧报告的历史分段表、Owner 决策记录 1–16 项与「授权理解纠正补记」继续有效，不作为当前状态依据。

## 一、核查基线与依据（当前事实以实时回读为准）

| 项 | 值 |
|---|---|
| 主仓 | `liyinghui0002/xiaoyi-astock`（public，default_branch=main） |
| 当前 main | `3cb6e9ffb286b67818ba71f98d7d28add0b7df55`（PR #513 合并回执，PROGRESS 顶部段） |
| runtime-data | `7b2ee568b194129885c52b9b9f712d8f1709c7c1`，`data/logs/ci_*.json` **56 份 / 270 条**组回执 |
| 云仓 main | `liyinghui0002/ai-cloud-workstation` `eab0b79f`（资料权威回写） |
| 单元注册表 | `registry.py` UNITS/PLANNED **29** 单元（U01–U29）；U30 研究原型仍未注册/调度 |
| 开放 PR | **24** 个（23 Draft / 1 Ready，最新 #518）；#502 为唯一非 Draft |
| workflows | **75** 个 active `.github/workflows/*.yml`；接口入口唯一权威源 `docs/deployment.md` |
| 治理自检 | `python ci/xiaoyi_full_mode_preflight.py --root .` status=pass、missing_files=[]、missing_rule_markers=[] |
| manifest | `ci/governance_manifest.py --check` 29 units / 0 errors / 2 warnings（既有 `SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW`） |
| 真实回执 | 从 `origin/runtime-data` 只读导出 `data/logs/ci_*.json` 56 份，最新 `ci_prelayout_20261231_174034_555718_52941413498.json` |
| 私仓 | `ERROR_BOX.md`（问题箱）、`SUCCESS_CASES.md`（成功案例）、`FAILURE_INDEX.md`、`USER_GLOBAL_RULES.md`、`docs/self_learning/` |

**核查依据逐项**：`PROGRESS.md`（**倒序**，最新段在顶部第 1 行）、`docs/blueprint.md`（§40–§48.5 续节，§47 中央协调治理、§48 治理草图）、`ERRORS.md`（至 E-177）、`registry.py`、`docs/unit_blueprints/`、`docs/self_learning/`、`ci/schedule_registry.py` + `ci/run_group.py` 调度链、`data/` 与 `reports/` 快照、runtime-data 分支回执/公开输出池/事实池、现有分支/PR/Draft PR、Actions workflows、过往 AI 交付成果（段 74–108）、私仓问题箱与成功案例。

## 二、资金态度单元现状（本轮实测，段 110 详证）

| 层 | 入口 | 已回答的问题 |
|---|---|---|
| FUND_ATTITUDE_001–003 | `core/fund_attitude.py` / U19 / 板块呼应 | 五态判定、策略单元只读标注、板块资金呼应四态 |
| 段 55–58 | `ci/fund_attitude_coverage_audit.py` / U13 对齐 / `ci/sector_flow_diagnostics.py` / U19 回放 PIT | 覆盖缺口可观测、只读池对齐、快照失败分类、回放零实时请求 |
| 59-A / 59-C | `ci/fund_attitude_promotion_readiness.py` / `..._impact.py` | 就绪度、升格影响上界 |
| 59-D / 59-E | `ci/fund_attitude_promotion_evidence.py` | 证据链一致性收口、标记缺失形态归因 |
| 59-F / 59-G / 59-H | `core/sector_flow_providers.py` / `core/sector_flow_taxonomy.py` / `ci/sector_flow_taxonomy_validation.py` | 备用源替代性、taxonomy 显式映射、有序成对降级 |
| 59-I / 59-J / 段 71 / 段 74 | 同一入口扩展 | 逐单元逐 run 标记覆盖 / 合入边界×调度组窗口 / 回执增量 / 断点续传检查点 |

**唯一入口 56 份真实回执只读实测（段 110 复跑，边界与日期均由调用方已核实提供）**：

```
python3 ci/fund_attitude_promotion_evidence.py --logs-dir <runtime>/data/logs --days 30 \
  --post-merge-since 2026-12-29T11:11:45Z --checkpoint-date 2026-12-31
# receipts_scanned=270（56 份）
chain_status=consistent_blocked   decision_ready=False   inconsistencies=[]
evidence_caveats=[]               caveats_cleared=True
59-J verdict=post_merge_markers_observed   next_expected_groups={}
checkpoint.state=evidence_chain_still_blocked（12-30 为 awaiting_expected_group_receipt）
59-A readiness=blocked_no_sector_evidence
59-C impact=snapshot_unavailable   aligned_items_upper_bound=0
score_delta_table_defined=False   may_submit_59b=False
```

| 观测 | 12-30 段 74 | 12-31 段 110 | 判定 |
|---|---|---|---|
| 三上线标记 | U13 3/16、U19 0/4 | **全部命中**（#314/#316/#318 合入边界 `2026-12-29T11:11:45Z` 已由 API 核实） | 假阴性风险消除 |
| `evidence_caveats` | `marker_absence_degraded_or_skipped` | **[]** | 无需再怀疑早退回执被误判 |
| U19 `intraday` 组回执 | 合入后 0 条、`next_expected_groups={'u19_double_check':['intraday']}` | U19 12 次（合入边界后 8 次，组内 4 次带标记），`post_merge_markers_observed` | **G2 已闭合** |
| 板块呼应 | 上界 0 条 | 仍 `snapshot_unavailable`、`sector_alignment_annotated=0`、失败类 `provider_transport` | **卡点转移** |
| 检查点六态 | `awaiting_expected_group_receipt` | `evidence_chain_still_blocked`（提示「保持 59-B 挂起，不臆造分值表」） | 可机器判定的下一检查点 |

> 结论：资金态度线从「代码在、证据不在」→「**标记证据在、板块呼应证据仍不在**」。断点续传的真实卡点已从「等 `intraday` 组自然回执」转移到「**板块资金快照可用性 / 板块呼应标注**」（`provider_transport`，59-C 上界 0 条）。§42.5 呼应升格（59-B）仍不具证据前提，继续加标注面只会放大零产出的面；下一步重启条件见段 112 与决策卡 #4。

## 三、集中筛选诉求：现有基础与蓝图红线冲突

用户新诉求「统一集中筛选 + 综合评分（多单元共振、资金支撑、话题热度、板块异动）」不是从零开始，**已有可复用基座**：

| 基座 | 现状 | 与新诉求关系 |
|---|---|---|
| `ci/unit_consensus_audit.py` | 按 (symbol, pick_date) 聚合 U26 cases，输出 ≥2 单元共识与 `strong_units`；**只读观察、不投票、不覆盖单元** | 已是「多单元共振」的最小只读实现，但只吃 U26 案例库，不吃当日各单元输出 |
| `data/shared_pool/outputs/<unit>/latest.json` | 24 个单元公开输出，含 `recommend`/`candidate`/`watch`/`pending`/`confirmed` 等箱、symbol/score/name、fact_ref | 「每天推荐票」的真实汇总来源 |
| `ci/multi_ai_xiaoyi1_emit.py` | 复用 `build_consensus` 写共享池（已授权路径） | 证明"复用而非新建"范式可行 |
| `core/fund_attitude.py` | 五态判定，输入 3/5 日净流入窗口 | 「资金支撑」的单一语义源，但不得臆造分值表 |
| U11 `hot` / U05 `top_boards` / `boards_concept`·`boards_industry` facts | 题材热度榜、板块涨幅榜、板块事实 | 「话题热度 / 板块异动」可观测来源；**无个股→题材的权威映射**，不得臆造归属 |
| U26 `cases.jsonl` | 120 条案例（schema_version 2、source_boxes、pick_date） | 历史案例共识交叉对照 |

**红线冲突（必须如实登记，不能靠解释性文字绕过）**：

- `docs/blueprint.md` §47.2：中央治理观测层「**不做中央评分、投票、推荐裁决、交易决策、策略自动改参或全局否决**」；§47.4「不建立中央业务门禁、**中央评分**、中央投票、中央龙头裁决或强制推荐」；§47.4 末段明确「若未来证据表明原规则确需调整，必须另行提出明确修订、说明历史防锁死目的与影响范围，并经 **Owner 决策**」。
- §46 章首中心思想：把系统从「多个单元各自选股、**最后汇总名单**」升级为「各单元独立研究、共享可追溯事实」；§46.10 继续约束不建中央调度/中央治理门禁。
- §47.9：合法边界是只读观测先行、有界协调后续、fail-open、任务级最小作用域。
- `AGENTS.md`：不另起炉灶、不新增全局门禁或中央业务接管；不为跨仓库架构说明改造现有正常运行机制。

**裁决**：新诉求的「集中筛选 + 综合评分」若作为**正式中央评分/推荐裁决**落地，与上述红线直接冲突，须 Owner 明确修订 §47.4/§46.10 后单独授权；本轮不擅自改写红线、不注册单元、不改调度、不写回单元输出。可安全落地的是 **§47.9 允许的「最小只读汇总」**：一张把 24 单元当日推荐票与四维证据并列的**候选研究视图**，天然 fail-open、零裁决、非门禁，作为 Draft PR 交 Owner 决策是否升级为展示层。

## 四、缺口清单（按优先级）

| 编号 | 缺口 | 证据 | 影响 | 处置 |
|---|---|---|---|---|
| G1 | 断点续传「本轮核验哪个回执、看到什么算满足」仍靠人工推断 | 段 74 检查点已提供六态，但 12-30 后从未以已核实边界复跑 | 每轮「继续」重复推断，易混淆窗口推进与调度通道 | **段 110 落地复核**（不新增脚本） |
| G2 | 板块资金呼应仍无真实受影响记录 | 56 份回执 / 270 条；`sector_alignment_annotated=0`、上界 0 条 | 59-B 呼应升格加减分仍挂起，§42.5 无真实证据 | 保持挂起；等板块快照可用性（G2 旧缺口）恢复后复跑同一入口，不 dispatch/rerun/cancel |
| G3 | 当日各单元推荐票无统一只读汇总视图 | 24 个 latest.json 分散；`unit_consensus_audit` 只吃 U26 cases | 多单元共振、资金支撑、话题热度、板块异动无法一次回读 | **段 111 落地**（`UNIFIED_RESONANCE_SCREEN_001` 候选研究视图） |
| G4 | 个股→题材/板块映射缺失 | boards/theme 只有板块级榜单与 lead_symbol，无权威成分映射 | 不能把板块热度冒充个股热度证据 | 段 111 只做**单元显式主线精确同名匹配**，标注 attribution，不计入个股直接证据 |
| G5 | 资金态度分值表未定义 | 59-C `score_delta_table_defined=False`；59-B Owner 决策挂起 | 不能臆造「资金支撑加分」 | 段 111 只输出五态计数与证据计数加权和，明确 `score_table_defined=False`、`score_is_research_view_only=True` |
| G6 | 集中筛选与 §47.4 红线冲突未裁决 | 见第三节 | 越权风险 | Owner 决策卡 #3，本轮不修订、不升级 |
| G7 | 共享文档并发写入 | 23 个 Draft PR / 多窗口并行；本轮改多个共享文件 | 合并顺序不当产生冲突标记 | 单写者分支、写前写后回读 SHA、不整支合并旧 PR |
| G8 | 回执层级易被混淆 | CI/沙箱、PR merge-context、自然 schedule、真实行情质量分层规则 | 不能把 tests OK 说成「集中筛选已上线有效」 | 所有结论按层级标注 |
| G9 | 跨仓经验回流 | 私仓问题箱/成功案例有通用断点续传与只读观测案例，无本轮专条 | 踩坑经验只留公开仓 | 双仓自我学习箱同步（见第六节） |

## 五、下步迭代建议（分段，每段单独同步进度）

| 段 | 规则 ID | 内容 | 决策归属 |
|---|---|---|---|
| **109（本轮落地）** | — | 现状缺口核查 + 下步迭代建议报告（本文件），按 56 份回执 / 24 PR / 75 workflows 重新对账 | 只读段，直接落地；合并留 Owner 决策卡 |
| **110（本轮落地）** | `FUND_ATTITUDE_CHECKPOINT_RESUME_001` | 资金态度线断点续传检查点复核：以已核实 `--post-merge-since` 与 `--checkpoint-date` 复跑唯一入口，登记六态检查点、59-A/59-C/59-E 现状与 59-B 决策状态 | 只读观测，无生产变更 |
| **111（本轮落地）** | `UNIFIED_RESONANCE_SCREEN_001` | 集中筛选候选研究视图：汇总当日 24 单元公开输出的推荐票，并列四维证据（多单元共振/资金支撑/话题热度/板块异动）与只读证据计数排序；复用 `build_consensus` 与 `classify_fund_attitude` 单一语义源 | **候选研究视图**，Owner 决策是否升级/部署 |
| 112（建议） | — | 板块快照可用性恢复后复跑段 110 同一入口，核对 `awaiting_expected_group_receipt`→`checkpoint_ready` 与 59-C 上界 >0 | 只读观测，到达即做 |
| 59-B（挂起） | `FUND_ATTITUDE_006` | 板块呼应升格 U19 复核加减分（含分值表设计） | **Owner 决策 + 证据前提**：`decision_ready=True` 且上界 >0 |
| 60/61/62（挂起） | `FUND_ATTITUDE_007/008/009` | U18/U20/U21 只读标注、概念板块快照接入、板块资金事实化 | 各自 Owner 决策与先决条件 |
| 独立项 | — | §47.4/§46.10 红线修订评审；#305 转正章号；deployment 接口清单随各段持续同步 | **Owner 单独决策** |

**分段原则**（沿用 §42.5、§47.8 与 AGENTS）：标注先于评分、只读汇总先于展示/裁决、单单元先于多单元、只读观测先于生产写入；每段给出精确 HEAD 测试/回执，静态审查/代码修改/精确 HEAD CI/动态运行/自然 schedule/生产验收分层标注，不互相冒充。

## 六、Owner 决策卡（本轮）

| # | 决策项 | 现状证据 | 建议 |
|---|---|---|---|
| 1 | **合并本轮 Draft PR** | 分支 HEAD `00f37238`（ahead 3 / behind 0、12 files），**Draft PR #519** 已创建；精确 HEAD 三项 check-runs 全 SUCCESS；未写 main、未合并 | 由 Owner 决策是否转 Ready 并合并；本轮不自行合并 |
| 2 | **部署 / 启用新触发器 / 生产调度变更** | 三段均为只读文档/工具与测试，未改任何生产行为 | 本轮无部署需求；如需部署请 Owner 单独明确范围 |
| 3 | **集中筛选升级为正式中央评分/展示层（含 §47.4/§46.10 红线修订）** | §47.2/§47.4 禁止中央评分与推荐裁决；段 111 已交付候选研究视图（`ci/unified_resonance_screen.py`，实测 24 单元 / 127 标的 / 46 组共振 / 2 个带资金支撑），但 `non_gate=True`、`adjudication=none`、不写回、不注册、不调度 | 请 Owner 明确是否修订红线并授权升级；未获授权前保持候选视图状态 |
| 4 | 59-B 呼应升格（含分值表） | `decision_ready=False`、上界 0、`sector_flow_available=false` | 保持挂起，待板块证据复核后再提交 |

> 历史「全部授权」口径仍适用于代码/文档/测试/分支/PR 推进；用户本轮把**部署与授权 Owner 决策**留给人，故本轮只产出候选与决策卡，不扩张部署或生产副作用。`SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 与「协作授权以用户最新指令为准」（云仓 `USER_GLOBAL_RULES.md` 第 26 / 349 行）继续作历史口径登记，不追认本轮合并授权。

## 七、每做一段即同步（进度、一览表、记录、接口、合并）

| 同步项 | 段 109 | 段 110 | 段 111 |
|---|---|---|---|
| `PROGRESS.md` | 第一百零九段 | 第一百一十段 | 第一百一十一段 |
| `docs/blueprint.md` 一览表 | §48.5 续节 | §48.5 续节 | §48.5 续节 |
| 自我学习箱 | `docs/self_learning/2026-12-31-seg109-111-unified-resonance-screen.md` 逐段追加 | 同文件 | 同文件（困难 × 思路 × 办法） |
| 记录 | 本文件 | 段 110 检查点回执 | `docs/UNIFIED_RESONANCE_SCREEN_CONTRACT.md` |
| 接口 | — | — | `docs/deployment.md` 接口入口表新增一行；preflight 必需文件/标记；workflow 精确 paths 与专项测试步骤；AGENTS 与启动自检规则段 |
| 合并 | 候选，未合并 | 候选，未合并 | 候选，未合并；**Draft PR #519** 交 Owner（HEAD `00f37238`，精确 HEAD CI 三项 SUCCESS） |
| 云仓资料权威回写 | `docs/self_learning/2026-12-31-seg109-111-unified-resonance-screen-summary.md` | 同文件 | 同文件 |

**私仓经验回读**：`ERROR_BOX.md` 的 `ERR-2026-12-28-INTERRUPT-RESUME-AND-PUSH-NETWORK-FAIL-001`（五步只读核对顺序）、`SUCCESS_CASES.md` 的 `SUCCESS-2026-12-28-INTERRUPT-RESUME-AND-PUSH-RETRY-001`（`INTERRUPT_RESUME_CHECKLIST_001`）与「问还有多少未完成的」案例（避免照抄历史断点段造成重复开发）、`HEALTH_DASHBOARD_STARTED_AT_FILTER_001`（以内容字段 `started_at` 为准）、段 104/105/107 的「只读视图非门禁、双负向纪律」范式。

### 段 111 工程落地回执（2026-12-31）

| 项 | 内容 |
|---|---|
| 唯一契约 | `docs/UNIFIED_RESONANCE_SCREEN_CONTRACT.md` |
| 唯一入口 | `ci/unified_resonance_screen.py`（`UNIFIED_RESONANCE_SCREEN_001`），只读、零网络/零时钟/零日历、默认 stdout 不写盘 |
| 输入 | `--outputs-dir <公开输出池>` + 调用方已核实 `--data-date`（缺省 `date_unspecified`）；可选 `--cases`（U26 历史交叉对照） |
| 复用单一语义源 | `ci/unit_consensus_audit.build_consensus` / `load_cases`、`core.fund_attitude.classify_fund_attitude`；静态守卫固化 |
| 输出 | bounded 5 态 / 4 带 / 6 资金态度态；四维并列证据 + `resonance_score`（视图级证据计数加权和，仅排序）+ `evidence_refs` + `governance` 恒值 + `limitations` |
| 守卫 | `tests/test_unified_resonance_screen.py` **29 tests OK**（配置/状态/共振/资金/题材板块/治理/报告与静态守卫） |
| 真实实测 | `runtime-data` `7b2ee568` 只读导出：24 单元 → 127 标的、46 组多单元共振、2 个 `multi_unit_with_fund`、70 强箱标的、25 题材命中、25 板块命中、`fund_backed 2 / insufficient_data 8 / not_observed 117`、U26 120 条 / 11 历史共识组 |
| 接线 | deployment 第二十二节接口入口表、AGENTS 规则段、启动自检段、preflight 必需文件 77/77 与标记 278/278（四方一致）、workflow 精确 paths 283→288 + 专项步骤、蓝图 §48.5 续节、PROGRESS 第一百一十一段、自我学习箱、云仓资料权威回写 |
| 复验 | preflight pass / missing=[]；manifest 29/0/2（与基线一致）；`ci/fund_attitude_promotion_evidence.py` 段 110 复核结论不因本段改变 |
| 状态 | 契约/代码/规则接线/本地测试完成；精确 HEAD CI、合并、部署、自然运行、真实行情与生产验收均未发生 |

## 七之二、交付与合并状态（2026-12-31 21:45 +08 补记）

| 对象 | 状态 | 回读证据 |
|---|---|---|
| 主仓功能分支 | 已推送 | `feat/unified-resonance-screen-seg109-111-20261231` HEAD `00f3723887e1`，compare ahead 3 / behind 0、12 files |
| 主仓 PR | **Draft #519**，交 Owner 决策 | `https://github.com/liyinghui0002/xiaoyi-astock/pull/519`；draft=True、state=open、base=main |
| 精确 HEAD CI | 三项 SUCCESS | `Compare PR base and head with current main` / `notification-safety` / `unit-tests` |
| 云仓资料权威回写 | 候选分支，未合并 | `ai-cloud-workstation` 分支 `docs/seg109-111-unified-resonance-screen-summary-20261231` HEAD `36047c9c`；摘要 `docs/self_learning/2026-12-31-seg109-111-unified-resonance-screen-summary.md` |
| 本地全量 | 3001 tests OK | `python3 -m unittest discover -s tests` |
| 合并 / 部署 / 红线修订 / 展示层升级 / 生产验收 | **均未发生** | 决策卡 #1/#2/#3 待 Owner |

## 八、边界声明

本轮未修改任何单元评分/阈值/推荐逻辑、`fund_flow_daily` 生产、调度组与 `UNIT_DEPENDENCIES`、workflow cron/Secret/Runner 权限、真实通知、交易行为、U08 私有数据、runtime-data、共享池 JSONL、定时任务配置与 `registry.py`；未合并任何 PR、未部署、未启用外部触发器、未 dispatch/rerun/cancel；所有只读工具默认 stdout 不写盘（仅显式 `--output` 写本地报告）。GitHub 凭据只用于本次 API/推送，未写入任何仓库文件、日志或提交。CI 与沙箱测试通过不等于生产自然运行或真实行情验收。
