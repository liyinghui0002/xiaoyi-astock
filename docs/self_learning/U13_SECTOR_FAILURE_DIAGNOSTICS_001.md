# U13 行业资金失败分类与多源校验缺失原因（2026-12-31）

## 现象与证据

runtime-data 的 2026-12-30 close 回执（Run 52771959657）和 afterhours 回执（Run 52775715847）均报告 `sector_fetch_status=board_list_failed`、`sector_boards_covered=0`、`sector_linkage_annotated=0`。原 U13 catch 仅保留通用状态，丢弃异常分类，无法区分传输、分页、字段或响应失败。两次回执的 `fund_flow_cross_source_sign_checked=0`，但没有记录未校验原因。

## 规则

1. 只把 `classify_sector_flow_failure` 的有限类别写入回执；不写原始异常、URL或凭据。
2. 未尝试、成功、失败必须区分：`not_attempted`、`none`、有限失败类别。
3. 多源校验分别统计无匹配榜单、榜单净额缺失、日级净额缺失；这些都是 UNKNOWN，不是 agree/disagree。
4. 保留现有符号比较逻辑，不做跨源金额运算、不改来源、不补零、不改变窗口。
5. 只有自然运行回执显示板块覆盖和有效交叉符号样本非零，才可评估生产恢复；代码和测试通过不代表数据源恢复。

## 接线

- `units/u13_fund_flow.py` 生成受控诊断标量。
- `ci/snapshot.py` 与 `ci/governance_summary.py` 双白名单登记。
- `tests/test_u13_fund_fact_quality.py` 覆盖行为与双白名单。
- 本文件由 `docs/DOCUMENT_AUTHORITY_INDEX.md`、`PROGRESS.md` 与U13质量契约索引。

## 验证边界

测试只证明诊断字段正确接线，不会触发联网、生产写入或调度。真实失败类别与跨源覆盖仍需下一轮自然U13回执确认。


## CI回归经验补充

本轮新增6个受控coverage标量后，coverage-drift审计测试的硬编码计数未同步（snapshot 136→142、governance 137→143），导致3个只读审计断言失败。修复测试夹具计数，不改审计算法。以后新增coverage字段时，必须同步检查双白名单、U13静态契约守卫与coverage-drift精确计数测试；测试失败不应通过删除字段或弱化审计解决。


同一固定计数还重复出现在 `tests/test_coverage_drift_evidence_tier_contract.py`；必须同步行为测试与契约守卫两处。历史文档中的旧计数应标明历史时间点，不得悄悄改写成当前状态。


行为测试中旧的合并状态 `unavailable` 断言也需要随新分类拆分为 `daily_amount_unknown`；这只是对缺失原因的更精确断言，不改变比较结果。新分类上线前必须同步更新原有正反测试。
