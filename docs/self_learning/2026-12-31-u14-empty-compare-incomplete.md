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
