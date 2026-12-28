# u14 cross_source_sampled 下游接受（Owner 授权）+ 回执白名单传递链

**日期**：2026-12-28（17:00–17:15 第七段）
**基线**：main `95a20b1a`（PR #254 合并后）
**规则关联**：P4 阶段1 第4条后续（u14 日期可核验的下游传导）

## 一、Owner 授权范围

- 用户明确授权 Owner 权限推进待决策项。本轮推进：①通知渠道顺序（核查后确认**已落地**——`816c69e4`（12-28 14:11）已实现 `CHANNELS = ("pushplus", "qq_email", "wechat_official")` PushPlus 优先；凌晨三封通知（03:00/04:29/05:52 UTC outbox）均为旧顺序发送，`attempts[0] = qq_email | primary_channel` 是当时代码的事实，非新代码缺陷。首次新顺序真实通知待下一交易日自然验证。send_pushplus 兼容读 `PUSHPLUS_TOKEN`/`PUSHPLUSTOKEN`/`PUSHPLUS_ACCESS_KEY`，与已配置 secret `PUSHPLUSTOKEN` 匹配 ✓）；②u14 下游接受点（本轮实施）。

## 二、cross_source_sampled 下游接受实施

- **u13 `market_fact_current`**（units/u13_fund_flow.py L221+）：新增 `sampled_date_verified` 分支——`date_basis == "cross_source_sampled"` 且 `date_verification.status == "verified"` 时接受为当日 live 基线（双条件防字段漂移）；原 source_timestamp 路径语义不变（date_basis 缺失仍宽容，与原判定一致）。
- **run_group `_market_feed_observation_complete`**（ci/run_group.py L477+）：cross_source_sampled 分支要求 `data_date==today` + `market.status==ok` + `date_verification_status=="verified"` + `symbols>0`；无时间戳可用时当日性由抽样证据承载。放在 source_timestamp 解析之前（missing 时间戳不再早退 False）。
- **回执传递链**：u14 market_quality 新增扁平标量 `date_verification_status`（verified/unverified/none）；governance_summary.py 与 snapshot.py 的 market_all 白名单各加该键（白名单只传标量，嵌套 dict 会被过滤，扁平化是必经之路）。

## 三、测试与验证

- +4 测试：watchdog 回执 2 个（verified 接受 / 缺字段·unverified·跨日·market partial 四情形拒绝）+ u13 两个（verified → market_fact_current=True 且 amount 有值；缺 date_verification → False）。
- 全量 **671 tests OK**（667+4）；preflight pass。
- **真实通道端到端**（test 库，max_pages=2）：真实 sina_rank 2 页 + 真实 hq 抽样 20 只 → `sample_dates=['2026-12-28']` 全当日、`date_basis=cross_source_sampled`、`date_verification_status=verified`、`source_timestamp=missing`（不伪造）✓。

## 四、效果与观察项

- 下一交易日盘中 u14 market_all 有望从 partial（date_basis）转 ok → run_group 当日观察快照判定通过 → u13 market_fact_current 可用 → 三处 partial 连锁消除。需盘中自然验证（收盘后 hq 定格当日日期，sina_rank 若仍当日也应转好）。
- 观察项：①次日盘中 u14 回执的 date_basis/date_verification_status；②PushPlus-first 新顺序的首条真实通知 attempt channel；③东财批次性失败是否再现。

## 五、踩坑与可复用结论

- **回执链白名单只传标量**：新增任何判定依赖字段，必须检查 governance_summary/snapshot 两处白名单并做扁平化设计（如 `date_verification_status`），否则字段在回执层静默丢失、判定永远 False——"没读到≠没发生"的又一变体。
- 判定分支重构时注意保持原语义宽容度（`!= "collection_date_unverified"` 对缺失字段宽容 vs `not in (...)` 拒绝缺失——不慎会引入行为收紧，本轮实操中先写严了再回退）。
