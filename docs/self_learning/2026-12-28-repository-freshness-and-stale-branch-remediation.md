# REPOSITORY_FRESHNESS_AND_STALE_BASE_001｜主干新鲜度与陈旧分支防复发

日期：2026-12-28
状态：候选实现；待最终PR HEAD CI及合并后回读。

## 复发问题与根因

历史流程已有 `RUN_PR_EVIDENCE_RECONCILIATION_001`，要求PR相对本轮main比较ahead/behind；但小艺启动preflight只检查本地文档标记，明确不联网、不检查远端PR/分支。PR workflow也没有对所有PR执行轻量分支新鲜度检查。于是“规则已写”被误当成“每次实际执行”，旧分支和旧base SHA仍可能被当作当前状态。

2026-12-28实查证据（main HEAD `789eb36c76825ef16285969f04f6bb41a33e6122`）：
- 旧U26蓝图分支 `gpt/company-multiunit-blueprint-20261223`：87 ahead / 843 behind，diverged。
- U26子分支 `gpt/u26-ai-unit-comparison-20261223`：123 ahead / 843 behind，diverged；其目标父分支也是陈旧的。
- U26共享采集分支 `gpt/multi-ai-shared-ingestion-20261223`：115 ahead / 843 behind，diverged。
- U14 Baostock探测分支：17 ahead / 90 behind。
- U14 Qlib探测分支：9 ahead / 90 behind。
- Watchdog旧分支：9 ahead / 322 behind。
- PR #211：6 ahead / 11 behind，diverged；不能把它的旧base/CI作为当前主干状态。
- PR #213：6 ahead / 0 behind，当前新鲜；说明必须按实际父分支和祖先关系判断，不能一律重建/废弃。

## 纠正后的工作机制

1. 每轮行动先读取当前main HEAD；所有分支、PR、文档快照和CI回执都绑定 `repo/ref/SHA/as_of`。
2. 每个PR必须实时比较目标base和head；不仅检查PR head是否落后于其目标base，还要检查stacked PR的目标base是否已包含当前main。
3. 新增轻量GitHub Actions检查：对每个PR fetch main、目标base和PR head，验证祖先关系及behind计数；旧base/旧head fail该PR自己的freshness check，不影响其他PR、单元、报告或生产调度。
4. 新鲜度检查只读，不自动rebase/merge/push/删除分支；遇到冲突由任务owner在隔离分支解决，先比较patch和文件Blob，保留独有实现，再对更新后HEAD重跑测试。
5. 历史分支仅作为历史证据/选择性提取源，不能因仍存在于GitHub就被当作活跃实现；先查是否已被main/其他PR替代。
6. 文档中的旧状态快照保留历史，但必须明确标注历史日期与被哪条最新回执替代。PROGRESS顶部维护当前快照，旧记录不反复改写成当前事实。

## 防止误伤与适用边界

- 不设置全局开发/运行门禁；freshness check只作用于对应PR的集成资格。
- 不自动同步/改写其他窗口或协作者分支；不强制清理旧分支。
- main推进后，所有待合并PR需重新compare；旧HEAD绿色只作历史证据。
- 外部fork PR若当前检查无法读取其head，标记UNKNOWN/不通过freshness证明，不得伪装新鲜；应通过可读的PR ref补充核验。
- GitHub Actions检查通过只证明本次PR base/head祖先关系，不证明业务代码正确、已合并或生产运行。

## 验收

- 正向：head包含当前main且基于目标base时通过。
- 负向：PR head落后main时失败。
- 负向：stacked PR的父分支落后main时失败。
- 负向：PR事件缺字段时失败关闭。
- 最终PR HEAD须有专用workflow Run/Job成功、日志回读及文件SHA回读；合并后从main回读规则、脚本、workflow、测试和PROGRESS。
