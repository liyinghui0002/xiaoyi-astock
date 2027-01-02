# U13/U14综合状态审查与下一步（2027-01-02）

- **代码基线**：xiaoyi-astock/main `3822550a39805064c98ed1d8856257adc2b59637`。
- **运行数据基线**：最新数据日2026-12-31；U13最新23:44 watchdog/afterhours-replay Run `52993070238`（unit run `u13_fund_flow-20261231234430-1c0476`），较早23:15 afterhours Run `52988526245`；U19 intraday Run `52938031925`；U14输出 `u14_market_feed-20261231231400-550292`。
- **范围**：复核U13资金序列/分母/来源时间/因子现状、U14行情配合、U19板块快照传输根因；不改评分公式、权重、阈值、调度或生产事实。

## 一、先解决阻塞项

### 1. U13 3/5/10/20日序列不是“从未构造”

最新U13 23:44 watchdog/afterhours-replay回执（Run `52993070238`）显示：

- 49个历史资金目标，48个有历史记录，1个未覆盖；历史事实10322条，交易日历预期61日。
- 3/5/10/20日每个周期的完整窗口均为28/49。较早23:15 afterhours Run `52988526245`为23/49；到23:44 watchdog Run `52993070238`增加到28/49。窗口聚合器已按交易日历构造严格窗口；缺日不补零，日历不可用时保持UNKNOWN。
- 公开Top10活动样本的逐股结构为：4个Eastmoney净额窗口完整；3个Sina记录有完整天数但`amount_unit=provider_native_unverified`，因此窗口状态`unit_unverified`；2个只有19/20个交易日；1个没有可用历史。
- 两个19/20样本的确切缺失交易日未在公开active payload中透出；全49目标的逐股状态分布也未在当前summary中完整公开。不得将Top10样本分布外推为全49。
- 每轮最多尝试5个资金历史目标；最新afterhours回执`fund_flow_fetch_attempted=5`、`fund_flow_priority_targets=10`、`fund_flow_priority_covered=10`、本轮priority fetched=1。先保留现有轮转/预算，等路径恢复后的自然回执再决定是否需要补回策略。

### 2. 时间证据与供应商口径

- 最新U13 23:44回执的时间证据计数：full timestamp=0、date-only=6600、unclassified=3722；较早23:15回执为date-only=6360、unclassified=3962。日期型来源的`source_available_at`不是供应商完整发布时间；采集时间只形成首次观察边界，不得伪造发布时刻。
- 同源内部一致性检查7442条、mismatch=0，主要是供应商内部净额字段关系核验；它不是独立来源对账。
- 跨源符号核验为0条。不能因东财/新浪都能返回记录就认定两者定义、单位、独立性相同。

### 3. 成交额分母继续UNKNOWN

- Eastmoney适配器把日级响应中的f64映射为`turnover_amount`，但本项目没有供应商正式字段定义。第三方映射只能作为线索；现有AkShare解析器虽请求f51-f65，但实际只解析到f63，不能据此证明f64定义。
- `units/u13_fund_flow_windows.py`要求显式`turnover_amount_unit=CNY`、受信`turnover_amount_unit_evidence`，并由代码级`VERIFIED_TURNOVER_UNIT_EVIDENCE_IDS`登记；该登记表当前为空。
- 净额的`amount_unit=CNY`不等于成交额分母的单位证明。当前Top10样本10/10分母不可用；4个净额窗口完整的Eastmoney样本也全部`turnover_missing_days=窗口天数`，`net_pct_of_turnover`为空。
- 下一步只能是取得正式字段定义/使用授权，或开展同股票、同交易日的Eastmoney f64与U14独立成交额字段对账；必须同时记录来源时间、单位、误差分布、样本范围和PIT限制。对账结果先作为研究证据，不自动登记或晋升生产分母。

### 4. provider_transport：路径问题已修复到main，实时恢复未验

- 2026-12-31 U19 Run `52938031925`：`provider_transport`，失败URL为push2标准`/api/qt/clist/get`，快照0行、行业查询失败10。
- 同日U13 Run `52988526245`：`sector_fetch_status=board_list_failed`、`sector_snapshot_failure_category=provider_transport`、本轮行业查询失败2。
- 静态回读确认U13/U19的push2板块列表和个股行业查询都经`fetch_json -> core.httputil.fetch -> _throttle`，统一节流`MIN_INTERVAL=0.12`已存在且实际使用；这些调用的重试次数有界。根因不是“没有限速函数”，而是push2路径仍用标准`/api/qt/...`。
- PR #588已合并：push2 `clist/get`与`stock/get`切换到`/webguest/api/qt/...`；push2his `fflow/daykline/get`保持标准路径，不把`/webguest`错套到无该路由的主机。
- PR #589已合并：新增workflow_dispatch-only、明确勾选确认、contents:read的两路只读探测（一个5行板块页 + 一个个股行业查询）。本轮没有dispatch；因此当前GitHub Runner网络可达性和U13/U19生产自然恢复仍未验证。

## 二、U14配合边界

- 最新U14 `market_all`：5586条、reported count 5586、reconciliation gap=0、source=sina_rank、quality=ok；但`source_timestamp=missing`，`data_date`按采集日标注。数量对账成功不代表源时间完整。
- U14 `indexes`快照有`source_timestamp=2026-12-31 15:35:58`；这只是指数快照，不代表指数历史日K完整PIT。
- U14 `market_kline_daily`为partial，source=sina_kline，`source_timestamp=missing`。U13资金记录同样主要为date-only/首次观察时间；不能仅凭两边`data_date=2026-12-31`宣称是同一源时间截面。
- U14当前可选分钟适配器是Tencent minute OHLCV，默认关闭、最多监控少量股票、source timestamp缺失且PIT=false；它不是分钟主动资金流，也不是五档盘口。

## 三、现有因子能力盘点：不重复开发

当前`units/u13_fund_flow_windows.py`已经输出：

- 每日净额方向序列、正/负/平日比例；
- 最长/连续正负天数；
- 净额线性斜率；
- 前后半窗均值位移`momentum_shift`（有噪声带，属于描述统计，不是收益预测）；
- 3/5/10/20日两两方向`horizon_alignment`，可区分同向与分歧。

因此“方向共振、加速度/强弱变化、周期分歧”的基础描述层已存在，不应另建一套同义因子。当前仍缺：

1. 市场/板块层净流入为正比例、净流出集中度、资金分布离散度；这些需要稳定的全板块快照/历史、完整覆盖和PIT成员关系，当前板块列表抓取失败且动态分页覆盖未验证。
2. 来源相关性/独立性折扣；当前跨源符号核验0条，供应商定义/独立性未认证，暂时不能用Kish有效证据数给“多个来源”计票。
3. 分钟级主动资金流；当前没有可验证的分钟资金流生产适配器。不得把Tencent分钟OHLCV量价变化包装成主动资金流。
4. 10/20日进入U13态度分类的权重或作用方式；现有`core.fund_attitude.classify_fund_attitude`主要使用3/5日净额，10/20日可作并列上下文研究，但变更分类/评分前需独立回测和样本外验证。

用户引用的研报年化收益、回撤和rankIC数字只作为研究假设，不直接转成小艺权重或效果承诺；必须在本系统数据定义、股票池、交易成本和样本外切分上重验。

## 四、后续优先级

| 优先级 | 工作 | 完成条件 |
|---|---|---|
| P0 | 手动执行PR #589两路只读探测 | workflow勾选确认后，分别返回板块行和个股行业名；保留Run/Job/时间；不写runtime-data |
| P0 | 修复后自然运行回读 | 下一交易日U13 afterhours与U19 intraday回执确认snapshot rows>0、industry lookup failures下降/为0；至少多轮稳定，不把一次探测当生产恢复 |
| P0 | 49个U13目标逐股窗口缺口诊断 | 对每只股票/每个周期区分缺失交易日、零历史、混合供应商、单位未验证、时间证据不足；不扩大采集预算直到证据支持 |
| P1 | 成交额分母字段/单位与权限核验 | 正式定义或独立同股同日对账；源时间/单位/误差/授权清楚后才可提名证据ID；默认UNKNOWN保持 |
| P1 | U14时间与跨源一致性 | 行情成交额、U13资金日记录、指数基准按股票/日期/源时间对齐；缺时间仍标UNKNOWN，不伪造 |
| P2 | 市场结构因子 | 在全板块快照与历史成员PIT可用后，研究正流入比例、净流出集中度、离散度，独立评估增量信息 |
| P2 | 分钟主动资金流 | 单独核实endpoint、字段定义、频率/限流、许可、source_available_at与U14分钟覆盖；不与分钟OHLCV混同 |
| P3 | 相关性折扣与有效证据数 | 先有可认证的独立供应商/数据血缘，再研究相关性矩阵与有效证据数；未认证来源不得重复计票 |

## 五、代码复用/旧分支处理

- 当前main的U13窗口聚合器（423行）已包含严格交易日、重复日期、provider contract、单位门禁、可信分母登记、时间证据层级和方向/斜率/位移输出；旧PR #34中的116行窗口版本缺少这些后续保护，不整支合并。
- 当前main的PIT engine、ReplayContext和Xiaoyi adapter已有比旧PR #38更严格的EvidenceRecord、availability_basis、source fixture、invalid ledger fail-closed和锁保护；旧PR #38不整支合并，不覆盖main当前实现。
- 本次不新建U13因子层、不改U13/U14评分、不更改采集频率/预算、cron、Secret、Runner、注册或调度。

## 六、验收状态

- PR #588：精确HEAD `a4f443bf3e3a54f5cd872f42d0a2c92203a42787`，U28 Run `53258600285`，3377 tests / OK；manifest 29/0/2；Freshness `53258600191` success。
- PR #589：精确HEAD `ef221fb464f9bb6b1a5ba945a8d572070b3b0fcb`，U28 Run `53259375095`，3378 tests / OK；manifest 29/0/2；Error fingerprint Run `53259375010` success（73 entries / 73 unique IDs / 91 headings）；Freshness `53259375008` success。
- PR #589手动workflow未dispatch；没有当前实时端点探测Run，没有post-fix自然U13/U19生产回执。
- 本次审查与代码/文档改动均未写runtime-data、未更改生产配置或策略。

