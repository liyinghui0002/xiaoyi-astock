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


## E-37：历史题材成员与全市场行情输入混淆（2026-12-23）

- **风险**：将当前概念成分股名单回填历史，或将概念指数历史K线误当作历史成分名单；将单只股票日K误当作历史全市场快照，会制造虚假的历史发现能力。
- **根因**：历史行情序列与历史横截面/成员关系是不同数据对象；数据源当前查询能力不等于历史版本能力。
- **规则**：U11必须保存历史成员有效期、首次公开时间、采集时间、原文/哈希及可信等级；无历史快照则UNKNOWN。U14必须保存当日全市场证券名单、证券状态、逐股行情和消费回执；单股K线只能支持个股研究，不能替代全市场扫描。
- **验证边界**：本轮已核对AKShare文档、上交所历史数据产品说明和深交所行情页面；尚未下载授权历史文件，故不宣称数据落地或回放成功。


### E-37：历史题材/行情数据回填与复权时变风险（2026-12-23）

- 问题：当前板块成分不能代表历史成分；盘后报道不能进入盘中截面；当前前复权序列会因后续公司行动变化；个股历史日线不能替代全市场横截面或当时系统采集回执。
- 处理：U11按原始发布时间记录盘中/盘后线索，未核实的历史概念成分和社媒首发标UNKNOWN；U14保留原始未复权OHLCV要求、复权因子版本和多源交叉核验要求。
- 防复发：任何历史回放必须区分source_available_at与collected_at；当前数据回查不能冒充历史消费；未取得全市场universe和每日行情时不得宣称全市场盲测完成。
- 验证边界：本轮新增研究证据包与文档；尚未下载四票完整历史行情文件，也未恢复历史全市场快照。待本轮CI回执后补记测试结果。


## E-38：单元证据暂存测试未随新增U14证据包扩展（2026-12-23）

- **现象**：新增U14历史行情证据包后，staging脚本正确暂存5个单元证据目录，但测试仍硬编码期望4个，CI在31项中有1项失败。
- **根因**：测试断言没有随新增单元证据包更新；不是暂存脚本越权或共享池污染。
- **修复**：测试期望数更新为5，并将u14_market_feed加入归属集合；继续检查每个文件的unit_id与目录名一致，并断言不创建shared_pool。
- **验证/关闭**：首次Run 51155170847 / Job 157985719388按预期暴露旧断言；修复后Run 51155473550 / Job 157986778686 SUCCESS，31/31通过。每个证据包均校验目录与unit_id一致，且未创建shared_pool。


### E-38：U14证据单元扩展后暂存测试数量断言过期（2026-12-23）

- 现象：U14证据包加入暂存目录后，Runner 51155246526 / Job 157985981088 的31项测试中，30项通过；test_evidence_is_copied_to_owning_unit_directory因旧断言仍期待4个目录、实际暂存5个目录而失败。
- 根因：测试将证据单元数量写死为4，新增U14后未同步扩展预期清单；不是证据JSON、业务分析或生产写入失败。
- 修复状态：后续分支版本已将测试预期更新为5个明确单元（U10/U11/U12/U13/U14）；Runner 51155464217 / Job 157986745185在PR head d002fecb1efc06098995fda65583d1a9756d4895通过31/31。
- 防复发：扩展暂存单元时，测试应同时断言目录数量和完整unit_id集合；仅增加数量断言不够。保留失败Run作为错误案例，不覆盖失败历史。


### E-39：候选全市场历史数据二进制未能在当前执行环境下载（2026-12-23）

- 现象：GitHub Release API可读取FREE_DATA_v0资产元数据和发布者SHA256，但当前容器下载器要求URL先由网页读取器成功打开；网页读取器无法打开GitHub二进制Release资产。GitHub连接器只支持UTF-8文本资源，不支持二进制资产下载。另一候选a-stock-quark将Parquet主体放在夸克网盘，其官方同步流程要求Node.js/Quark CLI和用户扫码授权，本环境未连接。
- 根因边界：这是当前工具/授权入口未打通，不代表候选数据不存在，也不代表候选数据内容已经验证。
- 已完成绕行：回读两候选的README、源决策、同步脚本、使用指南、License、Release API元数据和SHA声明；补充CIIS官方付费备选；把候选状态与验证步骤写入U14证据包和审计报告。
- 未完成：二进制下载、独立SHA复算、schema/行数/日期覆盖检查、与BaoStock双源抽样、历史全市场验收。
- 防复发：将“来源文档存在、Release资产存在、二进制已下载、SHA已复算、schema已核验、抽样已对账、可用于as-of回放”分成独立状态，不得跨级宣称完成。需要Quark授权时只请求用户主动扫码，不索取密码或会话秘密。


### E-40：QTrade候选历史日线缺少历史PIT可得时间证明（2026-12-23）

- 现象：QTrade数据集卡片明确historical_pit_certified=false且historical_available_at=null；Viewer可见样例的source_observed_at为2026-11-20，不能证明历史交易日当时可得。
- 根因边界：这是数据集自身的时点证据限制，不是下载失败，也不代表OHLCV一定错误。
- 处理：仅登记为公共历史日线重建候选；禁止用交易日期推定历史available_at，禁止用于证明小艺当时采集/消费；下载后仍需核验逐年文件、主键、逐日证券数量、退市覆盖和双源样本。
- 防复发：行情发生日、来源可得时间、实际采集时间、系统消费回执分字段保存；任何缺失保持UNKNOWN，不允许用当前采集时间倒填历史可得时间。


### E-40：Hugging Face历史日线候选存在明确PIT与覆盖边界（2026-12-23）

- 现象：panxy1019/qtrade发布10.8M行、4,422只证券历史日线，字段包含证券状态、ST和复权信息，容易被误判为可直接做历史全市场盲测。
- 根因/边界：数据集明确historical_pit_certified=false、historical_available_at全为空；source_observed_at是2026年批次采集时间，不是每条历史记录的原始可得时间。证券覆盖仅声明4,422只，退市/目标截面全市场完整性尚未独立核验。停牌行价格沿用停牌前值，复权字段存在缺失；license标识research-and-evaluation，授权范围需确认。
- 当前状态：已审查Dataset Card、README、Viewer样本行、文件目录和SHA256SUMS清单；未下载Parquet、未独立复算SHA、未抽样核对四只目标股票。
- 防复发：该源只能先列为日线公共历史重建候选；未确认授权、下载、哈希、schema、覆盖与双源对账前不得标为已接入。即使行情验收通过，PIT仍未认证时也不能证明历史系统当时可得/消费；停牌日收益必须按tradestatus过滤，复权缺失保留UNKNOWN。


## E-41：第三方数据集页面与底层数据授权/文件验收脱节

- 现象：Hugging Face页面显示数据卡、文件名、大小和MIT仓库标识，但manifest端点不可读取，二进制未下载。
- 风险：误把仓库代码/页面许可当成底层行情数据授权，或把文件列表当作哈希/schema验收完成。
- 当前处置：`joshuaxql/qlib_data`仅列为DOC_REVIEWED候选；Tushare上游授权、退市覆盖、历史证券池/行业有效期、公告点时均未核验。
- 防复发：代码许可与数据许可分开审查；必须下载并复算SHA、核验manifest/schema、逐日universe和样本对账后才可升级状态。未确认许可前不用于训练/发布/回放结论。


## E-42：公开Quark分享入口已发现，但自动化下载仍受运行环境限制

- 现象：a-stock-quark网站声称分享免费、无需注册；但其AI agent自动同步流程要求官方Quark Drive skill登录/扫码。当前会话没有Quark连接器/CLI，网页分享页无可读取文件内容，容器下载失败。
- 根因：公开分享链接存在，不等于当前运行环境具备可下载文件的会话/网络能力；网站宣称无需注册与CLI自动化需要登录是两种不同访问路径。
- 已完成：找到分享URL、数据门户、AI agent流程；确认2024年度日线文件大小/行数/日期范围和字段单位；明确不下载全量分钟包。
- 未完成：任何Parquet下载、manifest取得、SHA复算、schema验证、四股双源对账。
- 防复发：区分“分享入口公开”“浏览器可打开”“文件可下载”“本地哈希通过”；用户扫码只在确需官方CLI授权时请求，不索取密码或会话秘密。先取2024日线小文件验证，再扩大年份和参考表。



### E-39补充：Hugging Face resolve下载与Actions中转未打通（2026-12-23）

- 新尝试：打开Qlib数据集文件元数据页后，容器下载器仍无法取得`manifest.json`；容器内Python直连进一步报DNS解析失败。托管页面虽显示manifest与zip的SHA256/Xet hash，但这些不是本地独立复算结果。
- 中转尝试：在研究分支短暂添加只读Actions manifest下载/上传artifact workflow，并尝试将任务并入现有PR测试workflow；GitHub连接器未返回相应workflow run回执，且当前可用工具没有workflow_dispatch动作。
- 清理：已删除临时workflow并恢复原`test-pre-layout.yml`；回读确认临时下载job不再存在。没有保留未验证的自动下载入口。
- 防复发：外部数据下载替代路线必须先确认有可触发的执行入口和可回读的run/artifact receipt；只有文件页面元数据或workflow文件存在，不能算下载已执行。


### E-43：第三方历史数据下载已恢复，但全市场覆盖与历史消费证据仍未闭环（2026-12-23）

- 先前E-39/E-41/E-42记录的本地DNS和临时下载入口失败，后来通过研究分支push触发的GitHub Actions Runner成功绕行；不是绕过访问控制，也未使用用户凭据。
- QTrade 2023—2026分片、instrument_coverage、formal_coverage已下载并独立SHA256验证；四股关键日期与Eastmoney/Sina核对匹配。Qlib manifest与883MB archive已下载并独立SHA256验证，目标日线、股票池、ST、行业、PIT样本和内部checksum通过。
- 仍未解决：Qlib基础信息5,557只、日线5,490只、PIT 5,527只的覆盖差异；QTrade 4,422只是否含完整退市证券；全量文件级SHA并未全部复算；Tushare上游数据再分发权未独立审查；两数据源均不能证明小艺当年collected_at/consumption receipt。
- 防复发：下载必须绑定明确分支、push事件、run/job回执、日志、文件字节数和独立SHA；只验证目标样本不能宣称全市场ASOF_READY；PIT公告日、数据采集时间、系统消费回执必须分开保存。保留之前失败记录，不删除或覆盖E-39/E-41/E-42。


## E-44：QTrade研究脚本在Actions Runner中的导入路径与语法错误

- 失败回执：Run 51161615976曾因研究脚本未将仓库根目录加入sys.path，触发ModuleNotFoundError；Run 51161719282又因临时追加LIMITATION打印语句时字符串拼接错误，触发SyntaxError。
- 根因：本地/交互式环境可能隐式包含仓库根目录，但Actions以scripts/下文件路径执行时导入路径不同；脚本编辑后没有先做语法回读，导致错误串入验证步骤。
- 修复：研究脚本显式计算REPO_ROOT并插入sys.path；修正错误字符串并对相关脚本回读。随后Run 51162679915和Run 51163103113成功，后者完成年度分片SHA/schema、U28历史扫描与独立未来收益标签。
- 防复发：所有scripts/入口在导入core/units前显式设置仓库根目录；改动后先回读完整文件、检查语法/关键行，再push；Actions必须读取实际run/job日志，不以提交成功代替运行成功。

## E-45：U28当前top80成交额采样门漏掉低成交额早期信号

- 现象：600611首次watch/candidate发生在成交额rank346/839；000158首次watch/candidate发生在rank279/824，as-of rank1192；这些日期不在top80，因此生产采样路径不会调用单股K线分析。单股信号函数有结果，不代表单元当时实际扫描。
- 对照：600839提前341天watch且rank5，可进入top80；002261提前177天candidate且rank55，可进入top80。
- 风险：只扩大为“所有成交额≥3,000万元”宽扫描，会在四个截面产生290—369个candidate、1,058—1,543个watch，噪声过大，不能直接上线。
- 处置：研究分支已增加U28私有SQLite全市场快照事件队列（u28_market_history/u28_broad_events/u28_broad_queue），绕过top80排名门，按同slot 20日基线和60日事件窗发现异动，每轮最多10只K线复核；原active top80路径不动。该路径仍有3,000万元绝对成交额与正向涨幅门槛，不能覆盖所有慢速吸筹，后续再评估低位轮转池。
- 防复发：历史回放必须分别报告信号函数结果和生产采样门结果；未被采样标记NOT_SCANNED_BY_GATE。新路径先做负样本、阈值敏感性和轮转延迟验证，不得把量价代理写成主力吸筹或买入信号。



### E-45补充：一年前截面显示早期候选也可能是假阳性

- 2025-12-23常山北明成交额rank772、U28 score36、events_60d=1，未达到候选；宽扫描仅watch rank828。
- 2025-07-21曾有rank24候选，但后续240日收益约-49.9%。因此不能仅以“历史上曾触发候选”证明预布局判断有效。
- 防复发：每个信号必须绑定后续5/10/20/60/120/240日结果标签；未来数据只进入评价层，不得回流as-of特征或信号。负样本/假阳性与成功样本同等归档。


## E-46：U28 source_timestamp规范化后测试断言与测试文件语法短暂不一致

- 失败回执：Run 51165693593 / 51165975771出现旧断言仍期待time-only ticktime；Run 51165987866因测试文件生成时续行反斜杠转义不一致触发SyntaxError；Run 51166018628再次暴露旧断言未同步。
- 根因：实现已将source_timestamp规范为Asia/Shanghai完整ISO并增加collected_at先后校验，但测试期望未在同一提交同步更新；并行编辑时测试文件有短暂语法不一致。
- 修复：更新完整ISO断言；新增“采集早于来源时间拒绝”“当前ST状态排除旧active_watchlist”“当前快照时间无效不重发旧事件”测试；使用稳定的括号式多上下文管理器写法。随后Run 51166371265 / Job 158024605523 SUCCESS，39/39。
- 防复发：改变时间戳语义时必须同一提交更新实现、fixture和断言；任何自动生成的Python测试文件都要回读关键行并运行语法/单测；并行修改同一文件时先刷新blob SHA再更新，冲突后不得复用旧SHA。



## E-47：U28单元代码已注册但缺少独立调度入口（2026-12-23）

- 发现：registry.py已包含U28PreLayout，但ci/run_group.py的GROUPS/SCHEDULE_MAP、scheduled-run.yml cron及workflow_dispatch options均未包含U28。单元测试通过不等于具备自动运行入口。
- 影响：U28没有独立定时触发，也不会被watchdog补跑；不能宣称已持续运行。
- 修复：研究分支新增prelayout独立组、10:25 UTC+8 cron、watchdog 10:25—11:30补跑、手动dispatch选项和三项隔离测试。未把U28并入其他策略组。
- 验证：Run 51176304162 / Job 158058869042 SUCCESS，42/42；PR #33仍Draft，未合并main。真实定时触发、market_all新鲜度、UnitStore私有SQLite持久化回读和连续运行稳定性尚未验证。
- 防复发：新增单元时检查registry、GROUPS、SCHEDULE_MAP、workflow cron、dispatch options、watchdog、独立状态库、回执读取及总览文档；逐项留证。



## E-48：新增历史数据集的元数据/字段口径未核验（2026-12-23）

- 发现A：ellendan/a-share-21页面声明MIT、9,782,068行、2021-2025-02-27、4.23GB，包含DDE与主动/被动大中单字段，但可见卡片未说明资金字段供应商、定义、单位、正负号或历史可得时间；价格为前复权。
- 发现B：zcxi/suju卡片声明8,327,981行/179MB，Viewer却显示34,420,746行/627MB；样本StockCode=000001价格约3400，疑似指数或代码命名空间混入。
- 影响：两者都不能直接进入历史盲测或U13资金判断。B暂缓接受；A仅作为U13候选，未下载。
- 处理：在U13/U14证据JSON和数据源审计报告中分级登记；未把页面预览误报为已下载/已验证。
- 防复发：先核验卡片与Viewer一致性、代码语义、schema、数据源、字段定义、授权、SHA和目标样本对账；任一不一致先隔离，不用作信号输入。



## E-49：U14主板日线候选存在证券范围与停牌/ST字段缺口（2026-12-23）

- 新发现ellendan/a-share-prices：页面声明2005-01-04至2026-03-03、10,946,343行、2.79GB、不复权价，并给出SHA256声明。
- 卡片描述A股主板市场；Viewer market只有一个类别。2025-04-05数据源切换后is_st/avg_price不再提供；is_paused缺失，卡片说明仅包含未停牌记录。
- 影响：不能作为完整沪深北全市场universe，也不能把缺行推断为停牌；无法单独用于2026-09截面。
- 处理：登记为U14辅助交叉核验候选；未下载、未复算SHA、未样本对账。需验证主板范围、代码日期唯一性、目标股覆盖、原始价格和成交额单位。


## E-50：U28独立定时入口与运行状态持久化必须区分“分支实现”和“生产生效”（2026-12-23）

- 现象：U28研究分支已增加`prelayout`独立组、工作日10:25（UTC+8）cron、watchdog补跑和workflow_dispatch入口；但README/研究说明仍残留“未加入定时分组”的旧状态，容易造成文档互相矛盾。
- 根因：代码入口先完成，多个说明文件未同步；GitHub Actions的`schedule`只会在默认分支包含workflow变更后触发。
- 初始核实：PR #33为Draft/open，head分支`gpt/pre-layout-radar-u28-20261223`，当时未合并main。此状态已于2026-12-23被后续合并回执取代。
- 持久化路径：U28业务状态写入`data/units/u28_pre_layout/state.sqlite`；现有`ci/snapshot.py`会把每个单元的`state.sqlite`纳入`runtime-data`快照（仅排除U08私有持仓目录），不复制`state.test.sqlite`。新增测试验证该复制边界；仍需真实Runner运行后核验runtime-data回读。
- 已有验证：调度隔离Run 51176304162 / Job 158058869042 SUCCESS（42/42）；研究CI Run 51177883147 / Job 158064383853 SUCCESS；状态快照隔离回归Run 51185141916 / Job 158089565169 SUCCESS。随后PR #33于2026-12-23合入main（merge `86d47df146ef81477223b9bf4895bd4fd168828a`），最终CI Run 51186030183和51186040815均45/45。当前尚无该merge commit的U28 schedule生产run证据。
- 防复发：每次新增单元必须同时检查registry、独立GROUPS、SCHEDULE_MAP、workflow cron、dispatch、watchdog、私有状态快照、README/PROGRESS/blueprint/ERRORS；分别记录代码测试、手动测试、schedule触发、跨运行持久化回读，不得混为一项。

## E-51：PR #33与main并发新增同名U28测试文件造成合并冲突及修复验证（2026-12-23）

- 现象：用户授权合并PR #33后，GitHub拒绝合并，返回405 `Pull Request has merge conflicts`。核对发现main比PR分支多1个提交`1ac3f087`，该提交新增`tests/test_pre_layout_signal.py`，PR分支也新增同一路径，造成add/add冲突。
- 处理：以main最新HEAD `1ac3f08704f426fa659c19e107ac26ab2b6e5feb`为父提交，保留PR完整文件树并合并双方测试用例；未改正式U01–U27策略逻辑。第一次合并测试回执暴露新增测试方法缩进错误（Run 51185938626/51185926007）；根据日志从原始PR文件重建测试文件并保留双方15个测试方法。
- 最终验证：U28研究workflow Run 51186030183 / Job 158092647739 SUCCESS，45/45；PR单测Run 51186040815 / Job 158092682219 SUCCESS，45/45。
- 最终动作：PR #33 squash merge成功，merge commit `86d47df146ef81477223b9bf4895bd4fd168828a`。main已包含`prelayout`独立组、工作日10:25 cron、watchdog补跑、workflow_dispatch和U28私有状态快照规则。
- 仍待：首次schedule生产run、market_all新鲜度、U28私有SQLite跨workflow回读、20日基线预热、队列积压与连续稳定性验收。
- 防复发：合并前必须重新读取main最新HEAD并compare PR head；同路径双新增文件必须做内容级合并；冲突修复后先等CI并读取失败日志，不能直接重试合并。

## E-52：U28 watchdog将“启动过”误判为“观察完成”（2026-12-23）

- **现象**：原`catchup_plan`仅检查当日是否存在`group=prelayout`回执。即使U28因`market_all`缺失/过期、无有效ticktime或全市场快照零写入而返回`insufficient_data`/`partial`，watchdog也会停止补跑；另一个问题是watchdog自身补跑成功的回执没有映射回`prelayout`完成状态，可能在窗口内重复启动。
- **根因**：把workflow/分组执行记录等同于业务观察完成；没有校验U28实际数据日期、全市场快照持久化行数和补跑回执归属。
- **修复（已合入main，CI已通过）**：新增`_prelayout_observation_complete`，要求normal模式、U28状态success、`fact_date`等于当日、`broad_path_status`为ready/warming_up且`broad_snapshot_rows_written>0`。缺源、旧日期、零写入或失败状态继续在10:25—11:30窗口补跑；watchdog成功补跑回执也会计入prelayout完成状态，防止重复运行。
- **回归测试**：新增4项，覆盖旧日期数据继续补跑、零快照写入继续补跑、watchdog成功回执抑制重复运行、schedule成功回执抑制补跑。 Actions Run 51187229064 / Job 158096808577 SUCCESS，49/49通过。
- **验证边界**：历史状态：修复最初位于分支`gpt/u28-watchdog-data-ready-20261223`，PR #36曾为Draft；Actions Run 51187229064 / Job 158096808577 SUCCESS，49/49通过。后经用户授权转Ready并于2026-12-23 squash merge至main，merge commit `9ff5ccbf5356409793c6a175527f9837e1e4513f`；最新CI Run 51187464230 / Job 158097616416 SUCCESS，49/49。代码修复已上线；首次生产schedule运行及跨workflow状态恢复仍待实际验收。
- **防复发**：自动任务必须按业务回执与数据质量判断是否完成，不能只看workflow触发或日志文件存在；补跑执行结果必须回写为对应逻辑组的完成凭证。


### E-52 状态回读（2026-12-23）
- PR #36已由用户明确授权转Ready并合并；merge commit `9ff5ccbf5356409793c6a175527f9837e1e4513f`，main HEAD回读与该提交一致。
- 旧记录中“Draft/尚未合并main”是合并前历史状态，不代表当前状态；修复现已进入main。
- CI 49/49仅证明回归测试通过，不等同生产schedule成功；首次自动运行、快照持久化及跨workflow SQLite恢复仍待运行证据。


## E-53：U28快照先行观察与优先复核推荐需要分箱（2026-12-23能力增强）

- **发现**：U28已有私有SQLite快照历史、事件队列、待复核队列及通用UnitStore的watch/candidate/recommend箱能力，但全市场快照先行线索主要体现在专用队列/共享池摘要中，未全部进入U28统一观察箱；U28 analyze结果也没有独立recommend输出。
- **处置**：研究分支将全市场先行异动追加进入U28自己的watch观察箱；candidate继续作为中间层；新增recommend优先复核箱，默认阈值62分且可配置，只从满足U28候选条件的对象中晋级。recommend必须保留理由、评分、证据、风险和失效条件。
- **边界**：recommend仅代表U28内部优先跟踪/补充公司、题材、资金等独立证据，不代表跨单元确认、买入信号或自动下单；未接入的公司/题材/筹码/资金证据不得伪造，缺失保持UNKNOWN。原Top80路径、全市场事件队列、生产调度和其他单元行为不变。
- **验证**：新增测试覆盖观察箱快照先行线索、候选晋级推荐箱及低于阈值不晋级；PR #37 Actions Run 51193429043 / Job 158118047391 SUCCESS；PR #37已合并main，merge commit `bd8abb5f8f6e4a0f39440856b64022f243cc6ba9`；生产真实观察及跨workflow SQLite回读仍待验收。

## E-66：七股QTrade事后重建被误称为历史盲测（2026-12-23）

- **影响运行**：QTrade七股U03/U06回放Run 51196297580 / Job 158127801157；14次测试模式单元调用成功，但不构成严格历史盲测证据。
- **违规事实**：
  1. runner显式设置`require_collected_by_asof=False`，允许2026年事后下载的历史数据进入2024/2025 as_of；
  2. 将历史交易日15:00人为写入`source_available_at`，没有原始来源发布时间/可用时间证据；
  3. 使用2026代码基线，不能证明策略代码在历史as_of时已存在；
  4. QTrade约4,422只覆盖集没有证明包含该日全部上市/停牌/退市证券，不能支持全市场漏选结论。
- **根因**：把“数据日期是历史日期”误当作“当时可用”；把“事后公开历史反事实”与“严格点时历史复现/当时系统已知”混为一谈；回放上下文允许布尔参数关闭采集时间门，来源可用时间还会回退到source_timestamp。
- **纠正处置**：
  - 七股结果降级为`RETROSPECTIVE_EXPLORATION_ONLY`，不得用于证明历史系统发现、推荐、提前量、漏选率或策略收益；
  - 新增独立PIT回测机制`research/pit_backtest/`，区分STRICT_ARCHIVED、PUBLIC_RECONSTRUCTION、PROXY_RECONSTRUCTION；
  - 区分historical_code与current_rules_counterfactual；
  - 特征/未来标签分离，source_available_at独立校验，哈希固定，执行网络阻断；
  - `core/replay.py`拒绝`require_collected_by_asof=False`，移除source_timestamp可用时间回退，拒绝无时区时间。
- **预防规则**：历史数据的data_date、source_published_at、source_available_at、collected_at、first_seen_at必须分列；缺来源可用时间不得猜测；事后采集只能进入PUBLIC_RECONSTRUCTION；代理可用时间必须进入PROXY_RECONSTRUCTION；当前代码回放历史只能称当前规则反事实；没有单元消费回执不能声称历史系统实际知道。
- **验证边界**：PIT基础引擎与回归测试已提交研究分支；GitHub Actions精确SHA测试结果尚待回执。U01/U03/U06真实适配、点时universe、历史板块/资金/舆情时间线、成本模型和样本外验证尚未完成。未改main、生产策略、生产调度或真实交易行为。

## E-67：PIT回测首轮测试契约不一致（2026-12-23）

- **失败运行**：PIT workflow Runs 51197435082、51197481770、51197496133、51197545687、51197566527、51197580041、51197791892、51197804358；这些run对应不同中间SHA，均未作为通过证据。
- **根因一**：测试预期所有证据被拒绝时仍返回含rejected_features的诊断manifest，但引擎初版直接抛出`no_point_in_time_feature_evidence_accepted`，使拒绝原因无法回读。
- **根因二**：重复symbol/field版本异常在逐条try中被捕获为普通rejected row，未升级为整个截面冲突。
- **根因三**：测试断言仍使用旧字段名`actual_system_knowledge_proven`，与已纠正的`actual_system_consumption_proven`不一致；proxy缺失假设的预期错误码与实际分层顺序不一致。
- **修复**：全量拒绝时返回`status=no_eligible_features`诊断manifest，执行阶段拒绝空特征；同一symbol/field重复版本在截面级fail closed；统一测试字段与proxy错误码。
- **最终验证**：Actions Run 51198119093 / Job 158134024822，精确SHA `46be16af8f54d39256fba85d3ae5020a3c519aca` SUCCESS，41/41通过（25 PIT引擎、11 ReplayContext、2同步单元回放、3证据时间完整性）。
- **防复发**：输入质量门拒绝数据时必须保留可回读的拒绝清单；截面级冲突不得降级成普通缺失；测试字段变更需全仓搜索并同步更新；每次以Actions实际tested SHA作为验证对象。

### E-67后续扩展验证（2026-12-23）

- 在首次41/41基础验证后，继续补入UnitBase真实适配器、ReplayContext三种证据模式、来源消费回执和as_of虚拟时钟。
- 最终Actions Run `51198956970` / Job `158136804924`，精确SHA `d6b2ab828412c2c39b1f1c1ed387dc320f50a7bc` SUCCESS，47/47通过（PIT引擎25、ReplayContext 15、同步单元回放2、证据时间完整性3、UnitBase适配器2）。
- 适配器只用fixture单元验证；U03/U06真实历史输入和U26标签账本迁移仍未完成，不能扩大验证结论。

## E-68：U26 OutcomeLabel迁移首轮测试在文件关闭后重复flush（2026-12-23）

- **失败运行**：PIT workflow Runs 51199606497、51199619063、51199718098、51199727658；U26的3项测试均在`stream.flush()`处报`ValueError: I/O operation on closed file`。
- **根因**：`with cases_path.open(...)`退出后又执行`stream.flush()`；with退出时文件已自动flush并关闭。
- **修复**：移除with块外重复flush，保留上下文管理器自动flush/close；OutcomeLabel账本自身仍在append函数内显式flush+fsync。
- **最终验证**：Actions Run 51199828043 / Job 158139771735，精确SHA `d849e749c9e6a4982437313abec764ee020b4709` SUCCESS，53/53测试通过；U26六项测试覆盖成熟标签、无标签pending重试、旧无证据结果降级、未来标签不可提前读取、账本幂等和哈希篡改拒绝。
- **边界**：这证明U26安全消费端可用，不证明真实历史OutcomeLabel已生成或生产账本已填充；未改main或生产调度。


## E-93：七股T-20至T+20回放报告读取SQLite行对象时调用字典接口（2026-12-23）

- **失败运行**：Actions Run 51202528573 / Job 158148896391；QTrade五年分片下载与SHA校验通过，前12个交易日U03/U06均成功，但报告汇总在读取U03观察箱时中断，未生成报告artifact。
- **错误**：`AttributeError: 'sqlite3.Row' object has no attribute 'get'`，位置为`scripts/replay_seven_stock_pit_proxy.py::box_for_target`。
- **根因**：`UnitStore.box_events()`返回sqlite3.Row；新回放脚本误按普通dict使用`.get()`，没有沿用其真实返回类型契约。
- **修复**：改为读取`row.keys()`并按键索引；对可选字段先检查键是否存在，避免假设SQLite行对象实现dict接口。
- **修复后验证**：修复提交`615fea8108fd774eb42ae8a2547d3700622c72de`；Actions Run `51202798407` / Job `158149797015` SUCCESS，完成7组各41个交易日窗口、170个唯一as-of截面，U03/U06各170次测试模式调用全部success；artifact `17609201220`，ZIP SHA256 `31fd80d55fc7c32f5c6ef89af3c3dea05d7bc75a5aa6e60b1fb33d8b38f1de69`。精确测试代码SHA为`615fea8108fd774eb42ae8a2547d3700622c72de`。
- **防复发规则**：跨层读取UnitStore/SQLite返回值前先核对真实类型与字段契约；测试/回放脚本同时覆盖sqlite3.Row和普通dict输入，不可凭外观假设对象方法。


## E-94：多单元证据时间校验器遇到unknown时间占位符时未受控报错（2026-12-23）

- **失败运行**：PIT CI Run 51203924166 / Job 158153545118；U28 isolated unit tests Run 51203924092 / Job 158153544390。两项均在ReplayEvidenceTemporalIntegrityTests失败，PIT引擎、ReplayContext及其他单元测试本身通过。
- **错误**：u13_fund_flow.json新增日出东方龙虎榜点观察将source_available_at写为字符串unknown；validate_replay_evidence.day()直接调用date.fromisoformat，抛出ValueError，未将非法时间作为可诊断校验错误返回。
- **根因**：证据层允许保留“首次发布时间未知”的研究事实，但校验器未处理非法/未知时间值；同时未知时间不能被当作历史可用时间。
- **修复**：该记录改为本次首次核验日2026-12-23并标记excluded_from_as_of=true、availability_basis=first_verified_in_research_on_2026-12-23；不会进入2024-11-21截面。U14三条QTrade代理记录的case.as_of同步改为下一交易日决策日期。校验器增加ISO日期解析失败的结构化错误，新增unknown时间回归测试。
- **最终验证**：Chronology Run 51206029385 SUCCESS；PIT CI Run 51209768053 SUCCESS（68项分组测试全部通过）；U28 isolated tests Run 51209768209 SUCCESS（107/107）。
- **防复发规则**：未知来源时间只能保留为UNKNOWN并排除对应历史as_of，不能填成data_date或随意猜时间；校验器必须把无效时间转成明确错误，不得因解析异常中断整个诊断流程。


## E-95：U13部分状态测试错误地从运行回执读取boxes字段（2026-12-23）

- **失败运行**：PIT CI Run 51205117149 / Job 158157535932；U28 isolated tests Run 51205117031 / Job 158157535931。PIT引擎25项、ReplayContext 15项及新增U10/U12部分状态测试均通过；仅新增U13测试报KeyError。
- **错误**：测试尝试读取receipt["boxes"]["watch"]，但UnitBase运行回执不直接返回boxes；单元结果保存在该单元自己的UnitStore中。
- **根因**：测试未遵循既有单元输出契约，混淆运行回执与单元本地观察箱持久化结果。
- **修复**：改为按receipt.run_id调用unit.store.box_events("watch")回读本次运行输出，再验证UNKNOWN换手字段。
- **最终验证**：PIT CI Run 51209768053 SUCCESS（含U26/ReplayContext/单元回放回归）；U28 isolated tests Run 51209768209 SUCCESS，107/107。
- **防复发规则**：验证单元结果必须从UnitStore按本次run_id回读；receipt只用于运行状态、覆盖率和回放证据，不假设其包含boxes内容。


## E-96：七股多单元锚点脚本误把完整QTrade快照当作七股样本（2026-12-23）

- **发现运行**：Multi-unit Run 51206546358 / Job 158162339248 SUCCESS，但回读artifact发现U11 evidence fact的missing_symbols包含整个4,422只QTrade覆盖集，U10 fallback实际处理的是市场成交额前7而非指定七股。
- **错误定性**：该Run只证明U10/U11/U12/U13在4,422只快照上的部分代码路径可运行，**不作为七股多单元回测结果**；artifact保留但标记为scope-mismatch exploratory。
- **根因**：脚本误以为replay_seven_stock_pit_proxy.build_snapshots()返回目标股子集；实际返回指定日期的全覆盖行情快照。run_slice未按七个目标代码过滤。
- **修复**：run_slice显式按TARGETS七个code过滤；U10/U13排名限定在七股样本内，报告明确声明不是全市场排名。修复提交710172cd396aa922c7a155d8e2721d368d32a4a5。
- **最终验证**：修复后最新Run 51209933444 / Job（seven-stock-multiunit-anchor）SUCCESS；7只目标股×7个锚点+1个605199盘后追踪，共8个as_of切片、32次U10/U11/U12/U13独立测试模式调用；每个切片7/7目标代码齐全；9/9未来证据排除检查全部为true；artifact 17611341870。
- **防复发规则**：函数名build_snapshots不能推断返回范围；每次研究样本回放都必须显式校验输入证券集合、样本数量、目标覆盖清单，并把scope写入artifact；市场全量与目标样本不得混称。


## E-97：U10-U13历史证据适配首轮违反UnitStore箱体契约（2026-12-23）

- **失败运行**：PIT CI Run 51205996557、U28 isolated tests Run 51205996545；新增历史证据消费测试出现KeyError/空回读。
- **错误一**：U11/U12/U13把无分数的历史证据写入自定义box名（raw/history以外的background、historical_flow等），但UnitStore只接受既定箱体和history sidecar，导致结果未持久化。
- **错误二**：测试把independent_score误读为score，且U10状态预期未按实际成功/失败的source数量校准。
- **错误三**：研究证据fact是可选输入，却被加入mandatory uses_facts，会把正常生产模式下不存在的研究fact误报为必需依赖。
- **修复**：U11无分数题材证据、U12公司背景、U13历史资金点观察统一写入UnitStore支持的history sidecar；UnitBase.report增加history回读。U10/U11/U12/U13历史证据fact保持optional；core/facts.py与core/replay.py增加required=False，可选缺失进入optional_missing，不污染missing_or_blocked。U10任一公告源失败即partial；U12缺历史估值/公司档案字段即partial；U13缺分钟/资金字段或历史流证据即partial；不把缺失解释为0或无风险。测试按run_id从UnitStore回读，并使用实际independent_score字段。
- **最终验证**：PIT CI Run 51209768053 SUCCESS（68项分组测试）；U28 isolated tests Run 51209768209 SUCCESS（107/107）；七股多单元回放最新Run 51209933444 SUCCESS，32次独立单元调用。
- **防复发**：新增证据只允许进入UnitStore已有box或history sidecar；研究fact缺失必须区分optional_missing与required missing；测试必须回读本次run_id的实际持久化结果，不能猜receipt结构或自定义箱体名。


## E-98：U03/U06前向收益的入场价早于09:35决策时点（2026-12-23）

- **发现运行**：U03/U06七股逐日代理回放Run 51202798407。策略决策as_of为数据日D下一交易日09:35，但旧forward_outcomes以D日收盘价作为entry，再计算D+1起的T+5/T+10/T+20结果。
- **影响范围**：前向收益/MFE/MAE仅作为独立outcome展示，未传入U03/U06特征或推荐；但entry价早于decision_as_of，不能解释为09:35后可执行的交易收益，旧收益数字降级为signal-day-close retrospective outcome，不作为可执行回测收益。
- **根因**：信号数据日、决策时间、入场时间、结果起始时间被混为一体；日线数据没有09:35成交价，不能假装有盘中成交。
- **修复方案**：以决策所在交易日收盘价作为延迟入场代理（decision=09:35，entry=当日收盘）；T+1/T+3/T+5/T+10/T+20从入场后的下一交易日开始；label_available_at设为结果结束后的下一交易日09:30代理。另生成独立PROXY_RECONSTRUCTION OutcomeLabel面板，使用PITBacktestEngine验证成熟时间，但不写入validated ledger、不晋升U26学习。
- **实际成交边界**：这仍不是09:35可成交价；若要测量实际09:35入场，必须补齐分钟级价格/成交量数据。当前日线代理只能证明延迟收盘入场假设下的结果。
- **最终验证**：U03/U06重跑Run 51208775853 SUCCESS；170个唯一as_of、287个股票—交易日样本；生成1,435条PROXY_RECONSTRUCTION标签（T+1/T+3/T+5/T+10/T+20各287条），PIT时间验证1,435 accepted / 0 rejected；evaluation_as_of=2026-11-20T23:59:59+08:00；Artifact 17611770304。标签只写独立proxy_outcome_labels.jsonl，不进入validated OutcomeLabel ledger或U26。PIT CI Run 51209768053 SUCCESS（68项）；U28 Run 51209768209 SUCCESS（107/107）。
- **防复发**：所有回测必须分开保存signal_as_of、entry_time/price、outcome_start/end、label_available_at；标签未成熟不得评估；outcome数据不得进入策略features。


## E-99：OutcomeLabel结果区间时间缺少时区（2026-12-23）

- **失败运行**：PIT CI Run 51208589268、U28 isolated tests Run 51208589261；新增延迟入场标签测试失败，校验返回outcome_start_timezone_required。
- **根因**：日线bar的outcome_start/outcome_end只写YYYY-MM-DD，OutcomeLabel契约要求明确时区的时间点，不能用日期字符串猜测日内时间。
- **修复**：结果起止统一记录为交易日15:00:00+08:00；label_available_at仍为结果结束后下一交易日09:30:00+08:00。修复提交0669108a084e3bce24cf14f14cc78cec048a1b8e。
- **最终验证**：PIT CI Run 51209768053 SUCCESS（68项分组测试）；U28 isolated tests Run 51209768209 SUCCESS（107/107）。
- **防复发**：OutcomeLabel的signal_as_of、outcome_start、outcome_end、label_available_at必须使用明确时区的ISO时间；日期型日线收盘统一显式映射到15:00 Asia/Shanghai。


## E-64：Qlib延迟入场T+20输入窗口少一根前向K线（2026-12-23）

- **发现**：首轮Qlib七股导出Run 51219661478 / Artifact 17616180553导出T-20至T+20共41根K线。PIT前向标签的入场为决策日D+1收盘，T+20结果还需要入场后20个交易日，即信号数据日D+21；41根窗口只够T+19，不能用于Qlib侧T+20复核。
- **影响**：首轮41根Artifact仅用于T+1/T+3/T+5/T+10交叉比较；未把它用于T+20标签或U26学习。不得把首轮窗口称为完整T+20输入。
- **根因**：窗口按信号日T+20截断，没有把延迟入场日计入前向期限。
- **修复**：Qlib导出窗口改为T-20至T+21，共42根交易日；每只股票严格断言42根，否则失败。脚本与说明见独立研究分支gpt/qlib-seven-stock-export-20261223。
- **验证**：最新Run 51220086566 SUCCESS；Artifact 17616250194；ZIP SHA256 3ae548fa13b810a0d186df6867968acfe7c21e9fb615ae3eacf3c99d8087bfa8；JSON SHA256 1b6a52142e5e28e033fe0cbcace90447ce1eacfdbdd4476392b3ce226683d26d；7只股票、每只42根，共294根。与QTrade Run 51208775853 / Artifact 17611770304对比，7只×T+1/T+3/T+5/T+10/T+20共35组，收盘收益、MFE、MAE均在百分比保留两位小数后完全一致；3个重叠锚点OHLC、成交量、成交额和前收盘核验全部匹配。
- **证据边界**：这是两个历史数据集的价格路径一致性核验，不证明来源完全独立（上游独立性未审计），也不证明小艺当时采集/消费；两套输入均为PROXY_RECONSTRUCTION，不能升级为STRICT_ARCHIVED或策略有效性证明。Qlib导出仅包含七只目标股窗口，不替代全市场U03/U06扫描池。
- **防复发**：任何延迟入场前向标签必须按“信号日D + 决策/入场日D+1 + 入场后h根结果”计算窗口；T+h至少需要D+1+h的日线数据，并对每只股票的有效bar数做断言。


## E-65：Qlib日线归档不含U06所需换手率/流通股本字段（2026-12-23）

- **发现**：Qlib七股导出Run 51220692028 / Artifact 17616346297检查可选字段turnover_rate、turnover_rate_f、float_share、free_share；七只目标股四个字段全部为null。
- **已确认字段**：circ_mv与total_mv存在；官方Tushare daily_basic文档说明circ_mv单位为万元、float_share/free_share单位为万股，turnover_rate与turnover_rate_f分别以流通股/自由流通股为分母，接口更新窗口为交易日15:00—17:00（来源：https://tushare.pro/document/2?doc_id=32）。
- **影响**：Qlib的circ_mv可按U06代码的nmc输入单位（万元）提供流通市值代理；但没有float_share/free_share或turnover_rate，不能可靠推导U06换手率。不得用volume/circ_mv直接冒充官方turnover_rate，也不得把缺失值填0后把评分当完整。
- **处理**：U06仍只报告硬门排名/部分证据，不解释完整评分；寻找带历史换手率与股本字段的第二来源（如经过验证的历史daily_basic/Eastmoney数据），明确单位、发布时间和as_of，再单独接入。
- **验证**：Qlib Run 51220692028 SUCCESS，Artifact 17616346297；7/7目标股可用circ_mv，但4个可选换手/股本字段0/7非空。
- **防复发**：换手率必须来自直接字段或经分母股本单位验证的公式；流通市值不能替代流通股数。字段缺失时保持UNKNOWN/PARTIAL，不得伪造0值完整分数。


## E-69：七股U06换手率第二来源补齐（目标样本级，2026-12-23）

- **来源**：AkShare 1.20.74 stock_zh_a_hist_em（Eastmoney历史日线）+ Qlib circ_mv；均为公开历史重建，无原始item级source_available_at。
- **验证运行**：AkShare Run 51222117371 SUCCESS；Artifact 17616512749；JSON SHA256 6f12fb0e1b584813955edb3434a8a17d0a98a655723f1ee8182b4137570ae20f；7只目标股×42根=294根，换手率294/294非空。
- **跨源结果**：7只股票的42根日期全部与Qlib对齐；OHLC、volume（AkShare原始成交量×100与Qlib shares）、amount全部匹配；T+1/T+3/T+5/T+10/T+20共35组收盘收益/MFE/MAE全部在两位小数后匹配QTrade。
- **U06目标输入**：7个锚点换手率分别为大众交通27.11%、拓维信息9.22%、四川长虹7.60%、常山北明22.20%、日出东方21.87%、葫芦娃3.67%、九阳股份3.85%；Qlib circ_mv（万元）可作为nmc目标字段。
- **002467运行回执核验**：2026-12-21 AkShare换手38.04% vs U13私有记录38.04068%，差0.00068个百分点；成交额差0.03元；涨幅6.47% vs 6.468%。这验证U13量价字段高度一致，但不补足主力净流入/龙虎榜证据。
- **边界**：仅7个目标股票有完整历史换手率，不能据此给4,422/5,490只全市场股票计算完整U06分数/排名；全套数据仍为PROXY_RECONSTRUCTION，不证明小艺历史采集/消费，也不证明策略有效。
- **下一步**：先做七股target-only U06评分诊断并标明universe_partial；并行评估将Eastmoney历史turnover字段纳入U14可选来源。全市场排名必须等全市场覆盖，不得用7股排名冒充全市场排名。


## PIT/U28适配器测试夹具纠正（2026-12-23，非生产故障）

- **失败运行**：PIT CI Run 51228373882 / Job 158235357396；新增 `test_u28_pit_adapter.py` 时在构造U28PreLayout(mode=test)阶段出现 `sqlite3.OperationalError: unable to open database file`。
- **根因**：测试将 `core.unit.unit_dir` 替换为临时路径函数，但没有先创建对应单元目录；UnitStore按契约直接连接SQLite文件，故测试夹具路径不存在。
- **修复**：测试夹具的 `isolated_unit_dir` 先 `mkdir(parents=True, exist_ok=True)`，再返回路径；没有修改U28生产逻辑、UnitStore或生产状态。
- **复验**：PIT push Run 51228466088 SUCCESS；PR validation Run 51228472695 SUCCESS；U28 isolated Run 51228472701 SUCCESS（108/108）。
- **性质与边界**：这是研究测试夹具缺陷，不是生产运行故障；保留失败Run作为历史记录。由于全局ERRORS编号登记表目前在父线PR #42且其E编号尚待跨分支统一，本次先按测试夹具纠正记录，合并前必须按 `docs/error-id-registry.md` 最新版统一编号，不在旧分支擅自复用编号。

## E-70：U26多AI反馈入口代码生成时字符串转义错误（2026-12-23，已修复）

- **现象**：PR #38首次接入U26反馈入口后，Python测试工作流失败；失败提交`e0c3b32a1dba371916463ba76e4f671e262626ee`对应PIT CI Run `51230667229`、U28单元测试Run `51230667115`。失败步骤分别为PIT temporal safety tests与isolated unit/replay tests。
- **根因**：通过GitHub文件更新接口生成Python方法时，docstring和路径字符串保留了多余反斜杠，形成无效Python语法；属于代码生成转义层错误，不是反馈账本逻辑或U26 PIT OutcomeLabel逻辑问题。
- **修复**：回读`units/u26_learning.py`原文，定位并移除错误转义后重新提交；修复提交`3c38bc0d174cab0229e207f9a4177e5b8d2937b5`。
- **验证**：修复后PIT CI Run `51230682791` SUCCESS；U28 isolated unit tests Run `51230682793` SUCCESS。两项均针对修复后的同一HEAD SHA。
- **防复发**：通过API或脚本生成代码后，立即fetch回读目标文件并检查实际转义/缩进，再触发CI；首轮失败必须读取失败步骤，不能把后续成功覆盖失败历史。


## E-72：U10–U13七股锚点回放适配器迁移中的换行转义残留（2026-12-23，已修复）

- **现象**：U10/U11/U12/U13七股锚点回放首次切换到PIT manifest adapter后，Actions Run `51231119764` / Job `158244460511`在执行脚本时失败；日志明确报`SyntaxError: unexpected character after line continuation character`，定位到回执字典中的字面量`\\n`。
- **根因**：代码更新字符串把期望的实际换行写成了反斜杠+n两个字符；本地回读检查未覆盖该行，CI在脚本入口执行时发现。
- **修复**：回读文件并将字面量`\\n`替换为实际换行，修复提交`4b59914af7d329627a327a27003e4b6960c6b517`。
- **验证**：后续原始fact元数据修复后，U10/U11/U12/U13锚点回放Run `51231352989` SUCCESS；证明语法修复和该分支入口在修正后的完整执行链路通过。此前失败run保留，不以新run覆盖历史。
- **防复发**：生成Python代码时优先使用完整原文模板；提交前回读变更区块并检查反斜杠、引号、缩进；脚本类任务除通用单测外，必须运行对应真实入口workflow。


## E-73：PIT adapter拒绝重新生成的fact身份/采集时间元数据（2026-12-23，已修复）

- **现象**：U03/U06七股代理回放Run `51230959967`失败，错误为`fact_metadata_mismatch:market_all:collected_at`；U10/U11/U12/U13锚点回放Run `51231151827`失败，错误为`fact_metadata_mismatch:historical_bulletins:fact_id`。
- **根因**：迁移脚本建立EvidenceRecord时重新生成了`evidence_id`或`collected_at`，与其携带的原始fact中的`fact_id`、`collected_at`不一致。PIT adapter按设计拒绝这种元数据不一致，防止证据身份/采集时间被重写。
- **修复**：两个脚本均改为直接沿用原始fact的`fact_id`、`collected_at`，并使用原fact时间构造EvidenceRecord；没有放宽adapter校验。修复提交：U03/U06 `458252c8bda6c5f03e0572ac02c8d71889e02a94`；U10–U13 `8c439c728b702de9af173d0fde067fabe2c2a490`。
- **验证**：U10/U11/U12/U13锚点回放Run `51231598054` SUCCESS；U03/U06七股代理回放Run `51231598152` SUCCESS，170个唯一as_of、U03/U06各170次mode=test执行全部success。两条入口均通过原始fact元数据一致性校验。
- **防复发**：manifest只能包装原始fact，不得重新生成证据ID、采集时间或来源身份；适配器metadata mismatch是正确保护，不可通过删除比较或放宽时序门禁绕过。


## E-74：U03/U06切换PIT adapter后报告仍引用已删除的ReplayContext变量（2026-12-23，已修复）

- **现象**：七股U03/U06代理回放在完成单元执行后生成报告时失败，Actions Run `51231345327` / Job对应脚本日志报`NameError: name 'u03_ctx' is not defined`；原脚本改用`run_unit_with_pit`后已不再创建`u03_ctx`对象，但报告仍读取旧变量。
- **根因**：执行入口迁移后只替换了运行段，报告段未同步迁移到adapter返回结构，属于调用方残留引用。
- **修复**：报告改从`pit3/pit6['replay_receipt']`读取网络边界回执，并记录每个单元的PIT manifest SHA；提交`22e3c3203416e33e6432aa68a812064deb2cea04`。
- **验证**：修复后七股代理回放Run `51231598152` SUCCESS；报告从PIT adapter回执读取网络边界，并记录U03/U06各自manifest SHA。
- **防复发**：迁移API时全文件搜索旧变量名/旧对象引用；除单元运行段外，报告、审计、产物字段也必须同步改为新接口返回结构。


## E-71：U06七股诊断绕过全市场Top40上游门（2026-12-23，已修复）

- **现象**：首轮U06 target-only条件评分诊断将7只目标股单独送入评分，没有先执行真实流程的全市场硬门/Top40筛选；日出东方即使全市场硬门排名74，仍在孤立样本中产生了高分结果，容易被误读为U06实际候选或推荐。
- **根因**：诊断只验证了U06评分函数，不复现上游全市场候选门，导致局部样本评分越过真实业务前置条件。
- **影响边界**：错误仅属于研究诊断解释，不是U06生产代码行为；孤立样本分数已降级，不作为历史发现证据。
- **修复**：先以QTrade 4,422证券代理全市场硬门排名，只有rank≤40的目标才调用U06评分；日出东方rank74正确排除。修订诊断Run `51222872409` SUCCESS，Artifact `17616557279`。
- **验证限制**：只有7只目标股的换手率/nmc字段可用；结果仍是PROXY_RECONSTRUCTION、target-only条件评分，不是全市场U06完整分数或策略有效性证明。
- **防复发**：单元诊断必须复现完整上游门、排序和筛选链；不能把单元内部评分函数的孤立结果当作真实业务流程结果。


## E-75：U28跨单元研究回执账本换行转义导致JSONL记录粘连（2026-12-23，已修复）

- **现象**：新增U28跨单元PIT研究入口的失败隔离测试时，第二条研究记录写入前读取已有账本发生`json.decoder.JSONDecodeError: Extra data`；Actions Run `51232732277` / `51232732333`失败，均定位到`test_u05_and_u06_reuse_the_same_pit_adapter_independently`。
- **根因**：JSONL追加代码把换行写成了字面量反斜杠+n，导致多条JSON对象粘连在同一行；首次记录能写入，第二次读取时才暴露。
- **修复**：将写入分隔符改为Python实际换行字符，提交`5762e845fffe88d310cbcbd7bf8fa31f9e7507fd`；保留失败运行记录。
- **验证**：修复后同一HEAD `1c29514fa8a980f932adbcc8973783f102127124` 的U28 isolated tests Run `51232917695` SUCCESS（116 tests），PIT CI Run `51232917719` SUCCESS；跨单元成功/失败隔离及多行JSONL回读通过。
- **防复发**：JSONL账本必须逐行解析回读，至少测试两条连续追加、失败后继续追加和重复study_id冲突；不能只验证首条写入。


## E-100：U26多AI账本测试错误地patch不存在的UnitBase.mode属性（2026-12-23，已修复）

- **现象**：多AI逐单元研究记录入口测试在验证test/normal文件隔离时失败。PR #38 Unit Tests Run `51235190529` / Job `158257932365`报AttributeError：`core.unit.UnitBase`没有类级`mode`属性；PR #39对应首轮测试Run `51235176854`也失败。
- **根因**：测试把实例属性`mode`误当成UnitBase类属性进行mock patch；生产代码的`UnitBase.__init__`实际按构造参数设置`self.mode`。
- **修复**：测试改为分别实例化`U26Learning(mode="test")`和`U26Learning(mode="normal")`，分别验证两个文件路径，不再patch不存在的类属性。
- **后续同轮问题与修复**：①PR #39早期测试因JSONL篡改测试把分隔符写成字面量`\\n`，触发`JSONDecodeError: Extra data`并掩盖content hash mismatch（Run `51235333753`）；已修正为真实换行并保留哈希校验。②PR #38某次测试仍断言旧文件名`ai_feedback.test.jsonl`（Run `51235482353`），与统一池改名不同步；已更新为`multi_ai_selection_pool.test.jsonl`。③PR #39一次中间测试曾因测试代码文件与U26新文件名更新顺序不一致失败；最终测试文件已回读确认。
- **最终验证**：PR #39最新代码测试Run `51235486716` SUCCESS（SHA `f84f86f21b56bc2f582936dfa8d106fa57af985f`）；PR #38最新代码U28/unit tests Run `51235510492` SUCCESS、PIT CI Run `51235510495` SUCCESS（均为SHA `93c7852cab2c6a7add2e1f7441908475c4b13658`）。
- **防复发**：测试mock前先回读真实类定义和属性生命周期；优先用真实构造参数建立test/normal对象，避免patch不存在的属性；新增接口测试必须覆盖正常路径和隔离边界。


## E-101：PIT OutcomeLedger追加时把未验证的label_id当作幂等依据（2026-12-23，已修复）

- **发现**：代码审查发现`append_validated_outcomes()`原先只解析已有JSONL行并读取`label_id`，未重新校验label_id与OutcomeLabel字段是否匹配，也未校验record_sha256。损坏/篡改记录可能保留一个有效label_id，使后续有效标签被误判为duplicate并静默跳过。
- **根因**：读取消费路径验证哈希，但追加路径去重没有复用相同完整性契约；读取现有ID与追加也没有进程间锁。
- **修复**：新增`_validated_existing_label_id()`，重建OutcomeLabel并重算label_id/record_sha256；发现损坏行时fail closed。追加过程使用fcntl排他锁覆盖“读已有ID+追加+flush/fsync”临界区。
- **回归测试**：`test_tampered_existing_row_cannot_suppress_valid_append`篡改forward_return但保留旧哈希，确认追加拒绝且不静默吞掉新标签。
- **验证**：PR #38 HEAD `d732cd7e035eb6619b1eadd3d21699fdc8ebf6db`，PIT Run `51235846505` / Job `158260104174` 73项SUCCESS；U28/unit-tests Run `51235846562` / Job `158260103908` 117项SUCCESS。
- **边界**：不把PROXY_RECONSTRUCTION标签写入validated ledger；未改生产交易或调度。
