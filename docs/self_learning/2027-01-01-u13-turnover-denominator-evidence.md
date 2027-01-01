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


## E-177｜逐日资金窗口保留时间证据层级（2027-01-01）

### 发现
U13底层 `fund_flow_daily` 已按 `U13_FUND_FACT_QUALITY_001` 记录 `first_observed_at`、`time_evidence_tier`、可得性上下界和供应商原始时间。但窗口的 `daily_direction_sequence` 只投影 `data_date`、方向、`source_available_at` 与 `collected_at`，下游仅凭序列无法区分供应商完整发布时间与系统首次观察上界。

### 修复
- 逐日序列新增透传 `first_observed_at`、`time_evidence_tier`、`availability_lower_bound`、`availability_upper_bound`、`provider_reported_available_at`、`availability_basis`。
- 字段只从对应原始日记录复制；旧记录缺字段时保持null，不根据现有时间字段推断证据等级或伪造供应商发布时间。
- 增加完整证据透传测试和legacy缺字段不推断测试；更新质量契约和契约守卫。
- 不改窗口完整性、净额/方向、评分、来源适配器、采集时间构造、调度或生产facts/runtime-data。

### 验收边界
此改动仅提高窗口输出的逐日可追溯性，不代表历史记录全部具有完整时间证据。真实覆盖仍需下一次自然U13运行回读，并按四种时间证据tier分别统计；不发在线探针、不写生产数据。


## E-178｜U13资金源端官方服务条款核验（2027-01-01）

- 新浪财经官方用户协议（2025-09-17生效）第2.5条涉及事先书面授权，第2.7条列明个人、不可转让、非独占、非商业使用权；没有直接列明本项目资金流历史JSON endpoint及自动化频率、长期存储、GitHub日志/Artifacts、派生计算/再分发的许可范围。
- 东方财富官方通用服务条款第14条涉及服务内容所有权和复制/再造限制，第20条明确行情信息再传播需交易所书面同意；未逐项说明本项目push2his资金流接口自动化、内部存储/计算和日志/Artifacts范围。
- 因此只可得出具体endpoint/用途授权仍为NOT_VERIFIED；不能把条款过度扩张成“所有内部计算禁止”，也不能因端点可访问而推定许可。
- 官方原文：https://finance.sina.cn/app/SFAuser.shtml；https://corp.eastmoney.com/fuwutiaokuan.html。
- 不发起在线请求、不扩大采集、不写runtime-data；授权问题留在统一provider-rights治理任务评估，不另建U13平行门禁。


## 2027-01-02｜分母证据从“非空字符串”升级为受信登记ID

- 复核发现：仅检查 `turnover_amount_unit_evidence` 非空，仍允许调用方用自报标签把分母提升为CNY；这不构成可验证的证据链。
- 聚合器新增 `verified_turnover_unit_evidence_ids` 显式受信ID集合，默认空集合；只有调用方传入已审核登记ID且单位为CNY时才可纳入分母。
- 生产调用不提供受信ID，因此当前生产分母仍保持UNKNOWN；测试专用 `fixture_verified_cny` 只由测试包装器显式放行，并新增默认空allowlist拒绝自报字符串回归。
- 该改动不改变净额、方向、窗口完整性或评分；分母证据缺失只使比例不可用，不阻断净额窗口。
- 未来正式证据登记仍需权威字段定义或独立同股同日对账，且由独立审核后登记；本PR不声称供应商单位已验证。
