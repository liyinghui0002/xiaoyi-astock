# 自我学习箱｜U30 P3成员日期与来源时间双重对齐

- 规则 ID：U30_P3_MEMBERSHIP_AND_SOURCE_TIME_ALIGNMENT_001
- 日期：2026-12-30
- 范围：U30尚未接线的当前成员K线响应诊断纯函数；不改变生产行为。

## 一、发现的问题

1. 纯函数接收显式成员交集和研究as_of，但旧实现未校验membership_snapshot_date，可能把早于或晚于研究日期的成员快照用于“当前成员”响应。
2. K线来源时间只校验source_available_at的日期，任意同日时间均可通过；这与U14真实写入的保守代理格式不一致，可能把错误时间标注成合格代理。
3. 即使来源守卫失败，旧输出仍无条件写入conservative_eod_proxy_not_verified_publication_time，质量字段可能与实际拒绝原因不一致。

## 二、可复用规则

- 当前成员回顾性诊断必须要求成员快照日期与研究as_of完全一致。缺失/无效、过期、未来快照一律UNKNOWN；不得自动向前沿用或使用未来快照。
- U14当前写入的保守代理是精确字符串YYYY-MM-DDT15:00:00+08:00，并配套trade_date_only_conservative_eod。U30校验完整字符串及字段标记，不得只截取日期。
- 代理通过只表示字段符合U14内部契约，不代表供应商真实发布时间，也不使历史数据成为PIT。
- 任一股票或基准K线来源守卫失败，source_time_quality必须是unknown_or_unverified；只有两者均通过才可声明conservative_eod_proxy_not_verified_publication_time。
- 保留当前成员关系不回填历史、historical_membership_verified=false、pit_eligible=false的强制边界。

## 三、接入与验证

- 实际调用入口：units/u30_cross_board.py::build_current_member_kline_response_matrix → _u30_kline_close_map。
- 回归入口：tests/test_u30_cross_board.py，新增非规范日终时间戳拒绝测试，以及成员日期缺失/过期/未来拒绝测试。
- 该函数目前未接入U30自动分析、事实读取或生产调度；本规则只保护被显式调用的纯函数。
- 变更同步到docs/unit_blueprints/U30-cross-board-discovery.md和docs/audit/u30-p0-dependency-audit.md。历史回执：r10/r11/r12分别由PR #340/#344/#345承接后关闭为superseded；当前候选为PR #347/r13，最终HEAD全仓CI与Freshness以PR #347 Conversation为准。r1–r9旧分支尚未逐一完成依赖/Blob审计，不声明已清理；任何新提交均须重新核验，不沿用旧HEAD结果。

## 四、测试口径纠偏

- 第一次回归执行中，新增断言把“股票缺少一个基准观察日”错误地要求为source_time_quality=unknown_or_unverified；CI失败1项（1274 tests，1 failure）。
- 根因：混淆了来源时间契约与窗口覆盖完整性。股票/基准所有已存在bar的来源时间戳都符合U14保守代理格式时，source_time_quality仍可为conservative_eod_proxy_not_verified_publication_time；但缺失日期对应窗口状态仍必须UNKNOWN、收益为空。
- 修正：缺日测试验证窗口coverage unknown，但保留合格的来源时间质量；非规范15:01时间戳测试单独验证source_time_quality=unknown_or_unverified。没有放宽数据校验。


## P2 schema-only增量（2026-12-30）

为避免把采集时间误当供应商数据时间，新增`evaluate_membership_temporal_provenance`纯校验函数，并在当前成员适配器返回中附带`temporal_provenance`诊断。完整时间证据必须满足：provider_data_date有效；source_timestamp、source_available_at、collected_at、as_of均为完整带时区时间且顺序不倒置；snapshot_atomic=true；source_time_verified=true；valid_from明确，valid_to明确或显式valid_to_open_ended=true。first_seen_at/last_seen_at只记录系统观察边界，不能推导valid_from/valid_to。

初版12项回归覆盖：完整合成元数据、开放区间显式声明、first/last不替代valid_from、date-only/naive时间拒绝、source_available_at晚于as_of、source_timestamp晚于available_at、非原子/未验证来源、有效区间倒置、观察顺序倒置、采集晚于as_of、provider_data_date晚于as_of、date-only as_of拒绝；另补3项覆盖unverified/proxy来源质量与provider_data_date别名回退，合计15项。

当前Sina真实返回仍缺provider_data_date、source_timestamp、source_available_at和provider有效区间，且分页非原子；因此实际适配器输出仍是UNKNOWN/NON_PIT。该纯函数不执行网络请求、不持久化、不验证许可；即使合成fixture通过，也不能据此启用真实P2采集。


### P2 schema边界补充（2026-12-30）

provider_data_date为空字符串时才回退到显式data_date；来源质量标签为unverified或包含proxy/estimated时，即使source_time_verified误为true也不得通过。回归测试覆盖unverified、collection_date_proxy和空provider_data_date别名回退。


## r14断点续传：PR #348合并后的最新main迁移（2026-12-30）

- 读取main最新提交：PR #348 merge `9a1a10cd4c57b0f21aae83e5f9cbab562770b7e9`；PR #348只改11个资金态度/共享规则/进度文件，与U30九个专属路径无重叠。
- r13 HEAD `abbbad6a7ae3a819b4759d58f4f50c1a510ecfc3`相对最新main落后5个提交。r14直接从新main创建，选择性迁移九个U30文件，不复制任何共享进度/规则/蓝图/部署文件，也不改U13/U14/core/pool。
- U30已有功能复用清单：U13的`aggregate_fund_flow_windows`负责3/5/10/20日窗口聚合；U14负责公开K线/板块facts；U30只负责跨板块成员关系与响应诊断。资金窗口不可见是`core/pool.py`的父路径限定白名单问题，Issue #61 comment `8200514070`已提出契约；截至本次回读无接单/实现回执。不得在U30复制聚合算法或读私有库。
- r14迁移本身不增加数据源请求、持久化、调度或生产接线。P2许可与可信成员有效时间未解决，持续采集/归档继续暂停；P3 K线结果保持描述性、非PIT，不产出龙头排名或交易信号。
- r13旧HEAD测试不能作为r14验收；必须对r14最终HEAD重跑全量CI、治理预检/manifest及Freshness。PR #347在r14验证完成前保持未关闭。


## r14 Freshness失败复盘与r15纠偏（2026-12-30）

- 现象：PR #349/r14全量单测Run `52638363065`成功（1451 tests / OK；manifest 29/0/2），但Freshness Run `52638362969`失败。
- 日志证据：PR base/main为`d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`，PR head为`9affc86ef43dbfbb47ea1b958493daa858859c5d`，ahead=9 / behind=1；原因`pull_request_head_is_behind_or_diverged_from_target_base`。
- 根因：r14分支从`9a1a10c`起步后，另一条线提交仅更新PROGRESS.md的`d548f5c`进入main。分支创建时比较是0 behind，但PR事件执行时已落后1；因此“分支创建时fresh”不能替代“PR事件时fresh”。
- 纠偏：r15直接从`d548f5c`最新main创建，只选择性复用r14九个U30文件，不复制共享PROGRESS/规则/蓝图/部署，也不修改U13/U14/core/pool。r15当前9 ahead / 0 behind。
- 预防：每次打开/刷新PR后，必须读PR事件Freshness日志中的`base_sha_from_event`、`head_sha_from_event`、behind与reasons；若main在分支创建后推进，即使无文件重叠也应重新基于最新main选择性承接。不能用创建分支时的compare冒充最终Freshness。
- r14测试成功仍保留为历史有效事实，但不验证r15；r15必须重新跑最终HEAD全量测试、preflight/manifest和Freshness。


- PR #350为r15最新main候选，创建时HEAD `74427d0758d21661196b8d9e7b6a153ab5c1e934`，base `d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`，9路径、11 ahead / 0 behind。所有验证均等待PR事件绑定最终HEAD后再记录。


## r15精确HEAD验证及旧PR收敛（2026-12-30）

- PR #350/r15 head `9f24b20a1c8bb61316121c7f1f7f82a4f6be3546` / base `d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`：13 ahead / 0 behind，9个U30路径。
- Run `52638901839` / Job `162895476198`：1451 tests / OK；preflight 21/21 files、101/101 markers；manifest 29 units / 0 errors / 2 warnings。
- Freshness Run `52638901894` / Job `162895476226`：base/head精确匹配，behind=0、reasons=[]。
- Test checkout merge-ref `a0451b5873cc18bfdac67838eaf57a8f98cb2f2a`，expected PR head为`9f24b20a1c8bb61316121c7f1f7f82a4f6be3546`；明确区分merge-ref与head SHA。
- r15验证后，PR #347/r13、#349/r14均作为已替代候选关闭not_planned，不合并；分支保留审计引用（工具无删除动作）。PR #350仍Open/未合并。
- 本次仅更新U30自有审计/学习文件；任何这次更新产生的新HEAD仍需重新测试，不沿用上面的旧HEAD回执。


## r15最终审计更新前的回执与前序PR关闭（2026-12-30）

- PR #347/r13 comment `8203712829`后关闭为not_planned；PR #349/r14 comment `8203714952`后关闭为not_planned；均未合并。分支保留审计引用，工具无删除动作。
- r15 HEAD `2ff46810b9077cd3ec2b3397f529a37792272320`：full suite Run `52639135268` / Job `162896261696` SUCCESS，1451 tests / OK；preflight 21/21 files、101/101 markers；manifest 29 units / 0 errors / 2 warnings。Freshness Run `52639135262` / Job `162896261810` SUCCESS，base `d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`、head `2ff46810b9077cd3ec2b3397f529a37792272320`、15 ahead / 0 behind、reasons=[]。
- Test checkout merge-ref `2103aca67a203b1f40dcd8dd822eb3bd5b633f42`，expected PR head `2ff46810b9077cd3ec2b3397f529a37792272320`。本次档案提交会改变HEAD，因此需要再跑一次最终head验收。


## P3复用U13发布摘要的只读消费端（2026-12-30）

- main实际净化函数已回读：flow_windows容器被允许，数字交易日键3/5/10/20不在parent_key=flow_windows动态白名单内，故窗口值被剥除。Issue #61 comment 8200514070对这一缺口和更深层嵌套合同已有父路径限定方案。
- U30不再只等待共享池改动：先完成自身消费端。U30通过ctx pool API的read_output读取u13_fund_flow最新公开输出；调用既有U13窗口结果，不导入/复制aggregate_fund_flow_windows，不读私有SQLite。自动consumed_output_refs由UnitBase既有机制记录。
- 新纯函数校验payload.target_date与as_of、3/5/10/20完整度、provider_contract/CNY、连续性统计和每日方向序列。当前main净化后容器为空，返回horizons_not_publicly_visible；未来如果窗口出现但嵌套字段缺失则window_contract_incomplete；目标日期错配或不在U13 active前10也显式UNKNOWN。
- 公开摘要未包含knowledge_mode及逐窗source_available_at/collected_at，故即使完整合成fixture通过，也强制pit_eligible=false；不能用published_at推断来源可用时间。U30没有做重新聚合fallback。
- 新增7项U30回归测试；过滤负例直接调用当前main的pool.safe_public_payload，不再手工伪造空容器，证明flow_windows容器保留而3/5/10/20数字键被剥除。共享pool/U13修改仍由Issue #61责任方完成，U30不修改共享文件。最终HEAD全量CI、preflight/manifest和Freshness待重新验证。


## U30复用U13窗口发布摘要的精确HEAD测试回执（2026-12-30）

- PR #350/r15 head `aea07063749d53794c9a7139c5a1e187e3506976`，base `d548f5cf8bd9b5e6c4ae2bcae594d25b4733e90c`，24 ahead / 0 behind，9个U30路径。
- Run `52640782381` / Job `162901754538` SUCCESS，1458 tests / OK；新增7项U13窗口消费测试通过。Preflight 21/21文件、101/101标记；manifest 29/0/2。
- Freshness Run `52640782394` / Job `162901754772` SUCCESS，base/head精确匹配、behind=0、reasons=[]。
- 测试merge-ref `3ef1993e7093148af86eb816f0e2217aeb0b53c4`，expected PR head为`aea07063749d53794c9a7139c5a1e187e3506976`；测试隔离回执shared_pool_written=false、production_state_written=false。
- 本次审计写入将形成新HEAD，必须再次运行最终HEAD CI/Freshness，不能沿用本节旧SHA结果。


- 进一步将净化负例改为直接调用当前main的`pool.safe_public_payload`，以真实递归过滤器验证numeric horizon缺口；没有修改共享池实现。
 
## r16主线迁移与公共U13窗口回归纠偏（2026-12-30）

### 发现
PR #354的父路径限定白名单已合入main（merge commit `56192f6fd4aeb2b849d698d6432307289312b9a8`）。旧U30测试仍断言`safe_public_payload`会剥除数字期限键，这个断言在共享接口修复合入后已经过时；如果保留，会把正确的新契约误判为失败，也会让Unit级消费测试绕过真实公共净化边界。

### 规则
- 每次共享接口PR合入后，消费者单元必须用当前main真实净化函数回归，不得沿用旧过滤行为作为永久预期。
- 对U13公开窗口，验证3/5/10/20期限键及受限嵌套字段经过`safe_public_payload`后仍可消费；未知期限/自由文本/未授权嵌套字段仍必须被剥除。
- 公开窗口可消费不等于严格PIT：逐窗source_available_at、collected_at及knowledge_mode缺失时，U30仍必须保持`pit_eligible=false`。
- Unit级测试的pool.read_output fixture必须代表已经过公共净化的输出，不得用未净化原始payload假装真实公共接口。

### 实际调用入口与回归
- 调用入口：`units/u30_cross_board.py::U30CrossBoard.analyze`通过`ctx["pool"].read_output("u13_fund_flow", mode=self.mode)`读取。
- 回归入口：`tests/test_u30_cross_board.py::test_current_shared_pool_filter_preserves_numeric_u13_horizons_and_reader_consumes`及`test_u30_unit_reads_u13_output_through_public_pool_api`。
- r16基于main `56192f6fd4aeb2b849d698d6432307289312b9a8`，只迁移九个U30路径；本次回归代码仍需精确HEAD CI验证。


## P4跨单元角色状态机与成员查询双门（2026-12-30）

### 发现
U01/U02/U03已经发布可供其他单元读取的公开候选摘要；各自评分口径和策略目标不同。若U30直接合并分数或将同一股票同时出现解释为独立共识，会制造虚假统一排名。U03的策略候选也不能单独证明历史老龙头身份。

### 规则
- 只读上游公开输出；以`payload.fact_ref.data_date`与U30 as_of精确对齐，不用published_at或系统日期代替行情事实日。
- 仅并列记录来源单元、来源分箱和策略角色；不同分数不比较、不平均、不投票。
- 状态仅描述角色变化，缺席对象只留一个周期的观察标记；不推断龙头确认/被替代/资金独立共识。
- 上游输出日期缺失或错配时fail closed；U03策略角色显式标注身份未核验。
- P2成员实时查询必须同时有enable_member_lookup与membership_data_use_authorized两个显式开关；默认关闭且请求上限2板块×2页×20条；回放永不触网。此代码门不替代数据许可。

### 实际调用入口与测试
- 入口：`U30CrossBoard.analyze`读取`u01_leader`、`u02_second_leader`、`u03_old_leader`公开输出，并从`u30_cross_board`公开输出历史读取上一版watchlist。
- 纯函数：`build_leader_competition_watch`。
- 测试：角色聚合且不比较score、日期错配拒绝、角色扩张/收窄、缺席一次性标记、交叉成员同日门、公共池净化器保留watchlist且无score；另测试成员实时查询必须双门授权和请求上限。
- 当前为候选实现；需精确HEAD全量CI/Freshness验证后才可标记P4通过。


## P4精确HEAD验证与合并回执（2026-12-30）

- PR #359 source HEAD `9befe2c4c71a28094c401077da280f07d044b76a`已合入main，merge SHA `7f63da209c9d114fe61f14d6919f40ce9b7beb31`。
- Run `52648028637` / Job `162926099571`: 1572 tests / OK；新增P4角色/状态测试、公共watchlist净化兼容和成员查询双门测试通过。Freshness Run `52648028662` / Job `162926099322`: 7 ahead / 0 behind、reasons=[]。
- P4当前为代码与测试已合并；因U30未注册/运行，U30自身输出历史尚未实际积累，不能宣称动态状态已在真实环境验证。
- P2的双门是防误触的代码保护，不是供应商许可证明；没有书面/明确授权前不得开启成员实时查询、持续采集或持久化。


## P5防重复：发现共享PITBacktestEngine后停止本地平行门（2026-12-30）

### 发现
PR #38已存在通用PITBacktestEngine与run_unit_with_pit适配器。U30若再实现完整的本地PIT回测/账本/回放时钟，会形成两套证据时间权威并造成未来不一致。

### 规则
- U30 P5只写业务适配器，不复制EvidenceRecord、UniverseSnapshot、OutcomeLabel、PITBacktestEngine、账本或ReplayContext机制。
- PR #38必须先基于当前main做选择性集成，不能整支合并；优先解决账本已有行哈希校验/并发锁、全局ERRORS编号迁移，并保留当前main U26/U13契约。
- U30适配时必须将成员快照、U13资金窗口、U14行情事实映射为共享EvidenceRecord/UniverseSnapshot，并使用mode=test适配器与精确code/parameter SHA。
- 无provider_data_date/source_available_at/collected_at/valid_from/valid_to/knowledge_mode时，不能凭data_date或系统观察时间推断PIT；P5继续阻塞。

### 实际处置
探索分支`feat/u30-p5-pit-replay-readiness-gate-20261230`未提交PR、未合并、未通过精确HEAD CI；发现共享PR #38后停止该平行通用gate。该分支不作为main实现。后续待共享引擎选择性集成后，再写U30适配器和严格PIT数据样本。


## GitHub Contents API必须显式传branch：P6误写复盘（2026-12-30）

### 根因
一次create_file调用省略branch参数，GitHub Contents API默认写入main。工具调用成功不代表写入目标正确。该错误只增加了一个测试文件，没有修改运行逻辑，但绕过了PR流程。

### 立规
- 每次create_file/update_file/delete_file都显式传入branch，不允许依赖默认值。
- 写入前重新读取main SHA和目标branch HEAD；写入后读取返回commit SHA、目标branch HEAD、compare和changed files。
- 若默认分支发生意外写入，立即停止该线后续写入；最小范围revert PR，待回读确认后在正确feature branch重做。
- 将规则写入AGENTS.md，作为后续真实操作入口约束；不把聊天记忆当自动钩子。

### 实际恢复
- 误写commit `5bbe0b19215c4029ee82ff30e4769cd63503d525`仅新增test-only文件。
- PR #363通过单文件revert移除，merge SHA `27556dc67d6ae8cb925e962425a2bdecfff1f417`。
- P6 r2 branch重新创建文件，create_file显式传branch；PR #364已合入，精确HEAD Run `52650898999` 1638 tests / OK，Freshness Run `52650899076`通过。


## P6真实UnitBase mode=test烟测已通过CI（2026-12-30）

- PR #364 source HEAD `212c5f9da45a33c2f82a7991593de300d59b00e7`，merge SHA `8ec2e37cfdac54ac87db188b01281edfb3cb239a`。
- Run `52650898999` / Job `162935614909`：1638 tests / OK；Freshness Run `52650899076` / Job `162935615233`通过。
- `tests/test_u30_isolated_mode.py`通过UnitBase.run两次验证公开池输出与历史状态；第一次`newly_observed`，第二次`role_expanded`；仅临时`state.test.sqlite`和`shared_pool-test`，normal state/pool不存在。
- 这是合成fixture的CI隔离烟测，不是实时行情/生产环境。P5仍复用PR #38共享PIT引擎，数据时间证据未满足；U30未注册/未调度。


## 本轮多线续接状态（2026-12-30）

- 远端main基线：`ba074a429f4f14ce0114f7f62aafa0176a6595e6`。U30仍未注册、未调度、未生产运行。
- P2：回读新浪财经官方用户协议与官方MCP仓库README后，确认当前没有足以支持自动化成员抓取/长期归档/站外展示的明确许可依据；维持暂停。官方MCP/API声明不支持商用；具体个人非商业使用、频率、保存期限与展示限制仍需按产品条款核验。来源链接见U30 P0依赖审计本轮补记。
- P3：U13 3/5/10/20公开窗口现已可消费（PR #354合入），但逐窗source_available_at/collected_at/knowledge_mode仍未进入公开摘要；U30保持PIT=false。K线响应诊断仍未接入自动分析。
- P4：PR #359已合入；真实运行态历史未产生。P6：PR #364隔离mode=test烟测已合入；真实数据运行/生产调度未验证。
- P5：共享PIT引擎核心已由PR #391合入main（merge `e795b879ac3de91a6a6de917ce78c52a124cd208`；源HEAD `1c6c9643d29e69461986d2479dcc328ec9e453bc`）；精确HEAD 2311 tests / OK、manifest 29/0/2、Freshness SUCCESS。该PR仅合入引擎核心和专项测试，不含OutcomeLabel账本、U30 adapter或run_unit_with_pit接线。PR #396已合入main，追加侧E-101 tampered-row校验、LOCK_EX、读取侧LOCK_SH、整本fail-closed与JSONL末行修复已通过CI；但U30 adapter仍受ReplayContext字段和UnitStore事件时间兼容问题阻塞，严格PIT数据源仍缺失。
- P7未开始。所有上述状态均不改变生产registry、schedule、runtime-data、通知、交易或U08。
