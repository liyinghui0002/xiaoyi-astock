# 自我学习箱｜通知回执状态分层与跨仓脱敏摘要对账（段 75，2026-12-30）

**规则**：`NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001`｜**唯一入口**：扩展 `ci/notification_outbox_audit.py`（不新增独立脚本）
**断点基线**：主仓 main `d548f5cf8bd`（段 74 合并回执同步）、runtime-data `b9547da` 无新增、云仓 main `31e305f`（07:49 +08 新治理提交）、开放 PR 14 个。

## 一、本轮起点与断点续传核对顺序

1. 实时回读三仓 main / runtime-data / 开放 PR / Actions runs / 精确 HEAD 检查，不沿用上一轮快照。
2. 回读 PROGRESS 顶部第七十四段、§45.21、缺口报告决策卡与自我学习箱档案，确定「下一段该做什么」。
3. 核查段号竞争与共享文档冲突（#350 U30 线 changed files、#305 Draft 改 PROGRESS/blueprint）。
4. 回读私仓 `ERROR_BOX.md` / `SUCCESS_CASES.md` / `USER_GLOBAL_RULES.md` 的可复用经验。
5. 功能级对账：云仓新治理能力 vs 公共仓唯一只读入口，确认真实缺口后再动手。

## 二、遇到的困难、解决思路与解决办法（逐条）

### 困难 1：断点续传的「计划下一段」前提尚未满足
- **现象**：上一轮报告把段 75 定为「下一交易日 `intraday` 回执到达后的证据链复核」，本轮实时核查 runtime-data 仍 `b9547da`（22:27:58Z）无新增；定时任务 `22163013` 定于 08:30 +08，当前 08:09 未到点。
- **思路**：按 `SYSTEM_LIVENESS_NONBLOCKING_001`，等待项只冻结其直接依赖，继续所有无依赖、已授权、安全可做的任务；不靠轮询或臆造证据制造「推进」。
- **办法**：把「`intraday` 回执复核」「首次运行回执」登记为下一检查点并如实标 UNKNOWN，转而在云仓新治理能力落地这一真实新事实里找可立即落地的只读缺口。

### 困难 2：云仓新增能力与公共仓入口脱节，容易重造第二个观测器
- **现象**：云仓 `31e305f` 新增 `collectNotificationReceipts`（脱敏 30 天摘要、`NOTIFICATION_STATUSES` 有界集合、明确 `provider acceptance is not proof of device receipt`），公共仓 `ci/notification_outbox_audit.py` 只做计数分布。直觉反应是「公共仓也写一个扫描器」。
- **思路**：按 `RULE_TO_CALLSITE_CLOSURE_001` 与 V2 防重复开发，先做功能级对账：云仓做的是治理侧脱敏汇总，公共仓已有唯一只读审计入口；缺的是**状态分层契约与跨仓对账**，不是第二套解析。
- **办法**：只扩展 `ci/notification_outbox_audit.py`，新增 `delivery_layering_attribution` 纯内容判定（消费已生成 report dict），不重新解析 `*.json`、不联网取云仓摘要、不新建脚本。

### 困难 3：`accepted` 被误读成「设备已送达」
- **现象**：真实 7 条 outbox 回执中 5 条 `final_status=accepted`（attempts 带 provider 接受标记），2 条 `final_status=stale`（`attempts=0`）。只读计数分布时很容易写「已送达 5 条」。
- **思路**：沿用 `NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001` 与 `U27_REPORT_WINDOW_DELIVERY_001` 的证据层级：生成 / 入队 / provider accepted / 设备实际收到分别记账；公共仓 outbox 契约中**没有**设备送达证据字段，所以任何状态都不能推断送达。
- **办法**：bounded 五态里显式命名 `provider_accepted_without_device_proof` / `provider_accepted_with_stale`，恒 `device_delivery_proven=False` / `provider_acceptance_is_device_delivery=False` / `device_delivery_evidence_fields=[]`，并在 `next_check_hint` 写「provider 接受不等于设备收到；设备送达须有独立证据」。

### 困难 4：跨仓对账容易变成「自行 fetch 云仓」或「臆造摘要」
- **现象**：云仓 `governance/operational-activity.json` 由脚本运行时生成，仓库内当前不存在该文件；若入口自己去 GitHub 拉取，就违反只读/零网络纪律，也没有凭据边界依据。
- **思路**：沿用段 74 `--checkpoint-date` / 59-J `--run-manifest` 范式——**调用方显式提供已核实事实**，缺省即 bounded `unknown` 类状态，不猜、不拉、不推断。
- **办法**：CLI 增 `--governance-summary`，只接受调用方提供的脱敏摘要 JSON；缺省 `summary_not_supplied`，文件不可读/JSON 坏/缺必需键/类型不合法即 `summary_shape_invalid`，`complete` 非 True 即 `summary_incomplete`（fail closed）；真实实测只登记 `summary_not_supplied`，fixture 演练明确标 SIMULATION_ONLY。

### 困难 5：摘要文件放在 `--dir` 内被误读成回执（测试先红后绿发现的真实坑）
- **现象**：CLI 测试把 `gov.json`（云仓摘要 fixture）与 `a.json`（回执）放同一临时目录，`load_messages` 按 `*.json` glob 把摘要也读入，`day` 缺省落 `unknown`，`totals.messages` 由 1 变 2，`counts_aligned` 变 `counts_mismatch(['records_in_window'])`。
- **思路**：不能靠「摘要形状不像回执」做运行时猜测（会改变 `audit()` 既有语义）；应在**加载层**用显式排除，且不影响单参数旧调用。
- **办法**：`load_messages(directory, exclude_names=None)` 增可选参数；`main()` 在 `--governance-summary` 与 `--dir` 同目录时传入 `{summary_path.name}` 排除；新增 2 项回归（加载层排除 + CLI 不产生 `unknown` 桶）。这是「不放宽断言、修真实边界」而非改测试期望。

### 困难 6：窗口语义不等价会造成假「计数不一致」
- **现象**：公共仓 `--days N` 是「按 day 键排序取末 N 个」且 `audit()` 的 `totals` 是**全量**（`days` 只过滤 `by_day`）；云仓 `window_days` 是日历窗口（按 `created_at` 过滤 30 天）。直接拿 `totals.messages` 与 `records_in_window` 比会产生假 mismatch。
- **思路**：对账必须对齐**同一范围同一聚合口径**，且语义不等价时宁可标「范围不匹配」也不误报不一致。
- **办法**：对账统一按 `by_day` 聚合（受 `--days` 过滤）；仅当 `days == window_days` 时比对 `records_in_window` / `accepted` / `stale` 并列出 `mismatch_keys`，否则 `window_scope_mismatch`；`counts_aligned` 明确写为「指示性计数一致」，不是送达证明或验收。

### 困难 7：扩展入口时旧输出契约极易被破坏
- **现象**：`audit()` 已有 10 键输出、`tests/test_notification_outbox_audit.py` 6 项守卫（含「不输出正文内容」「零网络导入」）；新增分层字段若无条件追加，会让旧调用方与既有测试语义漂移。
- **思路**：沿用段 74 `consistency_check` 第 7 可选参数范式——新能力走**可选参数 + 条件字段**。
- **办法**：`audit(..., *, governance_summary=None)` 仅在该参数非 None 时追加 `delivery_layering`；新增 3 项旧契约守卫（键集合逐字不变、除新字段外 dict 相等、分层输出仍不泄漏正文/标题）；`attribution` 不修改入参（深拷贝对比守卫）。

### 困难 8：其他窗口并发写共享文档
- **现象**：#350（U30 线 READY）持续 push，#305（Draft）改 PROGRESS.md 与 docs/blueprint.md，Actions 里 `Branch quarantine eligibility audit` 反复触发。
- **思路**：按 `REPOSITORY_FRESHNESS_AND_STALE_BASE_001` 与单写者纪律，改前回读 changed files 与远端 SHA，只做段级追加、不覆盖他人内容；合并前再 compare / behind 0 / 精确 HEAD CI。
- **办法**：核 #350 的 10 个文件均为 U30 相关、#305 仅两个共享文档且本段只在顶部/末尾追加；写前写后回读文件与 SHA；合并调用带 `sha` 精确 HEAD 保护。

### 困难 9：定时任务与工具作用域边界
- **现象**：08:30 +08 的 `22163013` 首次运行回执尚未到达；本会话 `automation_get` / `automation_list` 曾返回 not_found / 0 条，容易把「工具作用域读不到」写成「任务不存在/失败」。
- **思路**：按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 三分类，工具作用域差异 ≠ 能力不存在；状态分层纪律要求无回执即 `SCHEDULE_EVENT_NOT_OBSERVED` / UNKNOWN。
- **办法**：如实标 UNKNOWN、不 `run_now`、不 dispatch/rerun/cancel，把「首次运行回执到达后回读 `daily_feedback/<日期>.md`、`index.jsonl` 与云仓 SHA」写入下一检查点。

### 困难 10：凭据与跨仓边界
- **现象**：GitHub PAT 以分段形式提供；公共仓与 runtime-data 按公开可读处理，私仓无 Actions 额度。
- **思路**：凭据只走环境变量、绝不落仓库文件/日志/提交；私仓只作资料权威回写，不宣称私仓运行或 CI 验收。
- **办法**：token 只在临时目录 `gh_env.sh`（600）与 `$GITHUB_TOKEN` 引用，命令不回显；云仓摘要内容只读元数据，不含 message_id / 收件人 / 正文 / 凭据；私仓只追加 `...-summary.md`。

## 三、可复用防复发清单

1. 「继续」先跑实时三仓 HEAD + 开放 PR changed files + preflight，再定写入范围；PROGRESS 倒序、最新段在顶部。
2. 计划中的下一段若证据前提未到达，不轮询、不臆造：登记检查点并切换到无依赖的已授权工作。
3. 跨仓新能力落地后先做功能级对账，扩展唯一入口而不是新建平行观测器；新层只消费已生成报告 dict。
4. 任何「接受/成功/完成」类回执状态都要显式区分端到端送达，恒假声明标志比文字提醒更可靠。
5. 调用方显式提供的事实才用于对账；缺省/非法/不完整一律 bounded fail-closed，不自行 fetch。
6. 对账前先对齐范围与聚合口径；语义不等价标范围不匹配，不误报不一致。
7. 扩展既有入口用可选参数 + 条件字段，旧契约逐字不变须有专门守卫。
8. 分层记账：沙箱测试 / 真实元数据只读观测 / 精确 HEAD CI / 合并 / 生产运行 / 设备送达互不冒充。

## 四、本段结果（分层）

- **已执行**：核心扩展、52 项新测试（8 项接线守卫先红后绿）、8 项接线同步、真实 7 条 outbox 回执只读实测、私仓经验回读。
- **测试通过**：52 项新测试 + 既有 outbox 6 项；全量单测、preflight 105/105、YAML 176 paths、manifest 与依赖审计见 PROGRESS 第七十五段。
- **候选**：分支 / Draft PR / 精确 HEAD CI（合并回执在 PROGRESS「段 75 PR 回执补记」按实际到达登记）。
- **待核验**：U19 `intraday` 组下一交易日自然回执；定时任务 `22163013` 首次运行回执；云仓 `governance/operational-activity.json` 实际产物（本轮仓库内无，故真实对账为 `summary_not_supplied`）。
- **未执行**：部署、启用触发器、真实通知发送、#305 转正、dispatch/rerun/cancel、任何生产调度或渠道凭据变更。
