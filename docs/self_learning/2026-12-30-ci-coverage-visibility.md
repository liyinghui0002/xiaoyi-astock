# 段 94 自我学习：回执覆盖可见性（三层白名单·跳过原因码·索引失败类型）

- **日期**：2026-12-30
- **规则**：`CI_COVERAGE_VISIBILITY_001`（蓝图 §45.40，契约 `docs/CI_COVERAGE_VISIBILITY_CONTRACT.md`）
- **触发**：段 93 后「继续」。回读 `runtime-data` 12-30 自然回执，发现两处 `coverage={}`。

## D1 先看「哪些单元的 coverage 是空的」

- 现象：12-30 全部回执中 coverage 为空者恰为两处——`ci_auction_...` 的 `u17_auction skipped coverage={}` 与 `ci_watchdog_...` 的 `u15_global_review partial coverage={}`。其余单元（含段 92 新增键的 U13/U19）都非空。
- 教训：空 coverage 是「白名单漂移」的指纹，不是「单元没数据」。开工先扫 `coverage=={}`，比逐个猜原因快。

## D2 判定「是不是白名单漂移」而不是先改单元

- 对照单元源码：U17 实际返回 `{"phase": "afterhours"}`；U15 实际返回 11 个键（含 `indices`/`tone`/`index_fetch` 等）。全部是受控标量，且**一个都不在三层白名单**。
- 处理：不去改单元的 coverage 键名（会破契约/测试），而是在三层白名单登记同名键——最小改动面、零行为变更。

## D3 为什么是三层白名单而不是两层

- 段 92/93 只登记了 `ci/snapshot.py` 与 `ci/governance_summary.py`（双白名单）。但 `core/pool.py::_PUBLIC_NESTED_FIELDS` 也会在公开输出里按嵌套白名单剥 coverage 子键。
- 实测：`tone`、`avg_chg_pct` 在顶层 `_PUBLIC_PAYLOAD_FIELDS` 有、但在 `_PUBLIC_NESTED_FIELDS` 没有 → 公开输出仍丢。按 U29 阶段5 第2项先例，三处同登记；并在契约里如实写明「段 92/93 的 U19/U13 键不在本段顺手补 pool，另立项」。

## D4 「跳过原因」必须给受控枚举，不能透自由文本

- U17 skipped 的 `notes.reason` 是中文自由文本（含时段描述），回执不持久化 notes。只加 `phase` 还不够：两个不同分支都会 skipped。
- 处理：定义模块常量 `SKIP_REASON_PHASE = "phase_outside_auction_window"`、`SKIP_REASON_NO_SYMBOLS = "no_watch_symbols"`，写进 coverage 的 `skip_reason_code`；白名单只认这个受控枚举，不认任意字符串。

## D5 失败原因只给异常类名，不给消息正文

- U15 的 `index_error` 是 `f"{type(exc).__name__}: {str(exc)[:120]}"`，可能含 URL 与 token 片段（`_safe_ci_text` 也有 URL 主机化规则）；直接进白名单会放宽安全边界。
- 处理：新增 `index_failure_type = type(exc).__name__`（成功为空串），`index_error`/`global_news_feeds` 仍丢弃；测试显式断言三者净化后不含自由文本键。

## D6 白名单只透传标量

- `ci/snapshot.py::_safe_ci_coverage` 对非标量（dict/list）一律丢弃，`ci/governance_summary.py` 同理。因此即便其他单元碰巧有同名键（如 `indices` 若是数组）也不会泄漏。
- 新增键逐一对值域做了登记（整数/有限 float/bool/受控枚举/枚举串），写进契约第三节表格。

## D7 别把 skipped 当故障

- `u17_auction` 的 skipped 判定是 `phase not in ("auction","premarket")`——12-30 auction 组在 afterhours 触发，属时段边界；回执显示原因码后可区分「时段外跳过」和「无观察对象跳过」，不会误报成故障或误改调度。
- 不改判定、不改触发时段（调度属外部平台，本会话不改 cron）。

## D8 状态分层与验证顺序

- 行为测试（11）→ 契约守卫（静态 + 双负向）→ 全量测试 → preflight（34/34、215/215）→ 精确 HEAD CI → 合并 → 云仓回写 → 报告。
- 本段不证明线上回执已显示；下一次自然回执 `coverage` 非空才是生效证据。`契约已写 ≠ 规则已接线 ≠ 已合并 ≠ 回执已显示 ≠ 生产验收`。
