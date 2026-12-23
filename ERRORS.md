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


## E-67：PIT backtest engine与拒绝路径测试契约不一致（2026-12-23，待定位）

- **失败回执**：main commit `3608cd42b51dc21937836581c3491cd7064d2ea8` 对应Actions Run `51197580041` / Job `158132147880`，`point-in-time-backtest`失败；日志显示20项测试中1 fail、9 errors。相邻Run `51197566527`、`51197545687`、`51197496133`、`51197481770`、`51197435082`也失败，但不同提交的测试数量/异常不完全相同。
- **已观察到的现象**：多个拒绝场景测试调用`engine.prepare()`时，输入证据被全部拒绝后直接抛出`ValueError: no_point_in_time_feature_evidence_accepted`，导致测试无法检查具体拒绝审计结果；另有测试报告缺少`actual_system_knowledge_proven`字段，以及重复symbol feature version未触发预期异常。
- **当前判断**：日志证明实现与测试预期的返回/异常契约存在不一致，但尚未完成逐项源码审查，不能把某一个现象认定为全部失败的唯一根因。
- **处理状态**：本次蓝图工作未修改PIT engine或其测试。应由当前PIT工作线逐个对照最新engine、tests和每个失败run，明确哪些测试契约已过期、哪些实现回归，再做最小修复与全量回归。
- **防复发**：改变拒绝路径时，同步定义结构化拒绝结果、拒绝原因、审计字段与异常边界；覆盖单条/全部拒绝、时间戳异常、代理假设、重复版本和实际消费证明等场景。失败run保留为错误证据，修复后必须有新的成功Actions回执。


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


## E-102：U26多AI反馈账本读取/去重未验证content_sha256（2026-12-23，已修复）

- **发现**：代码审查发现反馈JSONL读取与幂等去重曾信任记录中自带的`content_sha256`，未重算原始内容摘要；若raw_opinion被修改但旧摘要保留，篡改内容可能被当成原始AI意见读取，或在重试时错误返回duplicate。
- **根因**：追加时生成摘要，但读取/去重没有执行对称的完整性校验。
- **修复**：新增统一`_load_verified()`，读取与append去重前都重新计算content digest；append使用fcntl锁保护读取—去重—追加；冲突ID与篡改行明确拒绝。
- **回归测试**：`test_tampered_feedback_is_rejected_on_read`与`test_tampered_feedback_cannot_suppress_a_valid_retry`。
- **验证**：PR #39 HEAD `0075cbc0c3473823403858aaab8916dbaad8afeb`，U28/unit-tests Run `51235653130` / Job `158259467836` 58项SUCCESS。
- **边界**：保留原始AI意见，不做多数投票、不覆盖单元结论、不自动生成用户买卖推荐；test/normal账本隔离。


## E-105：U26逐单元对照的同日快照选择与证券代码归一化缺口（2026-12-23，已修复）

- 发现：同一交易日存在多次小艺运行时，旧逻辑无条件取最后一条，可能让后续不同快照遮蔽较早的精确匹配；对齐判断先判fact_set_mismatch再判snapshot相同，与“相同snapshot_id或相同非空fact_ids任一满足即可strict”的契约不一致；股票代码仅去掉SH/SZ/BJ紧邻前缀，无法统一SH.600000、600000.SH等格式。
- 根因：同日记录选择未按证据身份优先；快照匹配和消费事实子集差异被错误地混为一个条件；代码归一化只覆盖一种前缀格式。
- 修复：先选同日精确snapshot_id匹配记录，再选fact_ids完全匹配记录，最后才回退最新同日记录；strict依据snapshot_id或非空fact_ids任一匹配，并留存alignment_basis、snapshot_match、fact_set_match及双方fact_ids；统一规范六位A股代码。
- 回归测试：新增4项对照测试（同快照不同消费事实子集、同事实集不同snapshot、较早精确匹配优先、交易所前后缀代码归一化）；修正旧snapshot mismatch夹具，使其fact_ids也确实不同。
- 验证：初轮旧夹具失败运行保留：51243927316、51243934350、51243942468；修正后PR #57精确HEAD 0cf031b1a22ca3da6c190c71c32c09a0071a6836，Run 51244081893 / Job 158287276105 SUCCESS，snapshot persistence 1/1、comparison 10/10、feedback 7/7，共18项通过。
- 边界：仅增强研究结果对照，不改变任何单元评分/候选/推荐；不投票、不融合、不覆盖；PR #57仍为Draft，未合并main。
