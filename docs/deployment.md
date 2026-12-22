# 部署与运行中转说明（v2.1.2 起）

> 定位：GitHub Actions 是**外部闹钟 + 运行状态中转**，不是中央调度器/中央门禁。
> 单元独立性契约：每个单元自带单实例锁、独立回执与自检；UnitBase 提供可选时段校验。Runner 应对单个单元的构造、配置、运行、关闭生命周期做局部异常隔离。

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
| 交易日 15:10 | afterhours | u14、u22 归档、u23 日复盘、u26 学习、u27 简报 |
| 周五 15:40 | weekly | u12 风险档案、u24 周评估 |
| 每月 1 日 15:50 | monthly | u25 月度复盘 |

- 周末由 `ci/run_group.py` 交易日守卫直接跳过；法定节假日暂靠单元数据日期校验兜底（S-03 待接入交易所日历）。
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
选分组（all=全部）、模式（normal/test）、是否 force。
命令行：`gh workflow run scheduled-run.yml -f group=afterhours -f mode=normal`。

## 五、自动触发状态核验（2026-12-22 09:39 北京时间）

- 工作流 `.github/workflows/scheduled-run.yml` 在 GitHub API 中状态为 active，仓库默认分支为 main。
- main 当前 HEAD 为 `6608f5329650a4d49aff5e1c3c6727337feb9038`；工作流文件在默认分支上的提交时间为 2026-12-21 23:31:59 UTC。
- 对仓库 Actions 运行列表及 `event=schedule` 专项查询，未发现 2026-12-22 的自动定时运行；截至北京时间 09:39，09:20 与 09:35 两个已到时窗口均无 schedule 回执。
- 昨天可见的两次成功运行均为 `workflow_dispatch` 手动触发，不得当作自动 cron 证据。
- 当前不能仅凭 API 查询确定触发缺失的最终根因；待继续核对仓库 Actions 设置、GitHub 调度延迟/丢弃情况，并在可用授权入口执行一次受控手动触发验证。
- 当前定时未实证不等于单元代码都失效；它表示今天未能证明这些单元被自动唤醒。

## 六、已知边界

1. 公共仓库：一切入仓内容均为公共信息；持仓、凭证绝不入仓（README 红线）。
2. facts 中转只保留每日最新 4 份快照：盘中早期快照的逐份回放能力受限，
   完整归档依赖 u22 的当日归档索引；如需全量逐份留存，改 `FACT_KEEP_PER_DAY`。
3. Runner 出口 IP 访问行情源偶发限流：单元自带重试/降级/coverage 标注，失败局部隔离。
4. 本仓库为纯规则引擎（零第三方依赖、无 LLM 调用）；零积分模型池接入属
   ai-cloud-workstation 主仓的编排层工作，不在本工作流内。

## 七、2026-12-22 扩展门禁与触发链路审计（E-20 / E-21）

### 1. 工作流触发层（单元尚未启动）

- Actions 工作流 ID 462675744，GitHub API 返回状态 active；默认分支为 main，工作流文件位于默认分支。
- 对仓库最近 60 条 Actions 运行记录核对，属于该工作流的仅见两次 workflow_dispatch（run 50834983853、50835349851），未见 event=schedule。这意味着 09:20/09:35 等时点没有进入 Runner 的自动触发证据。
- 两次手动运行均成功完成 checkout、restore、分组运行、snapshot save 和 artifact 上传；证明手动链路可用，不证明自动 cron 正常。
- cron 使用 UTC，当前配置时点均非整点；映射与 SCHEDULE_MAP 在 Runner 定向测试中一致。工作流最近活动时间在 2026-12-21，不符合公开仓库 60 天无活动自动停用条件。
- 触发配置所在提交为 cbcbe9c353071b109920bf8cc9389a285e934d64（2026-12-21 15:31:59 UTC），作者/提交者均为 liyinghui0002；两次手动 workflow_dispatch 也由同一账号触发。仓库元数据为 public、default_branch=main、archived=false、disabled=false；因此默认分支错误、仓库归档/禁用、60 天无活动及明显 actor 失效均缺乏支持证据。
- GitHub 官方说明 schedule 属 best-effort，高负载时可能延迟或丢弃；官方还列出关联 actor 账号停用/删除等异常情形。当前公开证据不足以判断 GitHub 内部为何未创建 schedule run；不得把它写成单元门禁故障，也不得擅自改动交易时点。

### 2. 单元内部准入与跳过条件

- core/unit.py 的 expected_phases 默认是 None；本次逐文件扫描的 U01–U27 类均未配置通用 expected_phases，因此不存在一个统一的基础时段门禁把所有单元拦住。
- U17 在 analyze() 内自行检查 auction/premarket，只允许集合竞价窗口；若 GitHub 延迟启动到 09:30 后，会按设计 skipped。
- U16 在共享池没有候选时返回 skipped；U09 在其订阅单元没有公开候选时返回 skipped；U17 在竞价窗口外或观察对象为空时返回 skipped；U18/U19/U20/U21 在候选或复核对象为空时返回 skipped；U24/U25 在历史样本为空时返回 skipped；U26 在没有新案例时返回 skipped；U27 在池内没有公开输出时返回 skipped。U22 在没有公共 facts 时返回 insufficient_data。U21 会在非尾盘时标记 replay，不会因时段不同直接退出。这些是各单元自己的输入/窗口条件，不是一个单元否决另一个单元。
- U01/U09/U13/U18 等需要 market_all；Runner 的 intraday 组先运行 U14，再依次启动策略和观察单元。若 U14 未触发或采集失败，下游会按各自缺失事实逻辑返回 insufficient_data/partial，而不应被误报为中央门禁。

### 3. 已发现的可观测性缺陷 E-21

- 昨日手动运行日志中 U16、U17、U26 等出现 skipped，但归档 Runner 回执的顶层 reason 为 null；旧日志只保留 status/coverage，不能直接回读当时的 notes.reason。
- 根因不是单元没有理由：UnitBase.run() 把业务解释放在 receipt.notes，Runner 汇总时只复制顶层字段，丢弃 notes 和部分 phase 信息。因此旧日志的具体跳过理由只能结合 coverage 与单元代码路径推断，不能伪称为日志原文。
- 已在 gpt/unit-runtime-health-fix-20261222 分支补充 _summary_receipt()：将 notes.reason 提升为顶层 reason、保留 notes/phase，并在 GitHub Step Summary 增加原因列；新增回归测试。该改动仍在 Draft PR #30，尚未进入 main。

### 4. 当前结论与未验证边界

- 当前已证实：工作流 active；手动运行链路可成功；本次可见运行记录中没有 2026-12-22 schedule 事件；主线 Runner 旧版存在生命周期异常隔离缺口；Runner 旧版还会丢弃单元跳过说明。
- 当前未证实：GitHub 内部调度服务对具体 cron slot 的处理原因。最新回读发现仓库创建于 2026-12-21T12:54:58Z，工作流于 2026-12-21 23:32（北京时间）创建，次日 schedule run 仍为 0；新仓库首次 schedule 注册延迟是一个有社区相似案例支持、但未经 GitHub 官方确认的假设。官方文档支持的候选仍是高负载延迟/丢弃，或关联 actor 被停用/删除/撤销。两次 workflow_dispatch 由同一账号成功，actor 失效缺乏支持证据。当前不再把“仓库/组织 workflow execution policy 单独禁止 schedule”列为有证据的根因。
- 不以手动生产触发代替自动触发修复；不修改 cron 时间、不动 main、不合并 PR。PR #30 的回执可观测性与 Runner 生命周期隔离定向测试已通过 8/8；仍未合入 main。下一步只定位 schedule 事件为何未创建，以及盘中分组是否真正启动；不设置新鲜度门禁，不把持久化/恢复纳入当前启动排障。

### 5. runtime-data 真实状态回读（2026-12-22）

- runtime-data 分支当前 facts 目录只存在 market_all/2026-12-21；U14 latest.json 的 data_date=2026-12-21，published_at=2026-12-21 23:35:02。U01/U09 最新公开输出也均为 2026-12-21。
- U18/U20/U21 最新输出的 phase 均为 afterhours，且 replay=true；这属于前一晚复盘口径，不是 2026-12-22 盘中实时数据。
- 2026-12-21 23:34 的手动 all 组中，U16 的 coverage.watchlist=0、fact_date=2026-12-21；U17 的 coverage.phase=afterhours 且 skipped。由于 all 组在盘后按固定分组顺序执行，U16 先于本轮 U01–U07 策略执行，U17 又处于竞价窗口外；这次 all 运行不能当作 08:40 盘前预热或 09:20 竞价的真实窗口验收。
- U17 在该次运行没有共享池输出目录；U16 发布了空 watchlist。U26 在较早的 afterhours 单组运行中因 new_cases=0 skipped，稍后的 all 组运行则新增 15 个案例（13 success、2 pending）。这些差异说明 skipped 可能是运行窗口、输入先后顺序或历史增量状态导致，不应简单视为故障。
- 当前 runtime-data 没有 2026-12-22 的 market_all facts 或单元输出；这与今天未见 schedule 事件的证据一致。当前不能把 12-21 的历史候选/复盘输出当成 12-22 的实时推荐。

### 6. 当前排障范围纠正：只查启动、盘中入口、信息源接入

- 用户明确当前不需要新增数据新鲜度门禁，也不把持久化、状态恢复作为启动前提。当前只定位：schedule 是否产生事件 → Runner 是否真正启动 → 盘中分组是否进入目标单元 → Sina/Tencent 接口是否可访问并返回数据。
- 已回读 2026-12-21 手动 run 50834983853 / job 156893095377：U14 成功采集 5,582 只股票（56 页成功、0 页失败、与市场总数差 0），指数 5 条、行业板块 49、概念板块 172；U01 日线 24/24 成功；U09 候选输入 36、评估 10、分时失败 0；U13 分时成功 10、失败 0；U18 quote_fail=0、minute_fail=0。这证明这些新浪/腾讯来源在该次 GitHub Runner 执行时可以访问，不能证明 12-22 schedule 已经访问。
- 12-22 schedule 事件数仍为 0，因此当天工作流没有启动，今天没有任何来源请求是当前最直接的解释；不能把“没有今天的数据”误判成数据源本身故障。
- 已在本 PR 分支新增只读诊断脚本 ci/source_smoke.py 和 source-connectivity-smoke.yml。首轮 run 50949588511 失败是探针自身缺少项目根目录 sys.path，未请求任何源站；修复后 run 50949700134 success，日志回读确认 8/8：新浪市场总数 5582、分页 1/2 各 100 条、指数 3 条、行业 49、概念 172、日线 5 条、腾讯分时 31 ticks。它只做诊断，不写生产数据、不改 schedule、不成为生产门禁。
- 代码观察：U14 是 intraday/auction/close 分组的首个单元；U01/U09 等 intraday 单元排在 U14 后面。只要 schedule 事件没有创建，U14 和下游单元就不会被唤醒。U14 对 Sina 行情分页采用 HTTP + 3 次重试；Tencent 分时采用 HTTPS + 3 次重试。只读探针已证明这些测试端点当前可从 GitHub Runner 访问；fetch_json 的 JSON 解析异常未统一包装为 FetchError，是潜在适配层韧性问题，不是本轮已证实的故障，不先行改造。


### 7. 最新触发层核查补充（2026-12-22）

- 仓库创建时间 2026-12-21T12:54:58Z；定时 workflow ID 462675744 创建时间 2026-12-21T23:32:01+08:00，GitHub 状态 active；main 是默认分支，仓库 public、archived=false、disabled=false。
- 最新查询 `event=schedule` 仍为 0；工作流仅有两次成功 workflow_dispatch。新仓库/新 workflow 的首次 schedule 注册延迟是合理待验证假设（社区有类似案例），但不是官方确认根因。不得写成确定结论。
- GitHub 官方 troubleshooting 的恢复建议之一是有写权限用户提交 cron schedule 变更以重新激活。它需要在默认分支操作；本轮没有修改 main/cron，也没有合并 PR #30。当前工具入口无法创建新的 workflow_dispatch，也无法读取后台 scheduler 队列。
- 来源探针 run 50949700134 仍为 8/8 成功；这证明所测 Sina/Tencent 公开接口可由 GitHub Runner 访问，不代表当天生产单元已运行。
- **交接边界**：先判断如何恢复 GitHub 自动触发，再用 schedule run 证明 Runner 启动，随后核对 U14 和 U18；不要先做数据新鲜度门禁、持久化/恢复或中央调度。
