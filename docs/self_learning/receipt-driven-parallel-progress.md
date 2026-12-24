## 经验规则补充：跨workflow复用回执必须核验来源时间

- 消费者（含watchdog）复用生产者回执时，不能只看unit status=success、data_date=今天或覆盖数量；必须同时核验source_timestamp和date_basis。
- 同一事实新鲜度契约应在生产者、消费单元和watchdog三处一致；缺失或collection_date_unverified时应补跑/标UNKNOWN，而不是把事实冒充当日数据。
- 补跑失败不得成为其他单元的硬门禁；补跑只改善数据供给，其他单元仍按自身可用事实独立运行。


## PR #64最新父线同步与测试回执
- 当前父线HEAD `feb609d51e7d80af38d3e3cf6ddc76e82ae47b4e`已作为第二父提交同步到#64；精确HEAD `b42a6e6092a8c3c93481b06c3012995a21c54afd` Run `51585915869` / Job `159439144233`，82 tests OK。
- 回执复用必须核验data_date、source_timestamp、date_basis、status和coverage；补跑失败不阻塞独立单元。
- PR仍Open/未合并；生产验证待真实schedule/watchdog回执。
