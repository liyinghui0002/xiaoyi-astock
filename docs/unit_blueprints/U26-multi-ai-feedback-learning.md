# U26细化蓝图：多AI独立研究结果账本与A股策略学习

> 2026-12-29主线适配版。替代旧PR #57中要求公开保存raw_opinion和把authenticated_ai_id当作写入契约的过时描述。

## 用户确定的运行方式
外部AI是独立选股研究参与者，不是向用户直接下单/买卖推荐的决策中心，也不只是点评小艺已筛出的名单。
1. 在明确授权范围内读取shared_pool公共事实，不读取其他单元私有SQLite、持仓、内部观察/推荐状态或私有日志。
2. 每个AI按适用unit_id分别研究，独立生成候选和观察结果；不复制小艺已推荐名单，不继承其他AI分数/理由/排序。
3. 每个AI×unit_id单独留存模型/版本、运行ID、策略版本、as_of、快照/事实ID、候选和结构化理由代码。
4. 各AI之间允许共识、分歧和少数观点并存；不投票、不覆盖、不融合成单一总榜。
5. U26逐单元比较小艺与各AI的交集、AI独有、小艺独有和对齐质量；后续表现必须以独立OutcomeLabel和真实可得证据评价。

## 三层数据边界
- shared_pool：公共事实输入；AI只读。
- multi_ai_selection_pool：U26逐单元结构化研究回执；不是公共事实池，也不是用户推荐池。
- 各AI原始完整观点：保留在各AI自己的隔离存储；不得写入公开runtime-data。
- U26私有案例账本：继续由当前main成熟案例机制管理，不被外部AI回执覆盖。
- U08 Position-T持仓和所有账户/成本/数量信息禁止进入本账本及公开共享池。

## 当前结构化回执契约
必需字段：feedback_id、ai_id、provider、model、model_version、unit_id、unit_run_id、strategy_version、as_of、submitted_at、output_scope、selection_output。
可选字段：snapshot_id、fact_ids、confidence_band、reason_codes。
selection_output仅允许候选代码、内部stance、rank及枚举reason_codes；不接受raw_opinion、自由文本、任意嵌套字段、凭据、持仓/成本、U08私有数据或用户买卖指令。
output_scope固定为unit_research_only。ai_id仅作自报来源标签，记录identity_status=self_asserted_unverified；这不是账号/模型/宿主认证。没有真实认证服务和授权适配器，不得开放远程写入。

## U26逐单元比较
- 同一unit_id下比较AI结果与小艺公开输出历史。
- 优先snapshot_id精确匹配，其次双方非空fact_ids完全一致。
- 仅同日但没有快照/事实集身份时标记date_only_unverified，不计胜负或模型能力分。
- 保存intersection、ai_only、xiaoyi_only、两边运行ID、策略版本和事实对齐状态；原始结果不可覆盖。
- JSONL只追加；SHA-256完整性校验；相同ID同内容幂等；同ID不同内容拒绝。
- test与normal账本分离。公开runtime-data只允许严格schema的生产结构化文件，不允许测试文件和自由文本。

## 学习闭环与验收边界
U26先沉淀独立结果和可比性，再关联成熟OutcomeLabel，最后按样本外表现、发现提前量、误报漏报、风险回撤和证据质量评估。当前实现已接入结构化回执和逐单元同快照/事实集比较；外部AI自动运行、shared_pool ACL、真实身份认证、独立runner、原始观点私有持久化、自动OutcomeLabel能力画像仍未接通。
