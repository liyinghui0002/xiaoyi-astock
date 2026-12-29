# 2026-12-29｜策略单元资金态度只读标注（FUND_ATTITUDE_002，蓝图§41）

- **能力映射**：蓝图 §40 待办①落地 → §41（本段新增）。
- **基线**：xiaoyi-astock/main `0311d0b`（PR #302 合并后）。
- **触发**：Owner 优先级"各单元推荐理由之外要看市场资金认可态度"——上一段
  （FUND_ATTITUDE_001）让 U19 复核层带资金态度，本段把可见性下沉到各策略单元本体。

## 一、遇到的困难与解决思路

### 困难1：待办范围与实际单元职责不符（U05 陷阱）
蓝图待办写"U01–U05"，逐单元核查后发现 **U05 是市场生态单元**（symbol=ENV:MARKET，
无个股标的，职责是"只提供环境信息，不否决任何策略"），给它标个股资金态度没有语义。
修正为覆盖所有有个股生命周期箱的策略单元：U01/U02/U03/U04/U06/U07。
**教训：照抄待办清单前先核对每个单元的真实职责（读 default_params 与 boxes 构造）。**

### 困难2：依赖审计契约——"helper 里读 fact"会被判漂移
第一版把 `facts.read_fact("fund_flow_daily")` 放进 core helper
（annotate_boxes_with_fund_attitude），单元只调 helper。依赖审计测试立即失败：
单元声明了 optional_facts 但文件内没有 literal read → declared_not_read 漂移
（6 个单元全部中招）。修正：单元文件内显式 `facts.read_fact("fund_flow_daily", ...)`
字面调用，builder 只接收 fact 值。
**教训：审计规则的本质是"每个单元的依赖在单元文件内可静态证明"；
共享 helper 内的读取对审计不可见，凡 optional/uses 事实必须在单元文件内字面读取。**

### 困难3：脚本批量插入的缩进与字面占位错误
用脚本给 6 个单元插桩时：①直接 replace 用了 `{ind}` 字面占位符未展开；
②自动推断缩进过深。靠 `grep -n "{ind}"` 立即发现，按上一行缩进重排修复。
**教训：批量改代码后必须立刻语法检查（python 编译/测试），不能等全部改完再看。**

### 困难4：U01 主路径 U29 标注数漏记（顺手修复）
接入资金态度时发现 U01 主 return 的 coverage 没有登记 `u29_risk_flag_matched_items`
（annotate_u29_risk 调用了但结果没进 coverage），partial 分支有登记。
顺手补记，避免治理看板低估 U29 标注覆盖率。
**教训：同单元多 return 分支的 coverage 键要做对称性检查。**

## 二、可复用规则

1. **只读标注三层模式**（U29 风险 → 资金态度，可复制到未来维度）：
   core 单一构建函数（容错、缺证据静默）+ 就地 annotate（不改 score/box/risks，
   source_ids 追加来源）+ coverage 标量计数（双白名单登记）。
2. 共享 evidence 对象跨箱（raw/recommend 引用同 dict）去重计数用 `id()`，
   annotate 返回值才是"独立条目数"。
3. 批量脚本改代码：每单元改完立即编译检查；占位符用 f-string 展开而非裸 replace。
4. 新增"单元级可选事实"检查清单：optional_facts 声明 → 单元内字面 read_fact →
   test_optional_facts 登记 → 依赖审计零漂移 → coverage 白名单双登记。

## 三、验证证据

- `tests/test_fund_attitude.py` 新增 8 tests（builder 容错×4 / annotate 就地×3 /
  U07 端到端×1），全文件 22 tests。
- 依赖审计 + optional_facts 测试通过（零漂移）。
- 全量 **874 tests OK**（866+8）。
- CI/合并回执：PR 与合并 SHA 见本段 git 历史与 PR 描述（照惯例由下段 PROGRESS 回填）。

## 四、边界

- 策略单元层只标注不评分；U19 仍是资金态度加减分唯一位置（§40）。
- fund_flow_daily 覆盖不足时单元层静默不标注（不伪造 insufficient 噪声）；
  U19 层显式标 insufficient_data（两层语义不同，均有测试锚定）。
