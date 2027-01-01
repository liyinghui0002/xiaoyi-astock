# 建议箱（持续收集，按需采纳）

> 记录建设过程中的想法与建议。采纳前先评估是否违反总蓝图约束（独立、只共享公共事实、不共享业务控制权）。
> 采纳后请把条目移到"已采纳"并在 PROGRESS.md 记录。

## 待评估

- **S-08 单元间协作加固（2026-12-28，小艺）**：本轮 cross_source_sampled 改动暴露四处协作摩擦，建议后续迭代：① **单元-事实依赖矩阵**（只读审计）——每个单元声明消费的 fact kinds 与 quality 门槛，生成依赖图；上游 quality 字段变更时可自动定位受影响消费方（本轮靠人工 grep 找 u13/run_group）；② **共享市场证据判定函数**——u13 `market_fact_current` 与 run_group `_market_feed_observation_complete` 语义重复且各自实现（本轮需分别改），建议抽 `core/market_evidence.py` 单一实现防语义分歧；③ **回执白名单单一源**——governance_summary.py 与 snapshot.py 各自维护 market_all 子键白名单（本轮需改两处），建议抽共享常量；④ **quality 字段契约登记**——新增 quality 键（如 date_verification_status）需登记契约表，防白名单静默过滤（本轮踩坑：嵌套 dict 被白名单丢弃）。

- **S-02 龙虎榜/主力资金源**：官方公开渠道缺失时，可考虑东方财富移动端域名再探测（v1 桌面域名不可达，不代表所有端点不可达）；或引入"逐笔/分时推算"代理并明确标注非官方口径。
- **S-04 facts 生命周期**：全市场快照每天多份、单份约 3MB，建议 facts 目录按日归档+定期压缩（>30天 zstd），防止磁盘膨胀。
- **S-07 通知分级**：U27 建议区分"选股日报（PushPlus 优先、邮箱备用）"与"做T提醒（即时消息）"两个独立通知通道，失败互不阻塞。

## 已采纳

- **S-01 行情源冗余**（2026-12-22，小艺）：core/sources.tencent_quotes（qt.gtimg.cn 批量快照，自带涨跌幅）+ u14 降级链——sina_rank 不可达时按最近一次全市场名单用腾讯快照重建全量（本地模拟新浪故障验证 5582/5582 只重建，quality 标注 source 切换与名单基准日局限）。
- **S-03 交易日历**（2026-12-22，小艺）：新增 core/calendar.py——交易所官方休市日历（2026 年沪深北公告，证监办发〔2025〕130号）+ 周末规则 + 未登记年份动态探测降级；ci/run_group 改用日历判定；含 6 项单测。
- **S-05 Candidate-T 候选来源订阅制**（v2 建设期已落地）：u09 from_units 参数化订阅。
- **S-06 复盘回放工具**（2026-12-22，小艺）：cli.py 新增 replay <run_id> [--unit] [--full]——只读生产库还原当时结论、证据快照与引用 facts（含保留窗口外 unavailable 标注）。


## SUG-2027-01-02-TEST-CONTRACT-SEMANTIC-ASSERTIONS

- 不把易变的自然语言句子作为唯一合同断言；对来源可信、时间可信、存储范围等边界，优先断言机器可读字段（如 `verification_scope`、`storage_immutability_state`、`source_origin_authentication`）。
- 修改术语时同步更新代码docstring、矩阵聚合输出、合同文档、测试断言和进度回执；保留旧失败日志并记录修复HEAD。
- U31 fact_ref当前只验证本地已存储快照内容哈希；不验证存储层不可变性、供应商身份、采集器身份或raw-source真实性。


## SUG-2027-01-02-ERROR-AND-RULE-LEDGER-CLOSURE

- 新增/修改 `ERRORS.md` 中的E-ID时，必须在同一变更中更新 `docs/self_learning/error-fingerprint-map.json` 的 `errors_blob_sha`、entries和inventory，并运行 `tests/test_error_fingerprint_map.py`。
- 新增规则ID时，必须同时接入 `AGENTS.md`、`docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md` 与 `ci/xiaoyi_full_mode_preflight.py::REQUIRED_MARKERS`；preflight失败前不得标记“规则已接入调用入口”。
- 变更后读取CI原始日志，逐项核对missing_rule_markers、blob SHA和inventory，不以workflow已启动代替闭环。
