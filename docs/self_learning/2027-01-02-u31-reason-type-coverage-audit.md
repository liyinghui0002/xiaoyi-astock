# U31 显式理由元数据覆盖审计

## 背景

U31 的理由融合和显式关系候选只消费上游公开输出中已经提供的 `reason_type` / `reason_id`。自然语言理由不能由审计工具自动推断成结构化类型。若上游没有提供类型，关系匹配保持 UNKNOWN，而不是用关键词猜测或补值。

## 本次增量

新增 `ci/u31_reason_type_coverage_audit.py`，按 U31 矩阵相同的 PICK_BOXES 读取各单元 `latest.json`，严格按调用方提供的 `data_date` 过滤，排除 U08 私有输出，并统计：
- 带 symbol 的矩阵输入行总数；
- 显式有效、缺失、非法的 reason_type 数量；
- 显式有效、缺失、非法的 reason_id 数量；
- 每个单元的覆盖率和数据日期命中情况。

审计按行计数，不把重复 symbol/box 折叠为唯一股票数。它不做语义分类、不认证来源、不评分、不排序、不写入输入文件。可选 `--output` 仅写入调用方指定的本地报告文件。

## 使用

```bash
python ci/u31_reason_type_coverage_audit.py \
  --outputs-dir data/shared_pool/outputs \
  --data-date 2026-12-31
```

## 边界

- 覆盖率只表示元数据字段显式存在且结构有效，不表示理由语义正确。
- reason_type 多样性不等于互补；stance 相反不等于真实冲突。
- 不改变任何上游单元输出、选票、评分、调度或注册。
- U08 私有输出不读取。
- 精确 HEAD CI 通过后，才可将工具状态记为代码测试通过；真实输出审计必须在明确授权的只读数据副本上单独运行并留回执。


## 资格边界（重要）

本审计统计的是所有符合日期/票箱范围的symbol行中，`reason_type`/`reason_id`字段是否存在且形状有效；它**不**调用`qualify_public_ticket_row`，也不验证单元角色资格、正式票资格、stance或语义真实性。某些单元原有公开摘要没有reason文本，本轮上游试点只增加类型元数据而不补reason，因此这些行仍保持既有`public_output_qualified=false`，不会仅因字段覆盖率提升而成为正式投票。U31正式票资格、风险单元资格和语义关系必须分别验收。
