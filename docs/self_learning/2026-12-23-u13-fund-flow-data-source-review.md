# U13历史资金流数据源能力审计（2026-12-23）

## 目标

为四只龙头历史回放补齐逐交易日资金序列，计算3/5/10/20交易日净流入金额、净额占成交额比例、正负天数与方向持续性。此文档只记录接口能力与约束，不代表已接入授权账户或已下载完整历史数据。

## 数据源候选与边界

| 来源 | 已核验能力 | 限制/使用规则 | 当前结论 |
|---|---|---|---|
| 东方财富经AKShare `stock_individual_fund_flow` | 个股日频资金流，主力/超大单/大单/中单/小单净额与净占比 | 当前文档说明单次近100个交易日；不能单次覆盖一年，接口字段/口径可能变化 | 可作为短窗口补充与交叉核验，不能单独承担四票一年期全历史 |
| 同花顺iFinD `get_money_flow_step` | 历史资金流，支持1d/30m/5m，start_date/end_date | 需要相应iFinD账号/权限；不同板块大单分类阈值不同，不能跨市场直接比较 | 若已有授权，优先评估批量历史回填；当前未调用、未确认账户授权 |
| 同花顺Fuyao资金流接口说明 | 文档描述日级和1分钟历史序列，时间窗日频最长一年 | 官方文档明确标注该接口仅供同花顺AI客户端，暂未开放端外调用 | 不作为本仓库可直接调用的API，不绕过端内权限 |
| 上交所官方历史行情产品 | Level-1日K/分钟K；Level-2快照、逐笔成交/委托和K线 | 是历史行情原始数据产品，不直接提供“主力资金”身份分类；Level-2产品需按官方渠道确认采购/授权 | 可用于核对行情、成交与委托；若自行估算主动买卖/大单，必须标记模型口径 |
| 龙虎榜公开披露 | 上榜日营业部买卖席位明细、净额 | 只覆盖触发披露条件的上榜证券和披露席位，不是全市场完整资金流 | 独立事件证据，不得填补未上榜交易日的资金流序列 |

## U13滚动窗口计算契约

输入每个交易日一条记录，至少包含：

- `symbol`、`data_date`；
- `source_available_at`：该日数据对外可用时间；
- `collected_at`：小艺实际采集归档时间；
- `net_amount`：选定供应商口径的净流入金额；
- `turnover_amount`：同口径成交额分母；
- `vendor`、`field_definition`、`unit`、`source_url`、`raw_hash`。

窗口指标：
- 净额 = 窗口内每日净额求和；
- 净额占成交额比例 = 窗口净额之和 / 窗口成交额之和 × 100%，不能简单平均每日百分比；
- 同时报告正净流入日、负净流入日、零值日数量和方向；
- 3/5/10/20窗口必须分别有完整的N个交易日；缺一天即返回 `insufficient_data`，不得用0补齐；
- 同一窗口内不得混合供应商、单位、字段定义或分类阈值；若需要多源比较，分别计算并列展示。

## 已实现的研究代码

- `units/u13_fund_flow_windows.py`：只属于U13的滚动窗口纯函数；不修改现有U13生产排序、参数或调度。
- 默认模式 `system_collected_by_asof`：要求公开时间与系统采集时间都不晚于as_of。
- `public_history_reconstruction`模式：允许使用事后收集的历史公开记录，但结果明确标为公共信息重建，不能证明系统当时已采集/消费。
- 缺历史天数输出UNKNOWN/insufficient_data，不用0填补。
- `tests/test_u13_fund_flow_windows.py`覆盖3/5/10/20窗口、缺失数据、事后采集隔离和盘中as_of过滤。

## 当前未完成

- 尚未获得四只股票目标年份的完整逐日供应商资金原始记录。
- 尚未确认小艺项目可用的iFinD/同花顺授权账号或数据采购权限。
- 尚未形成统一供应商口径的完整3/5/10/20日序列。
- 目前证据包仍是点状观察，不能据此判断早期持续吸筹或资金连续性。

## 来源文档

- AKShare接口说明（近100交易日）：https://github.com/winterswang/akshare_docs/blob/main/apis/stock_individual_fund_flow.txt
- 同花顺iFinD历史资金接口说明：https://quant.10jqka.com.cn/view/help/4
- 同花顺Fuyao资金接口权限说明：https://fuyao.aicubes.cn/docs/api-reference/capital-flow/
- 上交所历史数据接口说明：https://www.sseinfo.com/services/assortment/market/hqywwd/wdzsjk/c/10800481/files/43b75567ae224148bd576acf11d30bd3.pdf
- 证券时报大众交通2024-07-19资金与龙虎榜：https://www.stcn.com/article/detail/1263882.html
- 证券时报大众交通2024-07-25资金与龙虎榜：https://www.stcn.com/article/detail/1269214.html


## 2026-12-24补充：VWAP单位不确定性与异常值保护

- 当日runtime-data U13的price_vs_vwap_pct出现9974.03、10175.3。不能把这些极端值解释成真实资金/价格偏离。
- 现有分时计算按cum_volume×100将成交量从“手”换算为股，但上游字段对所有证券的单位一致性尚未由本项目原始样本充分证明。
- PR #63候选新增_validate_price_vs_vwap：价格、累计成交额、累计成交量必须为有限正数；在当前单位假设下，偏离绝对值超过50%即标记proxy_outlier并返回None；coverage记录异常计数，evidence保留单位假设/阈值。
- 该护栏只负责拒绝明显失真的代理值，不会自动猜测或改写源单位；缺少可验证单位时保持UNKNOWN。4项新增回归测试待PR精确HEAD CI确认。


## D4 VWAP代理异常值护栏精确HEAD回执
- PR #63 HEAD `feb609d51e7d80af38d3e3cf6ddc76e82ae47b4e` Run `51577189054` / Job `159410008785` SUCCESS，75 tests OK。
- 对价格/成交额/成交量做有限正值校验；绝对偏离超过50%标记proxy_outlier并返回UNKNOWN，不猜测或自动纠正成交量单位。
- 代码测试通过不代表供应商单位、长期可用性或生产覆盖已验收。
