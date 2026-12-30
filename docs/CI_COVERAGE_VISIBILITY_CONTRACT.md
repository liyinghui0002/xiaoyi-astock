# 回执覆盖可见性契约（三层白名单 · 跳过原因码 · 索引失败类型）

**规则**：`CI_COVERAGE_VISIBILITY_001`
**日期**：2026-12-30（第九十四段）
**适用**：`units/u17_auction.py`、`units/u15_global_review.py`；三层白名单 `core/pool.py::_PUBLIC_NESTED_FIELDS`、`ci/snapshot.py::_safe_ci_coverage`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`
**目的**：12-30 自然回执里 `u17_auction status=skipped coverage={}` 与 `u15_global_review status=partial coverage={}`——两个单元的 coverage **全是受控标量**，却因白名单未登记被整块剥空，跳过/partial 原因完全不可归因。本契约只补「回执覆盖可见性」：登记受控标量键、给 U17 跳过分支写原因码、给 U15 索引失败写异常类名；不改评分、不改判定、不换源、不放宽自由文本持久化边界。

---

## 一、先对账再动手（既有能力与真实缺口）

| 既有能力 | 位置 | 本段如何处理 |
|---|---|---|
| 回执 coverage 净化（字段白名单，先净化后写快照） | `ci/snapshot.py::_safe_ci_coverage` | 保留净化机制；新增受控标量键 |
| 治理摘要 coverage 白名单 | `ci/governance_summary.py::SAFE_COVERAGE_FIELDS` | 同段登记同一组键 |
| 公开输出嵌套白名单 | `core/pool.py::_PUBLIC_NESTED_FIELDS` | 同段登记同一组键（与 U29 阶段5 第2项先例一致） |
| U29 覆盖可见性先例 | `tests/test_u29_coverage_visibility.py`、`AGENTS.md` 对应段 | 沿用同一模式，不重造净化函数 |
| U17 竞价时段边界（非竞价窗口 skipped） | `units/u17_auction.py`、`tests/test_u17_auction_phase_boundary.py` | 不改判定；只在 skipped 时补受控原因码 |
| U15 外部市场回顾（索引失败不阻断 RSS） | `units/u15_global_review.py` | 不改判定；补 `index_failure_type`（仅异常类名） |

**三层白名单规格**：`ci/snapshot.py` 只透传**标量**（str 经 `_safe_ci_text` 截断 240、int/bool/None/有限 float）；dict/list 一律丢弃。`ci/governance_summary.py` 仅接受标量。`core/pool.py` 公开输出按嵌套白名单过滤 coverage 子键。**三者都不原样持久化自由文本**。

## 二、实测缺口（`runtime-data` 分支 `087667a`，只读回读 `data/logs/*.json`）

| 回执 | 单元 | 状态 | 回执 coverage | 单元实际返回的 coverage |
|---|---|---|---|---|
| `ci_auction_20261230_155515_775774_52706990481.json` | `u17_auction` | `skipped` | `{}` | `{"phase": "afterhours"}` |
| `ci_auction_20261229_162119_288553_52480663617.json` | `u17_auction` | `skipped` | `{}` | 同上（12-29 同形） |
| `ci_watchdog_20261230_110320_413872_52667749208.json` | `u15_global_review` | `partial` | `{}` | `indices`/`avg_chg_pct`/`tone`/`market_trade_day`/`index_fetch`/`index_error`/`global_news_items`/`global_news_feeds`/`global_news_feed_failures`/`offhours_context_saved`/`offhours_context_published` |

结论：两单元 coverage 的**全部键均未登记**（`phase`、`indices` 等只在顶层 payload 白名单、不在嵌套/回执/治理三层），于是 `coverage={}`，跳过与 partial 的原因不可见。格上均属「白名单漂移」同型问题，非新功能缺口。

## 三、受控标量清单（三层白名单同段登记）

新增/补齐 13 个键，**全部为标量或受控枚举**：

| 键 | 来源单元 | 值域 | 说明 |
|---|---|---|---|
| `phase` | U17（及 U18/U20/U21 既有 coverage） | 受控时段枚举（`premarket`/`auction`/`intraday`/`afterhours`/`closed` 等） | 跳过原因第一判据 |
| `skip_reason_code` | U17 | `phase_outside_auction_window` / `no_watch_symbols` | 受控枚举，非自由文本 |
| `quoted` | U17 | 非负整数 | 竞价窗口内已取到行情的标的数 |
| `indices` | U15 | 非负整数 | 外部指数条数（**仅计数**，不是数组） |
| `avg_chg_pct` | U15 | 有限 float 或 None | 外部指数平均涨跌幅 |
| `tone` | U15 | `偏暖`/`中性`/`偏冷`/`未知` | 受控中文枚举 |
| `market_trade_day` | U15 | bool 或 None | 日历交易日状态 |
| `index_fetch` | U15 | `ok`/`failed`/`empty` | 外部指数抓取结果 |
| `index_failure_type` | U15 | 异常类名或空串 | **只给类名**（如 `FetchError`），不含消息正文 |
| `global_news_items` | U15 | 非负整数 | RSS 条数 |
| `global_news_feed_failures` | U15 | 非负整数 | 失败源计数 |
| `offhours_context_saved` | U15 | 非负整数 | 闭市上下文保存条数 |
| `offhours_context_published` | U15 | 非负整数 | 下一交易日发布条数 |

**不登记（防泄漏，仍被丢弃）**：`index_error`（含异常消息与可能 URL）、`global_news_feeds`（含逐源 `error` 文本与结构）、任何未知键。现有测试断言三者净化后均不含这些键。

## 四、U17 跳过原因码

- 常量：`SKIP_REASON_PHASE = "phase_outside_auction_window"`、`SKIP_REASON_NO_SYMBOLS = "no_watch_symbols"`。
- 分支 1（`phase not in ("auction", "premarket")`）：`coverage = {"phase": phase, "skip_reason_code": SKIP_REASON_PHASE}`。
- 分支 2（观察对象为空）：`coverage = {"phase": phase, "symbols": 0, "skip_reason_code": SKIP_REASON_NO_SYMBOLS}`。
- **不改**：跳过判定本身、`status`、`notes`、正常路径的 `success`/`partial` 判定与 `symbols`/`quoted` 计数口径。
- 语义声明：`u17_auction skipped` 是**时段边界**（竞价窗口外），不是故障；原因码让「为什么跳过」可从回执直接读出。

## 五、U15 索引失败类型

- `index_failure_type = type(exc).__name__`（异常类名），成功为空串 `""`；`index_error` 仍保留内存内诊断文本（含 `类名: 消息[:120]`）供本地排查，**不进回执净化结果**。
- coverage 新增 `"index_failure_type": index_failure_type`；`index_fetch` 既有取值不变（`ok`/`failed`/`empty`）。
- **不改**：`status` 判定（`has_data` / `index_error` / `failed_feeds` 规则不变）、`tone`/`avg_chg_pct` 计算、RSS 采集与 `notes`、闭市上下文保存/发布逻辑。

## 六、硬边界与状态分层

- 不改评分/阈值/策略/推荐逻辑、不改调度组与 `UNIT_DEPENDENCIES`、不改 `ci/run_group.GROUPS`/`SCHEDULE_MAP`、不改 cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel；不新增单元、不新增触发器。
- 不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest。
- 白名单只登记**受控标量**：不把 `index_error`、`global_news_feeds` 或任何自由文本/嵌套结构放进三层白名单；不放宽 `_safe_ci_text` 截断与 URL 主机化规则。
- 状态分层：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / **下一次自然回执里 `coverage={}` 是否消失** / 生产验收**互不冒充**。
- 已知但不在本段范围：`core/pool.py` 公开输出仍不登记段 92 / 段 93 新增的 U19/U13 标量键（本段只补 U17/U15 的 13 键）；如需扩张另立段，不在本段顺手改。

## 七、接手清单

1. 回读本契约 + `AGENTS.md` 的 `CI_COVERAGE_VISIBILITY_001` 段 + `PROGRESS.md` 第九十四段。
2. 任何新 coverage 键落地前：先查三处白名单是否已登记同名键；未登记就同段补三处并加行为测试（防静默丢弃）。
3. 区分「跳过原因」（`phase`/`skip_reason_code`）与「失败原因」（`index_fetch`/`index_failure_type`），不要把异常类名当根因结论。
4. 验证顺序：行为测试 `tests/test_ci_coverage_visibility.py` → 契约守卫 `tests/test_ci_coverage_visibility_contract.py` → 全量测试 → preflight → 精确 HEAD CI。
5. 自然回执到达后：对照 `ci_auction_*`（`u17` 的 `coverage` 是否非空）、`ci_watchdog_*`（`u15` 的 `coverage` 是否非空）判定生效。

## 八、验证（本段实测）

- `python tests/test_ci_coverage_visibility.py` → **11 tests OK**。
- 三层透传实测：U15 样本 coverage 中 10 个受控标量键在三处净化后全部保留，`index_error`/`global_news_feeds`/未知键均被丢弃。
- `python tests/test_ci_coverage_visibility_contract.py` → 静态与双负向守卫全部通过。
- preflight：`REQUIRED_FILES` 32 → **33/33**；两个 `REQUIRED_MARKERS` 207/207 → **211/211**。
- workflow：`.github/workflows/test-pre-layout.yml` 精确 paths **219 → 222**，新增专项步骤。
