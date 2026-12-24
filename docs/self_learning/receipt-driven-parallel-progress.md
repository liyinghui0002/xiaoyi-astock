## 经验规则补充：跨workflow复用回执必须核验来源时间

- 消费者（含watchdog）复用生产者回执时，不能只看unit status=success、data_date=今天或覆盖数量；必须同时核验source_timestamp和date_basis。
- 同一事实新鲜度契约应在生产者、消费单元和watchdog三处一致；缺失或collection_date_unverified时应补跑/标UNKNOWN，而不是把事实冒充当日数据。
- 补跑失败不得成为其他单元的硬门禁；补跑只改善数据供给，其他单元仍按自身可用事实独立运行。
