# PIT 与数据资格边界：U15 全球新闻 + U29 风险研究

**规则ID**：PIT_DATA_QUALIFICATION_BOUNDARY_001
**建立日期**：2026-12-28（P4 阶段3 第10条）
**适用**：u15_global_review（全球新闻）、u29_early_risk / u29_lifecycle（风险研究）
**静态守卫**：`tests/test_pit_data_qualification.py`

## 一、三个时间概念（全系统通用）

| 概念 | 含义 | 证据形态 |
|---|---|---|
| `source_available_at` | 源端公开/可用时间（如 RSS 发布时间、公告日期） | 供应商字段，可缺失（UNKNOWN） |
| `collected_at` | 小艺实际采集入库时间 | 系统写入时间戳 |
| consumption receipt | 单元当时读取/消费的凭据 | facts 血缘 / 回执 |

三者不可互相替代：数据文件、公告日期或当前网页都不能证明"系统当时知道并消费了它"。

## 二、通用红线

1. 无 PIT 证据（source_available_at / 消费回执缺失）的数据**不得进入生产评分、策略阈值或状态机**。
2. 缺失字段保持 `UNKNOWN` / `PARTIAL`，不得推断补齐。
3. 回放（replay）必须用 `as_of` 截断：未来/未知时间的条目隔离，不进入当时的结论。

## 三、U15 全球新闻（u15_global_review）

**源白名单**：`core/sources.py::GLOBAL_NEWS_FEEDS`（官方 RSS：Fed/ECB/EIA 等），逐源隔离失败，不因单源失败阻断其他单元。

**字段最小化**（只保留）：`title` / `link` / `summary` / `published_at` / `source_id` / `source_name` / `category` / `guid`。

**PIT 守卫（core/sources.py::global_news）**：
- `as_of` 截断：`cutoff = _news_datetime(as_of, allow_naive=True)`；replay 时 `news_as_of = replay.as_of`。
- **未来发布时间条目 → 隔离**（计入 `future_item_count`，不进 items）：feed 可读 ≠ 条目可知（knowable）。
- **无时间/无法解析时间的条目 → 隔离**（计入 `unknown_time_item_count`）。
- **naive 时间戳（无时区）→ 拒绝**（`_news_datetime` 默认 `allow_naive=False`；仅 date-only 按 Asia/Shanghai 当日 23:59:59 解释）。
- 逐源状态：`ok` / `temporal_filtered` / `empty` / `failed` / `invalid_feed`；失败计入 `global_news_feed_failures`，回执 status 降 `partial`。

**边界声明**：
- `published_at` 是源端发布时间，**不等于**小艺采集时间（collected_at 由系统写入）。
- 外盘/新闻只作情绪参考，不构成 A 股个股买卖依据（u15 输出 `invalid_conditions` 已注明）。
- 闭市期间采集的上下文（offhours_context）传递给下一交易日，标注为历史上下文而非当日实时。

## 四、U29 风险研究（u29_early_risk / u29_lifecycle）

**数据集状态**：`data/research/u29_st_lifecycle_events.json` 标记 `status = research_only_not_pit_complete`（研究池，非生产状态机）。

**时间证据字段**（每事件）：`first_public_at` / `collected_at` / `system_discovered_at` / `system_consumed_at`——当前均为 `UNKNOWN`（历史事件无系统发现/消费证据）。

**三轴分离**（不得混为一谈）：
1. 风险警示法律状态（warning_scope / decision_state / effective_date）
2. 企业整改履约（guarantee_resolved / financial_restatement 等事件）
3. 经营质量（扣非盈利等基本面）

**边界规则**：
- 历史事件没有系统发现/消费时间证据时，**不得进入生产 PIT 状态机**（当前仅研究池）。
- 观察信号 ≠ 财务造假认定；缺失数据保持 `UNKNOWN` / `PARTIAL`。
- 数据来源限定：只复用共享事实池（facts）与其他单元已公开摘要（u10/u12/u13 的 SOURCE_BOXES），**不读取其他单元私有库**。

## 五、数据资格标注词表

| 标记 | 含义 |
|---|---|
| `UNKNOWN` | 无证据，不推断 |
| `PARTIAL` | 部分覆盖（如单源失败、窗口不完整） |
| `research_only_not_pit_complete` | 研究数据集，PIT 未完整认证，不得进生产 |
| `temporal_filtered` | 该源条目全部被时间过滤（未来/未知时间） |

## 六、守卫清单（代码位置）

| 守卫 | 位置 |
|---|---|
| 新闻时间解析（naive 拒绝 / date-only EOD） | `core/sources.py::_news_datetime` |
| 未来/未知时间条目隔离 + as_of 截断 | `core/sources.py::global_news` |
| replay as_of 传递 | `units/u15_global_review.py`（`news_as_of = replay.as_of`） |
| U29 研究数据集状态标记 | `data/research/u29_st_lifecycle_events.json`（`status`） |
| 静态回归守卫 | `tests/test_pit_data_qualification.py` |
