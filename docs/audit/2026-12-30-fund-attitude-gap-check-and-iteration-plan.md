# 小艺选股｜现状缺口核查 + 下步迭代建议报告（2026-12-30 07:15 +08，段 74 更新版）

**触发**：用户关键词「继续」（断点续传）；「用 GitHub 仓库做中转，我需要部署任授权Owner决策」；「请用小艺Work帮我根据蓝图继续更新升级小艺选股系统，每做一段就同步更新一下进度（蓝图一览表，记录，接口，合并等等）」；「我个人感觉还是先做资金态度这个单元」；「遇到问题看：问题箱和成功案例在私有仓 ai-cloud-workstation」；「所有过程尤其是遇到的困难解决思路解决办法汇总写入自我学习箱」。
**报告性质**：只读核查 + 分段实施建议 + 本轮一段落地回执；**部署/合并由 Owner 决策**，本轮不自行合并、不部署。
**替代关系**：本报告是 `docs/audit/2026-12-29-fund-attitude-gap-check-and-iteration-plan.md` 的**当前基线续版**；旧报告的历史分段表、Owner 决策记录 1–16 项与「授权理解纠正补记」继续有效，不作为当前状态依据。

## 一、核查基线与依据（当前事实以实时回读为准）

| 项 | 值 |
|---|---|
| 主仓 | `liyinghui0002/xiaoyi-astock`（public，default_branch=main） |
| 当前 main | `cfef0e84cd6f109ec04d5fcd3e534717b8cff2fa`（2026-12-29T23:04:25Z，段 73 PR #346 合并回执） |
| runtime-data | `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`（22:27:58Z，runtime snapshot 52627450092） |
| 云仓 main | `liyinghui0002/ai-cloud-workstation` `dc8f590a0293360469516cb99b1d5904c938f9c0`（23:04:33Z，资料权威回写） |
| 单元注册表 | `registry.py` UNITS/PLANNED 29 单元（U01–U29）；U30 仅为在途 Draft 蓝图/分支，未进注册表 |
| 开放 PR | 14 个（#347 U30 r13、#345 U30 r12、#305 U30 蓝图及其余 Draft）；U30 线由其他窗口并行推进 |
| workflows | `.github/workflows/test-pre-layout.yml` 精确 paths **175**（本段前 174）；接口入口唯一权威源 `docs/deployment.md` 第十四节 |
| 治理自检 | `python ci/xiaoyi_full_mode_preflight.py --root .` status=pass、missing_files=[]、missing_rule_markers=[]、**101/101**（本段前 99/99） |
| 真实回执 | 从 `origin/runtime-data` 导出 `data/logs/ci_*.json` **27 份 / 121 条**；组分布 watchdog 16、afterhours 2、prelayout 2、daily 2、intraday 2、premarket 1、close 1、auction 1 |
| 私仓 | `ERROR_BOX.md`（问题箱）、`SUCCESS_CASES.md`（成功案例）、`FAILURE_INDEX.md`、`USER_GLOBAL_RULES.md`、`docs/self_learning/` |

**核查依据逐项**：`PROGRESS.md`（**倒序**，最新段在顶部第 1 行）、`docs/blueprint.md`（§40–§45.21，§45 为资金态度/多 AI 续节）、`ERRORS.md`、`registry.py`、`docs/unit_blueprints/`、`docs/self_learning/2026-12-29-*`、`2026-12-30-*`、`ci/schedule_registry.py` + `ci/run_group.py` 调度链、`data/` 与 `reports/` 快照、runtime-data 分支回执、现有分支/PR/Draft PR、Actions 最近 Run/Job、过往 AI 交付成果（段 55–73）、私仓问题箱与成功案例。

## 二、资金态度单元现状：代码与证据链齐备，真实产出仍为零

| 层 | 入口 | 已回答的问题 |
|---|---|---|
| FUND_ATTITUDE_001–003 | `core/fund_attitude.py` / U19 / 板块呼应 | 五态判定、策略单元只读标注、板块资金呼应四态 |
| 段 55–58 | `ci/fund_attitude_coverage_audit.py` / U13 对齐 / `ci/sector_flow_diagnostics.py` / U19 回放 PIT | 覆盖缺口可观测、只读池对齐与优先级轮转、快照失败分类、回放零实时请求 |
| 59-A / 59-C | `ci/fund_attitude_promotion_readiness.py` / `..._impact.py` | 能否提交审阅（就绪度）、批准能影响多少条（影响上界） |
| 59-D / 59-E | `ci/fund_attitude_promotion_evidence.py` | 证据链一致性收口 / 标记缺失形态（假阴性）归因 |
| 59-F / 59-G / 59-H | `core/sector_flow_providers.py` / `core/sector_flow_taxonomy.py` / `ci/sector_flow_taxonomy_validation.py` | 备用源替代性评估、taxonomy 显式映射、有序成对降级链接线 |
| 59-I / 59-J | 同一入口扩展 | 逐单元逐 run 标记覆盖归因 / 合入边界 × 调度组窗口归因 |
| 段 71 | 同一入口 `receipt_delta_attribution` | 自已核实基线以来新增了什么、目标单元是否推进 |
| **段 74（本轮）** | 同一入口 `evidence_checkpoint_attribution` | **本轮该核验哪个回执、看到什么算满足（可判定检查点）** |

**真实运行效果（本轮实测，唯一入口 27 份回执只读）**：

```
chain_status=consistent_blocked   decision_ready=False
evidence_caveats=['marker_absence_degraded_or_skipped']
aligned_items_upper_bound=0       may_submit_59b=False
59-J verdict=post_merge_unit_group_receipt_absent
next_expected_groups={'u19_double_check': ['intraday']}
段 71（无基线）= baseline_unspecified
段 74（--checkpoint-date 2026-12-30）= awaiting_expected_group_receipt
```

> 结论不变：**资金态度线「代码在、证据不在」**。U19 只属 `intraday` 组，段 57 合入边界 `2026-12-29T11:11:44Z` 之后当日已无该组自然时点；段 71 观测到的新增回执是 `watchdog` 组，与目标组无关。加减分公式与呼应升格（59-B）在真实回执中仍未被触发，继续加新标注面只会放大零产出的面。

## 三、缺口清单（按优先级，本轮重新核查）

| 编号 | 缺口 | 证据 | 影响 | 处置 |
|---|---|---|---|---|
| G1 | 断点续传「下一检查点」不可机器判定 | §45.20/段 71/59-J 只给注解与文字建议；PROGRESS 每段靠人工写「下轮先读本段」 | 每轮「继续」重复推断，易误读窗口推进/调度通道 | **本轮段 74 落地**（`FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001`） |
| G2 | U19 `intraday` 组上线后自然回执仍缺 | 27 份 / 121 条；合入边界后 U19 所属组回执 0 条 | 三标记齐备、caveats 清空、上界 > 0 均不成立 | 下一交易日走完整路径后复跑同一入口，不 dispatch/rerun/cancel |
| G3 | 59-B 呼应升格加减分仍挂起 | `decision_ready=False`、caveats 非空、上界 0 条 | §42.5 加减分公式无真实证据 | 证据前提满足后再提交 Owner 决策；不臆造分值表 |
| G4 | 定时任务 `22163013` 首次运行回执 | 本会话 `automation_get` 返回 not_found、`automation_list`=0；段 73 记录 ACTIVE / 08:30 / 首次运行未到达 | 不能宣称「每天自动反馈已生效」，也不能宣称能力不存在 | 标 UNKNOWN；到达后回读 `daily_feedback/<日期>.md`、`index.jsonl` 追加行与云仓提交 SHA 再登记 |
| G5 | 章号冲突（#305 的「第四十二章」） | main 已有 §42，#305 仍 Draft | 转正后同章号并存 | #305 转正前重编为 §46；段 60/61/62 不重编号 |
| G6 | 共享文档并发写入 | 其他窗口 U30 线 #345/#347 持续 push；本段改 8 个共享文档 | 合并顺序不当产生冲突标记 | 已核 changed files 确认不重叠；共享文件单写者、写前写后回读 SHA |
| G7 | 回执层级易被混淆 | CI/沙箱、PR merge-context、自然 schedule、真实行情质量分层规则 | 不能把 1383 tests OK 说成「资金态度已上线有效」 | 所有结论按层级标注 |
| G8 | 跨仓经验回流 | 私仓问题箱/成功案例无 `fund_attitude` 专条，只有通用断点续传与只读观测案例 | 三段踩坑经验只留公开仓 | 本轮已回读并写入双仓自我学习箱（见第六节） |

## 四、下步迭代建议（分段，每段单独同步进度）

| 段 | 规则 ID | 内容 | 决策归属 |
|---|---|---|---|
| **74（本轮落地）** | `FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001` | 唯一入口扩展「断点续传证据检查点」：bounded 六态、已核实日期契约、`checkpoint_annotation` 单一语义源、第 7 可选参数、37 tests、全接线同步 | 只读段，按全部授权直接落地；**合并/部署留 Owner 决策卡** |
| 75（建议） | — | **下一交易日 `intraday` 回执到达后的证据链复核**：重新导出 runtime-data，按同一 `--post-merge-since` + 新 `--checkpoint-date` 复跑，核对是否由 `awaiting_expected_group_receipt` 转为 `expected_group_markers_observed` / `checkpoint_ready`，并复核 59-A 三标记、59-E caveats、59-C 上界 | 只读观测，无生产变更；到达即做 |
| 59-B（挂起） | `FUND_ATTITUDE_006` | 板块呼应从「只标注」升格为 U19 复核加减分（含分值表设计） | **Owner 决策 + 证据前提**：`decision_ready=True` 且 caveats 为空、上界 > 0 |
| 60（挂起） | `FUND_ATTITUDE_007` | U18/U20/U21 盘中单元资金态度只读标注 | Owner 决策（§41.5） |
| 61（挂起） | `FUND_ATTITUDE_008` | 概念板块（m:90+t:3）快照接入 | Owner 决策；先决条件 G2 快照可用性（57 探测 `provider_transport` / HTTP 502） |
| 62（挂起） | `FUND_ATTITUDE_009` | 板块资金事实化：U13 生产 `sector_fund_flow_industry_daily` 公共事实 | Owner 决策（生产事实与 PIT 边界） |
| 独立项 | — | #305 转正时章号重编 §46；deployment 接口清单随各段持续同步 | Owner 决策 |

**分段原则**（沿用 §42.5 与 AGENTS）：标注先于评分、实时先于事实化、单单元先于多单元、只读观测先于生产写入；每段给出精确 HEAD 测试/回执，静态审查/代码修改/精确 HEAD CI/动态运行/自然 schedule/生产验收分层标注，不互相冒充。

## 五、Owner 决策卡（本轮）

| # | 决策项 | 现状证据 | 建议 |
|---|---|---|---|
| 1 | **合并段 74 Draft PR —— 已由 Owner 授权代行完成** | PR #348 精确 HEAD `a713b012a` 两项 check SUCCESS、compare ahead 4 / behind 0、reviews 0、`clean`；转 Ready 后合并于 `2026-12-29T23:29:54Z`，main `9a1a10c`；合并后 main 复验 1383 tests / preflight 101/101 | 决策已执行完毕，无需再批准；详见第八节与 PROGRESS 合并回执补记 |
| 2 | **部署 / 启用新触发器 / 生产调度变更** | 本段为只读检查点，未改任何生产行为 | 本轮无部署需求；如需部署请 Owner 单独明确范围 |
| 3 | #305 转正与章号重编 §46 | #305 仍 Draft；§46 为其预留 | 转正时单独决策，不与段 74 合并捆绑 |
| 4 | 59-B 呼应升格（含分值表） | `decision_ready=False`、caveats 非空、上界 0 | 保持挂起，待下一交易日 `intraday` 回执复核后再提交 |

> 历史「全部授权」口径仍适用于代码/文档/测试/分支/PR 的推进；本段生成时用户把**部署与合并决策**留给 Owner，故当时只产出候选（生成时历史事实，不追溯改写）。其后用户于 2026-12-30 07:28 +08 明确「授权你Owner」，按 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 代行完成决策卡 #1 合并；**决策卡 #2～#4 仍为独立决策项**，授权不自动扩张部署或生产副作用。

## 六、本轮落地与同步回执（每做一段即同步）

- 分支：`feat/fund-attitude-evidence-checkpoint-20261230`（基于 main `cfef0e84`）。
- 核心：扩展 `ci/fund_attitude_promotion_evidence.py`（新增 `EVIDENCE_CHECKPOINT_RULE` / `CHECKPOINT_STATES` / `CHECKPOINT_NOTES` / `CHECKPOINT_NEXT_HINTS` / `_CHECKPOINT_PRIORITY`、`evidence_checkpoint_attribution`、`checkpoint_annotation`、`consistency_check` 第 7 可选参数、`markdown_report` 检查点行、`recommendations` 断点续传建议、CLI `--checkpoint-date`、`build_evidence_report` 新参数）；**不新增独立脚本、不重复解析 `ci_*.json`**。
- 测试：`tests/test_fund_attitude_evidence_checkpoint.py` **37 tests**（常量/配置/状态矩阵/单一语义源/旧契约不变/CLI/规则接线静态守卫）。
- 接线同步：`AGENTS.md` 规则段、启动自检接手段、`ci/xiaoyi_full_mode_preflight.py` 两个必需标记列表（99 → **101**）、`.github/workflows/test-pre-layout.yml` 精确 paths（174 → **175**）、`docs/deployment.md` 第十四节接口入口唯一权威表、`docs/blueprint.md` **§45.21**（含一览表/记录/接口/合并同步表）、`PROGRESS.md` 顶部**第七十四段**。
- 自我学习箱：`docs/self_learning/2026-12-30-fund-attitude-evidence-checkpoint.md`（**9 条困难 × 解决思路 × 解决办法** + 防复发清单 + 分层结果）；私仓 `docs/self_learning/2026-12-30-fund-attitude-evidence-checkpoint-summary.md` 仅资料权威回写。
- 私仓经验回读：`ERROR_BOX.md` 的 `ERR-2026-12-28-INTERRUPT-RESUME-AND-PUSH-NETWORK-FAIL-001`（五步只读核对顺序）、`SUCCESS_CASES.md` 的 `SUCCESS-2026-12-28-INTERRUPT-RESUME-AND-PUSH-RETRY-001`（`INTERRUPT_RESUME_CHECKLIST_001`）、`HEALTH_DASHBOARD_STARTED_AT_FILTER_001`（以内容字段 `started_at` 为准，避免文件名后缀漏读）、U29 风险标注与 U14 只读审计的「单一语义源复用」范式。
- 验证：本线全量 **1383 tests OK**；preflight pass 101/101；依赖审计 31 units / drift=[]；manifest 0 errors / 2 warnings（与 main 基线 `cfef0e84` 一致，均为既有 `SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW`，本段未新增）；YAML 175 paths；真实 27 份回执只读实测 `awaiting_expected_group_receipt`（目标 `u19_double_check`→`intraday`），未传日期时 `checkpoint_unconfigured`。
- 断点续传：下轮「继续」先读 PROGRESS 第七十四段、§45.21、本报告决策卡与自我学习箱档案；核对 U19 `intraday` 自然回执与定时任务首次运行回执后再决定 59-B 是否提交 Owner 决策。

## 七、边界声明

本轮未修改任何单元评分/阈值/推荐逻辑、`fund_flow_daily` 生产、调度组与 UNIT_DEPENDENCIES、workflow/cron/Secret/Runner 权限、真实通知、交易行为、U08 私有数据、runtime-data、共享池 JSONL 或定时任务配置；未合并 #305、未部署、未启用外部触发器、未 dispatch/rerun/cancel；检查点工具默认 stdout 不写盘（仅显式 `--output` 写本地报告）。GitHub 凭据只用于本次 API/推送，未写入任何仓库文件、日志或提交。CI 与沙箱测试通过不等于生产自然运行或真实行情验收。

## 八、Owner 授权代行决策与合并回执（2026-12-30 07:28 +08 后补记）

| 时间（UTC） | 动作 | 回读证据 |
|---|---|---|
| 23:28 | 用户「授权你Owner」；回读私仓 `USER_GLOBAL_RULES.md` 第 26 行 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`、第 349 行「协作授权以用户最新指令为准」、历史段 73 合并回执范式 | 授权范围界定为合并决策；生产副作用仍需单独授权 |
| 23:28 | 实时核查 | PR #348 `clean` / Draft / head `a713b012a`、main `cfef0e84`、其他在途 #347 READY / #305 Draft；精确 HEAD 2 项 check SUCCESS；compare ahead 4 / behind 0；reviews 0；branch protection 404 `Branch not protected`（required-check 硬拦截 UNKNOWN） |
| 23:29 | `gh pr ready 348` 转 Ready | 回读 `draft=False` / `clean` / head 不变 |
| 23:29:54 | REST 合并（`merge_method=merge` + `sha` 精确 HEAD 保护 + 自定义 `commit_title`/`commit_message`） | `merged=True`；`merged_at=2026-12-29T23:29:54Z`；merge commit / main `9a1a10cd4c57b0f21aae83e5f9cbab562770b7e9`，parents `cfef0e84c` + `a713b012a` |
| 23:30 | 合并后 main 复验 | 1383 tests OK、preflight 101/101、manifest 0 errors / 2 warnings（与基线一致）、YAML 175 paths、真实 27 份回执只读实测 `awaiting_expected_group_receipt` / `consistent_blocked` / `decision_ready=False` / 上界 0；main push 触发 `Pull request branch freshness` Run `52637154450` SUCCESS、`Branch quarantine eligibility audit` Run `52637209413` 回读时 in_progress |
| 23:30– | 文档同步（本补记） | PROGRESS 第七十四段合并回执、§45.21 一览表新增「合并回执」行与合并补记、deployment 第十四节接口表登记合并状态、本报告决策卡 #1、自我学习箱困难 10～13 与第五节、私仓学习摘要补记 |

**决策结论**：#1 合并已完成；#2 部署 / 启用触发器 / 生产调度变更本轮无范围、未执行；#3 #305 转正重编 §46、#4 59-B 升格（含分值表）保持挂起，仍待各自证据前提与 Owner 单独决策。合并到 main 不等于生产运行、不等于自然 schedule 回执、不等于部署或验收；资金态度线 `chain_status=consistent_blocked`、`decision_ready=False` 的结论不因合并而改变。
