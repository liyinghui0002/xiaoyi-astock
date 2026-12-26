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
