# U13 行业资金失败分类与多源校验缺失原因（2026-12-31）

## 现象与证据

runtime-data 的 2026-12-30 close 回执（Run 52771959657）和 afterhours 回执（Run 52775715847）均报告 `sector_fetch_status=board_list_failed`、`sector_boards_covered=0`、`sector_linkage_annotated=0`。原 U13 catch 仅保留通用状态，丢弃异常分类，无法区分传输、分页、字段或响应失败。两次回执的 `fund_flow_cross_source_sign_checked=0`，但没有记录未校验原因。

## 规则

1. 只把 `classify_sector_flow_failure` 的有限类别写入回执；不写原始异常、URL或凭据。
2. 未尝试、成功、失败必须区分：`not_attempted`、`none`、有限失败类别。
3. 多源校验分别统计无匹配榜单、榜单净额缺失、日级净额缺失；这些都是 UNKNOWN，不是 agree/disagree。
4. 保留现有符号比较逻辑，不做跨源金额运算、不改来源、不补零、不改变窗口。
5. 只有自然运行回执显示板块覆盖和有效交叉符号样本非零，才可评估生产恢复；代码和测试通过不代表数据源恢复。

## 接线

- `units/u13_fund_flow.py` 生成受控诊断标量。
- `ci/snapshot.py` 与 `ci/governance_summary.py` 双白名单登记。
- `tests/test_u13_fund_fact_quality.py` 覆盖行为与双白名单。
- 本文件由 `docs/DOCUMENT_AUTHORITY_INDEX.md`、`PROGRESS.md` 与U13质量契约索引。

## 验证边界

测试只证明诊断字段正确接线，不会触发联网、生产写入或调度。真实失败类别与跨源覆盖仍需下一轮自然U13回执确认。


## CI回归经验补充

本轮新增6个受控coverage标量后，coverage-drift审计测试的硬编码计数未同步（snapshot 136→142、governance 137→143），导致3个只读审计断言失败。修复测试夹具计数，不改审计算法。以后新增coverage字段时，必须同步检查双白名单、U13静态契约守卫与coverage-drift精确计数测试；测试失败不应通过删除字段或弱化审计解决。


同一固定计数还重复出现在 `tests/test_coverage_drift_evidence_tier_contract.py`；必须同步行为测试与契约守卫两处。历史文档中的旧计数应标明历史时间点，不得悄悄改写成当前状态。


行为测试中旧的合并状态 `unavailable` 断言也需要随新分类拆分为 `daily_amount_unknown`；这只是对缺失原因的更精确断言，不改变比较结果。新分类上线前必须同步更新原有正反测试。


## 交易时段感知的新鲜度判定（E-168）

### 根因
交易日历可以确认某交易日已完成，但这不代表每个外部供应商已在同一时刻发布该日资金数据。旧判定把最新已完成交易日缺记录直接判为 `stale`，隐含了未经核验的供应商发布SLA。

### 稳定规则
1. 日期-only as_of 不包含当日；带时刻 as_of 仅在上海时间达到15:00后纳入当日，交易日判断统一使用 `core.calendar.expected_completed_trading_days`。
2. 最新已完成交易日尚未观察到时，默认 `awaiting_source_publication`（UNKNOWN/待源发布）。
3. 只有经过核验的供应商/端点/交易日发布时间截止点，并且当前上海时间越过截止点，才允许判为 `stale`。
4. 缺失供应商发布时间不使用当前时间、收盘时间或采集时间伪造；真实首次观察时间与采集时间继续分离。
5. 周末/节假日不期待新增日级事实；凌晨不把“没有当日新行情”解释为采集故障。

### 接线与验证
- 运行时：`units/u13_fund_flow.py::_fund_flow_freshness_by_symbol`。
- 契约：`docs/U13_FUND_FACT_QUALITY_CONTRACT.md`。
- 行为测试：`tests/test_u13_fund_fact_quality.py` 与 `tests/test_u13_fund_flow.py`。
- 首次CI暴露旧测试夹具的过期断言；修复后精确HEAD `190069abc5c8f684889d2040f628e4c906efc333` Run `52857194881` / Job `163629364400`：2855 tests / OK；Freshness与fingerprint检查均SUCCESS。
- 真实供应商发布时间SLA、自然生产回执仍待验证；本轮没有在线请求或生产写入。


## 供应商切换与首次观察时间血缘（E-169）

- **根因**：旧U13首次观察时间按股票+交易日保存，没有区分vendor。供应商切换后可能把旧来源的首次观察时间带入新来源，错误提前新来源的source_available_at上界。
- **规则**：首次观察按 `(symbol, vendor, data_date)` 隔离；仅同一供应商重复刷新时继承。供应商切换必须以新来源本轮真实采集时间建立first_observed_at；不回填或猜测新来源的历史观察时间。
- **实现**：`units/u13_fund_flow.py` 的 `prior_first_observed` 键增加vendor身份；`docs/U13_FUND_FACT_QUALITY_CONTRACT.md`同步契约。
- **回归**：切源不继承旧供应商首次观察、同源刷新继续保留首次观察；E-168截止点精确相等仍pending。
- **精确HEAD**：`1e3956d08406c7a46d923881de129ddbea1e574d`，Run `52858729402` / Job `163634510202`，2858 tests / OK；Freshness与fingerprint检查SUCCESS。
- **边界**：仅代码、契约与CI；供应商实际发布时间、自然生产PIT和行业资金恢复仍未验证。


### E-169 fingerprint-map CI review

- 首轮文档同步CI发现 E-169 引用的 related fingerprint `provider_switch_semantics` 尚未登记在指纹字典；原始日志明确报 `unknown related fingerprint`，不是U13行为测试失败。
- 已在 `docs/self_learning/fingerprints.md` 登记该类别并重新绑定机器map；后续精确HEAD U28、fingerprint map validator、Freshness均SUCCESS。
- 当前U13候选文档HEAD `a1d00faf2e1ff57a1d8525c1f9da3449962d03c9`：2858 tests / OK；map inventory 80/62，errors blob绑定通过。


## 2026-12-31 清洁主线候选复核与真实运行边界

- **清洁候选**：PR #492从main `6e2b17e9750fbb5cc759ee72e3f08c9e8e772217`建立，HEAD `0597533b19a19e4207f0f4927f8116d6f860b77e`，17 ahead / 0 behind；仅选择性移植U13代码、测试、契约与E-167/E-168/E-169治理记录，没有带入报告/outbox/lock产物。
- **该HEAD CI**：U28 Run `52945851777` / Job `163923123019`：2914 tests / OK，manifest 29/0/2；Core/receipt-lineage Run `52945851841` / Job `163923123631`：2914 tests / OK；fingerprint map Run `52945851713` SUCCESS；freshness Run `52945851631` SUCCESS。后续PROGRESS同步形成新HEAD，需以最终HEAD对应CI为准。
- **最新自然/生产数据回执**：Run `52931518804`（2026-12-31 16:28:54 +08，intraday/afterhours）U13为partial、written=50；records=10202，history covered=47/49，priority covered=10/10；full provider timestamp=0，date-only=6000，unclassified=4202；cross-source sign checked=0；sector boards covered=0、linkage=0、49个UNKNOWN、board_list_failed；3/5/10/20日完整窗口各10只。它不是供应商时间完整或行业资金恢复的证据。
- **解释边界**：PR #492将board_list_failed映射为受控失败类别，并把多源校验缺失原因分开计数；只有合并后的下一次自然U13回执出现该分类及非零行业覆盖/有效符号样本，才可判定诊断链与数据恢复分别达到何种状态。CI不等于provider恢复。

## PR #492合入回执（2026-12-31）

- PR #492已合并main；PR HEAD `f5ae56f0403c1a32cda74b13016dc239ffa0f60b`，merge commit `70eeeaa6e7d776668d87511a3be444086e1fece3`。
- 最终精确HEAD U28 Run `52946123755` / Job `163924032926`：2914 tests / OK；Core/receipt-lineage Run `52946123757` / Job `163924033267`：2914 tests / OK；fingerprint map Run `52946123594` SUCCESS；freshness Run `52946123585` SUCCESS；manifest 29/0/2。
- 合并只涉及U13代码、测试、契约与E-167/E-168/E-169治理记录；没有写入runtime-data或触发生产provider请求。真实数据仍为partial，行业板块覆盖0、多源符号校验0、完整供应商时间0。

## 最新runtime-data复核（Run 52938031925，2026-12-31 17:16–17:20 +08）

U13仍为partial、written=49，fund_flow_records=10202；47/49历史覆盖、优先目标10/10；full provider timestamp=0、date-only=6000、unclassified=4202；内部一致性7562/0 mismatch；provider switch=2；cross-source sign checked=0；sector boards covered=0、linkage=0、49 UNKNOWN、board_list_failed；3/5/10/20日完整窗口各13只。该回执更新了较早16:28快照，但没有改变供应商时间、行业资金和跨源校验的未恢复结论。
