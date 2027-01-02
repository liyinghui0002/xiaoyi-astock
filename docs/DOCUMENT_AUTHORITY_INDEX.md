# 文档权威索引与防陈旧引用规则

规则ID：DOCUMENT_AUTHORITY_AND_FRESHNESS_001

本文件规定“哪个资料回答哪个问题”。历史文档可以保留，但不得因仍在仓库、旧分支或聊天摘要中可见，就被当作当前事实。

## 当前事实的权威来源

| 要回答的问题 | 权威来源 | 不得替代它的资料 |
|---|---|---|
| 当前main、开放PR、分支HEAD、ahead/behind、PR是否合并 | GitHub实时API：当前main commit、PR元数据、compare、branch refs | PROGRESS旧快照、聊天摘要、旧PR描述 |
| 当前业务目标和单元职责 | main的docs/blueprint.md；单元实现清单以main的registry.py的UNITS为准 | README中的历史单元数量、旧蓝图分支 |
| 当前进度和待办 | main的PROGRESS.md顶部最新快照，必须核对as_of与source_main_sha；再用GitHub实时状态复核 | PROGRESS中“历史快照”段、旧分支中的PROGRESS |
| 当前工作流触发与执行语义 | main的.github/workflows/*.yml、ci/run_group.py及对应最新Run/Job/steps | 旧部署说明、旧workflow分支、仅有cron文本的截图 |
| 当前缺陷状态 | main的ERRORS.md、error-fingerprint-map.json及精确HEAD测试/Run | 旧PR中的错误状态、未刷新的指纹快照 |
| 官方中国资讯适配器当前代码与边界 | main的core/cninfo.py、core/official_feeds.py及docs/self_learning/2027-01-02-official-china-source-adapters.md；仅证明可选适配器代码存在，不证明来源许可或U10/U15接入 | 历史PR #10–#15及PR #575旧父分支 |
| U14公开质量摘要的字段过滤范围 | main的core/pool.py::_safe_u14_quality_summary及tests/test_u14_market_feed.py；仅kind=market_feed使用专用字段白名单 | 全局嵌套字段白名单中的历史候选改动 |
| U13/U19 Eastmoney push2路由修复与只读探测 | main的core/sector_fund_flow.py、ci/sector_flow_diagnostics.py、.github/workflows/u13-u19-webguest-route-probe.yml、docs/self_learning/2027-01-02-u13-u19-webguest-route-root-cause.md；只证明代码路径与手动探测入口，不证明当前网络可达或生产恢复 | 旧/api/qt路径回执、2026-09第三方实测被误当成当前Runner探测 |
| U13/U14当前资金窗口/行情事实与下一步 | docs/audit/2027-01-02-u13-u14-comprehensive-status-and-next-steps.md + PROGRESS.md顶部当前快照；真实数量必须回读runtime-data对应run_id与fact_id；数据日2026-12-31 | README中2026-12-23历史快照、旧PR分支的旧窗口实现 |
| U31显式理由关系候选实现与结构契约 | main的core/u31_declared_reason_relations.py、ci/u31_recommendation_entry.py、docs/U31_REASON_RELATION_REGISTRY_CONTRACT.md及tests/test_u31_declared_reason_relations.py；只证明可选候选匹配代码，不证明语义真实性、评分或生产启用 | 旧PR #578/#582候选分支和未经认证的自然语言理由 |
| U14 BaoStock研究探针与历史来源资格结论 | main的scripts/probe_baostock_b4.py、scripts/probe_baostock_qlib_daily_gaps.py、scripts/probe_baostock_suspension_anomalies.py及docs/self_learning/2027-01-02-u14-baostock-probe-selective-migration.md；仅为研究探针，授权/source_available_at/PIT仍UNKNOWN，不接U14生产采集 | 历史PR #146的旧workflow和未经复核的实时源可用性声明 |
| U14 Qlib全量归档完整性与证券覆盖研究 | main的scripts/validate_qlib_archive.py全量manifest/PIT内部校验、docs/self_learning/2026-12-23-u14-full-market-dataset-source-audit.md；仅证明特定归档快照完整性/样本覆盖，Tushare上游授权与小艺系统PIT仍UNKNOWN | 历史PR #145旧workflow和旧HEAD未复验结论 |
| 历史案例与研究过程 | docs/self_learning/中的案例正文；必须区分历史事实、推断和待验证项 | 旧分支的PROGRESS片段或未核实的聊天转述 |
| 端到端故障排查顺序与交付状态语义 | docs/self_learning/2026-12-30-xiaoyi-evidence-chain-troubleshooting.md；执行规则以AGENTS与启动自检为准 | 聊天总结、旧PR描述或单一workflow结论 |
| 哪些旧分支可隔离/删除 | docs/branch-quarantine-manifest.json + 本轮GitHub分支/PR依赖回读 | “behind很多”“PR很旧”或分支名看起来像临时分支 |

## 文档状态标记

- CURRENT_SNAPSHOT：必须带as_of和source_main_sha；每次续接仍须回读GitHub，不因标记存在而自动视为最新。
- HISTORICAL_ONLY：只说明某个历史时点发生过什么，不代表当前main、当前PR、当前运行或当前权限。
- SUPERSEDED：已被main上的明确路径/提交替代；需列出替代路径和证据。
- QUARANTINED：原分支已移入archive/quarantine命名空间，50天观察期内保留。
- HOLD_USED：隔离后发现新PR引用、分支重建、SHA变化或workflow使用；停止自动删除，转人工复核。

任何文档若使用“当前/最新/实时/已完成”等状态性措辞，必须注明as_of、main SHA或具体Run/Job；否则应改为历史描述，不能作为当前状态依据。

## 旧分支处置流程

1. 逐项审计：读取PR body、changed files、完整patch、分支SHA、当前main对应文件Blob/语义、开放PR head/base依赖、分支保护状态及相关workflow调用。
2. 证明完整替代：必须证明所有有价值的独有内容已进入main或明确不再需要；仅文件同名、PR落后或代码路径相似不构成证明。
3. 先处理PR：仅在完整替代且无活动依赖后关闭重复/过时PR；未合并的研究价值必须先迁移并回读。
4. 显式登记：在branch-quarantine-manifest.json写入精确expected_sha、source_pr、reviewed_main_sha、替代位置、内容迁移证明和依赖检查结果。未列入manifest的分支永远不会被自动删除。
5. 当前自动化只做只读审计：只读取显式allowlist、分支/PR依赖和Actions使用记录，输出每条候选的可处理状态；不创建archive ref、不删除原分支、不写manifest。eligible仅代表内容替代证据已审查，不代表已隔离。
6. 实际隔离尚未启用：创建archive ref、删除原分支或启动50天保留期，必须另行取得Owner明确授权，并单独审查/部署具备最小写权限的操作入口；当前workflow不含contents: write，也没有apply路径。
7. 期满删除尚未启用：50天自然观察期只有在未来经授权实际隔离并回读archive SHA后才开始；期满仍需独立授权和最终依赖/SHA/使用检查。任何未知/权限错误都保留，不推断已删除。

当前只读审计由既有Pull request branch freshness workflow的所有成功PR/main-push/小时schedule运行完成后触发，另提供手动只读dispatch；不新增cron、不申请写权限。它是GitHub仓库事件联动，不是ChatGPT平台消息Hook；每次对话仍需由助手主动读取本索引和实时GitHub状态。

## 本轮审计边界

首批登记十一条已逐项核实的分支：PR #32、#226、#227、#229、#231、#232、#233、#234、#235、#237、#238。PR #238于2026-12-28合并，分支head b01487e72211e055871d0945772f4fe471c642c9包含于main merge commit 9633386a98e8c5121b78603ca9156b46e121cd95，protected=false且无开放PR head/base依赖；已补入manifest，等待下一次自动审计回执。PR #237于2026-12-28合并，分支head d21803e33d4638c9d2df990db19879a9eb0b0046包含于main merge commit f8db788e62c2ee847ca680554801911a5deb6408，protected=false且无开放PR head/base依赖；已补入manifest，等待下一次自动审计回执。PR #235于2026-12-28合并，分支head c4655ca50c74ff0622f834b1e822b64db45969c3包含于main merge commit 99167eb96140a00debf073be47c0bdcbddfbc9f0，protected=false且无开放PR head/base依赖；已补入manifest，尚未隔离。PR #227于2026-12-28合并，分支head a44d7e5d3b7bfaa25f3a24177eb3c4f63f2a7bd0包含于main merge commit 37b1e37e3ce923c9e43a1cdb21beef26f8497c3f，protected=false且无开放PR head/base依赖；已补入manifest，尚未隔离。其余开放/历史分支未因陈旧而自动加入名单。PR #24/#25、#54、#29、#38、#111、#145/#146等仍有未完全替代的独有实现或研究内容，当前保留；PR #39/#57已由PR #306选择性融合并关闭，原分支ref已隔离删除，原SHA保存在50天归档中。

## 2026-12-29｜PR #39/#57选择性融合结果（已合并main）
- `docs/blueprint.md` §43：公司全景研究与跨单元生命周期协同的当前业务蓝图。
- `docs/unit_blueprints/U10-U11-U12-company-intelligence.md`：U10/U11/U12职责与证据契约。
- `docs/unit_blueprints/U13-U08-U09-fund-price-chip-research.md`：资金、价格/筹码、Position-T/Candidate-T边界。
- `docs/unit_blueprints/multiunit-company-case-and-lifecycle.md`：同标的独立调查、生命周期、反向漏斗和点时回测。
- `docs/unit_blueprints/U26-multi-ai-feedback-learning.md`：严格结构化AI回执与逐单元对照；原始自由文本不得进入公开runtime-data。
- 状态：PR #306已合并至main（merge 40f84ac39cdc9a8f73d173bf470a19fbdedcc204）；以上文档和U26安全结构化账本已成为当前main权威内容。

## 2026-12-29｜PR #39/#57旧分支隔离状态
- `docs/branch-quarantine-manifest.json`：PR #39/#57均为`quarantined`；原分支ref已删除，原SHA已归档并回读，保留期从2026-12-29T10:26:42Z起算50天。
- PR #39/#57原ref回读404，archive refs精确匹配源SHA；PR #57先关闭、PR #39后关闭。PR #38仍是独立PIT分支，不在本次隔离范围。

## 2026-12-29｜PR #39/#57分支隔离最终状态
- `docs/branch-quarantine-manifest.json`：PR #39/#57均为`quarantined`，精确SHA归档回读通过，原分支ref已删除，50天保留期从2026-12-29T10:26:42Z开始。
- Apply Run `52500804546`成功；不代表其他manifest条目已处理。
- 一次性apply workflow只用于本次明确授权的两条分支，执行完成后应移除写权限入口。

## 2026-12-29｜一次性写入口撤除
- PR #39/#57隔离执行后，专用apply workflow已在PR #310删除。
- 常驻 `.github/workflows/branch-quarantine-retention.yml`继续只读；未来删除操作需重新授权和单独部署写入口。


## 永久纪律：完整承接后的旧 PR / 分支清理与交接标记（SUPERSEDED_BRANCH_HANDOFF_001）

适用范围：本仓库所有任务、PR、分支及跨 AI / 跨窗口协作；其他项目也遵循用户的全局长期规则。目标是减少重复工作，并让后来接手者不靠猜测即可恢复真实状态。

1. **先核验，再处置**：逐文件核对源分支与承接分支/主线的内容（优先比较 Blob SHA，必要时审查语义差异）；核对提交、精确 HEAD、PR 状态、开放 PR 的 head/base 依赖、workflow 引用、分支保护和测试证据。仅文件名相同、PR 已关闭或分支落后都不构成完整承接证明。
2. **确认完整承接后优先清理旧分支**：若旧分支无独有价值、无活动依赖、无运行/自动化引用、未受保护，且承接内容已有可回读的可靠保存位置，则优先删除旧分支引用，避免误用与重复开发。删除前再次核对分支名及 expected SHA，避免误删被他人更新的分支。
3. **保留 PR 历史，不等于保留旧分支**：PR 的讨论、审查、提交和验证历史通常保留作审计；可删除的是已无用途的旧分支引用。不得为清理分支而删除 PR 历史或审计证据。
4. **不能删除就必须显式交接**：若缺少删除权限/工具、保护规则阻止、存在依赖或需保留期，则在权威索引、PROGRESS、相关 PR 说明/评论及适用的 quarantine manifest 中标记：源 PR 与分支、精确 SHA、状态（例如 SUPERSEDED_PENDING_CLEANUP / HOLD_USED / QUARANTINED）、承接 PR/分支/main SHA、逐文件承接范围与证据、测试 HEAD/Run、依赖核查、保留原因、能否删除及下一步条件。不得只在聊天中说明。
5. **状态必须精确**：PR closed 不等于 merged；代码被另一个未合并 PR 承接，不等于进入 main；eligible 不等于 quarantined；quarantined 不等于已到期删除。任何状态更新都要回读远端验证。
6. **接手者导航**：新 PR 的说明应链接/注明前序 PR；旧 PR 应注明承接去向；PROGRESS 写当前状态和下一动作；权威索引维护通用规则；manifest 只登记符合其既有 schema 与流程的候选，不能为凑数提前写成 eligible/quarantined。
7. **删除能力不可臆造**：若当前连接器/权限没有删除分支的受支持操作，不得用移动 ref、删除文件或其他非等价动作伪装删除；记录工具限制并保留分支，待可用的最小权限操作入口出现后再执行并回读 404/归档 SHA 等证据。

**本次 U30 示例（2026-12-30）**：PR #331（r5，head `1cdf65e4ab9730c1252976f85da161d116325fba`）已关闭未合并；PR #332（r6，head `7481b5d2894f3d2e714c7c917a4acada0a9f6d19`）仍为 Draft/Open，8 个 U30 文件 Blob SHA 逐项一致，故 r5 内容由 r6 完整承接。PR #331 的 PR 历史保留；r5 分支因当前 GitHub 连接器无删除分支操作而尚未删除，不能标记为 quarantined 或已删除。#332 当前 base 为旧 main `07b4ae4...`，main 已前进到 `41e18f770c15eb1e0e5b29fa7fb7fd694b051001`；#332 仍需追平并在精确新 HEAD 上复测。U30 尚未进入 main，不得称已合并或生产启用。


## 2026-12-30｜U27定时报告与尾盘观察
- `AGENTS.md` / `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md`：`U27_REPORT_WINDOW_DELIVERY_001`长期规则与启动核验入口。
- `docs/self_learning/2026-12-30-u27-report-window-delivery.md`：08:40、14:35/14:50、15:10运行回执归因、PR #474/#475/#477合并与main回归证据；自然运行及设备实收仍待核验。
- `docs/deployment.md`：14:35独立cron与U27三类报告窗口的运行说明。
- 状态：PR #474/#475/#477均已合并；最终main树全量2868 tests通过、通知安全与receipt-lineage通过；生产自然运行、provider最终发送状态及设备实收仍待验证。

## 2026-12-30｜U30跨板块研究单元当前权威资料

- **业务职责/系统级协作原则**：`docs/blueprint.md` §4.3.1、§46（当前主线业务蓝图；U30职责、跨单元边界、阶段验收和生产接线限制）。
- **U30技术契约与阶段状态**：`docs/unit_blueprints/U30-cross-board-discovery.md`（U30专属技术蓝图；成员来源、事件时间轴、跨板块响应、P0–P7阶段及PIT/许可限制）。
- **依赖与证据审计**：`docs/audit/u30-p0-dependency-audit.md`（U01–U29去重、U13/U14复用、Sina接口探测、P2许可暂停和精确CI记录）。
- **问题学习与来源时间规则**：`docs/self_learning/2026-12-30-u30-p3-membership-source-time-alignment.md`（成员快照日期、U14保守EOD代理、U13公开窗口消费和r16/r17迁移纠偏）。
- **代码入口**：`units/u30_cross_board.py`（研究分析入口）；`core/sector_membership.py`（Sina当前成员适配器与时间来源schema校验）；`ci/probe_sina_sector_membership.py`（显式确认、固定范围的单次只读探针）。
- **测试入口**：`tests/test_u30_cross_board.py`、`tests/test_sector_membership.py`、`tests/test_probe_sina_sector_membership.py`。
- **合并证据**：PR #357，merge SHA `eb23e6253f55870168e9908e5dc043aa11140591`；PR HEAD `339f3aa7a196f2ce8466b5208b972a7f25926814`；Run `52646765132` 1565 tests / OK，Freshness Run `52646765209` pass。
- **状态边界**：U30代码/测试/专属文档已进入main，但U30尚未注册、未调度、未生产运行；Sina持续采集/持久化仍因许可与可信时间字段缺失而暂停；U13公开窗口缺逐窗来源/采集时间和knowledge_mode，严格PIT仍false。

## 2026-12-30｜U30 P4公开角色状态机更新

- **当前代码/规则版本**：`units/u30_cross_board.py`，rule_version `p0.2.0`；新增`build_leader_competition_watch`，只读U01/U02/U03公开输出及U30公开历史，按相同fact data_date并列角色，不做跨单元分数比较/投票/中央排名。
- **P2请求保护**：`enable_member_lookup`与`membership_data_use_authorized`双门；默认关闭，2板块×20条×2页上限，回放不触网。数据许可未核实前不得启用。
- **合并/验收**：PR #359 merge SHA `7f63da209c9d114fe61f14d6919f40ce9b7beb31`；HEAD `9befe2c4c71a28094c401077da280f07d044b76a`；Run `52648028637` 1572 tests / OK；Freshness Run `52648028662` pass。
- **未完成边界**：P4运行态历史待U30获批mode=test运行后观察；P2许可与PIT字段阻塞；P5/P7未完成；P6合成mode=test隔离烟测已通过CI，但U30真实运行态历史仍未产生；U30未注册、未调度、未生产运行。

## 2026-12-30｜U30 P5共享PIT引擎依赖与复用入口

- **共享PIT机制**：PR #38（Draft）`research/pit_backtest/engine.py`、`research/pit_backtest/xiaoyi_adapter.py`、`core/replay.py`及相关证据/账本测试；提供EvidenceRecord、UniverseSnapshot、StrategyVersion、OutcomeLabel、PITBacktestEngine、run_unit_with_pit。PR #38严重陈旧且有共享core重叠，禁止整支合并。
- **U30适配计划**：`docs/unit_blueprints/U30-cross-board-discovery.md` §20与`docs/audit/u30-p0-dependency-audit.md` §40；成员/资金/行情事实映射共享EvidenceRecord/UniverseSnapshot，mode=test适配器，锁定代码/参数SHA。
- **当前边界**：Sina成员非原子且缺可信时间/有效区间，U13公开窗口缺逐窗source_available_at/collected_at/knowledge_mode；P5严格PIT仍blocked。U30专用探索gate分支未提交、未合并、未验证，不是权威实现。


## 系统架构与休眠规则审计

- **当前代码架构地图**：根目录`SYSTEM_OVERVIEW.md`。它说明注册表、CLI、UnitBase、公共分组Runner、workflow并发与runtime-data边界；不替代实时进度/运行回执。
- **休眠规则执行状态**：`docs/audit/2026-12-30-dormant-rule-execution-audit.md`。区分手动触发、单元测试、自然运行、自动化写回和生产验证。
- **U30 P6/PIT**：`docs/unit_blueprints/U30-cross-board-discovery.md` §22–23、`docs/audit/u30-p0-dependency-audit.md` §43、`docs/self_learning/2026-12-30-u30-p3-membership-source-time-alignment.md`。P6只证明合成数据的隔离mode=test生命周期；U30未注册、未调度、未生产运行。


## 2026-12-30｜迁移前后接口连续性规则与唯一调用入口

- **永久规则**：`MIGRATION_INTERFACE_CONTINUITY_001`，权威档案 `docs/self_learning/2026-12-30-migration-interface-continuity.md`。
- **12类接口合同**：`ci/migration_interface_contract.json`。
- **执行入口**：`ci/migration_interface_preflight.py`；迁移前执行 `--phase before` 保存脱敏基线，迁移后执行 `--phase after` 对比同一 migration_id，变化必须附影响评估与修复/批准变更/回滚证据。
- **调用边界**：证据包仅在受控私有工作区；CLI只验证证据结构与差异处置，不连接远端宿主、不读取Secret。平台级自动Hook尚未实现，启动自检/迁移负责人需人工触发；不得描述为自动执行。
- **回归**：`tests/test_migration_interface_preflight.py`；规则与入口状态同时受全局启动Preflight接线PR #390跟进。


## 2026-12-30｜U30 P5共享PIT核心合并回执

- PR #391已合入main，merge commit `e795b879ac3de91a6a6de917ce78c52a124cd208`；源HEAD `1c6c9643d29e69461986d2479dcc328ec9e453bc`。
- 精确HEAD Full-mode Run `52677552299` / Job `163023454488`：2311 tests / OK；manifest 29 units / 0 errors / 2 warnings。Freshness Run `52677552238` / Job `163023454502` SUCCESS。
- 仅共享engine core进入main；OutcomeLabel账本、adapter、ReplayContext与U30接线未合并。严格PIT数据资格仍受P2/P3来源许可和逐窗时间证据限制。


## 2026-12-30｜证据驱动进度纪律与四向规则ID接线

- 规则ID：`EVIDENCE_DRIVEN_PROGRESS_001`；权威档案：`docs/self_learning/2026-12-30-evidence-driven-progress-discipline.md`。
- 启动入口：`AGENTS.md` 与 `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md`；机械校验：`ci/xiaoyi_full_mode_preflight.py` 的四向规则ID集合对账（AGENTS正文、启动自检正文、两个REQUIRED_MARKERS元组）；负向回归：`tests/test_xiaoyi_full_mode_preflight.py`。
- 新增任何AGENTS规则ID，必须同步启动自检与两个标记集合；缺任一接线，preflight必须失败。运行证据须精确绑定HEAD、Run/Job、日志和环境；UNKNOWN不得推断通过。


## 2026-12-30｜PIT共享引擎与OutcomeLedger读取完整性

- 引擎核心：`research/pit_backtest/engine.py`（PR #391已合入main）。
- 共享结果账本：`research/pit_backtest/outcome_ledger.py`（PR #396已合入main）；追加LOCK_EX、读取LOCK_SH、逐行哈希校验、损坏行整本fail-closed、JSONL末行分隔符恢复。
- 专项回归：`tests/test_pit_backtest_engine.py`、`tests/test_pit_backtest_outcome_ledger.py`；完整CI回执见 `docs/self_learning/2026-12-30-pit-outcome-ledger-read-integrity.md`。
- 适用边界：共享研究模块，不代表U26/U30 adapter、ReplayContext历史事件时间、PIT来源许可或生产回放已完成；record_sha256不是数字签名。


## 2026-12-30｜段 87 多 AI 参与选股 Owner 意图可读性（[MULTI_AI_OWNER_INTENT_ONBOARDING_001]）

- **权威意图页**：`docs/MULTI_AI_PARTICIPATION_INTENT.md`（一页纸接手必读：一句话目的 / 差异是输入 / 每日反馈 / 长期比思维与为什么 / 选最优与整体升级闭环 / 四句话复述 / 硬边界 / 接手清单）。
- **蓝图依据**：`docs/blueprint.md` §14 完整独立小单元清单 U26 行、§39 开头意图导读、§45.34 续节；不新增章号、不改写 §39 既有工程分层结论。
- **同一闭环的白话层**：`docs/unit_blueprints/U26-multi-ai-feedback-learning.md` 〇节、`docs/XIAOYI_PROJECT_VISION_AND_HANDOVER.md` 五·补；工程契约仍以 U26 单元蓝图、云仓 `shared_pool/README.md` 与 §45.16–45.34 为准，白话层不替代契约。
- **接线**：`AGENTS.md` 新规则段 + `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 第 0 项、启动自检新段、`ci/xiaoyi_full_mode_preflight.py` 的 REQUIRED_FILES 与两个 REQUIRED_MARKERS 元组、`tests/test_multi_ai_owner_intent_onboarding.py` 静态与负向守卫、`.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤、`docs/deployment.md` 第十四节「接手意图入口」行。
- **状态**：意图已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 私仓资料权威回写 / 首次自然 schedule 回执 / 每日自动执行生效 / 生产验收**互不冒充**；本段无新增代码入口、无新增推荐、无新增自动化任务，不宣称身份认证已实现或日频自动执行已生效。

## 2026-12-30｜U30 P3逐窗时间证据与P5事件时间

- **P3接口**：PR #400已合入main；学习记录 `docs/self_learning/2026-12-30-u13-window-time-evidence-contract.md`。逐日source/collection时间与每窗knowledge_mode经显式pool白名单发布；不新增采集。
- **P5事件时间修复**：PR #399已合入main；学习记录 `docs/self_learning/2026-12-30-pit-replay-finding-event-time.md`。回放finding事件时间使用as_of，collected_at保留真实入库时间。
- **P5 adapter**：PR #403已合入main；学习记录 `docs/self_learning/2026-12-30-pit-xiaoyi-adapter-datamode-contract.md`。先重验manifest/EvidenceRecord，再映射DataMode到ReplayContext现有collection gate；test-only、网络阻断。
- **验收**：2356 tests / OK，manifest 29/0/2，Freshness SUCCESS；PR #403已合入main（merge `cb954a56ebb1ae24190b7a036235820a7fc6732f`，源HEAD `60c91476b91361db38423db3f5d5b8fac62ce912`）。PIT engine 25 tests、adapter 14 tests、U13 26 tests、pool 1 test、receipt 9+6+2 tests、全量2356 tests均通过；U28 pre-layout全量2356 tests通过，manifest 29 units / 0 errors / 2 warnings；Freshness Run `52684875837` 与复核Run `52684960205` SUCCESS。
- **未完成边界**：P2许可、U30严格PIT资格与生产接线仍阻塞。

## 2026-12-30｜段 88 单元数量口径统一（UNIT_COUNT_PARITY_001 静态守卫）

- **权威口径**：**29 个已并入实现单元 U01–U29（28 公共 + 1 私有 U08）+ 1 个 U30 测试中未并入 = 30**。实测源为 `registry.py:UNITS` / `PLANNED` 与 `ci/governance_manifest.py`（29 units）；U30 状态源为 `docs/unit_blueprints/U30-cross-board-discovery.md`（未注册、未调度、未生产运行）与 `docs/blueprint.md` §46.6。
- **蓝图依据**：`docs/blueprint.md` §14 完整独立小单元清单（段 88 补至 29 行）与表后「单元数量口径（接手先读）」；不新增章号、不改写 §39 / §45 / §46 既有结论。
- **接线**：`tests/test_unit_count_parity.py` 静态与负向守卫、`.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤、`docs/deployment.md` 第十四节「单元数量口径入口」行、`docs/XIAOYI_PROJECT_VISION_AND_HANDOVER.md` U01–U29 条目、`PROGRESS.md` 第八十八段、`docs/self_learning/2026-12-30-unit-count-parity.md`。
- **历史数字**：GitHub 仓库描述「27独立小单元」为过时文案（段 88 已改并 REST GET 回读）；云仓 `ERROR_BOX.md` 「26 个公开单元」为 U28 加入前旧分支快照；「36 个 workflow / 36 个自检正文 ID / 约 30 个业务 workflow」为工作流与规则计数，不是单元数。
- **未完成边界**：U30 仍未进入 registry/运行组、未配置调度、未生产运行；P2 成员数据许可阻塞、P6/P7 未开始。本段只统一口径与可读性，不构成 U30 注册、并入或生产验收。

## 2026-12-30｜U30读取U13逐窗时间证据

- **已合入**：PR #405；学习记录 `docs/self_learning/2026-12-30-u30-u13-window-time-consumer.md`。
- **规则**：复用U13公开3/5/10/20窗口；system_collected_by_asof要求source/collection均不晚于as_of，public_history_reconstruction允许事后采集但单独标识；时间戳必须带时区，混合模式/缺字段fail-closed。
- **验收**：2363 tests / OK，U30专项58 tests / OK，manifest 29/0/2，Freshness SUCCESS。
- **边界**：U30 pit_eligible仍为false，P2成员快照许可/原子性与U14历史来源覆盖仍阻塞。


## U14历史数据资格依赖状态（2026-12-30）

- PR #145 Qlib archive probe、PR #146 BaoStock qualification仍Open/Draft；两者当前HEAD相对main均behind 863 commits，当前HEAD无workflow runs。
- 仅作为有限样本/脚本研究候选，不得标记ASOF_READY或作为U30已验证PIT来源；授权、来源时间和退市/证券状态覆盖仍UNKNOWN/PARTIAL。

## 2026-12-30｜段 89 多 AI 长期对比运营契约（MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001）

- **权威文档**：`docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md`（八节：一句话目的 / 已有能力对账 / 每日最小节奏 / 8 阶段 checklist / 揭盲时序与 owner + `consumer_refs` 六字段 / 选最优语义 / 硬边界 / 接手清单）。与段 87 `docs/MULTI_AI_PARTICIPATION_INTENT.md` 配套：前者讲运营约定，后者讲 Owner 意图。
- **蓝图依据**：`docs/blueprint.md` §45.35 续节、§14 一览表 U26 行运营契约指针；不新增章号、不改写 §39 / §45.34 / §46 既有结论。
- **缺口来源**：云仓 `docs/multi_ai_collab_selection_optimization_plan_20261229.md` P1-2（揭盲/比较/后续表现无流程与 owner、`consumer_refs` 未定义）、P2-1（每日协同节奏最小约定）、P2-2（8 阶段未 checklist 化）。工程侧段 76–85 唯一入口已存在，本段只补运营契约层。
- **接线**：`AGENTS.md` 新规则段、启动自检新段、`ci/xiaoyi_full_mode_preflight.py` 的 REQUIRED_FILES（28 → 29/29）与两个必需标记列表（187/187 → 191/191）、`tests/test_multi_ai_long_term_comparison_protocol.py` 静态与负向守卫、`.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤、`docs/deployment.md` 第十四节「长期对比运营契约入口」行、`docs/unit_blueprints/U26-multi-ai-feedback-learning.md` 学习闭环段、`PROGRESS.md` 第八十九段、`docs/self_learning/2026-12-30-long-term-comparison-protocol.md`。
- **状态分层**：运营契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 私仓资料权威回写 / 每日自动执行生效 / 真实行情核验 / 生产验收互不冒充；8 阶段是运营标签不是代码状态机，真实身份认证入口、独立推演、自动 OutcomeLabel 能力画像仍未实现。

## 2026-12-30｜段 90 共享池写入授权审核契约（MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL_001）

- **权威文档**：`docs/MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md`（八节：一句话目的 / 先对账再动手 / 三项必查 checklist / `authorization_ref` 六字段最小引用契约 / 写入流程四步中的审核关卡与写后回读 / 与选最优·自我学习的关系 / 硬边界与状态分层 / 接手清单）。与段 87 `docs/MULTI_AI_PARTICIPATION_INTENT.md`（意图层）、段 89 `docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md`（运营节奏层）配套，本段为**写入前关卡层**。
- **蓝图依据**：`docs/blueprint.md` §45.36 续节；不新增章号、不改写 §39 / §45.34 / §45.35 / §46 既有结论。
- **缺口来源**：云仓 `docs/multi_ai_collab_selection_optimization_plan_20261229.md` P2-3（共享池写入「人工/授权审核」无 3 项必查 checklist 与 `authorization_ref` 留存）、P0-3 残余（成员表已补 `status`/`provenance`，缺 `authorization_ref` 列）。**P0-2 已由段 51 `docs/multi_ai_schema_mapping.md`（`MULTI_AI_SCHEMA_MAPPING_001`）与段 65 B 类字段落地，P1-1 已由 README「状态与来源（阶段 0 文档项）」落地，本段不重复开发**。
- **接线**：`AGENTS.md` 新规则段、启动自检新段、`ci/xiaoyi_full_mode_preflight.py` 的 REQUIRED_FILES（29 → 30/30）与两个必需标记列表（191/191 → 195/195）、`tests/test_multi_ai_pool_write_review_protocol.py` 静态与双负向守卫、`.github/workflows/test-pre-layout.yml` 精确 paths 与专项步骤、`docs/deployment.md` 第十四节「写入授权审核契约入口」行、`docs/MULTI_AI_PARTICIPATION_INTENT.md` 段 90 补充、`PROGRESS.md` 第九十段、`docs/self_learning/2026-12-30-pool-write-review-protocol.md`。
- **云仓同步**：`shared_pool/README.md`「写入流程」节补三项必查与 `authorization_ref` 留存、成员表加 `authorization_ref` 列（不可核验写 `UNKNOWN（未留存引用）`，不臆造历史授权）、当日反馈追加节；成功案例与任务板 T4 状态回执。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 每次写入已自动审核 / 每日自动执行生效 / 真实行情核验 / 生产验收互不冒充；审核是人工/授权动作不是平台自动 Hook，`authorization_ref` 不是数字签名或身份核验结论，真实身份认证入口与自动 OutcomeLabel 能力画像仍未实现。

## 2026-12-30｜段 91 未完成项与下一检查点台账（MULTI_AI_OPEN_ITEMS_LEDGER_001）

- **权威文档**：`docs/MULTI_AI_OPEN_ITEMS_LEDGER.md`（九节：一句话目的 / 实时核查快照 / A 类优化计划 10 项对账 / B 类 5 项等待自然证据含完成判据 / C 类 3 项未实现能力 / D 类 21 个开放仓库对象 / 计数口径 / 下一检查点顺序 / 硬边界与状态分层）。与段 87 意图页（意图层）、段 89 运营契约（运营节奏层）、段 90 写入审核契约（写入前关卡层）配套，本段为**收口与断点层**。
- **蓝图依据**：`docs/blueprint.md` §45.37 续节；不新增章号、不改写 §39 / §45.34 / §45.35 / §45.36 / §46 既有结论。
- **缺口来源**：Owner「还有多少未完成的？继续推进」；未完成项分散于 `PROGRESS.md` 断点续传段、云仓 `docs/multi_ai_collab_selection_optimization_plan_20261229.md`、`docs/audit/2026-12-30-dormant-rule-execution-audit.md`、任务板 T4、开放 PR/Issue 与双仓回执，**无接手先读的分层台账与完成判据**。按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 V2 防重复开发先对账，段 51/65/69–90 已有能力不重造。
- **接线**：`AGENTS.md` 新规则段、启动自检新段、`ci/xiaoyi_full_mode_preflight.py` 的 REQUIRED_FILES（30 → 31/31）与两个必需标记列表（195/195 → 203/203）、`tests/test_multi_ai_open_items_ledger.py` 静态与双负向守卫、`.github/workflows/test-pre-layout.yml` 精确 paths（213 → 216）与专项步骤、`docs/deployment.md` 第十四节「未完成项与下一检查点台账入口（只读文档）」行、`PROGRESS.md` 第九十一段、`docs/self_learning/2026-12-30-open-items-ledger.md`。
- **实时核查要点**：优化计划 10 项中 8 项已收口、2 项边界外（P0-1 / P1-4）；阶段 2 schema 须 Owner 单独批准 + DLP 审查；`runtime-data` 分支 HEAD 可读 `3a1b053`（811 条树项），历史 404 UNKNOWN **仅解除可读性**；`data/multi_ai_pool` 与 U26 比较账本仍不存在、12-30 无 `ci_intraday` 日志、`daily_automation_effective=false`、云仓 `governance/operational-activity.json` 未生成，均如实 UNKNOWN。合计 **11 项实质未完成**，另有 21 个开放仓库对象为治理存量而非缺陷。
- **云仓同步**：`shared_pool/daily_feedback/2026-12-30.md` 第十八节、`shared_pool/README.md`「段 91 接手先读」、成功案例与任务板 T4 状态回执（不新增 `index.jsonl` 行、不改 digest 与固定五节生成器结构）。
- **状态分层**：台账已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 证据已到达 / 每日自动执行生效 / 身份认证实现 / 真实行情核验 / 生产验收互不冒充；台账是只读状态分层登记，不是门禁、不是平台自动 Hook、不是调度器或待办派发器，不 `run_now`、不擅自合并或关闭其他窗口 PR。

## 2026-12-30｜段 92 U13 资金事实质量（U13_FUND_FACT_QUALITY_001）

- **权威文档**：`docs/U13_FUND_FACT_QUALITY_CONTRACT.md`（八节：对账表 / 时间证据分层 / 历史窗口质量 / 多源校验 / 板块资金联动 / 硬边界与状态分层 / 接手清单 / 验证）。工程入口为 `units/u13_fund_flow.py`、`units/u13_fund_flow_windows.py` 与 `core/sector_fund_flow.py`（只复用读取器）。
- **蓝图依据**：`docs/blueprint.md` §45.38 续节 + `docs/unit_blueprints/U13-U08-U09-fund-price-chip-research.md` 边界补记；不新增章号、不改写 §45.34–§45.37 与 §46 既有结论。
- **缺口来源**：Owner「P0-2 U13资金事实质量，解决 UNKNOWN 时间证据、历史资金窗口、多源校验、板块资金联动」并「你负责这一条线，完全修改优化完善」。实测 `runtime-data`（`087667a`）`fund_flow_daily` 7202 行全部为 `observed_at_collection_upper_bound`，刷新会把该股全部历史 `collected_at` 重写为本次抓取（首次观察证据被覆盖）；板块只有 U19 当日快照标注、无行业板块日级公共事实与个股窗口联动。
- **落地**：`time_evidence_tier` 三档 + `availability_lower_bound`/`availability_upper_bound`、`first_observed_at` 取最早不被刷新覆盖、date-only 的 `source_available_at` 改取首次观察；窗口新增首尾日/日均/斜率/前后半段位移（5% 带内 `flat`）/成交额覆盖与顶层 `horizon_alignment`；多源只比符号（`sign_only_no_arithmetic`）+ 东财 `main_net == large_net + super_net` 内部一致性 + `provider_switches`；U13 轮转生产 `sector_fund_flow_industry_daily`（每块 30 行）并输出 `evidence.sector_linkage`（只比方向）；新增外呼受 `sector_history_fetch_limit=2` / `sector_industry_lookup_limit=2` 硬上限且仅 `normal` 非回放发起。新 coverage 标量 17 个同段登记 `ci/snapshot.py` 与 `ci/governance_summary.py` 双白名单；`optional_facts` 增 `sector_fund_flow_industry_daily`。
- **接线**：`AGENTS.md` 新规则段、启动自检新段、`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES（31 → 32/32）与两个必需标记列表（203/203 → 207/207）、`tests/test_u13_fund_fact_quality.py`（17 tests 行为）+ `tests/test_u13_fund_fact_quality_contract.py`（静态/双负向守卫）、`.github/workflows/test-pre-layout.yml` 精确 paths（216 → 219）与专项步骤、`docs/deployment.md` 第十四节「U13 资金事实质量契约入口（只读文档）」行、`PROGRESS.md` 第九十二段、`docs/self_learning/2026-12-30-u13-fund-fact-quality.md`。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 自然运行回执 / 生产验收互不冒充；不改评分、阈值、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`，不 `run_now`/dispatch/rerun/cancel，不追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest。

## 2026-12-30｜段 93 板块资金快照可用性（SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001）

- **权威文档**：`docs/SECTOR_FLOW_SNAPSHOT_AVAILABILITY_CONTRACT.md`（八节：对账与实测 / 失败分类与原始失败码 / 稳定排序重试 / U19 调用与回执键 / U13 调用 / 硬边界与状态分层 / 接手清单 / 验证）。工程入口为 `core/sector_fund_flow.py`（`eastmoney_sector_fund_flow_snapshot` 的 `stable_retry` 与 `sector_snapshot_failure_code`）、`units/u19_double_check.py`、`units/u13_fund_flow.py`。
- **蓝图依据**：`docs/blueprint.md` §45.39 续节；不新增章号、不改写 §45.37/§45.38 与 §46 既有结论。
- **缺口来源**：段 92 之后「继续优化推进」。回读 `runtime-data`（`087667a`）自然回执发现 U19 板块资金呼应自 12-28 记录以来 **6 条回执 `sector_flow_available` 从未 true、`sector_alignment_annotated` 恒 0**：12-30 11:03 `provider_transport`、12-30 16:26 `snapshot_pagination`（`sector_flow_snapshot_rows=0`、`sector_industry_lookup_failed=10`）；其读取器同时是段 92 U13 板块联动的读取器。
- **落地**：默认动态 `f62` 路径不变；`stable_retry=True` 且失败类别为 `snapshot_pagination` 时以 `fid=f12`/`po=0` 板块代码升序重试**一次**、页数硬顶 6 页，仍不完整继续 fail closed，传输/字段/响应失败不重试；返回行 `pagination_order`/`coverage_status` 标明本次口径；U19 与 U13 调用均传 `stable_retry=True`；U19 回执新增 `sector_flow_failure_code`（原样错误码截断 80 字符）与 `sector_snapshot_order` 两个标量键并双白名单登记；U13 只把排序口径写入 `sector_fund_flow_industry_daily` 事实 `quality.board_list_pagination_order`。不改 `classify_sector_flow_failure`、`sector_flow_available` 判定、`sector_alignment_annotated` 计数、`fund_score_delta`、THS 备用链与只读诊断既有输出。
- **接线**：`AGENTS.md` 新规则段、启动自检新段、`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES（32 → 33/33）与两个必需标记列表（207/207 → 211/211）、`tests/test_sector_snapshot_availability.py`（12 tests 行为）+ `tests/test_sector_snapshot_availability_contract.py`（静态/双负向守卫）、`.github/workflows/test-pre-layout.yml` 精确 paths（219 → 222）与专项步骤、`docs/deployment.md` 第十四节「板块资金快照可用性契约入口（只读文档）」行、`PROGRESS.md` 第九十三段、`docs/self_learning/2026-12-30-sector-snapshot-availability.md`。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 下一次自然回执是否恢复 / 生产验收互不冒充；本会话真实只读探测被出口 502 拒绝未复现线上失败，不据此改评分或切换备用源；不改评分、阈值、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`，不 `run_now`/dispatch/rerun/cancel，不追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest。

## 2026-12-30｜段 94 回执覆盖可见性（CI_COVERAGE_VISIBILITY_001）

- **权威文档**：`docs/CI_COVERAGE_VISIBILITY_CONTRACT.md`（八节：对账与实测 / 实测缺口 / 受控标量清单 / U17 跳过原因码 / U15 索引失败类型 / 硬边界与状态分层 / 接手清单 / 验证）。工程入口为 `units/u17_auction.py`、`units/u15_global_review.py` 与三层白名单 `core/pool.py::_PUBLIC_NESTED_FIELDS`、`ci/snapshot.py::_safe_ci_coverage`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`。
- **蓝图依据**：`docs/blueprint.md` §45.40 续节；不新增章号、不改写 §45.39 与 §46 既有结论。
- **缺口来源**：段 93 之后「继续」。回读 `runtime-data`（`087667a`）12-30 自然回执发现 `ci_auction_20261230_155515_775774_52706990481` 的 `u17_auction status=skipped coverage={}`（单元实际返回 `{"phase": "afterhours"}`）与 `ci_watchdog_20261230_110320_413872_52667749208` 的 `u15_global_review status=partial coverage={}`（coverage 11 个受控标量全被三层白名单剥空）——跳过与 partial 原因不可归因，属「白名单漂移」同型问题。
- **落地**：13 个受控标量键（`phase`、`skip_reason_code`、`quoted`、`indices`、`avg_chg_pct`、`tone`、`market_trade_day`、`index_fetch`、`index_failure_type`、`global_news_items`、`global_news_feed_failures`、`offhours_context_saved`、`offhours_context_published`）同段登记三处白名单；U17 两个 skipped 分支写受控 `skip_reason_code`（`phase_outside_auction_window`/`no_watch_symbols`）；U15 新增 `index_failure_type = type(exc).__name__`（仅异常类名，成功为空串），`index_error`/`global_news_feeds` 仍被净化丢弃。不改 U17/U15 的 `status` 判定与计数、不改评分/阈值/调度/Secret/Runner/通知/交易/U08/`runtime-data`。
- **接线**：`AGENTS.md` 新规则段、启动自检新段、`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES（33 → 34/34）与两个必需标记列表（211/211 → 215/215）、`tests/test_ci_coverage_visibility.py`（11 tests 行为）+ `tests/test_ci_coverage_visibility_contract.py`（静态/双负向守卫）、`.github/workflows/test-pre-layout.yml` 精确 paths（222 → 225）与专项步骤、`docs/deployment.md` 第十四节「回执覆盖可见性契约入口（只读文档）」行、`PROGRESS.md` 第九十四段、`docs/self_learning/2026-12-30-ci-coverage-visibility.md`。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 下一次自然回执 coverage 非空 / 生产验收互不冒充；`u17_auction skipped` 属时段边界不是故障；不放宽 `_safe_ci_text` 截断与 URL 主机化；不 `run_now`/dispatch/rerun/cancel，不追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest。

## 2026-12-30｜段 95 公开输出覆盖对齐（PUBLIC_COVERAGE_ALIGNMENT_001）

- **权威文档**：`docs/PUBLIC_COVERAGE_ALIGNMENT_CONTRACT.md`（八节：对账与实测 / 实测缺口 / 受控标量清单 / 为什么只对齐 / 行为与保护 / 硬边界与状态分层 / 接手清单 / 验证）。工程入口为 `core/pool.py::_PUBLIC_NESTED_FIELDS`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`。
- **蓝图依据**：`docs/blueprint.md` §45.41 续节；不新增章号、不改写 §45.40 与 §46 既有结论。
- **缺口来源**：段 94 之后「继续」。回读 `runtime-data` 最新快照（`29d9eef`，含 17:13 intraday）并扫描 34 份历史回执：回执层已登记的受控标量 coverage 键在 pool 公开输出层被剥空（`u19_double_check` 14 键只留 1、`u13_fund_flow` 7 键只留 2、`u01/u02/u03/u07` 4 键只留 1、`u28_pre_layout` 4 键全丢、`u27_display` 丢 `file`），治理摘要层另缺 `limitation`/`market_fact_date`/`broad_path_status`/`broad_snapshot_rows_written` 与 U29 六键。
- **落地**：pool 登记实测缺失 24 键 + 段 92 U13 17 键 + 段 93 U19 2 键；治理摘要补 8 键；不照抄回执 `allowed` 全量，`error`/`error_frame`/`consumed_facts`/`u08_position_t` 等自由文本或机内键仍被丢弃。不改任何单元 `status` 判定/计数、不改评分/阈值/调度/Secret/Runner/通知/交易/U08/`runtime-data`。
- **接线**：`AGENTS.md` 新规则段、启动自检新段、`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES（34 → 35/35）与两个必需标记列表（215/215 → 219/219）、`tests/test_public_coverage_alignment.py`（12 tests 行为）+ `tests/test_public_coverage_alignment_contract.py`（静态/双负向守卫）、`.github/workflows/test-pre-layout.yml` 精确 paths（225 → 228）与专项步骤、`docs/deployment.md` 第十四节「公开输出覆盖对齐契约入口（只读文档）」行、`PROGRESS.md` 第九十五段、`docs/self_learning/2026-12-30-public-coverage-alignment.md`。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 下一次自然回执后公开池 `latest.json` coverage 完整 / 生产验收互不冒充。已知未做：回执层 U27/U28 其余 coverage 键在 `ci/snapshot.py` 亦被丢弃（段 96 另立项）。

## 2026-12-30｜段 96 回执层受控标量覆盖对齐（RECEIPT_COVERAGE_ALIGNMENT_001）

- **权威文档**：`docs/RECEIPT_COVERAGE_ALIGNMENT_CONTRACT.md`（八节：对账与实测 / 实测缺口 / 受控标量清单 / 为什么只对齐 / 行为与保护 / 硬边界与状态分层 / 接手清单 / 验证）。工程入口为 `ci/snapshot.py::_safe_ci_coverage`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`、`core/pool.py::_PUBLIC_NESTED_FIELDS`。
- **蓝图依据**：`docs/blueprint.md` §45.42 续节；不新增章号、不改写 §45.41 与 §46 既有结论。
- **缺口来源**：段 95 之后「继续」，收口段 95 结尾明确另立的「回执层 U27/U28 其余 coverage 键在 `ci/snapshot.py` 亦被丢弃」。用 AST 提取 `units/*.py` coverage 顶层键、对照 `runtime-data`（`29d9eef`）34 份历史回执：`u27_display` 源码 10 键→回执 2 键（`day`/`file`），`u28_pre_layout` 源码 32 键→回执 5 键；三层白名单对 32 键探针 32/32 全丢——与段 95 相反方向的漂移（本段是回执层本身没登记）。
- **落地**：三层白名单同段登记 32 个受控标量键（U27 八键 + U28 二十四键）；`sampling_rule`、`broad_error` 及 `error`/`error_frame`/`consumed_facts`/`u08_position_t` 等机内键与自由文本仍被丢弃；不照抄 AST 全量 193 个未登记键，其余单元（U13/U30/U26/U23/U24/U25 等）漂移另立项。不改任何单元 `status` 判定/计数、评分/阈值/调度/Secret/Runner/通知/交易/U08/`runtime-data`。
- **接线**：`AGENTS.md` 新规则段、启动自检新段、`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES（35 → 36/36）与两个必需标记列表（219/219 → 223/223）、`tests/test_receipt_coverage_alignment.py`（12 tests 行为）+ `tests/test_receipt_coverage_alignment_contract.py`（静态/双负向守卫）、`.github/workflows/test-pre-layout.yml` 精确 paths（228 → 231）与专项步骤、`docs/deployment.md` 第十四节「回执层受控标量覆盖对齐契约入口（只读文档）」行、`PROGRESS.md` 第九十六段、`docs/self_learning/2026-12-30-receipt-coverage-alignment.md`。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 下一次自然回执中 U27/U28 coverage 完整 / 生产验收互不冒充；回执层可见（段 94）、公开输出可见（段 95）与本段互不冒充；不 `run_now`/dispatch/rerun/cancel，不追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest。

## 2026-12-30｜段 97 U13 资金事实诊断余量覆盖对齐（U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001）

- **权威文档**：`docs/U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_CONTRACT.md`（八节：对账与实测 / 实测缺口 / 受控标量清单 / 为什么只对齐 / 行为与保护 / 硬边界与状态分层 / 接手清单 / 验证）。工程入口为 `ci/snapshot.py::_safe_ci_coverage`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`、`core/pool.py::_PUBLIC_NESTED_FIELDS`；**不改 `units/u13_fund_flow.py` 任何代码**。
- **蓝图依据**：`docs/blueprint.md` §45.43 续节；不新增章号、不改写 §45.42 与 §46 既有结论。
- **缺口来源**：段 96 之后「继续优化推进」，收口段 96 结尾明确另立的「其余单元 coverage 顶层键在 `ci/snapshot.py` 仍被丢弃，需逐一取证再单独立项」中的 U13 一项。用 AST 提取 `units/*.py` coverage 顶层键、对照 `runtime-data` 新快照 `be4e746c`（18:37:29 +08 watchdog `52732375996`）的 35 份历史回执：`units/u13_fund_flow.py` 源码 52 键、21 次 U13 运行只见到 24 键，27 个受控标量从未出现；三层探针（登记前）回执 0/27、治理摘要 0/27、公开池 2/27。段 92 的 17 键在该回执中已可见，证明代码已上线、缺的是白名单登记。
- **落地**：三层白名单**同段登记 27 个 U13 受控标量诊断键**（运行口径与基准 4、分钟线代理质量 4、资金抓取与日历/历史覆盖 10、盘中排名与完整窗口/运行口径 8、时点 1）；pool 只追加尚缺 25 键（`target_date`/`run_mode` 已登记）。`fund_flow_provider_by_symbol`（机内 dict 映射）及 `sampling_rule`/`broad_error`/`error`/`error_frame`/`consumed_facts`/`u08_position_t` 等自由文本与机内键仍被丢弃；不照抄 AST 全量、不扩到 U30/U26/U23/U24/U25。不改任何单元 `status` 判定/计数、评分/阈值/调度/Secret/Runner/通知/交易/U08/`runtime-data`。
- **接线**：`AGENTS.md` 新规则段、启动自检新段、`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES（36 → 37/37）与两个必需标记列表（223/223 → 227/227）、`tests/test_u13_diagnostic_coverage.py`（行为）+ `tests/test_u13_diagnostic_coverage_contract.py`（静态/双负向守卫）、`.github/workflows/test-pre-layout.yml` 精确 paths（231 → 234）与专项步骤、`docs/deployment.md` 第十四节「U13 资金事实诊断余量覆盖对齐契约入口（只读文档）」行、`PROGRESS.md` 第九十七段、`docs/self_learning/2026-12-30-u13-diagnostic-coverage.md`。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 下一次自然回执中 U13 coverage 诊断余量完整 / 生产验收互不冒充；`be4e746c` 属合并前运行只作缺口实证，与段 92/94/95/96 互不冒充；不 `run_now`/dispatch/rerun/cancel，不追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest。下轮候选（另立项）：U30/U26/U23/U24/U25 等单元 coverage 顶层键逐一取证，`22163013` 首次运行回执仍 UNKNOWN。
- **段 104｜`MULTI_AI_INDEPENDENCE_LEAK_HARDENING_001`｜多 AI 独立性泄露通道收口（2026-12-30）**：唯一契约 `docs/MULTI_AI_INDEPENDENCE_LEAK_HARDENING_CONTRACT.md`、只读视图 `ci/multi_ai_independence_leak_audit.py`、两组守卫测试、AGENTS/启动自检/preflight/workflow/deployment 第十七节/蓝图 §48.5 续节/PROGRESS 第一百零四段/自我学习档案。承接段 98 后排查的 Q1 可见性通道、Q2 平台托管模型口径、Q3 核对变继承、Q4 标注不可结构化，逐项处置为 R1 阶段任务纯跟进不追加推荐、R2 只读对账、R3 12-31 首跑清单、R4 架构能力 UNKNOWN 与重启条件。**状态分层**：契约已写 / 规则已接线 / prompt 已收紧 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 12-31 首次自然回执 / 每日自动执行生效 / 生产验收互不冒充；不改评分/阈值/调度/cron/Secret/Runner/通知/交易/U08/`runtime-data`，不 `run_now`/dispatch/rerun/cancel，不追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest。


## 2026-12-30｜段 105 U30 并线准入只读对账与 coverage 生效证据（`U30_MAINLINE_ADMISSION_AUDIT_001`）

- **权威文档**：`docs/U30_MAINLINE_ADMISSION_CONTRACT.md`（八节：对账与实测 / 实测缺口 / G1–G9 逐项准入事实清单 / 合并后首个自然回执 coverage 生效证据登记 / 行为与保护 / 硬边界与状态分层 / 接手清单 / 验证）。工程入口 `ci/u30_mainline_admission_audit.py`（只读、零裁决、fail-open、AST 解析不 import 注册表）。
- **蓝图依据**：`docs/blueprint.md` §48.5 第二个续节；不新增章号、不改写 §47/§48 既有结论。
- **缺口来源**：Owner「好，现在你去接管！把剩下的工作全部弄完」；上轮「U30 还不具备并入主线？」只读事实核对。实测主仓 `ed797c6`、云仓 `3ee7fb0f`、`runtime-data` `b87dee5a`（已不再是 `be4e746c`）、22 开放 PR（21 Draft）/9 开放 Issue、6 个任务首跑均为 12-31。
- **落地**：G1–G9 只读准入清单与重启条件；固化「代码在 main ≠ 已注册/已调度/已生产运行」「治理草图为未回写仓库的讨论稿」「workflow 测试路径 ≠ 运行组或调度」三条防误判口径；登记段 96/97/104 的 coverage 生效证据（64 键三层净化 0/0/1）。不改 `registry.py`/`PLANNED`/`ci/run_group.py`、不注册 U30、不启动 P6/P7、不触发任何运行。
- **接线**：AGENTS 规则段、启动自检段、`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES（42 → 47/47）与两个必需标记元组（231/231 → 235/235）、`tests/test_u30_mainline_admission_audit.py`（23 tests 行为）+ `tests/test_u30_mainline_admission_contract.py`（静态/双负向守卫）、`.github/workflows/test-pre-layout.yml` 精确 paths（244 → 249）与两个专项步骤、`docs/deployment.md` 第十八节、`PROGRESS.md` 第一百零五段、`docs/self_learning/2026-12-30-u30-mainline-admission-audit.md`、云仓资料权威回写。
- **状态分层**：代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / coverage 生效证据已核实 / U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收互不冒充；不 `run_now`/dispatch/rerun/cancel，不追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest。


## 2026-12-30｜段 106 coverage 漂移证据分层只读对账（`COVERAGE_DRIFT_EVIDENCE_TIER_001`）

- **权威文档**：`docs/COVERAGE_DRIFT_EVIDENCE_TIER_CONTRACT.md`（八节：对账与实测 / 真实缺口 / 四维分层定义与重启条件 / 为什么只做只读对账 / 行为与保护 / 硬边界与状态分层 / 接手清单 / 验证）。工程入口 `ci/coverage_drift_evidence_audit.py`（只读、零裁决、fail-open、AST 不 import 单元）。
- **蓝图依据**：`docs/blueprint.md` §48.5 第三个续节；不新增章号、不改写 §47/§48 既有结论。
- **缺口来源**：Owner「继续优化推进」；段 97 结尾「U30 24 键、U26 18 键、U23 15 键、U24 12 键、U25 19 键等逐项取证再单独立项」与治理审视报告「coverage 漂移 177 键，逐单元取证、只登记受控标量」都缺一张机器可判读的证据分层入口。实测主仓 `afc24417`、云仓 `1c958a21`、`runtime-data` `508d69e7`（37 份回执）。
- **落地**：四维合成只读视图，输出每单元 `ast_key_count` / `receipt_key_count` / `natural_runs` / `unregistered_ast_key_count` / `whitelist_gap_keys` / `tier` / `requires`；`policy` 固化不照抄 AST 全量、只登记受控标量、tier 是分类不是裁决；`market_all` 恒排除。实测 342 AST 键、155 未登记、**0 whitelist_gap**、`aligned 4 / no_receipt 7 / runtime_evidence_gap 21`。**不改三层白名单任何一条**。
- **接线**：AGENTS 规则段、启动自检段、`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES（47 → 52/52）与两个必需标记元组（235/235 → 239/239）、`tests/test_coverage_drift_evidence_audit.py`（18 tests 行为）+ `tests/test_coverage_drift_evidence_tier_contract.py`（静态/双负向守卫）、`.github/workflows/test-pre-layout.yml` 精确 paths（249 → 254）与两个专项步骤、`docs/deployment.md` 第十九节、`PROGRESS.md` 第一百零六段、`docs/self_learning/2026-12-30-coverage-drift-evidence-tier.md`、云仓资料权威回写。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 真实运行态历史 / 白名单登记 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收互不冒充；不 `run_now`/dispatch/rerun/cancel，不追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest。


## 2026-12-30｜段 107 U30 阶段证据等级汇合只读对账（`U30_PHASE_EVIDENCE_CONVERGENCE_001`）

- **权威文档**：`docs/U30_PHASE_EVIDENCE_CONVERGENCE_CONTRACT.md`（八节：对账与实测 / 真实缺口 / P0–P7 阶段证据等级定义与重启条件 / 为什么只做只读汇合 / 行为与保护 / 硬边界与状态分层 / 接手清单 / 验证）。工程入口 `ci/u30_phase_evidence_convergence.py`（只读、零裁决、fail-open、AST 不 import 单元）。
- **蓝图依据**：`docs/blueprint.md` §48.5 第四个续节；不新增章号、不改写 §47/§48 既有结论。
- **缺口来源**：Owner「继续U30优化推进」；U30 单元蓝图 28 节堆满 P0–P7 的 PR 合并 SHA、Actions Run / Job、一次性只读探针与合成 fixture 烟测，却没有机器可判读的证据等级汇合点；段 105 的 3 个 gate 是硬编码静态状态，段 106 只覆盖 coverage 键。实测主仓 `c36a70e5`、云仓 `fce7d752`、`runtime-data` `44198910`（38 份回执、无 U30）、22 开放 PR（21 Draft）/9 开放 Issue。
- **落地**：P0–P7 六类 `evidence_tier` 分类与重启条件（`ci_synthetic_fixture 1 / merged_in_main_code_or_test 2 / blueprint_declared_only 5 / natural_run_receipt 0`）、`evidence_refs` 线索、24 个 coverage 键不登记预分类（1/22/1，`registration_performed=false`）；`policy` 固化不照抄批量登记、蓝图声明不等于自然运行、CI fixture 不等于生产、并线需 Owner 单独授权。固化双负向口径：既不把「已合入/SUCCESS/通过 CI」报成已并线，也不因缺自然回执判代码未合入/违规。
- **接线**：AGENTS 规则段、启动自检段、`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES（52 → 57/57）与两个必需标记元组（239/239 → 243/243）、`tests/test_u30_phase_evidence_convergence.py`（19 tests 行为）+ `tests/test_u30_phase_evidence_convergence_contract.py`（静态/双负向守卫）、`.github/workflows/test-pre-layout.yml` 精确 paths（254 → 259）与两个专项步骤、`docs/deployment.md` 第二十节、`PROGRESS.md` 第一百零七段、`docs/self_learning/2026-12-30-u30-phase-evidence-convergence.md`、云仓资料权威回写。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / CI 合成 fixture / 一次性只读探针 / 蓝图声明 / 自然运行回执 / U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收互不冒充；不 `run_now`/dispatch/rerun/cancel，不追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest。


## 2026-12-31｜段 108 自然回执与交付链状态表只读对齐（`RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001`）

- **权威文档**：`docs/RECEIPT_DELIVERY_CHAIN_ALIGNMENT_CONTRACT.md`（八节：对账与实测 / 真实缺口 / 对齐定义与重启条件 / 为什么只做只读对齐 / 行为与保护 / 硬边界与状态分层 / 接手清单 / 验证）。工程入口 `ci/receipt_delivery_chain_alignment.py`（只读、零裁决、fail-open、AST 不 import/不修改 G1）。
- **蓝图依据**：`docs/blueprint.md` §48.5 第五个续节与 §47.6 G1/G3/G5；不新增章号、不改写 §47/§48 既有结论。
- **缺口来源**：Owner「继续优化推进」；G1 `ci/delivery_chain_status.py` 自述 `upstream receipts not wired into this view yet`、前 7 阶段恒 `unknown`，而 39 份自然回执已携带组/阶段/交易日/单元终态与 catchup_plan，却无一张视图与同日官方简报对齐。实测主仓 `54010665`、云仓 `2b553ff9`、`runtime-data` `9bcf8ef8`（39 份回执）、22 开放 PR（21 Draft）/9 开放 Issue。
- **落地**：输出 `g1` 12 阶段 / 前 7 upstream / `upstream_receipts_wired=false`、`receipts` 组阶段与 catchup 分布、`alignment`（`premarket_vs_closing_title`，`stale_input` 计数、`recommendation_total=0`、`g1_report_generated=ok`）、`stage_evidence_gap` 与 G3/G5 重启条件；四类 `phase_report_alignment` 是语义分类不是裁决，`policy` 五项标志。固化双负向：既不把简报存在报成 G3 闭环/微信实收，也不因 `phase=premarket` 或 `stale_input=true` 判生成失败/违规。
- **接线**：AGENTS 规则段、启动自检段、`ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES（57 → 67/67）与两个必需标记元组（243/243 → 257/257）、`tests/test_receipt_delivery_chain_alignment.py`（20 tests 行为）+ `tests/test_receipt_delivery_chain_alignment_contract.py`（静态/双负向守卫）、`.github/workflows/test-pre-layout.yml` 精确 paths（259 → 269）与两个专项步骤、`docs/deployment.md` 第二十一节、`PROGRESS.md` 第一百零八段、`docs/self_learning/2026-12-31-receipt-delivery-chain-alignment.md`、云仓资料权威回写。
- **状态分层**：代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 自然回执到达 / 报告已生成 / outbox queued / provider accepted / 微信实收 / G3 交付闭环 / 当日有效推荐证据 / G5 稳定性验收 / 生产验收互不冒充；不 `run_now`/dispatch/rerun/cancel，不追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest。


## 段 108 证据驱动升级｜U30 投产准入核销（U30_PRODUCTION_ADMISSION_RECONCILIATION_001）

Owner 04:58「以上问题，你需要同时解决啊，不解决这个，U30还是无法实际投产啊」：段 105 的 3 个 gate 曾硬编码为 `not_observed` / `UNKNOWN` / `UNKNOWN`，段 106 只看 coverage 键，段 107 只补汇合视图，**判读链未闭环**。本段同时做两件事：① 在 `ci/u30_mainline_admission_audit.py` 内新增 `evidence_driven_phase_status`，把三项状态改为从 U30 蓝图文本标记判读（实测 `ci_synthetic_fixture_only` / `license_not_verified` / `not_started`），`static_status_eliminated=true`，段 105 守卫同步期望键集并新增 2 条禁止硬编码回归的静态守卫；② 新增 `ci/u30_production_admission_reconciliation.py`，把段 105/106/107/108 四张只读视图合成一张核销表，9 个 gate 各带 `evidence_source` / `evidence_tier` / `evidence_state` / `requires`。唯一契约 `docs/U30_PRODUCTION_ADMISSION_RECONCILIATION_CONTRACT.md`。

**证据驱动判读链已闭合，物理投产前置未到达**：`production_readiness.status=not_adjudicated`、`owner_authorization_required=true`，六项前置为 Owner 单独授权、P2 许可、P7 评审、U30 自然回执、G3 微信实收、G5 稳定性验收；不得以文档、契约、测试或只读视图代替生产验收（§47.6 G5 / §47.8）。`adjudication=none`、fail-open、双负向：既不把硬编码已消除/四视图已汇合报成 U30 已投产，也不因仍缺证据判代码未合入/部署失败/违规。不改 `registry.py`/`PLANNED`/`ci/run_group.py`/单元代码/三层白名单/调度/cron/Secret/Runner/通知/交易/U08/`runtime-data`，不注册 U30、不启动 P6/P7，不 `run_now`/dispatch/rerun/cancel。



## 2026-12-31｜U30 P3 U14日K响应矩阵只读接线
- **代码入口**：`units/u30_cross_board.py::read_u14_kline_facts_for_members` 与 `analyze_u30_inputs`；只读U14 manifest及精确个股K线fact kind。
- **测试入口**：`tests/test_u30_cross_board.py`；覆盖manifest白名单、缺失基准显式UNKNOWN、非PIT诊断输出。
- **候选PR**：#473；仅接线代码与测试，PIT恒false，不注册/不调度/不生产运行。
- **运行数据限制**：runtime-data当前无 `market_kline_daily_sh000001`，故矩阵当前无法产生完整基准超额收益；U14指数日K来源资格另行研究。

## 2026-12-31｜U27跨日afterhours补跑目标日传递
- **代码入口**：`ci/run_group.py::run_units` 将 `target_day` 仅传给 `u27_display`；`units/u27_display.py::analyze` 用目标交易日生成报告与outbox日期。
- **测试入口**：`tests/test_u27_notification_pipeline.py`；覆盖12/31凌晨补跑target_day=12/30时文件名仍为12/30，以及runner传参。
- **合并状态**：PR #475 已合并（main merge commit `68ead3e1166cf04bbfbf650fca8c91b1b2689bbf`）；PR #477 已合并（最终main `753608fdc3c3e71cee6c0b2055f3227bd3f31823`）。最终main树与全量CI测试树相同，2868 tests / OK。自然跨日生产回执仍待观察。
- **证据**：Run `52809554166` / Job `163467477528` 证明target_day=2026-12-30而报告文件为`closing_brief_2026-12-31.md`；report outbox被`report_window_before`正确阻止。

## 2026-12-31｜U13资金证据可信度补强
- `docs/U13_FUND_FACT_QUALITY_CONTRACT.md`：U13来源时间、供应商首次观察血缘、待源发布/过期判定、行业资金失败分类与多源符号校验的权威契约。
- `docs/self_learning/U13_SECTOR_FAILURE_DIAGNOSTICS_001.md`：E-167/E-168/E-169相关根因、回归与证据边界；真实行业覆盖、供应商发布SLA和自然U13回执仍以最新生产回执核验。

## 2026-12-31｜U14观察时效与watchdog回执新鲜度
- `ci/run_group.py::_market_feed_observation_complete`：U14复用条件同时校验日期证据与观察年龄；跨源抽样时间缺失时使用组started_at作保守下界，过期/未来/非法时间fail-closed。
- `tests/test_watchdog_group_receipts.py`：覆盖75分钟边界、同日抽样新鲜/过期、缺失采集时间及U14刷新顺序。
- `docs/self_learning/2026-12-31-u14-watchdog-observation-age.md`：自然schedule与workflow_dispatch复现证据、E-171根因及生产验证边界。

## E-170｜U27 target_day安全回执
- 规则：`AGENTS.md` / `TARGET_DAY_SAFE_RECEIPT_001`。
- 调用入口：`ci/xiaoyi_full_mode_preflight.py` 的AGENTS与startup-selfcheck必需标记，配套`tests/test_xiaoyi_full_mode_preflight.py`负向测试。
- 实现与回归：`ci/snapshot.py::_safe_ci_date`、`_sanitize_ci_receipt`；`tests/test_snapshot_receipt_retention.py`必须通过`_stage`验证最终JSON。
- 学习档案：`docs/self_learning/2026-12-31-u27-target-day-safe-receipt.md`。

## E-172｜盘后watchdog目标Cron组识别
- 规则：`AGENTS.md` / `SCHEDULE_GROUP_AWARE_WATCHDOG_001`。
- 调用入口：`ci/xiaoyi_full_mode_preflight.py` 的AGENTS/startup-selfcheck必需标记，配套负向测试。
- 实现：`ci/schedule_guard.py` + `ci/schedule_registry.py::SCHEDULE_MAP`；`scheduled-run.yml` run-name输出Cron或manual group。
- 回归：`tests/test_schedule_loss_guard.py`、`tests/test_schedule_guard_api.py`。
- 学习档案：`docs/self_learning/2026-12-31-u27-report-readability-and-schedule-guard-hardening.md`。

## E-173｜U27新闻URL身份去重
- 实现：`units/u27_display.py::_news_dedupe_key`保留query参数，fragment不参与身份，显式port纳入host。
- 回归：`tests/test_u27_stale_source_separation.py::U27RenderValueGuardTests.test_news_dedupe_preserves_distinct_query_article_ids`。
- 学习档案：`docs/self_learning/2026-12-31-u27-report-readability-and-schedule-guard-hardening.md`。

## U14五指数离线规范化与E-174
- 实现：`core/index_kline_normalize.py`（纯离线，不含网络/持久化）。
- 回归：`tests/test_index_kline_normalize.py`，覆盖OHLC比较、零样本incomplete、单位证据、首次观察和交易日历。
- 资格审计：`docs/audit/u14-multi-source-index-fallback-qualification.md`；学习记录：`docs/self_learning/2026-12-31-u14-empty-compare-incomplete.md`。
- 准入规则：`AGENTS.md` / `U14_INDEX_PROVIDER_RIGHTS_GATE_001`，由preflight和负向测试强制检查。在线探针和生产接线不在本PR范围。

## E-175｜U14 prior observation PIT模式隔离
- 实现：`core/index_kline_normalize.py::attach_index_observation_metadata`仅复用同knowledge_mode且pit_eligible匹配的prior。
- 回归：`tests/test_index_kline_normalize.py::IndexKlineNormalizerTests.test_historical_prior_observation_cannot_be_promoted_to_pit`。
- 学习/资格档案：`docs/self_learning/2026-12-31-u14-empty-compare-incomplete.md`、`docs/audit/u14-multi-source-index-fallback-qualification.md`。

## E-176｜schedule-loss-guard直接入口导入
- 实现：`ci/schedule_guard.py`包导入优先，仅缺少顶层ci包时回退同目录`schedule_registry`。
- 回归：`tests/test_schedule_loss_guard.py::ScheduleLossGuardTests.test_schedule_guard_imports_from_direct_script_path`及`test_direct_workflow_command_runs_without_package_import_error`，后者实际执行workflow命令。
- 现场Run：`52950365276` / Job `163938252309`，未进入API检查/dispatch。

## E-177｜U30板块事件交易日连续性
- 规则：`AGENTS.md` / `U30_BOARD_EVENT_SESSION_CONTINUITY_001`，接入startup selfcheck/preflight。
- 实现：`units/u30_cross_board.py::_board_observation_session_interval`、`build_board_event_timeline`，复用`core.calendar`。
- 回归：`tests/test_u30_cross_board.py`覆盖质量、连续/非连续、日历UNKNOWN、休市日和缺失指标。
- 学习档案：`docs/self_learning/2026-12-31-u30-board-event-calendar-continuity.md`。


## E-178｜PIT前向结果标签（outcome-only）
- 实现：`research/pit_backtest/outcome_labels.py::forward_outcomes`，复用main已有PITBacktestEngine/OutcomeLabel/DataMode。
- 回归：`tests/test_pit_backtest_outcome_labels.py`，覆盖决策时间窗、交易日历、价格OHLC、连续窗口、标签成熟与代理入场。
- 学习档案：`docs/self_learning/2026-12-30-pit-forward-outcome-labels.md`。
- 边界：`entry_execution_is_proxy=true`、`actual_fill_proven=false`、`not_passed_to_strategy=true`；不证明真实成交、source_available_at或数据许可，不改变策略。


## U31跨单元精华提炼与特别推荐（Owner最新统一口径）
- 全局目标权威：docs/blueprint.md §48.7（两个不同合格业务单元正式触发即基础特别推荐；四周期为并行解释/评分支线）。
- 系统架构地图：SYSTEM_OVERVIEW.md §8。
- U31输入/输出与实现边界：docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md。
- U31单元职责与实施阶段：docs/unit_blueprints/U31-cross-unit-resonance.md。
- 跨单元理由融合设计：docs/U31_CROSS_UNIT_SYNTHESIS_ARCHITECTURE.md。
- 演进任务与全系统一览：PR #525候选 docs/blueprint-evolution/31-unit-system-evolution-blueprint-proposal-2027-01-01.md §10、31-unit-system-evolution-matrix-2027-01-01.md §H；未合并前不冒充main权威现状。
- 当前实现状态：PR #532候选；未注册/未调度/未部署/未生产验收。实际状态按最新PR HEAD、CI和registry回读。


- U31矩阵决策适配层候选：core/u31_matrix_decision_adapter.py（消费调用方提供的只读registry manifest与矩阵快照；未接CLI/生产）。
- U31适配层验收：tests/test_u31_matrix_decision_adapter.py（14项测试；最终精确HEAD CI以PR #532记录为准）。

## U31动态维度与全局自我学习权威关系（2027-01-01）

- **U31现行基础入口**：`docs/blueprint.md §48.7`，同一标的两个不同合格独立业务单元正式触发；四周期/动态维度不作为基础门槛。
- **动态维度结构契约**：`core/u31_dynamic_dimension_contract.py`、`tests/test_u31_dynamic_dimension_contract.py`、`docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md §18`；validator不计算评分、不认证事实。
- **U31→自我学习系统接口**：`docs/U31_SELF_LEARNING_SYSTEM_INTERFACE.md`；U31研究档案只向全局自我学习系统开放，只读索取，无写回/控制；当前未连接运行时。
- **全局学习权威索引**：中央仓`liyinghui0002/ai-cloud-workstation:GPT_SELF_LEARNING_INDEX.md`；全局通用库只收录脱敏可迁移方法，A股专属策略/标的/交易知识留在业务域。
- **历史兼容**：旧“两个周期门槛”“固定4×25”及“U31不评分/不排名”表述分别属于被替代的早期决策、兼容模型或只读原型阶段；不得作为当前最终目标。


## 2027-01-02｜分支隔离归档引用恢复核验（只读）

- `docs/branch-quarantine-manifest.json`记录13条精确archive refs；本轮GitHub远端refs API复核13/13与`expected_sha`一致。
- 11条状态仍为`eligible`，没有`quarantined_at`，不启动50天保留期；2条既有`quarantined`条目的原始时间戳不变。
- `eligible`且已存在精确archive ref仅代表可进入后续人工确认；不得自动转为quarantined或删除源ref。
- 回归测试：`tests/test_branch_quarantine.py`覆盖missing-source/archive hold与restored-exact-archive read-only readiness。


## 2027-01-02｜当前main合并与状态权威

- 全局实施/单元数量/动态WHAT与U31基础特别推荐：`docs/blueprint.md` §46、§48.7–§48.8。
- U30当前实现/许可/PIT边界：`docs/unit_blueprints/U30-cross-board-discovery.md`；PR #568已合并，仍未注册/调度/生产。
- U31当前实现/剩余工作：`docs/unit_blueprints/U31-cross-unit-resonance.md`、`docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md`、`docs/U31_CROSS_UNIT_SYNTHESIS_ARCHITECTURE.md`；PR #571已合并，仍未注册/调度/生产。
- PIT outcome-only前向标签：`research/pit_backtest/outcome_labels.py` 与 `docs/self_learning/2026-12-30-pit-forward-outcome-labels.md`；PR #570已合并，代理成交不证明真实成交。
- 分支归档引用：`docs/branch-quarantine-manifest.json` 与 `docs/self_learning/2026-12-31-branch-quarantine-archive-recovery.md`；PR #572已合并，13/13 exact SHA，eligible不等于quarantined。
- 代码验证基线（PR #572合并后、PR #573文档同步前）：`af5a66e7380e4d67f7df36d4f0203fae3738808b`，Core 3,323 tests / OK，manifest 29/0/2；PR #573文档同步HEAD须独立通过精确HEAD CI。状态分层见`PROGRESS.md`与`docs/MULTI_AI_OPEN_ITEMS_LEDGER.md` §10–11。


## 2027-01-02｜PR #574与可选官方资讯适配器候选

- PR #574已合入main（merge `0911748809c004373b970199293296687f1a7ece`）：只增加与当前main PIT outcome函数契约一致的隔离回归测试；精确HEAD 3,327 tests / OK，不表示真实历史PIT/样本外验收。
- PR #575：CNINFO/NBS/CSRC/MIIT可选元数据适配器候选，精确HEAD 3,343 tests / OK；未接入业务单元/调度，许可、频控和真实稳定性未验证。
- PR #576：当前main状态同步的重建候选；PR #573已按superseded关闭；PR #576为当前主线同步候选。


## 2027-01-02｜PR #576当前主线状态同步合入

- PR #576已合入main（merge `aa54e829e891e72b5b22af1a43ed54504795833d`），同步U30/U31状态、架构总览、多AI待办清单和权威索引。
- 精确HEAD `dabccc20f4482e31d43e54b212d8502fd33074b8`：U28 3,328 tests / OK；U27通知安全SUCCESS；Freshness SUCCESS；manifest 29/0/2。
- PR #519/#528/#573已按superseded关闭；PR #574/#576已合入。
