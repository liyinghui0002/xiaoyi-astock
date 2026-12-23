# U26细化蓝图：多AI独立选股研究池与A股策略学习

## 用户确定的运行方式

外部AI不是向用户做推荐，也不是只点评小艺已经筛出的股票。外部AI是独立的选股研究参与者：

1. **共享池取材**：在授权范围内只读shared_pool公共事实，自行选取行情、资金、公告、政策、行业、题材、公司、市场环境等资料，并保留fact/evidence引用、as_of和来源时间。
2. **逐单元运行**：分别按小艺各个适用选股小单元的职责和逻辑独立分析，不把所有单元逻辑混成一个AI总策略。AI可覆盖所有适用选股小单元；每个unit_id都形成独立运行记录。
3. **不做用户推荐**：只提交单元内部研究发现，如候选、观察、该单元原生排序/评分（若有）、关联关系、替换假设、看多/看空理由、风险、不确定性、观察条件和失效条件。不输出买入/卖出建议，不替U27生成通知。
4. **结果独立留痕**：每个AI×每个unit_id分别记录provider/model/model_version、unit_run_id、strategy_version、as_of、submitted_at、selection_output、raw_opinion和证据引用。可按单元分区保存，也可统一入multi_ai_selection_pool按unit_id索引。
5. **U26逐单元对照学习**：以同一unit_id、as_of和共享事实范围，对比小艺本单元输出与各AI同单元输出的交集、差集、独有发现、漏选、误选、替换建议、首次发现提前量和后续OutcomeLabel。

## 数据边界

- shared_pool是公共输入证据池；外部AI只读，不写入、不改写、不删除公共事实。
- multi_ai_selection_pool是外部AI逐单元研究输出池；当前统一保存在U26私有目录，不进入shared_pool，也不进入用户推荐池。
- 小艺每个业务单元自己的观察、候选、推荐、状态、历史仍由该单元独立维护。外部AI研究结果不直接写入或覆盖这些状态。
- 外部AI不得读取其他单元私有数据库、持仓、内部观察/推荐池、调度状态或私有运行日志。
- 不投票、不融合成统一AI总榜、不以多数意见覆盖少数意见或小艺单元原始判断。业务单元独立决定是否吸收研究线索。

## 统一记录契约

必需字段：feedback_id、provider、model、model_version、unit_id、unit_run_id、strategy_version、as_of、submitted_at、output_scope、selection_output、raw_opinion。
output_scope必须为unit_research_only；selection_output必须是结构化dict或list；非空user_recommendation被拒绝。
候选、替换建议、多空理由、evidence_refs、fact_ids、不确定性、市场上下文、结果关联等字段保留原始记录。
JSONL追加保存；相同ID和相同内容幂等，冲突内容拒绝覆盖；test与normal使用独立文件。

## U26学习闭环

- 同一单元横向对照：小艺U01 vs AI-A的U01、AI-B的U01；小艺U02 vs 各AI的U02，以此类推。
- 允许AI发现小艺尚未发现的候选；这是独立研究发现，不是推荐。
- 保留各AI之间的分歧、少数意见和原始证据，不提前融合。
- 评估发现覆盖、漏选、误报、首次发现提前量、持续性、最大回撤、风险收益和证据质量。
- U26把差异形成可追溯学习案例；对应业务单元独立复核是否吸收，不自动修改策略。
- 历史对照遵循point-in-time原则，不能把后续公开资料倒灌到早期模型输入。

## 与U28和回测机制关系

回测是全系统共享研究基础设施，U28重点使用，但各小单元均可按职责独立调用；外部AI在获授权条件下也可消费冻结的公共证据快照。U28可跨单元反向发现，但不能读取其他单元私有状态或覆盖其判断。回测不是新单元，不新增U29。

## 与GPT全局自我学习系统关系

U26是小艺A股业务学习单元；GPT全局自我学习系统保持独立，不合并仓库、状态或治理入口。

## 当前实现边界

- 已实现U26统一multi_ai_selection_pool JSONL追加账本，并按unit_id筛选读取。
- 已实现逐单元研究记录字段校验、禁止用户推荐字段、原始结果留存、重复提交幂等、同ID冲突拒绝和test/normal隔离。
- 尚未接通外部AI共享池只读授权/快照、自动逐单元运行编排、自动收集、U26逐单元对照报表、OutcomeLabel关联和样本外效果追踪。存储入口不等于外部AI已自动运行。

## 多AI统一采集与隔离运行补充（2026-12-23）

### 目标运行结构
小艺主云仓统一采集并维护shared_pool只读事实快照；所有外部AI复用同一snapshot_id/as_of，使用自己的模型能力逐个运行适用选股单元，再把AI×unit_id独立结果追加到U26现有multi_ai_selection_pool。无论接入多少AI，都不为每个AI复制一套长期维护的小艺正式系统，也不让每个AI分别直连行情/公告/舆情供应商。

### 运行和权限
- U14/主云仓采集服务统一处理数据源请求、去重、缓存、限流、并发预算和采集回执；AI缺资料时提交data_need_request，由主云仓统一排队采集。
- 外部AI读取授权的shared_pool快照和版本化单元逻辑；逐个适用unit_id独立运行，绑定commit/version/manifest/parameter hash和run_id。
- 外部AI在隔离research/test环境运行，不占生产锁、不写生产state、单元私有状态、shared_pool、runtime-data或schedule；U08持仓私有数据排除，U27通知不开放。
- 只输出unit_research_only，不向用户直接推荐、不输出买卖/仓位指令、不代发通知。
- 研究结果统一追加到U26私有multi_ai_selection_pool；保留原始意见和分歧，不投票、不融合、不覆盖业务单元结论。

### 当前实现边界
本补充只定义目标蓝图与接入协议。现有U26反馈账本是第一阶段存储原型；统一采集队列、shared_pool快照授权、逐单元隔离调用适配器、AI编排、自动归档、跨单元借用账本和跨AI学习接口仍需分别开发和验证。不得把文档写入等同生产能力上线。


## E-103运行时限制（2026-12-23）
当前UnitBase仅支持normal/test；research模式尚未实现，不能把test模式当作外部AI研究沙箱。test模式仍可能触发实时数据源调用；正式外部AI接入必须等待独立research runner、只读冻结快照、网络访问禁用、私有数据隔离及U26归档适配器完成并通过测试。
