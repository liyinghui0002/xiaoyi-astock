# U14 多源指数行情替补渠道资格研究（2026-12-30）

> 状态：候选渠道已识别；尚未完成逐指数线上探测、供应商书面许可核验和生产验收。研究文档，不授权自动采集、长期存储、对外展示或生产facts写入。

## 1. 现有能力对账（研究起始基线 e8bc7a591fa7648253f2e6de14c89dfcf6d4684e；本次干净续接基线 db6ec5262fa6b3f6ea16efddc862f896fa45ed03）

U14当前五指数来自 `units/u14_market_feed.py::INDEX_SYMBOLS`：
- `sh000001` 上证指数
- `sz399001` 深证成指
- `sz399006` 创业板指
- `sh000688` 科创50
- `bj899050` 北证50

main已有能力：
- 指数实时快照主链为 `core/sources.py::sina_quotes`，U14目前未对五指数逐一做腾讯回退。
- 已有 `core/sources.py::tencent_quotes`，用于全市场实时快照备用；尚未验证五指数覆盖及字段语义。
- `units/u14_market_feed.py::_collect_history` 使用 `sources.sina_kline` 的对象是全市场股票，不是上面五个指数；个股历史日K已存在，不等于指数历史日K已接入。
- 复用 `core.facts` 与U13时间证据契约；不新建总线、不扩大调度、不触碰U08私有数据。

## 2. 候选渠道矩阵

| 优先级 | 渠道 | 能力依据 | 缺口/风险 | 定位 |
|---|---|---|---|---|
| A | 新浪指数日K：AKShare `index_zh_daily_sina` | AKShare指数文档列明历史指数日线；常见沪深指数有示例 | 科创50/北证50映射待测；文档输出OHLCV、不含amount；许可和限频待核验 | 第一探针候选 |
| A | 腾讯指数日K：AKShare `index_zh_daily_tx` | 文档列明自定义日期范围；OHLC、volume（股）、turnover（小数）、amount（元） | 五指数覆盖、北证代码、限频和许可待核验 | 独立备用候选 |
| B | 腾讯实时快照：现有 `tencent_quotes` | 可复用现成适配器，先补快照降级，不需新HTTP层 | 不能替代历史日K；五指数支持待验证 | 最低成本绕行 |
| B | 东方财富指数日K：AKShare指数历史接口 | 有指数历史K线接口生态 | 同一供应商生态；项目历史曾遇东财IP/限流，非完全独立冗余 | 第三候选 |
| C | 中证指数/国证指数官方渠道 | 权威代码、基准和指数值交叉核验 | 自动下载、历史覆盖、许可与字段待逐指数确认 | 官方核对/补缺 |
| C | Tushare Pro `index_daily` | 标准化指数日线接口 | token/积分；免费额度和五指数覆盖不能预设 | 非免费保证的备选 |
| C | 新浪财经智研/MCP/API | 官方产品称覆盖指数与行情，APIKey接入 | 需Key；价格/配额依账户；官方说明MCP/API不支持商用 | 个人用途评估 |
| D | Yahoo Finance/yfinance | 外部参考 | A股指数符号、历史完整度、时区和成交量口径不稳定 | 只作旁证 |

参考：
- AKShare指数接口文档：https://github.com/akfamily/akshare/blob/main/docs/data/index/index.md
- 新浪智研帮助：https://zyhub.finance.sina.cn/help
- 新浪财经MCP说明（含非商用限制）：https://github.com/sinafinance/mcpserver
- BaoStock平台访问规则及指数说明：https://www.baostock.com/xampp/

注意：AKShare是客户端封装，不是独立数据供应商；免Key/网页可见/开源客户端许可，不等于行情数据可长期存储或再分发。

## 2.1 历史审查回看：不要把旧Sina探针误当成指数行情验证

main既有 `docs/audit/u30-p0-dependency-audit.md` 已记录：
- 2026-12-29真实Sina探测验证的是板块成员节点（new_blhy、new_mtc、gn_sqrl、gn_hssl）和分页边界，不是U14五个指数的历史日K。
- 这些成员探测均为当前观测，data_date=null、snapshot_atomic=false、pit_eligible=false；不能证明历史成员有效区间或PIT。
- 2026-12-30既有审查已引用新浪财经公开《用户协议》数据使用规范第6.1/6.2节，指出未经书面许可的读取/采用、商业用途、站外整理展示等存在限制；新浪智研APIKey产品与MCP的非商用限制也已记录。
- 因此，U14当前使用新浪快照这一既有技术事实，不代表已取得持续自动采集、长期存储或公开展示许可。新浪指数日K只能作为技术候选，许可门必须先于持续在线探针；不能用过去Sina成员探测成功替代指数日K验证。

## 3. 建议主备和绕行方式

### 实时指数快照
1. 主链保留 `sina_quotes(INDEX_SYMBOLS)`。
2. 备用链复用 `tencent_quotes(INDEX_SYMBOLS)`，只在新浪失败或五指数覆盖不完整时触发。
3. 逐指数验证代码、名称、现价、昨收、涨跌幅、源时间戳、成交额单位和缺失值；不能用一个指数的时间戳给其他指数背书。
4. 每个指数单独记录source和failure；两源都失败时写明确failed/partial，不沿用旧快照冒充新鲜。

### 历史指数日K
探针顺序：新浪指数日K → 腾讯指数日K → 东方财富指数日K → 官方指数编制机构核验/授权下载。BaoStock继续保留但不独占。

各供应商独立adapter，统一规范字段：`symbol,data_date,open,high,low,close,volume,amount,turnover,source,provider_reported_time,first_observed_at,last_observed_at,collected_at,time_evidence_tier,availability_lower_bound,availability_upper_bound,source_available_at,knowledge_mode,pit_eligible`。缺失字段保留null；不跨源拼接一根K线；交叉校验只比较共同字段并先归一单位。

独立性：新浪快照+新浪历史日K仍是一家源；腾讯快照+腾讯历史日K仍是一家源；东财和AKShare不是两家源。官方编制机构可做权威旁证，但不能在无数据时自动补造连续K线。

## 4. 五指数统一探针验收

对上述五个代码逐一验证：
1. 代码映射和指数名称；
2. 至少最近60个已结束交易日，明确请求结束日；
3. 行数、首末日期、重复日期、日期连续性、OHLC高低关系、成交量/额单位；
4. 与独立来源对齐同日OHLC/close，差异超阈值只标冲突，不自动择优；
5. 核实源端实际最新返回日期，不把请求end_date当作发布时间；
6. 记录每指数每来源成功/失败、异常类型和观察时间；未获许可不保存原始响应。

最低门槛：五指数全覆盖；每指数至少60根唯一有效日K；最近完整交易日一致；单位清楚；跨源差异可解释；缺失不补零；没有代码错配。

## 5. source_available_at / PIT

严格沿用U13：
- 有可验证完整源时间：`provider_full_timestamp`，`source_available_at=provider_reported_available_at`。
- 只有交易日：`provider_date_only`；下界为当日15:00+08收盘，上界为`first_observed_at`；`source_available_at=first_observed_at`。
- 无可用日期/时间：`observed_only`，上下界均为`first_observed_at`。
- `first_observed_at`不可被刷新覆盖；`last_observed_at`、`collected_at`随本次更新。
- `market_close_at`只表示交易所收盘，不是供应商发布时间。
- 历史回填标记`public_history_reconstruction`、`pit_eligible=false`。
- U30仍需解决旧`trade_date_only_conservative_eod`代理与U13证据分层的兼容问题，之后才能作为时间事实消费。

## 6. 许可门

逐供应商核验自动化访问、个人内部使用、缓存/长期存储、历史回填、公开仓库/Actions日志/Artifacts、对外展示、商业用途、频率、署名、Key和配额。未获明确许可，只做最小化、低频、无原始数据持久化研究；不得从客户端MIT许可证推导行情数据再分发权。

## 7. 执行状态与下一步

已执行：回读main权威索引、U14实现、sources适配器、U13时间契约和U30依赖审计；确认五指数及现有新浪快照、腾讯快照、个股日K的真实边界；检索新浪/腾讯指数日K、东财、官方指数机构、Tushare和新浪智研候选。

已创建独立分支 `research/u14-multi-source-index-fallback-20261230-r1`，从main `e8bc7a591fa7648253f2e6de14c89dfcf6d4684e`创建。

未执行：在线行情请求、原始行情持久化、生产facts写入、调度/cron/Secret/评分/通知变更。

待做：Sina/Tencent离线解析器与五指数映射测试；手动、低频、无原始落盘资格探针；逐供应商书面许可核验；只有许可与技术门槛均通过才讨论生产接入。文档/PR测试不等于来源已上线。

## 8. 当前建议

先复用现有腾讯快照适配器做实时指数降级；历史日K并行验证新浪和腾讯指数专用接口；东财作为第三候选但不承担单点恢复；官方指数机构负责权威对照及特殊指数补缺。任何来源不能覆盖科创50/北证50时，逐指数标记缺口，不以牺牲覆盖完整性换取“全绿”。


## 9. 五指数代码映射回归守卫（2026-12-30）

- 已在 `tests/test_index_kline_normalize.py` 增加 `test_index_symbol_fixture_matches_u14_production_universe`，直接导入 `units.u14_market_feed.INDEX_SYMBOLS` 与 `INDEX_NAMES`，断言五个代码及名称映射与U14生产配置一致，重点锁定科创50 `sh000688`、北证50 `bj899050`，防止研究测试只覆盖沪深常见指数或自行维护第二份映射。
- 此测试只验证代码/名称映射和离线规范化逻辑，不发起网络请求、不证明供应商覆盖、不证明数据许可、不写生产facts。
- 精确HEAD `c9f7c1a2c9cb01840fd9feccf5452e7964ece17d` 的 U28 pre-layout CI Run `52727190528` / Job `163187325011`：2481 tests / OK；manifest 29 units / 0 errors / 2 warnings。Freshness Run `52727190567` / Job `163187324802`：PR #429 base `d5c5c97...`，head `c9f7c1a...`，7 ahead / 0 behind，reasons=[]。
- 当前结论仍是研究阶段；在线五指数覆盖、数据许可、字段/交易日历完整性、source_available_at与U30消费兼容均未通过，不得生产接入。


## 10. 五指数线上技术资格探针回执（2026-12-30）

### 10.1 精确运行与范围

- 研究分支 HEAD：`26adc05886957a0d1fac405cd2c4fc242212e674`；main：`9cf17ef41d8e85b2717076b7816560ba4519eeaa`；compare：10 ahead / 0 behind。
- 在线探针 Run `52728914053` / Job `163193147998`：SUCCESS。首个尝试 Run `52728709929`因脚本从`scripts/`执行时缺少仓库根目录`PYTHONPATH`而失败；修正workflow环境后在新HEAD重跑成功。首个失败不计作供应商失败。
- 使用已存在的`core.sources.sina_quotes`和`core.sources.tencent_quotes`各发起一次五代码批量快照请求；AKShare 1.20.74 的`index_zh_daily_sina`与`index_zh_daily_tx`分别对五个代码各请求一次日线。窗口2026-08-02至2026-12-30，最低门槛60根有效唯一日线。
- 不输出/持久化行情价格和原始响应，不写facts、runtime-data或Artifacts；日志仅含字段存在性、日期范围、计数、哈希和差异摘要。该探针为一次性研究workflow，仅限本研究分支push触发，contents:read，不是生产调度。

### 10.2 真实返回结果

| 来源/接口 | 指数覆盖 | 有效唯一日线 | 日期范围 | 字段/缺口 |
|---|---:|---:|---|---|
| 新浪实时`sina_quotes` | 5/5 | — | 快照 | 五指数均有price、OHLC、volume、amount及source_timestamp字段 |
| 腾讯实时`tencent_quotes` | 5/5 | — | 快照 | 五指数均有price、OHLC、volume、amount及source_timestamp字段 |
| 新浪日线`index_zh_daily_sina` | 5/5 | 101–102/指数 | 2026-08-03至12-29/12-30 | OHLCV通过；amount/turnover字段未提供 |
| 腾讯日线`index_zh_daily_tx` | 5/5 | 102/指数 | 2026-08-03至12-30 | OHLC、volume、amount、turnover字段均存在；文档单位为股、元、小数换手率 |

- 新浪日线最新日期存在分指数差异：上证、科创50、北证50至12-30；深证成指、创业板指截至12-29。腾讯五指数均返回至12-30。不得把请求end_date视为供应商发布时间，也不得让新浪12-29行冒充12-30。
- 新浪/腾讯日线共同日期101–102天；同日收盘价最大绝对相对差异为0.000050%–0.000606%，中位差异为0.000019%–0.000282%。这是有限窗口的一次对照，不是SLA，也不证明全历史逐日一致。探针当前只做close跨源比较；生产前仍需扩展OHLC全字段、交易日历缺口及成交量/额口径交叉核验。
- 腾讯AKShare日线amount/volume/turnover字段覆盖102/102行；新浪日线只有volume，amount与turnover不提供，规范化时必须保留null，不得补零或用腾讯字段回填新浪K线。

### 10.3 许可与时间证据仍是硬门槛

- 新浪《新浪软件用户协议》（2025-09-17生效）第2.5条规定，未经事先书面授权不得以任何形式对服务作未授权访问或使用；第2.7条授予个人、不可转让、非独占、非商业的合法使用权。现有公开文本不足以证明本项目自动化批量接口调用、长期缓存、公开Actions日志/Artifacts及站外展示均已获许可。见官方协议：https://finance.sina.cn/app/SFAuser.shtml。
- 腾讯规则中心页面 `https://rule.tencent.com/rule/202605060003` 的确出现自动化/程序化提取限制，但该页面没有证明其中“本服务”就是腾讯自选股或 `gu.qq.com` 行情端点；不能把它当作腾讯股票行情端点的直接合同条款。腾讯自选股官方 App Store 页面列出的专用《行情服务协议》链接为 `https://wzq.tenpay.com/mm/protocol?schemaid=protocol&appid=base&rowid=28`，但该页面当前仅返回 JavaScript 应用壳，本次无法核读具体条款。故腾讯端点的自动化访问、缓存/长期存储、历史回填、公开展示和再分发授权仍为 `NOT_VERIFIED`，不得据此宣称已获许可或已证实禁止。
- AKShare是客户端封装，不是数据供应商，也不授予底层行情数据权利。两家端点无需本探针提供API Key；“可访问/有返回”只证明本次技术访问成功，不等于供应商书面授权。
- 日线只有交易日期，没有供应商发布时间；本探针未建立逐行first_observed_at，因此`source_available_at`仍未生成，历史行只能按U13`provider_date_only`在真实采集层记录首次观察时间，历史回填为`public_history_reconstruction`、`pit_eligible=false`。快照中存在source_timestamp字段，但本次只验证字段非空，尚未单独证明其发布时间语义和精确时区。

### 10.4 CI与结论

- 同一HEAD U28 pre-layout Run `52728921118` / Job `163193171600`：2504 tests / OK；manifest 29 units / 0 errors / 2 warnings。
- Freshness Run `52728920968` / Job `163193172337`：SUCCESS，reasons=[]。
- 技术结论：新浪/腾讯实时快照均覆盖五指数；两家日线端点均覆盖五指数且达到本次60根门槛；腾讯日线字段更完整，新浪日线缺amount/turnover并有两个指数落后一个交易日。
- 资格结论：`TECHNICALLY_REACHABLE_ONCE`，不是`PRODUCTION_QUALIFIED`。供应商授权、重复多日稳定性、OHLC全字段交叉核验、日历缺口、volume/amount单位映射、逐行首次观察时间、U30消费契约仍未通过。不得接生产facts或公开长期存储。

## 11. Current-main reapplication and workflow safety (2026-12-31)

- 既有在线探针的原始GitHub Actions回执已重新核验：Run `52728914053` / Job `163193147998`，checkout HEAD `26adc05886957a0d1fac405cd2c4fc242212e674`，event `push`，研究分支 `research/u14-multi-source-index-fallback-20261230-r1`，AKShare `1.20.74`，Job SUCCESS；原始日志确认五指数快照5/5、Sina/Tencent日线五指数各5/5、101/102有效唯一bar，且`raw_rows_persisted=false`、`production_eligible=false`、`rights=technical_access_probe_only_data_rights_not_certified`。
- 现有结果仅作为历史一次性技术探测证据；本次移植没有重新发起任何行情请求，也没有重放该workflow。
- 当前main基线 `7d7f465339495583eeaab7cba7e6b0ccefb52711`（已包含PR #449合入）；当前候选PR #471仅承接离线规范化器、脱敏探针、测试和研究审计。Workflow已改为`workflow_dispatch`单一手动触发，删除原push分支触发，无schedule、无定时器、contents:read。
- 不接入U14生产collector、不写facts/runtime-data、不把哈希/一次成功等同供应商许可或稳定性。重复稳定性、OHLC全字段差异、逐行first_observed_at、数据使用授权、存储/展示/再分发权仍是未通过门槛。


## 12. 2026-12-31 current-main continuation (PR #472)

- Current main at continuation: `ebb44648633adc61a0758ee70efe6c5ca5096094`; research candidate is rebased by a two-parent merge commit onto this exact main. The research-only scope is retained; no U14 collector or production fact writer is added.
- Added pure offline `attach_index_observation_metadata` to apply the U13 time-evidence contract at a future ingestion boundary. Date-only daily rows receive `market_close_at` as a lower bound and the earliest real `first_observed_at` as `source_available_at` / upper bound. Re-reads preserve first observation and advance only last observation / collection time. Historical reconstruction is always `pit_eligible=false`.
- Added offline repeat-read/idempotence fixtures for the Shanghai Composite benchmark `sh000001`, including preservation of first observation, advancement of last observation, historical backfill PIT rejection, and rejection of same-day date-only bars observed before market close. These tests validate deterministic normalization and metadata handling only; they do not prove provider-side multi-day repeatability.
- The manual online probe now requires an explicit `confirm_provider_access=true` dispatch input. This is an execution guard, not a substitute for written permission. No probe was run in this continuation because endpoint-specific rights remain unverified.
- Provider terms review: Sina's current user agreement restricts data reading/adoption and off-site display absent written permission; Tencent's published rule text restricts automated/programmatic extraction from the covered service. The exact applicability / endpoint-specific authorization for these index endpoints is not established. Treat both providers' rights as `NOT_VERIFIED` until written authorization is obtained.
- Tencent units are documented by AKShare as volume=shares, amount=CNY, turnover=fraction. Sina daily output documents OHLCV but not volume unit, amount, or turnover; those fields remain unknown/null. AKShare is a client library, not a grant of underlying data rights.
- The Shanghai Composite mapping is present in the five-index test fixture, but `market_kline_daily_sh000001` remains absent from production runtime-data. It is not created by this research PR. No production facts, runtime-data, schedule, scoring, notification, U08, or trading changes.


## Prior observation integrity guard (2026-12-31)

The offline observation-metadata helper now rejects persisted prior first-observation timestamps that predate the daily market close or lie after the current observation/as-of instant. It no longer silently carries an impossible or future prior timestamp into the normalized fact. Regression tests cover both invalid cases. This is an offline metadata-integrity check only; no provider request, raw-row persistence or U14 production fact write is enabled.


## 13. 2026-12-31 provider-terms and field-documentation clarification

### Sina

- The current Sina Finance user agreement is published/effective 2025-09-17. Its scope identifies the Sina Finance app, sina.com.cn and sina.cn services (section 1.3); section 2.5 restricts unauthorized access/use absent prior written authorization; section 2.7 grants only personal, non-transferable, non-exclusive, non-commercial legitimate use and reserves unexpressed rights; sections 6.1–6.2 set written-permission conditions for specified reading/copying/commercial use and off-source display; section 10.1 also addresses robot/spider monitoring, copying, distribution and display. Official text: https://finance.sina.cn/app/SFAuser.shtml.
- This is a relevant contractual restriction for Sina Finance services, but it does not itself document a specific grant for this project's automated index endpoint, repeated collection, long-term cache, GitHub Actions logs/artifacts, or external display. Treat those permissions as NOT_VERIFIED until Sina provides written endpoint- and use-specific authorization.

### Tencent

- Tencent's official Tencent Stock App Store listing identifies the app publisher and explicitly links a dedicated “行情服务协议”: https://apps.apple.com/cn/app/id485653572 and https://wzq.tenpay.com/mm/protocol?schemaid=protocol&appid=base&rowid=28.
- The dedicated agreement page could not be read by the current text retrieval because it returns a JavaScript-only application shell. Its actual data-rights clauses and whether they cover the public `gu.qq.com` index endpoint therefore remain unverified.
- The generic Tencent rule page at https://rule.tencent.com/rule/202605060003 is not shown to govern Tencent Stock or `gu.qq.com`; it must not be used as proof of a direct prohibition or permission for this endpoint. Endpoint-specific rights remain NOT_VERIFIED.

### AKShare field contract and source time

- AKShare's current official index documentation lists Sina `index_zh_daily_sina` fields as date, OHLC and volume; it does not document amount, turnover or a volume unit for this daily endpoint.
- The same documentation lists Tencent `index_zh_daily_tx` fields as date, OHLC, volume (shares), turnover (fraction; 0.0125 = 1.25%) and amount (CNY yuan).
- Neither documented daily response schema includes a supplier publication timestamp. The trading date is not a publish time. The ingestion helper must preserve `provider_reported_time=null`, use the actual first observation as the source-availability upper bound, keep the market close only as a lower bound, and keep historical reconstruction `pit_eligible=false`.
- Official field documentation: https://github.com/akfamily/akshare/blob/main/docs/data/index/index.md.

### Qualification decision

- Sina and Tencent remain `TECHNICALLY_REACHABLE_ONCE`, not `PRODUCTION_QUALIFIED`.
- No raw-response persistence, production-fact write, scheduled probe, or recurring collection is authorized by this review. A provider-specific written permission or an explicitly documented, permitted API product is still required before any repeat online probe or production use.


## 2.2 字段单位证据的代码落点（2026-12-31）

离线规范化器对每个非空数值字段同时保留 `*_unit` 与 `*_unit_evidence`，避免下游只看到单位字符串、无法区分其证据等级：

| 来源 | 字段 | 规范单位 | 单位证据标记 | 使用边界 |
|---|---|---|---|---|
| Sina候选 | volume | `provider_native_unspecified` | `unknown_endpoint_unit` | 不换算、不跨源直接比较 |
| Sina候选 | amount / turnover | null（未获文档支持） | `not_documented_by_candidate_endpoint_reference` | 原始字段即使出现也不得推断单位 |
| Tencent候选 | volume | `share` | `akshare_index_zh_daily_tx_documentation` | 仅代表AKShare接口文档所述口径 |
| Tencent候选 | amount | `CNY` | `akshare_index_zh_daily_tx_documentation` | 仍需真实响应字段核验 |
| Tencent候选 | turnover | `fraction` | `akshare_index_zh_daily_tx_documentation` | 小数口径；不得擅自乘100后覆盖原值 |

以上是字段口径的文档证据，不是供应商书面授权、实际端点覆盖验证或真实样本一致性证明。未知单位继续保持UNKNOWN；不得因代码已标注文档来源就解除许可门或生产准入门。


## 2.3 缺失字段时保留单位证据（2026-12-31）

- **发现**：规范化输出此前仅在成交量数值存在时保留 `volume_unit_evidence`；当候选来源没有返回成交量字段时，单位值和单位证据同时变成 `null`，丢失了“该来源单位尚未核实”的重要区别。
- **修复**：`volume_unit_evidence` 现在与数值字段是否存在解耦；`amount_unit_evidence`、`turnover_unit_evidence` 同样保持来源契约声明。单位值仍仅在数值字段存在时输出，不对缺失字段伪造单位。
- **负向回归**：`test_sina_unit_evidence_is_present_when_fields_are_absent` 覆盖成交量、成交额、换手率三字段均缺失的情形，并断言单位值为null、单位证据仍保留未知/未文档化状态。
- **精确验证**：PR #472 HEAD `6305243273c3ca1f11be8ba928cc4f57db530fea`；U28 Run `52870261435` / Job `163673653445`：2891 tests / OK；Freshness Run `52870261459` / Job `163673653476`：SUCCESS，PR #472 `reasons=[]`。
- **边界**：仅证明离线规范化与回归行为；不证明供应商许可、真实响应字段覆盖、单位与原始值一致性、多日稳定性或生产PIT。供应商许可仍 `NOT_VERIFIED`，真实样本缺失继续 `UNKNOWN`。


## 2026-12-31｜规范化器缺失值证据字段回归修正

- **失败证据**：PR #472 的 merge-context 测试 `test_sina_rows_keep_undocumented_units_unknown_and_no_amount` 首轮失败。Sina行未提供amount时，规范化器将 `amount_unit_evidence` 一并置为null；测试契约要求仍保留“候选端点文档未说明该单位”的来源级证据。
- **根因与修复**：把供应商schema证据错误地绑定到单行数值是否存在。现已将 `amount_unit_evidence`、`turnover_unit_evidence` 改为独立于本行数值的来源级元数据；`amount_unit`/`turnover_unit` 仍只在实际数值存在时填写，缺值不伪造单位。
- **验证**：修复提交 `2344c7fc957343117b35f700112fd16500d6ad2c`；同步main后的候选HEAD `56b998296d71e202d3f0accdf1dcf8c48d773566`，Run `52870029313` / Job `163672860683`：2890 tests / OK、manifest 29/0/2；Freshness Run `52870029315` SUCCESS。
- **边界**：仅离线规范化器与回归，不执行在线探测、不写U14事实或runtime-data、不改变生产采集。Sina/Tencent许可仍NOT_VERIFIED，PR #472仍Draft/Open/Unmerged。


## 2.4 离线跨来源OHLC一致性比较器（2026-12-31）

- **代码**：`core/index_kline_normalize.py::compare_index_kline_ohlc`。只比较已规范化数据的open/high/low/close；成交量、成交额、换手率不参与比较，因为单位可能不同或仍未知。
- **状态语义**：价格字段差异超过显式绝对容差返回`mismatch`；日期仅在一侧出现、任一OHLC缺失则返回`incomplete`并列出具体日期/字段；只有至少比较一个OHLC字段、所有共同日期四项OHLC均可比较且无差异才返回`match`。两侧输入均为空或零字段实际比较（`compared_field_count=0`）必须返回`incomplete`，不能用空集上的全称判断伪造一致。重复日期、负容差及非映射行fail-closed。
- **默认值**：绝对容差默认为0，不自动放宽；调用者如需容差必须显式传入。比较器不做价格复权、单位换算或数据源优先级裁决。
- **测试**：`tests/test_index_kline_normalize.py`新增五项离线测试，覆盖OHLC匹配且忽略成交量/成交额差异、价格不一致、日期/字段缺失保持incomplete、重复日期和负容差拒绝。
- **精确验证**：PR #472 HEAD `e57a5c63fb19c2b5ad9018e0dde71a0069fea197`；U28 Run `52870953485` / Job `163675988015`：2895 tests / OK；Freshness Run `52870953477` / Job `163675987794`：SUCCESS，PR #472 `reasons=[]`。
- **边界**：仅验证比较逻辑，不代表已经取得Sina/Tencent同日真实原始响应，也不代表供应商许可或多日稳定性。没有真实样本时，不生成跨源一致性通过率，不解除`NOT_VERIFIED`或生产准入限制。


## 2.5 零样本比较不得误报match（2026-12-31）

- **发现**：当`left_rows=[]`且`right_rows=[]`时，`left_only_dates`、`right_only_dates`、`unknown_fields`和`mismatches`均为空；旧状态分支因此返回`match`，但`compared_field_count=0`。这是“没有比较任何数据”，不是“跨源一致”。
- **修复**：将`compared == 0`纳入`incomplete`条件；只有至少比较一个OHLC字段且无缺失/不一致，才允许`match`。
- **回归**：新增`test_cross_source_ohlc_empty_inputs_are_incomplete_not_match`，断言空/空输入返回incomplete、比较数为0且没有伪造mismatch。
- **范围**：纯离线比较器；不运行供应商探针、不写事实/runtime-data、不接入U14生产collector。Sina/Tencent端点权利仍NOT_VERIFIED。


## 2.6 当前main/runtime-data只读状态（2026-12-31 13:30 +08）

- 当前main：`db6ec5262fa6b3f6ea16efddc862f896fa45ed03`；runtime-data：`d74631c6cd971b0113c3bc446cfef553d4a80f71`。
- U14最近公开单元回执：`u14_market_feed-20261231105612-bbac68`（watchdog Run `52889981136`，10:56:12 +08；published约10:57）。五指数快照`market_all`为5586 symbols、data_date=null（cross_source_sampled）、source_timestamp=missing；市场日K事实为2026-12-30、source_timestamp=missing、quality_status=partial。
- runtime-data facts目录没有`market_kline_daily_sh000001`，也没有U30 cross-board输出。当前U14实时快照不等于上证指数日K；不能让U30将其当成独立价格窗口验证。
- U13最近有效回执为`u13_fund_flow-20261231123735-aae95f`，仍partial：51 symbols、历史覆盖43、完整3/5/10/20日窗口各28；行业板块覆盖0、full source timestamp 0、cross-source sign checked 0。
- 13:18 watchdog Run `52907522406`为workflow_dispatch/skipped/receipts=[]，没有刷新U13/U14。
- **结论**：本PR只提供离线规范化、比较与未来单次授权探针代码；不接入生产U14、不写facts/runtime-data、不运行在线探针。Sina/Tencent端点权利仍`NOT_VERIFIED`，五指数日K与PIT仍UNKNOWN。


## 2.7 最新main与runtime-data只读回读（2026-12-31 18:47 +08）

- 当前main基线：`7ffebd12e8dc69e0ea93a7625527db7f3eb3232b`（PR #501 merge；PR #500为此前docs-sync）；本研究分支仅加入离线helper、测试和资格审计，不接入生产U14。
- 最新U14生产回执仍以Run `52938031925`（17:16:20–17:20:53 +08）为准：status=success、symbols=5586、date_basis=cross_source_sampled、source_timestamp=missing、date_verification_status=verified、written=0。
- 同一组消费的`market_kline_daily`事实采集于16:29:51，source_timestamp仍missing、quality_status=partial；个股K线样本quality_status=ok但source_timestamp也missing。没有证据表明五指数独立历史日K已接入；`market_all`快照不能替代五指数日K。
- 2026-12-31 18:56时尚无PR #499/PR #501合并后的新自然schedule运行回执；因此run-name Cron API呈现、自然watchdog组识别及业务组最终完成状态仍待下一自然运行回读。
- Sina/Tencent endpoint-specific rights仍`NOT_VERIFIED`；不运行probe、不存储raw response、不写生产facts/runtime-data、不改变U14 collector/cron/评分/通知/U08。离线normalizer/coverage/comparator只提供未来审查的纯函数工具，不构成生产准入。

## 2.8 prior observation不得跨knowledge_mode提升PIT（2026-12-31）

- `attach_index_observation_metadata`只允许复用与当前`knowledge_mode`一致且`pit_eligible`符合该模式的prior observation。
- `public_history_reconstruction`或缺失mode的历史记录不能在后续system-collected调用中沿用first_observed_at并升级为PIT；新的系统采集从当前真实observed_at建立first observation。
- 回归`test_historical_prior_observation_cannot_be_promoted_to_pit`锁定该边界。此规则不改变供应商许可NOT_VERIFIED，也不证明provider timestamp存在。


## 2.9 清洁主线离线工具合并回执（2026-12-31 18:56 +08）

- PR #501最终HEAD `0532dfa585accf297c3d083202cda5106918dec5`，28 ahead / 0 behind，merge `7ffebd12e8dc69e0ea93a7625527db7f3eb3232b`。
- U28/U27安全各2963 tests / OK；fingerprint 6 tests / OK；freshness 28 ahead / 0 behind、reasons=[]；manifest 29/0/2。
- 额外静态复核修复prior observation跨knowledge_mode污染PIT：历史重建或未知legacy prior不会被提升为system-collected PIT；新增回归通过。
- 本PR没有移植在线probe脚本/工作流，也没有在线请求或生产事实写入。Sina/Tencent endpoint-specific rights、真实五指数覆盖、provider publication timestamp及PIT资格继续NOT_VERIFIED/UNKNOWN。

## 2.10 BaoStock五指数在线探针的push触发历史（2026-12-31补记）

- 完整分支Actions历史发现Run `52728826361` / Job `163192859040`：2026-12-30 18:15 +08，`event=push`，分支`research/u14-baostock-index-kline-probe-20261230-r5`，head `af0aaee8d4158fbc1f4e7856a6e155d142730d8a`。
- BaoStock 0.9.4登录成功并查询五指数：上证/深证/创业板各60条有效唯一日K，首末日期2026-10-08至2026-12-30；科创50返回0行；北证50失败；整体`FAIL_OR_PARTIAL_FIVE_INDEX_COVERAGE`。
- 日志明确`raw_data_persisted=false`、`production_integration=false`，但`rights=underlying_market_data_license_not_verified`且`source_available_at=not_provided_by_this_probe`。因此这是一次真实外部请求和不完整技术样本，不是授权通过、PIT验证或生产数据恢复。
- 根因是该PR工作流把在线probe放入push job，并以`github.event_name == 'push' || ...`绕过`confirm_provider_access`。这违反既有`U14_INDEX_PROVIDER_RIGHTS_GATE_001`。PR #426已收到修复意见，仍Draft；本轮未再次请求、未dispatch/rerun。
- 防复发：push/PR只允许离线测试；在线probe须独立为默认关闭的workflow_dispatch并要求明确确认，同时仍需书面核验endpoint、用途、频率、存储和展示权。新增静态workflow gate与preflight接线，见PR候选。

## 2.11 U14外部探针工作流清单与非空门禁（2027-01-01）

- 对main工作流清单复核，发现u14-qlib-archive-probe.yml和u14-qtrade-sample.yml包含外部下载步骤；其push目标分支gpt/pre-layout-radar-u28-20261223当前不存在，因此记录为休眠/潜在触发入口，而不是当前可触发运行。
- PR #426分支仍包含u14-baostock-index-kline-probe.yml，且该分支引用仍存在；其push触发和push || confirm_provider_access绕过仍是当前需要阻断的入口。
- 原门禁测试仅扫描u14-*-index-kline-probe.yml，在main上匹配0个文件，存在空集合通过的缺陷。修订后要求BaoStock、Qlib archive、QTrade三个明确工作流都存在并逐一满足手动确认门禁。
- 三个在线工作流均限定为workflow_dispatch且confirm_provider_access必填、默认false；push、PR、schedule、workflow_run、repository_dispatch、workflow_call均不得触发在线任务。确认输入仍不能替代书面数据权利核验。
- 本次只改工作流入口、离线静态测试和治理文档；未触发任何在线下载/探针、未写生产facts/runtime-data。
