# U14 零样本跨源OHLC比较误报修复（2026-12-31）

## 问题
`compare_index_kline_ohlc([], [])`在旧实现中返回`match`，但`compared_field_count=0`。这是空样本的逻辑真值陷阱：没有任何字段被比较，却被解释成跨来源一致，会给U30提供虚假的证据通过。

## 修复
- 在`core/index_kline_normalize.py`中把`compared == 0`纳入`incomplete`判定。
- 新增`test_cross_source_ohlc_empty_inputs_are_incomplete_not_match`，锁定空/空输入。
- 更新U14审计契约：必须至少有一个实际OHLC字段比较，才允许`match`。

## 验收边界
- 只验证离线比较器逻辑，不代表Sina/Tencent真实样本一致，也不代表供应商许可、数据单位、PIT或多日稳定性。
- 未执行在线探针，未写生产facts/runtime-data，未改U14生产collector、调度、评分、通知或U08。
- 本分支仍以旧main为base，CI通过只证明该候选代码；需要后续在最新main上选择性刷新后重新验证。
