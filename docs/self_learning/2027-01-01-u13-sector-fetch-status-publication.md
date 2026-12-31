# U13行业资金联动状态公开可观测性（2027-01-01）

## 已有能力与实际缺口
- `units/u13_fund_flow.py`已在内部`result["coverage"]`计算`sector_fetch_status`、`sector_linkage_fact_available`、覆盖数和失败/查询计数。
- 但`publish`只输出`active`，runtime-data的U13 latest因此没有行业事实抓取状态；消费者无法区分“没有缓存事实”与“本次未尝试/失败”。
- 本次仅把已有、已进入core/pool白名单的受控标量子集追加到公开`publish.coverage`；不增加provider调用、不改变行业抓取预算、不改变个股资金计算或评分。
- `sector_snapshot_failure_category`尚未进入core/pool公共嵌套白名单，本次不强行发布；保留UNKNOWN/内部状态边界，避免扩大通用schema。

## 验收边界
- 新增测试在test模式下核对U13 publish与safe_public_payload保留状态字段。
- CI通过只证明字段可公开传递；仍需下一次自然U13运行回读，才知道行业抓取实际状态。
- 不对turnover_amount字段映射作任何结论；未发起provider请求、source probe或runtime-data写入。
