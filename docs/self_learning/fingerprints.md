# 错误指纹字典与复发治理

> 规则状态：PR #235/#236/#237/#238已合并main；main有55 entries / 55 unique IDs / 73个E标题块。E-162已接入文档权威索引、显式manifest allowlist、只读分支审计workflow和正反测试。main-push审计Runs `52195741780`、`52196473951`、`52197195574`均SUCCESS；PR #239最终HEAD PR事件触发audit Run `52198367777` / Job `161414153538` SUCCESS，10条候选全部eligible且无ref写入。
> 适用范围：xiaoyi-astock 的 ERRORS.md、自学习复盘、云仓 outcomes ledger 和周报候选。
> 当前主线快照（PR #238合并后）：xiaoyi-astock/main 9633386a98e8c5121b78603ca9156b46e121cd95；ERRORS.md Blob 27649f0d94cb18d3d45bd9c32295a09961e2cf55；machine-readable map Blob 308385b2921a0125a137ecea4c829b03092b6688。
> 本候选分支快照（E-163/E-164）：ERRORS.md Blob 59cb8c80f59ea91622624c721b06d4e307fe3a58；machine-readable map Blob 见提交回读；source_head_sha绑定到本候选分支ERRORS更新提交 06dfe3c7648bd2438d16004142bd9935a773fcff。inventory更新为 75 heading blocks / 57 unique E IDs。

## 1. 计数口径纠偏

本轮直接读取当前main的 ERRORS.md，并统计所有级别的E编号标题（`##`与`###`）后，解析得到：

- 标题块：73 个（仅统计校验器定义的二至四级E编号标题）。
- 不同 E 编号：55 个。
- 重复出现的编号：E-37(2)、E-38(2)、E-39(2)、E-40(2)、E-45(2)、E-52(2)、E-54(2)、E-55(2)、E-57(4)、E-110(2)、E-114(2)、E-159(2)、E-160(5)。
- 因此，标题块数、唯一错误事件数和历史补充段落数不能混为一谈。此前“62条”的表述不符合本次回读快照；历史文档中的原始统计保留为历史记录，不覆盖改写。

## 2. 字段规范

每个新建的 E 事件至少记录：

- `fingerprint`：稳定、机器可聚合的蛇形命名错误类别；未知时用 `unclassified`，不得猜测。
- `first_seen_at` / `last_seen_at`：首次和最近发生时间（带时区）。
- `recurrence_count`：有证据的发生次数；不确定时为 `null`，不能把日志行数直接当复发次数。
- `root_cause_status`：`confirmed` / `probable` / `unknown`。
- `regression_test`：实际存在且可定位的测试名；尚无测试时写 `pending` 并登记补测任务。
- `run_id`、`job_id`、`head_sha`、`fact_date`：适用时填写；缺失写 `UNKNOWN`，不得用当前Run/日期代填历史值。
- `next_check_at`：下次复核时间或触发条件；不能只写“持续观察”。

同一个 E 编号可以有后续补充段落，但补充必须引用原始 E 编号，不得被计作新事件。不同根因不得仅因症状相似而合并。

## 3. 指纹字典

| fingerprint | 定义与典型症状 | 必须覆盖的回归场景 |
|---|---|---|
| `assertion_contract_mismatch` | 实现、接口契约、输出箱或测试断言不一致；如 partial/success、pending字段缺失。 | 正常、空、partial、insufficient_data、异常返回路径均验证契约。 |
| `missing_import_or_fixture` | 测试缺少import、setUp/fixture或测试方法归属错误。 | 测试模块可导入；fixture初始化和tearDown覆盖。 |
| `duplicate_execution` | schedule、watchdog或人工补跑对同一业务键重复执行。 | 同键成功只执行一次；运行中不重复；失败可安全补跑。 |
| `external_source_unclassified` | 网络/超时/单源不可达被错误升级为整体代码失败。 | 单源失败隔离为partial/isolated；契约或代码错误仍失败。 |
| `stale_status_doc` | 手写状态表、聊天摘要或旧快照覆盖当前事实。 | 状态生成绑定main/PR/runtime快照及as_of；过期时明确stale。 |
| `stale_branch_or_document_used_as_current` | 已被替代的旧分支/文档因仍可读取或状态措辞陈旧，被误当成当前实现/进度。 | 逐项核对main Blob/patch、开放PR依赖和调用关系；只有完整迁移且无依赖才隔离；50天无使用才删除。 |
| `superseded_pr_duplication` | 旧父线或已被新PR替代的实现再次开发/合并。 | 合并前检查目标行为、Blob、父线、测试和superseded关系。 |
| `stale_input_unlabeled` | 旧日期/旧版本输入被当作当前数据消费。 | 过期事实必须标stale_input并从当前结论隔离。 |
| `receipt_semantics` | 重复回执、later failure被旧success遮蔽、回执缺少来源绑定。 | success→failure、重复attempt、缺run_id/head_sha/fact_date场景。 |
| `client_channel_false_negative` | 单一客户端/连接器通道401/404被误判为仓库不可用或无权限。 | 单通道失败后按授权替代通道复核；不输出凭据。 |
| `stale_evidence_sha_mismatch` | 旧HEAD的CI/回执被用作新HEAD验收证据。 | 测试SHA与PR当前HEAD不一致时必须标stale_evidence。 |
| `exact_head_assertion_drift` | checkout SHA、断言SHA、摘要SHA只更新部分位置。 | 全文件检索旧SHA归零，并验证所有目标SHA一致。 |
| `runtime_readiness_mismatch` | 审计/单测通过被误当成真实运行就绪。 | ready_for_runtime必须由新鲜业务回执、窗口、基线和覆盖共同决定。 |
| `unknown_value_coercion` | 空字符串、None、UNKNOWN被错误转换为0或有效值。 | 0、空字符串、None、非法值分别断言，保持原始值类型。 |
| `unsafe_artifact_redaction` | 原始异常正文、URL query、路径或敏感嵌套字段进入公开artifact。 | 字段白名单、敏感值净化、公开快照不得含raw异常正文。 |
| `schedule_entrypoint_drift` | 单元已注册/测试通过，但schedule、watchdog或dispatch入口缺失/不一致。 | registry、GROUPS、SCHEDULE_MAP、workflow和watchdog契约一致。 |
| `payload_count_field_type_mismatch` | 池payload把计数型字段（confirmed=16等int）发布为与列表语义冲突的键，消费方按序列len()/迭代即崩溃。 | 消费方对发布方字段先做isinstance序列防御；计数型字段命名带_count后缀。 |
| `shared_file_write_collision` | 多分支并发写PROGRESS/ERRORS/蓝图等共享文件。 | 单写者、写前Blob SHA、写后回读；冲突时重读而非覆盖。 |
| `pit_temporal_boundary_error` | source_available_at、collected_at、as_of或事实日期混用。 | 日期型/时间型/缺失时间分别处理；未来事实不得进入历史截面。 |
| `provider_switch_semantics` | 供应商切换后旧来源的首次观察时间被继承到新来源，混淆来源可用时间。 | provider identity must be part of first-observation key; same-source refresh preserves, source switch resets. |
| `freshness_sla_assumed_without_provider_evidence` | 把最新已完成交易日直接等同于供应商已发布，未核验来源发布时间截止点就判 stale。 | 无已核验供应商/端点/交易日截止点时保持 awaiting_source_publication；只有越过明确截止点才判 stale。 |
| `provider_identity_provenance_mismatch` | 供应商切换后仍继承其他供应商的 first_observed_at/source_available_at，污染来源可用时间与PIT证据。 | 首次观察按 (symbol, vendor, data_date) 隔离；仅同源刷新继承，切源重新建立观察时间。 |
| `coverage_scope_mismatch` | 局部样本/有限分页/部分市场覆盖被描述为全量。 | 明确分母、扫描范围、分页终止和coverage；未证明时不得称全量。 |
| `event_ordering_assumption` | 聚合逻辑依赖JSONL物理行顺序，而不是业务时间戳/版本选择最新事件。 | 对乱序、重复、同秒不同版本事件按业务时间和版本比较，不依赖文件顺序。 |
| `runtime_state_persistence_gap` | 正式状态文件或历史回执未纳入runtime-data白名单/保留窗口，跨workflow/跨日证据丢失。 | 按文件白名单和交易日滚动窗口测试真实stage/save/readback；测试数据和U08私有目录排除。 |
| `state_mode_isolation_violation` | 非法/未支持mode可触达生产状态库、锁或写路径，破坏test/normal隔离。 | mode必须在创建目录、SQLite或lock之前校验；非法mode fail-closed。 |
| `scheduler_platform_delivery_loss` | workflow配置正确但平台schedule事件延迟/丢弃，且单一watchdog schedule也可能同时丢失。 | 记录计划时点与实际事件；设计多次兑底/可观察回执；外部触发器须单独授权。 |
| `data_source_contract_unverified` | 数据集许可、schema、字段单位/语义、证券范围或覆盖未完成独立验收。 | 页面/卡片不等于文件验收；核对底层授权、manifest、SHA、schema、单位、universe和样本。 |
| `tool_capability_mismatch` | 当前工具/连接器/执行环境无法完成所需文件或二进制操作；不能据单一通道失败推断仓库不存在或无权限。 | 区分来源存在、元数据可读、文件可下载、SHA可复算；需要扫码时仅请求用户主动授权。 |
| `workflow_path_filter_mismatch` | Actions `paths`/`paths-ignore` glob未命中真实tracked文件名，导致workflow未被触发。 | 对照真实路径；单文件用精确路径；添加过滤器回归测试并核验push Run。 |
| `stale_event_base_sha_false_rejection` | PR事件payload中的base SHA仍是历史快照，旧检查器将其与当前base ref的差异误判为PR陈旧，即使当前base/head祖先关系已新鲜。 | 以实时fetch的main/base/head refs及祖先关系判定当前新鲜度；事件base SHA差异仅作诊断字段；当前head不含当前base仍必须失败。 |
| `event_payload_staleness` | webhook/事件载荷中的版本或SHA滞后于当前远端对象，载荷字段不能直接替代当前状态。 | 分别校验事件head竞态与当前远端refs；保留head推进保护，不因历史base字段单独拒绝已刷新分支。 |

## 4. 已回填的近期事件（仅限本轮可直接核对的条目）

| E编号 | 主指纹 | 关联指纹 | 依据 | 回归测试状态 |
|---|---|---|---|---|
| E-148 | `superseded_pr_duplication` | `stale_evidence_sha_mismatch` | 旧父线漂移、旧HEAD回执误用。 | 现有精确HEAD检查已记录；自动拒绝旧回执的测试名待核对。 |
| E-149 | `exact_head_assertion_drift` | `stale_evidence_sha_mismatch` | checkout ref与期望SHA断言未全量同步。 | 全文件SHA一致性检查待转成可重复测试。 |
| E-150 | `missing_import_or_fixture` | — | 测试方法所在TestCase未初始化U14实例。 | 修复后的精确HEAD测试已记录；长期防复发测试名待核对。 |
| E-151 | `runtime_readiness_mismatch` | `receipt_semantics` | 审计与单测通过，但ready_for_t1=false且生产运行证据缺失。 | U28只读审计谓词测试已存在；真实T1就绪仍未通过。 |
| E-152 | `superseded_pr_duplication` | `stale_evidence_sha_mismatch` | 旧堆叠PR落后主线约720 commits，必须选择性提取。 | PR父线/Blob差异自动检测待补。 |
| E-153 | `assertion_contract_mismatch` | — | U01/U02/U04均遗漏空pending生命周期箱。 | PR #164当前HEAD 504 tests / OK；具体契约回归已存在。 |
| E-154 | `unknown_value_coercion` | — | 停牌量额空字符串被误判为非零异常。 | 当前研究探针测试回执已记录；通用类型矩阵测试待补。 |
| E-155 | `missing_import_or_fixture` | `assertion_contract_mismatch` | U组幂等回执测试fixture漏传phase/trade_day，导致`_finish()`KeyError。 | 精确HEAD 953f3736；两条PR Run均506 tests / OK。 |
| E-156 | `workflow_path_filter_mismatch` | `schedule_entrypoint_drift`、`receipt_semantics` | U28审计触发文件`audit-trigger.txt`未命中`audit-trigger-*`。 | 已增加精确文件名回归测试；PR #179 Run 52046835399 / Job 160928331780，536 tests / OK。 |
| E-157 | `context_redacted_credential_unavailable` | `client_channel_false_negative` | 跨轮上下文重渲染将完整凭证替换为脱敏形式，断点续作无法重构；不得从掩码猜值。 | 流程性规则已记录；专门凭证占位符回归测试仍pending。 |
| E-163 | `scheduler_platform_delivery_loss` | `receipt_semantics`、`stale_input_unlabeled` | 12-26起schedule投递整仓断崖；外部兜底触发器已授权建立 + U27双重opt-in vars已开启。 | 外部兜底手动dispatch 204已验证；自然回执待观察；secrets仍为空。 |
| E-164 | `assertion_contract_mismatch` | `schedule_entrypoint_drift`、`receipt_semantics` | scheduled-run.yml 仅在worker step传U27 vars，unit step未传；enqueue永远disabled。 | Run 52212202760 processed=0/outbox_status=disabled；修复后待合并重验。 |
| E-165 | `payload_count_field_type_mismatch` | `assertion_contract_mismatch`、`receipt_semantics` | u23发布int计数confirmed进池，u22按or链len(int) TypeError；15:20 u22先于u23跑读旧输出success，15:50读新输出failed。 | 修复_counted_items序列防御+6回归测试；u23 int键语义统一为Owner决策项。 |

上述近期事件映射与历史回填均只表示指纹分类写入machine-readable map，不表示原始ERRORS.md已逐条重写，也不表示自动ledger/周报已经接通。历史回填的日期、观察数、复发数与测试状态均保留各自证据边界。

## 5. 历史回填策略

1. 先处理最近仍可能复发、且有原始证据的E事件；不按编号连续性猜测缺失编号。
2. 每次回填必须保留原始E编号、原始标题和历史回执；只增加fingerprint元数据，不重写历史事实。
3. 复发次数只按可去重的事件/Run/Job/attempt计算；同一事件在多个文档重复出现不算多次复发。
4. 对重复标题块先区分“同一E的补充”与“不同根因误占同一E编号”；未完成编号血缘审计前不合并或重编号。
5. 后续由云仓 ledger 以 `recurrence_key = fingerprint` 聚合；自动统计只提供候选，根因仍需人工证据复核。

## 6. 版本与生效边界

- 基础指纹字典与machine-readable映射由PR #165/#168进入main，E-157由PR #185补入；PR #179的workflow路径过滤修复也已合并。当时main为`2451767c677f73330c8dfa182c0da4b821e6bc16`；map为50 entries / 50 unique E IDs / 63 heading blocks。ERRORS Blob为`eff69d761503f5c1914df7fcccfaef4a77a49dbe`，map Blob为`628c442f0ca47de457b9f05d30ff2b8f4f602995`。历史复发次数、观察数和测试名未能证实的字段仍保持null/pending。
- 字典与映射是结构化治理资料；云仓已有显式输入导入器和只读周报CLI（PR #176已合并），但当前尚无实际xiaoyi导入事件、自动跨仓拉取、weekly schedule或自然运行回执，不得声称双仓自动同步或周报自动上线。
- 不修改任何选股评分、权重、阈值、生产cron、Secret、Runner权限、真实通知或U08私有数据。


## 7. 历史回填覆盖

当前main快照共63个E标题块、50个唯一E编号；machine-readable map已为50个唯一编号提供primary fingerprint。历史E-37至E-147的精确复发次数没有充分证据时保持null；observation_count只统计原文明确列出的不同Run ID，不等于复发次数。source日期只记录到日时不补造时区/时分秒。完整映射以`error-fingerprint-map.json`为准。

新增类别：`tool_capability_mismatch`、`data_source_contract_unverified`、`scheduler_platform_delivery_loss`、`state_mode_isolation_violation`、`runtime_state_persistence_gap`、`event_ordering_assumption`、`stale_event_base_sha_false_rejection`、`event_payload_staleness`。这些类别用于区分工具能力、数据契约、平台调度、状态隔离、运行持久化和事件排序问题，避免全部挤入外源故障或回执语义。
| `context_redacted_credential_unavailable` | 会话上下文跨轮重渲染将完整凭证替换为脱敏显示形式，断点续作时凭证不可重构。 | 分段凭证只在完整可见当轮使用；跨轮重新获取或走 patch 导出降级；不从掩码猜值。 |


## 2026-12-31 候选分支增补

U13候选分支 `fix/u13-sector-flow-diagnostics-20261231-r1` 增加 E-166（receipt_semantics：失败原因丢失 / UNKNOWN原因未分层）与 E-167（assertion_contract_mismatch：coverage白名单扩展后固定计数测试未同步）。两项均已使用本字典既有指纹，不新增猜测类别。候选 inventory 为 78 heading blocks / 60 unique E IDs；当前 main 的旧快照保持历史，不在未合并前改写为候选状态。


E-168 新增指纹 `freshness_sla_assumed_without_provider_evidence`：用于记录将交易日完成与供应商数据已发布混为一谈、在没有可核验发布SLA时过早判定 stale 的问题。默认等待源发布；仅在经核验截止点越过后才允许 stale。


E-169 新增指纹 `provider_identity_provenance_mismatch`：供应商身份是首次观察时间血缘的一部分，不得跨源继承观察时间。


`provider_switch_semantics` 用于区分供应商切换时的来源身份与时间血缘问题，不能仅归为一般 PIT 时间戳错误。
