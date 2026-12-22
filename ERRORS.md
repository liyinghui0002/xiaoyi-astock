# 错误识别与错误治理处理方案

> 目的：把 v1（repo/astock）实测暴露的问题固化为"防错规则"，让任何 AI 接手时都能避免重复踩坑、方便继续建设。
> 铁律：**改代码前先读本文件；发现新错误先登记 E-xx 再修复；每次修复更新本文件与 PROGRESS.md。**

---

## 一、v1 实测问题清单（v2 已修复的）

| 编号 | 问题 | 实测现象 | 根因 | v2 治理方案 |
|---|---|---|---|---|
| E-01 | raw 箱每轮重写，状态被静默"降级" | U01 出现 recommend→raw 17 次 | raw 被当成"本轮发现列表" | raw 只在首次发现记一次；后续记评估/转移事件（store.record_finding） |
| E-02 | failed 箱被当"分数不够"用 | 73 条 failed 大多为噪声 | 缺 pending/exit 中间状态 | 状态机 first_entry/stay/upgrade/downgrade/exit/reentry；failed 只收真失败 |
| E-03 | 复盘/展示单元直连其他单元 sqlite | U19–U27 直接 open 别人的库 | 没有单元主动开放的直连接口 | 提供方在自己的 data/units/<uid>/exports 发布经筛选成果；接收方通过 core/unit_exchange.py 按需直连；共享池只保存公共原始 facts |
| E-04 | 伪 symbol 污染事件箱 | 203/1080 条是 MARKET/gn_xx 等 | 生态/环境事件与股票事件混装 | 环境类事件统一用 `ENV:` / `SYS:` 前缀；池 payload 才是对外契约 |
| E-05 | 唯一键缺 strategy_id | 多策略并存时互相去重 | 唯一索引没含策略 | 唯一索引 (run_id, unit_id, strategy_id, symbol, box) |
| E-06 | 无实盘/测试隔离 | test/force 写入生产库 | 没有模式隔离 | mode=normal/test → state.sqlite / state.test.sqlite + facts / unit exports 分离 |
| E-07 | 自检结果不落库 | runs.detail 无 selfcheck | 只在返回值里 | save_selfcheck() 写回 runs 表 |
| E-08 | 自检太弱 | 27/27 通过但问题一堆 | 检查项少 | 扩展为 raw 唯一/评分范围/推荐字段/状态合法/coverage/依赖 facts 新鲜度 |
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
| E-19 | 注册表草案名与实现名漂移：`cli list` 把已建成单元误判为"未实现" | PLANNED 用蓝图草案名（u15_premarket 等），UNITS 用实现 unit_id（u15_global_review 等），键对不上 | 草案命名未随实现类同步 | PLANNED 键统一为实现 unit_id；注释保留草案名对照；加 `ORDERED_IDS == sorted(UNITS)` 一致性断言 |
| E-20 | 全量执行按字母序，供给单元晚于消费单元：首轮选股全部 insufficient_data | ORDERED_IDS=sorted(UNITS)，u14 排在 u01 之后，消费单元读不到刚写入的 facts | 缺依赖层级编排 | ORDERED_IDS 按 供给→情报/生态→选股→做T→复核→时段→复盘→展示 层级显式排序；断言覆盖全部已注册单元 |
| E-21 | 测试模式产物未隔离：--test 运行仍写正式 reports/ 简报、正式案例库；cli report/selfcheck 无 --test | 测试回放覆盖生产简报；测试案例混入正式案例库；自检无法对准测试库 | 隔离只做了 db 文件，未覆盖文件型产物与 CLI 入口 | u27 测试模式写 reports-test/；u26 测试案例库走 `test/` 子目录；cli report/selfcheck 增加 --test；.gitignore 排除 reports-test/ 与根目录误放状态库 |
| E-22 | 交易日/时段判定只看周末：法定节假日、调休上班周末被错误当开市或休市 | 国庆/春节等工作日休市仍触发盘中单元；调休周末口径与交易所不一致 | clock 仅用 weekday>=5 判断，无节假日日历 | 接入 `core/calendar.py`：本地缓存日历（data/calendar/，随仓入库）+ 人工 override + 六段精确到分时段；日历缺年份保守休市不猜测；时段名保持兼容；配套 14 项回归测试 |
| E-23 | 阳线计数失真：`up_days_20` 用收盘价 `c >= 0` 判断阳线，收盘价恒正导致该指标恒为 1.0，U07 该项恒拿满分 | 20 日阳线比例恒等于 1.0，量能情绪评分虚高 | 误把"价格非负"当成"当日上涨"，未用日涨跌幅 | 改为按日涨跌幅 `pct > 0` 计数；新增单测构造 12 阳 8 阴断言计数正确，回归防复发 |
| E-24 | 收益验证用近似口径：U24/U26 以"最新收盘 vs N 日前收盘"近似，未按推荐日对齐日线；后续交易日不足时仍凑数判定 | 临近推荐日的案例被用最新走势冒充持有到期收益，成功/失败分级失真 | 回测基准未与推荐日（pick_date）在日线索引上对齐 | 新增纯函数 `forward_return`：基准交易日对齐 + 第 horizon 个交易日收盘；不足标 pending、早于覆盖标 insufficient；U24/U26 切换该口径；配套单测覆盖各分支 |
| E-25 | 分组 Runner 的单元隔离只覆盖 `UnitBase.analyze()`；构造、参数配置、`run()` 外围及 `close()` 异常可能直接终止循环，导致后续独立单元未启动 | 单元基座之外的生命周期异常向 `ci/run_group.py` 冒泡；Runner 注释承诺局部隔离但实现未覆盖完整生命周期 | 新增 `_run_one()` 包裹每个单元的构造/配置/运行/关闭；异常转为该单元回执并继续下一个单元；关闭异常显式记录；组状态支持 partial；新增隔离与调度映射回归测试 |
| E-26 | 多个独立触发共用 workflow 全局并发组；默认最多一个运行中和一个 pending，新 pending 替换旧 pending；runtime-data 全量快照又限制安全并发 | workflow concurrency 限制同组并发且默认替换 pending；快照保存为单根 force-push，缺少可并发合并的分片写入协议 | 先补触发/pending 替换/运行/快照耗时观测；共享池扩展为带新鲜度的公共原始事实缓存；消费者缓存未命中自行补采；之后再设计 runtime-data 分片与串行汇聚，未完成冲突测试前保留全局 concurrency |

| E-27 | 单元私有研究文件未进入 runtime-data 中转；U26 的 cases.jsonl 在 Actions 临时 runner 间无法保证持久保存 | snapshot 只复制 state.sqlite/config.json，遗漏单元目录内其他长期资料文件 | 增加显式 PRIVATE_ARTIFACTS 白名单，逐单元登记长期资料文件；U26 cases.jsonl 已加入，U08/测试目录继续排除；每个清单项配快照测试 |
| E-28 | U11 在共享池缺少板块 facts 时直接返回 insufficient_data 并要求先运行 U14，形成共享池/供给单元前置依赖 | U11 只读 facts，不具备缺失时独立补采路径 | U11 优先复用共享 facts；miss 时直接调用 sources.boards()，补采成功写入 facts，失败只影响 U11 自身 coverage，不等待 U14 |

| E-29 | 单元整理成果曾被错误放入 shared_pool/outputs，导致共享采集池承担了成果汇总职责 | 旧 core/pool.py 将各单元 publish 结果写入 shared_pool/outputs，U07/U09/U10/U16/U17/U18/U19/U20/U21/U22/U23/U24/U25/U26/U27 通过池读取 | 新增 core/unit_exchange.py，将提供方主动开放的成果存入其自身 data/units/<uid>/exports；消费者按需直连；shared_pool 只保留原始 facts；U08 不导出 |

## 二、通用防错规则（接手必读）

1. **公共层零业务**：`core/` 只放取数、存储、契约、纯计算；任何选股/评分/阈值语义必须放进具体单元。
2. **共享池只采集原始公共信息**：单元整理成果留在提供方自己的资料区；需要跨单元使用时由接收方通过 `unit_exchange` 直连提供方 exports；禁止读取他人私有 SQLite 或改写他人资料。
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
- 东方财富 push2（fflow 资金流/clist 排行）本环境不可达；datacenter-web 龙虎榜榜单可达（需 `columns=ALL&source=WEB&client=WEB`，缺 fields 会返回 9501）。
- 新浪个股资金流排行可达，但样本净额多为 0，r0/r3 分层口径未公开，仅作补充参考，不得冒充官方主力净流入口径；不支持任意个股历史回查。
- 社媒/传闻舆情无合规公开源可接入 → U11/U06 相关结论只给板块价格/成交额代理，传闻不采信、不编造。
- 腾讯分时 minute/query 可用；新浪公告页可用；新浪外盘（gb_*）可用。

## 四、新错误登记流程

1. 发现异常 → 在本文件"五、待处理问题"登记（编号顺延 E-29 起）：现象、复现步骤、疑似根因。
2. 修复 → 在"一、清单"追加治理方案一行，并在 PROGRESS.md 更新里程碑。
3. 涉及契约变更 → 同步更新 `docs/architecture.md`。
4. 无法定位 → 保留最小复现证据（run_id、回执 JSON、事实引用），不要删除数据。

## 五、待处理问题

| 编号 | 现象 | 状态 |
|---|---|---|
| E-17 | 部署调度层缺失（已修复：Actions + ci/run_group + runtime-data 中转） | ✅ 已关闭 |
| E-18 | 空状态库误提交（已修复：删除 + *.sqlite 全局排除 + 中转白名单） | ✅ 已关闭 |
| E-19 | 注册表草案名/实现名漂移（已修复：PLANNED 对齐实现 ID + 一致性断言） | ✅ 已关闭 |
| E-20 | 字母序执行导致选股首轮 insufficient_data（已修复：层级排序） | ✅ 已关闭 |
| E-21 | 测试产物未隔离 + cli report/selfcheck 缺 --test（已修复：目录隔离 + CLI 参数） | ✅ 已关闭 |
| E-22 | 交易日判定只看周末、不认节假日/调休（已修复：接入 core/calendar.py 本地日历） | ✅ 已关闭 |
| E-23 | up_days_20 阳线计数恒为 1.0（已修复：按日涨跌幅 pct>0 计数 + 单测回归） | ✅ 已关闭 |
| E-24 | U24/U26 收益验证近似口径（已修复：forward_return 按推荐日对齐日线 + 单测覆盖） | ✅ 已关闭 |
| E-25 | Runner 未隔离单元构造/运行/关闭异常（本轮新增修复；需执行新回归测试确认） | 🟡 待验证 |
| E-26 | Actions 全局并发限制与 pending 替换 + runtime-data 单根快照并发覆盖风险（已完成静态审计；等待缓存/分片方案实施） | 🟡 待优化 |
| E-27 | 单元私有研究文件未进入 runtime-data 中转（U26 cases.jsonl 已加入白名单；需执行回归测试并继续盘点其他单元） | 🟡 待验证 |
| E-28 | U11 共享池 miss 时依赖 U14（已增加自主补采；需执行回归测试） | 🟡 待验证 |
| E-29 | 单元整理成果误入 shared_pool/outputs（已迁移到各自 exports 直连；需完整回归验证） | 🟡 待验证 |
| — | 待办：2027 年日历——交易所休市公告尚未发布、第三方源 2027 返回空；本地保守留 unknown，国办放假参考底稿存 `data/calendar/holiday_reference_2027.json`，待公告后生成正式 2027 日历 | 待公告补录 |
