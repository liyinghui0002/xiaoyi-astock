# 自我学习箱｜断点续传证据检查点（段 74，2026-12-30）

> 规则 ID：`FUND_ATTITUDE_EVIDENCE_CHECKPOINT_001`；对应蓝图 §45.21、PROGRESS 第七十四段、接口表 `docs/deployment.md` 第十四节。
> 本档案按用户要求，把**全过程、遇到的困难、解决思路与解决办法**汇总留痕，供后续「继续」按 `CROSS_SYSTEM_LOG_RECONCILIATION_001` / `RULE_TO_CALLSITE_CLOSURE_001` 复用。

## 一、本轮起点与断点续传核对顺序

| 项 | 已核实值 |
|---|---|
| 主仓 main | `cfef0e84cd6f109ec04d5fcd3e534717b8cff2fa`（段 73 PR #346 合并回执，本地 HEAD 与 `origin/main` 一致） |
| runtime-data | `b9547daf9439f0389362ec3d42d9317d7ea7d1d7`（22:27:58Z，27 份 `ci_*.json` / 121 条单元回执） |
| 云仓 main | `dc8f590a0293360469516cb99b1d5904c938f9c0` |
| 本地 preflight | status=pass、missing_files=[]、missing_rule_markers=[]、99/99 |
| 开放 PR | 14 个；其他窗口正在推 U30 线 #345 / #347 |
| 分时 | `2026-12-30T07:08:45+08:00`（用户上下文时间），UTC 为 `2026-12-29T23:08:45Z` |

**核对顺序（复用私仓成功案例 `INTERRUPT_RESUME_CHECKLIST_001`）**：先跑 preflight → 实时读三仓 HEAD / 开放 PR / Actions → 查在途 PR 的 changed files 划定写入范围 → 从 `origin/runtime-data` 导出真实回执到临时目录 → 用现有工具跑一遍基线 → 再动文件。避免了「本地 commit 未推 / 分支已推但 PR 未建 / main 落后导致共享文档锚点失配」三类旧坑。

## 二、遇到的困难、解决思路与解决办法（逐条）

### 困难 1：断点基线分散且「最新」不在直觉位置
- **现象**：`git log` 顶部是「segment 73 PR #346 merge receipt」，但 `PROGRESS.md` 尾部是 12-29 的旧记录；直接读尾部会误判当前段号。
- **思路**：按 `REPOSITORY_FRESHNESS_AND_STALE_BASE_001`，当前事实只认本轮实时读取的默认分支 HEAD 与权威文档的最新入口；PROGRESS 是**倒序**（最新段在顶部），旧段落只是历史证据。
- **办法**：`grep -n "第七十三段" PROGRESS.md` 定位到文件第 1 行，再以 GitHub commits/main 的 SHA 交叉确认；所有 as_of / source_main_sha 只填已核实值。

### 困难 2：定时任务 `22163013` 在当前会话读不到
- **现象**：`automation_get 22163013` 返回 `automation_not_found`，`automation_list` 返回 0 条；但段 73 明确记录该任务 ACTIVE、每天 08:30 首次运行待到达。
- **思路**：按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`，先区分 `ROUTE_NOT_AVAILABLE_IN_CURRENT_TOOLSET`（本会话自动化工具列表作用域不同）、`HISTORICAL_ROUTE_NOT_RECONSTRUCTED`、`TARGET_CAPABILITY_UNAVAILABLE`；不得凭「本会话查不到」推出「任务不存在」，也不得凭段 73 文档推出「首次运行已发生」。
- **办法**：如实登记为**本会话不可回读 / 首次运行回执 UNKNOWN**，不触发 `run_now`、不改配置、不宣称日频自动执行已生效；以云仓 `daily_feedback/index.jsonl` 与后续提交回执作为到达后的唯一登记依据。

### 困难 3：多窗口并发，共享文档可能被覆盖
- **现象**：核查期间 Actions 连续出现多个 `pull_request` 事件（#345 / #347 反复 push，部分 `Pull request branch freshness` failure），说明另一席位正在活跃推进 U30 线。
- **思路**：按断点续接与多线任务认领规则，先查每个在途 PR 的 changed files，按文件划责任域；共享文件（PROGRESS / blueprint / deployment / AGENTS / preflight / workflow）单写者、串行整合。
- **办法**：查得 #345 / #347 只改 `units/u30_cross_board.py`、`core/sector_membership.py`、`ci/probe_sina_sector_membership.py`、`docs/unit_blueprints/U30-cross-board-discovery.md` 及对应测试/学习档案，**不触碰本段的 8 个共享文档**，故本段可安全写入；同时在推送前后回读远端 main SHA 与 Blob，避免落后基线。

### 困难 4：检查点与一致性注解互相依赖（循环依赖）
- **现象**：`evidence_checkpoint_attribution` 需要 `consistency` 的 `chain_status` / `decision_ready` / `evidence_caveats` 才能判「标记已到但链仍阻塞」；而 `consistency_check` 第 7 参数要接收检查点做注解。直接互相传参会造成构造顺序死锁，或被迫复制 `decision_ready` 判定逻辑（违反单一语义源）。
- **思路**：把「注解形状」抽成独立纯函数，让注解成为**后置追加**而非判定输入；`build_evidence_report` 保持 6 参数旧调用算 consistency，再基于结果构造 checkpoint，最后追加注解。
- **办法**：新增 `checkpoint_annotation(checkpoint)` 作为 `consistency.evidence_checkpoint_summary` 的唯一语义源；`consistency_check` 第 7 参数可选时调用它，3/4/5/6 参数契约逐字不变；`build_evidence_report` 中 `consistency["evidence_checkpoint_summary"] = checkpoint_annotation(evidence_checkpoint)`。测试用「3 到 6 参数返回键集合与 3 参数完全一致」与「第 7 参数不改变 decision_ready」两条守卫固化。

### 困难 5：容易重造第二个观测器、重复解析回执
- **现象**：新层天然想读 `ci_*.json` 原始文件来判断「预期组回执是否到达」，但 59-J 已把逐 run 事实（`after_boundary` / `group` / `matched_markers`）算进 `per_unit` 与 `unit_runs`，段 71 也已有文件级增量。
- **思路**：按 V2 防重复开发与 `RULE_TO_CALLSITE_CLOSURE_001`，能力先做功能级对照（已验证可复用 / 已实现待接线 / 当前缺失），只有确证缺失才新增。
- **办法**：`evidence_checkpoint_attribution` 设计为**纯内容判定**，签名只接收已生成的 `schedule_window` / `receipt_delta` / `consistency` 报告 dict（零 IO、零网络、无时钟、无日历查询），`per_unit` 只透传 59-J 既有字段；不新增入口脚本、不新增调度、不改 coverage 键或双白名单。

### 困难 6：臆造「今天」/合入边界/代码版本的风险
- **现象**：断点续传最易把「当前日期」当作事实、把 `head_sha` 当作代码版本证据、把「无回执」归因为调度通道缺失（E-54 同类旧错）。
- **思路**：把证据纪律固化进输入契约与状态枚举，而不是靠文档提醒。
- **办法**：`--checkpoint-date` 必须由调用方提供**已核实** `YYYY-MM-DD`，缺省或格式非法即 `checkpoint_unconfigured`；边界沿用 59-J 的 `boundary_source=caller_supplied` 且 `_parse_utc` 可解析才 `boundary_usable`；恒 `asserts_future=False` / `asserts_code_version=False` / `asserts_schedule_channel_failure=False`；`awaiting_expected_group_receipt` 明确写成「可判定的等待状态，不是调度通道缺失」，仍按 E-54 不 dispatch / 不 rerun / 不 cancel。

### 困难 7：测试先红后绿（接线守卫与实现顺序）
- **现象**：一次跑新增测试 37 项，7 项失败且全部是 `RuleWiringTests`（AGENTS / preflight / workflow / deployment / blueprint / 自检 / 学习档案尚未登记），核心逻辑 30 项全通过。
- **思路**：区分「源码行为失败」与「规则接线尚未落地」，不为了变绿去放宽断言。
- **办法**：保持守卫不放松，按接线清单逐项补齐（preflight 两个标记列表各 +1 → 101/101；workflow paths 174 → 175；deployment 第十四节追加；blueprint §45.21；AGENTS 规则段；自检段；本学习档案），最后再跑全量确认 37/37 与旧套件零回归。

### 困难 8：授权口径（全部授权 vs 部署/合并由 Owner 决策）
- **现象**：历史段有「三重肯定句 = 全部授权」的纠正补记，本轮用户又明确写「我需要部署任授权Owner决策」；若机械套用「全部授权」自行合并，会越过本轮明示边界。
- **思路**：把授权理解为**分层**——代码/文档/测试/分支/PR 的推进属既有授权；部署与合并的最终决策权本轮明确留给 Owner。`decision_ready` / caveats 是证据纪律，不是授权门槛。
- **办法**：本段只落地不需要生产授权的只读检查点，推候选分支并开 Draft PR，把「合并 / 部署 / #305 转正重编」列入 Owner 决策卡；PROGRESS 中如实写「未合并前不得写成 main 已生效」，不虚报合并回执。**后续**：用户 07:28 +08「授权你Owner」后代行完成决策卡 #1 合并（见困难 10～14 与第五节），本条为生成时的历史判断，不追溯改写。

### 困难 9：凭据与跨仓边界
- **现象**：用户以三段形式提供 GitHub PAT；私仓 `ai-cloud-workstation` 无 Actions 运行额度，且公共仓/runtime-data 按公开可读处理。
- **思路**：按 `RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001` 与 `MULTI_AI_OPINION_STORAGE_PRIVACY_001`，凭据只走环境变量、绝不落仓库文件/日志/提交；私仓只作资料权威回写。
- **办法**：拼接后的 token 写入临时目录 `gh_env.sh`（chmod 600），所有命令用 `$GITHUB_TOKEN` 引用、不回显；私仓只追加 `docs/self_learning/...-summary.md`，不宣称私仓运行/CI/验收。

### 困难 10：用户补一句「授权你Owner」后，授权边界容易两头误读
- **现象**：上一段刚写「部署/合并由 Owner 决策」，用户随后只给四个字「授权你Owner」。若当成「还要再问一次」就违背最新指令、浪费一轮；若当成「连部署、Secret、通知、交易都放开」就越权扩张生产副作用。
- **思路**：按私仓 `USER_GLOBAL_RULES.md` 「协作授权以用户最新指令为准」+ 第 26 行 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`（普通代码/文档/测试 PR，精确 HEAD CI 全绿、behind=0、可合并、无阻断 Review 时直接合并），并保留第 478 行「生产 dispatch/cron/Secret/权限/真实通知/交易/私有数据访问仍需 Owner 单独授权」。授权是**分层**的，不是布尔开关。
- **办法**：把「授权」落实为代行**决策卡 #1（合并）**这一项；#2 部署/启用触发器/生产调度变更本轮无范围、未执行；#3 #305 转正重编、#4 59-B 升格仍挂起。不二次确认、不扩张边界，同步把状态写进 PROGRESS / 蓝图 / 接口表 / 决策卡。

### 困难 11：Draft PR 不能直接合并，REST 更新 PR 又不支持 draft 字段
- **现象**：`PUT /pulls/{n}/merge` 对 Draft PR 会拒；`PATCH /pulls/{n}` 的可改字段只有 title/body/state/base/maintainer_can_modify，没有 `draft`，容易误判「当前工具没有该能力 → 必须让用户手工点」。
- **思路**：按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 先还原历史成功路径：段 73 的 PROGRESS 明写「按 Owner 全部授权转 Ready 后合并」，且 #346 是自定义标题 `Merge PR #346: ...` 的 merge commit；GitHub 的转正动作在 GraphQL `markPullRequestReadyForReview` / `gh pr ready`。
- **办法**：`GH_TOKEN` 走环境变量执行 `gh pr ready 348`，回读 `draft=False`、`head` 不变、`clean`；随后 REST 合并带 `merge_method=merge` + `commit_title`/`commit_message`（保持与段 73 一致的 merge commit 形态），不用 squash、不用本地手工 push main。

### 困难 12：其他窗口并发，合并目标与 main 可能瞬间变化
- **现象**：#347 已 READY、#305 仍 Draft，其他窗口随时可能并 main；合并前 `mergeable_state` 与 head SHA 都是瞬时快照。
- **思路**：合并条件必须绑定**精确 HEAD 与实时 base**，并在合并调用上再加一道防串改保护；合并后不把候选分支的 CI 结论冒充 main 的结论。
- **办法**：合并前回读 main `cfef0e84`、PR head `a713b012a`、compare ahead 4 / behind 0、reviews 0、精确 HEAD 两项 check SUCCESS；REST merge 带 `sha=a713b012...` 精确 HEAD 保护（head 被并发改写则合并失败而非误合）；合并后 `git fetch origin main` + `git merge --ff-only origin/main` 到 `9a1a10c`，在**合并后的 main** 上重跑全量测试与 preflight。

### 困难 13：branch protection 回读 404 容易写成「已验证 required checks」
- **现象**：`GET /branches/main/protection` 返回 404 `Branch not protected`。既不能说「权限不足查不到」，也不能说「已确认硬拦截规则」。
- **思路**：私仓规则明确「required-check/branch protection 未读取验证时标 UNKNOWN；不得因存在 workflow 就声称 merge 按钮已硬拦截」。
- **办法**：如实登记 404 / UNKNOWN；合并依据老老实实落在 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的四条件（精确 HEAD CI 全绿、behind 0、clean、无阻断 Review），不借 404 造出额外安全结论。

### 困难 14：合并成功后最容易发生「状态冒充」
- **现象**：合并 main 后，容易顺手把「CI 全绿」写成「生产已生效」、把「Owner 授权」写成「部署已完成」、把「检查点工具已合入」写成「证据链已满足 / `decision_ready=True`」。
- **思路**：沿用状态分层纪律——候选分支 → 精确 HEAD CI → 转 Ready → 合并 main → 合并后 main 复验 → 生产验收逐项独立记账；合并只改变代码所在分支，不改变任何真实回执事实。
- **办法**：合并后 main 上实测 1383 tests / preflight 101/101 / manifest 0 errors / 2 warnings / YAML 175 paths，并用真实 27 份回执按同一边界复跑入口，回读仍为 `awaiting_expected_group_receipt`、`consistent_blocked`、`decision_ready=False`、上界 0；文档统一写「未部署、未启用触发器、资金态度结论不变」，并把 main push 新触发的 `Branch quarantine eligibility audit` 标为回读时 in_progress，不冒充完成。

## 三、可复用防复发清单

1. 「继续」先跑 preflight + 实时三仓 HEAD + 开放 PR changed files，再定写入范围；PROGRESS 是倒序，最新段在**顶部**。
2. 工具作用域读不到某能力时，先按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 三分类，不得推出「能力不存在」，也不得用历史文档冒充本轮回执。
3. 新增只读层优先消费既有报告 dict，不重复解析 `ci_*.json`；注解形状抽成单一语义源函数，避免循环依赖与常量复制。
4. 任何日期/边界/代码版本必须「调用方已核实」或 UNKNOWN；有界状态枚举 + 恒假声明标志比文字提醒更可靠。
5. 共享文档单写者：改前回读远端 Blob SHA 与在途 PR 文件清单，改后回读文件与 SHA。
6. 分层标注：沙箱测试 / 真实自然回执只读观测 / 精确 HEAD CI / 合并 / 生产运行 / 真实外发互不冒充；合并决策按 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 四条件 + 精确 HEAD `sha` 保护执行，Owner 授权不扩张部署/Secret/通知/交易等生产副作用。

## 四、本段结果（分层）

- **已执行**：核心扩展、37 项新测试、8 项接线同步、真实 27 份回执只读实测、私仓经验回读。
- **测试通过**：本线全量 1383 tests OK、preflight 101/101、依赖审计零漂移、manifest 0 errors / 2 warnings（与 main 基线 `cfef0e84` 一致、均为既有 `SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW`，本段未新增）、YAML 175 paths。
- **候选 → 已合并**：分支 / Draft PR / 精确 HEAD CI → 用户「授权你Owner」后转 Ready 并合并，main `9a1a10c`（详见第五节与 PROGRESS 合并回执补记）。
- **待核验**：U19 `intraday` 组下一交易日自然回执；定时任务 `22163013` 首次运行回执；59-B 分值表设计（`decision_ready=True` 且 caveats 为空后方可提交 Owner 决策）。
- **未执行**：部署、#305 转正、dispatch/rerun/cancel、任何生产调度或通知配置变更；授权不自动扩张生产副作用。

## 五、Owner 授权代行决策与合并过程（全过程记录，2026-12-30 07:28 +08 后）

**触发**：用户一句「授权你Owner」。执行顺序按「先查规则与实时事实 → 再定授权范围 → 再执行 → 再回读 → 再同步」，全程不二次确认、不扩张边界。

| 步骤 | 动作 | 回读证据 / 结果 |
|---|---|---|
| 1 | 回读私仓 `USER_GLOBAL_RULES.md`（第 26 行 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001`、第 47 行「不得从沉默推断新权限」、第 349 行「协作授权以用户最新指令为准」、第 478 行生产副作用独立授权） | 授权范围收敛为「代行合并决策」 |
| 2 | 实时核查 PR #348 / main / 开放 PR / 精确 HEAD check-runs / compare / reviews / branch protection | `clean`、head `a713b012a`、2 项 check SUCCESS、ahead 4 / behind 0、reviews 0、protection 404（`Branch not protected`，required-check 硬拦截 UNKNOWN） |
| 3 | `gh pr ready 348` | `draft=False`，head 不变，`clean` |
| 4 | REST 合并（`merge_method=merge`，`sha` 精确 HEAD 保护，自定义 `commit_title`/`commit_message`） | `merged=True`、`merged_at=2026-12-29T23:29:54Z`、merge commit / main `9a1a10cd4c57b0f21aae83e5f9cbab562770b7e9`（parents `cfef0e84c` + `a713b012a`） |
| 5 | 切到合并后 main 复验 | 1383 tests OK、preflight 101/101、manifest 0 errors / 2 warnings（与基线一致）、YAML 175 paths、依赖审计 31 units |
| 6 | 真实 27 份回执只读实测（同一 `--post-merge-since` + `--checkpoint-date 2026-12-30`） | `awaiting_expected_group_receipt` / `consistent_blocked` / `decision_ready=False` / caveats 非空 / 上界 0；合并未改变证据链结论 |
| 7 | 每做一段即同步 | PROGRESS 第七十四段合并回执、§45.21 新增「合并回执」行与合并补记、deployment 第十四节接口表、审计报告决策卡 #1 与第八节、本档案困难 10～14、私仓学习摘要补记 |

**分层结论**：合并决策已执行并回读；合并后 main 复验通过；**部署 / 生产运行 / 自然 schedule 回执 / 真实行情验收均未执行或仍待核验**；`Branch quarantine eligibility audit` Run `52637209413` 在回读时 in_progress，`Pull request branch freshness` Run `52637154450` SUCCESS，不把在途检查写成完成。**下一检查点**：U19 `intraday` 组下一交易日自然回执到达后，重新导出 runtime-data 并按同一边界 + 新 `--checkpoint-date` 复跑，再核对 59-B 证据前提；定时任务首次运行回执仍在本会话工具作用域外，如实 UNKNOWN、不 `run_now`。
