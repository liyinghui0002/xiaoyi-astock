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
- **办法**：本段只落地不需要生产授权的只读检查点，推候选分支并开 Draft PR，把「合并 / 部署 / #305 转正重编」列入 Owner 决策卡；PROGRESS 中如实写「未合并前不得写成 main 已生效」，不虚报合并回执。

### 困难 9：凭据与跨仓边界
- **现象**：用户以三段形式提供 GitHub PAT；私仓 `ai-cloud-workstation` 无 Actions 运行额度，且公共仓/runtime-data 按公开可读处理。
- **思路**：按 `RUNTIME_DATA_PUBLIC_TEXT_BOUNDARY_001` 与 `MULTI_AI_OPINION_STORAGE_PRIVACY_001`，凭据只走环境变量、绝不落仓库文件/日志/提交；私仓只作资料权威回写。
- **办法**：拼接后的 token 写入临时目录 `gh_env.sh`（chmod 600），所有命令用 `$GITHUB_TOKEN` 引用、不回显；私仓只追加 `docs/self_learning/...-summary.md`，不宣称私仓运行/CI/验收。

## 三、可复用防复发清单

1. 「继续」先跑 preflight + 实时三仓 HEAD + 开放 PR changed files，再定写入范围；PROGRESS 是倒序，最新段在**顶部**。
2. 工具作用域读不到某能力时，先按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 三分类，不得推出「能力不存在」，也不得用历史文档冒充本轮回执。
3. 新增只读层优先消费既有报告 dict，不重复解析 `ci_*.json`；注解形状抽成单一语义源函数，避免循环依赖与常量复制。
4. 任何日期/边界/代码版本必须「调用方已核实」或 UNKNOWN；有界状态枚举 + 恒假声明标志比文字提醒更可靠。
5. 共享文档单写者：改前回读远端 Blob SHA 与在途 PR 文件清单，改后回读文件与 SHA。
6. 分层标注：沙箱测试 / 真实自然回执只读观测 / 精确 HEAD CI / 合并 / 生产运行 / 真实外发互不冒充；合并决策按本轮 Owner 决策卡处理。

## 四、本段结果（分层）

- **已执行**：核心扩展、37 项新测试、8 项接线同步、真实 27 份回执只读实测、私仓经验回读。
- **测试通过**：本线全量 1383 tests OK、preflight 101/101、依赖审计零漂移、manifest 0 errors / 2 warnings（与 main 基线 `cfef0e84` 一致、均为既有 `SCHEDULE_MAP_CRON_NOT_IN_WORKFLOW`，本段未新增）、YAML 175 paths。
- **候选**：分支 / Draft PR / 精确 HEAD CI（见 PROGRESS 段 74 PR 回执补记）。
- **待核验**：U19 `intraday` 组下一交易日自然回执；定时任务 `22163013` 首次运行回执；59-B 分值表设计（`decision_ready=True` 且 caveats 为空后方可提交 Owner 决策）。
- **未执行**：合并、部署、#305 转正、dispatch/rerun/cancel、任何生产调度或通知配置变更。
