> **历史接手快照（2027-01-01）**：本文件中的main SHA、PR编号/分支、CI运行ID、注册数和待办状态均已过期；仅保留当时的架构边界、验收顺序和风险分析。不得把本文当作当前权威入口或当前进度。接手必须先读根目录AGENTS.md、启动自检、最新PROGRESS.md、docs/blueprint.md和当前开放PR/Actions。当前U31状态以最新主线蓝图及PR #566为准。

# U31接管与执行一览｜2027-01-01

> 本文件是给接手AI的快速入口。先读本页，再按第1节权威顺序启动；本页SHA/CI为快照，接手时必须重新读取远端。
> 本文只新增接手导航，不替代main权威文件、U31契约或各PR责任文件。

## 30秒结论

**U31的定位：跨单元专业成果精华提炼器，不是中央控制器、不是另一个专业选股器、不是简单投票器。**

- 上游业务单元独立研究、独立评分、独立出票。
- U31只读消费已发布、通过公开契约和隐私审查的上游输出。
- 同一股票至少被两个不同、合格、具有独立业务职责的单元以正式推荐票触发，进入U31基础特别推荐审核；不要求两理由映射到不同周期，也不要求底层事实来源不同。
- 观察票不计；同一单元多票箱、多理由、多文件只计一个单元。
- 单元职责独立性与事实来源独立性分开：同源事实不抹去两个单元的发现，但不能算两份独立事实。
- 风险核验UNKNOWN时保留共振事实并输出 special_pending_risk_review；只有风险回执核验通过且无重大风险/关键反证，才输出基础 special。
- 3+单元只是强化候选，必须验证理由互补、市场接受度、事实质量及资金/价格响应；最高层还需强资金、技术响应、风险审查和历史回放/样本外验证。
- 四周期（宏观政策、产业景气、资金流动、市场技术）各25分，是并行评分/解释支线，不是基础特别推荐门槛。UNKNOWN不填零、不缩小分母、不归一化虚增总分。
- U31只影响自身输出，不写回、覆盖、命令、门禁、阻塞或回流任何上游单元。

## 1. 接手前权威读取顺序

1. 仓库根目录 AGENTS.md。
2. docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md，并按仓库要求执行全模式preflight；没有本地checkout/运行证据时明确标未执行。
3. PROGRESS.md 顶部最新快照、ERRORS.md。
4. docs/blueprint.md 与 SYSTEM_OVERVIEW.md。
5. docs/DOCUMENT_AUTHORITY_INDEX.md、docs/unit_blueprints/U31-cross-unit-resonance.md、docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md、docs/U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_CONTRACT.md。
6. PR #532/#525/#533 的实时HEAD、base、compare、comments、reviews、Actions/jobs、具体文件Blob。
7. 再看本页第4节任务，不按旧摘要直接写代码。

**当前目标文档候选位置：**
- 主业务蓝图：PR #532 的 docs/blueprint.md §48.7/§48.8。
  https://github.com/liyinghui0002/xiaoyi-astock/blob/feat/u31-resonance-evidence-matrix-20270101/docs/blueprint.md
- 一页系统总览：PR #532 的 SYSTEM_OVERVIEW.md §8。
  https://github.com/liyinghui0002/xiaoyi-astock/blob/feat/u31-resonance-evidence-matrix-20270101/SYSTEM_OVERVIEW.md
- 31单元演进蓝图/一览表/接手入口：PR #525。
  https://github.com/liyinghui0002/xiaoyi-astock/pull/525
- U31代码与测试候选：PR #532。
  https://github.com/liyinghui0002/xiaoyi-astock/pull/532
- PR #533是另一条修改同一份 docs/blueprint.md / SYSTEM_OVERVIEW.md 的重复文档PR；其§49.5仍有旧周期/资金门槛表述。不得与#532并行合并，先由Owner确定单写入者。

## 2. 远端状态快照（2027-01-01）

| 对象 | 核验状态 | 准确解释 |
|---|---|---|
| main | 89a553a6343a919fc9a9cb0e00b86fe46e9fa2ff | 本次核验的main HEAD |
| 注册表 | registry.py:UNITS为U01–U29，共29个注册单元 | U30/U31未注册；文件或PR存在不等于注册 |
| PR #532 | HEAD fe3d1d949b2366ac8741bf6bedf64ca396034fa8；136 ahead / 2 behind；Draft | 候选代码与主蓝图文档；未合并 |
| PR #532 Actions | Freshness 53083191371 FAIL；U28 53083187820 SUCCESS；U27 53083187944 SUCCESS | 两项测试通过，但分支Freshness失败；不可称三项全绿 |
| PR #525 | HEAD 2ceb3edf445b22e76d602b528e2f6bdaa8133641；64 ahead / 2 behind；Draft | 演进蓝图/任务矩阵/接手README候选；未合并 |
| PR #525 Freshness | 53083104233、53083063312 FAIL | base落后main；本次main差异此前只涉及运行锁文件，不要手工复制锁文件 |
| PR #533 | HEAD dbbdb459ab6f8354a0d4fbb0a3337cfd8fd75b6c；5 ahead / 3 behind；Draft | 与#532共享修改主蓝图/系统总览，且保留旧门槛；不与#532分别合并 |

所有PR仍未合并。U31未注册、未调度、未部署、未自然运行、未生产验收。

## 3. 当前代码地图与真实缺口

| 文件 | 已有候选能力 | 仍未完成 |
|---|---|---|
| ci/u31_resonance_evidence_matrix.py | 只读证据矩阵、票箱/理由/来源并列 | load_outputs()已校验目录名=JSON内部unit_id，拒绝符号链接根/目录/文件、越界路径和错配ID；隐私排除复用ci.snapshot.EXCLUDE_UNITS并fail-closed；正式注册key仍由适配层manifest匹配，唯一入口权威manifest接线待完成；票到达/融合视图仍保留U01–U30描述性原型范围 |
| core/u31_unit_convergence_policy.py | 两个不同合格单元正式触发；风险未知进入pending；重大风险影响U31自身 | PR #535候选增加严格bool、重复行/理由冲突披露；尚无精确HEAD单测回执 |
| core/u31_matrix_decision_adapter.py | 从矩阵行和manifest生成逐标的候选；正式票/观察票分离；风险回执有结构检查；manifest private必须是字面布尔False | manifest仍由调用方传入；尚未核验业务职责独立性与公开输出schema；未接入唯一矩阵输出入口 |
| core/u31_recommendation_policy.py | 四周期并行证据层级纯函数候选（PR #535） | 不计算4×25分；PR #535尚无精确HEAD单测回执；不得把周期层级当跨单元基础推荐决策 |
| ci/u31_independent_ballot_registration_verification.py | 独立选票属性核验与14 gate状态分类 | --registry目前只记录是否提供，registration_gates()未验证registry JSON内容；owner_grant_still_required需拆分目标职责确认与M-03评分准入审查 |
| 权威复用源 | registry.py:UNITS；ci/snapshot.py:EXCLUDE_UNITS | 复用现有身份与U08隐私边界，不另造registry，不调用调度器 |

**特别注意：** core/u31_recommendation_policy.py与core/u31_unit_convergence_policy.py是两条不同判断线。前者不能否决“两个不同业务单元正式触发”的基础入口；在四周期评分真正实现前，它也不能冒充100分评分。

## 4. 下一步任务一览（按依赖排序）

| 顺序/任务 | 状态 | 下一动作 | 验收条件 |
|---|---|---|---|
| P0 U31-01 身份/隐私动态发现 | 部分完成（候选代码与精确HEAD测试通过） | 已实现目录名=JSON内部unit_id、符号链接/越界路径拒绝、snapshot隐私排除、manifest private显式False；下一步接权威manifest并验证registry key链 | 目录/JSON错配、U08别名拒绝已有回归；未注册正式计票拒绝由适配层负责；未来U32+动态发现仍待唯一入口真实manifest验收 |
| P0 U31-02 业务职责/公开资格 | 未完成 | 建权威只读manifest生成与schema验证；区分业务单元、治理/工具和辅助模块；不接受调用方自报eligible | 只有注册、职责独立、公开契约合格的业务单元可计数 |
| P0 U31-03 正式票归一化 | 候选适配器已有，待接线 | 复用STRONG_BOXES；同单元多票箱/多文件去重；观察票只保留观察 | 2个正式单元成立；正式+观察不成立；同单元重复只计1；不等票齐、不催办、不阻塞 |
| P0 U31-04 风险回执 | 候选结构已有，证据认证未完成 | 严格bool；校验review_id、reviewer_id、data_date、evidence_refs；确认reviewer身份并读取证据 | 缺失/错日期/空引用/类型错误→pending/UNKNOWN；有效清洁回执→special；重大风险只影响U31 |
| P0 U31-05 决策适配器接线 | 候选函数已有，未接唯一入口 | 仅在01–04完成后，把候选评估作为唯一矩阵输出的新字段 | 原items/summary/ticket_arrival逐字节不变；输出确定性；无上游写回 |
| P1 U31-06 理由—事实关系图 | 未完成 | 分离unit trigger、reason、fact、source；建立raw-source lineage；提炼互补、重复、冲突、反证 | 同源转引不虚增事实独立性；不同单元的独立发现仍保留；source_refs不冒充raw lineage |
| P1 U31-07 四周期4×25分 | 未完成 | 逐周期映射事实/分项分数；另列覆盖度、置信度和UNKNOWN | 总分可解释；UNKNOWN不补零、不缩小分母；周期缺失不阻止两单元基础入口 |
| P1 U31-08 历史回放/样本外 | 未开始 | 按当时可得信息回放，覆盖成功、失败、漏判、失效和市场阶段 | 有时间切分、样本外结果、失败案例、版本记录 |
| P0 U31-09 上下游隔离负测 | 待运行验证 | 对U31运行前后上游公开输出字节级比较；改变U31参数验证上游不变 | 上游字节不变；不调用上游执行/出票入口；无写回、门禁、回流 |
| P0 U31-10 架构审查/M-03 | 未完成 | 汇总身份、隐私、接线、隔离、回放、样本外证据后独立审查 | 审查记录与M-03核销；注册/调度/部署另行审批 |

## 5. 接手实施顺序

1. 先完成启动自检与远端状态核对，不要凭本页SHA直接行动。
2. 先解决身份/隐私/业务资格；只读复用权威注册表和隐私排除清单。
3. 增加正式票、观察票、U08、未注册ID、目录错配、U32动态识别的正负测试。
4. 完成风险回执严格验证和逐标的证据核验。
5. 再把候选适配器接入唯一矩阵输出入口，保持旧字段逐字节稳定。
6. 之后实现理由—事实—来源关系图和lineage。
7. 再做四周期4×25分、置信度和历史回放/样本外。
8. 通过隔离负测与架构审查前，不启用最终生产推荐，不注册/调度/部署。

## 6. 不可触碰边界

- 不修改U01–U30及未来单元的业务逻辑、候选池、评分、阈值、推荐票箱和调度。
- 不写回/覆盖上游输出，不建立跨单元门禁，不等待全体出票，不阻塞无依赖单元，不把U31结果回流上游。
- 不读取U08私有持仓、账户、成本、数量、交易计划和内部结论。
- 不修改registry.py、PLANNED、ci/run_group.py、ci/schedule_registry.py、cron、Secret、Runner权限或runtime-data。
- 不复活PR #519旧中央加权排序。
- 不把CI绿灯、文档更新或纯函数测试称为生产运行；不擅自合并、注册、调度或部署。

## 7. 完成定义

只有同时具备权威身份/公开契约/隐私验证、正式票归一化、风险证据核验、唯一入口接线、理由事实lineage、四周期评分与置信度、历史回放/样本外、上下游隔离负测和架构审查/M-03核销，才能升级U31阶段。

**当前结论：** 已从“只读矩阵原型”推进到“候选决策适配层”；尚未完成动态身份发现、适配器接线、事实血缘、四周期评分和历史验证；未注册、未调度、未部署、未生产验收。


## 8. 并行代码修复候选（2027-01-01）

- PR #535： https://github.com/liyinghui0002/xiaoyi-astock/pull/535
- 分支 `fix/u31-separate-cycle-evidence-and-strict-bools-20270101`，基于PR #532精确HEAD `fe3d1d949b2366ac8741bf6bedf64ca396034fa8`，自身提交 `a123e03b9f1ccaec051d4bb6286b23cce2fc75a7`，1 ahead / 0 behind其base；Draft。
- 变更范围仅限U31两个策略纯函数与对应测试：
  1. 风险、市场接受度、强化条件严格bool；字符串"false"/"true"和整数1不再被truthiness误判。
  2. 私有状态必须明确为False才允许进入，缺失/非bool状态拒绝为UNKNOWN。
  3. 同一单元重复行只计一次，并披露重复行及理由/lineage冲突。
  4. 四周期策略改为并行证据层级（cycle_support/enhanced/top），明确 recommendation_decision=False；不再把2/4周期层级包装成最终特别推荐。
- 当前Actions只有Freshness Run `53083716099` FAIL；日志显示失败原因是PR #535的目标base分支（PR #532分支）落后main 2个提交。该堆叠PR没有触发U28/U27单测工作流，因此**尚无仓库CI单测回执**。不得把逻辑推演冒充代码测试通过。
- 后续动作：待PR #532同步main后，重新核对PR #535 base/head；由Owner决定是否将堆叠PR保留为独立审查或吸收进#532；必须对精确HEAD执行对应单测，再考虑合并。当前未合并、未接生产入口。


## 9. 当前接手状态覆盖（2027-01-01 04:00 +08）

本节覆盖上文中早期状态快照；历史记录保留，不以旧SHA继续行动。

### 9.1 PR #532 身份/隐私第一轮
- PR #532仍Draft/Open/未合并；当前HEAD为 `3e9d37fe1e4453afe16e38827502ec05c983379b`，base事件SHA仍为 `1c00bf1c24186d89a49ce28fbf1c2ea7f3b0a7a8`，当前main为 `81bea79b9d1616872724a246094394453a6aea93`，HEAD落后main 3个提交。
- 精确代码/测试HEAD为 `85288798982b7c14c8bf64a22970817c4fa98576`；U28 Run `53084757368` / Job `164382448966` SUCCESS，日志显示 `expected_pr_head_sha` 匹配、**3125 tests OK / 0 failures**、preflight通过；U27 notification-safety Run `53084757326` / Job `164382448691` SUCCESS。其后PR #532只有README、自我学习、蓝图/契约和PROGRESS文档提交，无代码改动。
- Freshness Run `53084757353` FAIL的根因是PR事件base SHA过期且head落后3个提交；不是代码测试失败。未修改运行锁/报告文件，未force-push，未合并main。
- `load_outputs()`现在严格校验输出目录名与JSON内部`unit_id`相等；拒绝符号链接、越界路径、缺失/错配ID；复用`ci.snapshot.EXCLUDE_UNITS`，排除清单不可用时fail-closed。适配器要求manifest `private is False`，缺失/非bool拒绝。
- 首轮CI唯一失败是符号链接测试夹具错误地要求所有输出为空；已修正为真实目录继续加载、符号链接别名拒绝，随后精确HEAD测试全绿。

### 9.2 尚未完成的关键P0
- P0-01仍非完整动态注册验收：矩阵读取器完成目录/JSON身份与隐私核验；适配器检查注册manifest成员，但manifest仍由调用方传入。尚未把`ci.governance_manifest.build_manifest()`接入唯一矩阵入口，也未完成注册key/输出身份端到端可信证明。
- P0-02业务职责/公开资格未完成：当前适配器不能仅凭“已注册且private=False”就证明该单元是独立业务单元；必须建立权威业务职责分类和公开输出schema验证，不接受调用方自报eligible。
- P0-04风险回执身份认证/证据实际读取未完成；P0-05唯一矩阵输出接线未完成；P1理由—事实—来源lineage、四周期4×25分、历史回放/样本外和P0-09上下游隔离负测均未完成。

### 9.3 并行PR去重与状态
- PR #525：仍Draft/Open，当前HEAD `b0b1ee363263d3d683e8cc02e53e114477fd4976`；演进提案旧2/4周期基础门槛已纠正为两个合格业务单元正式触发；相对当前main落后3个提交。
- PR #533：仍Draft/Open，HEAD `dbbdb459ab6f8354a0d4fbb0a3337cfd8fd75b6c`，相对当前main落后4个提交；它与#532共享README/SYSTEM_OVERVIEW/authority index/blueprint，但§49仍写旧2/4周期门槛与资金最低门槛，和#532的§48.7冲突。其README只读例外说明已吸收进#532；其余内容不得原样合并。
- PR #535：仍Draft/Open，head `a123e03b9f1ccaec051d4bb6286b23cce2fc75a7`，基于#532旧HEAD `fe3d1d949b2366ac8741bf6bedf64ca396034fa8`；相对当前#532 HEAD落后7个提交，Freshness失败且尚无单测回执。Owner尚未决定保留独立PR还是吸收，不擅自同步/合并。
- main未改变；以上PR均未合并。U31仍未注册、未调度、未部署、未自然运行、未生产验收。

### 9.4 下一步执行顺序
1. 先完成P0-02：核对`registry.UNITS`类元数据与各单元蓝图，建立职责分类默认UNKNOWN/非业务；由`ci.governance_manifest.build_manifest()`只读生成并schema校验权威manifest。
2. 将权威manifest接入U31唯一矩阵决策入口；保持矩阵既有`items`、`summary`、`ticket_arrival`旧字段逐字节稳定。
3. 再完成风险回执身份认证/证据读取，之后才接入决策适配器输出字段。
4. 理由融合与raw-source lineage、四周期分项评分、历史回放/样本外、隔离负测按依赖推进。
5. 不注册、不调度、不部署；架构审查/M-03另行核销前不启用生产推荐。


## 10. 最新状态覆盖：U31职责资格与公开票行schema（2027-01-01）

本节覆盖前文9.2/9.3/9.4中关于P0-02“尚未建立业务职责资格/公开schema”的旧状态；旧记录保留作历史审计，不再作为当前事实。

### 10.1 PR #532 当前代码与验收
- PR #532：Draft/Open/未合并；最新分支HEAD `586fdbdaf277d3d7731e79a276c7313f40cc220d`。该HEAD在代码/测试HEAD之后只追加PROGRESS与自学习文档；代码/测试精确HEAD仍为 `064cfba77e72dabfcbb24650dccf35a0c776ad36`。
- U28 Run `53089055796` / Job `164396103939`、U27 Run `53089055822` / Job `164396103979`、Core/receipt/public-contract Run `53089055793` / Job `164396103553`全部SUCCESS；每组日志均显示 **3157 tests OK**。
- 治理manifest命令成功；artifact `18381481575`回读确认29个注册单元、8个正式资格候选、0个UNKNOWN。角色计数：7个独立业务、1个独立研究；U05 context_only、U13 evidence_only、U08 private、U28 independent_research符合预期。2个warnings是既有U01/U03 cron映射告警。
- PR #532 Freshness Run `53089055802` / Job `164396103823` FAIL：PR事件base仍为`1c00bf1c...`，live main为`ee1f47d2127ca7a9981e535655eb877057afb20b`，main相对旧base前进5个自动报告提交；GitHub compare确认五个提交的唯一文件均为`reports/notifications/outbox/.worker.lock`。未修改运行锁、未强制同步、未force-push。

### 10.2 P0-02当前边界
- **第一层已实现并通过CI**：各单元`u31_eligibility_class`声明；`UnitBase`默认UNKNOWN；治理manifest动态派生角色资格；只有`independent_business`与`independent_research`可成为正式票来源候选。
- **公开票行结构已实现并通过CI**：`U31_PUBLIC_UNIT_TICKET_ROW_001`要求正向正式票与负向`doubted`行具备合法symbol和非空reason；观察票可无reason但须合法symbol；可选字段按类型校验。不合格负向行不得进入doubt_map，避免错误否决。
- 矩阵`formal_unit_count`仅为结构合格强票箱计数，不应用业务角色资格；最终正式单元计数由U31适配器结合manifest角色、private状态、日期、票箱、stance与schema资格计算。
- **仍未完成**：manifest尚未从唯一矩阵CLI直接构建（当前由调用方传入）；风险回执reviewer身份认证及证据实际读取未完成；raw-source lineage可信构建、理由互补/冲突融合、四周期解释/增强层、历史回放/样本外、隔离负测与架构审查仍待完成。
- U05当前只有市场级`ENV:MARKET`，不是个股正式票；U13当前资金证据/观察输出，也不是个股正式票。不能把“妖股雷达+市场生态”示例误读成当前U05已能提供第二张正式票。U08始终私有排除。

### 10.3 PR与协作者状态
- PR #525：Draft/Open，最新HEAD `96ef903e22f9e2b9ad3c34a10e68fef88c3f09d5`；演进提案/矩阵/README已同步角色资格与公开schema候选规则；未合并。
- PR #533：Draft/Open，HEAD `dbbdb459ab6f8354a0d4fbb0a3337cfd8fd75b6c`；仍与#532共享README、SYSTEM_OVERVIEW、authority index、blueprint，且含旧规则冲突；不得原样合并，需单写者整合。
- PR #534：本交接文档分支，Draft/Open，HEAD `e6e1b7ca61f7ba3c52109d916333dfebddb79c27`；仅文档候选。
- PR #535：Draft/Open，HEAD `a123e03b9f1ccaec051d4bb6286b23cce2fc75a7`，仍基于#532旧HEAD `fe3d1d949b2366ac8741bf6bedf64ca396034fa8`，尚无对应单测回执；不擅自同步或合并。
- main未改变；上述PR均未合并。U31未注册、未调度、未部署、未生产运行/验收。

### 10.4 下一步执行顺序
1. 先把`ci.governance_manifest.build_manifest()`接入U31唯一矩阵CLI，保持只读、无副作用；对真实加载输出做manifest/身份/日期/公开schema端到端校验。
2. 实现风险回执reviewer身份认证和evidence_refs实际读取；未完成前保留`special_pending_risk_review`。
3. 建立可信raw-source lineage和理由语义互补/冲突映射；source_refs字符串不得冒充原始来源链。
4. 再做四周期4×25解释/增强层、历史回放/样本外、上下游隔离负测和架构审查。
5. 所有代码测试必须对应实际HEAD；运行锁自动提交只记录，不覆盖、不强推、不为Freshness绕过保护。


## 11. 四周期证据层与严格布尔治理更新（2027-01-01）

- 复用PR #535原有四文件补丁（`core/u31_recommendation_policy.py`、`core/u31_unit_convergence_policy.py`及两份测试）并移植到PR #532提交`d675a357dc417edb995e3d887bdb12b28cd3baf7`；不是重复新造一套。PR #535仍Draft/Open、基于旧HEAD，功能已被#532候选复用，不得再作为独立补丁重复合并；保留/关闭由Owner决定。
- 四周期策略现在只输出`cycle_tier`（`cycle_insufficient/cycle_support/cycle_enhanced/cycle_top/cycle_vetoed`），并恒定`recommendation_decision=False`。它是并行证据质量层，不再产生最终`special`；基础特别推荐仍由两个不同合格业务/研究单元正式触发的共振策略决定。
- 风险核验、重大风险、关键反证、理由互补、独立事实来源、市场接受度、强资金、技术响应、历史验证全部严格要求字面bool；字符串`"false"`/`"true"`、整数`1`不通过。隐私状态必须严格为`private_data_present is False`。同一单元重复行只计一次，披露重复行及理由/lineage冲突。
- 正式业务单元测试样例不再用U05（当前context_only）冒充；正式示例使用U03/U06等独立业务单元，U05仅用于观察票/上下文测试。
- 精确代码/测试HEAD `d675a357dc417edb995e3d887bdb12b28cd3baf7`：Core Run `53089963118` / Job `164398987815`、U28 Run `53089963094` / Job `164398988007`、U27 Run `53089963154` / Job `164398988149`全部SUCCESS，各 **3162 tests OK**。其后PR #532 HEAD `eea702a6f4322c4a3d47b08e7f9ef5a2badedc57`只追加PROGRESS/自学习/契约/蓝图文档，无代码变化。
- Freshness Run `53089963137`仍因main相对PR事件base推进5个自动报告提交而失败；compare确认唯一变化文件为`reports/notifications/outbox/.worker.lock`。未覆盖、未强推。
- 下一步继续按顺序：权威manifest接入唯一矩阵CLI；风险回执身份认证与证据实际读取；raw-source lineage；理由互补/冲突映射；四周期4×25分项实现与历史/样本外验证；上下游隔离负测和架构审查。当前未注册、未调度、未部署、未生产验收。
