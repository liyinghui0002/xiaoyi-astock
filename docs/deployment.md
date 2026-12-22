# 部署与运行中转说明（v2.1.2 起）

> 定位：GitHub Actions 是**外部闹钟 + 运行状态中转**，不是中央调度器/中央门禁。
> 单元独立性契约：每个单元自带单实例锁、独立回执与自检；UnitBase 提供可选时段校验，但当前 U01–U27 的 expected_phases 均为 None，实际唤醒时段由 cron/GROUPS 决定，部分单元在自身逻辑中标记实时/复盘口径。Runner 对每个单元的构造、运行、关闭生命周期做局部异常隔离。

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

- 周末与法定节假日由 `core/calendar.py` 本地缓存日历统一判定（E-22），`run_group.py` 交易日守卫据此跳过；日历缺年份时保守休市。
- GitHub 定时在高峰期可能延迟 5–30 分钟甚至丢弃个别触发：竞价组若延迟出窗，u17 会按设计 skipped，属预期行为。
- **新增 cron 必须同步登记 `ci/run_group.py` 的 `SCHEDULE_MAP`**，否则该次触发会报错退出（防呆）。
- 仓库 60 天无提交 GitHub 会自动停用 schedule；本系统每交易日自动提交报告/快照，正常不会触发。

## 三、运行状态中转（runtime-data 分支）

- 每次运行：`ci/snapshot.py restore` 取回上次状态 → 分组运行 → `ci/snapshot.py save` 回传。
- 分支永远是**单个根提交**（force 更新），历史不膨胀；追加式历史保存在文件内部
  （各单元 state.sqlite 事件表、各自 exports/events.jsonl）。
- 中转内容：各单元 `state.sqlite`/`config.json`、各自生产 `exports/latest.json` 与 `exports/events.jsonl`、经审查的私有长期文件，以及共享采集池 `facts/` 每 kind/date 最新 4 份快照（gzip，保留 7 天）。
- 同时中转各单元正式 exports 主副本与 `shared_pool/outputs/<uid>/` 第二备份；内部接收方仍可直接读取提供方 exports，不强制绕道共享池。
- **永不中转**：`u08_position_t`（用户持仓私有，且该单元永不在公共 Runner 运行）、
  测试库/测试池、日志、锁文件。
- 新报告（reports/*.md）自动提交回 main，供用户直接阅读。
- 并发保护：workflow 级 concurrency 串行 + 单元级 flock 双保险。组内单元当前串行逐个运行；单元构造/运行/关闭异常转成该单元回执并继续后续单元，组级结果可为 partial。

## 四、手动触发

GitHub 网页 → Actions → xiaoyi-scheduled-run → Run workflow：
选分组（all=全部）、模式（normal/test）、是否 force。
命令行：`gh workflow run scheduled-run.yml -f group=afterhours -f mode=normal`。

## 五、已知边界

1. 公共仓库：一切入仓内容均为公共信息；持仓、凭证绝不入仓（README 红线）。
2. facts 中转只保留每日最新 4 份快照：盘中早期快照的逐份回放能力受限，
   完整归档依赖 u22 的当日归档索引；如需全量逐份留存，改 `FACT_KEEP_PER_DAY`。
3. Runner 出口 IP 访问行情源偶发限流：单元自带重试/降级/coverage 标注，失败局部隔离。
4. 本仓库为纯规则引擎（零第三方依赖、无 LLM 调用）；零积分模型池接入属
   ai-cloud-workstation 主仓的编排层工作，不在本工作流内。


## 六、减少排队与重复采集：当前审计结论

### 已确认事实

- workflow 级 concurrency 将不同 cron/手动触发放进同一并发组：最多一个运行中和一个 pending；默认 queue: single，新触发会替换旧 pending，而不是无限 FIFO 排队。
- 每次运行都恢复并回传同一个 runtime-data 全量快照；save 使用单根提交 force 更新。它是当前保留全局串行保护的重要原因，直接删除 concurrency 有丢失较早运行状态的风险；若只设置 queue: max，可保留更多 pending（上限 100）但仍然串行，不会缩短等待时间。
- U14 在多个分组重复运行并重新采集全市场/指数/板块；U01 虽读取板块 facts，仍会重新抓取板块成分股和候选日线。
- 当前共享池 facts 覆盖市场/指数/板块快照，但没有统一缓存所有板块成分股与个股 K 线；HTTP 限速只在单个 runner 进程内生效。

### 建议实施顺序

1. 先记录每个 run 的触发时间、pending 替换/取消、实际等待时间、执行时间、U14 耗时、数据源请求量、缓存命中率、snapshot restore/save 耗时和 push 重试。
2. 将共享池扩展为带 source_timestamp、collected_at、quality 和 freshness/TTL 的公共原始事实缓存。消费者优先复用新鲜数据；缺失或过期时由自己补采，不等待 U14。
3. 在来源适配层对同一运行进程内相同请求做短 TTL 去重，先覆盖重复 K 线和板块成分股请求。
4. 缓存独立运行可靠后，再减少不必要的 U14 重复唤醒；不能仅靠删掉分组中的 U14。
5. 分组并发必须等 runtime-data 改成可合并分片或独立产物汇聚，并通过并发冲突测试后再评估。

**当前保护措施暂时保留**：workflow 全局 concurrency、单元私有 SQLite/锁、U08 排除规则。此轮没有进行并发放开或 cron 调整；也没有实测排队时长改善。


## 七、单元私有资料与共享池的持久化边界

- 共享池 `facts/` 承载前期采集的公共原始事实；各单元成果主副本保存在自己的 `data/units/<uid>/exports/`，获准开放的正式成果另复制到 `shared_pool/outputs/<uid>/` 作为第二信息来源/故障备用。其他单元仍可按需直连提供方 exports。
- 单元可直接使用专用来源、模型或研究接口；共享池 miss/过期不能成为拒绝或阻塞理由。单元自行补采的公共原始事实可选择写入 facts；整理成果只留本单元 exports/私有资料区，不进入共享池。
- Actions runner 是临时环境。长期私有文件通过 `ci/snapshot.py` 的 `PRIVATE_ARTIFACTS` 显式白名单中转；本分支已登记 U26 `cases.jsonl`。新增文件须同时登记并加测试，不允许任意目录全量上传。
- U08 Position-T 整个目录永不进入 runtime-data；测试库/测试目录/日志/锁文件仍排除。
- 本分支新增 U11 在共享板块事实缺失时自行调用来源适配器补采，不再要求 U14 先运行。


## 八、单元成果的直连持久化

- `data/shared_pool/facts/`只保存前期公共原始信息采集结果。
- 每个单元的主动开放成果保存在其自己的 `data/units/<uid>/exports/`，接收单元直接读取指定提供方，不经共享池。
- runtime-data 对每个非 U08 单元分别中转生产 `exports/latest.json` 与 `exports/events.jsonl`，并中转获准的 `shared_pool/outputs/<uid>/` 备份；测试 exports 排除。U08 整个目录排除。
- 单元完整私有研究文件仍按 `PRIVATE_ARTIFACTS` 显式白名单中转，不允许任意目录上传。


## 九、共享池统一采集窗口与需求复用

- 当前定时工作流（北京时间）已有 09:20 竞价组、09:35 开盘后第一轮盘中组，以及 10:05/10:35/11:05/11:35/13:05/13:35/14:05/14:35 等刷新窗口。U14 在相应分组中先采集市场/指数/板块 facts，再由该组其他单元运行。
- 09:30 是连续竞价开始时点，但 GitHub Actions cron 可能延迟；现阶段不增加一个看似精确却不能保证秒级执行的 09:30 cron，先利用 09:20 + 09:35 两阶段窗口。
- 当前 U14 已覆盖全市场、指数和行业/概念板块基础快照；板块成分股、个股 K 线、完整公共资金/龙虎榜、公告政策等还未全部统一进入共享池。U01、U10、U11、U13 等仍保留各自直接采集能力。
- 后续按单元数据需求清单扩展公共事实缓存：优先共享多个单元重复需要的数据；单元专属数据仍自行采集。共享池 miss/过期/字段不足时，单元必须自行补采，不得等待 U14 或被共享池阻塞。
- 该方案是数据采集协调，不是中央业务调度或统一决策。详细业务需求见 `docs/blueprint.md` 第十八节。
