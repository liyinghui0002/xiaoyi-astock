# 2026-12-29 PR #39/#57 U26能力选择性融合记录

## 源头与基线
- 仓库：`liyinghui0002/xiaoyi-astock`
- main基线：`515dff2f153179302e43a0d0fc789938a40a4e56`
- PR #39：`gpt/company-multiunit-blueprint-20261223`，审计head `bc306ca446707fa356c6c34b7980ee334f3682da`
- PR #57：`gpt/u26-ai-unit-comparison-20261223`，审计head `2f08d9b2c8b5e7e6bdadbb75d8d85affdb0066cb`，是#39的stacked child。
- PR #39包含AI研究回执账本、完整性校验和测试；PR #57增加AI×unit对照、snapshot/fact-set严格对齐、幂等比较账本、snapshot白名单与CI。
- PR #38也修改core/ai_feedback.py、U26和PIT路径，属于邻接依赖；本次不移植PR #38的PIT引擎和回放实现。

## 主线冲突与移植决定
- 当前main的U26 v2.1.0约47.9k字符，具有3/5/10/20/60交易日案例成熟度、点时日K事实、数据质量和学习候选；PR #39/#57旧U26约8.1k字符。整文件覆盖会丢失当前main能力。
- main原先没有core/ai_feedback.py和对应比较器，故账本/比较功能属于主线缺失的独有能力。
- 旧PR契约要求raw_opinion并允许自由文本；PR #57的authenticated_ai_id只是调用参数，不是真实认证。不能原样移植。
- 本次改为严格结构字段：候选代码、内部stance、枚举reason_codes、模型/策略元数据、as_of、snapshot_id/fact_ids；身份明确标记self_asserted_unverified。自由文本原始观点仍留在各AI自己的隔离区。
- 当前U26案例成熟度和点时评估主体保留，只增加独立回执读取、同快照/同fact-set对照及coverage。弱对齐不计胜负。

## 验收条件与未实现边界
- CI覆盖schema拒绝、U08/凭据/自由文本拒绝、哈希篡改、幂等/冲突、快照优先、弱对齐不计胜负、U26无新案例仍处理AI对照、test/normal隔离及公开snapshot白名单。
- 旧PR历史Run只作历史证据，不能替代新分支精确HEAD CI。
- CI通过仅代表沙箱代码验收，不代表外部AI接入、真实身份认证、shared_pool授权、自动调度、生产运行或市场表现验证。
- 新实现合入后应关闭旧PR #39/#57并明确标记superseded；分支ref删除须遵守仓库STALE_BRANCH_QUARANTINE_001，不能把关闭PR等同删除分支。


## PR #39文档成果融合补充
- 已选择性迁移公司全景/多跳关系图谱/资金价格筹码同截面/消息叙事/多单元独立调查/生命周期反向漏斗/点时盲测自我升级等内容，整合为main蓝图§43，避免复制PR #39旧的整章状态快照。
- 已新增细化蓝图：U10/U11/U12公司情报；U13/U08/U09资金价格筹码与做T；多单元同标的生命周期；U26多AI独立研究结果。
- 旧PR #39的U26反馈账本完整性错误E-102作为历史来源保留在本档案，不复用其编号；本分支增加读取时schema重验，避免仅重算hash就能把raw_opinion等未知字段注入。
- PR #39的历史PIT协调文档与PR #38 PIT引擎高度重叠，本轮不复制旧状态快照；PR #38保持独立待适配主线，不因U26融合而关闭。

## 旧PR与分支ref处理回执（2026-12-29）
- PR #306 merge: `40f84ac39cdc9a8f73d173bf470a19fbdedcc204`.
- PR #57 closed first; PR #39 closed second. Both explicitly superseded by #306.
- Current open PR inventory: 13; no head/base dependency on either old branch. PR #38 remains a separate PIT stream.
- Old refs still exist at exact SHA and are now allowlisted for quarantine; actual ref removal has not yet occurred. The policy archives the exact SHA first, deletes the original ref only after all checks, then retains the archive for 50 days.

## 最终回执：原分支隔离与归档（2026-12-29）
- Apply workflow Run：`52500804546`，Job `162421934657`，conclusion=success。
- PR #39原ref删除后回读404；归档ref `archive/quarantine/pr-39-gpt-company-multiunit-blueprint-20261223-bc306ca4` 回读SHA `bc306ca446707fa356c6c34b7980ee334f3682da`。
- PR #57原ref删除后回读404；归档ref `archive/quarantine/pr-57-gpt-u26-ai-unit-comparison-20261223-2f08d9b2` 回读SHA `2f08d9b2c8b5e7e6bdadbb75d8d85affdb0066cb`。
- 两条manifest记录均已写为quarantined，时间 `2026-12-29T10:26:42Z`，50天保留期至 `2027-02-17T10:26:42Z`。未处理其他条目。

## 一次性apply入口撤除（2026-12-29）
- PR #39/#57的apply workflow Run `52500804546`成功后，专用workflow已通过PR #310从main删除。
- 当前仓库保留的quarantine-retention workflow仍是只读审计，不会自动删除其他分支。
- 未来任何分支删除必须重新获得Owner授权，按精确manifest和只读审计逐项执行。

## 本轮故障恢复与预防（2026-12-29）

### 1. 精确HEAD测试断言不匹配
- 首轮PR #306全量测试916项中915项通过，1项失败是新增测试把严格拒绝未知字段的错误文本断言为`feedback schema mismatch`；实际代码先识别并拒绝`raw_opinion`未知字段，属于更早且正确的拒绝路径。
- 修正测试断言为`unsupported fields`后，对更新后的精确HEAD重跑，916/916通过；未更改业务逻辑以迁就错误断言。

### 2. 一次性分支隔离工作流触发器恢复
- 初版push/条件触发在临时分支产生无有效Job的失败Run；没有执行apply，也没有删除任何源ref。
- 改为监听`Pull request branch freshness`的workflow_run，并在脚本入口检查：事件必须是main分支push、freshness成功、提交标题精确匹配PR #308授权提交。普通分支推送和其他workflow_run事件均安全no-op。
- 只构造包含source_pr 39/57的临时manifest，不读取执行其他eligible条目；先只读audit确认两分支未保护、PR已关闭、无开放PR依赖、SHA一致，再执行archive→回读→删除原ref。
- 最终Apply Run `52500804546` / Job `162421934657`成功；两个原ref回读404，两个archive ref回读到精确原SHA。没有把早期失败Run当作成功证据。
- 完成后通过PR #310移除一次性`contents:write` workflow；常驻quarantine workflow仍只读。未来分支删除必须重新授权并重新审查写入口。

### 3. 防止复发
- 任何一次性删除入口都必须有精确事件门控、精确manifest子集、精确SHA、PR依赖检查、保护状态检查、归档回读、删除回读和执行后移除写权限入口。
- 测试必须断言稳定语义/错误类别，不依赖易变化的内部校验顺序；出现失败先读日志定位，再修正测试或代码，禁止把旧HEAD绿灯当作新HEAD验收。
