> 历史回归记录：字面bool校验、隐私UNKNOWN拒绝、重复单元行披露已纳入当前U31候选代码与测试。本文保留故障发现和修复来源，不作为当前HEAD或CI状态声明；以PR #566精确HEAD验收为准。

# U31严格输入与隐私fail-closed回归记录（2027-01-01）

## 发现
复核PR #545唯一只读推荐入口时，发现其`core/u31_unit_convergence_policy.py`较PR #535已验证版本回退：
- 风险/反证/强化标志不再执行字面bool校验，字符串`"false"`或整数`1`可能被truthiness误判；
- `private_data_present`仅拒绝字面True，缺失/None可能通过，弱于隐私fail-closed；
- 同一单元重复正式行的冲突/重复披露字段消失。

## 修复
PR #546以PR #545精确HEAD为父提交，复用PR #535已存在的纯函数和测试文件，不重新设计策略：
- 仅接受字面bool；非法风险输入使风险核验保持pending；非法增强输入不能升级层级。
- `private_data_present`必须字面False；UNKNOWN/缺失/True均拒绝。
- 同一单元仍只计一次，同时记录重复行及理由类型/raw-source lineage冲突。

## 验证边界
- PR #546代码HEAD：`d2e271515e966980afd7239a238e1540b1359e2b`。
- 需等待PR #546精确HEAD CI；未获得该回执前不得称测试通过。
- 未修改U31入口、矩阵、manifest、上游单元、workflow调度、runtime-data或生产配置。
