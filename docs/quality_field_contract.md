# 质量字段契约（quality field contract）

> **规则**：facts / 回执摘要（market_all 子键白名单，`ci/receipt_fields.py`）新增任何键，必须先在本表登记。
> `tests/test_quality_field_contract.py` 静态检查：白名单集合 ⊆ 本表登记集合。
> 背景（2026-12-28 踩坑）：回执白名单只传标量，嵌套 dict（如 date_verification）会被静默过滤——新增判定依赖字段必须走"扁平标量 + 白名单登记 + 本表登记"三步。

## 登记表

| 字段 | 类型 | 含义 | 引入 | 消费方 |
|---|---|---|---|---|
| status | str | 来源质量状态（ok/partial/failed/...） | 既有 | u13、run_group、治理摘要 |
| symbols | int | 证券数（对账用） | 既有 | run_group、治理摘要 |
| data_date | str | 数据日期（YYYY-MM-DD） | 既有 | u13、run_group、治理摘要 |
| date_basis | str | 数据日期依据：source_timestamp / cross_source_sampled / collection_date_unverified | 既有 | u13、run_group、治理摘要 |
| source_timestamp | str | 供应商完整时间戳（不伪造；无则 missing） | 既有 | u13、run_group、治理摘要 |
| source | str | 数据来源标识 | 既有 | 治理摘要 |
| date_verification | dict | 抽样交叉核验详情（method/sample_size/expected_date/status/reason）；仅 facts 完整 quality 携带，回执链不传 | 2026-12-28 | u13（facts 侧读取） |
| date_verification_status | str | 核验状态标量（verified/unverified/none）；回执链传递用扁平版 | 2026-12-28 | u13（兼容回退）、run_group |
| quality_status | str | runtime-data 中转质量状态（snapshot 额外保留） | 既有 | snapshot 中转 |

## 白名单单一源

- `ci/receipt_fields.py::MARKET_ALL_SUMMARY_FIELDS`（治理摘要）与 `MARKET_ALL_SNAPSHOT_FIELDS`（snapshot 中转 = summary + quality_status）为唯一源，两处 import 复用（S-08③）。
