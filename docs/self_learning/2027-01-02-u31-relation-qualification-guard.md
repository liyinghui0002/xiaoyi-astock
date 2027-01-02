# U31关系候选的公开票资格隔离（2027-01-02）

## 发现

U31矩阵将所有公开PICK_BOXES行保留在`unit_evidence`，并为每行附加`public_output_qualified`。上游理由元数据试点可能只添加reason_type/reason_id，不补正式reason文本，也不改变票箱/角色资格。

旧的`build_u31_declared_reason_relations`只检查显式reason_type、unit_id和stance，未检查`public_output_qualified`。因此一个仅带类型、但未通过公开票行schema资格的active/confirmed/candidate摘要，也可能与另一个单元的理由组成“declared relation candidate”。虽然它不影响评分/排序，但会让解释层把未合格摘要显示为支持/反对关系候选。

## 修正

- 关系候选只消费`public_output_qualified is True`的行。
- 字段缺失或false均fail-closed，不参加关系匹配。
- 输出`unqualified_reason_rows_excluded`计数与固定策略标识`public_output_qualified_true_only`。
- 不改变原始reason_fusion的描述性reason_type多样性统计；不改变上游单元输出、票箱、stance、角色资格、评分或排序。
- 关系依然只是登记表声明的候选，不认证语义互补/冲突、unit身份、来源独立、reviewer身份或证据正文。

## 验证

在现有关系纯函数测试中新增两项：明确false与字段缺失均不得形成关系候选；原有合法qualified输入仍保留原行为。精确HEAD CI通过后才可称代码候选验证通过。
