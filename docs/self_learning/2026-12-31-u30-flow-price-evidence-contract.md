# U30 U13/U14资金—价格证据互验与行业资金只读消费（2026-12-31）

- **范围**：只在U30研究入口读取U13已聚合的3/5/10/20交易日资金窗口、U13行业板块资金事实，以及U14个股/上证基准日K事实；不发起新的行情或资金请求，不重算上游资金，不写回上游事实。
- **时间与血缘**：逐窗检查U13输出run_id、rule_version、published_at、完整交易日序列、source_available_at与collected_at；U14 manifest entry的fact_id/fact_version/kind/data_date必须与实际事实一致，且个股和上证基准引用分别保留真实kind。
- **互验条件**：同一as_of；U13窗口N个交易日必须严格对应U14 N+1个收盘日期；统一交易日历逐日闭合；价格超额收益必须满足个股收益减基准收益的算术关系。任一缺失或错配均输出insufficient_evidence，不拼接、不补造。
- **行业资金条件**：只接纳同日、quality_status=ok、唯一板块行、CNY金额、明确供应商flow_definition，以及first_observed/source_available/collected时间顺序完整的事实；无事实或时间证据不足保持UNKNOWN。
- **结果语义**：资金方向与绝对/相对价格表现只作同周期描述性对照，输出concordant/divergent/mixed/partial_concordance/neutral等标签；不做因果归因、不评分、不排名、不产生买卖信号。
- **PIT边界**：U14历史K线采用公开历史重建和保守EOD可用时间代理，U13供应商订单规模分类资金是估算口径；所有互验结果pit_eligible=false，不能作为严格PIT或生产准入证明。
- **负向回归**：覆盖窗口日期不一致、缺失/错配manifest身份、缺少source timestamp、首观察时间缺失、非法/非CNY金额、错误事实kind、日历未知、基准事实缺失、超额收益算术不一致，以及无可比窗口时不得输出确认结论。
- **运行边界**：U30仍未注册、未调度、未生产运行；真实U13行业资金与U14上证基准日K恢复需独立自然数据回执验证。