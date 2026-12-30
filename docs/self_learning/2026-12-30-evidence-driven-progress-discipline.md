# EVIDENCE_DRIVEN_PROGRESS_001｜证据驱动推进与反空转纪律

日期：2026-12-30  
适用范围：U30、U27通知/微信推送、xiaoyi-astock所有项目任务及跨窗口/跨AI协作。

## 经验根因

项目推进表面上持续讨论，但没有形成可验证的新证据，容易陷入同一根因反复分析、等待PR/回执期间整体停摆、把历史快照当当前状态，以及把代码测试通过误报为生产/设备端完成。跨聊天窗口还存在平台边界：一个窗口不能由另一个窗口的普通对话直接远程唤醒。

## 永久纪律

1. 每轮先读权威启动入口、规则、PROGRESS、ERRORS、蓝图、部署、任务/认领、开放PR/分支/HEAD/CI/回执；历史记忆只作导航。
2. 功能级去重，复用已存在实现；状态分为已验证可复用、已实现待接线、已实现待验证、当前缺失、已废弃/替代。
3. 同一根因连续两轮无新证据，必须停止原样重复，切换到独立验证、调用链、替代工具/来源或隔离复现。
4. 只等待硬依赖；其他独立任务继续。每个等待项记录阻塞证据、责任依赖、下一检查条件。
5. 其他窗口/AI仅在有真实心跳、提交、日志或明确started/accepted回执时标记进行中。不能远程唤醒时如实说明，并给出可直接粘贴的接续指令。
6. 每轮至少留下实际修改、测试/审计、远端回读、明确阻塞证据或路线调整；没有变化必须说明原因和下一检查条件。
7. 严格区分已检查、已修改、精确HEAD测试、已提交、已合并、已部署/调度、自然运行、生产运行、真实设备收件。CI绿不等于生产；provider accepted不等于手机收到。
8. 修改前后核对HEAD、Blob、diff、PR/分支依赖和协作者写入；共享文件单写者，main推进后刷新并重测最终HEAD。
9. 不因持续推进授权而越权更改生产workflow、cron、Runner权限、Secret、运行数据、通知或交易；生产副作用须单独授权。
10. 新问题按总结→立规→权威文档→启动/检查入口→负向测试/回读验证闭环。

## 当前两条工作线接续边界

- U30：业务主仓为 `liyinghui0002/xiaoyi-astock`。本轮远端可见PR #365是P6文档同步候选，P6隔离mode=test smoke已有PR #364合并记录；P5仍依赖共享PIT能力的选择性整合，不能整支合并陈旧PR #38。U30仍未注册、未调度、未生产运行。下一轮先回读main最新SHA、PR #365及其review/CI，然后按P5依赖拆分并推进无依赖项。
- 微信推送：U27报告窗口修复PR #341已合并，但真实自然schedule、provider通道接受和手机设备收件必须分层核验。14:35触发、U27生成、outbox入队、worker处理、provider响应、设备收件逐层追踪；不读取/输出Secret，不在未获单独授权时启用真实发送或改生产cron。
- 两条工作线可并行，但共享文件按单写者/依赖顺序整合；一个工作线等待不阻塞另一条。

## 验收

- 本规则已加入 `AGENTS.md` 与 `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md`。
- 本地只读启动门 `ci/xiaoyi_full_mode_preflight.py` 要求两处权威入口都含本规则标记，并由 `tests/test_xiaoyi_full_mode_preflight.py` 负向测试守卫。
- preflight通过只证明规则入口存在，不证明GitHub远端、生产调度或设备送达。
- 本文件为经验档案；合并/测试/生产状态以后续精确HEAD回读为准。

## 2026-12-30 接线回归复盘：权威规则存在不等于启动门检查到位

- PR #369 的首轮精确 HEAD CI（Run `52658382593`，Job `162960287446`）中，Preflight 通过，但完整测试 `1863` 项出现 1 项失败：`test_fails_when_evidence_driven_progress_rule_is_missing` 的 selfcheck 子用例未能在删除标记后触发 fail。
- 根因不是规则正文缺失，而是 `ci/xiaoyi_full_mode_preflight.py::REQUIRED_MARKERS` 只要求 `AGENTS.md` 有 `EVIDENCE_DRIVEN_PROGRESS_001`，却没有把同一标记列入 `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 的必需标记清单。负向测试因此正确暴露了「文档写了规则，但机器启动门没有验证该入口」的接线缺口。
- 修复：将该标记加入 selfcheck 对应的 `REQUIRED_MARKERS` 元组；提交 `58fe28984ddadb9f8b497f93b03b04de64b82f7e`，文件 Blob `d4c82075c6d61be1a4b9de723f750a542ecfdeda`。已回读确认 AGENTS 与 selfcheck 两个独立入口均被要求检查。
- 验证边界：修复提交之后尚未观察到新 Actions 运行；因此只标记为「修复已提交并回读」，不能标记测试通过。必须等待精确 HEAD 新 CI，再核对负向用例和全套测试。
- 防复发：新增规则时，不能只在正文/AGENTS 写入；必须同步更新启动自检正文、Preflight 对应文件的 marker allowlist、每个入口的删除负向测试、workflow path filter，并检查精确 HEAD 的 Actions Job 日志。

## 通用 AI 入口与学习档案 CI 覆盖补强

- 发现单靠 `AGENTS.md` 不能保证所有宿主/普通聊天型 AI 都会自动读取；通用 AI 可能先读 README，也可能没有仓库自动上下文。
- 在 `README.md` 增加「所有 AI 的强制接手入口」，明确先读 AGENTS 与启动自检、运行只读 Preflight，再核验当前 GitHub/CI/运行回执；并明确无仓库访问的聊天窗口不会自动继承规则，必须由宿主项目指令或用户提供入口文本。
- Preflight 将 README 入口纳入必需文件与规则标记检查；负向测试覆盖 README、AGENTS、自检文档三个入口，删除任一入口标记都必须失败。
- 将本学习档案本身纳入 Preflight 必需文件，并将其路径加入 `.github/workflows/test-pre-layout.yml` 的 PR paths；同步在 `tests/test_workflow_test_mode_isolation.py` 校验该触发路径，避免今后只改纪律档案却不触发 CI。
- 边界：README/AGENTS/启动自检/Preflight 是仓库可控入口；不能强制外部封闭聊天产品自动读取仓库。任何宿主未配置项目指令或未提供仓库文件时，必须显式提示并请求提供入口，不得虚称自动执行。

## 旧规则接线测试的范围假设修正

- 将 README 和专项学习档案加入 Preflight 后，CI 暴露 `tests/test_multi_ai_daily_feedback.py::RuleWiringTests.test_preflight_required_markers` 将 `MULTI_AI_DAILY_FEEDBACK_001` 错误要求在 `REQUIRED_MARKERS` 的**每一个文件**出现。
- 根因：旧测试把「规则必须在其权威文件中」错误扩大为「所有后来加入 Preflight 的文件都必须重复包含该规则标记」；README 的通用入口和证据驱动档案不应伪装成多 AI 反馈规则正文。
- 修复：测试只对多 AI 反馈规则的两个权威文件（`AGENTS.md` 与启动自检）断言该 marker；证据驱动规则的 README/AGENTS/selfcheck 三入口覆盖由 `test_xiaoyi_full_mode_preflight.py` 独立负向测试验证。没有删除任何规则检查。
- 首轮触发该缺陷的 CI：Run `52659625208` / Job `162964390781`，1863 tests / 1 failure。修复后必须以新精确 HEAD 重跑全套测试，未跑前不得宣称通过。



## 2026-12-30 接线回归复盘：规则ID动态对账暴露必需标记漏登记

- PR #370 首轮精确 HEAD `5b0e3b0b14c4742264ea3f19dab1c7009563d659` 的 Full-mode CI Run `52660928423` / Job `162968794369` 在 Preflight 步骤失败；后续单测步骤被跳过，不能将其记作测试失败或通过。
- 原始日志显示 `missing_rule_markers` 仅有 `ci/xiaoyi_full_mode_preflight.py` 缺少 `XIAOYI_FULL_MODE_PREFLIGHT_001`。根因：人工比对只确认该ID字符串存在于Preflight源码，没有核对它是否确实位于 `REQUIRED_MARKERS["AGENTS.md"]` 元组中；动态校验正确拒绝了这个“正文存在但未登记”的情况。
- 修复：把 `XIAOYI_FULL_MODE_PREFLIGHT_001` 补入AGENTS必需标记元组；保留动态集合对账，不降低校验范围。以新精确HEAD重新触发完整CI后再判定结果。
- 防复发：审查规则接线时必须检查实际数据结构/注册表成员关系，不能只用全文字符串搜索；Preflight失败输出必须记录缺失文件与规则ID，失败时后续测试跳过应标记NOT_RUN。

## 2026-12-30 接线回归复盘：自检正文与自检标记注册表也必须一致

- PR #370 第二轮精确 HEAD `6e04014ba5de710043d046dc3e3709ec6408ac2e` 的 Run `52661054951` / Job `162969218744`：Preflight成功，单测运行1864项后1项失败；失败仅为 `test_passes_when_required_rules_and_files_are_present`，不是业务单元测试。
- 根因：动态规则ID对账已要求AGENTS规则ID出现在启动自检正文，但测试夹具只按 `REQUIRED_MARKERS` 构造自检文件；其中 `CROSS_SYSTEM_LOG_RECONCILIATION_001`、`WORKFLOW_PATH_FILTER_MATCH_001`、`MULTI_AI_STRUCTURED_LEDGER_001`、`ONE_TIME_BRANCH_QUARANTINE_001` 虽已在自检正文，却未列入自检对应的必需标记元组。
- 修复：把上述四个ID补入启动自检的 `REQUIRED_MARKERS`；动态Preflight同时检查AGENTS正文ID集合、启动自检正文、AGENTS标记元组和启动自检标记元组；负向测试新增对缺少自检注册表的断言。
- 防复发：规则ID接线验收对象是四项集合一致，而非全文grep命中：AGENTS正文、启动自检正文、AGENTS必需标记注册表、启动自检必需标记注册表。
- 并发复核：PR #372 在本轮进行期间已合并，main前进到 `e42b5d4bcd76f0c77a0e3f4528b4fbdfdcb39d41`，新增第40个稳定规则ID。旧分支因此落后2个提交；本次移植必须以新main为基线，并保留PR #372的来源声明相容对账规则与两个注册标记，不得覆盖协作者成果。


## 2026-12-30 接线回归复盘：负向测试夹具写入了字面量转义

- 最新main重建后的PR #373首轮 Full-mode Run `52662766289` / Job `162974946691`：Preflight通过，测试阶段1项失败。
- 根因：`test_fails_when_new_agents_rule_id_is_not_wired_to_selfcheck_and_preflight` 的fixture使用了字面量 `\\n`（反斜杠+n），而不是实际换行；新增ID前一个字符仍是单词字符，正则边界不成立，测试未真正把规则ID作为独立token追加到AGENTS。
- 修复：测试字符串改为实际换行符 `\n`；保留动态四集合检查和三项缺失断言，不放宽生产代码校验。
- 防复发：负向测试必须确认注入的规则ID能被同一提取器识别；不能只断言测试返回fail，也要断言缺失位置与marker准确。


## 2026-12-30 流程复盘：PR head在Freshness事件运行中继续前进

- PR #374 Freshness Run `52663491752` / Job `162977324603` 在“Verify the triggering PR base and head”步骤失败；原始日志明确`head_sha_from_event=eec7a2abfb108e1e4f557a4a1dcd97537e83a921`，而workflow checkout时远端head已前进到`4fac7b3b5fd91e01cec9775b6c0d676a46e4e297`，原因`pull_request_head_advanced_since_workflow_event`。
- 同一提交的Full-mode测试Run `52663491780` 成功；该Freshness失败不是源码或测试失败，而是我们在旧Freshness事件尚未结束时继续向PR分支追加提交，触发了预期的防陈旧保护。
- 修复/处置：停止对PR #374继续写入，等待最终HEAD `1c4799c8b7a56c7590ad7545ed95711a08c27c6a` 对应的新Freshness与Full-mode Run完成；只有二者均按同一HEAD成功，才能Ready/验收。
- 防复发：每个PR分支最后一次写入后，冻结该分支直到该HEAD的Full-mode与Freshness事件完成；若仍需写入，旧Run只能标记为HEAD_STALE，不可作为当前验证；最后一次写入后必须等待新Run并核对`head_sha_from_event == PR.head_sha == checkout HEAD`。
