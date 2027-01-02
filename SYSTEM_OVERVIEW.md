# 小艺选股系统架构总览

- 核验基线：`liyinghui0002/xiaoyi-astock` main `aa54e829e891e72b5b22af1a43ed54504795833d`（2027-01-02）；旧基线`d8b63aa...`仅作历史快照。
- 本文是代码/工作流架构地图，不是实时运行报告；当前进度、自然运行、PR和生产状态以`PROGRESS.md`及对应精确Run/Job/回执为准。
- 旧PR #25的“27个单元”描述是2026-12-22历史快照，已被当前注册表替代。

## 1. 仓库定位与业务边界

- `xiaoyi-astock`是小艺选股业务主仓，不等于多仓库体系的全局公共控制仓。跨仓操作前先读`docs/cross-repository-architecture.md`与`docs/deployment.md`。
- 单元负责自己的业务分析、评分、候选/观察状态和私有状态；共享池只承载白名单公共事实/公开输出引用，不构成中央业务裁决器。
- 风险提示不否决其他单元；单元间可以互相提供线索，但不得覆盖其他单元的业务结论。
- U08 Position-T属于私有持仓路径，绝不在公共Runner运行；不得把私有持仓或数据库复制到公共仓/runtime-data/公共Runner。

## 2. 当前注册表与单元数量

当前main的`registry.py`实证：

- `UNITS`：29个注册实现类。
- `PLANNED`：29个登记规划项。
- 注册范围为U01–U29，其中U28是低位预布局研究观察单元，U29是早期风险观察单元。
- `units/u30_cross_board.py`文件存在，但U30**未**加入`registry.py:UNITS`、`PLANNED`或`ci/schedule_registry.py:GROUPS`；当前不能称为已注册、已调度或生产运行。
- `units/`目录中的辅助文件（例如U13窗口适配、U29生命周期辅助模块）不等于额外注册单元。单元数量必须读取`registry.py`，不能按文件数推断。

## 3. 三类真实执行入口

### 3.1 单元CLI

- `python3 cli.py list`从`registry.py`读取注册表。
- `python3 cli.py run <unit_id>`直接实例化并运行指定单元；`--test`使用测试模式。
- `python3 cli.py run all`按`ORDERED_IDS`顺序循环，不是并行执行。该CLI是本地操作入口；其外围异常处理与公共Runner的`ci/run_group.py`不同，不要把CLI的单次失败隔离能力夸大为分组Runner语义。
- CLI的`all`包含注册单元U08；只可在有权访问私有数据的私有环境使用，禁止在公共Runner执行。

### 3.2 UnitBase基座

`core/unit.py:UnitBase`为每个单元提供：

- 独立`data/units/<uid>/state.sqlite`；`mode=test`使用`state.test.sqlite`。
- 单实例文件锁（`flock`）、单元周期/阶段校验、独立run receipt、自检与状态持久化。
- `analyze`异常会记录为该单元`failed`回执，不直接向外传播。
- UnitBase本身不代表整个Runner的并发调度器，也不保证基座构造/关闭、Runner环境或workflow级错误均被隔离。

### 3.3 公共分组Runner

`ci/run_group.py`读取`ci/schedule_registry.py`的`GROUPS`与`SCHEDULE_MAP`：

- `run_units()`按传入UID列表逐个`for`循环执行；构造、运行、关闭异常均转为单元级回执并继续后续单元。
- `PRIVATE_NEVER_CI={"u08_position_t"}`，公共Runner在启动前过滤U08。
- `group=all`只允许`mode=test`；normal模式会在创建状态目录前拒绝。
- watchdog根据当天回执和计划窗口计算catchup groups；它是补跑/对账控制器，不替代单元自身决策，也不能保证GitHub schedule事件永不丢失。

### 3.4 能力矩阵：独立入口不等于并发调度

| 能力 | 当前代码核验 | 不能据此声称 |
|---|---|---|
| 单个业务单元独立启动 | CLI可直接按UID实例化指定单元 | 未经目标单元真实运行，不代表该单元所有依赖均已可用 |
| 单元状态与运行隔离 | 独立UnitStore、测试库、单实例锁 | 不等于多节点并发、高可用或分布式锁 |
| 单元分析异常局部隔离 | UnitBase捕获`analyze`异常并写failed回执，分组Runner继续处理后续UID | 基座构造/关闭、Runner或workflow级异常仍需单独审计 |
| 同一分组执行 | 当前按列表顺序串行逐个运行 | 不应称为组内并行 |
| 多个定时触发 | workflow concurrency共用一个并发组，默认仅一个pending，后续pending替换前一个 | 不应称为所有触发都耐久排队或FIFO |
| 定时端到端自动执行 | workflow配置了schedule与workflow_dispatch | 需最新SHA的自然schedule事件和成功回执才能标记已实证 |

本次只补齐运行契约说明，不改变调度、并发、cron、业务单元顺序或策略逻辑。U08 Position-T仍由公共Runner排除；真实持仓只允许在用户私有环境运行。

## 4. 调度语义：组内串行、workflow级排队

### 4.1 两处权威映射

- `.github/workflows/scheduled-run.yml`定义UTC cron与workflow_dispatch。
- `ci/schedule_registry.py`的`ACTIVE_SCHEDULE_MAP` / `SCHEDULE_MAP`将cron映射到group，`GROUPS`定义每组单元顺序；新增/修改cron必须同步修改并测试映射。
- 北京时间=UTC+8；不得用当前时钟猜测历史事件所属组，应读取workflow event schedule与真实回执。

### 4.2 真实并发语义

workflow设置：

```yaml
concurrency:
  group: xiaoyi-runtime
  cancel-in-progress: false
```

**重要：这里没有配置`queue: max`，因此GitHub Actions使用默认`queue: single`语义：同一并发组最多1个运行中、1个pending；新触发到来时，已有pending会被取消并由新pending替代；`cancel-in-progress: false`只表示不取消当前运行中的run，不代表所有待执行触发都会保留，也不构成可靠FIFO队列。** 官方语义见GitHub Actions concurrency文档。故当前设计能避免两个运行中实例重叠，但可能合并/丢弃中间pending触发；watchdog catchup是补偿机制，不是耐久事件队列。

即使workflow层允许不同组触发，`ci/run_group.py:run_units`内部仍按列表顺序串行运行单元。准确描述应为：

- 单元状态/数据库/锁相互隔离；
- 同一分组的单元按顺序执行；
- 同一workflow concurrency组最多1个运行中+1个pending；新pending会替换旧pending，不能声称所有schedule触发均排队保留；
- watchdog按回执做幂等判断与补跑，但不是耐久事件队列；
- 不应将“单元独立”写成“当前Runner无排队并发”或“所有触发FIFO执行”。

### 4.3 当前分组速览

| Group | 当前注册单元顺序（摘要） | 备注 |
|---|---|---|
| `premarket` | U15、U16、U27 | 盘前回顾/预热/展示 |
| `auction` | U14、U17 | 公共行情后集合竞价 |
| `intraday` | U14、U13、U01、U02、U06、U09、U11、U18、U19、U20、U27 | 盘中刷新组；watchdog节流 |
| `daily` | U14、U13、U03、U04、U05、U07、U10、U29 | 日频与早期风险观察 |
| `close` | U14、U13、U21、U27 | 尾盘观察 |
| `afterhours` | U14、U13、U22、U23、U26、U27 | 收盘归档/复盘/学习/展示 |
| `weekly` | U12、U24 | 周评估 |
| `monthly` | U25 | 月度复盘 |
| `prelayout` | U28 | 独立低位预布局观察 |
| `global_collect` | U15 | 周末外部市场快照 |
| `watchdog` | 动态catchup，不是固定单元清单 | 根据当天回执生成补跑计划 |

### 4.4 幂等与补跑

- One-shot group按`(group, target_day, mode)`做幂等判断；intraday为可刷新组；watchdog本身负责复核与补跑。
- afterhours的完成条件由U14/U22/U23/U26/U27等回执定义；U13资金流在当前契约中属于可选增强，不能误作硬门禁。
- watchdog可补跑缺失/失败组，但不能免疫GitHub schedule整体延迟/丢失；外部Work cron属于独立触发源，实例迁移后需按`docs/deployment.md`核对清单恢复。

## 5. 状态与数据隔离

- 单元私有状态：`data/units/<uid>/`。
- 公共共享池：`data/shared_pool/`，仅存公共事实与公开输出；业务决策不能互相覆盖。
- `runtime-data`由`ci/snapshot.py restore/save`维护，save生成单根快照提交并更新runtime-data分支；不是普通源码分支，也不是完整不可变历史。
- workflow的normal模式执行restore→分组运行→save；`workflow_dispatch mode=test`跳过生产runtime-data restore/save与reports提交，测试回执可作为Actions Artifact留存。
- snapshot中转不能替代生产/自然运行证据；缺少目录/文件/回执时不得推断同步成功。
- 当前`snapshot.py`包含可选`_stage_multi_ai_pool`，但本次审计的runtime-data HEAD没有`data/multi_ai_pool/`，因此非零共享池自动中转仍未证实。

## 6. 当前特殊状态边界（2026-12-30核验）

- 注册表为29个单元；U30文件存在但未注册、未入分组、未调度。
- U30 P6只证明synthetic `mode=test` UnitBase生命周期，不代表U30生产运行或真实行情验收。
- U26案例学习已有afterhours/watchdog自然回执与cases.jsonl持久化；多AI独立选择/比较账本文件仍未出现在runtime-data，不能把U26案例学习等同于独立AI意见账本。
- 多AI共享池云仓154条记录的来源声明为主系统输出抽取，不是独立推演；独立模型身份、盲测、揭盲与结果验证必须分别举证。
- 资金态度证据提升脚本属于手动只读审计工具；只有真实自然Run、原始日志、基线与窗口边界齐全时才执行归因，不把fixture测试当自然调度回执。

## 7. 权威文档与代码入口

| 主题 | 权威入口 |
|---|---|
| 全局规则/安全/协作纪律 | `AGENTS.md` |
| 所有AI强制接手与Preflight | `README.md`、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md`、`ci/xiaoyi_full_mode_preflight.py` |
| 本架构地图 | `SYSTEM_OVERVIEW.md` |
| 设计蓝图 | `docs/blueprint.md` |
| 实时进度/PR/运行证据 | `PROGRESS.md` |
| 调度/Runner/runtime-data详细契约 | `docs/deployment.md` |
| 注册表/单元入口 | `registry.py`、`cli.py` |
| 分组/cron映射 | `ci/schedule_registry.py`、`ci/run_group.py`、`.github/workflows/scheduled-run.yml` |
| 单元基座/隔离 | `core/unit.py` |
| 休眠规则与实际调用证据 | `docs/audit/2026-12-30-dormant-rule-execution-audit.md` |

| PIT共享引擎与OutcomeLedger | `research/pit_backtest/engine.py`、`research/pit_backtest/outcome_ledger.py` | 共享研究核心；读取/追加锁与完整性校验，不代表U26/U30 adapter或生产回放已接线。 |
| 迁移前后接口连续性 | `docs/self_learning/2026-12-30-migration-interface-continuity.md`、`ci/migration_interface_contract.json`、`ci/migration_interface_preflight.py` | 迁移前12类接口基线；迁移后逐项影响/修复/批准变更/回滚。平台自动Hook未实现，需人工调用CLI。 |

本文用于快速理解架构；任何行动前仍必须按启动自检读取最新GitHub、PR/Issue、精确HEAD、CI/Job日志和自然运行回执。


### 4.5 待审批的调度可靠性优化（本轮未执行）

当前workflow没有设置`queue: max`。如果业务要求每个不同schedule触发都必须保留，可评估：

```yaml
concurrency:
  group: xiaoyi-runtime
  cancel-in-progress: false
  queue: max
```

GitHub文档说明`queue: max`最多允许100个pending运行；这会改变生产workflow排队行为，需先评估Runner分钟、最大积压、超时、重复补跑与watchdog幂等，再单独提交PR并经Owner批准。本轮只记录风险与方案，**未修改生产workflow或cron**。

## 8. U31最终跨单元精华提炼与特别推荐（目标架构，尚未注册）

- **独特职责**：U31不是另一个专业选股单元，也不是简单投票器。各上游单元继续独立研究、独立评分、独立出票；U31在上游已发布后，跨单元保留原始理由、去重、提炼互补信息、识别冲突与风险，并形成只属于U31的综合解释、评分、排序和特别推荐。
- **基础特别推荐**：同一股票至少两个不同、合格、独立业务职责单元正式触发，且无重大风险/关键反证否决，即输出基础特别推荐（special）。不要求两单元理由映射到不同四周期，不要求四周期先凑齐，也不要求底层事实来源不同。观察票不计；同一单元多理由/多票箱只计一个单元。
- **独立性分轴**：业务单元身份/职责独立性决定是否算两个单元；理由方法独特性决定融合增量；供应商、raw-source lineage、时间窗独立性用于判断事实证据质量。不同单元可引用同一来源，但必须标记共享来源，不得虚增独立事实或置信度。
- **单元资格元数据**：每个单元通过自身类元数据声明 `u31_eligibility_class`；仅 `independent_business` / `independent_research` 可提供正式票，其他上下文/证据/风险/观察/工具/私有角色不计票。`UnitBase`默认 `unknown`，未来单元显式声明后才动态纳入；角色声明不改变单元自身逻辑。正式票行还须通过 `U31_PUBLIC_UNIT_TICKET_ROW_001` 结构校验；该校验不替代事实真实性与raw-source lineage验证。当前U05是市场级 `ENV:MARKET` 上下文、U13是资金证据/观察输出，均不是个股正式票来源。
- **动态维度支线**：未来U31评分使用开放演化的WHAT研究维度；WHEN/WHERE/WHY作为时间、来源血缘和解释元信息。旧四周期仅兼容，不固定4×25权重或基础门槛。
- **等级增强**：3个及以上正式单元触发只是强化候选，仍须理由互补、市场接受度和事实质量/资金响应支持；最高层还须资金认可、技术响应、风险验证及历史回放/样本外验证。验证前标 experimental/unvalidated，不按单元数量机械升级。
- **隔离边界**：只影响U31自身输出，不写回/覆盖/命令/门禁/阻塞/回流上游。动态发现全部已注册、独立业务职责且发布合格公开输出的单元，未来U32+自动纳入；U31自身和治理工具排除。U08私有持仓、账户、成本、数量、交易计划和内部结论不读取。
- **当前真实状态（2027-01-02）**：main注册表仍为U01–U29；U30与U31代码已合入但均未注册/未调度/未部署/未生产验收。U31通过PR #571合入；当前main Core 3,323 tests / OK，manifest 29/0/2，U31专项测试223项。底层矩阵适配器已接入只读候选入口，权威registry/schedule快照、公开票行schema/box-stance校验已完成；风险身份/证据正文验证器未接入前始终pending。fact_ref SHA-256只核对本地已存储快照内容，不认证供应商/采集器身份或raw-source真实性。动态WHAT正式评分、语义互补/冲突、历史回放/样本外和跨仓自动同步仍未实现。候选CI不代表生产运行。

**权威文档关系**：业务目标以 docs/blueprint.md §48.7 为准；字段/输入输出/原型限制以 docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md 为准；U31实施蓝图以 docs/unit_blueprints/U31-cross-unit-resonance.md 为准；演进任务与单元一览以 PR #525 的蓝图补充稿和改造矩阵为准，合并前不得冒充main现状。


### 风险核验的负向保护语义（2027-01-01）

两个不同合格业务单元正式触发同一标的，是基础特别推荐的充分正向入口；**风险核验不是额外正向门槛，也不能要求凑齐四周期**。但最终输出前必须明确风险核验状态：
- risk_review_verified=True 且无重大风险/关键反证：输出基础特别推荐 special。
- 风险核验尚未完成/状态UNKNOWN：保留两个单元共振事实，输出 special_pending_risk_review；不得把UNKNOWN当作无风险，也不得伪装成最终推荐。
- 已确认重大风险或关键反证：U31自身输出 not_recommended/降级，并展示依据；不删除或改写上游推荐。
这只是U31自己的负向保护，不影响上游独立出票。


## 注册清单驱动的矩阵决策适配层（候选实现，2027-01-01）

已合入 core/u31_matrix_decision_adapter.py 与 tests/test_u31_matrix_decision_adapter.py（32项适配器测试）。适配器只读调用`ci.governance_manifest.build_manifest()`，动态读取真实registry、单元角色/隐私状态/治理一致性，并重新校验公开票行schema、source_refs、正式票box与stance；未来U32+按manifest动态发现。它不修改原矩阵/上游、不注册/调度、不产生生产输出。

边界必须明确：
- raw-source lineage仍为UNKNOWN；matrix source_refs不能冒充raw-source lineage，独立事实来源不虚增。
- 未提供逐标的风险回执时，两个正式单元触发保留为special_pending_risk_review；风险回执必须有review_id、reviewer_id、匹配data_date和非空evidence_refs才通过结构检查。
- 当前回执仅做schema/date/evidence-reference结构检查，**不等于验证reviewer身份或实际读取核验引用证据**；生产级风险事实核验/来源认证仍未完成。
- PR #571已把只读候选入口/矩阵CLI接线合入main；不运行上游单元、不触发调度、不写runtime-data，也不等于正式scheduled workflow或生产输出。

## 9. 纵贯式自我学习系统（跨现有与未来全部单元）

- 全局自我学习系统是元学习能力，贯穿当前及未来所有业务单元，持续了解各单元独立职责、研究方法、评分、接口、证据、协作依赖、运行结果、失败和版本演进，支持系统级复盘与优化。
- 它不是新的业务单元，不取代U23—U26等既有模块，不成为中央评分器/调度器/业务门禁；每个小单元保留独立判断与控制权。
- U31的研究档案只向全局自我学习系统开放，学习系统可按需只读索取；U31不向其他业务小单元分享内部研究资料，也不向上游写回。U31自己的特别推荐仍按业务输出交付。
- 学习系统只读观察、归纳并提出候选改进；任何单元升级均由该单元按自身规则独立评估。学习系统不可用不得阻断业务。
- A股专属策略、标的、交易和持仓知识留在业务域；中央全局学习库只接收经脱敏的可迁移通用方法和来源元数据；U08私有信息排除。
- 当前U31→学习系统仅有契约候选，无跨仓运行时拉取器/自动同步；不得声称已自动接入。


### U31当前分支与精确HEAD验收回执（2027-01-02 +08）

- 当前PR #554分支HEAD：`114db318ece39fe9e830624be0b555023bc7e873`；base/main：`00af6a274ae45fbcc3dd6da7914ecffe1d8cbdd5`；compare **66 ahead / 0 behind**。
- 与上一代码/测试HEAD `1cc4266828195136e8e216c3055ede29a7a4a847` 比较，后续7个提交仅改动PROGRESS、SYSTEM_OVERVIEW、U31架构/矩阵/蓝图、U31单元蓝图和分支融合对账图等文档；没有新增代码或测试逻辑。故明确区分：最后代码-bearing HEAD为1cc426；当前分支/最终精确CI HEAD为114db。
- 四条绑定当前精确HEAD的PR workflow全部SUCCESS：Core Run `53174802991` / Job `164664855453`（全仓测试步骤SUCCESS）；U27通知安全 Run `53174802814` / Job `164664854462`；U28研究 Run `53174802939` / Job `164664854939`；Freshness Run `53174802815` / Job `164664855546`。
- 全仓测试 `3226 tests`；动态维度契约26项、统一规则文档守卫11项、矩阵适配器27项通过；治理manifest 29 units / 0 errors / 2 warnings。
- 当前评分口径为开放WHAT维度，旧四周期/25分制仅历史兼容；G03 10/30为描述性`evidence_observed`，G04动态评分仍`declared_only_not_implemented`。两个合格独立业务单元基础特别推荐入口未变；未认证风险线索不自动否决，风险审核未认证仍pending。
- 未完成：动态评分计算、历史回放/样本外验证、可信reviewer身份与证据正文认证、raw-source lineage认证、语义互补/冲突识别、跨仓自动拉取器/后台同步。
- 状态：PR #554仍Draft/Open；U31未注册、未调度、未部署、未生产运行。本回执仅证明候选分支CI，不代表生产验收。保留之前所有HEAD与回执作为历史，不覆盖。


### U31最新主线候选精确HEAD回执（2027-01-02 +08）

- 当前干净主线候选PR #557 HEAD：`dfe6347a952874f9ab992791a9b60bd9a6b6d24f`；base/main：`9b68f49daa5b396427fc0c688032e733234c1f95`；compare **1 ahead / 0 behind**，110个变更文件。该分支由原#554的110个变更blob选择性移植到最新main；唯一主线新增的outbox `.worker.lock`保留main版本，不覆盖。
- 四条精确HEAD PR workflow全部SUCCESS：Core Run `53176540630` / Job `164670356086`，全仓 `3227 tests / OK`；U27通知安全 Run `53176540635` / Job `164670355961` SUCCESS；U28研究 Run `53176540654` / Job `164670356270`，全仓 `3227 tests / OK`、治理manifest 29 units / 0 errors / 2 warnings；Freshness Run `53176540632` / Job `164670356126` SUCCESS。
- 这是新移植HEAD自身的验证；旧源PR #554的114db/3226回执只保留为历史，不能替代本HEAD验收。
- 评分与准入口径保持：两个不同合格独立业务单元正式触发是基础特别推荐入口；不要求固定四周期或资金正向额外门槛。开放WHAT维度为未来评分对象，旧四周期/25分制仅历史兼容；G04动态评分仍未实现。未经认证的风险审核仍pending；raw-source lineage、历史回放、样本外验证和语义互补/冲突识别仍待实现。
- PR #557仍Draft/Open；U31未注册、未调度、未部署、未生产运行；无跨仓自动拉取器/后台同步。本回执不代表生产验收。原PR #554保留为来源历史，避免重复合并。


### U31主线候选文档同步后的精确HEAD回执（2027-01-02 +08）

- 在首轮主线移植HEAD `dfe6347a952874f9ab992791a9b60bd9a6b6d24f`通过四条CI后，仅对PROGRESS、分支融合对账图、SYSTEM_OVERVIEW追加本节回执；当前文档同步HEAD为 `a4884be5fecebb189f2ef3bbc028592ae060ff54`，相对main `9b68f49daa5b396427fc0c688032e733234c1f95` 为4 ahead / 0 behind，代码和测试逻辑未变。
- 该文档同步HEAD的四条PR workflow全部SUCCESS：Core Run `53176731580` / Job `164670960036`，全仓 `3227 tests / OK`；U27 Run `53176731523` / Job `164670959737` SUCCESS；U28 Run `53176731489` / Job `164670959553`，全仓 `3227 tests / OK`、manifest 29 units / 0 errors / 2 warnings；Freshness Run `53176731486` / Job `164670959922` SUCCESS。
- 本节记录的是 `a4884be5...` 的历史精确HEAD回执；后续若再次追加文档，必须以GitHub PR #557实时HEAD和该HEAD的CI为当前事实，不能沿用本回执冒充后续HEAD验收。PR正文是最新分支HEAD与精确CI的当前交接入口。
- U31仍为Draft候选，未注册、未调度、未部署、未生产运行；动态评分、历史回放、样本外验证、可信reviewer身份/证据正文认证、raw-source lineage和跨仓自动同步仍未完成。


### 2027-01-02 当前候选状态增补（精确HEAD）

- **U31 PR #557**：Draft/Open；HEAD `52e6772b8913fb8675a392888b2dfe00d47f0301`；base/main `9b68f49daa5b396427fc0c688032e733234c1f95`；8 ahead / 0 behind。Core/U27/U28/Freshness四条精确HEAD工作流均SUCCESS（Runs `53177086926`, `53177086979`, `53177086945`, `53177086913`）；Core与U28日志各为3227 tests / OK；manifest 29/0/2。原#554保留历史，不重复合并。
- **U13 PR #559**：Draft/Open；HEAD `03b31dd23345dea61602fc0f764c8cace65d54a5`；同一main base；1 ahead / 0 behind。Core/U28/Freshness三条已触发工作流均SUCCESS；Core/U28日志各为2980 tests / OK；U13 flow-window专项35项由PR正文记录，已独立回读Core日志确认35 tests / OK；此路径未触发U27。
- U13证据登记表为空，故生产成交额分母比值保持UNKNOWN；净额窗口可独立使用，不将不可信分母混入评分。
- U31仍未注册、调度、部署或生产运行；动态评分、回放、样本外、reviewer身份/证据正文、raw-source lineage、语义融合与跨仓自动同步仍未完成。以上仅为候选分支CI，不是生产验收。


### U31 fact_ref内部内容完整性：最新精确HEAD状态（2027-01-02 +08）

- 当前PR #557 HEAD为 `c6168f48b09f06d0fb394d1ce6f068d967a710d5`，相对main `9b68f49daa5b396427fc0c688032e733234c1f95` 为24 ahead / 0 behind；Core/U27/U28/Freshness四条精确HEAD工作流全部SUCCESS，Core/U28均3236 tests / OK，manifest 29/0/2。
- `ci/u31_fact_lineage.py` 已接入U31证据矩阵：验证公开fact_ref与本地已存储事实快照（存储层不可变性未验证）的SHA-256内容一致性；7项专项测试通过。
- 该验证不等于raw-source lineage或供应商认证；供应商/采集器身份、原始来源真实性、授权、来源独立性仍UNKNOWN/未接通。source_ids或fact_ref字符串差异不能证明独立供应商。
- 动态WHAT评分计算、历史回放、样本外验证、可信reviewer身份与证据正文认证、语义互补/冲突融合仍未完成。U31仍未注册、调度、部署或生产运行。


### U31最新验收与事实引用范围（2027-01-02 +08）

- 当前PR #557 HEAD `8f4fce48e99aeac03189e577c096965b4ed76a3a`，28 ahead / 0 behind；Core/U27/U28/Freshness四条精确HEAD工作流SUCCESS，Core/U28各3236 tests / OK，manifest 29/0/2。
- Fact-lineage仅验证公开fact_ref与本地已存储事实快照在读取时的SHA-256内容一致性；不验证存储层不可变性，也不认证供应商/采集器/原始来源或独立供应商。
- fd673旧HEAD的唯一失败是合同测试断言过时字面句；8f4fce已改为验证语义范围字段，四条CI全绿。U31仍未注册、调度、部署或生产运行。


### U31主线治理闭环最终回执（2027-01-02 +08）

- 当前PR #557 HEAD `abd04a5bae1f24591e84e1631ce89b76af92c4d2`，base/main `9b68f49daa5b396427fc0c688032e733234c1f95`，30 ahead / 0 behind。
- 五条精确HEAD工作流全部SUCCESS：Core `53182604090` / Job `164689552369`（3237 tests / OK）；U27 `53182604099` / Job `164689552159`；U28 `53182604082` / Job `164689552057`（preflight + manifest成功）；Freshness `53182604240` / Job `164689553871`；Error fingerprint map `53182604086` / Job `164689551968`。U28 manifest 29 units / 0 errors / 2 warnings。
- E-178：旧文案测试断言已修复；E-179：ERRORS blob SHA、fingerprint map、AGENTS/selfcheck/preflight marker闭环已修复；两项错误均有最终精确HEAD验证记录。
- Fact-lineage仍仅为本地已存储快照内容SHA-256核对；存储层不可变性未验证，供应商/采集器/raw-source真实性及供应商独立性未认证。
- PR #557保持Draft/Open；U31未注册、调度、部署或生产运行。动态评分、历史回放、样本外验证、可信风险审核、语义理由融合仍未完成。


## 9. 当前main状态（2027-01-02）

- PR #568：U30跨板块研究代码/测试/公共池白名单合入；仍未注册、调度、部署或生产运行，P2来源许可UNKNOWN、PIT=false。
- PR #570：PIT前向结果标签合入；仅outcome-only研究标签，代理入场不证明真实成交，不回流策略。
- PR #571：U31基础两单元共振、动态资格manifest、矩阵适配/只读入口、typed reason/精确文本去重、事实快照SHA-256核对、权威registry/schedule观察和公开票行校验合入；仍未注册、调度、部署或生产运行。
- PR #572：13/13分支归档引用与expected SHA精确匹配；11条eligible无quarantined_at，2条既有quarantined时间戳不变；无Git ref删除/移动/强推。
- PR #572合并后、PR #573文档同步前的代码验证基线为`af5a66e7380e4d67f7df36d4f0203fae3738808b`；Core 3,323 tests / OK；manifest 29/0/2。
- 本文件§8中的多个PR #554/#557候选回执均为历史候选阶段记录；当前状态以本节、main、PROGRESS和最新权威契约为准。


## 10. 2027-01-02当前主线补充

- PR #574已合入：仅增加当前PIT forward_outcomes纯函数边界回归测试；精确HEAD 3,327 tests / OK，U31/U30注册与生产状态不变。
- PR #575是官方公告/政策资讯可选适配器候选，精确HEAD 3,343 tests / OK；未接入业务单元，来源许可/频控/稳定性仍待核验。
- 当前文档/状态同步以PR #576为最新重建候选；PR #573旧分支已按superseded关闭；PR #576已合入main，当前主线状态同步完成。


## 11. PR #576合入回执（2027-01-02）

- PR #576 merge commit `aa54e829e891e72b5b22af1a43ed54504795833d`；U28精确HEAD 3,328 tests / OK，U27通知安全与Freshness均SUCCESS，manifest 29/0/2。
- 当前main开放PR 12个：#575、#146、#145、#38、#34、#18、#15、#14、#13、#12、#11、#10。
