# U14 Qlib全量归档审计｜选择性移植

## 迁移范围
从历史PR #145选择性移植Qlib归档的全manifest逐文件SHA256/size校验、证券池与ST区间交叉表、日线close/factor覆盖、PIT data/index内部校验，以及2026-12-26/27历史全量审计报告。没有整支合并旧PR。

## 代码改进
在原研究脚本上增量加入全量校验助手，并将883MB归档文件SHA256计算改为1MiB流式读取，避免将整个压缩包一次性载入内存。新增本地小型zip fixture测试，覆盖路径/size/hash、区间重叠、PIT头/代际和流式hash；CI不下载归档、不访问Hugging Face或BaoStock。

## 历史证据及限制
历史报告记载：特定Qlib快照883,089,271 bytes、71,487/71,487 manifest文件校验通过；证券池存在退市覆盖缺口，3只证券缺日线文件；Tushare上游数据再分发/生产使用权利未独立确认。报告中的Run/HEAD是2026-12-26/27历史证据，不代表本次移植HEAD或当前数据状态。

- 数据源声明：Tushare-derived dataset。
- underlying data rights：UNKNOWN。
- source_available_at：未提供。
- 小艺系统历史receipt/PIT：UNKNOWN。
- 证券覆盖：PARTIAL。
- 不标记ASOF_READY，不接U14生产事实、不作历史已知信息或策略回放证据。

## 运行边界
脚本仅在用户显式本地执行时下载到/tmp研究目录；不自动运行，不接工作流，不写runtime-data/shared_pool，不更改U14/U26评分、事实、调度或策略。没有在本PR中触发全量下载。
