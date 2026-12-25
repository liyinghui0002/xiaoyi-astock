# 部署与运行中转说明（v2.1.2 起）

> 定位：GitHub Actions 是**外部闹钟 + 运行状态中转**，不是中央调度器/中央门禁。
> 单元独立性契约不变：每个单元自带单实例锁、时段校验、异常隔离、独立回执与自检。

## 一、为什么之前"不会自动启动"（E-17）

v2 仓库只有代码与文档，**没有任何部署调度层**（无 `.github/workflows/`、无 cron）。
"无中央调度器"是系统内部架构原则（单元互不制约），但外部仍需要一个启动器。
缺了启动器，自动运行和手动触发入口都不存在。本目录与工作流即补上这一层。

## 二、调度表（北京时间；cron 用 UTC）

| 北京时间 | 分组 | 单元 |
|---|---|---|
| 交易日 08:40 | premarket | u15 外盘回顾、u16 预热 |
| 交易日 09:20 | auction | u14 行情、u17 竞价（内置 9:15–9:30 窗口） |
| 交易日 09:35/10:05/10:35/11:05/11:35/13:05/13:35/14:05 | intraday | u14、u01、u02、u06、u09、u11、u13、u18、u19、u20 |
| 交易日 10:15 | daily | u03、u04、u05、u07、u10 |
| 交易日 14:35 | close | u14、u21 尾盘 |
| 交易日每小时 :07 | watchdog | 按当日回执补跑缺失组（E-24 兜底；无缺失则秒退） |
| 交易日 15:10 | afterhours | u14、u22 归档、u23 日复盘、u26 学习、u27 简报 |
| 周五 15:40 | weekly | u12 风险档案、u24 周评估 |
| 每月 1 日 15:50 | monthly | u25 月度复盘 |

- 交易日判定：`core/calendar.py`（S-03 已接入）——周末 + 沪深北交易所官方休市日历（2026 年公告，证监办发〔2025〕130号）；日历未登记年份自动降级动态探测（上证指数快照归属日/日K），再降级周末规则；单元层 data_date 校验仍为最后兜底。
- **watchdog 兜底（E-24）**：每小时 cron `7 * * * 1-5`（北京时间 15:07 等）触发 watchdog 分组，`ci/run_group.catchup_plan` 按"当日已跑回执"补跑该跑未跑的组（盘中组 75 分钟节流；竞价组出窗不补）。当日回执随 runtime-data 中转（ci/snapshot.py）。手动补跑：Run workflow 选 group=watchdog。
- GitHub 定时在高峰期可能延迟 5–30 分钟甚至丢弃个别触发：竞价组若延迟出窗，u17 会按设计 skipped，属预期行为。
- **新增 cron 必须同步登记 `ci/run_group.py` 的 `SCHEDULE_MAP`**，否则该次触发会报错退出（防呆）。
- 仓库 60 天无提交 GitHub 会自动停用 schedule；本系统每交易日自动提交报告/快照，正常不会触发。

## 三、运行状态中转（runtime-data 分支）

- 每次运行：`ci/snapshot.py restore` 取回上次状态 → 分组运行 → `ci/snapshot.py save` 回传。
- 分支永远是**单个根提交**（force 更新），历史不膨胀；追加式历史保存在文件内部
  （各单元 state.sqlite 事件表、outputs/events.jsonl）。
- 中转内容：各单元 `state.sqlite`/`config.json`、共享池 `outputs/` 全量、
  `facts/` 每 kind/date 最新 4 份快照（gzip，保留 7 天）。
- **永不中转**：`u08_position_t`（用户持仓私有，且该单元永不在公共 Runner 运行）、
  测试库/测试池、日志、锁文件。
- 新报告（reports/*.md）自动提交回 main，供用户直接阅读。
- 并发保护：workflow 级 concurrency 串行 + 单元级 flock 双保险。

## 四、手动触发

GitHub 网页 → Actions → xiaoyi-scheduled-run → Run workflow：
选分组（all=全部）、模式（normal/test）。normal为生产模式，受交易日/单元时段保护；test使用隔离测试库/测试池，在闭市/周末/节假日也可运行，不需要force。
- workflow_dispatch选择mode=test时，跳过runtime-data生产状态restore/save与reports提交；测试回执仍可作为Actions Artifact留存。
- --force仅允许mode=test，用于隔离测试时忽略单元时段限制；normal + --force会在创建目录/数据库/锁之前被拒绝。生产诊断例外须单独Owner批准，不使用普通force开关。
命令行：`gh workflow run scheduled-run.yml -f group=afterhours -f mode=normal`。

## 五、已知边界

1. 公共仓库：一切入仓内容均为公共信息；持仓、凭证绝不入仓（README 红线）。
2. facts 中转只保留每日最新 4 份快照：盘中早期快照的逐份回放能力受限，
   完整归档依赖 u22 的当日归档索引；如需全量逐份留存，改 `FACT_KEEP_PER_DAY`。
3. Runner 出口 IP 访问行情源偶发限流：单元自带重试/降级/coverage 标注，失败局部隔离。
4. 本仓库为纯规则引擎（零第三方依赖、无 LLM 调用）；零积分模型池接入属
   ai-cloud-workstation 主仓的编排层工作，不在本工作流内。


## 六、与全系统公共控制/执行架构的关系（避免误判）

- 本文描述的是 `xiaoyi-astock` 自身的 GitHub Actions 调度和 `runtime-data` 状态中转；不能仅凭本仓库公开或拥有 Actions，就认定它是整个多仓库体系的全局公共控制仓。
- 对每个跨仓库任务，必须查看实际 workflow 文件、触发来源、Runner 类型、源码检出 ref/SHA 和结果写回位置，分别确认控制位置与执行位置。
- 私仓额度受限时，按当时实际额度优先选择经核实可用且获授权的执行路径；额度恢复或权限变化后重新评估。此安排不构成永久禁止私仓执行。
- 本说明不改变本仓库现有 workflow、cron、分组、`runtime-data` 中转、U08 隔离或各单元独立运行机制。需要进行跨仓库操作前，先读 `docs/cross-repository-architecture.md`。
