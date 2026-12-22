# 错误识别与错误治理处理方案

> 目的：把 v1（repo/astock）实测暴露的问题固化为"防错规则"，让任何 AI 接手时都能避免重复踩坑、方便继续建设。
> 铁律：**改代码前先读本文件；发现新错误先登记 E-xx 再修复；每次修复更新本文件与 PROGRESS.md。**

---

## 一、v1 实测问题清单（v2 已修复的）

| 编号 | 问题 | 实测现象 | 根因 | v2 治理方案 |
|---|---|---|---|---|
| E-01 | raw 箱每轮重写，状态被静默"降级" | U01 出现 recommend→raw 17 次 | raw 被当成"本轮发现列表" | raw 只在首次发现记一次；后续记评估/转移事件（store.record_finding） |
| E-02 | failed 箱被当"分数不够"用 | 73 条 failed 大多为噪声 | 缺 pending/exit 中间状态 | 状态机 first_entry/stay/upgrade/downgrade/exit/reentry；failed 只收真失败 |
| E-03 | 复盘/展示单元直连其他单元 sqlite | U19–U27 直接 open 别人的库 | 没有"输出契约" | 共享信息数据池（core/pool.py）：单元只读池 facts/outputs |
| E-04 | 伪 symbol 污染事件箱 | 203/1080 条是 MARKET/gn_xx 等 | 生态/环境事件与股票事件混装 | 环境类事件统一用 `ENV:` / `SYS:` 前缀；池 payload 才是对外契约 |
| E-05 | 唯一键缺 strategy_id | 多策略并存时互相去重 | 唯一索引没含策略 | 唯一索引 (run_id, unit_id, strategy_id, symbol, box) |
| E-06 | 无实盘/测试隔离 | test/force 写入生产库 | 没有模式隔离 | mode=normal/test → state.sqlite / state.test.sqlite + 池目录分离 |
| E-07 | 自检结果不落库 | runs.detail 无 selfcheck | 只在返回值里 | save_selfcheck() 写回 runs 表 |
| E-08 | 自检太弱 | 27/27 通过但问题一堆 | 检查项少 | 扩展为 raw 唯一/评分范围/推荐字段/状态合法/coverage/依赖事实可用性诊断（不设数据新鲜度硬门禁） |
| E-09 | config.json 锁死默认参数 | 改代码默认值不生效 | 首次生成的旧默认被永久覆盖 | 用户 config 只覆盖显式键；规则版本快照=合并后参数 |
| E-10 | 无单实例锁 | cron 重入并发写库 | 无互斥 | flock(.lock)，拿不到锁返回 skipped(already_running) |
| E-11 | 全市场分页漂移 | 盘中翻页重复/漏股 | 按涨跌幅排序分页 | 按 symbol 去重 + 与 market_count 对账，gap 入 coverage |
| E-12 | 时段单元用系统时钟不校验数据时点 | 收盘后跑出"竞价强势" | 只看"现在几点" | expected_phases 校验 + facts 带 data_date；拒绝过期事实 |
| E-13 | kline 失败静默丢样本 | 回执只有 kline_checked | continue 不计数 | coverage 必填（缺 coverage 自动降级 partial 并告警） |
| E-14 | 时区不统一 | 日期可能错位 | datetime.now() 本地时区 | core/clock.py 统一 Asia/Shanghai |
| E-15 | 业务判断放进公共位置 | U01/U02 共用主线选择函数 | 公共层混入策略语义 | 公共层零业务；策略判断放各单元自己的 params |
| E-16 | raw 二次写入 | record_finding 重复记 raw，445 条脏事件 | 缺"只记一次"保护 | record_finding 增加只记一次保护；清洗脏事件并修复 supersedes 链（2026-12-21 22:20 已修复，见 PROGRESS） |
| E-17 | 系统从不自动运行、手动也无入口 | 仓库无 .github/workflows、无任何 cron/启动器 | 把"无中央调度器"误解为"不需要外部启动器"；部署层整体缺失 | 新增 GitHub Actions 工作流（外部闹钟）+ ci/run_group.py 分组启动 + runtime-data 分支状态中转；见 docs/deployment.md |
| E-18 | 空状态库误提交到公共仓库根目录 | 根目录出现 u01_leader（SQLite，各表 0 行） | 提交时未过滤运行产物 | 删除该文件；.gitignore 增加 *.sqlite 全局排除；snapshot 中转走独立分支白名单 |
| E-19 | 分组 Runner 未隔离单元完整生命周期异常 | 单元构造、参数配置、run 外围或 close 抛异常时可能终止当前分组，后续单元不再启动 | 原实现仅靠 UnitBase.analyze 内部捕获，外层采用 try/finally 但没有逐单元 except | 新增 _run_one() 包裹构造/配置/运行/关闭；异常写入该单元失败回执并继续后续单元；组状态区分 partial；增加隔离回归测试 |
| E-20 | 计划 cron 未产生 schedule 运行回执 | 2026-12-22 09:20/09:35 等计划时点无 Actions schedule 事件；workflow active、main 为默认分支 | 仓库创建于 2026-12-21 12:54 UTC，定时工作流于 2026-12-21 23:32（+08:00）创建；次日多个时点仍无 schedule run。GitHub 官方说明 schedule 可能高负载延迟/丢弃，关联 actor 被停用/删除/撤销也可能导致停止；社区存在新仓库首次 schedule 注册延迟的相似报告，但不是官方确认。本仓库手动 workflow_dispatch 同一 actor 成功；最终根因仍未证实 | 保留证据；区分 GitHub scheduler 未创建事件与 Runner/数据源故障；如需强制重新注册，官方排障路径是由有写权限用户在默认分支提交 cron schedule 变更，但当前未获授权改 main/改时刻；不新增数据新鲜度门禁 |
| E-21 | Runner 汇总丢失单元 skipped 原因 | UnitBase 将跳过原因放在 receipt.notes.reason；Runner 只挑选顶层 reason，最终 CI 回执常显示 reason=null | 压缩回执时过滤掉 notes/phase，导致无法从工作日志直接辨别时段门禁、无候选、无新案例 | 新增 _summary_receipt() 提取 notes.reason、phase 并保留 notes；Step Summary 增加原因列；增加回归测试（独立分支 8/8 通过；未合入 main） |

## 二、通用防错规则（接手必读）

1. **公共层零业务**：`core/` 只放取数、存储、契约、纯计算；任何选股/评分/阈值语义必须放进具体单元。
2. **单元间只通过池通信**：读 `facts.*` / `outputs.*`；禁止 import 其他单元、禁止打开别人的 sqlite。
3. **事件只追加**：禁止 UPDATE/DELETE events；状态变化=新事件+supersedes 指针。
4. **每轮必报 coverage**：扫描数/成功/失败/覆盖率/数据局限，缺了自动降级 partial。
5. **数据时间三分离**：data_date（数据归属日）、source_timestamp（源时间，缺失写 "missing"）、collected_at（采集时间）。
6. **不用未来数据**：回测/复盘只读当日及以前的 facts 文件；盘中单元不得消费收盘口径字段当盘中事实。
7. **失败局部隔离**：单源失败 → FetchError → 单元内降级记回执；禁止把异常上抛成全局停机。
8. **测试必须 --test**：任何实验/回放/调试运行都加 `--test`，绝不写生产库与生产池。
9. **风险只提示不否决**；**只给建议不自动下单**；用户持仓等私有数据永不进公共仓库/共享池。
10. **改完必须做**：`python3 cli.py run <uid>` + `selfcheck` + 更新 PROGRESS.md，然后 git 提交推送。

## 三、数据源已知限制（写死在证据里，不得掩盖）

- 新浪排行接口无数据日期字段 → facts 用采集日作 data_date 并标注 limitation。
- 东方财富接口在本环境不可达（v1 已实测）。
- 无主力净流入/龙虎榜/社媒舆情可用源 → U13/U11/U06 相关结论必须标注代理口径或缺失。
- 腾讯分时 minute/query 可用；新浪公告页可用；新浪外盘（gb_*）可用。

## 四、新错误登记流程

1. 发现异常 → 在本文件"五、待处理问题"登记（编号顺延 E-16 起）：现象、复现步骤、疑似根因。
2. 修复 → 在"一、清单"追加治理方案一行，并在 PROGRESS.md 更新里程碑。
3. 涉及契约变更 → 同步更新 `docs/architecture.md`。
4. 无法定位 → 保留最小复现证据（run_id、回执 JSON、事实引用），不要删除数据。

## 五、待处理问题

| 编号 | 现象 | 状态 |
|---|---|---|
| E-16 | （暂无） | — |
| E-19 | Runner 单元生命周期异常未隔离（独立分支已修复，定向 Actions 8/8 通过；尚未合入 main） | 🟢 分支验证通过 |
| E-20 | 2026-12-22 09:20/09:35 等计划 cron 未发现 schedule 事件回执；仓库和工作流均为新建，GitHub 内部未提供本仓库可读的调度注册/丢弃原因 | 🟡 上游触发层待定位；新仓库首次注册延迟为待验证假设 |
| E-21 | Runner 汇总未保留 notes.reason，导致 skipped 原因在归档回执中丢失 | 🟢 独立分支修复，8/8 定向测试通过；尚未合入 main |


### E-20 追加核验（2026-12-22）

- GitHub 仓库元数据：created_at=2026-12-21T12:54:58Z；工作流 ID=462675744，created_at=2026-12-21T23:32:01+08:00，state=active；默认分支 main；仓库 public、未归档、未禁用。
- 最新只读查询：`GET /actions/runs?event=schedule` 返回 total_count=0；该工作流可见的运行仍只有两次 workflow_dispatch，均成功。工作流配置文件已在 main，cron 表达式和时区映射检查未发现配置错误。
- GitHub 官方排障文档明确：schedule 高负载时可能延迟/丢弃；关联 actor 被停用/删除/撤销时，schedule 也可能停止。相似的新仓库首次 schedule 注册延迟报告仅属社区经验，不能当作 GitHub 官方承诺或本仓库根因结论。
- **当前最合理假设**：仓库/工作流创建很新，首次 schedule 注册或调度队列初始化尚未正常产出事件；仍需后续 schedule 回执或 GitHub Support 确认。不能将其写成已证实根因。
- **可执行的官方恢复路径**：GitHub troubleshooting 对 schedule 停止的建议包含由有写权限用户提交 cron schedule 变更以重新激活。该动作必须作用于默认分支；本轮未修改 main、未改 cron 时刻，也未合并 Draft PR，避免越过既定分支保护边界。
