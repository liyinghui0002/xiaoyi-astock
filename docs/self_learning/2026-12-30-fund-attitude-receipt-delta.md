# 自我学习箱｜段 71（并行线 A）：自然回执窗口增量归因

**规则ID**：`FUND_ATTITUDE_RECEIPT_DELTA_ATTRIBUTION_001`｜**蓝图**：§45.18｜**日期**：2026-12-30

## 一、困难

1. **并发远端状态不能当作"没变化"**：断点续传回读发现 main 被自动运行报告推进到 `ca44740`、runtime-data 新增 `ci_watchdog_20261230_062752_...`（27 份 / 121 条）。若只重跑旧工具，会得到与 59-J 相同的 `post_merge_unit_group_receipt_absent`，但**掩盖了"窗口其实推进了"**这一真实事实。
2. **"窗口推进"容易被误读成"证据齐备"**：新回执属 `watchdog` 组，U13 标记 +1，但 U19 只属 `intraday` 且仍 0 条；若笼统写"有新增回执"，会误导 59-B 分值表设计。
3. **基线容易臆造**：要判断"新增了什么"必须有上次已核实的 run_id 集合；从当前文件列表反推基线会循环论证。
4. **多线并行的共享文件冲突**：两线都要改 AGENTS / preflight / paths / deployment / blueprint / PROGRESS。

## 二、解决办法

| 困难 | 办法 |
|---|---|
| 并发状态 | 先回读两仓、开放 PR、定时任务与 run 事实，再导出 27 份回执逐条核实 |
| 增量可判定 | 新增 bounded `DELTA_VERDICTS`，把"新增回执全在非目标组"精确判 `window_advanced_unrelated_only`，既登记窗口推进又不冒充证据齐备 |
| 基线不臆造 | `--baseline-runs` 只接调用方**已核实** run_id 集合，缺省 `baseline_unspecified`；`new_runs` 仅文件级事实透传 |
| 并行冲突 | `git worktree` 两条独立工作树并行开发/推送/PR/CI；合并阶段按依赖顺序 `merge origin/main`，仅 `PROGRESS.md` 顶部前置段冲突按既有办法取 main 版后前置本段 |

## 三、可复用调令

- 断点续传遇到新增自然回执，先做**增量归因**再决定是否推进下游；"有回执到达"与"目标单元证据齐备"必须分开判定。
- 复用同一入口扩展，不新建平行观测器；`consistency_check` 新增参数一律可选、只增注解、不改 `decision_ready`。
- 多线并行用 worktree 隔离，共享文档冲突用"取 main 版后前置本段"，不重编号已落地段、不复用规则 ID。

## 四、验证与边界

本线全量 **1319 tests OK**（1289 + 30）；preflight 97/97、drift=[]、manifest 0 errors / 1 warning、YAML 173 paths。真实实测 `verdict=window_advanced_unrelated_only`、新增 run 1 个、新增单元回执 5 条、U13 `new_marker_runs=1`、U19 0。

未改单元代码/评分/阈值/coverage 键/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data；未 dispatch/rerun/cancel、不臆造分值表；59-B 仍以 `decision_ready=True` 且 caveats 为空为证据前提。
