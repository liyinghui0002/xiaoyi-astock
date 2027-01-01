# U31动态市场维度演进学习记录（2027-01-01）

## 最新规则

U31不再把四周期当作永恒固定的全部市场维度。市场研究对象和现象可以随市场结构演化而新增、拆分、合并、降级或停用；不能为了整齐而固定为四项，也不能将WHAT/WHEN/WHERE/WHY四种不同元信息类别误当成四个同类计分维度。

- WHAT：真正可注册的市场研究维度，例如资金承接、题材扩散、龙头地位变化、市场生态、产业订单/价格、事件冲击、技术响应等；每项须有定义、边界、适用市场状态、证据要求、失效条件和版本。
- WHEN：观察时间尺度/有效窗口，如分钟、小时、交易日、周、月、季度或事件窗口。
- WHERE：证据来源、供应商、原始来源血缘、采集/发布时间及可用时间。
- WHY：研究视角、解释假设或策略角度；不是自动事实，也不自动成为独立计分维度。

## 维度生命周期

`research_candidate → experimental → validated → deprecated`。新增维度先研究和实验，不直接进入正式评分。正式评分资格要求：历史回放、样本外验证、市场状态分层验证、基线模型对照、漂移分析、失败分析均通过；样本量、证据引用、增量价值回执完整。无效维度可降级或停用，历史版本保留。

维度之间的交互关系须明确区分关联、因果假设、已支持因果；不得把相关性自动说成因果。时间对齐、逐维度证据、事实血缘和增量价值必须记录。

## 与U31推荐规则的关系

- 动态维度是U31自身综合解释/评分能力，不是上游业务单元的统一评分框架。
- 基础特别推荐入口仍是两个不同、合格、独立业务职责单元正式触发同一标的；不要求四周期、固定维度数量或全部维度满足。
- 多维度得分不能代替独立单元正式触发；单元触发也不意味着所有事实来源独立。
- 旧四周期只保留为兼容/历史解释映射，不再固化4×25分、固定四项或基础门槛。
- 当前validator只校验结构；没有连接事实认证、评分、历史回放或推荐CLI，不得宣称动态评分已上线。

## 来源与回归

- 实现候选：`core/u31_dynamic_dimension_contract.py`。
- 测试候选：`tests/test_u31_dynamic_dimension_contract.py`。
- 示例注册表：`docs/examples/u31_dynamic_dimension_registry.seed.json`。
- 需要验证：未知维度、无效版本、空证据、缺失lineage、未完成验证回执、因果边界、时间错位、停用维度和交互增量价值。


## U31动态维度评分资格fail-closed修正（2027-01-01 11:00 UTC）

- **发现的问题**：结构validator曾在验证回执字段齐全、assessment引用了非空lineage ID时返回 `formal_scoring_eligible=True`，但模块本身不认证验证回执、事实真实性或raw-source lineage。这把“字段完整”误提升成“正式评分已获准”。
- **修复**：`validate_dimension_definition`、`validate_dimension_interaction`、`validate_dimension_assessment`现将结构状态与正式评分资格分开。可返回 `structurally_validated` / `assessment_structurally_complete`，但 `formal_scoring_eligible`保持False；显式披露 `validation_receipt_authenticated=False`、`fact_authenticity_verified=False`、`source_lineage_authenticated=False`及`scoring_blockers`。注册表新增结构完整计数，不再把结构验证计入正式可评分数量。
- **防绕过**：调用方即使自填 `fact_authenticity_verified=True`、`source_lineage_authenticated=True`、`validation_receipt_authenticated=True`也不能解锁评分；无可信验证器时，结构完整只表示字段完整，不表示事实真实或可评分。交互证据状态同步改为referenced_not_authenticated。
- **新增回归**：`test_self_asserted_auth_flags_cannot_enable_formal_scoring`通过；当前动态维度测试26项。
- **精确HEAD**：`6055f697299278319a83adab079b73e0d213394c`；四条workflow全部SUCCESS：Core Run `53128933773` / Job `164520812667`；U27 Run `53128933782` / Job `164520812791`；U28 Run `53128933811` / Job `164520812938`；freshness Run `53128933810` / Job `164520812739`。PR merge ref `d3db07c128e0c16ce15c3f86b44cdcd959666d19`包含该HEAD。全仓 `Ran 3222 tests` / OK；动态维度26项、统一规则文档守卫7项通过；manifest 29 units / 0 errors / 2 warnings。
- **未完成**：可信验证回执签名/身份认证、事实认证、raw-source lineage构建、动态评分引擎、维度权重/交互增量验证、历史回放/样本外仍未实现。当前是评分准入防误报修复，不是评分功能上线。
