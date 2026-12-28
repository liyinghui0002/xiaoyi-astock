# u14 日期抽样交叉核验（cross_source_sampled）+ u13 覆盖自愈归因修正

**日期**：2026-12-28（16:35–16:55 第六段）
**基线**：main `474d2b72`（PR #253 合并后）
**规则关联**：P4 阶段1 第4条（u14 日期可核验）、第5条（u13 资金流覆盖缺口）

## 一、背景

- PROGRESS 缺口核查报告：u14 market_all 长期 partial，根因是 sina_rank 榜单接口的 `ticktime` 仅有时间（`15:35:45`）无日期，严格守卫下 `date_basis=collection_date_unverified` 且整体降级。
- u13 当日盘中 partial 归因：`symbols_with_history=20/25`，5 只东财失败走新浪 fallback。

## 二、接口实测与方案选择

- **只读探测 sina_rank 接口**：确认响应无任何日期字段、无带日期的接口变体——"为 sina_rank 补日期"不可行，"换源"成本高（5584 只全量快照只有 rank 接口覆盖）。
- **选定方案：同供应商行情通道抽样交叉核验**。hq.sinajs.cn（`sources.sina_quotes`）与 sina_rank 同供应商，每行自带完整日期时间（`date`+`time`），天然无跨供应商语义差。等距抽样 ≤20 只（确定性规则、覆盖全集合分布），1 次批量请求成本可忽略。

## 三、实现要点（units/u14_market_feed.py）

- 新增 `_cross_verify_date(rows, collection_date)`：仅在无供应商完整时间戳且 rows 非空时触发；全部样本日期 == 采集日且样本无缺失 → `date_basis=cross_source_sampled`；任何不一致/缺失/不可达 → 保持 `collection_date_unverified`。
- **不伪造时间戳**：`source_timestamp` 保持 `"missing"`，新 basis 与原生 `source_timestamp` 语义严格区分（抽样证据 ≠ 接口自带时间）。quality 新增 `date_verification` 字段（method/sample_size/expected_date/status/reason）供审计。
- u14 自身 `market_quality.status` 与 `market_partial` 判定均接受新 basis；+9 测试（单元函数 7 + 端到端 2），全量 667 OK。
- 非交易日/日历未知日：hq 返回上一交易日日期 → 日期不匹配 → 自动保持 unverified（保守正确，无需特判）。

## 四、下游接受点（当轮未动，列为 Owner 决策项）

- `units/u13_fund_flow.py` L221–229 `market_fact_current`：要求供应商完整 source_timestamp（注释红线"采集日 fallback 不是当日快照证明"）。是否接受 cross_source_sampled 属 live 基线语义。
- `ci/run_group.py` L488–496 当日快照新鲜判定：同样写死 `source_timestamp`。
- 若 Owner 接受，建议后续 PR：两处判定增加 `date_basis == "cross_source_sampled"` 分支，并要求 `date_verification.status == "verified"` 双条件（防字段漂移）。

## 五、u13 归因修正与教训

- 16:27 catchup 回执：`symbols_with_history=25/25`、`uncovered=0`——覆盖收盘后自愈，机制按设计工作，**u13 无需代码修改**。
- **口径教训（同"没读到≠没发生"）**：`fallback_symbols_this_run`（本轮 cursor 批次的 fallback）与 `provider_by_symbol`（每符号最后一次成功刷新的累积标记，存量 16 只）是两个不同口径，不可混读为"仅 5 只有 fallback"。
- 沙箱无法直连 push2his.eastmoney.com（HTTP 000），东财批次性失败（限流/超时假说）只能在生产盘中观察；明日盘中关注 `fallback_symbols_this_run` 是否再现整批失败模式。

## 六、踩坑与可复用结论

- **PROGRESS.md 大段 edit 的锚点选择**：以段标题为 oldText 锚点替换时极易误删标题（本轮实操翻车一次），应锚定"标题行+首条 bullet 前缀"并在 newText 中原样保留标题，或改用行号脚本插入。
- 现有测试 mock `sina_quotes` 返回空 dict → 交叉核验自动 unverified → 既有断言天然兼容，无需改动存量测试。
