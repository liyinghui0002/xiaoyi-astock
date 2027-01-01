# U13 成交额分母单位证据补强（2027-01-01）

## 发现
资金窗口聚合器校验了资金净额的 `amount_unit=CNY`，但此前仅凭数值型 `turnover_amount` 就将其作为成交额分母。净额单位不能证明分母单位；旧记录也可能没有分母单位血缘。

复核进一步发现：当前适配器从Eastmoney资金流接口的 `f64` 位置取值并命名为 `turnover_amount`，但该字段语义尚无供应商正式定义。第三方资料将其解释为总成交额，但维护型AkShare解析器虽请求 `f51-f65`，实际只解析至 `f63`（收盘价、涨跌幅），没有将 `f64` 纳入已确认字段。因此第三方映射不足以证明其语义和单位。

## 修复
- Eastmoney `f64` 仅保留为 `vendor_extra_f64` 原始候选字段；`turnover_amount` 保持null，单位与证据保持UNKNOWN。
- Sina历史资金流没有可用成交额分母，单位保持UNKNOWN。
- 窗口聚合只接受明确为CNY且有非空单位证据、证据在窗口内一致的成交额；旧记录、f64候选、缺失单位、非CNY或证据冲突均不得进入比例计算。
- 净额窗口不被分母缺失阻断；`net_pct_of_turnover` 保持null，另行统计分母单位未验证天数。
- 增加来源映射、f64候选拒绝、单位缺失/不兼容/证据冲突的回归测试。

## 真实数据证据
- runtime-data回读：`u13_fund_flow-20261231234430-1c0476`，发布时间2026-12-31 23:45:08，10个监控对象。
- 3/5/10/20日窗口均为4个净额完整、3个单位未验证、3个数据不足；10/10对象成交额分母为空，资金占成交额比例为空。
- 这证明当前生产数据不能支持分母比例，不证明f64一定不是成交额；在正式定义或独立交叉验证前继续保持UNKNOWN。

## 证据层级与参考
- 第三方f64映射候选（非供应商正式定义）：https://github.com/AdvancingTitans/stock-analysis/blob/main/skills/stock-analysis/references/eastmoney-api.md
- AkShare解析器源码（请求f51-f65，但实际只解析f51-f63）：https://docs.rs/akshare/latest/src/akshare/stock/eastmoney_fund_flow.rs.html

## 验证边界
本次为代码与离线测试候选；未发起外部数据请求、未写runtime-data、未运行生产U13、未改变评分/阈值/调度。字段映射证据不等于供应商书面授权。
