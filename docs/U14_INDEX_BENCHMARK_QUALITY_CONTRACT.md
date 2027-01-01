# U14 指数基准与跨源一致性契约

**规则**：`U14_INDEX_BENCHMARK_QUALITY_001`
**日期**：2027-01-01
**适用范围**：`units/u14_market_feed.py`、`core/index_kline_normalize.py`及其消费者。

## 1. 指数身份与基准

U14当前声明的五指数身份来自唯一配置 `INDEX_SYMBOLS` / `INDEX_NAMES`：

| 代码 | 指数 | 角色 |
|---|---|---|
| `sh000001` | 上证指数 | A股宽基基准候选 |
| `sz399001` | 深证成指 | 深市宽基观察 |
| `sz399006` | 创业板指 | 创业板观察 |
| `sh000688` | 科创50 | 科创板观察 |
| `bj899050` | 北证50 | 北交所观察 |

- 宽基基准必须显式声明指数代码；当前以 `sh000001` 作为上证综合指数基准，不允许因数据缺失而静默替换成深证成指、创业板指、科创50、北证50或其他指数。
- 基准身份、市场范围和交易日历必须随比较结果保留。不同指数不是同一标的的不同数据源。
- `market_all` 个股快照、个股日K或某个指数的实时快照均不能替代 `market_kline_daily_sh000001` 历史日K。

## 2. 跨源比较规则

`compare_index_kline_ohlc` 只比较已规范化的 OHLC 字段，且必须同时满足：

1. 左右两组每一行都包含非空 `symbol`；
2. 每组只包含一个指数代码；
3. 左右两组的指数代码完全相同；
4. 日期与OHLC字段有效，且共同交易日覆盖足够。

不满足时：
- 缺少symbol或单组混入多个指数：`status=incomplete`；
- 左右指数代码不同：`status=incomparable`，不执行任何OHLC比较；
- 同指数但日期/字段不完整：保持 `incomplete`；
- 只有满足身份、日期和字段条件且没有差异，才可返回 `match`。

成交量、成交额、换手率不参与OHLC一致性比较，除非各自单位和字段口径另有独立证明。不得跨源拼接一根K线。

## 3. 时间证据

- 指数日K行的交易日期不是供应商发布时间。
- `market_close_at` 仅是当日收盘下界，不是供应商发布时刻。
- 无供应商完整发布时间时，保留 `provider_reported_time=null`；以首次真实观察作为可用性上界，保留 `first_observed_at` / `last_observed_at` / `collected_at`。
- 历史回补标记 `public_history_reconstruction`、`pit_eligible=false`；不得升级为系统当时已采集的PIT数据。
- 离线函数 `attach_index_observation_metadata` 已实现上述边界，但尚未接入U14生产指数K线采集链。生产接线前，消费者必须继续识别现有时间字段的保守代理语义，不得把15:00收盘下界当成源发布时间。

## 4. 来源授权

- AKShare是客户端库，不授予底层数据权利。
- 新浪/腾讯候选端点的具体许可范围（自动化采集频率、存储期限、私有展示、GitHub Actions日志/Artifacts、对外展示和转授权）仍为 `NOT_VERIFIED`。
- BaoStock曾有技术可达性样本，不代表数据使用、存储或展示权利已获许可。
- 未取得端点及用途范围明确的书面许可前，不发起重复在线探针、不启动定时采集、不写入生产facts/runtime-data。
- 交易所行情与指数数据权利需遵循交易所/授权机构规则；见官方资料链接：
  - 新浪财经用户协议：https://finance.sina.cn/app/SFAuser.shtml
  - 中国证监会《证券交易所管理办法》：https://www.csrc.gov.cn/csrc/c106256/c1653990/content.shtml
  - 上交所行情服务与授权办理：https://www.sse.com.cn/transparency/services/
  - 国证指数产品与数据授权说明：https://www.cnindex.com.cn/zh_services/data_licensing/index.html

以上资料提示必须进行用途和端点级权利核验，不替代法律意见，也不证明某个第三方端点已获授权。

### 4.1 最新runtime-data回读

- U14最新输出：2026-12-31 23:15:06；Run：`u14_market_feed-20261231231400-550292`。
- `indexes` 事实：来源 `sina_quotes`，`quality_status=ok`，`source_timestamp=2026-12-31 15:35:58`；这是指数行情快照，不是日K序列。
- `market_kline_daily` 事实：来源 `sina_kline`，`quality_status=partial`，`source_timestamp=missing`；当前U14采集对象是个股日K，不构成 `sh000001` 等指数历史日K覆盖。
- 因此该次运行不能证明上证指数基准日K可用，也不能用于替代跨源指数OHLC比较。

## 5. 当前状态与验收边界

- 五指数代码/名称映射和离线OHLC标准化器：已存在。
- 同指数身份比较守卫：本PR新增，等待精确HEAD CI。
- 上海综合指数生产历史日K事实：尚未证明存在；`market_kline_daily_sh000001`仍须以真实runtime-data回读验收。
- 新浪/腾讯端点许可：`NOT_VERIFIED`；不进行在线探测。
- U14生产时间证据接线：待与U30消费者的 `source_available_at` / `market_close_at` 契约协调后实施。
- 代码测试通过不等于供应商授权、生产K线覆盖、自然运行或PIT资格通过。

