# U31 → 全局自我学习系统只读资料接口契约

- Contract ID: `U31_SELF_LEARNING_READONLY_EXPORT_001`
- 状态：架构契约候选；当前没有跨仓实时拉取适配器，不代表已接入、已自动采集或已部署。
- 适用：U31及贯穿小艺现有、未来全部业务单元的全局自我学习系统。

## 1. 角色分工

U31是业务综合单元：独立读取合格业务单元公开成果，保留原始理由，融合异构研究视角，形成U31自己的综合解释、评分、排序和特别推荐。

全局自我学习系统是纵贯式元学习能力：跨越当前及未来所有小单元，持续了解各单元的目标、职责、接口、方法、证据、结果、失败和演进，进行跨单元复盘与系统级优化研究。它不是新的业务选股单元，不取代U23—U26等既有业务/复盘单元，也不形成统一业务评分器。

## 2. U31资料流向的唯一例外

- U31的业务特别推荐仍按既定用户报告/系统业务输出交付。
- U31的研究档案、跨单元融合过程、理由结构、证据关系、冲突/未知项、验证结果和可复用经验，**只向全局自我学习系统开放**。
- 全局自我学习系统可以按需向U31索取/只读拉取资料；U31不向任何其他业务小单元提供或分发内部研究档案、理由融合结论或内部知识；全局自我学习系统是唯一允许的研究资料接收方。
- U31不向其他业务单元写回、不改变其他单元的策略、评分、阈值、候选池、正式票、观察票、运行节奏或调度。
- 自我学习系统对U31也只有只读研究权：不得写回、指挥、门禁、阻塞、替代U31判断。学习系统提出的改进建议由相应单元在自己的权限和边界内独立评估。

这条单向资料关系不改变其他小单元之间按需、双向、非控制式协作的既定规则；U31是特殊的最终综合单元，不因此变成全系统共享中心。

## 3. 学习系统的纵贯范围

学习系统应持续覆盖：
1. 已存在的每个业务单元及其版本、职责、独有研究方法、评分/票型、接口和失效条件；
2. 新增的未来单元（U32及以后），不依赖固定单元编号清单；
3. 单元之间的真实数据/证据调用关系、依赖、接口复用、协同增益和冲突边界；
4. U31的跨单元融合结果，以及U31本身的规则、接口、验证和失败演进；
5. 全系统蓝图、工程一览表、任务/PR/CI/真实运行证据的版本关系。

学习系统用于理解与优化整体系统，但不因此获得业务单元控制权，也不建立额外的中央业务门禁。

## 4. 资料分层与隐私边界

- **源域完整记录**：U31完整业务证据、股票标的、正式推荐、评分、风险、来源链和研究过程留在小艺业务仓及其获授权的专属档案中；自我学习系统可按明确授权和最小必要范围只读索取。
- **跨AI通用经验**：可迁移的接口设计、版本治理、证据血缘、测试方法、失败恢复、协作方法和系统优化经验，可作为候选写入中央全局学习索引/学习箱，必须保留来源仓、source ref、commit/blob SHA、证据和适用边界，并经独立复核后才可采纳。
- 不得把A股专属选股策略、股票名单、候选/推荐结果、资金/交易知识或持仓内容复制为全局通用规则；中央索引只保存必要的来源引用和脱敏元数据。
- U08账户、持仓、成本、数量、交易计划及其他私有字段绝不进入该接口。
- 任何Secret、Token、凭据、个人敏感信息均不得进入学习记录。

## 5. 最小只读学习记录

建议记录字段：

```json
{
  "contract": "U31_SELF_LEARNING_READONLY_EXPORT_001",
  "learning_event_id": "stable-unique-id",
  "source_system": "xiaoyi-astock",
  "source_unit_id": "U31",
  "source_ref": "repository/path-or-PR",
  "source_commit_sha": "exact-commit",
  "source_blob_sha": "exact-blob",
  "captured_at": "offset-aware timestamp",
  "as_of": "source evidence time",
  "topic": "architecture|interface|evidence|validation|failure|improvement",
  "data_classification": "ashare_domain|generalizable_method|public_metadata",
  "claim_state": "fact|inference|candidate|unknown",
  "evidence_refs": [],
  "lesson_candidate": "concise, traceable learning",
  "counterexamples": [],
  "validation_status": "not_run|candidate|tested|independently_verified",
  "next_action": "explicit follow-up"
}
```

记录必须可追溯到原始来源；来源身份声明不等同于密码学身份认证；未知字段保持UNKNOWN，不补造。

## 6. 运行与故障原则

- 读取方式：只读、按需拉取、可追溯；后续可评估异步增量同步，但须另行设计和验收。
- 失败语义：学习系统不可用、接口超时或资料暂缺，不阻断U31或任何业务单元。
- 写入语义：U31源档案保持追加式/版本化；学习系统只能在自己的学习库内记录索引和候选，不得修改U31源文件。
- 采纳语义：所有经验先标candidate；独立复核适用范围、反例和证据后才可accepted；禁止自动晋级。
- 当前不声明已存在平台自动hook、后台拉取器或跨仓运行时连接。

## 7. 权威入口与状态

- 小艺业务目标：`docs/blueprint.md §48.7–§48.8`。
- U31字段/行为契约：`docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md`。
- U31实施蓝图：`docs/unit_blueprints/U31-cross-unit-resonance.md`。
- 全局自我学习稳定索引：`liyinghui0002/ai-cloud-workstation:GPT_SELF_LEARNING_INDEX.md`。
- 中央学习系统既有学习箱：`data/solution_boxes/ai_learning_core.jsonl`、`data/learning_cases.jsonl`。
- 当前状态：逻辑接口已定义于本候选文档；跨仓读取适配器、自动采集、持久回执及运行时授权尚未实现/验收。
