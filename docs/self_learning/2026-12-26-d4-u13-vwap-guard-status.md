# 豆包MainAgent D4 / U13 VWAP代理异常护栏（2026-12-26）

## 全盘核查
- D4原始问题是U13出现price_vs_vwap_pct约9974%/10175%的极端值；这不是有效的排序增强信号。
- 当前main `units/u13_fund_flow.py::_validated_price_vs_vwap()`已检查输入可转float、有限且为正；按Tencent累计成交量“手×100”假设计算VWAP；VWAP有限且为正；绝对偏离超过50%时返回`(None, "proxy_outlier")`。
- 输出将minute_status、vwap_unit_assumption、vwap_outlier_threshold_pct和minute_proxy_outlier计数留痕；偏离异常不进入price_vs_vwap_pct增强排序。

## 合并与测试证据
- PR #78已合并，merge `57c056cda7832fe6fb3a9f54957cc0026d727194`。
- 精确功能HEAD `3e75ccf90d8db7a9033fd8e1e96fe61716fa6824`；Run `51784810160` / Job `160092388989` SUCCESS，128 tests / OK。
- 日志实际执行通过5项VWAP测试：合理手数、Tencent单样本、单位错配离群、非有限输入、零/负输入。

## 验收边界
- D4“极端VWAP代理值不得进入排序增强”已在main闭合，不再重复开发。
- Tencent累计成交量手数×100仍为来源契约假设；一个实测证券样本不能证明所有市场/板块/供应商一致。未知单位继续UNKNOWN，跨板块源语义另行验证。
- 不把VWAP/成交额代理当真实主力账户净流，不自动修改策略权重或阈值。

## 最新D4状态覆盖｜2026-12-26

- U13 #128最新HEAD `efe9366923f7476addcb8fc17006a711cc37dd38`，PR Run `51944914993` SUCCESS，256 tests / OK；严格as_of格式门禁已覆盖规范日期/完整时间戳及非规范格式负例。
- U13 afterhours #130已刷新到最新#128父线：HEAD `bea6ed6821042a0003db9f1fac0a33732966d393`，#128→#130 compare ahead9/behind0；公共Runner Run `51945911142` / Job `160606721349` SUCCESS，精确SHA校验与完整单测通过。仍Open/未合并。
- U13板块适配器 #131 HEAD `a1bf52a5af5fe1e019be752b39858330460d25b3`，PR Run `51943740399` SUCCESS，255 tests / OK；分页total漂移、BK名称冲突、参数类型fail-closed已覆盖。真实source_available_at仍UNKNOWN，真实API连通/全板块覆盖/生产接线未验证，故保持隔离候选。
- 供应商订单分类仍是估算，不可描述为交易所真实主力资金；未接线前不得改变U13生产评分。

## B3市场广度隔离候选补充｜2026-12-26

PR #144 HEAD `0d5709ec0474dd00e33b6d5bb3d2b9c981dca097`已通过Native PR Run `51947284266`及公共Runner Run `51947294160` / Job `160611022781`。适配器使用Sina快照/板块统计与Eastmoney近期涨停、跌停、炸板池；只输出代码重叠诊断，不把池计数与快照阈值代理当成同义指标。data缺失不记0，qdate仅诊断，source_available_at未知，顶层source_timestamp固定missing。参数默认false，不增加生产调用。B3仍partial：缺少第二独立同语义源、ST/停牌/上市退市、完整历史与盘中源时间。

## B2分钟历史候选补充｜2026-12-26

PR #144最新HEAD `480049d66ecb4b6a25844ffb369b232ced4a4eda`，Native PR Run `51947689464`与公共Runner Run `51947722112` / Job `160612352955`均SUCCESS。U14新增可选Tencent分钟采集器，最多10只配置监控/按成交额排序股票；累计量额只计算观察到的delta，首条baseline缺失与counter reset均显式标记。源未提供可验证交易日期，故source_available_at/source_timestamp均missing，date_basis=context_date_unverified，单位provider_native_unverified；事实保持partial。默认关闭；rolling retention/index、真实源时间与生产接线仍未完成。

## B2/B3最终状态补充｜2026-12-26

PR #144 HEAD `aca1e924d436373c65f998a43a687cdf2330f68f`，Native PR Run `51948232747`及公共Runner Run `51948248257` / Job `160614030305` SUCCESS。B2新增20-date rolling reference index（只裁剪索引，不物理删除旧fact），分钟源日期仍unverified、source_timestamp missing、成交量/额单位provider_native_unverified。B3广度与Eastmoney近期池可产出诊断事实，但source_available_at缺失、ST/停牌/上市退市unknown、缺第二独立同语义源。两个开关默认false，整体partial，不接生产评分。

## U13可用时间与THS多周期快照增量｜2026-12-26

- PR #130 HEAD `711ef0dcbfb22a65615fa6d08c5976ce65e16403`，公共Runner Run `51957123632` / Job `160641864568` SUCCESS，44项专项/264项全仓测试。供应商只有date-only时保留原始provider字段，将source_available_at设置为首次成功采集时间上界；不声称供应商实际发布时间；历史回放仍按collected_at截止。
- PR #131 THS适配器支持即时/3/5/10/20日行业与概念榜单；实时探针已返回行业90行、概念387行，各周期均有数据。净额单位保留CNY_100M并换算CNY；data_date/source_available_at缺失、pit_eligible=false，只能作为当前快照诊断，不能进入历史窗口。
- Eastmoney板块字典连续3次HTTP 502，未形成同日跨源一致率；THS与Eastmoney资金口径不等价，不合并、不相加。

## A3连续性与A1时间可用性回执｜2026-12-26

- PR #130代码HEAD `ea23ffc2cd94742b900ebe38dee053288427d483`，公共Runner `51961035055` / Job `160654120299` SUCCESS：48专项、268全仓测试。
- 3/5/10/20日窗口现在要求expected_trading_days；中间缺日即insufficient_data，日历未知即calendar_unavailable，不用最后N条记录凑窗口。
- 输出正/负/平日比例、最长正/负连续天数、尾部连续天数、净方向尾部连续天数和每日方向序列。
- date-only provider availability以系统首次成功采集时间作为可用时间上界；provider实际发布时间仍unknown。