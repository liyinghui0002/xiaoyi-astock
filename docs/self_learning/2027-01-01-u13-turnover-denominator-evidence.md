# U13 成交额分母单位证据补强（2027-01-01）

## 发现
资金窗口聚合器校验了资金净额的 `amount_unit=CNY`，但此前仅凭数值型 `turnover_amount` 就将其作为成交额分母。净额单位不能证明分母单位；旧记录也可能没有分母单位血缘。

进一步复核发现：现有Eastmoney适配器将接口响应中的一个旧字段映射为 `turnover_amount`，但该字段语义和单位没有本项目可回读的供应商正式定义。第三方资料有将它解释为总成交额的映射，但维护型AkShare解析器虽请求 `f51-f65`，实际只解析至 `f63`，不足以作为正式定义。按照AGENTS中的U13既有边界，本PR不修改源适配器和上游字段映射。

## 修复
- 保留Eastmoney/Sina现有源适配器与字段映射，不改变接口请求、采集频率、切分和重试。
- 窗口聚合仅接受显式 `turnover_amount_unit=CNY`、非空 `turnover_amount_unit_evidence` 且窗口内证据一致的成交额。
- 旧记录、缺失单位、非CNY或证据冲突时，净额窗口仍可完整，但成交额、覆盖和 `net_pct_of_turnover` 保持UNKNOWN。
- 新增来源适配器缺少分母单位证据、单位缺失/不兼容/证据冲突的回归测试。
- 未把第三方对f64的解释写成生产字段事实；后续需在权限核验后另行做字段定义和同日同证券双源对账。

## 真实数据证据
- runtime-data回读：`u13_fund_flow-20261231234430-1c0476`，发布时间2026-12-31 23:45:08，10个监控对象。
- 3/5/10/20日窗口均为4个净额完整、3个净额单位未验证、3个数据不足；10/10对象成交额分母为空，资金占成交额比例为空。
- 这证明当前数据不能支持分母比例，不证明旧字段一定不是成交额；在正式定义/独立交叉验证前继续保持UNKNOWN。

## 证据层级与参考
- 第三方f64映射候选（非供应商正式定义）：https://github.com/AdvancingTitans/stock-analysis/blob/main/skills/stock-analysis/references/eastmoney-api.md
- AkShare解析器源码（请求f51-f65，但实际只解析f51-f63）：https://docs.rs/akshare/latest/src/akshare/stock/eastmoney_fund_flow.rs.html

## 验证边界
本次为代码与离线测试候选；未发起外部数据请求、未写runtime-data、未运行生产U13、未改变评分/阈值/调度。字段映射、数据可访问和授权状态分别验收。
