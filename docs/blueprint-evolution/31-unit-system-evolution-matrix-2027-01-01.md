# 小艺31单元与全系统改造一览表（候选执行台账）

> 日期：2027-01-01  
> 状态：候选任务台账，随 PR #525 分支 docs/31-unit-system-evolution-audit-20270101-r2 提交；未合并。  
> PR base snapshot：`1c00bf1c24186d89a49ce28fbf1c2ea7f3b0a7a8`；截至2027-01-01 03:20Z live main为 `b08537819df447d9e58ed2a20bb848d28126f04e`（仅reports/notifications/outbox/.worker.lock运行锁快照，PR分支落后1）；PR #525 branch `docs/31-unit-system-evolution-audit-20270101-r2`。  
> 本表用于去重、认领、并行和验收；不代表任务已执行或生产能力已启用。



> **Owner 最新推荐口径（2027-01-01，优先于本文历史阶段性表述）：** U31基础特别推荐的入口不是“四周期任意两周期”，而是**同一股票至少被两个不同、合格、独立业务职责单元正式触发**。例如妖股雷达+市场生态，即使两个理由无法映射到不同四周期，也可以形成基础特别推荐；不要求四周期先凑齐，也不要求两个单元引用不同底层事实。观察票不计，同一单元多理由/多票箱只计一个单元。单元身份/职责独立性决定是否算两个单元；供应商和raw-source lineage独立性只用于事实质量，不能混为一谈。四周期各25分保留为并行解释/评分和强化支线；3个及以上单元只是强化候选，仍须理由互补、市场接受度和事实质量/资金响应支持；最高层还须资金、技术、风险与历史回放/样本外验证。重大风险/关键反证可使U31降级/否决自身结论。U31不干预上游、不写回、不门禁、不阻塞、不回流。验证前标记experimental/unvalidated。

> **【2027-01-01 统一口径｜本表当前有效目标】 U31 的“只读”限定于上游输入和公开事实，不限制 U31 自己的下游综合判断。U31 最终负责跨单元真实性/独立来源/重复与冲突核验、政策/产业/资金/消息/市场接受度/价格曲线/技术形态/风险审核，并形成自己的四周期综合评分、推荐排序和特别推荐。输入动态发现全部已注册且发布合格公开输出的独立业务单元，未来 U32+ 自动纳入；不硬编码 U01–U30，不要求票齐，不等待、不催办、不阻塞。观察票与正式推荐票分开；U08私有数据绝不读取；UNKNOWN不补零、不因缺失维度虚增分数；评分验证前标experimental/unvalidated。U31不控制、覆盖、写回、门禁或影响任何上游单元，也不把自己的输出回流上游。当前仍只有只读矩阵原型，综合评分和特别推荐未实现/未注册/未调度。

## 状态定义

- **保留**：成熟能力继续使用，不做无证据重写。
- **优化**：现有能力有明确缺陷，做最小增量改造。
- **扩展**：现有能力有效，但需增加新维度/期限/覆盖。
- **补建**：确认不存在且有明确需求的能力。
- **整合**：多个实现重叠，选择性吸收，不整支覆盖。
- **替换**：有对照证据证明新实现优于旧实现，提供迁移与回滚。
- **暂缓**：关键许可、输入或授权未到位，不影响其他工作。

## A. 31单元业务地图

| 单元 | 当前归属/基础 | 本轮分类 | 优先升级方向 | 依赖与验收 |
|---|---|---|---|---|
| U01 龙头 | 已有策略单元 | 优化 | 资金持续性、领涨地位、承接和失效条件分开验证 | U13/U14事实质量；按历史样本外表现验收 |
| U02 二线龙头 | 已有策略单元 | 优化 | 梯队强度、补涨与跟风风险识别 | 不依赖U01结论；独立回放 |
| U03 老龙头 | 已有策略单元 | 优化 | 历史龙头身份与当前市场认可分离 | U14历史数据和U13资金证据 |
| U04 潜伏 | 已有策略单元 | 扩展 | 低位试探、量价承接、催化与失效边界 | 不把低位本身当买入条件 |
| U05 市场生态 | 已有策略单元 | 扩展 | 情绪/风格/抱团/生态变化的分层跟踪 | 市场事实来源和交易日对齐 |
| U06 妖股雷达 | 已有策略单元 | 优化 | 高弹性机会与极端回撤/流动性风险并行 | 历史失败样本和风险收益 |
| U07 遗漏扫描 | 已有策略单元 | 扩展 | 漏选漏判反向审计，覆盖未入选样本 | U23/U26案例追踪 |
| U08 持仓做T | 私有持仓单元 | 保留+安全审计 | 优化仅限私有边界内；严禁共享持仓/内部结论 | 独立私有数据与权限测试 |
| U09 候选做T | 已有策略单元 | 优化 | 非持仓候选做T的流动性、波动和交易成本代理 | 不读取U08私有数据 |
| U10 公告情报 | 事实/情报单元 | 扩展 | 公告时间线、事件分类、原文引用和去重 | 官方源、发布时间和采集时间分离 |
| U11 题材情绪 | 事实/情报单元 | 优化 | 题材热度与真实资金认可分离，防止新闻驱动推荐 | 与U13/U14交叉观察，不代替策略判断 |
| U12 风险画像 | 风险事实单元 | 扩展 | 风险恶化、修复、复发和监管时间线 | 官方公告与PIT证据 |
| U13 资金流 | 资金事实单元 | 优先优化 | 金额单位、窗口连续性、源端时间、换手额覆盖和供应商估算标签 | U30只读消费；净流入不冒充真实主力 |
| U14 行情事实 | 市场事实单元 | 优先优化 | K线源时间、基准覆盖、历史保留、PIT和单位一致性 | 与U26历史需求做供需对账 |
| U15 全球情报 | 全球官方情报单元 | 保留+扩展 | 来源覆盖透明、发布时间验证、闭市上下文消费 | 精选来源不称全球全量 |
| U16 盘前预热 | 交易阶段执行单元 | 优化 | 复用U15/U10/U13/U14事实，减少重复采集 | 缺失源局部降级 |
| U17 集合竞价 | 交易阶段执行单元 | 优化 | 竞价时间戳、可用性和缺失解释 | 不用盘后数据伪装竞价事实 |
| U18 盘中扫描 | 交易阶段执行单元 | 扩展 | 延迟快照与实时数据分层，识别持续性 | 只对实际可用窗口下结论 |
| U19 二次复核 | 复核执行单元 | 优化 | 保留分歧、反证和数据缺口 | 不覆盖原始单元结论 |
| U20 午后观察 | 交易阶段执行单元 | 优化 | 午后板块/个股变化与早盘状态对照 | 同一交易日快照一致性 |
| U21 尾盘观察 | 交易阶段执行单元 | 优化 | 尾盘承接、抢筹/出货线索和隔夜风险 | 盘中数据时间准确 |
| U22 收盘归档 | 归档执行单元 | 优化 | 归档事实、输出、run_id、日期和来源闭环 | 同日回执一致 |
| U23 每日复盘 | 学习消费者 | 扩展 | 将原始判断、短周期结果和当时事实一并留痕 | U26上一轮/当轮数据语义明确 |
| U24 每周评估 | 学习消费者 | 扩展 | 分策略/市场阶段/行业评估命中、漏判和回撤 | 样本覆盖和基准完整 |
| U25 每月复盘 | 学习消费者 | 扩展 | 策略版本比较、样本外与跨周期稳定性 | 旧版本留存和回滚 |
| U26 自我学习 | 学习核心 | 优先优化+扩展 | 多期限成熟度、经验质量反审、反例、PIT与短线评估 | 保持60日旧语义兼容；先回放再接线 |
| U27 展示交付 | 展示/通知 | 保留+优化 | 报告可读性、来源状态、通知与设备实收分层 | 不改变上游结论；外发独立授权 |
| U28 盘前布局 | 研究单元 | 优化 | 预布局证据与市场阶段匹配 | 不把宏观催化当买入信号 |
| U29 早期风险 | 风险研究单元 | 扩展 | 风险恶化/修复/复发双向识别 | 与U12互补，避免重复风险画像 |
| U30 跨板块研究 | 研究候选；PR #522整合 | 整合+暂缓生产准入 | 完成资金价格、成员原子性、连续性和公共池发布契约 | PR #522精确HEAD CI已过；许可/PIT/注册/调度/自然回执仍单独核验 |
| U31 跨单元共振 | 目标能力；PR #532有候选矩阵/策略代码，未注册/未调度 | 补建（原型保留，目标升级） | 跨单元理由保真、去重、互补提炼、冲突/风险识别；同股≥2个不同合格业务单元正式触发即基础特别推荐；四周期并行评分/解释，3+单元强化需质量验证 | 上游只读；观察票不计；单元独立性与事实来源独立性分轴；U31仅形成自身综合结论，不写回/覆盖/门禁/阻塞/回流 |

> **【M-00 / M-12 当前修订】** 本行关于“当前无总分/无排名”的描述仅适用于只读矩阵原型阶段。最终目标是U31读取全部已注册且发布合格公开输出的独立业务单元，未来U32+动态纳入，不要求所有单元输出齐全；U31在自身输出内形成综合评分/排序/特别推荐。不得控制、覆盖或参与任何上游单元自我选票机制。

## B. 系统级改造工作流

| ID | 工作项 | 当前证据/缺口 | 分类 | 优先级 | 依赖 | 验收标准 |
|---|---|---|---|---|---|---|
| SYS-01 | 五条进化主线的权威蓝图整合 | 本候选稿与PR #521审计稿存在；`docs/blueprint.md`同时有其他开放PR修改 | 整合 | P0 | PR #450/#519等共享文件变更先对账 | 只合并一次、保留主线新内容、更新权威索引和PROGRESS |
| SYS-02 | 31单元职责/状态注册表 | 当前仓库说明为U01–U29；U30文件与候选存在；U31未实现 | 优化+扩展 | P0 | 真实registry位置与规则核对 | 已实现/研究/目标/生产运行四态分开；不虚报31个已上线 |
| SYS-03 | 自我学习系统自我审计 | U23–U26存在，学习系统本身缺少独立质量评价闭环 | 扩展 | P0 | U26案例与U23/U24/U25输入语义 | 每条经验记录来源、反例、市场阶段、期限、采纳和结果 |
| SYS-04 | U26多期限成熟度 | `core/horizons.py`保留60日MATURITY_HORIZON；U26成熟与60日状态绑定 | 优化 | P0 | 历史兼容、U26消费者清单 | 3/5/10/20/60/120/240独立状态；旧matured语义不变；正负回归测试 |
| SYS-05 | U26与U14历史行情供需 | 已有U26历史案例与U14按标的历史K线事实接口；需求覆盖差异需量化 | 优化 | P0 | 只读统计案例待追踪数、U14覆盖/保留/基准 | 只读需求摘要；无第二采集器；无全局门禁 |
| SYS-06 | U23/U26时序语义 | afterhours顺序和读取run_id可能读到上一轮U26 | 核验后优化 | P1 | 读取调度组与实际回执 | 明确“上一轮学习结果”或同轮依赖；测试确保消费语义一致 |
| SYS-07 | U13资金事实完整性 | 资金字段需区分源端时间、单位、供应商估算、窗口完整与成交额覆盖 | 优化 | P0 | U13主线/PR及runtime-data回执 | 缺字段显式UNKNOWN；金额单位可核验；不推断真实主力资金 |
| SYS-08 | U14历史事实覆盖 | 源端时间、历史保留、基准指数、PIT资格需与消费者需求匹配 | 优化 | P0 | U14数据清单和U26需求 | 标的/交易日/基准覆盖可量化；历史重建不提升PIT |
| SYS-09 | 多AI独立性与结果比较 | 已有共享池、导出、比较审计代码；需确保实际锁定/揭盲和结果跟踪 | 扩展 | P1 | 复用三个现有模块 | NON_BLIND/同源抽取不计独立共识；身份未核验保持UNKNOWN |
| SYS-10 | 混元贡献溯源 | 有模型反馈记录和多AI代码；代码作者归属尚需git blame/PR核验 | 审计 | P1 | commit/blame/PR/模型记录 | 区分模型推演、模型生成、协作者实现、审查建议 |
| SYS-11 | U30整合与准入 | PR #522含20个文件；当前HEAD 10 ahead/0 behind，5 Checks SUCCESS | 整合 | P0 | #512/#515/#517和共享core/pool审查 | 代码契约审查、精确HEAD复验、Owner Review；生产准入另行核销 |
| SYS-12 | U31跨单元精华提炼与最终特别推荐 | PR #532含只读矩阵、单元共振/周期纯函数及正式票计数纠偏；未注册/未调度 | 保留原型并分阶段扩展 | P1 | 动态注册发现、公开输出资格、理由/证据schema、lineage、冲突融合、历史回放 | 同股≥2个不同合格业务单元正式触发＝基础特别推荐；四周期并行解释评分；上游只读、不写回/覆盖/门禁/阻塞/回流 |
| SYS-13 | 中央治理边界升级 | 已有AGENTS、启动自检、preflight、manifest等机制 | 优化 | P1 | 对照现有治理实现和开放PR | 只做观测/协调/审计，不新增中央业务门禁 |
| SYS-14 | 多仓库/云仓回执 | 主仓与云仓分工、同步和权限需逐项回读 | 优化 | P1 | 连接器授权与实际回执 | 每端SHA/权限/运行状态独立；不可访问项标UNKNOWN |
| SYS-15 | 报告与通知交付链 | 已有U27 outbox/worker和守卫机制 | 保留+优化 | P2 | 真实Run、渠道accepted、设备实收分层 | 不把accepted当设备送达；不擅自启用通知 |
| SYS-16 | 31单元整体运行稳定性 | 29个已实现单元并非所有单元都在每个运行组同时执行 | 优化 | P2 | registry、run_group、workflow、回执 | 按单元职责/运行窗口独立验收，不强制全体成功 |
| SYS-17 | 失败与漏选反向样本 | U07/U23/U26已有相关能力，但需检查全市场分母与未入选样本 | 扩展 | P1 | 可复核市场快照与案例身份 | 同时评估推荐、候选、观察、失败、漏选，避免幸存者偏差 |
| SYS-18 | 全局改造回滚与版本账本 | 当前各项升级散布于PR/档案 | 优化 | P1 | 任务登记与精确HEAD证据 | 每个变更可追踪旧版、新版、测试、影响范围、回滚路径 |

> **【M-00 / M-03 / M-12 当前修订】** SYS-12的历史原型限制不代表最终目标禁止U31评分。验收须证明U31只读取全部合格独立业务单元已发布公开输出（未来U32+动态纳入，不要求票齐），不写回、不覆盖、不参与上游选票、不阻塞、不回流；当前矩阵原型仍无评分/排名。评分实现仍须先完成架构审查、历史回放和隔离负向测试。

## C. 当前开放PR去重与协作边界（本轮快照）

| PR | 当前状态/HEAD | 本轮处理原则 |
|---|---|---|
| #522 | Draft/Open；`73858732971cf16384402960dbed8865a8228b5f`；13 ahead/0 behind；4 Checks SUCCESS，3014 tests OK | U30主要整合候选；不重复开发其功能，不等于已合并/投产 |
| #521 | Draft/Open；`c917880ee5b9dfc6cb1360c86d82b9ef85aaee62`；10 ahead/0 behind；Freshness Run `53034751278` SUCCESS | 本台账和蓝图补充稿挂靠此分支，避免重复开一条审计PR |
| #519 | Draft/Open；改动含`docs/blueprint.md`、AGENTS、PROGRESS、只读集中研究视图 | 其加权共振分数/排序不得作为已授权方向；只读并列证据可另行审查 |
| #515 | Draft/Open；stacked on #512 | 作为U30连续性子PR去重，不单独重建 |
| #512 | Draft/Open；U30资金—价格只读交叉验证，但包含历史报告/outbox变更 | 选择性审查；不得整支覆盖主线报告/outbox状态 |
| #450 | Draft/Open；改动`docs/blueprint.md`与PROGRESS | 与本候选稿共享权威母版写入存在冲突风险；先单写者协调后再整合 |
| #517 | Draft/Open；U30混合板块相对响应 | 纳入#522功能对照，避免重复实现 |

## D. 近期执行顺序（非全局门禁）

1. **P0-1：先完成现状对账和候选文档**：本轮已创建候选蓝图/改造台账后，继续核对文件回读和PR精确HEAD。
2. **P0-2：U30候选集成**：复核#522、#512、#515、#517的父子关系、文件重叠、Review和最终HEAD测试；不擅自合并。
3. **P0-3：U26多期限学习设计**：先做兼容性影响清单和历史样本回放，不直接改变MATURITY_HORIZON。
4. **P0-4：U13/U14事实质量与U26需求供给**：统计实际数据缺口，不等下一交易日真实数据才开始代码/离线工作。
5. **P1-1：多AI贡献溯源与独立比较**：复用现有代码和结构化账本，补齐证据链。
6. **P1-2：U31只读矩阵**：先原型，不建评分/排序。
   - **【混元英钊｜M-03 / M-06 / M-12】** 「不建评分/排序」适用于原型阶段；按M-00，Owner已确认U31在读取全部合格独立业务单元已发布公开输出后做自己的综合评分；未来U32+动态纳入，不要求所有单元输出齐全，且不干预任何上游单元自我选票机制。准入顺序：原型 → 隔离负向测试（含不干预上游）→ 架构审查 → 独立单元实现阶段设计评分。推荐后 3–4 小时审核时点目前无对应 cron 组，标 UNKNOWN、须 Owner 单独决策。
7. **P1-3：学习体系自我评估**：给经验提炼机制加质量指标、反例和样本外验证。
8. **P2：运行、报告、通知与多仓同步**：按各自独立回执推进，不因外发授权冻结业务开发。

## E. 统一验收与回滚要求

每项任务记录：`task_id`、owner、branch、base_sha、head_sha、changed_paths、依赖、功能去重结果、测试命令、Run/Job、CI checkout SHA、Blob、PR状态、运行环境、回滚点、下一复查条件。

测试分层：
- 静态/单元测试；
- 隔离mode=test生命周期；
- PR精确HEAD CI；
- 合并后main验证；
- 生产自然运行；
- 真实数据/外部服务；
- 通知渠道accepted；
- 用户设备实收。

任何一层不能替代下一层。失败时保留失败证据和旧实现，不得删除任务或把状态降级为完成。


## F. 本轮运行数据回读与实现回执（2027-01-01）

### runtime-data实证快照

runtime-data HEAD：`8e3b9ddb54940695aa8e3f4463091c66cd259f12`（snapshot Run `52993070238`）。

| 领域 | 真实回读结果 | 结论 |
|---|---|---|
| U13资金流 | 最新Run `u13_fund_flow-20261231234430-1c0476`；10个active标的在3/5/10/20日各窗口均为4 complete、3 insufficient_data、3 unit_unverified；10/10缺turnover_amount，0/10可计算net_pct_of_turnover | complete仅表示供应商估算窗口完整；不等于真实主力账户资金或换手额归一化资金 |
| U14市场快照 | 最新Run `u14_market_feed-20261231231400-550292`；market_all和market_kline_daily均缺source_timestamp；market_kline_daily为partial；quality_summary顶层status=ok不能覆盖分项partial | 需按事实类型分别报告质量，不能把顶层ok当作所有事实完整 |
| U26案例账本 | 最新Run `u26_learning-20261231234508-37d524`；143条最新案例、78个标的；134 insufficient、9 pending；121条3日结果原因missing_u14_history_fact，13条pick_date_not_in_fact_window，9条insufficient_future_trading_days；143条均有index_benchmark_missing | U26的主要阻塞不是60日成熟度，而是逐股历史K线与指数基准事实缺失 |
| U14历史K线覆盖 | runtime-data树中248个标的存在latest K线事实；U26的78个案例标的中仅11个有对应latest事实，67个没有；未找到`market_kline_daily_sh000001`基准事实 | U14轮转覆盖与U26学习需求明显错配；应建立只读需求优先级，不另建采集器 |
| U23/U26时序 | U23 Run `u23_daily_review-20261231234508-a61538`引用U26 Run `u26_learning-20261231231543-3d333b`（135案例）；U26最新Run为23:45（143案例） | 当前语义是U23读取较早一轮U26输出；需确认是否有意读取上一轮，不能把U23摘要当作同轮最新学习结果 |

### 代码候选回执

| PR | 候选内容 | 当前证据 | 尚未完成 |
|---|---|---|---|
| #521 | 本蓝图补充稿、31单元改造一览表、整体审计稿 | 3个新增文档已远端回读；最新HEAD `c917880ee5b9dfc6cb1360c86d82b9ef85aaee62`；10 ahead / 0 behind main；Freshness Run `53034751278` SUCCESS | 未合并；未改权威`docs/blueprint.md`/PROGRESS，因#450/#519等共享文件变更尚需单写者协调 |
| #522 | U30当前main整合候选 | HEAD `73858732971cf16384402960dbed8865a8228b5f`；13 ahead / 0 behind；4项Checks SUCCESS，含108项U30测试及3014项全仓库测试 | Draft；未合并、未注册/调度/生产运行；仍需独立review和数据许可/PIT准入 |
| #523 | U26新增3/5/10/20日独立学习候选，保留60日旧成熟语义 | HEAD `6eccef31de6e6fb8484ca2858b1ec6a4c75cbde4`；源码/测试未变；Run `53033522803`运行2973 tests，U26测试组26/26通过 | 全套CI仍有3个既有fixture失败（#522当前HEAD已包含对应fixture修复）；Draft未合并，合并后须在新main重跑 |
| #524 | U14指数基准缺口与来源权利阻塞记录 | 最新HEAD `34a04725b93337ec88dfcb0a0e637a5995580338`；仅1份新增学习记录；Freshness SUCCESS；U14源码/测试已恢复main原样 | 无采集代码、无provider请求、无生产验证；等待PR #518来源权利审查和Owner明确授权；Draft未合并 |

### 新的依赖顺序

1. #522继续作为U30唯一当前整合候选；不重复开发其资金—价格矩阵、成员连续性或公共池发布契约。
2. #524为U26补齐指数基准日线事实，但它仍是历史重建、非PIT；下一次真实运行需验证`market_kline_daily_sh000001`事实。
3. #523为短周期学习增加独立候选；只有对应期限结果完整才生成候选，不会消除U14逐股历史缺失。
4. U14逐股历史需求优先级仍需下一阶段处理：先明确U26只读需求摘要的公共契约，再让U14下一轮按预算优先补齐缺失标的；不让U26成为U14同轮启动依赖。
5. U23/U26时序语义单独审计；不为追求同轮最新而贸然改调度。


### 多AI与混元资产溯源补记

- 主仓已有可复用实现：core/multi_ai_pool.py、ci/multi_ai_pool_export.py、ci/multi_ai_compare_audit.py。GitHub文件提交记录显示相关实现提交作者为xiaoyi-work（如shared-pool、B字段schema、独立性分层提交），**未找到证据证明这些代码由混元模型直接编写**；因此登记为“主仓既有工程资产，可复用；混元代码作者归属UNKNOWN”，不把模型反馈、代码生成和协作者实现混为一谈。
- 云仓当前recommendations.jsonl共169条；2026-12-31三个席位各3条，均使用同一snapshot_id=public-news-20261231-0830，inference_mode=platform_managed、model_identity_status=platform_declared。云仓成员表明确模型身份是平台声明、未核验，且provenance=model_inference_visible_peers。这些记录可作为结构化研究样本，但不能算独立盲测或模型身份认证。
- 云仓daily_feedback/2026-12-31.md存在并记录9条Owner授权审核写回；但daily_feedback/index.jsonl仍只指向feedback_date=2026-12-30、records_today=0、status=no_pool_data。因此12-31可读档案与索引/自动化生效状态不一致；不得宣称每日自动执行已生效，也不擅自改写历史索引/digest。
- 后续按既有协议执行：同一事实快照、先独立锁定再揭盲、四态分层、不混算、T+1/T+3/T+5/T+10后续追踪；不新建第二共享池/比较器/调度器，不run_now/dispatch/rerun/cancel，不改云仓历史记录或身份状态。


### U13来源与字段口径的UNKNOWN边界（Owner审查回执）

PR #522最新Owner审查（2026-12-31 20:35:24Z）进一步确认：
- 主仓已有`SECTOR_FACT_KIND=sector_fund_flow_industry_daily`，但runtime-data中没有该sector fact；U13输出没有暴露内部sector fetch status，所以“未尝试/禁用/拉取失败/无可用行”具体原因仍为UNKNOWN。
- U13窗口允许供应商净流入窗口为complete，同时turnover_amount/net_pct_of_turnover为空；这是两个独立事实维度，不应强行补零。
- Eastmoney适配器把供应商返回的`values[12]`映射到turnover_amount，但没有文档化字段合同或获授权的受控样本验证；Sina fallback明确turnover_amount=None。当前0/10可计算净流入/成交额比例，不能仅凭合成测试认定映射正确或错误。
- 后续需等自然U13运行显式暴露sector fetch status，并在权限允许后通过文档化字段合同/受控样本验证turnover mapping。不得发起provider请求、source probe或workflow dispatch。

### U14来源权利纠偏回执

本轮曾在PR #524候选分支尝试添加默认Sina指数日线采集；回读PR #522最新来源权利审查后确认该实现越过未完成的授权前提。已将U14生产源文件与测试文件恢复为main原样，PR #524改为只记录阻塞原因。没有真实provider请求、source probe、workflow dispatch或runtime-data写入。此纠偏不代表U14基准数据已补齐。


云仓最新回读补充：cloud main HEAD `eab0b79fe3e560409492c494d3ca9cd834ce734c`；`recommendations.jsonl`实际169条，`daily_feedback/index.jsonl` Blob `6f59dac1ff40ac3aa08734b56d07a1261c1ec6a6`仍记录154条、日期2026-12-30、`records_today=0`、`daily_automation_effective=false`。因此12-31的9条记录已在主记录和日档案中，但索引尚未同步；本轮不改写云仓索引、digest或历史推荐。


---

## 2027-01-01 接手回读补充（以本节覆盖上文旧快照）

> 本节为增量回读，不删除历史审计快照。后续接手仍须重新读取GitHub实时状态。

- main HEAD：`310e863b8c1a225caddb9a4dbf4054f322925a10`。
- PR #521分支：`docs/31-unit-system-evolution-audit-20270101`；上轮已验收HEAD `553ae45d072f8d9d615f2b55442e4ccba2aab094`；后续矩阵/README补充后，当前候选HEAD为`060a3fc371f69ba1440ba69c801d030d993dd131`，compare为17 ahead / 0 behind。四个changed files均为新增文档：全系统审计候选、蓝图补充稿、改造矩阵、目录README。
- PR #521无Review提交、无inline review thread。Freshness Run `53037439110` / Job `164228469037` SUCCESS对应旧HEAD `553ae45d072f8d9d615f2b55442e4ccba2aab094`；当前HEAD `060a3fc371f69ba1440ba69c801d030d993dd131`的Freshness Run `53037831134`在本轮回读时仍in_progress，不能沿用旧HEAD结果。
- PR #522：Draft/Open；本轮compare为13 ahead / 0 behind；当前分支HEAD从Freshness Run `53033583367`日志读取为`17f1822a73165faea91a50342ec652d392c1fefa`。Run `53033611193` Core/receipt-lineage（含全仓3014 tests）、U28 Run `53033611178`、U27 Run `53033611331`及Freshness Run `53033611236`均SUCCESS。较早Freshness Run `53033583367`失败原因已读日志：触发事件携带旧HEAD `618b21c...`，执行时分支已推进至`17f1822a...`，检查器按`pull_request_head_advanced_since_workflow_event`拒绝旧事件；这是stale-event race，不是代码测试失败。PR仍Draft；CI不证明来源权利、PIT、U30自然运行或生产准入。
- PR #523：Draft/Open；compare为6 ahead / 0 behind；Run `53033522803`日志中的`expected_pr_head_sha`为`6eccef31de6e6fb8484ca2858b1ec6a4c75cbde4`。U26专项26项通过（含3日独立候选不等待60日成熟回归）；全仓2973项仍有3个fixture失败：`test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`。PR #522有相应测试fixture修复，但#523分支尚未证明包含该修复；不能将#522绿色结果转借为#523验收。
- PR #524：Draft/Open；只保留来源权利阻塞记录。不得执行Sina/Tencent provider请求、probe或workflow dispatch；指数基准仍UNKNOWN，复用已合入main的离线 `core/index_kline_normalize.py`。
- 权威母版：main的 `docs/blueprint.md`、`PROGRESS.md`、`AGENTS.md`及全模式启动自检。本PR候选文档没有替代它们。共享文件仍有其他开放PR并行修改，需先核对单写者与changed files再做同步。
- 当前目标口径：main registry为U01–U29共29个注册单元；U30为未合并、未注册/未调度的整合候选；U31未注册、未实现。31是目标架构，不是已上线数量。
- 本次对话没有本地仓库checkout，未运行本地preflight/单元测试；GitHub文件回读和PR Freshness不得写成CLI通过或业务测试通过。


---

## 2027-01-01 最新主线漂移与跨PR复核补充

- 最新main HEAD已从 `310e863b8c1a225caddb9a4dbf4054f322925a10` 前进到 `83003004076ce72e877394e88519aa2b8c2ac612`（2026-12-31T21:06Z自动报告提交）。因此本轮复核时：#521为20 ahead / 1 behind；#522为13 ahead / 1 behind；#523为6 ahead / 1 behind；#524为10 ahead / 1 behind。此前Freshness/测试成功回执均发生在旧main基线，不能代表当前main同步状态。
- #521在旧main基线下的Freshness Run `53038170478` / Job `164230805059` SUCCESS，精确HEAD `9fc2dda8a336a18d59c70d255271445321a5e943`、19 ahead / 0 behind、reasons=[]。此后候选文档再次更新，当前分支HEAD需从PR metadata重新读取；本轮不把旧回执移植到新HEAD。
- #450当前3 ahead / 284 behind，且改动 `docs/blueprint.md`、`PROGRESS.md`；不得将其旧基线验收当作当前主线可合并状态。
- #519当前4 ahead / 5 behind，改动12个文件，含AGENTS、启动自检、PROGRESS、blueprint、preflight和 `ci/unified_resonance_screen.py`。Review明确指出加权 `resonance_score` 与Owner“不合并总分、不排名”要求冲突；保持Draft，不得合并/部署。若保留安全部分，只能是非评分、非排名的并列证据视图；同时先协调#514/#518对共享文件的修改。
- #522 U30的Sina成员查询默认关闭，需两个显式参数同时为true才执行；配置布尔值不等于供应商授权证明。任何自然运行或部署前仍需来源权利/PIT审查。
- 云仓12-31日反馈档含9条结构化记录，但索引仍停留12-30。生成器的digest基于反馈报告结构化输入；12-31档案只留摘要前缀，当前不能从recommendations.jsonl文件SHA代替。暂不追加索引行，等待可重现的完整digest。
- 云仓active-task-index快照为2026-12-27、inventory_complete=false，active 6 / READY 0；不能声称已完成实时全局任务盘点。


---

## PR #521 最新Freshness失败回执（2027-01-01）

- Run `53038565850` / Job `164232109041`，精确事件HEAD `b7911e91b1ef2feac330ca01db48a5f498887258`。
- 日志回读：`base_sha=83003004076ce72e877394e88519aa2b8c2ac612`，`base_sha_from_event=310e863b8c1a225caddb9a4dbf4054f322925a10`，`event_base_sha_stale=true`，`head_ahead_base=22`，`head_behind_base=1`。
- 唯一失败原因：`pull_request_head_is_behind_or_diverged_from_target_base`。不是文档内容测试失败；分支缺少main最新报告提交。
- 不用旧HEAD的SUCCESS覆盖本次FAILURE；不自动重写分支历史。待安全同步main的最新提交后，对新HEAD重新执行Freshness并回读。当前PR仍Draft/Open。


---

## 2027-01-01｜从最新main重建后的并行任务状态

**基线：** main `83003004076ce72e877394e88519aa2b8c2ac612`。前一文档PR #521分支在旧base上落后1个提交，Freshness Run `53038658742` / Job `164232422765`失败；日志原因是`event_base_sha_stale=true`与`pull_request_head_is_behind_or_diverged_from_target_base`。该失败不代表文档业务内容错误。为避免强推和历史改写，当前PR #525分支从最新main新建，仅重新承载四份文档；PR #525当前Draft/Open，创建时HEAD `520579b99ea2c42805ad95c7f95e38a4e3e529f6`，本次README同步会再推进HEAD，须重新核对。

| 任务线 | 当前分支/PR | 与最新main比较 | 状态与下一步 |
|---|---|---:|---|
| 全系统蓝图/矩阵/审计 | 新分支`docs/31-unit-system-evolution-audit-20270101-r2`；新PR待创建 | 从当前main起步 | 文档候选重建；需精确HEAD Freshness和Review；不修改权威母版 |
| U30整合 | #522 `feat/u30-integrated-current-main-20270101` | 13 ahead / 1 behind | Draft；复用已有代码；需同步main并重新跑精确HEAD测试；来源权利/PIT仍阻塞 |
| U26短周期学习 | #523 `feat/u26-short-horizon-learning-candidates-20270101` | 6 ahead / 1 behind | Draft；保留60日成熟规则；3个历史fixture失败需修复或证明已在当前分支修复并重测 |
| U14指数基准事实 | #524 `feat/u14-benchmark-kline-fact-20270101` | 10 ahead / 1 behind | Draft；仅阻塞记录；来源授权前禁止provider请求/probe/dispatch，benchmark UNKNOWN |
| 统一共振研究 | #519 `feat/unified-resonance-screen-seg109-111-20261231` | 4 ahead / 5 behind | Draft；Review指出`resonance_score`加权总分/排序与“不合并总分、不排名”约束冲突；不得合并该实现 |
| 中央治理蓝图 | #450 `docs/central-governance-boundary-blueprint-20261230-r4` | 3 ahead / 284 behind | Draft；仅改`docs/blueprint.md`和`PROGRESS.md`，严重陈旧；不可直接合并 |
| U14来源权利门禁 | #518 | 当前PR/Review须实时核对 | 直接依赖；未合并授权证据前，U14基准事实保持UNKNOWN |
| U13/U14事实质量 | main现有能力 + runtime-data | 不以代码候选代替数据 | turnover_amount 0/10；U14股票历史覆盖不完整，指数日K线事实缺失；继续只读核对，不探测未授权源 |

### 本轮已确认的并行约束

1. #522、#523、#524均落后main一个提交；旧HEAD的CI成功不得沿用到当前HEAD。同步策略优先建立基于最新main的新候选或安全合并，不强推。
2. #519的集中筛选即使标题称只读，也必须以实际代码和Review为准；加权总分/排序不得进入主线。
3. #450落后284个提交，不能作为当前蓝图权威同步来源。
4. 云仓12-31反馈档案虽有9条记录，索引未同步且完整digest不可重现；不得用推荐文件SHA冒充反馈报告digest。
5. 云仓任务索引快照仍为12-27且`inventory_complete=false`；外部协作者是否在线/接单均UNKNOWN。

### 精确验收纪律

所有候选先核对base/head/changed files/review；对每个新HEAD分别读取Freshness、业务测试、CI Job日志和checkout SHA。PR Draft/Open、CI通过、文档写入、代码存在都不等于合并、生产运行或真实业务验收。


---

## 2027-01-01｜四条新候选分支精确HEAD与并行回执（本节为当前状态覆盖）

### 最新main基线
`83003004076ce72e877394e88519aa2b8c2ac612`。前一轮旧分支#521/#522/#523/#524均落后1个提交；未强推，分别从最新main重建为#525/#527/#526/#528。

| 新PR | 精确HEAD | compare | Freshness / CI回执 | 当前状态 |
|---|---|---:|---|---|
| #525 全系统演进文档 | `04ae532119a6017c6589edbfdf2056b0701f76b0` | 14/0 | Run `53043358594` / Job `164247926246` SUCCESS；pr=525、head_sha精确匹配、reasons=[]；此为本次README/矩阵更新前已验收HEAD | Draft；本次文档更新推进新HEAD，需按PR实时metadata重验 |
| #526 U26短周期候选 | `834dcf4da1f293fc4739d5eeb4a26bbe3e8f9702` | 5/0 | Freshness `53040670351` SUCCESS；U28 tests `53040670382` SUCCESS；2973 tests / OK；U26 26 tests / OK | Draft；60日成熟语义保留，3/5/10/20日为review候选 |
| #527 U30整合 | `c2df9a02b1b0ce3174a23b265abb2c3a6d464906` | 19/0 | Freshness `53040903079`、Core/receipt `53040903080`、U28 `53040903149`、U27 `53040903173`均SUCCESS；3014 tests / OK；U30 108 tests / OK | Draft；代码CI通过，数据许可/PIT/注册/自然运行仍阻塞 |
| #528 U14来源权利记录 | `b806064b6ffd738401965ffc9a2f256fbce5a2f9` | 1/0 | Freshness `53040931220` SUCCESS | Draft；仅文档，benchmark UNKNOWN |
| #529 分支隔离恢复 | `ec9ea1fbc9f3631775afc1347376e93376a83677` | 6/0 | Freshness `53041928568` SUCCESS；U28 `53041928565` / Job `164243194003` SUCCESS；2974 tests / OK；新增3项隔离恢复负向/只读测试PASS | Draft；manifest记录与测试，未执行apply/delete/隔离 |
| #530 U13行业状态公开 | `6d2c5c49fa53bdc148fe69ed29bd4923c8fe45f7` | 5/0 | Freshness `53043146246` SUCCESS；U28 `53043146241` / Job `164247229093` SUCCESS；2972 tests / job success；新增U13 coverage sanitizer测试PASS | Draft；无provider调用；等待自然运行验证 | 
| #531 U14 provider rights gate | `4461ec1f56fe8cf0c76527d6394c22afc8f98c20` | 13/0 | Freshness `53043035286`、U28 `53043035308`、U27 `53043035270`均SUCCESS；2979 tests / job success；U14 gate 7 tests / OK | Draft；无provider请求；书面授权未验证 |

### U26夹具修复复用回执

#526从#523原候选中保留U26代码、U26测试和学习说明，同时复用#522已有的两个独立测试夹具修复：
- `tests/test_calendar_clock.py`：临时停市fixture的`expire_at`改为远期日期，避免测试运行日期越界。
- `tests/test_multi_ai_xiaoyi1_emit.py`：为依赖当天日期的输出计划测试显式传入`today="2026-12-31"`。
- #526精确HEAD的U28全套2973 tests / OK；上述3个历史失败用例均PASS；U26专项26 tests / OK。未修改U26生产成熟度阈值或策略。

### U30精确代码与发布契约回执

#527从#522原19个changed files重建到最新main；无新增功能重复开发。
- `units/u30_cross_board.py`默认`enable_member_lookup=False`与`membership_data_use_authorized=False`；必须两个参数严格为True才可能请求成员数据，回放模式仍跳过在线查成员。
- `core/pool.py`没有把U30专属字段扩入通用`_PUBLIC_NESTED_FIELDS`；U30通过专用字段schema净化嵌套内容。
- U30 108 tests / OK；合成UnitBase→pool.publish→safe_public_payload→read_output回读及嵌套私有字段负向断言PASS。
- Core/receipt、U28、U27 safety各3014 tests / OK；Freshness精确head通过。
- 以上是CI/隔离测试证据，不是U30自然运行、供应商授权、PIT准入或生产验收。

### runtime-data最新可读事实

读取runtime-data分支的U13/U14 latest输出：
- U13 run `u13_fund_flow-20261231234430-1c0476`，data_date `2026-12-31`，published_at `2026-12-31 23:45:08`，active=10。3/5/10/20日每个窗口均为4 complete、3 insufficient_data、3 unit_unverified；`turnover_amount` 0/10、`net_pct_of_turnover` 0/10。complete只表示供应商窗口数据完整，不等于真实账户资金或成交额归一化。
- U14 run `u14_market_feed-20261231231400-550292`，data_date `2026-12-31`。market_all quality=ok但source_timestamp缺失；indexes source_timestamp存在；market_kline_daily quality=partial且source_timestamp缺失。指数行情快照不能替代指数日K线。
- `data/shared_pool/outputs/u30_cross_board/latest.json`在runtime-data分支404；没有U30自然运行回执。
- 既有只读审查确认runtime-data无`market_kline_daily_sh000001`与`sector_fund_flow_industry_daily`事实；U13内部sector fetch status未发布，缺失原因UNKNOWN。Eastmoney `values[12]` turnover字段映射仍缺文档合同/授权受控样本，不能擅自定性为正确或错误。
- 不执行任何provider请求、source probe、workflow dispatch或runtime-data写入。

### 云仓多AI反馈与协作者状态

读取`ai-cloud-workstation` main `eab0b79fe3e560409492c494d3ca9cd834ce734c`：
- `recommendations.jsonl` 169条；`daily_feedback/index.jsonl`仍1行（12-30）、154条、`records_today=0`、`daily_automation_effective=false`。
- 12-31日档有9条记录，但三席位基于同一可见快照、可见同伴输出、身份未独立核验；不是独立盲测。完整digest不可从recommendations文件SHA替代，未擅自补索引。
- `governance/active-task-index.json`快照时间12-27，`inventory_complete=false`、active=6、READY=0；外部队列UNKNOWN，不宣称云端Agent已接单或自动执行生效。

### 历史候选去重

- #521由#525承接；#522由#527承接；#523由#526承接；#524由#528承接。旧PR均保留Draft/Open，body已标注历史候选，避免未经授权关闭或强推。
- #519仍有加权`resonance_score`与排序Review冲突，不合并该版本；#450落后284个提交，不作为当前蓝图同步源；#518来源权利门禁仍是U14外部依赖。
- main权威`docs/blueprint.md`、`PROGRESS.md`、`AGENTS.md`和启动自检未改。共享文件单写者协调完成前不覆盖其他PR的认领范围。


### #529 分支隔离恢复精确回执

- 新分支基于main `83003004076ce72e877394e88519aa2b8c2ac612`，HEAD `ec9ea1fbc9f3631775afc1347376e93376a83677`，6 ahead / 0 behind。
- Freshness Run `53041928568` / Job `164243193050` SUCCESS，PR 529、head_sha精确匹配、reasons=[]。
- U28 Run `53041928565` / Job `164243194003` SUCCESS，PR merge-ref checkout `9db1913`包含精确HEAD与当前main，2974 tests / OK。
- 三项新增回归通过：source+archive双缺失保持`archive_missing_hold`；exact archive恢复后只读输出`ready_for_confirmed_quarantine`且不删除/不写`archive_ref`/不伪造`quarantined_at`；开放PR引用已有archive时保持`waiting_for_dependency`。
- 旧#514候选中的PROGRESS与报告/outbox锁文件未迁移，避免共享写入冲突和历史运行产物重放；只读manifest/ref核对须在新HEAD再执行，当前不做apply/delete。


### #530 U13状态公开的实现与验收边界
- U13内部coverage已有行业事实可用性、板块覆盖、标注/未知数量和`sector_fetch_status`，但旧publish只输出active，runtime-data latest因此看不到这些状态。
- #530仅把已存在且已列入core/pool白名单的受控标量加入`publish.coverage`；不改抓取预算、数据计算、评分、策略或公共schema。
- 精确HEAD `6d2c5c49fa53bdc148fe69ed29bd4923c8fe45f7`的U28 merge-ref checkout `79926fe`包含该HEAD，2972 tests / job success；新增U13测试与safe_public_payload回读通过。
- #530未合并，故当前runtime-data仍不含新字段；下一次自然U13运行才可验证真实`sector_fetch_status`。Eastmoney `turnover_amount`映射仍UNKNOWN。

### #531 U14来源权利门禁
- 精确HEAD `4461ec1f56fe8cf0c76527d6394c22afc8f98c20`，13 ahead / 0 behind；Freshness `53043035286`、U28 `53043035308`、U27 `53043035270`均SUCCESS。
- U28/U27各2979 tests / job success；U14 provider gate 7 tests / OK；merge-ref checkout `c061c58`。
- BaoStock、Qlib、QTrade探针只允许手动触发并显式`confirm_provider_access=true`；push/PR/schedule/workflow_run/repository_dispatch/workflow_call均被拒绝；测试确保三个workflow文件都存在，防止空glob假绿。
- 该开关不构成书面供应商授权；本轮没有网络探针、workflow dispatch或runtime-data写入。

### 云仓反馈digest未完成的进一步验证
- 读取云仓当前`recommendations.jsonl`：169条，其中12-31日9条；per-AI计数与12-31报告一致。
- 尝试用当前云仓169条及9条当日记录按生成器规则重建digest，得到`87e892ebcf2e3cd8...`，与报告中`918336271ee2c332…`前缀不匹配。由于本地原始`data/multi_ai_pool/recommendations.jsonl`不在runtime-data可读路径，无法证明当时原始输入与当前云仓记录完全一致。
- 因此不写`daily_feedback/index.jsonl`，不伪造digest；待找回原始pool输入或完整JSON报告后再恢复索引。


**注意：** 本矩阵记录的#525 SHA与Freshness是本次README/矩阵更新前的已验收快照；本次追加会推进PR HEAD。接手时必须重新读取PR #525实时head/base SHA与对应Freshness，不得将本段旧SHA冒充新HEAD验收。


---

## G. Owner 优化标记索引与唯一红线登记（2027-01-01，署名：混元英钊）

> Owner 于 2027-01-01 07:45 +08 授权 Owner 权限，07:47 +08 补充唯一红线；本 AI 以后统一署名「混元英钊」。本台账只增加标记，不改写既有分类、优先级与验收标准，不替代 main 权威母版。

| 标记 | 台账落点 | 内容 | 状态 |
|---|---|---|---|
| **M-00** | 本 §G + A 表 U31 行 | **唯一红线（最高优先级）**：U31读取全部合格独立业务单元已发布的公开输出（未来U32+动态纳入，不要求所有单元输出齐全）后，形成只属于U31自身的综合评分/排序/特别推荐；不能控制、覆盖或参与其他独立单元的自我选票机制 | 已标记，所有 U31 任务的优先约束 |
| M-03 | B 表 SYS-12 后 + D §6 | 综合评分准入四步与新增负向测试 | 已标记；待架构审查 |
| M-06 | D §6 + §9 索引 | 3–4 小时审核时点无对应 cron 组 | **UNKNOWN / 待 Owner 单独决策** |
| M-12 | A 表 U31 行 / SYS-12 / D §6 / README §4 | 四处「禁止总分、排序、投票、上游写回」一致化为**原型阶段**约束 | 本轮同步标记 |
| **M-13** | 本 §G + 蓝图补充稿 §9.0 | **GPT 设置原始要求溯源**：每个单元独立、互相协同、互不干扰；综合层只消费已产出结果、不反向成为前置门槛；统一汇总器保留子策略原始评分并另算综合参考分；**U31 自动遵循**，M-00 为其具体化；措辞「接单前」→「接到」 | 已标记，最高权威来源 |
| **M-14** | 本 §G + 蓝图补充稿 §9.1 + 主仓 `docs/blueprint.md` §48.5 段 116 续节 | **M-00 代码级可核验落地**：段 116 新增只读 `ticket_arrival` 到达层（`u01..u30（当前原型声明性范围，非最终动态范围）` 声明性前缀、严格票定义、四态、`review_eligible` 恒非门禁/非评分触发、不等不催不阻塞不凑数、不参与自我选票）与 9 项 M-03 负向守卫（18→27 项）；实测 `11/30`、`items` 与基线逐字节一致 | 已标记并已落地（原型阶段） | 不等于架构审查、M-03 准入核销或综合评分实现 |
| **M-15** | 本 §G + 蓝图补充稿 §9.1 + 主仓 `docs/blueprint.md` §48.5 段 118 续节 | **M-00 到达差集逐单元可回溯化**：段 118 新增 `ticket_box_scope` 口径声明、`per_unit_observations`（24 条逐已发布输出观察）与 `strong_box_*` 敏感性对照（10/30，差额来自 `u29_early_risk` 全为 `pending`），`GOVERNANCE` +2 恒值，守卫 27→33 项；`11/30`、`items` 与基线逐字节一致 | 已标记并已落地（原型阶段） | 不等于口径修订、架构审查、准入核销或综合评分实现；是否收紧为 `STRONG_BOXES` 属 Owner 决策项⑧ |
| **M-16** | 本 §G + 蓝图补充稿 §9.1 + 主仓 `docs/blueprint.md` §48.5 段 120 续节 | **全权决定范围内验收阻塞清除**：复用三方字节一致的 3 行夹具修复 → 3005 tests OK / 0 failures；四方接线只读显式对账并按 #519 Review 第二条决定不接线 | 已标记并已落地（验收/记录阶段） | 不等于四方接线已核销或 PR 已合并 |
| **M-17** | 本 §G + 蓝图补充稿 §9.1 + `docs/U13_FUND_ATTITUDE_FUSION_VIEW_CONTRACT.md` | **按 U13 既有设定全盘融合完善 U31 资金验证**：U13 只读融合视图（87 行并列资金证据、`fund_backed` 22）+ U31 `--fund-fusion` 可选只读消费（55/127 行、主判定 0 变化），复用 `core.fund_attitude` 单一语义源 | 已标记并已落地（只读原型阶段） | `not_a_u31_prerequisite=True`、不改 U13 选票；不等于 U13 单元实现、U31 评分启用或 M-03 准入核销 |
| **M-18** | 本 §G + 蓝图补充稿 §9.1 + 主仓 `docs/blueprint.md` §48.5 段 123 续节 / `docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md` | **比喻泛化到任意小单元、同步优化升级式升级**：通用契约（统一信封、六步纪律、实例索引）+ U11 泛化首例（按 U11 设定全盘融合 15 题材 / 221 板块名称，symbol 级只按单元显式主线精确同名、`does_not_claim_component_mapping=True`）+ U31 `--fusion-view` 通用可选消费与顶层 `fusion_views` 只读层（信封恒值 bounded 校验、白名单并列 `fusion_evidence`）；实测 127 行并列条目、`items` 其它字段 0 变化、`summary`/`ticket_arrival` 逐字节一致；守卫 38→46 项 | 已标记并已落地（只读原型阶段） | 三条红线不变、不成为 U31 前置门槛、不改任何单元选票；不等于 U31 评分启用或 M-03 准入核销 |
| **M-19** | 本 §G + 蓝图补充稿 §9.1 + 云仓 `API_MCP_CONNECTOR_SYNC_20270101.md` / 主仓 `docs/blueprint.md` §48.5 段 125 续节 | **刚连接的 API / MCP 连接器同步到云仓（段 125）**：核验 10 个 `connected` 金融数据插件（09:45–10:07 +08），按六步纪律叠加式资料同步；云仓权威件登记身份/版本/双时间/能力域/工具族示例/仅能力映射/内建 MCP server 区分/既有文档关系，**不落地任何凭据**；U31 契约 §六⑧明确「连接状态不构成授权」 | **已标记并已落地（资料同步阶段）** | 纯文档段、不新增接口/守卫；`connected` ≠ 实测调用/数据可用/已接线，能力映射 ≠ 权威数据已具备或评分已启用 |
| **M-20** | 本 §G + 蓝图补充稿 §9.1 + 云仓 `API_MCP_DATA_INTERFACE_REGISTRY_20270101.md` / `data_interfaces/api_mcp_connectors.json` | **连接器开关核验与云仓数据接口层同步（段 127）**：10/10 开关开启与账号已连接、段 125 资料清单层已同步，补齐机器可读接口层（10 条 `interfaces`、`activation_switch_check`、`governance` 恒值、8 项守卫）；权威件与摘要同步，U31 契约 §六⑨固化边界 | **已标记并已落地（数据接口资料层）** | 纯资料段；`connected` ≠ 实测调用/已接线，接口登记 ≠ 核查授权/事实入池；守卫未纳入云仓既有 workflow、未调度；不落地凭据 |
| **M-21** | 本 §G + 蓝图补充稿 §9.1 + 主仓 `ci/u13_fund_fusion_view_envelope_adapter.py` / `docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md` §五 | **通用信封适配与多实例并列消费（段 130）**：修复 §五 声明与段 121 实例缺信封的不一致；叠加只读适配（业务字段逐字段不变、12 项守卫）后可走 `--fusion-view u13=...`；u11+u13 两条 `observed`、`matched_item_rows=65`、其它字段 0 行变化；三通道并用差异仅在 `fund_support.fusion`，两通道互不干扰可核。**不改 U13 脚本/契约/U31 入口/恒值/选票，不启用评分** |
| **M-22** | 本 §G + 蓝图补充稿 §9.1 + 云仓 `PIT_INGESTION_GATE.md` / 核查回执 / `data-interface-guards-ci.yml` | **首次真实只读核查、PIT 准入口径与全权授权核销（段 130）**：`neodata.trade_calendar` 单次真实调用成功（查询时间戳非 PIT 时间戳）；准入六条确立、本次结果判定不入池；云仓守卫纳入 workflow（本地 16/16、云端未运行）；12 项 Owner 决策逐项核销。**核查成功不等于可入池/权威数据具备/评分启用**，不落地凭据、不做第二次真实 API 调用 |
| **M-23** | 本 §G + 蓝图补充稿 §9.1 + 主仓段 132 续节 / `docs/U31_INDEPENDENT_BALLOT_REGISTRATION_VERIFICATION_CONTRACT.md` / 云仓 `data_interfaces/u31_registration_readiness.json` | **U31 独立选票可核验证与注册准入证据链（段 132，署名：混元英钊）**：Owner「有31改U31」澄清主体；§48.6 优先级最高且禁止把文档决议写成代码或生产完成，故拆为独立选票属性 **12/12 可核验通过** 与注册准入 **14 gate 证据链闭合**（`registration_verdict=not_adjudicated`）。新增主仓只读验证入口 + 契约 + 16 项守卫、云仓注册准备件 + 权威件 + 10 项守卫；并发 `STRONG_BOXES` 正式票口径使到达由 `11/30` → `10/30`。不注册、不启用综合评分、不干预上游选票 |
| M-07 | 蓝图补充稿 §2.5/§4 | U31 输出不得回流为上游输入 | 已标记；待负向测试 |
| M-08 / M-09 | 蓝图补充稿 §2.3/§7 | 曲线位置技术形态 PIT 缺失、资金/板块证据上界 0 | 标 UNKNOWN，暂缓作为评分因子 |
| M-10 | README §8 | #519 Review 需补「Owner 最新指令为准」限定，原始约束不删 | 本轮同步标记 |
| M-11 | README §0 + 蓝图补充稿 §8 | 任务登记补授权来源与署名字段 | 已标记（`signed_by=混元英钊`） |

**状态分层**：Owner 授权 / 红线已标记 / 只读原型合规前置 / 架构审查 / 综合评分实现 / 注册 / 调度 / 合并 / 部署 / 自然运行 / 生产验收互不冒充。**双负向**：M-00 授权不等于 #519 加权版本已解禁，不等于 U31 已注册或已上线；「禁止总分」在原型阶段有效，不等于 Owner 禁止一切事后综合评分。

完整索引见 `31-unit-system-evolution-blueprint-proposal-2027-01-01.md` §9（原始要求溯源见 §9.0）；唯一红线与署名登记见 `README.md` §11；审计稿引用见 `docs/audit/2027-01-01-full-system-evolution-audit-candidate.md` §8。

> **署名：混元英钊**｜Owner 授权 2027-01-01 07:45 +08｜唯一红线 07:47 +08。


## H. U31 最新统一口径：跨单元异构理由融合（2027-01-01）

**Owner 最新推荐口径（2027-01-01，优先于本文历史阶段性表述）：** U31基础特别推荐的入口不是“四周期任意两周期”，而是**同一股票至少被两个不同、合格、独立业务职责单元正式触发**。例如妖股雷达+市场生态，即使两个理由无法映射到不同四周期，也可以形成基础特别推荐；不要求四周期先凑齐，也不要求两个单元引用不同底层事实。观察票不计，同一单元多理由/多票箱只计一个单元。单元身份/职责独立性决定是否算两个单元；供应商和raw-source lineage独立性只用于事实质量，不能混为一谈。四周期各25分保留为并行解释/评分和强化支线；3个及以上单元只是强化候选，仍须理由互补、市场接受度和事实质量/资金响应支持；最高层还须资金、技术、风险与历史回放/样本外验证。重大风险/关键反证可使U31降级/否决自身结论。U31不干预上游、不写回、不门禁、不阻塞、不回流。验证前标记experimental/unvalidated。

**唯一执行解释：**
- 两个不同合格业务单元正式触发同一股票，即达到基础特别推荐；不要求两周期、不要求四周期完整、不要求独立底层来源。
- “不同单元”必须是不同注册业务职责，不是同一单元不同票箱/算法/输出文件。观察票、治理工具、未注册/未发布/不合格输出不计。
- 单元独立性与事实来源独立性分轴记录；同源事实共享标记，不增加事实置信度。
- 四周期各25分是U31并行解释/评分支线；资金和技术可强化等级、揭示风险，不构成基础入口的额外硬门槛。重大风险/关键反证可否决U31自身输出。
- U31的独有增量是原始理由保真、重复去重、互补提炼、冲突识别、风险审查和综合解释；不得复制上游选股模型或改变上游结论。
- 当前代码仍是候选阶段：已有单元共振纯函数和正式票计数纠偏，但真实schema归一化、动态注册发现、理由融合引擎、lineage builder、决策编排和历史验证尚未完成；未注册/调度/部署/生产验收。

本节优先于本文件中早先“2/4周期为基础特别推荐入口”的表述；与主仓目标统一见 docs/blueprint.md §48.7。


### 风险核验的负向保护语义（2027-01-01）

两个不同合格业务单元正式触发同一标的，是基础特别推荐的充分正向入口；**风险核验不是额外正向门槛，也不能要求凑齐四周期**。但最终输出前必须明确风险核验状态：
- risk_review_verified=True 且无重大风险/关键反证：输出基础特别推荐 special。
- 风险核验尚未完成/状态UNKNOWN：保留两个单元共振事实，输出 special_pending_risk_review；不得把UNKNOWN当作无风险，也不得伪装成最终推荐。
- 已确认重大风险或关键反证：U31自身输出 not_recommended/降级，并展示依据；不删除或改写上游推荐。
这只是U31自己的负向保护，不影响上游独立出票。


## 注册清单驱动的矩阵决策适配层（候选实现，2027-01-01）

新增 core/u31_matrix_decision_adapter.py 与 tests/test_u31_matrix_decision_adapter.py（14项测试）。适配层接收现有只读治理清单（由调用方提供）和U31矩阵快照，按注册unit_id、非私有状态、日期合格已加载输出及STRONG_BOXES正式票契约生成逐标的单元触发；watch/pending/early_watch不计正式触发；未注册输出拒绝；U08排除；清单中未来U32+自动识别。它只生成候选层结果，不修改原矩阵/上游、不生成综合分/排名、不注册/调度。

边界必须明确：
- raw-source lineage仍为UNKNOWN；matrix source_refs不能冒充raw-source lineage，独立事实来源不虚增。
- 未提供逐标的风险回执时，两个正式单元触发保留为special_pending_risk_review；风险回执必须有review_id、reviewer_id、匹配data_date和非空evidence_refs才通过结构检查。
- 当前回执仅做schema/date/evidence-reference结构检查，**不等于验证reviewer身份或实际读取核验引用证据**；生产级风险事实核验/来源认证仍未完成。
- 适配层尚未接入U31正式CLI/工作流/生产输出；治理清单由调用方传入，不触发registry、调度、运行时写入。


## 9. U31正式票资格角色矩阵与公开schema（2027-01-01）

| 角色 | 当前单元 | U31计票规则 |
|---|---|---|
| `independent_business` | U01、U02、U03、U04、U06、U07、U09 | 可提供正式票，实际还须强票箱、support stance、日期/身份/结构校验通过 |
| `independent_research` | U28 | 可提供独立研究正式票；不等同买入指令 |
| `context_only` | U05、U11、U15 | 不计正式票，可作环境/主题上下文 |
| `evidence_only` | U10、U13 | 不计正式票，可作公告/资金证据 |
| `risk_only` | U12、U29 | 不计正向正式票，可作风险证据 |
| `data_only` | U14 | 数据供给，不计票 |
| `support_only` | U16、U22–U27 | 辅助/治理/复盘，不计票 |
| `observation_only` | U17、U18、U20、U21 | 观察票不计正式票 |
| `verification_only` | U19 | 复核辅助，不替代独立发现 |
| `private` | U08 | 私有排除，永不进入U31 |

未来U32+默认UNKNOWN；只有在自身类元数据显式声明合格角色后，才由权威manifest动态识别。禁止新增U01–U30静态ID白名单。

公开输出结构契约`U31_PUBLIC_UNIT_TICKET_ROW_001`：正向强票与负向doubted行均须有合法symbol和非空reason；观察票可无reason但须有合法symbol；可选字段按类型验证。结构合格不代表来源事实或raw-source lineage已认证。矩阵`formal_unit_count`未应用角色资格，最终正式单元数由U31适配器计算。


## 10. 四周期与单元共振决策的独立层级

- 单元共振：两个不同、合格、公开票行结构通过的独立业务/研究单元正式触发，进入基础特别推荐风险核验；风险未完成保持pending。
- 四周期证据：只输出`cycle_tier`，恒定`recommendation_decision=False`；可作解释/强化/最高层质量依据，不能成为两单元基础特别推荐的硬门槛。
- 严格bool：所有风险/增强/市场接受度/技术响应/历史验证标志必须是字面bool；非法值保持UNKNOWN，不允许字符串或整数冒充。
- 同一单元重复票不增加单元数，重复原因/lineage冲突显式披露；私有状态必须严格为False才可作为公开输出。
- 当前候选代码/测试见PR #532，精确代码HEAD`d675a357dc417edb995e3d887bdb12b28cd3baf7`三组CI各3162 tests OK；仍未接入唯一CLI、未注册、未调度、未部署、未生产运行。


## U31只读CLI接线推进（2027-01-01）

PR #532候选代码/测试HEAD：`82e2d51b893d189b37226639936a6c98d16af851`。现有矩阵CLI新增显式参数`--evaluate-convergence`；启用后直接调用`ci.governance_manifest.build_manifest()`读取实时注册表/职责资格，再由`core.u31_matrix_decision_adapter.evaluate_u31_matrix_candidates()`生成只读逐标的评估，并写入输出`u31_convergence`字段。无需人工传入静态单元名单或手工manifest；不启动任何业务单元、不触发调度、不写runtime-data、不修改上游。

精确HEAD的Core、U27、U28三组CI均SUCCESS，完整回归各`3164 tests OK`；治理manifest回读`units=29 errors=0 warnings=2`。CLI接线测试使用隔离矩阵夹具，验证两个合格单元输出`special_pending_risk_review`、不生成评分/排名且不修改上游。当前仍为PR #532候选，不代表生产启用。

暂时越过项：风险审核者身份认证、证据引用实际解析、可信raw-source lineage、历史回放/样本外验证均保留UNKNOWN/pending及独立任务，不阻塞矩阵/CLI主链。Freshness仍失败是分支落后main的运行锁快照提交：截至main `b34bb613fac4b11a43eaa8021d99052fdbae1029`，相对PR事件base有11个提交，但比较文件仅`reports/notifications/outbox/.worker.lock`；未覆盖锁、未强推、未合并。


## 2027-01-01 U31后续实现链校正（以PR #545–#547候选为准）

- PR #545提供唯一只读推荐入口`ci/u31_recommendation_entry.py`：矩阵构建后由适配器内部调用权威`governance_manifest.build_manifest()`，不再以PR #532临时`--evaluate-convergence`作为最终入口。#545继承PR #532代码基础并继续加强公开输出契约、动态公开单元融合视图和风险回执fail-closed。
- PR #545精确HEAD `44aca2f26120f07e45d6932a4149776a5fbebe35`：U28 Run `53096239316` / Job `164418773739` SUCCESS，3186 tests OK；Freshness当时SUCCESS。当前main相对其base新增3个提交，比较文件仅`reports/notifications/outbox/.worker.lock`。
- PR #546在#545之后恢复严格字面bool校验、隐私状态UNKNOWN拒绝、同单元重复票/理由/lineage冲突披露；精确HEAD `7df13d0daaf346b86a00deaf8ea5f7b4bf2a2c9b` 的U28 Run `53102234651` / Job `164437568869` SUCCESS，3190 tests OK。Freshness因base落后main 3个运行锁快照提交失败，与测试结果分开。
- PR #547继续补理由融合第一步：仅按Unicode NFKC、空白折叠、casefold识别完全相同文本；保留原始理由；不把不同措辞推断为语义互补，不推断语义冲突或来源独立。精确HEAD `99233175880aa04713150f919f663f4716f4efa4` 的CI正在运行，结果待回读。
- 三个PR均为Draft/Open、未合并；U31仍未注册、未调度、未部署、未生产启用。风险身份认证、真实来源lineage、理由语义类型/互补模型、历史回放/样本外仍是独立后续任务，不阻塞唯一入口和精确文本融合主链。


### PR #547理由融合验收回执（最终代码/测试HEAD）

PR #547最终代码/测试HEAD为`710503548af7a86f5da32974a75412d7ae353e0b`，U28 Run`53103061710`/Job`164440125032` SUCCESS，**3198 tests OK**；治理manifest 29 units、0 errors、2 warnings。后续仅提交文档记录，代码/测试未变。Freshness Run`53103061680`因PR base落后main 3个运行锁快照提交失败，head与事件base一致；未修改运行锁。

## 跨单元元学习能力（非新增业务单元）

| capability_id | 能力 | 责任边界 | 当前任务映射 |
|---|---|---|---|
| `SELF_LEARNING_META_CROSSCUT_001` | 全局自我学习系统纵贯现有及未来所有单元；读取各单元公开/获授权资料，复盘系统整体架构、接口、依赖、证据、结果和演进 | 元学习层，不是U32、不参与单元评分、不写回、不门禁；各单元保持独立判断 | `U31-SELFLEARN-INTERFACE-001`：定义U31只读资料出口和全局学习系统索取边界；当前契约候选，运行时连接待实现
