# U14 零样本跨源OHLC比较误报修复（2026-12-31）

## 问题
`compare_index_kline_ohlc([], [])`在旧实现中返回`match`，但`compared_field_count=0`。这是空样本的逻辑真值陷阱：没有任何字段被比较，却被解释成跨来源一致，会给U30提供虚假的证据通过。

## 修复
- 在`core/index_kline_normalize.py`中把`compared == 0`纳入`incomplete`判定。
- 新增`test_cross_source_ohlc_empty_inputs_are_incomplete_not_match`，锁定空/空输入。
- 更新U14审计契约：必须至少有一个实际OHLC字段比较，才允许`match`。

## 验收边界
- 只验证离线比较器逻辑，不代表Sina/Tencent真实样本一致，也不代表供应商许可、数据单位、PIT或多日稳定性。
- 未执行在线探针，未写生产facts/runtime-data，未改U14生产collector、调度、评分、通知或U08。
- 本分支仍以旧main为base，CI通过只证明该候选代码；需要后续在最新main上选择性刷新后重新验证。

## Clean-main selective port status (2026-12-31)

- The offline helper, tests, audit and this learning record were selectively ported from stale PR #485 to clean branch `research/u14-index-normalizer-offline-mainline-20261231-r2`, based on latest main after PR #500. No online probe script or manual probe workflow was ported.
- `U14_INDEX_PROVIDER_RIGHTS_GATE_001` is wired into AGENTS, startup self-check and preflight; endpoint-specific Sina/Tencent permissions remain NOT_VERIFIED.
- E-174 is registered: zero compared OHLC fields must return `incomplete`, never `match`. PR #501 final exact HEAD passed 2963 tests / OK; historical PR #485 result remains stale-base evidence only.
- Latest U14 production receipt remains Run `52938031925`: 5586 symbols, cross_source_sampled, source_timestamp missing, written=0; market_kline_daily quality partial. No production recovery is claimed.

## E-175｜prior observation跨knowledge_mode污染PIT的静态复核

原先prior first_observed_at按data_date直接复用，未核对prior的knowledge_mode/pit_eligible；历史重建记录可能在后续system_collected_by_asof调用中被沿用并标成pit_eligible=true。现仅复用knowledge_mode相同且pit_eligible符合当前模式的prior；历史回补或未知legacy prior会被忽略，当前真实观察时点作为新first_observed_at。回归：`test_historical_prior_observation_cannot_be_promoted_to_pit`。此修复仍是离线工具，不代表真实数据源PIT资格。

## PR #501合入回执（2026-12-31）

- PR #501 final HEAD `0532dfa585accf297c3d083202cda5106918dec5`, 28 ahead / 0 behind; merge commit `7ffebd12e8dc69e0ea93a7625527db7f3eb3232b`.
- U28 Run `52951722641` / Job `163942758984`: 2963 tests / OK; U27 safety Run `52951722653` / Job `163942758167`: 2963 tests / OK; fingerprint Run `52951722720` / Job `163942758622`: 6 tests / OK; freshness Run `52951722818` / Job `163942759251`: SUCCESS, 28 ahead / 0 behind, reasons=[]; manifest 29/0/2.
- E-174 zero-sample incomplete and E-175 prior-mode PIT isolation regressions passed. No provider probe, no runtime-data write, no U14 production collector integration.
- Latest natural U14 receipt remains Run `52938031925`; provider timestamp missing and market_kline_daily partial. Offline helper merge does not qualify provider rights or restore production data.


## E-176｜跨源OHLC比较必须先核对指数身份（2027-01-01）

### 问题
原比较器按日期对齐后直接比较OHLC；若左、右输入来自不同指数，日期和价格数值恰好相同，也可能被误判为跨源一致。日期相同不代表比较对象相同。

### 修复
- 每个来源的所有行都必须包含非空 `symbol`，且单个来源只允许一个指数代码。
- 左右来源的指数代码必须一致；不一致返回 `status=incomparable`、`reason=index_symbol_mismatch`，比较字段数为0。
- 任一来源缺失symbol或混入多个指数，返回 `status=incomplete`、`reason=index_symbol_missing_or_mixed`。
- 只有指数身份一致后才进入日期与OHLC字段比较；不比较成交量/成交额/换手率，不跨源拼接K线。
- 新增异指数、缺失身份、单源混合身份的回归测试。

### 真实数据边界
- runtime-data最新U14输出：2026-12-31 23:15:06；Run `u14_market_feed-20261231231400-550292`。
- `indexes` 事实是 `sina_quotes` 行情快照，source_timestamp为2026-12-31 15:35:58；`market_kline_daily` 是 `sina_kline` 个股日K事实，quality_status=partial、source_timestamp=missing。
- 该次输出不能证明 `sh000001` 上证指数历史日K已接通。指数快照、个股日K不能替代基准指数日K。
- 供应商权利、PIT、五指数日K接入和U30消费兼容继续遵循本项目已有权威审计：`docs/audit/u14-multi-source-index-fallback-qualification.md`；本次不重复创建第二套来源授权或指数基准契约。

### 验收边界
- 本次只改离线比较器与回归测试；不调用Sina/Tencent/BaoStock，不写生产facts/runtime-data，不改U14 collector、调度、评分或U30消费者。
- 初始HEAD的U14专项测试通过；全仓测试仍有3项已存在的墙钟依赖fixture失败。最新文档提交等待Freshness回执；不宣称全量通过或生产接通。
