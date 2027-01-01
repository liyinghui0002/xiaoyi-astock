# U14 零样本跨源OHLC比较误报修复（2026-12-31）

## 问题
`compare_index_kline_ohlc([], [])`在旧实现中返回`match`，但`compared_field_count=0`。这是空样本的逻辑真值陷阱：没有任何字段被比较，却被解释成跨来源一致，会给U30提供虚假的证据通过。

## 修复
- 在`core/index_kline_normalize.py`中把`compared == 0`纳入`incomplete`判定。
- 新增`test_cross_source_ohlc_empty_inputs_are_incomplete_not_match`，锁定空/空输入。
- 更新U14审计契约：必须至少有一个实际OHLC字段比较，才允许`match`。

## 当前主线候选验收（2027-01-02）

- 本次仅将指数身份约束与回归测试移植到当前mainline；不改U14 collector、provider、调度、评分或U30消费者。
- 两个来源必须各自只包含一个显式指数symbol，且左右symbol一致，才进入日期/OHLC比较；身份缺失/混合返回incomplete，指数不同返回incomparable。
- 真实数据接入、供应商许可、PIT、source_timestamp与生产五指数日K仍未验证；这些非代码依赖暂缓，不阻塞其他单元或系统主线。
- 精确HEAD CI待运行；旧PR #553基于已分叉旧main，保留为历史来源，不重复叠加合并。
