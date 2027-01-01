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
| ci/u31_resonance_evidence_matrix.py | 只读证据矩阵、票箱/理由/来源并列 | load_outputs()仍信任目录名；未校验目录名、JSON内部unit_id、权威注册key三方一致；U08按固定ID排除；票到达/融合视图仍固定U01–U30 |
| core/u31_unit_convergence_policy.py | 两个不同合格单元正式触发；风险未知进入pending；重大风险影响U31自身 | 风险参数仍需严格bool与证据对象守卫；重复行/重复理由冲突需可追溯 |
| core/u31_matrix_decision_adapter.py | 从矩阵行和manifest生成逐标的候选；正式票/观察票分离；风险回执有结构检查 | manifest由调用方传入；适配器把注册成员直接标为eligible/public，尚未核验业务职责与公开契约；未接入唯一矩阵输出入口 |
| core/u31_recommendation_policy.py | 四周期2/4、3/4、4/4层级纯函数 | 只分类，不计算4×25分；不得把“2/4周期”当跨单元基础特别推荐门槛 |
| ci/u31_independent_ballot_registration_verification.py | 独立选票属性核验与14 gate状态分类 | --registry目前只记录是否提供，registration_gates()未验证registry JSON内容；owner_grant_still_required需拆分目标职责确认与M-03评分准入审查 |
| 权威复用源 | registry.py:UNITS；ci/snapshot.py:EXCLUDE_UNITS | 复用现有身份与U08隐私边界，不另造registry，不调用调度器 |

**特别注意：** core/u31_recommendation_policy.py与core/u31_unit_convergence_policy.py是两条不同判断线。前者不能否决“两个不同业务单元正式触发”的基础入口；在四周期评分真正实现前，它也不能冒充100分评分。

## 4. 下一步任务一览（按依赖排序）

| 顺序/任务 | 状态 | 下一动作 | 验收条件 |
|---|---|---|---|
| P0 U31-01 身份/隐私动态发现 | 未完成 | 只读复用registry.UNITS与ci.snapshot.EXCLUDE_UNITS；目录名＝JSON内部unit_id＝registry key；未来U32+自动纳入 | 伪造ID、目录/JSON错配、未注册、U08别名/符号链接/私有字段均拒绝；缺失只记UNKNOWN |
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
