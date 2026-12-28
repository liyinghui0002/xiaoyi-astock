# 2026-12-28 u14 / u13 partial 数据源覆盖归因（P3）

## 结论速览

- **u14_market_feed partial**：不是数据缺失，而是「日期不可核验」触发质量门禁——新浪排行（sina_rank）返回的 ticktime 全是 `time_only`（如 `10:58:32`），无日期 → `source_timestamp=missing` → `date_basis=collection_date_unverified` → 按设计降级 partial。
- **u13_fund_flow partial**：三重叠加——① 继承 u14 的 `market_fact_current=false`；② 资金流历史 25 只中仅 20 只覆盖（5 只仅 fallback 源）；③ 分钟级数据 3 只缺失 + 3 只 proxy outlier。

## 证据（回执 + 事实质量）

- watchdog 补跑回执：`data/logs/ci_watchdog_20261228_095956_306967_52206138139.json`
- intraday 回执：`data/logs/ci_intraday_20261228_105833_011636_52213343253.json`
- 事实质量：`data/shared_pool/facts/{market_all,boards_industry,boards_concept,indexes}/2026-12-28/latest.json.gz`

### u14_market_feed

| 项 | 值 |
|---|---|
| status | partial |
| pages_ok / pages_fail | 56 / 0 |
| unique_symbols | 5584 |
| market_count_reported / status | 5584 / ok |
| reconciliation_gap | 0 |
| ticktime_format_counts | time_only 5584，其余 0 |
| source_timestamp | missing |
| date_basis | collection_date_unverified |
| boards_industry / boards_concept | 49 ok / 172 ok |
| indexes | 5 ok |

**归因**：除日期核验外，覆盖与一致性全部通过。partial 仅来自 `date_basis != source_timestamp` 的质量门禁（见 `2026-12-27-u14-source-time-strict-guard.md`）。设计上不允许用采集时间伪造供应商时间。

### u13_fund_flow

| 项 | 值 |
|---|---|
| status | partial |
| written | 25 |
| market_fact_current | false |
| fund_flow_history_status | partial |
| covered / uncovered | 20 / 5 |
| minute_ok / missing / proxy_outlier | 7 / 3 / 3 |
| fund_flow_fetch_fallback_symbols | 5（sina_stock_moneyflow_history） |
| intraday_rank_status / symbols | ok / 30 |
| fund_flow_daily quality | partial（eastmoney_with_sina_fallback） |

**归因**：
1. `market_fact_current=false` 直接继承 u14 的未核验日期，按设计不能作为当日基线。
2. 东财个股资金流对 5 只未覆盖，走新浪 fallback；`fund_flow_daily` 质量因此 partial。
3. 盘中分钟级数据不完整（3 只 missing、3 只 proxy outlier）。

## 建议（未改代码）

- u14：属设计性降级；若要转 success，需要数据源能提供带日期的完整时间戳（或改用带完整时间戳的备用源），属数据源能力评估，需单独排期。
- u13：收盘后完整数据/东财覆盖补齐后重跑可转好；按设计不用成交额或 VWAP 代理补齐，不自行改阈值。
- 本轮不做代码修改，仅归因记录；后续若要改，需走独立 PR 与测试。

## 边界

- 未改评分/阈值/生产 cron/Secret/Runner 权限/U08；未改 u14/u13 代码。
