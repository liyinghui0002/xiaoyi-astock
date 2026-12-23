# U26细化蓝图：多AI独立选股研究池与A股策略学习

## 核心定义（按用户补充修正）

外部AI不是来给用户做推荐的，也不是只针对已经形成的候选发表点评。它们应当：

1. 从授权的shared_pool中自行选取公共资料，包括行情、资金、公告、政策、行业、题材、公司和市场环境事实；保留事实引用、as_of与来源时间。
2. 独立运行各个选股小单元的业务逻辑，逐单元分析；不是把全部逻辑混成一个AI总策略。覆盖系统内所有选股相关小单元，按各单元职责和可用公共数据执行。
3. 只提交研究发现，不做面向用户的推荐。输出候选发现、观察对象、关联关系、证据、看多/看空论据、不确定性、继续观察条件和失效条件；不得输出买入/卖出/推荐结论，不得替U27生成通知。
4. 结果按单元归档。每个外部AI的每次运行必须带unit_id、模型/策略版本、run_id、as_of、提交时间。可写入对应单元的独立AI研究分区，也可先进入统一multi_ai_selection_pool再按unit_id索引；两种组织方式都必须保留模型身份和原始记录，不能混成共识结果。
5. 供小艺学习单元比较。U26按同一as_of、同一单元逻辑、同一共享事实快照，对比小艺单元与各外部AI的发现覆盖、漏选、误报、首次发现时间、理由和证据差异；后续再关联OutcomeLabel和样本外结果。

## 共享池与权限边界

- 外部AI只读取获授权的共享池公共事实和允许公开的资料。
- 外部AI不得读取其他小单元的私有数据库、持仓、内部观察/推荐池、调度状态或私有运行日志。
- 外部AI提交的研究结果进入独立的多AI研究记录区，不直接写入U01–U27业务状态，不得覆盖任何单元自己的候选、观察、评分或判断。
- 对应业务单元可在自身逻辑内读取经过权限允许的公共证据与U26整理的研究线索；是否吸收由该单元独立处理并留下自己的回执。
- 不做模型投票，不按多数意见形成统一推荐，不让外部AI控制生产单元。

## 建议的统一记录结构

provider、model、model_version、strategy_version、unit_id、unit_run_id、feedback_id、as_of、submitted_at、shared_pool_snapshot_id/fact_ids、selection_output、candidates、observations、replacement_suggestions、bull_reasons、bear_reasons、evidence_refs、uncertainty、raw_opinion、result_linkage。
output_scope必须为unit_research_only；selection_output内外均不得包含非空recommend/recommendations/user_recommendation/buy_signal/sell_signal等推荐或买卖信号字段。

每条记录追加保存、可追溯、可重复读取；相同ID和相同内容幂等，冲突内容拒绝覆盖。

## U26对照学习

- 逐单元比较：小艺U01 vs AI-A的U01、AI-B的U01；小艺U02 vs 各AI的U02，以此类推。
- 允许AI在小艺未发现时提交新候选；这属于独立研究发现，不是推荐。
- 保留各AI之间的分歧、少数意见和原始证据，不提前融合。
- 按相同as_of比较候选发现覆盖、漏选、误报、首次发现提前量、持续性、最大回撤、风险收益、证据质量。
- 由U26把差异整理成待验证学习案例；对应业务单元独立决定是否吸收，不自动修改策略。
- 所有历史比较遵循point-in-time原则，不能把后续公开资料倒灌到早期模型输入。

## 与回测和U28的关系

小单元回测机制是全系统共享研究基础设施。外部AI可在授权数据范围内使用同一套点时公共证据快照与回测输入契约，分别运行各单元逻辑；U28可重点利用回测做跨单元反向发现。回测不是新单元，不新增U29。U26负责组织对照学习，不控制U28或其他单元。

## 与GPT全局自我学习系统的关系

U26是小艺A股业务学习单元；GPT全局自我学习系统仍是独立系统。两者不合并仓库、状态或治理入口。

## 当前实现状态

- 第一阶段已实现U26统一多AI参与选股研究池（按unit_id索引的追加式JSONL），test/normal文件隔离，支持按unit_id读取；不属于事实shared_pool，也不是用户推荐池。
- 记录契约必填provider/model/model_version/unit_id/unit_run_id/strategy_version/as_of/submitted_at/output_scope/selection_output/raw_opinion；output_scope必须为unit_research_only。已拒绝顶层用户推荐字段，并补充递归拒绝selection_output中的recommend/recommendations/buy_signal/sell_signal等非空字段。
- 追加写入幂等、同ID冲突拒绝；原始输出和证据引用保留，不做模型融合或投票。
- 当前仍未接通外部AI的shared_pool只读授权/快照、自动运行编排、跨AI×unit自动对照报表、OutcomeLabel关联和样本外效果追踪；不能把记录接口说成自动多AI运行已经完成。


## 多AI参与选股池：按小艺单元逻辑运行，不做用户推荐（2026-12-23补充）

### 输入与执行
- 获授权的外部AI读取与小艺单元相同的 `shared_pool` 公共事实资料；外部AI对该池只读，不得写入、改写或删除公共事实。
- 外部AI不是只提交泛泛点评，而是按U01–U28各自职责和逻辑逐单元运行，分别形成自己的单元选股研究输出。每个AI可以覆盖全部适用单元，不以单一模型意见替代某个小单元。
- 输出仅用于系统内部研究比对：候选、观察状态、该单元原生排序/评分（若有）、替换假设、看多/看空依据、风险、不确定性、证据与fact引用；不向用户生成买卖推荐，不形成统一AI总榜或投票结论。

### 输出存储
- 允许两种等价落地方式：对应小单元内部按AI身份分区保存；或由U26维护统一的 `multi_ai_selection_pool`，按 `unit_id` 分区。当前第一阶段采用后者，保存在U26私有目录，不进入 `shared_pool`，也不进入用户推荐池。
- 每条记录至少保存 `provider/model/model_version`、`unit_id`、`unit_run_id`、`strategy_version`、`as_of`、`submitted_at`、`output_scope=unit_research_only`、`selection_output`、原始输出、候选、替换建议、多空理由、风险/不确定性、fact/evidence refs和后续结果关联。
- 不同AI在同一小单元的结果必须可并列回读；相同AI不同版本也保留历史。重复提交幂等，冲突内容不得覆盖旧记录。

### 学习与独立性
- U23–U26相关学习单元以同一 `unit_id + as_of + evidence scope` 比较：小艺单元原始输出、各AI同职责输出、候选交集/差集、独有发现、漏选/误选、替换建议、首次发现提前量和后续OutcomeLabel。
- 学习单元只能形成可追溯的参考、归因和改进实验；不能自动让AI结果变成推荐，不能多数票决策，也不能改写对应业务单元状态。相关单元独立决定是否吸收经验证的改进。
- shared_pool是公共输入证据池；multi_ai_selection_pool是AI逐单元研究输出池；业务单元自己的观察/候选/推荐/历史仍由该单元独立维护。三者边界不得混淆。

### 当前实现边界
- 已将第一阶段反馈记录升级为要求 `unit_id`、`unit_run_id`、`selection_output` 和 `output_scope=unit_research_only`，并拒绝用户推荐型记录；U26使用按单元可筛选的统一研究池文件。
- 目前是可供获授权AI/调用方提交的存储接口，不代表外部AI已自动读取shared_pool、自动运行全部单元或自动提交结果。模型接入、调度、只读权限、逐单元运行适配、比对报表和OutcomeLabel归因仍需逐步实现。