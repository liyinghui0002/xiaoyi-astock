# U13 资金事实质量契约（时间证据分层 · 历史窗口 · 多源校验 · 板块联动）

**规则**：`U13_FUND_FACT_QUALITY_001`
**日期**：2026-12-30（第九十二段）
**适用单元**：`u13_fund_flow`（`units/u13_fund_flow.py`、`units/u13_fund_flow_windows.py`）
**目的**：把 U13 资金事实里长期以单一 `UNKNOWN` 表达的四处质量问题——时间证据、历史窗口、多源校验、板块联动——改成**分层、可复核、有界、fail-closed** 的确定字段；不改评分、不改净额、不为填空补造数据。

---

## 一、先对账再动手（既有能力，不重造）

| 既有能力 | 位置 | 本段如何处理 |
|---|---|---|
| 3/5/10/20 交易日完整窗口、缺日不补零、混合口径拒绝 | `units/u13_fund_flow_windows.py` | 保留，只**新增**窗口质量字段与跨窗口方向一致性 |
| `source_available_at` / `collected_at` 严格时序、date-only 保守当日 23:59 | `aggregate_fund_flow_windows` | 保留；date-only 的源侧证据改由 U13 写入时显式分层 |
| 东财日级优先 + 新浪大/超大单历史回退 | `units/u13_fund_flow.py` | 保留，只新增内部一致性与切换记录 |
| `sina_moneyflow_rank` 当日榜单单作旁证 | `units/u13_fund_flow.py` | 保留；新增「同股当日符号一致性」校验，只比符号 |
| 行业板块日级资金历史与个股行业映射读取器 | `core/sector_fund_flow.py` | **复用**，由 U13 轮转落成公共事实并做联动标注 |
| 板块-态度呼应语义 | `core/fund_attitude.py` | 复用于最新交易日联动，不新造第二套分类 |
| 时间证据字段白名单 | `ci/snapshot.py`、`ci/governance_summary.py` | 新标量同段登记，防回执静默丢弃 |
| `optional_facts` 声明与漂移审计 | `tests/test_optional_facts.py`、`ci/unit_health_dashboard.py` | U13 声明新增可选事实 `sector_fund_flow_industry_daily` |

**不重造**：第二套资金源、第二套窗口聚合、第二套板块 taxonomy、第二套证据等级、中央门禁。

---

## 二、时间证据分层（UNKNOWN → 明确 tier + 上下界）

### 2.1 三个 tier（写入每行资金记录）

| `time_evidence_tier` | 何时 | `availability_lower_bound` | `availability_upper_bound` |
|---|---|---|---|
| `provider_full_timestamp` | 源给完整时刻（≥19 位 ISO） | 该时刻（上海时区归一） | 同左 |
| `provider_date_only` | 源只给交易日（东财/新浪日级接口的现状） | `data_date` 当天的 `15:00:00+08:00`（交易所收盘） | `first_observed_at` |
| `observed_only` | 源没有任何可用时间（如板块日级接口） | `first_observed_at` | `first_observed_at` |

- 既有字段 `source_time_quality`、`availability_basis`、`provider_reported_available_at` **语义与取值不变**，新 tier 与它们并存。
- 日级源只有 `trade_date` 时，**不**伪造发布时刻；下界用收盘、上界用首次观察，区间显式可复核。
- 若 `provider_reported_available_at` 的日期与 `data_date` 不一致，不按日期升级，落为 `observed_only`。

### 2.2 首次观察不再被刷新覆盖

- 新字段 `first_observed_at`（该行首次被系统看到的时刻，刷新时取 `min(旧首次观察, 本次)`）、`last_observed_at`（本次刷新时刻）。
- `collected_at` 仍表示**最近一次采集**（新鲜度/`collection_age_seconds` 语义不变）。
- date-only 源的 `source_available_at` 取 `first_observed_at`（最紧的真实可用性上界），不再随每次刷新整体后移。
- `first_observed_at` 必须按 `(symbol, vendor, data_date)` 保留；供应商切换时不得继承另一供应商的首次观察时间。
- 旧记录没有 `first_observed_at` 时，以旧 `collected_at` 作为首次观察继承，不追溯改写历史数值。

### 2.3 交易时段感知的新鲜度（不把未发布误判为过期）

- 期望交易日统一由 `core.calendar.expected_completed_trading_days(as_of)` 计算：日期-only 截面不包含当日；带时刻截面仅在上海时间达到 15:00 后才包含当日；周末/节假日不期待新增日K/日级资金事实。
- **最新已完成交易日尚未出现在供应商响应中，不自动判为 stale。** 若没有经核验的供应商/端点/交易日发布时间截止点，状态为 `awaiting_source_publication`（UNKNOWN/待源发布），而不是数据源故障或 stale。
- 只有调用方提供已验证的截止点（键为 `<vendor>:<YYYY-MM-DD>` 或通用 `*:<YYYY-MM-DD>`），且上海时间已越过该截止点，才允许把缺少该交易日记录判为 `stale`。不得凭经验猜测 15:30、16:00 或其他发布时间。
- 已有记录仍按 `source_available_at`、`collected_at` 的真实性与先后顺序校验；缺失源时间继续 UNKNOWN，不用采集时间伪造供应商发布时间。
- coverage 的 `freshness_counts.awaiting_source_publication` 单独统计等待源发布数量；不与 `fresh`、`stale`、`failed` 混算。

### 2.3 可观测

- `fund_flow_daily.quality.time_evidence_counts` 四键计数（含 `unclassified` 旧行）。
- `coverage` 标量：`fund_flow_time_evidence_full_timestamp_records`、`..._date_only_records`、`..._observed_only_records`、`..._unclassified_records`。

---

## 三、历史资金窗口质量（只增字段，不改净额）

`aggregate_fund_flow_windows` 的每个 `complete` 窗口新增：

| 字段 | 含义 |
|---|---|
| `window_start_date` / `window_end_date` | 窗口首尾交易日（来自日历期望序列） |
| `net_amount_per_day` | 窗口净额日均（元/交易日） |
| `daily_net_slope` | 净额对交易日序号的最小二乘斜率（元/交易日） |
| `momentum_shift` / `momentum_shift_amount` | 后半段日均 − 前半段日均；位移落在窗口日均绝对净额 5% 带内记 `flat`，否则 `strengthening` / `weakening` |
| `turnover_coverage_ratio` | 成交额可用天数 / 窗口天数（缺成交额仍只让占比为 UNKNOWN，不阻断净额窗口） |

聚合结果顶层新增 `horizon_alignment`：请求窗口两两比较方向（`aligned_net_inflow` / `aligned_net_outflow` / `divergent` / `insufficient`）。

逐日 `daily_direction_sequence` 同时透传每条记录的 `source_available_at`、`collected_at`、`first_observed_at`、`time_evidence_tier`、`availability_lower_bound`、`availability_upper_bound`、`provider_reported_available_at` 与 `availability_basis`。这些字段只从原始日记录逐项复制；旧记录缺失时保持 null，不根据 `source_available_at` 或 `collected_at` 反推 tier/上下界，也不把首次观察时间改写成供应商发布时间。全部是同一批已验记录的描述统计，**不改 `net_amount` / `direction` / `net_pct_of_turnover`**，也不构成收益预测。

---

### 3.1 分子与分母必须分别证明单位

- `amount_unit` 只证明资金净额 `net_amount` 的单位，不能自动证明 `turnover_amount` 的单位。
- 成交额分母必须独立提供 `turnover_amount_unit`；只有明确为 `CNY`、成交额为有限正数，且 `turnover_amount_unit_evidence` 是可信证据登记表明确放行的ID时，才可计算 `net_pct_of_turnover`。任意非空字符串、自报标签、测试fixture名称都不构成可信证据。代码级登记表 `VERIFIED_TURNOVER_UNIT_EVIDENCE_IDS` 默认空集合；只有经过审核的证据ID才允许进入该表。当前登记表为空，因此所有分母比例保持UNKNOWN。生产payload无法通过自报参数扩大该登记表。
- 当前Eastmoney适配器仍按既有映射把接口 `f64` 暴露为旧字段 `turnover_amount`，但本项目没有供应商正式字段定义或独立同日同证券交叉验证证明其语义/单位。第三方资料虽有将其解释为总成交额的映射，维护型解析器也未将 `f64` 纳入已确认字段。本PR遵守既有边界，不改源适配器；只在窗口聚合层要求独立 `turnover_amount_unit=CNY` 与非空单位证据，因此该旧字段在缺少证据时不能进入分母计算。
- Sina历史资金流没有可用成交额分母，必须保持 `turnover_amount=null`、单位未知；不得从新浪行情快照或其他日期/供应商拼接分母。
- 历史旧记录若没有独立分母单位字段或单位证据，即使 `amount_unit=CNY`，也不得回填为已验证分母；净额窗口仍可完整，比例保持UNKNOWN。
- `fixture_verified_cny` 仅用于隔离测试：测试包装器显式提供测试专用allowlist；生产调用不传该ID。未来只有在正式字段定义或独立同股同日对账经审核登记后，才可通过代码审查把对应证据ID加入 `VERIFIED_TURNOVER_UNIT_EVIDENCE_IDS`；不得由业务payload或函数调用参数自行声明受信。
- 分母缺失、单位未知、单位不兼容或无效时，只降级成交额覆盖和比例，不影响已通过独立契约的净额窗口。

### 3.2 来源授权与用途边界（不由字段映射推定）

- 新浪财经官方《新浪财经用户协议》（2025-09-17生效）第2.5条要求对服务进行未授权访问或使用前取得事先书面授权；第2.7条列明个人、不可转让、非独占、非商业的合法使用权。协议没有直接逐项说明本项目调用的历史资金流JSON endpoint、自动化频率、长期缓存、GitHub Actions日志/Artifacts、内部派生计算与公开再分发的具体许可范围，因此这些用途仍为 `NOT_VERIFIED`。官方协议：https://finance.sina.cn/app/SFAuser.shtml。
- 东方财富官方《服务条款》第14条涉及网络服务内容所有权及复制/再造限制；第20条明确行情信息再传播需交易所书面同意。该通用条款未逐项界定本项目调用的 `push2his` 资金流接口、自动化采集、内部存储/计算及GitHub日志/Artifacts的许可边界，故这些用途仍为 `NOT_VERIFIED`。不能把第20条扩大解释为所有内部计算均被禁止，也不能反向推定已获授权。官方条款：https://corp.eastmoney.com/fuwutiaokuan.html。
- AKShare是客户端封装，不授予底层数据的采集、存储、展示或再分发权。第三方字段文档、接口可访问、历史runtime-data存在，均不等于数据使用授权。
- 当前状态只记录已存在历史事实，不证明授权已完成；本次没有发起新在线探针、扩大采集、修改调度或写入runtime-data。U14专用rights gate不代表已覆盖U13；后续由统一治理任务评估扩展既有provider-rights治理入口，不在本PR私自建立第二套门禁。

### 3.3 当前真实数据覆盖（runtime-data回读）

- 事实位置：`runtime-data/data/shared_pool/outputs/u13_fund_flow/latest.json`。
- 发布时间：2026-12-31 23:45:08；Run：`u13_fund_flow-20261231234430-1c0476`；10个监控对象。
- 3/5/10/20日窗口均为：4个净额窗口完整、3个单位未验证、3个数据不足；10/10对象的 `turnover_amount` 均为空，`net_pct_of_turnover` 均为空。
- 净额窗口完整不代表成交额分母完整；不得将这4个完整窗口解释为资金占成交额比例已验证。
- 上述为该次历史runtime-data回读，不代表之后自然运行已恢复。

## 四、多源校验（同源内部 + 跨源符号，只标注不裁决）

1. **同源字段一致性**：东财行三方字段 `main_net`、`large_net`、`super_net` 齐全时校验 `|main_net − (large_net + super_net)| ≤ max(1 元, 1% × |main_net|)`；只计数（`quality.internal_consistency.checked_records / mismatch_records`、coverage `..._mismatch_records`），不改净额、不删行。
2. **跨源符号校验**：同一股票同一交易日，日级净额符号 vs 新浪当日榜单 `net_amount` 符号（`evidence.multi_source_check.status` ∈ `agree` / `disagree` / `flat_comparison` / `unavailable` / `rank_unavailable`）。榜单单位与方法未验证，**只比符号，不相减、不相除、不相加**，`amount_unit_verified=false`、`policy=sign_only_no_arithmetic`。coverage：`fund_flow_cross_source_sign_checked`、`fund_flow_cross_source_sign_disagree`。
3. **供应商切换记录**：同一股票本轮 provider 与上轮不同，写入 `quality.provider_switches`（`from`/`to`）与 coverage `fund_flow_provider_switch_count`。切换会换口径（东财 CNY 估算 vs 新浪原生未验证），窗口数值不可跨源比较，故必须可见。

---

## 五、板块资金联动（由 U13 生产公共事实）

### 5.1 新公共事实

- kind：`sector_fund_flow_industry_daily`（行业，`kind=industry`），payload 为板块日级行，复用 `core/sector_fund_flow.eastmoney_sector_fund_flow_history` 读取器。
- 每板块保留最近 `sector_history_keep_rows`（默认 30）个交易日，便于 3/5/10/20 窗口。
- 时间证据：源无发布时间 → 统一 `observed_only`，`source_available_at = first_observed_at`，并同样保留首次观察。
- quality：`boards_covered`、`boards_known`、`board_code_by_name`（块名→代码）、`board_by_symbol`（股票→块名，来自 `eastmoney_stock_industry_board`）、`next_board_cursor`、`next_symbol_cursor`、`boards_fetched_this_run`、`industry_lookup_failed_this_run`。

### 5.2 请求上限与模式边界（硬约束）

| 参数 | 默认 | 说明 |
|---|---:|---|
| `sector_linkage_enabled` | `true` | 总开关 |
| `sector_history_fetch_limit` | 2 | 每轮最多补 2 个板块日级历史（每块 1 次请求） |
| `sector_history_keep_rows` | 30 | 每板块最多保留 30 行（夹在 5–120） |
| `sector_industry_lookup_limit` | 2 | 每轮最多补 2 只股票的行业映射（每只 1 次请求） |

- 外加 1 次板块列表 `eastmoney_sector_fund_flow_snapshot("industry")`（页码上限 2）用于块名→代码映射，**仅当 `self.mode == "normal"`、非回放且非 `stale_or_nontrading`** 才发起；单测/回放/test 模式**不发任何板块外呼**，只读缓存。
- 任何板块侧失败（超时、分页不全、字段缺失）只把状态降为 `board_list_failed` / `history_failed` / `board_unknown` 等 UNKNOWN，**不影响个股 `fund_flow_daily` 与 3/5/10/20 日窗口**，也不让 U13 失败。

### 5.3 联动输出（每股 `evidence.sector_linkage`）

- `status`：`linked` / `board_unknown` / `board_code_unknown` / `board_history_unavailable`。
- `board_windows`：板块窗口的**紧凑投影**（各 horizon 的 `status` / `net_amount` / `direction` / 首尾日 / `momentum_shift`，无逐日序列）。
- `window_direction_alignment`：逐 horizon `same_direction` / `opposite_direction` / `flat` / `insufficient`。
- `latest_day_alignment`：复用 `fund_attitude.classify_sector_flow_alignment`（与 U19 同一语义层）。
- **只比方向**：板块净额与个股净额是不同范围，绝不相加、不算占比、不把板块净额分摊到个股。

### 5.4 coverage 标量

`sector_linkage_fact_available`、`sector_boards_covered`、`sector_boards_known`、`sector_linkage_annotated`、`sector_linkage_unknown`、`sector_fetch_status`、`sector_snapshot_failure_category`、`sector_boards_fetched_this_run`、`sector_industry_lookup_failed_this_run`。

多源符号校验另提供 `fund_flow_cross_source_sign_checked / agree / disagree / flat`，以及 `rank_unavailable / rank_amount_unknown / daily_amount_unknown` 三类未校验原因计数。没有可匹配的同股记录或任一方净额缺失时只计入对应 UNKNOWN 原因，不计为一致/不一致。

### 5.5 失败原因可观测性

- 板块列表失败只输出有限分类 `provider_transport / snapshot_pagination / snapshot_field / snapshot_response / invalid_argument / unknown`；不把原始异常文本、请求URL或任何凭据写入回执。
- `sector_snapshot_failure_category=not_attempted` 表示该轮未请求；`none` 表示列表成功；其他值是有限失败类别。列表成功后若历史抓取失败，仍由 `sector_fetch_status=history_failed` 表示，不混淆为列表失败。
- 失败分类只用于诊断，不会把板块映射或净额补齐；板块覆盖未成功仍保持 `UNKNOWN`。

---

## 六、硬边界与状态分层

- 不新建第二套资金源/窗口聚合/板块 taxonomy/证据等级/中央门禁；不进入评分、不改任何阈值、不改调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`。
- 不改 `eastmoney_stock_moneyflow` / `sina_stock_moneyflow_history` 的取数口径与上游字段映射；不改接口请求、采集频率、切分与重试策略。仅在窗口聚合层要求分母独立单位/证据，未证实的旧字段不参与比例计算。
- 不 `run_now` / dispatch / rerun / cancel；不追改 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest。
- 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 自然运行回执 / 生产验收**互不冒充**：本契约存在不等于下一次自然 U13 运行已产出非零板块覆盖，也不等于板块窗口已连续可算。
- `provider_date_only` 的上下界是「收盘 ~ 首次观察」的区间证据，不是精确发布时刻；`sign_only` 多源校验是分歧提示，不是对任一源的修正。

---

## 七、接手清单（先读这五条）

1. 先读本页「一、对账表」与 `docs/unit_blueprints/U13-U08-U09-fund-price-chip-research.md`，确认不重造窗口聚合与板块 taxonomy。
2. 看 `fund_flow_daily.quality` 的 `time_evidence_counts`、`internal_consistency`、`provider_switches`，再看 `coverage` 的 `fund_flow_time_evidence_*`、`fund_flow_cross_source_sign_*`、`sector_*`。
3. 板块是**轮转覆盖**：`boards_covered / boards_known` 未满前，`sector_linkage_unknown` 非零是如实状态，不要补 0 或猜行业。
4. 单测/回放/test 模式不发板块外呼是**设计**，不是缺陷；需要验证抓取路径时用 `normal_mode` 打桩测试。
5. 口径变化只能以「新增字段」方式进入；`net_amount`、`direction`、窗口 `status` 的既有判定保持逐字不变。

---

## 八、验证

```bash
python3 ci/xiaoyi_full_mode_preflight.py --root .
python3 -m unittest discover -s tests
python3 tests/test_u13_fund_fact_quality_contract.py -v
```
