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
| E-22 | 盘中单元真实盘中模式崩溃 | 2026-12-22 10:19 本地与 GitHub Runner 双重复现：u18_intraday_scan failed，KeyError: 'change_pct' | u18 中 cur = quotes.get(sym) or base，盘中真实模式 cur 来自 sina_quotes()，而该函数返回的字典没有 change_pct 字段；夜间 replay 模式 quotes 为空、cur 退回 fact 基准行（有该字段），掩盖了 bug——盘中单元从未在真实盘中窗口跑过，一跑就暴露 | u18 改为 cur.get("change_pct")，缺失时用现价/昨收换算，换算不了退回基准值；修复后 replay=false 真实盘中模式 success（详见 docs/self_learning/） |
| E-23 | 全市场行情采集盘中不完整 | 2026-12-22 10:18 双环境复现：u14 partial，56 页只拿到 5203 只，对账 gap=379，duplicates_removed=379 | sina 排行接口默认按涨跌幅排序，盘中价格实时变动导致页间漂移；E-11 的去重只防重复，未治漏股 | u14 改用 sort="symbol", asc=1 稳定排序分页；修复后 symbols=5582、gap=0、dup=0、status=success（详见 docs/self_learning/） |
| E-24 | 定时 cron 全部未触发（schedule 事件 0） | 工作流 2026-12-21 23:31(+08) 加入 main 后，次日 UTC 00:40/01:20/01:35/02:05 四个计划时点均无 schedule run；workflow active、手动 dispatch 成功 | GitHub 官方承认 schedule 高负载会延迟甚至丢弃；新仓库首次 schedule 注册延迟为待验证假设（gpt 分支 E-20 同案登记）；无本地可查证手段，不可归咎于 Runner/数据源 | 治本三合一：(1) 新增每小时 watchdog cron（7 * * * 1-5）+ ci/run_group.py catchup_plan 补跑“该跑未跑”的组（盘中组 75 分钟节流）；(2) snapshot 中转当日 ci 回执供跨运行判定；(3) 修改默认分支 cron 本身即触发 GitHub 重新注册 schedule（官方排障路径）；后续每交易日核对 Actions 是否出现 event=schedule 回执 |
| E-26 | ci/snapshot.py 直接运行报 ModuleNotFoundError: No module named 'core' | 2026-12-22 watchdog 首_runner 验证：17 单元全绿但 snapshot save 步骤失败，本次补跑的状态未中转（下次运行需重跑补齐） | S-24 改动在 snapshot.py 内 import core.clock，而该脚本被 `python3 ci/snapshot.py` 直接运行时 sys.path[0] 是 ci/ 目录，仓库根不在路径 | snapshot.py 顶部 sys.path.insert(0, ROOT)；本地直接运行 restore/_stage 冒烟验证通过；watchdog 回执判定同步加 mode!=test 过滤 |
| E-27 | U28新增隔离测试在首次CI尝试中出现SyntaxError | 初次生成的多行mock上下文管理器反斜杠转义不正确；失败运行51138408645/51138460410/51138477774/51138495105 | 多层代码生成时把换行转义符写成字面字符，测试文件回读后才发现 | 重写测试文件并改为单行with上下文管理器；最终run 51138532601 / Job 157927723991成功，5项测试全部通过 |
| E-28 | 历史回放脚本从 scripts/ 子目录执行时无法导入 units | 首轮历史回放run 51140186721 / Job 157933523198：ModuleNotFoundError: No module named 'units' | Python直接执行脚本时 sys.path[0] 指向 scripts/，仓库根目录未自动加入模块搜索路径；与E-26同类 | 在脚本导入项目模块前显式将仓库ROOT插入sys.path；修复后run 51140261043 / Job 157933783917及扩展回放run 51140461215 / Job 157934487286均成功，最终报告artifact上传成功 |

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
11. **测试代码回读**：自动生成/改写测试文件后，必须先回读原文确认转义与缩进，再看CI；CI失败必须读取日志、修复后重新运行，不能把前一次成功的旧运行当作最新代码验证。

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
| E-22/E-23 | 盘中双环境复现，已修复并本地验证（前后对照见 docs/self_learning/2026-12-22-fix-schedule-intraday-marketfeed.md） | ✅ 已修复 |
| E-24 | watchdog 已落地；待后续交易日验证 GitHub schedule 是否恢复注册（首个验证点：修复推送后的下一个计划 cron 时点） | 🟡 观察中 |
| E-26 | 2026-12-22 已修复（snapshot.py sys.path + 本地直接运行冒烟）；随后 main HEAD 运行 50955919479 / Job 157306492473 的 snapshot save 成功中转102个文件（5.4MB）至 runtime-data@5f9ff087，artifact上传成功 | ✅ 已修复并经Runner验证闭环 |
| E-27 | U28隔离测试初版语法错误，已重写测试文件；最终Actions run 51138532601 / Job 157927723991运行5项测试全部通过 | ✅ 已修复并复验 |
| E-28 | 历史回放脚本导入路径错误，已加入仓库根路径；run 51140461215 / Job 157934487286完整回放并上传artifact成功 | ✅ 已修复并复验 |
| E-25 | 同左 | ✅ 已治理（2026-12-22）：两个泄漏测试文件已从 main 移除（属未合并分支工作，待其随模块一起回归）；main unittest 恢复全绿（新增 tests/test_trade_calendar.py 6 项通过） |

（注：E-19/E-20/E-21 由并行分支 gpt/unit-runtime-health-fix-20261222 登记，尚未合入 main；编号已避开）


| E-29 | 多单元历史盲测无法复原当时全市场输入 | runtime-data递归树仅有2026-12-21/22的market_all/boards快照；历史目标区间每日全市场facts缺失；UnitBase/单元没有统一as-of ReplayContext与历史输出注入 | 当前facts/pool主要面向latest读取；单股K线回放不能复原当时全市场候选排序及跨单元协同 | 新增只读ReplayContext，按as_of加载历史facts/outputs并记录fact_id/output_id/来源首次可得时间/消费receipt；先补历史归档，再做多单元回放。未完成前严禁宣称全系统历史盲测 | 
| E-30 | 多周期资金态度与筹码集中度无法历史复原 | U13当前仅当日成交额Top25、前10只分时VWAP偏离；无3/5/10/20日资金序列；runtime-data无历史资金/筹码facts | 资金周期指标和筹码分布尚未成为可追溯的逐日公共事实 | 接入并留存来源定义、首次可得时间、每日资金明细与3/5/10/20日派生指标；筹码分布必须有历史供应商快照或股东/换手等可核验数据；无源标UNKNOWN，不以OHLCV或当前数据伪造 | 
| E-31 | 公告/新闻点时信息可能被采集时间污染 | U10公告列表页未解析实际披露时间；U11社媒/传闻源未接入 | 采集时间不等于首次公开时间，历史回放可能误把后来信息放入早期日期 | U10已改为：无可核验published_at时source_timestamp=missing，不再用today_str()冒充披露时间；公告详情页原始发布时间解析、U11舆情/传闻首次公开时间与可信度档案仍待接入 | 


| E-32 | ReplayContext HTTP fixture guard初版在测试中失败 | Actions run 51147571579 / Job 157959206077：17项测试中16项通过，`test_historical_network_uses_only_exact_fixture`报 `NameError: hdrs is not defined` | 代码生成时把换行转义写成字面 `\\n`，导致fixture guard与后续header初始化被注释在同一物理行 | 已修复；Actions run 51148153411 / Job 157961210142：证据分包暂存成功，19项测试全部通过；加入精确as_of、source_available_at与collected_at双重截止校验 |

| E-33 | U10–U13同步回放测试清理顺序错误 | Actions run 51148631029 / Job 157962905532：20项测试中19项通过；四个单元实际运行与回执断言通过，最后读取U10私有test库时连接已在finally中关闭 | 测试先关闭各单元SQLite连接，再检查U10公告source_timestamp，测试断言顺序不当，不是单元运行故障 | 已将U10事件回读断言移入finally之前；Actions run 51148878435 / Job 157963760746与扩展后的run 51149022421 / Job 157964278561均成功，20/20通过；后续run 51149544696 / Job 157966150066为21/21通过，增加26消费者未来数据拒绝覆盖，U06/U10/U11/U12/U13/U22 |


| E-34 | 单元私有历史证据包存在未来记录错挂 | U13大众交通case的as_of=2024-07-17，却包含2024-07-29资金流记录 | 早期人工整理按股票聚合资料时，没有逐条校验source_available_at与case as_of，导致后续资料被放进早期截面 | 已将7月29记录迁移到7月30独立case；新增7月19/25带精确发布时间的观察；四个证据包补collected_at；新增自动时间顺序校验脚本与unittest；Actions push run 51151659648 / Job 157973500478与PR run 51151680067 / Job 157973576966均SUCCESS，22/22通过 |

| E-35 | 历史证据时间校验器缩进错误 | Actions run 51152051462 / Job 157974871461：新增item-level exclusion规则后，unittest模块导入报IndentationError，其他测试执行正常 | 修改validator时删除case级状态判断，循环行缩进多进一级 | 已修复缩进；Actions run 51152345221 / Job 157975894885 SUCCESS，29/29通过；另加未来来源必须逐条excluded_from_as_of的测试 |

| E-36 | U13时间边界测试fixture时间顺序自相矛盾 | Actions run 51152858021 / Job 157977652579：日期级/盘中来源时间测试失败，测试记录的collected_at早于source_available_at，先被正确判定为时间顺序无效 | 测试只改source_available_at，未同步把采集时间改到发布之后；断言目标应区分来源尚未公开与采集时间晚于as_of | 已修正fixture：日期级/盘中来源记录的collected_at均晚于source_available_at，并用public_history_reconstruction单独测试source gate；Actions run 51153045852 / Job 157978317274 SUCCESS，31/31通过 |


## 六、2026-12-23 U06能力边界与新增防错规则

- **现状审计**：U06当前主要按单日涨幅/成交额筛选并评分；HOT_WORDS仅为少量名称关键词提示，不等于社媒/叙事采集。不得把现有名称提示描述为已具备谐音梗、生肖、名人梗或传播链识别能力。
- **E-37（能力缺口登记，非运行故障）**：U06市场外叙事传播与资金多周期闭环尚未实现。根因是当前U06以market_all单日行情为主，U11社媒/传闻源和U13完整历史资金账本尚未接入；公司历史关系与概念映射也未形成统一点时证据链。
- **治理规则**：新增叙事先行/资金先行双路径；记录published_at、source_available_at、collected_at、first_seen_at；传闻不得当事实；公司真实业务与市场附会概念分层；资金3/5/10/20周期缺日标UNKNOWN；任何可选上游缺失时U06仍须独立运行并报告partial/coverage；成功、失败、误报、漏报均追加留存。
- **防止回归**：不改变现有U06量价评分/阈值，直至新增路径有独立测试和对照；不增加中央门禁；不允许U10/U11/U12/U13或其他策略单元否决、覆盖U06结论，U06也不得覆盖他人结论。
- **状态**：规则见 `docs/self_learning/2026-12-23-u06-narrative-fund-loop.md`；代码扩展、社媒接入、历史资金序列、二六三盲测均待实施/验证。


| E-38 | 龙头/妖股历史回放把后验公开资料误当成同期系统输入的风险 | 第一阶段续接发现，部分媒体在行情发展后才汇总逐日资金/题材信息；若按股票聚合资料而不按source_available_at与case as_of逐条过滤，会把后续叙事/公告倒灌到早期截面 | 历史公开事实的可获得时间、事后采集时间、系统当时真实采集时间是三种不同概念；当前仓库没有四只龙头及三只妖股目标区间的原始系统消费回执 | 新增U06证据包并使用published/source_available/collected时间边界；晚于as_of的记录逐条excluded_from_as_of；无历史系统receipt时只标PUBLIC_HISTORY_RECONSTRUCTION或UNKNOWN，不声称当时系统已发现/推荐；继续补历史全市场快照与单元私有回执，不调生产参数 |



| E-39 | 历史运行回执缺失被错误当成停止反事实盲测的理由 | 先前复盘把“无法证明当时实际发现/推荐”扩大成“不能继续研究策略能否发现”，偏离自学系统找不足、修复并复测的目标 | 实际历史输出证明与反事实策略能力是两种不同问题；当前代码支持ReplayContext注入facts/source_fixtures，U13支持public_history_reconstruction，但七股完整历史市场数据集和U01/U03/U06逐日fixture尚未建立 | ACTUAL_SYSTEM_OUTPUT缺回执可标UNKNOWN；COUNTERFACTUAL_REPLAY必须继续。优先多源恢复as_of市场数据，原样冻结代码参数重跑，定位数据入口/硬门槛/TopN/评分/跨单元/观察候选推荐漏斗；数据无法恢复则记DATA_CAPABILITY_GAP，不停止其他样本。规则见docs/self_learning/2026-12-23-counterfactual-replay-required.md |

| E-40 | 历史全市场重建首轮因证券代码正则过度转义而返回零证券 | Actions run 51195041851 / Job 158123534233 workflow显示success，但artifact中historical_universe_rows=0、daily_rows_returned=0、三个目标均NO_DAILY_ROW | Python raw regex写入时多保留了一层反斜线，导致BaoStock返回的sh.600000/sz.000001等证券代码均不匹配；workflow未设置覆盖率门，零行仍被当作正常退出 | 已修正为单层转义，并加入历史池非空、日K覆盖率≥90%、目标证券齐全的fail-closed质量门；artifact步骤改为always以保留失败证据。run 51195087214为修正后验证，run 51195346706为质量门版本验证；未取得有效覆盖回执前不扩展回测结论。该次零行run标INVALID，不计入数据源失败或策略漏选 |

| E-41 | 七股QTrade回放脚本无法导入历史分片加载器 | Actions run 51195881432 / Job 158126366459：`ModuleNotFoundError: No module named 'replay_qtrade_u28_universe'`，未生成artifact | 研究分支从较早基线分出，不包含main后来新增的QTrade加载脚本；本地/当前main存在不代表目标分支checkout也存在 | 已从main读取加载器`scripts/replay_qtrade_u28_universe.py`，SHA `83b7d41b6ffe674b93d014bbf6f7ad1dae3e61c7`，原样加入研究分支；workflow已包含该文件触发路径。修正后run 51195997624排队，等待实际下载、SHA校验、七股U03/U06逐日回放结果 |

| E-42 | QTrade回放中无前收盘价记录导致U03/U06比较异常 | Actions run 51195997624 / Job 158126769866：2024-11-26 U03与U06均报 `TypeError: '>=' not supported between NoneType and float`；同日覆盖集含首个有效交易记录，无法从数据集中推导前收盘价 | QTrade日线分片未直接提供prev_close/change_pct；回放脚本对没有前一有效收盘价的记录生成change_pct=null，却仍把这些行注入market_all；生产单元按真实行情字段为数值的契约比较阈值 | 已在研究脚本中将change_pct无法推导的行从U03/U06回放输入排除，并把每日期排除数写入fact quality/report；目标股票自身有效涨跌幅保留。未改生产单元代码/参数。修正后run 51196297580 / Job 158127801157 SUCCESS；七个日期的U03/U06运行均success，目标股均有有效涨跌幅。此修复仅作用于研究输入构造，未改生产单元代码/参数 |
