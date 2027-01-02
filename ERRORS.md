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


## E-54：GitHub schedule 全天大面积丢失且每小时 watchdog 兑底同样被丢弃（2026-12-23）

- **现象**：2026-12-23（交易日）全日计划时点 08:40/09:20/10:05/10:15/10:25/10:35/11:05/11:35/13:05/13:35/14:05（北京时间）全部未产生 schedule 事件；仅 03:07 UTC 的 watchdog cron 延迟到 03:16 UTC（11:16 北京时间）触发一次（Run 51236032767，job 158260719380，success），catchup_plan 一次性补跑 premarket/daily/prelayout/intraday 全部缺失组；此后 04:07/05:07/06:07 UTC 的 watchdog 计划点也全部未触发，下午盘中组（13:05/13:35/14:05）无兑底。同时段 gpt/* 分支 push/PR CI 运行正常，证明 Actions 平台本身可用，属 GitHub schedule 高负载丢弃（E-24 已知问题类别，当日恶化到近全量丢弃）。
- **直接缓解（2026-12-23 14:24 北京时间）**：手动 workflow_dispatch 触发 watchdog（Run 51265375568），补跑当日午后缺失的 intraday 组；不改任何单元代码。
- **根因**：GitHub 官方承认 schedule 在高峰负载下延迟甚至丢弃；单点每小时 watchdog 自身也是 schedule 事件，同样会被丢弃，兑底入口存在单点脆弱性。
- **治理（本轮修复）**：
  1. `.github/workflows/scheduled-run.yml` watchdog cron 由 `7 * * * 1-5` 加密为 `7,27,47 * * * 1-5`（每小时 07/27/47 三次兑底心跳；无缺失时 catchup_plan 秒退，成本可忽略）；
  2. `ci/run_group.py` SCHEDULE_MAP 同步登记 `"7,27,47 * * * 1-5": "watchdog"`，旧键 `"7 * * * 1-5"` 保留映射以兼容历史回执与旧 workflow 引用；
  3. 新增回归测试 `test_watchdog_cron_densified_to_every_20_minutes` 断言新旧 cron 均映射 watchdog；本地全量单测 52/52 通过。
  - 预期效果：单个 schedule 事件丢弃时，任意计划组最迟约 20–40 分钟内由 watchdog 补跑；watchdog 自身两次连续丢弃才可能造成兑底延迟超过 40 分钟。
- **未完成/后续验证**：修改默认分支 cron 会触发 GitHub 重新注册 schedule（E-24 官方排障路径），需在下个交易日核对：(1) schedule 事件是否恢复触发；(2) 07/27/47 三个时点的 watchdog 回执；(3) U28 10:25 首个独立 schedule 生产回执与跨 workflow SQLite 回读（E-52 验收口径）。
- **防复发**：watchdog 兑底入口不得只有单一 schedule 事件；每次新增计划时点必须评估"该时点被丢弃后的最大兑底延迟"。若 20 分钟密度仍出现连续丢失，下一步方案为外部触发器（外部 cron 服务调 workflow_dispatch API，凭证走 Repo Secret，绝不入仓）——需用户另行授权配置。


---

## OPS-RECEIPT-001｜回执等待造成整体停滞（2026-12-24）

- **问题**：收到CI/Review/运行回执后，仍在重复思考或等待单项结果，导致其他独立任务停摆；总结停留在聊天文案，没有进入权威规则和可调用入口。
- **根因**：缺少统一的回执后动作协议及可执行分派入口；没有强制区分“待回执任务”和“可并行独立任务”。
- **规则**：回执先核验；验收通过即关闭并同步；不通过只记录具体缺口和下一检查点；所有独立任务立即继续；禁止无新证据空转；完成后同步Issue/PR、PROGRESS和学习案例并回读。
- **防复发**：新增 `docs/self_learning/receipt-driven-parallel-progress.md` 与 `ci/receipt_progress.py`。调用方式：`python3 ci/receipt_progress.py <receipt.json>`。
- **边界**：该入口输出编排动作，不会自动合并PR、改生产配置、发通知或访问U08私有持仓。自动接入总调度器尚待验证。

### E-55验证补充（2026-12-24）

- fetch()新增可选return_metadata=True，仅供fetch_json读取响应Content-Type；默认fetch行为与返回类型不变，Replay仍不回源。
- fetch_json异常摘要现含content_type、chars、80字符preview和异常类型。
- 精确代码/测试HEAD eb9f17c5bf8a817589cac127056afce2c6684fca；Run 51577927235 / Job 159412476758 SUCCESS，68 tests OK。


## E-110：定时隔离实盘观察固定checkout过期分支（2026-12-24）

- 现象：schedule Run 51586407187成功，但workflow .github/workflows/temporary-intraday-live-observation.yml在job中固定checkout gpt/p0-fact-lineage-20261222，没有运行触发事件所显示的main HEAD。
- 证据：实际checkout HEAD 3da7ff0232f31030d0d81514fb4f26e900fe0235；相对当前main 7b2f7ab75f738eb579b4a881b3fdb80794db387e为923 ahead / 54 behind。Run/Job为51586407187/159440791868，SUCCESS，但只在test isolation中运行，production_state_dbs=[]、production_shared_outputs=[]。
- 风险：若把该Run当作当前main/PR63/生产验证，会把旧分支结果误归因到新代码；其U14来源时间缺失等输出也不能直接作为当前PR63代码结论。
- 修复候选：Owner审查是否将checkout ref改为当前受控测试分支/明确SHA，或为工作流输出强制标注checkout ref+SHA+与main的ahead/behind；在获授权前不修改schedule或checkout配置。
- 防复发：每个定时工作流必须记录事件HEAD与实际checkout HEAD，两者不一致时明确隔离标注；生产验收只能使用实际运行的目标代码SHA及生产数据回执。

## E-55：JSON解析异常穿透数据源隔离边界（2026-12-24）

- **现象**：U01/U02盘中与U03日频出现JSONDecodeError并整单failed；同类空响应、HTML错误页或非JSON正文可能绕过单源/单股降级。
- **根因**：core/httputil.py::fetch_json只直接执行json.loads，没有把JSON格式/解码异常归一为FetchError；业务单元按sources.FetchError处理单点失败，异常穿透到Unit外围。
- **修复候选**：分支gpt/p0-json-fetch-isolation-20261224统一捕获JSON解析异常并转为FetchError，保留Content-Type、响应长度/短摘要诊断；数据源适配器对list/dict schema显式校验；新增回归测试覆盖空响应、HTML、非法JSON、var包装、schema不匹配及Content-Type诊断。
- **历史候选状态（2026-12-24记录）**：当时新分支尚未运行精确HEAD CI，故记录为PENDING；该状态已由后续合并回执取代。
- **最终修复与验证（2026-12-25）**：PR #78已合并main，merge commit `57c056cda7832fe6fb3a9f54957cc0026d727194`；功能HEAD `3e75ccf90d8db7a9033fd8e1e96fe61716fa6824`，Run `51784810160` / Job `160092388989` SUCCESS，日志确认128 tests / OK。新增`tests/test_fetch_json_isolation.py`的8项解析/schema回归均实际执行通过。
- **当前状态**：D1解析隔离代码缺陷已在main闭合；不再重复认领/实现。供应商长期可用性、实时网络稳定性和真实生产覆盖不由该CI证明。
- **防复发**：所有数据源解析错误必须在适配层归一成FetchError；单元只处理业务级降级，不直接捕获JSON库异常。错误分类区分network/http/empty_response/json_parse/schema_mismatch/field_missing；坏数据不得触发无限重试。
- **生产边界**：不通过测试分支触发真实生产选股/做T，不修改cron、Secret、阈值或通知外发。

## E-56：afterhours分组回执被误当成日终链路完成（2026-12-24）

- **现象**：U22归档、U23日复盘、U26学习、U27简报可能缺少当日有效输出，但watchdog的组级完成判断过于宽松。
- **根因**：catchup_plan对普通afterhours回执只检查分组存在；没有同时验证四个消费者单元success与outputs/latest.json数据归属日期。分组启动/完成不能等同业务产物完成。
- **历史候选记录（2026-12-24）**：PR #73提出afterhours消费者输出日期验收；后续在当前main基线上经PR #103刷新并修复，旧PR候选回执不作为最终证据。
- **最终修复与验证（2026-12-26）**：PR #103已合并main，merge commit `1a7f7233de20aa7ea6a4f15c4a7a7c1098f57423`；功能HEAD `8b0f8a0f9d943263b075062eaeac22057c7e09ae`，Run `51813529482` / Job `160183811270` SUCCESS，日志确认160 tests / OK。
- **当前main契约**：U14 producer receipt/latest/fact必须同日且run_id一致；U22/U23/U26/U27均需当日receipt-bound输出，U27简报文件必须安全、存在且非空；partial可用事实可带质量警告完成，明确标注的stale/unknown来源不再造成无限补跑；缺事实、缺输出、错日、run_id不匹配、错误结构仍不完成。
- **当前状态**：D2代码完成判定缺陷已在main闭合；自然afterhours schedule触发、当日生产receipt及跨workflow输出回读仍是独立生产观察项，不能由CI替代。
- **防复发**：日终链路按消费者实际输出日期验收；旧日期输出不得冒充今日简报；测试模式不得记为生产完成；schedule事件缺失与业务输出缺失分别记录。
- **边界**：本修复只改补跑完成判定，不改cron、workflow权限、Secret或外部触发器；GitHub schedule本身被丢弃的风险仍需独立处理。


---

## E-57：PR分支落后主线后状态文档与整合回执不同步（2026-12-25）

- **现象**：PR #76合并main后，#77/#78/#79/#75仍以旧base SHA为基线，GitHub回报mergeable=false；README/PROGRESS等主线状态仍保留部分合并前描述，导致跨窗口接手时可能重复认领、误判PR状态或把旧HEAD CI当作当前验证。
- **根因**：PR分支快照与main持续推进不同步；同步责任被错误地当成额外确认事项，而非每次实质变更的完成步骤。
- **处置**：已将PR #76精确合并SHA、合并前70项CI回执、#77/#78/#79旧HEAD测试证据及冲突状态写入main的README.md与PROGRESS.md；不把旧HEAD测试冒充追平后的新HEAD验证。
- **防复发规则**：每次实质代码/PR状态变化，自动执行“查当前main与所有相关PR → 更新README总览/PROGRESS/ERRORS及必要学习案例 → 回读Blob SHA核对”；分支冲突时仍先同步权威main状态，再继续处理冲突，不反复询问用户是否需要常规同步。
- **当前未完成**：#77已追平、96项CI通过并合并；#78已追平、128项CI通过并合并；#79已追平、139项CI通过并合并；#75审计文档已合并；#76真实afterhours生产回执及U26正式cases.jsonl跨workflow生产回读仍待自然运行。不得将文档同步完成表述为PR整合或生产验收完成。


## E-106：U26正式案例跨workflow持久化（2026-12-24，已修复并有生产回执）

- **历史现象**：U26正式案例追加到`data/units/u26_learning/cases.jsonl`，旧snapshot白名单只复制`state.sqlite`与`config.json`，未复制JSONL，临时Runner结束后案例可能丢失。
- **历史根因**：快照白名单未登记U26正式案例文件。
- **最终修复**：PR #77已合并，merge `9daf4b56eee4495f8809d3a8d62ad3cdfa94f493`；`ci/snapshot.py`通过`EXTRA_UNIT_FILES={"u26_learning":("cases.jsonl",)}`纳入正式案例文件；test案例文件不进入快照，U08目录仍排除。
- **隔离回归**：PR #77功能HEAD `b0fada58141de0e8885860d07902ee103535a41c`，Run `51784604780` / Job `160091723886` SUCCESS，96 tests / OK；其中`test_u26_production_cases_are_staged_but_private_and_test_data_are_not`实际通过。
- **防止新增重复**：PR #108已合并，merge `3c5bcab681ed92ad4164d2e86a2c66d5ee2b689f`；HEAD `eb90fa32b2fa42f4576d85295a03544e7d5a7518`，Run `51819071530` / Job `160201518054` SUCCESS，191 tests / OK；同一unit/symbol/data_date跨history events只写一次。
- **真实生产跨workflow回执（2026-12-26）**：自然schedule Run `51870378540`（event=schedule，main HEAD `60fad9ab91aa405b1891e1dc9e2535cefdc8caed`）SUCCESS；Job `160365893259`执行`ci/snapshot.py save`，日志记录中转237个文件。对应runtime-data提交 `3ea366676e60128ca662c364b414e8e415007eba`（commit message含Run ID），正式路径`data/units/u26_learning/cases.jsonl`回读存在。
- **文件完整性统计**：30行、30条JSON有效、0坏行、26个唯一key；发现3个重复key组、共4条超额重复行。数据仅涉及U01/U02/U03，无U08；最新pick_date为2026-12-25。
- **当前状态**：D3正式案例跨workflow持久化已验证；PR #108只阻止新增重复，不清理既有生产历史重复。未对runtime-data或生产cases.jsonl做任何写入/删除/重排；重复历史行作为独立数据质量待处理项，须另行审批后才能做非破坏性迁移。
- **边界**：生产快照存在不等于案例结果准确或学习策略自动调权；U26仍只提供案例参考，不自动改写策略。

### E-57执行回执补充｜PR #77冲突安全化解与合并（2026-12-25）

- 采用Git对象API创建双亲merge commit：第一父提交为当时main `0a641d1b610208b1156eeeb519acf06b74c9f723`，第二父提交为PR #77原HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`；未强制推送，分支更新使用expected_sha保护。
- 追平后HEAD `b0fada58141de0e8885860d07902ee103535a41c`；CI Run `51784604780` / Job `160091723886` SUCCESS，96 tests OK。
- PR #77 mergeable=true后按用户既有授权合并；merge commit `9daf4b56eee4495f8809d3a8d62ad3cdfa94f493`。
- 生产cases.jsonl跨workflow真实恢复仍未验收；测试成功不等于生产数据已持久化。


### E-57执行回执补充｜PR #78安全追平与合并（2026-12-25）

- PR #78分支包含P0 JSON解析隔离实现与测试，并已核对 core/httputil.py、core/sources.py、tests/test_fetch_json_isolation.py 的P0护栏与U13/U14改动同时保留。
- 以当时main `97c4c307d79c2c7831b3477ed6a3b618d19048c9`为第一父提交、PR原HEAD `d9e6c5e6a76b271b250cd71b0e3f6bf7b27cdf11`为第二父提交创建merge commit；分支使用expected_sha保护更新，未强推。
- 追平后HEAD `3e75ccf90d8db7a9033fd8e1e96fe61716fa6824`；Run `51784810160` / Job `160092388989` SUCCESS，128 tests OK。
- PR #78 mergeable=true且compare为0 behind后合并；merge commit `57c056cda7832fe6fb3a9f54957cc0026d727194`。
- 仍需真实供应商长期可用性、U13/U14生产覆盖与历史完整性验收；CI不替代生产证据。


### E-57执行回执补充｜PR #79与#75完成（2026-12-25）

- PR #79在#78合并后再次追平最新main；代码/测试HEAD `6ef522c4f8955ca4ffb453e62a564d5205cff4d4` Run `51784988500` / Job `160092969288` SUCCESS，139 tests OK。最终HEAD `b32cfd6be58629a9b24914c354d6ba8b57dc0a97`相对该测试HEAD仅增加进度与审计文档；compare确认代码/测试文件未变化。
- PR #79 mergeable=true/clean后合并，merge commit `460ad3807472bce374ba8ac04a8ac066a0bf00fd`。
- PR #75文档归档合并，merge commit `9b5f76cfd6bc4e86d75e793510f10f6df7148934`；只合入两份Issue #74审计文档，未用其旧README/PROGRESS/ERRORS快照覆盖当前主线。
- 当前PR #75–#79均已完成合并；生产afterhours、U26 cases.jsonl跨workflow恢复、U13/U14长期供应商覆盖、G3生产消费回执仍需各自自然运行证据，不能用CI替代。


### E-110最新回执补充｜2026-12-25 20:22盘后test隔离演练

- Run `51784398273` / Job `160091053076` SUCCESS；event head_sha为PR #76 merge `54c78a154a135ad7b135168c9a7794a649bb9eff`，但日志明确checkout ref=`gpt/p0-fact-lineage-20261222`，实际分支HEAD `3da7ff0232f31030d0d81514fb4f26e900fe0235`。不可把Run归因为main或PR #77–#79。
- 实际test模式使用2026-12-25市场事实；无failed_units、missing_units、unexpected_units；U27简报收录15个公开输出。U13分钟采集10/10成功、25个watch项，但vendor_flow仍disabled_by_default、0条供应商资金记录；U26产生11个test案例，均pending。
- 隔离日志：`production_state_dbs=[]`、`production_shared_outputs=[]`、`test_shared_pool_exists=true`。未触碰生产数据库/生产输出，未证明生产runtime-data快照/恢复。
- 处置口径：记录为真实行情test-isolation演练SUCCESS，不记为生产运行SUCCESS。workflow固定checkout ref仍是E-110根因；未经明确授权不改schedule/checkout/生产配置。


### E-54最新观察补充｜2026-12-25 20:07 afterhours schedule缺失

- 预约复核任务 `dcba5c9c-86b4-8333-b620-40ce7c6a2998` 于北京时间20:17执行并完成，检查19:55–20:30窗口的 `xiaoyi-scheduled-run` 自然schedule未发现Run；分类为 `SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`，无Run不记failed或skipped。
- 20:22的 `temporary-intraday-live-observation` Run `51784398273`不是xiaoyi-scheduled-run；且固定checkout旧隔离分支、mode=test、无生产数据库/输出，不可作为afterhours生产兑底。
- 20:37预约仍active待回执；持续记录自然schedule与隔离测试的区别，不通过手动dispatch或测试Run伪造生产成功。


## E-111：首次 raw 发现已落库但写入回执误报 0（2026-12-25）

- **现象**：U26在所有新案例均为pending时只向`raw`箱提供发现项；运行回执显示`written.total=0`，容易被误判为案例未写入。
- **根因**：`UnitStore.record_finding()`首次发现时先插入`raw/first_entry`；若本次输入箱本身也是`raw`，旧逻辑随后再次插入相同(run_id, unit_id, strategy_id, symbol, box)唯一键，第二次`INSERT OR IGNORE`返回None，覆盖了首次插入已成功的事实。
- **最小修复**：首次发现本身为`raw`时，直接返回首次插入的事件ID；后续重复raw仍按只记录一次返回None。未改变状态机、评分、策略、调度或数据隔离。
- **回归测试**：`tests/test_store_raw_finding_write_count.py`覆盖首次raw返回事件ID且仅一条事件、重复raw不再计数/不重复写入。PR #85 merge `4a1172df523862d1811531ce605e71a2fe614749`；精确HEAD `62c65f27f4c6cac455308371b3eb8b770ee8b24b`，Actions Run `51788009855` / Job `160102560402` SUCCESS，141 tests OK，新增两项均执行通过。
- **证据边界**：`written.total`统计的是SQLite新增事件，不是`cases.jsonl`文件行数。2026-12-25三轮隔离运行均为test mode，不能由此证明生产cases.jsonl跨workflow持久化；该生产验收仍独立待观察。
- **防复发**：新增任何首次状态/事件写入逻辑时，同时断言返回ID、数据库行数、重复事件行为与运行回执计数；不能只验证SQL没有抛异常。


## GATE-001｜非交易日误拦截隔离测试（2026-12-25）
- 现象：周末/法定休市日，run_group总入口对normal与test使用同一非交易日判断，导致测试模式整组skipped。
- 根因：交易日保护未区分运行模式，既有测试隔离原则未落实到组入口。
- 修复候选：仅normal执行非交易日拦截；test继续使用隔离测试库/测试池。增加test周末可进入run_units、normal周末保持skipped正负例。
- 状态：分支候选，待精确HEAD CI；未合并main。
- 防复发：mode、trade_day、phase、freshness分别测试，不合并为统一启动门禁。


### PR #97 精确代码/测试HEAD回执
- 代码/测试HEAD b8673901174057a33d2e2cc6d846b167032f559b；GitHub Actions Run 51802518095，Job 160148775759，event=pull_request，unit-tests job及所有可见steps均SUCCESS。
- workflow执行python -m unittest discover -s tests -v；Run/Job元数据未返回测试数量明细，因此只记录job success，不编造测试总数。
- CI仅证明该PR精确HEAD的隔离单元/回放测试通过，不证明自然schedule、生产数据或afterhours运行成功；PR #97仍Open/未合并。


## GATE-009｜手动test模式仍触发生产快照/报告回写（2026-12-25）
- 现象：scheduled-run.yml提供mode=test且描述不中转，但restore、save、reports提交步骤无条件执行。
- 影响：test执行可能把U27测试简报写入reports并提交main；snapshot.save仍会向runtime-data分支推送生产快照。
- 修复候选：workflow_dispatch + mode=test跳过runtime-data restore/save和reports提交；schedule/normal行为保持。
- 回归：分别断言restore/save/report commit均带test模式保护；待精确HEAD CI。


### 2026-12-25 PR #97 最新验证回执
- 最终代码/测试/工作流HEAD：15a85455b795b74f2533d64fb348279c1212806a。
- Actions Run 51803421903 / Job 160151680235，event=pull_request，unit-tests SUCCESS；checkout、历史证据staging、unittest discover步骤均SUCCESS。
- 此后仅同步本段进度文字，不改代码/测试/工作流；若后续再改上述文件，必须重新绑定新HEAD验证。
- PR #97 Open、未合并；CI通过不代表生产schedule/真实行情/afterhours验收通过。


## GATE-003｜force参数绕过normal生产保护（2026-12-25）
- 现象：workflow允许normal + force=true，run_group会跳过交易日保护并向单元设置ignore_phase，可能写生产库。
- 修复候选：仅允许mode=test使用--force；normal + force在ensure_dirs和单元启动前拒绝。
- 回归：断言SystemExit(2)且ensure_dirs未调用；待PR #97新HEAD CI。


### 2026-12-25 GATE-001/003/009最终代码与测试回执
- 代码/测试/工作流HEAD dcf1d2075af34ec9d6db210226746bec95e63b77；Actions Run 51803967585 / Job 160153384347，event=pull_request，unit-tests SUCCESS，所有可见steps SUCCESS。
- 覆盖改动：非交易日test继续执行；normal闭市仍保护；normal+force在ensure_dirs前拒绝；workflow_dispatch test跳过runtime-data restore/save与main报告提交；watchdog注释纠正同平台残余风险。
- unittest discover执行成功；API未暴露测试数量，故不编造总数。
- PR #97仍Open/未合并；本回执只证明该HEAD的自动测试，不证明生产自然schedule、真实行情或afterhours成功。


### 文档同步与审计边界更新
- docs/deployment.md已同步normal/test/force语义：test闭市可运行，test dispatch跳过生产runtime-data restore/save与reports提交，normal+force拒绝；生产cron与Runner未改。
- 本轮已逐份回读全部7个workflow文件；静态workflow入口/checkout/mode/权限核对已完成。仍待动态cron路由边界测试、28单元所有缺事实降级路径逐项负例、生产自然schedule回执。


### 2026-12-25 GATE-010补充测试精确HEAD回执
- 代码/测试/工作流HEAD 160f766a1558ae4633f0f18cddc610ee9c653a55；Actions Run 51804828197 / Job 160156144851，event=pull_request，unit-tests SUCCESS，所有可见steps SUCCESS。
- 新增U17闭市局部skip边界测试，确认它不调用实时行情；U17仍按业务职责只在竞价窗口运行，闭市skip不阻断其他单元。
- 该回执仅证明隔离单元/回放测试通过，不证明生产自然schedule或真实行情生产运行成功；PR #97仍Open/未合并。


### GATE-005静态复核补充（2026-12-25）
- 已逐个读取27个公开Unit实现与registry；U08只核对Runner排除，不访问私有数据。所有公开单元`expected_phases=None`；U17仅保留本单元竞价窗口skip。
- market_all缺失时依赖它的单元本地返回insufficient_data；U13/U14/U15按各自来源partial/insufficient_data；U22–U27按事实索引/公开输出/历史/案例缺失局部处理；`run_units`对单元异常隔离。
- 静态矩阵：`docs/self_learning/2026-12-25-closed-market-28-unit-matrix.md`。该结论不是动态全量测试；闭市/周末/法定假日×mode×数据质量回归仍待补齐。


## GATE-001/003/009｜闭市测试放行修复已合入main（2026-12-26）
- PR #97已于2026-12-26合并，merge commit `64438501f4ab244f559fd6c1fe3a7e756a29c1aa`，父提交`cedb956882df00c804315010747bc35c149584c4`。
- 最终代码/测试/工作流HEAD `160f766a1558ae4633f0f18cddc610ee9c653a55`对应Run `51804828197` / Job `160156144851`，unit-tests SUCCESS；核心闭市测试：test周末无需force可运行、normal周末保持保护、normal+force在创建目录前拒绝；test dispatch跳过生产快照restore/save和主报告提交。
- 更早的闭市/force/test隔离精确HEAD `dcf1d2075af34ec9d6db210226746bec95e63b77`对应Run `51803967585` / Job `160153384347`，147 tests OK。
- **状态纠正**：本文件前文“PR #97未合并/待CI”的记录属于历史时间点；以本节和main当前HEAD为准，GATE-001/003/009修复已进入main。
- **规则保持简洁**：test闭市放行，不把实时行情可用性作为测试启动条件；normal生产保护不变。生产真实数据验收仍单独记录，不阻塞测试和独立开发。


## E-103｜UnitBase未支持模式写状态风险已修复（PR #102，2026-12-26）
- main原实现未校验mode，非test的任意字符串会落入生产state.sqlite路径。
- 修复：UnitBase仅接受normal/test；其他mode在unit_dir/SQLite/lock创建前抛出ValueError。
- PR #102 squash merge `b3e939c795e0b93d0a6071a1bda04e2f8d08f0f0`；精确HEAD `edd3fc8badb833d8812e03446e6f754e7c5ec721` Run `51813088913` / Job `160182402395` SUCCESS，150 tests OK。
- 不增加实时数据或交易时段门禁；test闭市放行保持不变。旧PR #93由PR #102替代，不再重复实施。


## E-114｜afterhours质量摘要异常类型可能中断watchdog（PR #101候选，2026-12-26）
- 根因：`quality_summary`若为truthy list/string，旧逻辑调用`.get`会抛AttributeError，可能使catchup_plan整体异常。
- 最小修复：先检查`isinstance(quality, dict)`，异常数据只让afterhours完成判定返回False；新增malformed list回归。
- 最新精确HEAD `5ae81c2cf33439847de80aec2fc0035df271b863` Run `51813142139` / Job `160182572511` SUCCESS，157 tests OK。
- PR #101仍Draft/旧base/mergeable=false，修复尚未进入main；等待基于当前main整合与新HEAD CI。闭市test放行不受影响。


## E-114｜afterhours质量摘要异常与过严来源新鲜度门禁已修复（PR #103，2026-12-26）
- 根因：truthy非dict quality_summary会触发AttributeError；旧完成判定又把来源stale/unknown当作整组未交付，可能造成watchdog无限补跑。
- 修复：quality_summary先做dict类型保护；U14同日market_all必须存在且可用，partial事实要求非空symbols、无页失败并保留质量标注；U22/U23/U26/U27同日、receipt-bound输出及U27简报仍必需；来源stale/unknown只标注，不否定已交付；缺事实、缺输出、错日、run_id不匹配或freshness标签错误仍不完成。
- U27优先按已知data_date/fact_ref.data_date判定stale；未知日期仍标unknown，不伪装fresh。
- PR #103精确HEAD `8b0f8a0f9d943263b075062eaeac22057c7e09ae` Run `51813529482` / Job `160183811270`，160 tests OK；已合入main，merge `1a7f7233de20aa7ea6a4f15c4a7a7c1098f57423`。
- 防复发：完成判定应把“当日交付是否完成”与“来源质量是否完美”分开；数据质量差异用于标注和后续补强，不应无故阻塞已交付结果或独立单元。


## 2026-12-26｜时间口径重复与闭市采集缺口复核
- 发现main的core/calendar.py与core/clock.py重复维护交易日判断；clock原先仅按weekday判断，可能把法定休市日误判为交易日。修复候选改为统一 `market_context()`，由calendar提供唯一年度日历/时段/override事实。
- 发现主线没有周末U15独立采集调度；原premarket只在工作日触发，且normal闭市总保护会阻止周末采集。修复候选仅为U15增加global_collect独立组，不放开其他交易组normal闭市保护。
- 发现U15现有实现仅抓取海外主要指数，未覆盖蓝图中全部商品、汇率和海外事件新闻；周末快照只能作为外部指数背景，不可包装为完整全球情报。
- 交易所公告监测采用独立轮询与待复核清单；网络失败不更新市场状态，不影响test或其他单元。未核验公告不得自动写入override。
- 通知边界：当前main的U27不主动外发；PR #67通知外发候选未合并且默认关闭。本修复只提供统一通知时间事实，不启用外发。
- 防复发：修改时间/日历前先检查所有调用点；新增日历测试覆盖法定休市、调休周末、时区跨日、临时override、未知状态和通知静默；闭市test继续不要求实时行情。


### PR #104 首轮CI失败与恢复记录（2026-12-26）
- 首轮精确HEAD `5f5db323a4b4bbe018012cb683ba254c24682819` 失败：旧闭市测试仍patch `run_group.is_trade_day`，统一时间入口改造后该属性不再作为分组门禁依赖；旧S-03测试仍导入 `calendar_coverage`、`holiday_list`，新日历替换时漏保留这两个兼容API。
- 修复：旧闭市测试改为patch `market_context`；`core.calendar`恢复兼容 `calendar_coverage()` / `holiday_list(year)`，由版本化日历文件提供结果；所有旧时钟函数委托给 `market_context()`。
- 最新精确HEAD `33493f0b9048fd459ccc4f7d36ff9e9263f95303`，Actions Run `51816672899` / Job `160193874683` SUCCESS，182 tests / OK。
- 防复发：更换公共基础模块前，必须保留既有导入名和诊断API；测试要从“patch旧内部函数”迁移到“patch公开统一入口”，同时保留兼容层，不得删掉旧测试绕过失败。

- 后续补充两项时间边界回归：竞价间隔/盘后通知窗口，以及UTC跨日转换。最终代码/测试HEAD `c3ee56e58a8d773d6a951e24a67460c4226b5d0`（之后只有文档同步提交）Run `51816797607` / Job `160194263081` SUCCESS，184 tests / OK。


## E-115：U15离市快照重复展示且未知日历被误标为休市（2026-12-26）

- **现象**：U15将所有 `trade_day=false` 都当作已知休市保存；但统一时间接口在年度日历缺失时也会给出 `trade_day=false`（同时 `trade_day_status=null`），可能把未知状态伪装成休市。已保存的周末快照也会在之后每个交易日持续进入U27展示，而不是只在下一个交易日展示。
- **根因**：消费者只读取兼容布尔字段，没有区分 `trade_day_status=true/false/null`；展示逻辑没有按快照采集日计算其后第一个交易日。
- **修复**：U15仅在 `trade_day_status is False` 时保存离市快照；仅当 `calendar.next_trading_day(collected_at)` 等于当前北京时间日期时输出；历史仍保留在U15私有SQLite，不因展示而删除。新增“次日展示后不重复”和“未知日历不标休市”测试。交易组normal保护也调整为只拦截明确休市（status is False），未知状态不作为全局闭市事实。
- **验证与失败复盘**：Run `51817187820` / Job `160195520226` 的188项测试中，1项失败仅因测试把daily组错误硬编码为单个U03；实际daily组正常调用了5个单元。已将断言改为核对完整 `GROUPS["daily"]`。随后HEAD `247b9f56500d374f36a2ce913d61ab40c1a7d8bc` 的Run `51817244631` / Job `160195705149` SUCCESS，188 tests / OK；更新2027交易日历来源元数据后的精确HEAD `21916d0fae0d44d13ab72b3db58c7aff3223c96e`，Run `51817350812` / Job `160196035002`再次SUCCESS，188 tests / OK。
- **防复发**：所有消费者必须保留交易日历三态语义（开市/休市/未知）；历史快照的保存、首次展示、后续留存必须分开处理；测试必须断言完整分组行为，不能把组内单元数写死为单个成员。


## E-116｜U27事实日期回退不完整导致陈旧来源被误分类（2026-12-26，PR #105已修复）
- **现象**：部分上游将事实日期放在`payload.fact_ref.data_date`或`payload.data_date`，旧U27只读`payload.fact_date`；同时如果published_at/data_date/run_id任一字段UNKNOWN，旧判断会先返回unknown，可能掩盖另一个已知过期fact_date。
- **根因**：事实日期字段回退顺序不完整，且未知字段判断优先于已知过期事实判断。
- **修复**：按`payload.fact_date → payload.fact_ref.data_date → payload.data_date`回退；若fact_date已知且早于当天，优先标记stale；只有无法判断日期时才标unknown。简报将fresh与stale/unknown来源分区，保留所有来源、不改业务评分。
- **验证**：PR #105 HEAD `34f2a6531a233c729dba6a4ab16ebe46433b8963`，Run `51818493691` / Job `160199707120` SUCCESS，190 tests / OK；合并commit `0faaca7319400d21ffa2e3a41d4fdad78d21396d`。
- **防复发**：发布时点、数据日期、事实日期必须分开；事实日期优先使用显式fact reference；未知元数据不得覆盖已知过期事实。fresh/stale/unknown只是展示分类，不应变成新的全局门禁。


## E-117｜U26同一轮多个历史输出重复沉淀相同案例key（2026-12-26，PR #108已修复并合入）
- **现象**：正式runtime-data `cases.jsonl`曾回读30行/26个唯一key，存在4条重复历史行。
- **根因**：U26只在加载持久化历史时初始化`done`；本轮扫描多个history events时，append新key后未更新本轮seen集合。
- **修复**：使用`seen=set(done)`；每次新案例加入new_cases后立即更新seen；不把本轮key写入done，避免`library_total=len(done)+len(new_cases)`双计。
- **验证**：PR #108精确代码/测试HEAD `eb90fa32b2fa42f4576d85295a03544e7d5a7518`，Run `51819071530` / Job `160201518054` SUCCESS，191 tests / OK；merge `3c5bcab681ed92ad4164d2e86a2c66d5ee2b689f`。
- **边界**：既有生产重复历史行不回写/删除；test仍使用独立cases.test.jsonl；不改案例身份、评分、收益逻辑、策略或U08私有数据。合并后仍需观察下一次normal U26运行是否不再新增重复。
- **防复发**：批量去重必须区分持久化集合与本轮seen集合；append/emit新key后立即更新seen，并同时核对JSONL行数、唯一key数和coverage计数。


## E-118｜Runner单元失败隔离缺少独立回归覆盖（2026-12-26，PR #112已合入）
- **现状**：`run_group.run_units`已逐单元捕获insufficient_data、构造/执行/关闭异常和未注册单元；但此前缺少专项测试锁定“一个单元异常不阻断后续单元”的契约。
- **补强**：新增四项隔离回归，只增加测试，不改Runner实现。
- **验证**：PR #112 HEAD `ae8e8abbcb1c82e98fefd5843a72fe5efbddb6db`，Run `51819382704` / Job `160202504350` SUCCESS，195 tests / OK；merge `9f75404fd7400184a22222dd63ce7e0123ca9467`。旧PR #99已duplicate关闭。无生产调度或业务运行变更。
- **防复发**：测试真实回执状态/字段，不为迎合夹具修改产品契约；分别覆盖insufficient_data、constructor error、close error、not_implemented。


## E-119｜多窗口并行分支重复认领与共享文件冲突（2026-12-26）
- **现象**：多个开放PR覆盖同一业务修复：#90/#105同一U27 stale来源；#98/#108同一U26案例去重；#99/#112同一Runner隔离回归；#109/#110同一G1/G2治理观测。另有#89/#96共享`ci/run_group.py`和test workflow；#89/#111重复提交15:45 cron。
- **根因**：分支创建前未统一核对canonical claim ledger、开放PR、当前base/head与共享文件写入范围；旧分支没有在刷新分支成功后及时标记duplicate。
- **处置**：保留刷新且基于当前main的版本：#105/#108/#112已合并；#90/#98/#99/#109关闭duplicate。#110保留唯一G1/G2候选；#89/#96作为一条共享入口整合线；#111保持未批准候选。
- **防复发**：每次动手前先读全蓝图/进度/错误/部署并枚举开放PR/分支/最近提交；正式claim先检查租期和写入scope；同一任务唯一主写分支；共享文件按依赖串行整合；刷新PR成功后及时关闭旧duplicate；没有其他Agent真实accepted/started回执不声称对方已接单。
- **权限边界**：不为消除PR数量而强行合并；未经用户明确批准，不新增生产cron/Secret/Runner权限/外部触发器；不读取U08私有数据。


## E-121｜U23/U25复盘对U19乱序记录依赖文件顺序（2026-12-26，PR #114已修复并合入）
- **现象**：U23/U25聚合U19 confirmed/doubted记录时，若历史文件中较旧记录出现在较新记录之后，可能覆盖真实较新的复核结论；U25此前仅对doubted做时间比较，confirmed无时间比较。
- **根因**：依赖read_output_history的行顺序，未统一按published_at选最新结论。
- **修复**：U23/U25均按published_at比较，同一symbol只保留当月/当日最新复核结论；U23前序日基线也按data_date与published_at取最大记录。
- **验证**：PR #114精确HEAD `ef3372f856fb7e7d563d046ea40f8dc835e2b517`，Run `51820808272` / Job `160207079493` SUCCESS，201 tests / OK；merge `1777fd78a565d1d2b9c95dfa98ebc8154b29cfef`。未修改U13/U14数据源、策略阈值、自动调权或U08私有数据。
- **防复发**：事件流聚合必须按业务时间戳排序/比较，不依赖JSONL物理行顺序。


## E-120｜共享池白名单helper未接入真实publish写盘且嵌套字段未净化（2026-12-26，PR #115已修复并合入）
- **现象**：旧PR #94新增`public_boxes()`和helper单测，但`core.unit.UnitBase.run()`仍调用`pool.publish()`；latest.json/events.jsonl实际发布路径未使用helper。首轮刷新只过滤顶层字段/生命周期箱，非box嵌套dict/list仍可能带出private_position/token/raw_payload；U08也缺少明确共享池排除；NaN/Infinity可写成非标准JSON。
- **根因**：只测helper/顶层字段，没有覆盖canonical write path、所有嵌套容器、私有单元边界和JSON数值有效性。
- **修复**：`core.pool.publish()`调用`safe_public_payload()`；lifecycle box与非box公共摘要均递归白名单；U08 publish直接拒绝但不影响单元执行；非有限数值丢弃，JSON使用`allow_nan=False`。
- **验证**：PR #115功能/测试HEAD `e38a19159d4138c65b90dd73078a412327963791`，Run `51822756648` / Job `160213292244` SUCCESS，208 tests / OK；之后仅同步文档。
- **防复发**：安全净化必须覆盖canonical write path和所有嵌套dict/list；不能只测helper或顶层key；不得把U08私有持仓放进共享池；非有限数值必须拒绝。


## E-122｜runtime-data只保留当日CI回执导致跨日审计证据丢失（2026-12-26，override-aware已合入main）
- **现象**：ci/snapshot.py仅复制started_at属于当天的ci_*.json；runtime-data force快照会丢弃前一交易日及更早回执，无法回看连续7–14个交易日的组/单元执行证据。
- **根因**：快照保留窗口按自然日当天判断，而不是按A股交易日滚动窗口。
- **修复**：逐日调用calendar.status()，按最近14个交易日取cutoff并保留其间全部日历日回执；尊重force_open/force_closed override。任一日期状态unknown、年度日历缺失，或工作日休市未由workday_closed/override解释时，回退30个自然日。只收normal模式，拒绝test/replay、symlink和越界文件。
- **首轮验证失败复盘**：Run 51822667822有9项失败，根因为_stage()内局部from datetime import date遮蔽模块级date；另一个窗口测试仅patch helper但未提供已完成afterhours组回执。已移除局部导入，并提供带group/started_at/finished_at的完成回执夹具。
- **前一版日历审查**：HEAD 42934c30使用list_trading_days()，虽211 tests通过，但不应用临时override，也无法识别缺失年度/未解释的工作日闭市；该版本未合并。
- **刷新分支首轮失败复盘**：Run 51823739873 / Job 160216436275有8项错误，仍是_snapshot._stage()内局部from datetime import date遮蔽模块级date；已删除该局部导入，所有快照阶段测试恢复。
- **当前验证**：override-aware代码/测试HEAD `e378aa0c1ad3d2030c4919a9ce6b5b3d82c16b0a`，Run `51823848233` / Job `160216779112` SUCCESS，217 tests / OK；PR #118已合并main（merge `9fe93d02fa8c2c34e2ad773f29f2f5aa7766befd`）；旧PR #117关闭未合并。PR #117已关闭，不作为合并候选。自然runtime-data save/restore回读仍待验证。
- **防复发**：审计证据保留窗口必须与市场交易日口径一致；日历未知时宁可多保留，不得把未知当成可安全删除。


## E-123｜公开runtime-data/Actions artifact保留原始CI异常正文（2026-12-26）
- **现象**：ci/run_group.py异常回执包含原始error/cleanup_error文本；原snapshot复制ci_*.json到公开runtime-data，scheduled-run artifact也上传raw日志。异常字符串可能包含URL query、临时路径或其他敏感文本；14交易日保留会扩大暴露窗口。
- **根因**：快照与artifact按文件原样复制，没有在公开持久化边界执行字段白名单。
- **修复**：snapshot写入前对回执做allowlist净化，只保留watchdog和审计所需元数据；原始异常正文不落runtime-data。Actions artifact只上传净化后的governance-observation.json，不上传raw ci_*.json。U08 receipt行被排除。
- **首轮失败复盘**：Run `51826184903` / Job `160224189249`有1项失败，原因是JSON写入尾部把换行转义了两次，落盘出现字面\\n导致Extra data；已改为真实换行。
- **验证**：功能/测试HEAD `eba10d975498c54f98a4a8c686f904005e0db26e`的Run `51826455677` / Job `160225050842`与Run `51826484457` / Job `160225142573`均SUCCESS，243 tests / OK。既有runtime-data分支历史提交未做破坏性改写，未来自然save会写入净化快照。

## E-124｜G2治理摘要只读取当日回执，缺少滚动跨日账本（2026-12-26）
- **现象**：governance_summary._receipts按started_at只匹配today；即使runtime-data保留14交易日，观测摘要仍只展示当天组/单元状态。
- **根因**：摘要消费端未使用runtime-data滚动回执保留窗口。
- **修复**：读取ci.snapshot._receipt_retention_cutoff确定窗口，聚合14交易日及其间日历日回执，输出window_start/end、daily_status_counts、group_status_counts、unit_status_counts和recurrence_counts；历史run_id未知时明确UNKNOWN，不借用当前workflow id冒充。
- **验证**：同一精确HEAD `eba10d975498c54f98a4a8c686f904005e0db26e`的两次Actions Run `51826455677`、`51826484457`均243 tests / OK；新增跨日/周末/过期/test模式/历史run_id不误归属测试。main commit `14e2a9e3857bafe05b1dcbced018058e3ee70edf`已纳入；PR #110旧候选关闭未合并。manifest audit与scheduled summary均continue-on-error，不是新门禁。


## E-140｜U13交易日窗口未应用calendar人工override（2026-12-26，PR #128候选已修复）

- **现象**：U13资金窗口以年度缓存交易日列表构造expected days时，没有应用`core.calendar.is_trading_day()`中的`force_open/force_closed`人工override；临时开市/休市可能使3/5/10/20日窗口错位。日历未知时若使用周一至周五推算，也会把未知误判为完整。
- **根因**：窗口helper直接依赖`list_trading_days()`年度缓存，绕过了逐日override语义和unknown三态。
- **修复**：PR #128候选逐日调用`calendar.is_trading_day()`构造expected trading days；强制开市/休市按override执行；任一日期返回None时窗口整体`calendar_unavailable`，不使用周末推算、不用更早记录补位。
- **回归测试**：覆盖周六force_open、周一force_closed、缺失年度日历；并验证缺任一预期交易日时窗口降级insufficient_data。
- **验证**：PR #128当前候选HEAD `2309944c18dc9083f1132ce6ef166bec686aef8b`；公共执行Run `51928883072` / Job `160553099184` SUCCESS，U13主测试14、窗口测试18、全仓252 tests / OK。
- **边界**：沙箱通过；生产自然交易日回执未验证。未改评分权重/阈值、cron、Secret、真实通知或U08。

## E-145｜盘后资金历史采集时点晚于PIT as_of导致新记录被同次运行拒绝（2026-12-26，PR #130候选已修复）

- **现象**：盘后U13在供应商请求前设置as_of；本轮历史记录的`collected_at`在请求完成后生成，严格PIT聚合发现`collected_at > as_of`，因此刚采集的前一交易日资金流水无法进入同次窗口。
- **根因**：把盘后分钟行情的15:00截止时间误当成资金历史事实的知识时点；两类数据的时间边界被共用。
- **修复**：PR #130候选在所有资金历史源拉取完成后，以`fetched_at`刷新as_of，覆盖`same_day_afterhours_replay`与`same_day_afterhours_no_baseline`；分钟行情`cutoff_time`仍固定15:00，不放宽盘中数据边界。date-only source_available_at仍按保守PIT规则处理。
- **回归测试**：单调时钟18:00:00启动、18:00:02记录采集、18:00:03历史拉取完成、18:00:04后续排名；断言as_of=18:00:03、collected_after_as_of=0，market_all仍UNKNOWN且整体partial。
- **验证**：PR #130串行整合HEAD `c1b4347cc596b9b1ecc9ac73d0f63f2f4097629e`；Run `51929041098` / Job `160553586955` SUCCESS，全仓257 tests / OK。
- **边界**：沙箱通过；生产盘后自然回执未验证，不阻塞闭市期间继续迭代。未改资金评分、阈值、调度、Secret、通知或U08。

## E-146：日期型/时间型source_timestamp被误当完整知识时点（2026-12-26；2026-12-27主线闭环）

- **现象**：事实血缘回执对来源时间戳做安全清洗时，date-only可能被解释为午夜；clock-only不能证明日期；缺秒/紧凑时区/非法日期时间也不能证明完整来源可用时点。
- **风险**：不完整或非法时间片段被误判为完整source_timestamp，会污染事实新鲜度、PIT判断和后续消费者。
- **修复**：PR #150已合并至main `2f78f1a9032815435ffdff7f97f51678b8508f1d`，`core/facts.py::_safe_ref_timestamp`要求完整扩展ISO日期+时钟且含秒；date-only→UNKNOWN、clock-only→time_only，缺秒、非法日期时间、compact offset、超精度小数及尾随垃圾拒绝。PR #151进一步以fact_version区分同秒不同payload快照，merge `1c00a897545a7540d65ad7ecf477f0510f216639`。PR #152的G3消费侧时间戳清洗与生产者契约对齐，merge `6ccf517b5cd7c51df482fc230f64e232b0375091`。
- **验证**：#150精确HEAD Run `52015371533` / Job `160827068613` SUCCESS，337 tests / OK；#151 Run `52015601737` / Job `160827802249` SUCCESS，338 tests / OK；#152 Run `52015896359` / Job `160828746828` SUCCESS，359 tests / OK；三个候选均已合并并回读。
- **边界**：代码/沙箱闭环已完成；生产自然运行中的真实来源时间分布、跨workflow事实持久化仍待实际观察。不能将CI成功写成生产PIT已验证。
- **防复发**：来源日期、时刻、完整时间戳必须分字段/状态表达；不得用默认午夜或当前日期拼接缺失部分。缺少完整时点时使用UNKNOWN/time_only并保留上游诊断字段。

## E-147｜U13板块资金适配器数据时间与分页覆盖不确定（2026-12-26；2026-12-27已合入隔离研究模块）

- **修复状态**：PR #155已将Eastmoney行业/概念日级资金估算和THS即时/3/5/10/20日当前排行适配器合并至main `b11a4c7188ea8bb98c7c8cc6d720822bffa6e1a2`。精确HEAD Run `52017600410` / Job `160834179984` SUCCESS，398 tests / OK，manifest 28 units、0 errors、19 warnings。
- **数据限制**：Eastmoney金额为订单规模分类估算；THS为供应商滚动榜单，原生单位CNY_100M。两者定义不等价，不相加。source_available_at仍UNKNOWN，历史行trade_date_only，THS快照data_date/source_available_at均为空，PIT均false。
- **分页限制**：Eastmoney按动态f62主力净额排名分页；代码标记coverage_status=unverified_dynamic_rank_pagination，只比较前十样本，不声称全板块完整覆盖。缺失/非法total、total漂移、total=0却有行、重复代码名冲突和非有限金额均fail-closed。
- **工作流**：真实供应商探针已改为workflow_dispatch手动触发；无push/PR/cron自动访问。当前模块不接U13生产轮转/评分，不写生产facts。
- **仍待验证**：真实Eastmoney稳定可用性（历史探针曾HTTP 502）、跨源方向一致性、板块列表覆盖稳定性和真实自然运行。THS曾可访问不代表历史PIT数据可用。
- **防复发**：未知来源可用时间不得伪装成完整时间戳；供应商估算不得写成真实主力账户；动态排名分页不得标注全量coverage。

## E-148：堆叠PR父线漂移与旧HEAD回执误用｜历史经验与2026-12-27状态校正

**现象与根因**：多个并行PR在父分支推进后仍保留旧base快照；GitHub显示mergeable不代表子分支已包含最新父线。旧HEAD的CI不能冒充新HEAD验证。

**保留的修复规则**：
- 以最新父线树为底，保留子分支任务文件；重叠文件三方合并。
- 每次父分支推进后重新compare；旧HEAD CI只作历史证据。
- 共享文件单写者；不得强推覆盖其他窗口提交。

**2026-12-27状态校正**：
- #124 U15全球新闻已由clean-main #154替代并合并；#131 U13板块资金适配器已由clean-main #155替代并合并。
- #121/#123/#125/#129/#131/#136/#139/#142等旧PR均已关闭或由新mainline替代；当前main不再等待这些旧PR的Owner批准。
- #154/#155分别通过376/398项沙箱测试；不代表真实RSS自然周末采集、真实Eastmoney稳定可用或U13生产接线已验证。
- 当前开放候选#137/#140、#133/#143、#144/#145/#146、#126、#111、#60均需基于当前main重新核验HEAD/base/依赖和精确CI。
- 本节记录的是分支治理经验，不代表任何旧分支仍是当前mainline合并入口。

## E-149：公共Runner精确HEAD校验脚本的期望SHA未全量替换｜2026-12-26

**现象**：U14市场广度候选第一次公共Runner补测在`Verify exact source HEAD`失败，单测步骤未执行。

**根因**：更新验证工作流时使用单次字符串替换，只更新了checkout ref，未同步更新第二处expected SHA断言；不是源码测试失败。

**恢复**：回读工作流发现旧SHA仍存在；将所有旧SHA字面量全量替换并回读确认旧SHA出现次数为0、新SHA出现3处；重新触发Run `51947294160` / Job `160611022781`，精确SHA校验、完整单测和只读manifest审计全部SUCCESS。

**预防**：每次改验证目标SHA后，必须对工作流文件回读，确认checkout ref、断言和摘要中的SHA一致，再触发运行。

## 2026-12-27｜当前mainline状态覆盖（本节为唯一当前状态入口）

- 当前main：`0486c643c60f0cee8a13529fdcc31374f8be56cc`。
- 已合并：#128/#130 U13盘后窗口与历史资金修复；#147日历公告脚本入口；#148 U14来源时间严格校验；#149 Watchdog/POOL_TEST隔离与afterhours独立性；#150事实写入血缘；#151同秒事实快照不可变；#152 G3/G4只读治理观测；#132 PROGRESS与全框架检查点。
- 已关闭为superseded：#121、#125、#129、#139、#142、#123。旧PR历史和CI不得作为当前Open任务或mainline待审批事项。
- 当前主要Open/Draft候选：
  - #131 U13行业/概念资金源适配器：已由clean-main #155合并；仍保持隔离研究，来源可用时间UNKNOWN、金额分类估算、动态分页覆盖未证明，不接生产评分。
  - #124 U15周末全球宏观新闻：已由clean-main #154合并；旧#123父线已关闭，原分支仅供历史回溯。
  - #133→#143 U27通知outbox/并发锁：default-off、mock-only，不配置Secret、不启用真实发送。
  - #137→#140 U26案例成熟度与U23-U25消费链：继续核对与#138重复项后再推进；不得自动修改策略阈值/权重。
  - #144 U14市场广度/分钟线、#145 Qlib历史档案、#146 BaoStock证券状态/复权：source_available_at、证券状态、量额单位、PIT或底层数据授权未全部验证，不进入ASOF_READY或生产评分。
  - #111 15:45 afterhours fallback：须与已合并#149 Watchdog契约去重，不叠加重复调度。
  - #126启动自检文档、#60 U28只读SQLite审计：先核对权威入口和已有实现，避免孤立手册/重复工具。
  - #136本PR的旧分支状态仅为历史；当前文档刷新由其clean-main替代PR承接。
- 本文件前文及D5-D9自学习记录中所有2026-12-26的PR/HEAD/CI表均为历史快照；最新状态只以本节和PROGRESS.md顶部检查点为准。
- 共享文件责任：#132独占PROGRESS；#136负责ERRORS/blueprint/D1-D9。共享文件单写者，不并行覆盖。
- 生产自然schedule、runtime-data真实回执、真实市场源、真实通知和实盘环境未由本次沙箱CI证明；本轮未读取runtime-data。
- 安全边界：未改生产Cron、Secret、Runner权限、真实通知、策略阈值、U08私有数据或交易行为。只提示、不下单；单元独立、失败局部隔离；G1-G4只读观察，不新增中央门禁。


## 2026-12-27｜U15/U13后续mainline状态覆盖

- 当前main：`b11a4c7188ea8bb98c7c8cc6d720822bffa6e1a2`。
- #154已合并U15官方全球新闻与周末跨日传递；#155已合并U13板块资金隔离适配器。测试分别376/398项通过。
- #131/#124旧PR已关闭为superseded；不得继续把它们写成待Owner合并。
- U13板块适配器仍是隔离研究数据，不进入PIT历史窗口或生产评分；U15 RSS条目时区缺失/future/invalid仍隔离。
- 生产自然周末RSS、真实Eastmoney可用性、真实市场数据、真实通知及实盘未验证；本轮未读取runtime-data。


## E-150｜U14可选适配器测试夹具未初始化导致精确HEAD CI失败（2026-12-27）

- **现象**：PR #144刷新到当前main前，精确PR Run `52019877497` / Job `160841503982`有3项测试报错，均为`TencentQuoteVolumeUnitTests`中的新增可选适配器测试访问`self.unit`时触发AttributeError。
- **根因**：新增测试方法放在未初始化U14实例的测试类中，测试夹具与方法归属不一致；不是U14生产采集逻辑或数据源接口失败。
- **恢复**：只补测试fixture初始化，未改生产适配器行为。修复HEAD `d65b74bdb8f8cda42257e0b825ef780e8039ad53`；精确PR Run `52020028680` / Job `160841997622` SUCCESS，492 tests / OK；随后由PR #160以495 tests / OK整合进main。
- **防复发**：新增/移动测试方法时必须同时检查所属TestCase、setUp/tearDown和共享fixture；每次以实际PR HEAD运行完整测试，并检查具体错误栈。
- **状态边界**：测试夹具问题已修复并通过沙箱CI；原PR #144 closed/unmerged，功能由#160合入。U14适配器仍default-off；source_available_at、分钟交易日期、量额单位及第二同语义源仍UNKNOWN/PARTIAL，不进入ASOF_READY或生产评分。


## E-151｜U28 T1只读审计成功但运行时证据未达标（2026-12-27）

- **现象**：PR #60当前HEAD `864e8b3dd4cf4e1f49e3bd05cad1c2f337832f35`的Audit Run `52021399980` / Job `160846382134` SUCCESS，16项谓词测试通过；Unit-tests Job `160846396321` SUCCESS，502 tests / OK，manifest 28 units、0 errors、19 warnings。但审计artifact明确`ready_for_t1=false`。
- **事实**：只读runtime-data commit `4cd9959a5e4c1a4c6d66809bec077967a97122bd`；U28 SQLite integrity=ok，normal/success，fact_date=2026-12-25，broad_snapshot_rows_written=5584；但broad_path_status=warming_up、broad_baseline_ready_count=0、universe_scan_complete=false。SQLite run_id为`u28_pre_layout-20261225171700-dcf616`，prelayout group receipt的run_id为UNKNOWN，无法精确绑定；实际运行17:17–17:18，不在10:25–10:45目标窗口。目标watchdog 10:07/10:27/10:47均无匹配；当日仅见04:19、08:32、15:04、22:44记录，未见成功prelayout catchup。
- **根因/边界**：这是运行时证据缺口，不是审计脚本或CI失败。当前main已配置10:25 prelayout和07/27/47 watchdog；本轮不改生产cron，不手动触发生产组，不把workflow绿色误报为T1就绪。
- **恢复与预防**：审计器已要求run_id/normal mode/coverage精确匹配，skipped watchdog不计成功，缺失prelayout必须有成功catchup_plan和U28成功回执，并要求broad_baseline_ready_count至少1。保留只读审计artifact与runtime-data commit SHA；下一交易日复查自然运行。
- **状态**：审计代码与回归测试已通过沙箱CI；T1未就绪、生产/真实环境未验证。未写runtime-data、未读U08私有状态、未改Secret/Runner权限/策略阈值/真实通知。



- **2026-12-27二次只读审计观察**：main触发Run `52046288865` / Job `160926564828` SUCCESS，Artifact `17950541489`；runtime-data commit仍为`4cd9959a5e4c1a4c6d66809bec077967a97122bd`，`ready_for_t1=false`。SQLite integrity=ok、run_success=true、same_day_fact_date=true、broad_snapshot_rows_written=5584；但broad_baseline_ready_count=0、prelayout实际17:17不在10:25窗口、group receipt run_id=UNKNOWN、三个目标watchdog窗口缺失。此为同一根因的第二次审计观察，不新增E编号，不计为新的源码失败；下个交易日继续观察自然回执。
## E-152｜720-commit旧堆叠PR造成重复实现风险，需选择性提取（2026-12-27）

- **现象**：PR #42及堆叠子PR #51/#52/#55/#56相对当前main约落后720 commits；直接合并会把旧版core/unit、ci/run_group、U13/U14和多份历史实现覆盖到新主线。
- **根因**：长周期多窗口并行后，子PR继续以旧父分支为base，后续主线已通过#149/#155/#160实现同类能力，导致旧分支仍显示大量ahead提交但功能已被更新实现替代。
- **核对证据**：当前main已具备unsupported mode fail-closed及对应测试；Watchdog receipt/order由#149及当前测试覆盖；U13/U14由#155/#160覆盖；core.time_context由core.clock/core.facts替代；core.performance由U24/U26交易日表现逻辑替代；core.fund_flow_windows由U13窗口实现替代。
- **恢复**：不合并整个PR42堆栈；保留历史分支并逐文件对照。发现U01/U02/U04仍缺少watchlist在同日证据缺失时的安全保留能力，已单独移植到PR #164（仅pending/unverified、不晋升、不发布，U08排除）。
- **预防**：每个旧PR先比对当前main的文件Blob、功能和测试，再决定关闭、保留或选择性移植；不得按ahead commit数判断可合并性。共享工作流单一写入者，其他旧PR必须基于当前main重新评估。
- **状态**：PR #164测试仍queued；未合并、未改生产调度/权限/阈值、未读U08私有数据。旧PR堆栈不阻塞独立READY任务。


## E-153｜U01/U02/U04缺证据回退未显式提供空pending生命周期箱（2026-12-27）

- **现象**：PR #164连续三轮精确HEAD CI发现同一source contract缺口：Run `52023320899`（501 tests）先发现U01；修复后Run `52023640868`（502 tests）发现U02；修复后Run `52023798020`（503 tests）发现U04。各轮新增的watchlist fallback行为测试均通过。
- **根因**：三个单元都只在pending列表非空时动态添加`pending`键；源单元生命周期契约要求所有返回路径显式包含`pending`，即使为空也必须给出`[]`，以便下游稳定消费。
- **恢复**：U01/U02/U04的insufficient_data、partial和正常返回路径现均显式提供pending箱；新增market_all缺失时的空pending回归测试，并保留缺板块/成员/K线fallback测试。
- **验证**：当前HEAD `e28441f200305ade6b0c71d183f3d8a2340bea47`，Run `52023990659` / Job `160854626754` SUCCESS，504 tests / OK；manifest 28 units、0 errors、19 warnings。
- **防复发**：新增/调整unit生命周期box时，所有成功、partial、insufficient_data和无候选返回路径均显式提供raw/watch/candidate/recommend/pending等约定键；以source contract测试和完整unit suite验收。
- **状态**：PR #164已Ready for review但未合并；仅沙箱CI验证通过，生产/真实环境未验证。U08排除，不改生产调度、Secret、Runner权限、策略阈值、真实通知或交易行为。


## E-154｜BaoStock停牌量额空字符串被误判为非零异常（2026-12-27）

- **现象**：早期全市场探针将停牌行volume/amount空字符串当作非零异常，误报14–17条“invalid suspension shape”。
- **根因**：把供应商缺失值与数值0混为一类；停牌状态字段tradestatus=0、价格形态OHLC=preclose与成交量额是否有数值是三个独立维度。
- **恢复**：将指标拆分为价格形态异常、停牌量额缺失、停牌量额非零。精确Run `51960625911` / Job `160652821445`显示四个历史日截面停牌价格形态异常0、量额缺失14–17、非零量额0；Run `52011613378` / Job `160815250564`复核2024-07-16停牌17行，OHLC均等于preclose、量额空字符串17、非零0。
- **防复发**：保留原始值类型；显式数值0才可记0，空字符串/None必须记UNKNOWN；状态、价格、量额分别验收，不把一个字段推断成另一个字段。
- **状态**：研究探针修正并通过沙箱CI；仅四个历史日截面和样本验证。BaoStock底层数据授权、source_available_at及系统PIT仍UNKNOWN；不接生产、不公开分发原始数据。


## E-155｜组级幂等回执测试夹具缺少必需时间上下文（2026-12-27）

- **现象**：PR #167旧HEAD `83ee5d11dc21e9f1c737c45a9555390b30eec8c1`的两条PR Run `52036904494`与`52036904481`均在`test_running_receipt_is_updated_in_place_with_terminal_result`失败；`_finish()`写GitHub Step Summary时触发`KeyError: 'phase'`。
- **根因**：测试fixture只构造了group/mode/started_at/receipts/idempotency，漏掉`phase`与`trade_day`；而`_finish()`按生产summary契约读取这两个必需字段。生产normal、closed-market skip、duplicate-skip及watchdog路径均从`market_context()`填充这两个字段，因此不是生产幂等逻辑缺陷，而是测试fixture不符合调用契约。
- **恢复**：PR #167仅在该测试fixture补入`phase='closed'`与`trade_day='2026-12-25'`；未放宽`_finish()`、未改生产调度/业务逻辑。修复HEAD `953f373633729ea9b42d203c539a4c8f5b27c788`，测试Blob `f7d1c80d0a8ebdd78bd308cc3a4d7cfbe6b15c4f`。
- **验证**：Run `52037200376` / Job `160897336532`与Run `52037200372` / Job `160897336271`均为PR事件且head_sha精确绑定`953f3736...`，均SUCCESS、506 tests / OK；前者manifest 28 units、0 errors、19 warnings，artifact `17946627641`。
- **防复发**：测试共享finalizer/receipt writer时，fixture必须满足真实生产summary schema；新增字段前核对所有调用路径；不得为通过不完整fixture而给生产字段随意增加默认值。测试需同时验证running receipt原路径被原位更新、workflow_run_id保留和终态落盘。
- **指纹**：`missing_import_or_fixture`（关联`assertion_contract_mismatch`）。两个失败Run是同一fixture缺陷的重复观察，按一个错误事件计数。
- **状态边界**：当前精确HEAD公共Runner沙箱验收通过；PR仍Draft/Open、未合并；生产调度、跨workflow持久化及真实同键重复触发尚未验证。


## E-156｜U28只读审计workflow路径过滤器未匹配真实触发文件
- **指纹**：`workflow_path_filter_mismatch`（关联`schedule_entrypoint_drift`、`receipt_semantics`）。
- **事实**：PR #178合并后，workflow配置的push路径为`audit-trigger-*`，实际仓库触发文件名为`audit-trigger.txt`；glob中的连字符与真实文件名的点号不匹配，导致首次main push没有产生专用审计Run。修正为精确路径`audit-trigger.txt`后，Run `52046288865` / Job `160926564828`成功启动并完成，上传Artifact `17950541489`。
- **根因**：修改workflow path filter时只检查了glob意图，没有把过滤器与仓库中的实际文件名逐字比对，也没有自动化测试覆盖触发文件名。
- **修复**：main commit `13c509fc4667d3a8e82decdd403822749aaf328f`将过滤器改为精确文件名；专用审计Run已成功触发。该Run的业务结果`ready_for_t1=false`是运行时发现，不是workflow失败。
- **防复发**：新增回归测试`tests/test_u28_independent_schedule.py::U28IndependentScheduleTests::test_runtime_audit_trigger_path_filter_matches_actual_filename`；每次修改paths过滤器时，必须校验真实路径存在、glob命中，并核验触发后的run_id/head_sha。
- **验证状态**：workflow触发已验证；本次新增回归测试已在PR精确HEAD `1b8e677c26587bd3b86b0edfb39750e50b069764`通过Run `52046835399` / Job `160928331780`，536 tests / OK。不得把运行时T1未就绪误报为代码测试失败。

## E-157｜跨轮上下文脱敏导致写回凭证不可重构（2026-12-27）
- **指纹**：`context_redacted_credential_unavailable`（关联`client_channel_false_negative`）。
- **事实**：12-27 13:0x 轮曾以用户分段 PAT（93字符）完成 PR #183 全部写回；13:2x 起同路径连续 `Authentication failed` / 401，shell 侧 `${GH_PAT}` 长度仅 11（占位串）。按 E1–E5 分层排查（变量长度检查；remote URL 残留、`.git-credentials`、SSH、env、workspace 日志、姊妹仓与仓库文档逐项核对）确认凭证本身不可用，非通道假阴性。
- **根因**：会话上下文跨轮重渲染会把用户消息中的完整凭证替换为脱敏显示形式（如 `github…nkgk`，保留首尾）；模型生成时只能使用当前可见文本，而 GitHub PAT 字符集不含省略号，无法重构。首轮拼接的完整凭证仅当轮有效。
- **修复**：用户 13:45 轮重发完整 PAT 后，同轮一次性完成 push → PR #184 → CI 回执 → squash 合并 → PROGRESS 同步（Run `52064659498` / main 首跑 `52064803126`，远端 main 回读一致）。降级路径已实证：`git format-patch` 导出 + 匿名只读监控。
- **防复发**：写回任务在凭证完整可见的当轮一次性完成，不留跨轮 push 尾巴；断点续作发现凭证仅剩脱敏形式时，直接走 patch 导出或重新索取，不做拼接猜测、不从掩码猜值、不回显凭证。
- **验证状态**：恢复后写回已验证（PR #184 squash `39ee4408`、PROGRESS 同步 `0c38b07e`、CI 双回执 SUCCESS）。流程性规则暂无代码回归测试（regression_test=pending，候选补测：凭证占位串检测 helper）。


## E-158｜U15周末global_collect迟到补跑且EIA两路feed失败（ERR-2026-12-28-U15-EIA-FEED-PARTIAL-001）

- **类型**：全球资讯来源局部抓取失败/回执质量部分完成；不是整个U15单元停机。
- **复发键**：`U15_EIA_FEED_FETCH_FAILURE`。
- **精确证据**：scheduled-run `52052363091` / Job `160946183639`，workflow head `68e1c2c2ff9ea29479423102959e5150b0da447b`；runtime-data回执 `data/logs/ci_global_collect_20261227_114448_564866_52052363091.json`；U15 output `data/shared_pool/outputs/u15_global_review/latest.json`，published_at `2026-12-27 11:44:51`、data_date `2026-12-27`、run_id `u15_global_review-20261227114448-4a4781`。
- **来源状态**：Federal Reserve press 8条OK；Federal Reserve monetary 8条OK；ECB press 8条OK；ECB operations 0条/empty；EIA Today in Energy failed/FetchError；EIA press failed/FetchError。最终global_news 24条，offhours_context为空。该回执为迟到补跑且partial，不是完整成功。
- **根因状态**：UNKNOWN。当前U15 feed_status仅记录`feed_error_type=FetchError`，没有保存足以区分DNS/TLS/HTTP/timeout的安全分类；不得猜测是EIA永久不可用、网络封锁或API变更。
- **当前保护**：来源级失败隔离有效，其他Fed/ECB来源仍产出；不得因EIA单源失败把整个U15标停机，也不得把24条部分数据标成全量完成。
- **后续修复**：为feed adapter增加不含凭据/完整请求头/响应正文的安全错误分类（HTTP状态、timeout、DNS、TLS、connection、parse/empty），保留source_id/run_id/attempt/时间；对EIA端点执行只读连通性与响应格式检查；只有验证端点/网络根因后才选择修复或替代来源。不得删掉EIA源或以非官方来源冒充官方。
- **状态**：PARTIAL / ROOT_CAUSE_UNKNOWN / NEXT_NATURAL_RUN_RECHECK；截至本轮检查，最新观察到的scheduled global_collect仍是Run 52052363091，未发现更新的自然global_collect回执。此项需在下一自然调度后只读复核。


## E-159｜公开Runner通知烟测因无通道Secret而未发送（ERR-2026-12-28-NOTIFICATION-SMOKE-PUBLIC-RUNNER-SECRET-SCOPE-001）

- **类型**：验证环境/凭据作用域不匹配；不是PushPlus/SMTP服务商拒绝。
- **复发键**：`PUBLIC_RUNNER_NOTIFICATION_SECRET_SCOPE_MISMATCH`。
- **精确证据**：`a-share-cloud-runner-test` Run `52118107353` / Job `161156358415`，workflow `notification-channel-smoke-test`，branch `notification-smoke-once-20261227`，source HEAD `7e6ce779ab347d62bd2b636748495b8446c1c434`。checkout和依赖安装成功；发送步骤环境中的PUSHPLUS_ACCESS_KEY/PUSHPLUS_TOKEN/PUSHPLUSTOKEN、SMTPHOST/SMTPPORT/SMTPUSER/SMTPPASS、MAILTO、SMTP_HOST/SMTP_PORT/SMTP_USER/SMTP_PASSWORD、REPORT_TO/REPORT_FROM均为空；输出`channels=none`、`accepted=False`、`detail=no_notification_channel_configured`。
- **根因**：烟测在公开验证仓的Runner环境执行，而该环境没有配置私有通知通道凭据。失败发生在调用发送bundle后因没有可用通道返回；没有证据显示PushPlus或SMTP服务商拒绝，也没有真实消息发出。
- **纠正**：禁止把私有通知Secret复制到公开Runner。真实通道烟测必须在原私有仓具备Secret的可信执行环境中进行；若该环境无Runner额度/不可分配，则状态为`BLOCKED_ENVIRONMENT`，不能用公开Runner的`channels=none`推断通道不可用，也不能标记真实送达。
- **安全边界**：本Run没有外发通知；不读取/输出Secret值；不改生产Secret、权限、通知开关或调度。
- **状态**：BLOCKED_ENVIRONMENT / NO_PROVIDER_REQUEST / NO_DEVICE_DELIVERY_VERIFICATION。历史PushPlus/SMTP accepted回执仍是历史服务端回执，不等于本轮真实送达。

### E-159 补充回执｜历史邮件触发路线复测成功（2026-12-28）

- 纠偏：E-159记录的公开Runner无Secret仍然是已确认事实；它只解释该公开Runner为什么没有发出请求。后续排查发现当前主仓直连PushPlus API的失败（Run 52153037394，PUSHPLUS_TOKEN_NOT_CONFIGURED_IN_XIAOYI_REPO）同样属于主仓凭据作用域缺失，不是PushPlus服务商拒绝，也不能否定历史邮件触发路线。
- 历史路径恢复：从Gmail历史已发送记录恢复此前成功的Gmail→PushPlus邮件触发→微信路线，复用原收件目标发送单条无敏感信息测试邮件；Gmail已发送记录回读成功，未发现退信。
- 终端回执：用户确认于2026-12-28 04:50:55在微信收到标题“A股系统微信推送通道复测”的消息。因此历史邮件触发路线本次达到DEVICE_DELIVERY_CONFIRMED。
- 防复发：新增NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001，分别诊断邮件触发与HTTP API、区分仓库/Runner凭据作用域，并将调用尝试、邮件Sent、服务商accepted、设备实际收到分层记录。不得把单一路线缺Secret误判为全局通道不可用。
- 边界：本次只验证历史邮件触发路线的一次端到端送达；没有验证U27 worker使用该路线，没有启用U27双重opt-in，没有改Secret、收件人、workflow/cron、Runner权限或生产调度。U27仍default-off，生产定时推送仍待独立接线和授权验收。


## E-160｜旧分支/旧主干快照被误当成当前状态，造成重复开发与错误判断（2026-12-28）

- **主指纹**：`stale_evidence_sha_mismatch`；关联：`superseded_pr_duplication`、`stale_input_unlabeled`。
- **现象**：跨轮续接时仍可能沿用历史main SHA、旧PR base、旧stacked父分支和旧PROGRESS快照，误把已被main替代的旧实现当成当前缺失能力；旧分支ahead很多但behind巨大，容易诱发重复开发或错误合并。
- **本轮实查基线**：xiaoyi-astock main `789eb36c76825ef16285969f04f6bb41a33e6122`。旧U26蓝图分支87/843、U26 AI比较123/843、U26共享采集115/843、U14 Baostock 17/90、U14 Qlib 9/90、旧Watchdog 9/322；PR #211为6/11 diverged，PR #213为6/0。
- **根因**：已有RUN_PR_EVIDENCE_RECONCILIATION_001要求每个PR实时compare，但启动preflight只验证本地规则标记、明确不查询GitHub；既有PR workflow也没有对所有PR执行远端base/head祖先关系检查。人工纪律没有形成自动调用回执。
- **修复**：新增只读ci/repository_freshness.py与全PR触发pr-branch-freshness.yml；检查目标base是否包含当前main、PR head是否包含目标base，并将Actions事件base/head SHA与远端ref比较，识别排队期间主干或分支推进。stacked PR父分支陈旧时同样报告，不只看子PR自己的ahead/behind。
- **防复发**：规则REPOSITORY_FRESHNESS_AND_STALE_BASE_001进入AGENTS、全模式启动自检、preflight required files/markers及负向测试；新增正负Git图测试覆盖新鲜PR、head落后、stacked父分支落后、事件SHA竞态、缺失事件字段和fork PR ref。新鲜度workflow只影响对应PR集成资格，不阻塞其他独立工作；不自动rebase/merge/push/删除分支。
- **验证**：PR #214最终候选HEAD `4803e1d189ea3a0ad2c5464d7d3a9f125d632417`；freshness Run `52177349169` / Job `161346428451` SUCCESS，日志明确main/base SHA均为`789eb36c76825ef16285969f04f6bb41a33e6122`、head为候选HEAD、base_behind_main=0、head_behind_base=0、status=pass；全量测试Run `52177349122` / Job `161346428427` SUCCESS，607 tests / OK，manifest 29 units / 0 errors / 1 warning，artifact `18003590352`；Actions merge checkout tree与PR HEAD tree完全一致。
- **限制**：该workflow自动执行并产出检查结果；GitHub分支保护/required-check设置本连接器无权读取（API 403）或修改，因此不能声称已验证GitHub合并按钮被硬性拦截。会话启动时仍须读取当前main/PR/compare；如果远端证据不可用标UNKNOWN，不能退回历史快照当现状。
- **初始状态（本条最初记录时）**：PR #214 Open、mergeable、未合并；该状态只描述当时的候选HEAD，后续PR合并与主线状态见下方按时间追加的补充，不得跨轮沿用。

### E-160补充｜主干推进后已打开PR不会自动重检（2026-12-28）

- **新发现**：PR #214合并后main从789eb36c推进到e9fe3e4；PR #213由6 ahead/0 behind变成6/19，PR #215由14/0（创建时）变成17/19。此前PR freshness workflow只响应PR事件，主干push没有触发全部现存PR重新检查。
- **根因**：仅有PR opened/synchronize/reopened/edited触发器，不能覆盖base main更新导致的陈旧状态；旧PR可能保留历史成功检查结果。
- **补强**：同一pr-branch-freshness workflow增加push main触发，通过只读GitHub API枚举全部开放PR并逐项检查；发现陈旧项写入Actions summary，但库存审计本身exit 0，不阻断main或业务运行。对应PR自身检查仍在PR事件时失败；不自动rebase/merge/push/删除。
- **回归**：tests/test_repository_freshness.py::RepositoryFreshnessTests.test_mainline_audit_reports_stale_prs_without_blocking_main；preflight新增mainline inventory调用口缺失负向测试。
- **状态**：第二层候选位于PR #217，候选HEAD 281c8307001c4f3fe66d12c73c5a7471961b4c75；Run 52178619086 / Job 161350475075 SUCCESS，开放PR库存25个、23个陈旧、2个新鲜；Run 52178619030 / Job 161350474856 SUCCESS，609 tests / OK；Run 52178619027 / Job 161350474898 SUCCESS，53 E IDs / 68 heading blocks。PR #217尚未合并。

### E-160补充｜PR #217合并后的主干库存实测（2026-12-28）

- **合并回读**：PR #217已合并，main HEAD 8984170aafb3e6df3feaed6dbb17f030ce01c6ed；PR #214亦已合并。两层freshness实现均已进入main。
- **自动验证**：main push触发Run 52179022553 / Job 161351782809 SUCCESS；只读枚举24个开放PR，24个全部陈旧。PR #216 head落后44、#213落后55、#211落后134；#57目标父线落后887；#29/#25/#24/#18/#15/#14/#13/#12/#11/#10/#9目标父线落后930。完整清单以Run summary为准。
- **结论**：旧PR的历史绿灯不再能被当作当前新鲜度证明。主干push库存审计确实被触发并产出全量回执；它只报告，不阻断main和业务运行。
- **剩余限制**：GitHub branch protection读取403，required-check硬性拦截状态UNKNOWN；24个陈旧PR尚未逐项清理，未批量改写或删除。

### E-160补充｜仓库事件Hook＋定时兜底已进入主干（2026-12-28）

- **实现**：PR #221已合并，main HEAD `cb918610578b0cf909b4a228990d8b40b10983f0`。`pr-branch-freshness.yml`现有PR事件、main push事件之外，新增每小时UTC第17分钟schedule和workflow_dispatch，复用同一只读开放PR库存审计；未新建第二套脚本。
- **精确HEAD测试**：PR HEAD `172934dbed17bc0e8acd9d740bff1a08923e1898`，Run `52181575439` / Job `161360072905` SUCCESS，619 tests / OK，manifest 29/0/1，artifact `18004657722`；freshness Run `52181575412` / Job `161360072521` SUCCESS。
- **事件Hook真实回执**：合并后main push Run `52181666511` / Job `161360359513` SUCCESS，检查23个开放PR，23个陈旧。证明push触发链实际运行。首个每小时schedule自然tick尚未到达，保留待验证。
- **硬门禁边界**：branch protection读取403，rulesets API返回空数组；required-check硬性拦截未知/未验证。PR freshness检查能失败并报告，但不宣称它已强制阻止手工merge。
- **对话Hook边界**：ChatGPT平台级on-message webhook不可用。云仓Issue #180记录同轮把新想法落到规范Issue/PR、再由GitHub事件Hook执行的替代方案。每日对话同步Automation创建被计划限制拒绝（3/3活动任务槽；hourly不支持），没有停用现有U15/U13/U26预约。
- **结论**：仓库侧已经有真实事件触发＋定时兜底代码；对话消息本身仍需助手同轮创建/更新规范GitHub记录，不能把GitHub Hook说成ChatGPT消息Hook。

### E-160补充｜PR #224跨仓复用、PR #223/#228合并与公共调用烟测（2026-12-28）

- **PR #224**已合并，main `62b09296b9c37686d314006228c6b121d5d8842a`；Freshness workflow开放`workflow_call`。精确HEAD Run `52182115620` / Job `161361793591` SUCCESS，619 tests / OK，manifest 29/0/1；freshness Run `52182115627` / Job `161361793673` SUCCESS。
- **PR #223刷新与合并**：旧HEAD `d4ce983f6eed37915c8df08adb04aef1f54a58c0`落后4后，使用非force双亲merge commit `32189b9ad129c003a3640e24fc6922e995ea5880`刷新到main；最终HEAD `71910776019956b1681a7b24bbf29f0ae9a67fe4`，12 ahead / 0 behind，U28全量测试619/OK、fingerprint map validator SUCCESS（71 heading blocks/53 unique IDs/E-160×5）、freshness SUCCESS，已合并为main `4e3641b4825796761e6513c4052878a7e1d4f1f8`。旧的“新HEAD测试待跑”记录已被本条取代。
- **PR #228 U29增量合并**：从main `4e3641b...`重建，最终HEAD `40de2049c401826a19e52dc6e2c64c372ef5372e`，4 ahead / 0 behind；Run `52183354301` / Job `161365781421` SUCCESS，preflight 14/14 required files、49/49 markers、missing_files=[]/missing_rule_markers=[]，619 tests / OK，manifest 29/0/1；freshness Run `52183354413` / Job `161365781406` SUCCESS，base_behind_main=0、head_behind_base=0、reasons=[]；merge-ref tree与HEAD tree相同。已合并为main `9ad73afef4bf9ee7986c77a8283b34188ada2205`。旧PR #213/#222已关闭未合并，保留分支和历史回执。
- **公共跨仓调用烟测**：公共Runner测试PR #91（`a-share-cloud-runner-test`）Run `52182803200` / Job `161364005771` SUCCESS；Reusable Workflow从xiaoyi公开main `62b09296...`被外部公共仓实际加载并执行，7个步骤全部完成；PR事件`base_behind_main=0`、`head_behind_base=0`、`reasons=[]`、`status=pass`。库存审计检查55个PR、53个陈旧。PR #91仅为诊断，已关闭未合并；未使用私有源码、Deploy Key或Secret。
- **中央私仓调用故障**：中央PR #181已合入`ai-cloud-workstation` main `f6fe69e59fc28d9b8b0fe7ddce13f3acd38ed2ca`。中央PR事件Run `52182352221` / Job `161362560966`与main push Run `52182449643` / Job `161362876780`仍为PRE_RUNNER失败（steps空、日志BlobNotFound）；同轮`node-tests`/`active-task-index`亦无steps/log archive，Cloudflare Worker Builds另有失败。公共调用烟测已排除Reusable Workflow本身的通用跨仓调用故障；中央私仓执行环境/额度/仓库策略仍为ROOT_CAUSE_UNKNOWN，不能擅自认定为额度问题，也未改权限或账单设置。
- **合并后主线库存**：PR #228合并触发main push Run `52183545132` / Job `161366404535` SUCCESS；该Run在旧PR #213/#222关闭前检查25个开放PR、25个陈旧。随后PR #213/#222因已被PR #228取代而关闭，分支未删除。当前开放PR清单需按下一次远端读取为准。
- **PR #227 exact-checker-pinning状态**：HEAD `8af05390c452fd69a9a9b757be68ae3a6034e14c`、base仍为`4e3641b...`。历史上相对main `75074e62...`为6 ahead / 0 behind时，freshness Run `52185156280` / Job `161371634267` SUCCESS（旧event base SHA仍为4e3641b，status=pass、reasons=[]），全量Run `52185156359` / Job `161371634329`为621 tests / OK；PR #232随后合入main `b9acf2e...`，当前重新比较为6 ahead / 12 behind，旧绿灯已过期，须在最新main上刷新并重验。
- **GitHub Contents写回文档**：PR #232已将Contents API恢复文档和客户端通道经验合入main；PR #226/#229均已关闭（未合并），其分支保留。PR #226两份文档内容已由main保留/扩展；PR #229中的Freshness代码与测试已与main一致，旧PROGRESS/指纹快照不再作为实时依据。
- **PR #232文档/指纹同步已合并**：merge/main `b9acf2e0a81e4bff500f0f90ae56dc6bcc1d640d`；候选HEAD `a8c126937d5c9d6d832d77f7bbcb84e13725adbf`，11 ahead / 0 behind，621 tests / OK、manifest29/0/1、fingerprint map 54 entries / 54 unique IDs / 72 heading blocks、freshness `base_behind_main=0/head_behind_base=0/reasons=[]`；merge-ref tree与候选HEAD tree完全相同。旧PR #229/#226随后关闭未合并，分支未删除。
- **定时Hook边界**：每小时UTC第17分钟schedule已合入；截至本条，首个自然schedule tick尚未取得回执。手动/PR/main push事件已分别验证，不能用这些回执替代schedule自然触发。
- **结论**：公共调用已验证；私仓调用仍是环境级未定位故障。主线库存只读报告、不自动rebase/merge/push/删除分支；旧HEAD绿灯不跨主线推进沿用。


## E-161｜PR事件携带历史base SHA导致新鲜分支被误判陈旧（2026-12-28）

- **主指纹**：`stale_event_base_sha_false_rejection`；关联：`stale_evidence_sha_mismatch`、`event_payload_staleness`。
- **现象**：PR #227分支已包含当时当前main，实时Git图为5 ahead / 0 behind；但freshness Run `52183873023` / Job `161367468635`仍失败。
- **直接证据**：日志显示当时当前main/base为`9ad73afef4bf9ee7986c77a8283b34188ada2205`，当前head为`5ba09bbd6dd05c8fc92c93334bd1b2bde0010d19`，`base_behind_main=0`、`head_behind_base=0`；事件字段`base_sha_from_event`却为旧值`4e3641b4825796761e6513c4052878a7e1d4f1f8`，旧代码将其差异直接加入失败原因`target_base_advanced_since_workflow_event`。
- **根因**：把PR webhook payload中的base SHA快照当作当前base ref。目标分支推进后，事件payload可保留历史base SHA；当前远端base/head和祖先关系才是判断PR当前新鲜度的权威证据。旧实现把“事件字段陈旧”误判成“PR分支陈旧”。
- **修复**：PR #231已合并，main `75074e62b3e78451544595e0ec05c8abed4a1e5e`。仅修改`ci/repository_freshness.py`与`tests/test_repository_freshness.py`；当前远端refs/ancestry决定pass/fail，事件base SHA差异保留为`event_base_sha_stale`诊断字段，不再单独判fail；head事件SHA变化仍fail，当前head未包含当前base仍fail。
- **正反回归**：旧event base SHA但当前head已包含当前base→PASS；旧event base SHA且当前head未包含当前base→FAIL；原head在workflow event后推进的负例继续保留。
- **验证**：PR #231 HEAD `7df530d532b1f353ede93b302cd983e6a4d97008`；freshness Run `52184156039` / Job `161368383225` SUCCESS，base_behind_main=0、head_behind_base=0、reasons=[]、status=pass；全量测试Run `52184156066` / Job `161368383175` SUCCESS，621 tests / OK，manifest 29 units / 0 errors / 1 warning，artifact `18005089326`；已合并并回读main。
- **剩余事项**：PR #227仍是独立的exact-checker-pinning候选，当前HEAD `8af05390c452fd69a9a9b757be68ae3a6034e14c`相对最新main `52ae5d0...`为6 ahead / 24 behind；此前6 ahead / 0 behind时的621 tests / OK与freshness pass是历史有效回执，但PR #232合并后已陈旧，需刷新并重验。E-161修复已进入main，不等于PR #227已验收。

## E-162｜旧分支与旧文档缺少替代证明/隔离生命周期，可能被误当作当前事实（2026-12-28）

- **主指纹**：stale_branch_or_document_used_as_current；关联：stale_status_doc、stale_evidence_sha_mismatch。
- **现象**：main推进后，旧PR分支、旧PROGRESS/指纹快照和旧PR测试仍可读取；如果只看旧分支或文档中的“当前/最新”字样，会错误判断功能缺失、重复开发或引用过期HEAD。
- **本轮直接证据**：PR #227/#235/#236/#237/#238已分别合并main `37b1e37e3ce923c9e43a1cdb21beef26f8497c3f`、`99167eb96140a00debf073be47c0bdcbddfbc9f0`、`9f62c9e13e50a8e88d9867a907d044610861acb8`、`f8db788e62c2ee847ca680554801911a5deb6408`、`9633386a98e8c5121b78603ca9156b46e121cd95`。main当前manifest为10条（#32/#226/#227/#229/#231/#232/#233/#234/#235/#237）；PR #239候选将PR #238合并分支加入第11条。仍有#24/#25/#29/#38/#39/#54/#57/#111/#145/#146含独有内容，不能批量删除。
- **根因**：缺少统一的文档权威索引；旧分支的内容替代关系、依赖和最后使用时间没有结构化登记；关闭PR/合并PR不自动处理分支；旧状态段落没有统一标注HISTORICAL_ONLY。
- **修复**：PR #235合入`DOCUMENT_AUTHORITY_AND_FRESHNESS_001`、`STALE_BRANCH_QUARANTINE_001`、文档权威索引、显式manifest allowlist、只读审计workflow和正反测试。workflow复用Freshness成功main-push/小时schedule运行后的workflow_run事件，不新增cron，权限仅contents/pull-requests/actions read；没有apply job、contents:write或ref变更路径。实际隔离/50天保留/期满删除仍需未来单独授权与审查。
- **触发链复核**：PR #235/#236/#237合并后的main-push Freshness分别触发只读审计Runs `52195145901`、`52195741780`、`52196473951` SUCCESS；PR #238合并后的main-push Freshness Run `52197150718`触发audit Run `52197195574` / Job `161410319675` SUCCESS，10条候选全部eligible。PR #239自身的Freshness PR事件Run `52197755689`成功后，workflow_run审计Run `52197797880` / Job `161412287454`也SUCCESS，检查main当前10条manifest候选全部`would_create_archive` / `eligible`，未修改任何ref。这证明PR事件与main-push两条自动触发路径均已真实执行。
- **正反回归**：覆盖完整替代、未迁移内容、PR依赖、受保护分支、SHA变化、主干非祖先、50天未满/已满、隔离后workflow使用、原分支重建、archive SHA变化、PR重新引用，以及只读workflow不含写权限/不修改ref。
- **状态**：PR #235/#236/#237/#238已分别合并main `99167eb96140a00debf073be47c0bdcbddfbc9f0`、`9f62c9e13e50a8e88d9867a907d044610861acb8`、`f8db788e62c2ee847ca680554801911a5deb6408`、`9633386a98e8c5121b78603ca9156b46e121cd95`。PR #239最终候选HEAD `37807d2f587944a26141ae99acf5183c0b15cae1`通过Freshness Run `52198299058`、全量642 tests / OK Run `52198299048`、fingerprint Run `52198299079`（55/55/73）。该PR事件触发audit Run `52198367777` / Job `161414153538` SUCCESS，10条main候选全部eligible。PR #239候选manifest增加PR #238分支为第11条，合并后由main-push审计。未实际隔离或删除任何分支。
- **调用入口**：AGENTS.md、本启动自检、ci/xiaoyi_full_mode_preflight.py、tests/test_branch_quarantine.py、tests/test_xiaoyi_full_mode_preflight.py、.github/workflows/branch-quarantine-retention.yml。

## E-163｜平台 schedule 投递断崖复发，单元未被叫醒；外部兜底触发器已授权建立（2026-12-28）

- **主指纹**：`scheduler_platform_delivery_loss`；关联：`receipt_semantics`、`stale_input_unlabeled`。
- **现象**：`xiaoyi-scheduled-run` 的 schedule 触发自 2026-12-26 起整仓断崖式丢失：12-25 全天 12 次 → 12-26 仅 2 次 → 12-27 仅 1 次（迟到 3h44m 补跑）→ 12-28 截至 10:00 零次（08:40 盘前、09:20 竞价、每小时 watchdog 全部错过）；`market-calendar-watch`（*/30）12-27 仅 4 次；`temporary-intraday-live-observation` 同日归零。全部 workflow active、无 queued/in_progress 积压。
- **直接证据**：反证为同 workflow 的 `workflow_dispatch` 正常——人工 dispatch watchdog（Run `52206138139`）3 分钟 SUCCESS，补跑 premarket+intraday，13 单元全部执行（8 success、5 partial 数据源覆盖终态）。回执 `data/logs/ci_watchdog_20261228_095956_306967_52206138139.json` 已中转 runtime-data。
- **根因**：GitHub Actions 平台 schedule 事件投递丢失（probable，无官方事件公告佐证）；watchdog 兜底 cron 与业务 cron 同走 schedule 通道，无法免疫整仓级投递丢失。E-24/E-54 已登记同一风险，本轮为全面复发。
- **本轮治理（用户已授权）**：
  1. 外部兜底触发器：经用户授权，在小艺Work侧建立交易时段定时任务，按 `20,50 8-15 * * 1-5`（Asia/Shanghai）调用 GitHub API `workflow_dispatch`（group=watchdog, mode=normal），兜底被丢弃的 schedule；token 存于受保护本地文件，不写入仓库/日志。
  2. U27 通知双重 opt-in：经用户授权，仓库 variables 已设置 `U27_NOTIFICATIONS_ENABLED=true`、`U27_NOTIFICATIONS_APPROVED=true`（此前 total_count=0）。仓库 secrets 仍为空（total_count=0），渠道凭证（PushPlus/SMTP/公众号）需由 Owner 在 GitHub 网页端 Secrets 界面添加，本条目未写入任何凭证值。
- **状态**：外部兜底定时任务已创建并手动验证 dispatch_http=204；vars 已写入并回读确认；secrets 仍待 Owner 配置。真实通知送达尚未验证（缺渠道凭证）。
- **防复发**：schedule 投递丢失须由独立于 GitHub schedule 通道的外部触发器兜底；外部触发器须 Owner 单独授权；U27 通知三重阻断须逐项核实（被叫醒、vars、secrets）。

## E-164｜U27 通知 vars 未传入单元运行步骤，enqueue 永远 disabled（2026-12-28）

- **主指纹**：`assertion_contract_mismatch`；关联：`schedule_entrypoint_drift`、`receipt_semantics`。
- **现象**：vars `U27_NOTIFICATIONS_ENABLED=true`、`U27_NOTIFICATIONS_APPROVED=true` 已设置，secrets 6 项已配置，dispatch intraday（Run `52212202760`）后 `U27_NOTIFICATION_RECEIPTS` processed=0，`notification_outbox_status=disabled`，outbox 无消息。
- **根因**：`scheduled-run.yml` 只在「处理U27通知outbox」worker 步骤传入了 U27 vars，未在「分组运行单元」步骤传入。U27 单元的 `enqueue_fresh_events(env=os.environ)` 在单元步骤读不到 vars，始终走 default-off，outbox 永远为空，worker 无消息可发。
- **修复**：在「分组运行单元」步骤 env 增加 `U27_NOTIFICATIONS_ENABLED`、`U27_NOTIFICATIONS_APPROVED`（来自 vars）。default-off 语义不变：vars 未开仍 disabled。
- **验证**：修复合并后重新 dispatch intraday，确认 outbox 产生并 worker 送达（或返回 not_configured/accepted）。

## E-165｜u22 归档对 int 计数字段 len() 崩溃，afterhours 补跑收盘归档 failed（2026-12-28）

- **主指纹**：`payload_count_field_type_mismatch`；关联：`assertion_contract_mismatch`、`receipt_semantics`。
- **现象**：12-28 15:50 afterhours 补跑 tick（Run `52251166042`）中 `u22_close_archive` failed，TypeError at `units/u22_close_archive.py analyze L48`，coverage 为空；15:20 同 tick 类型（Run `52246875259`）u22 success。
- **根因**：u23_daily_review（v2 复盘闭环，12-26/27 合入）在 publish payload 发布 `"confirmed": 16, "doubted": N`——**int 计数**（U19 确认只数）。u22 的 `n_obs = len(payload.get("observations") or ... or payload.get("confirmed") or ...)` 按 `or` 链取首个真值，confirmed=16 为真值 → `len(int)` TypeError。时序：15:20 tick 中 u22 先于 u23 运行（读到 12-25 旧输出，无该键）→ success；15:20 的 u23 首次发布 int confirmed → 15:50 tick 的 u22 读到新输出即崩溃。池字段白名单（`_PUBLIC_PAYLOAD_FIELDS`）只约束键名不约束类型，schema 无类型契约是深层原因。
- **修复**：u22 改为 `_counted_items()`：仅对 list/tuple/dict/str 且非空的字段计数，int 计数字段跳过（语义上"确认 N 只"不是条目列表，不该计入 other_items）；保留"首个非空序列字段"旧语义。u27 已用 `confirmed_by_u19` 读 int 语义、u26 有 `isinstance(box_items, list)` 防御，均不受影响。
- **验证**：+6 回归测试（int 字段不崩溃、列表字段照常计数、空值不炸）；本地全量 654 tests OK。
- **残留 Owner 决策项**：u23 payload 的 `confirmed/doubted` int 键与其他单元把该键当列表的约定冲突（u19 发布列表、u23 发布 int）。当前消费方均已安全，但建议后续统一 schema：要么 u23 改名 `confirmed_count`，要么池白名单引入类型标注。未擅动。
- **防复发**：池 payload 是无类型契约的开放通道，任何"对发布方字段 len()/迭代"的代码必须先做类型防御（isinstance 序列判断）；单元发布计数型字段时建议命名带 `_count` 后缀避免歧义。

## E-166｜平台 schedule 投递整仓归零再次复发；外部兜底触发器随实例重置静默丢失（2026-12-31）

- **主指纹**：`scheduler_platform_delivery_loss`；关联：`external_fallback_not_durable`（新增）、`receipt_semantics`。
- **现象**：2026-12-31（周四交易日）北京时间 08:07 起 `xiaoyi-scheduled-run` 的 schedule 事件整仓归零：08:40 premarket、09:20 auction、09:35/10:05/10:35 intraday、10:15 daily、10:25 prelayout、每小时 07/27/47 watchdog 全部未触发；`market-calendar-watch`（*/30）全天仅 00:47:53Z 迟到运行一次；同仓库当日 388 次运行全部为 pull_request/workflow_run 事件（workflow_dispatch 正常）。全部 workflow active、无 queued 积压。
- **直接证据**：event=schedule 最新一次为 2026-12-30T23:53:14Z（07:53 北京 watchdog）；当日 runtime-data 回执仅剩 `ci_watchdog_20261231_020759`（02:07 补跑 12-30 afterhours）与 `ci_watchdog_20261231_075328` 两条；人工 dispatch watchdog（Run `52889981136`，11:02）约 10 分钟 SUCCESS，`catchup_plan=["premarket","daily","prelayout","intraday"]`，20 个单元全部执行（15 success / 5 partial）。
- **关键缺口（本轮新增根因层）**：E-163（12-28）建立的外部兜底触发器只存在于当时小艺Work实例的会话环境中；实例/沙箱重置后兜底任务静默消失且无重部署入口，形成"兜底存在性"单点。12-31 断崖发生时兜底为空，08:40–11:02 三个业务触发点 + 7 个 watchdog 时点无人补跑，直至人工介入。
- **本轮治理（Owner 授权）**：
  1. 11:02 dispatch watchdog 补齐 premarket/daily/prelayout/intraday 四组并生成当日早报（`reports/morning_brief_2026-12-31.md`）。
  2. 11:06 普通事件推送（新增候选观察）PushPlus accepted（outbox `f884fb6b…`，api_code=200）。
  3. 早报通知窗口（08:30–08:55）已过，按 12-30 Owner 豁免先例走一次性补发 workflow `ops/u27-report-resend-20261231`（Run `52891770722` SUCCESS）：PushPlus api_code=200、`final_status=accepted`、receipt_id `124227e00f8b4506b730c559296960f1`，回执已持久化 main。
  4. 当日重建六个一次性外部兜底时点（11:36/13:06/13:36/14:06/14:37/15:12，Asia/Shanghai），dispatch group=watchdog；尾盘 close_watch（14:30–14:59）与盘后 closing（15:05–15:30）报告均落在各自窗口内。
  5. auction 组按设计出窗不补（09:20–09:40），当日集合竞价观察为唯一不可恢复项。
- **状态**：早报与盘中候选推送为 provider accepted（设备实收仍 UNKNOWN，需用户确认或设备回执）；尾盘/盘后自然或兜底运行回执待观察；GitHub schedule 通道恢复情况待观察。
- **防复发**：外部兜底触发器必须可持久重部署——① 仓库固化 runbook（`docs/ops/external-alarm-runbook.md`）：新实例按文档 5 分钟内重建兜底时点与凭证安全策略；② 每交易日 08:35 前产生"兜底存在性自检"信号（缺失即向用户告警），不再依赖单一实例存活；③ 兜底 dispatch 前先查 in_progress/queued 避免与并发组排队冲突。

## E-167｜coverage-drift只读审计测试固定白名单计数未随受控标量扩展更新（2026-12-31）

- **主指纹**：`stale_test_fixture_count`；关联：`coverage_whitelist_drift`。
- **现象**：PR #476 首轮精确HEAD U28 pre-layout unit-tests 在 coverage drift evidence audit behaviour tests 失败，3处断言仍期待 snapshot=136 / governance=137；实际新增6个受控字段后为142 / 143。
- **根因**：审计测试对受控白名单数量使用硬编码，白名单合法扩展后未同步更新。
- **修复**：将 `tests/test_coverage_drift_evidence_audit.py` 的精确数量期望更新为142 / 143；不改审计算法、不改生产覆盖语义。
- **验证边界**：等待PR #476新HEAD全量CI；通过仅说明测试夹具和受控字段接线一致，不代表板块资金联动已经恢复。


- **补充验证发现**：同一历史固定计数还存在于 `tests/test_coverage_drift_evidence_tier_contract.py`，已同步改为 snapshot=142 / governance=143；历史契约文档保留 2026-12-30 的 136/137 基线，并增加 2026-12-31 候选计数说明。


- **同一候选的后续行为断言修正**：将旧 `unavailable` 断言细化为 `daily_amount_unknown`，与新状态区分一致；不是新的数据源故障，也不改变符号比较算法。

## E-168｜最新已完成交易日未出现时，缺少供应商发布时间依据仍被误判为 stale（2026-12-31）

- **主指纹**：`freshness_sla_assumed_without_provider_evidence`；关联：`stale_status_doc`、`assertion_contract_mismatch`。
- **现象**：U13按交易日历得出最新已完成交易日后，若供应商尚未返回该日记录，旧逻辑立即标记 `stale`；在收盘后供应商尚未发布、凌晨或节假日回看时，无法区分正常等待与真正过期。
- **根因**：把“交易日已完成”错误等同于“供应商已到达可验证的发布时间截止点”；现有日级来源没有经核验的发布SLA/端点级发布时间，不能据此直接判 stale。
- **修复**：新增 `awaiting_source_publication`。只有调用方提供已核验的供应商/交易日截止点（`<vendor>:<YYYY-MM-DD>` 或通用 `*:<YYYY-MM-DD>`），且当前上海时间严格晚于该截止点（等于截止点仍等待），才标记 `stale`；无截止点保持UNKNOWN。同步更新 freshness coverage 计数、U13质量契约和正反回归测试。
- **CI修复过程**：首次精确HEAD CI发现旧测试仍无条件期待 `stale`，并把无记录期待为 `missing`；按新契约更新夹具：无截止点为 `awaiting_source_publication`，明确截止点过后才为 `stale`。最终HEAD `190069abc5c8f684889d2040f628e4c906efc333` 的 Run `52857194881` / Job `163629364400` 全量 **2855 tests / OK**；Freshness Run `52857194798` SUCCESS；fingerprint Run `52857196692` SUCCESS。
- **边界**：这是代码/契约/CI验证，不是供应商实时发布SLA验证，也不是生产自然运行；未触发网络探测、生产写入或调度。没有核实的发布时间不得臆造。

## E-169｜供应商切换时跨源继承首次观察时间污染PIT证据（2026-12-31）

- **主指纹**：`provider_identity_provenance_mismatch`；关联：`pit_temporal_boundary_error`、`provider_switch_semantics`。
- **现象**：U13按股票与交易日保留 `first_observed_at`，但旧键未包含供应商。某轮由新浪采集、下一轮切换东财（或反向）时，新供应商记录可能继承旧供应商的首次观察时间，令 `source_available_at` 的真实观察上界被错误提前。
- **根因**：首次观察时间属于具体供应商数据的观察血缘；`(symbol, data_date)` 不足以唯一标识观察来源。
- **修复**：按 `(symbol, vendor, data_date)` 隔离首次观察时间；只在同一供应商刷新时继承，切换供应商时从本次真实采集建立新首次观察时间。保持同源重复刷新行为不变。
- **附带边界修正**：E-168 的供应商发布截止点必须被严格越过才判 stale；恰好等于截止时刻仍为 `awaiting_source_publication`。
- **回归测试**：`tests/test_u13_fund_fact_quality.py::U13IntegrationTests.test_provider_switch_does_not_inherit_other_vendors_first_observation`、`test_same_vendor_refresh_preserves_first_observation`、`FreshnessWindowTests.test_exact_verified_deadline_is_still_pending_until_it_has_passed`。
- **精确HEAD验证**：PR #476 HEAD `1e3956d08406c7a46d923881de129ddbea1e574d`；Run `52858729402` / Job `163634510202` **2858 tests / OK**；Freshness Run `52858729437` SUCCESS；fingerprint Run `52858729431` SUCCESS。
- **边界**：这是代码/契约/CI验证，不是供应商实际发布时间或生产PIT验收；没有触发在线探测、生产写入或调度。

## E-171｜U14同日抽样日期已验证但缺少观察年龄，watchdog复用过期market_all快照（2026-12-31）

- **主指纹**：`stale_input_unlabeled`；关联：`runtime_readiness_mismatch`。
- **自然运行证据**：Run `52913202931` 是GitHub自然`schedule`事件（phase=afternoon，catch-up=intraday），但未刷新U14；其前序U14回执Run `52889981136` 从10:56:12 +08开始，`market_all.source_timestamp=missing`、`date_basis=cross_source_sampled`、`date_verification_status=verified`。日期验证只证明抽样属于当日，不能证明快照仍然新鲜。
- **补充运行证据**：Run `52917001288` 与 `52920875953` 均为`workflow_dispatch`，不是自然schedule；两次仍复用同一10:56 U14回执、未产出U14。它们只作为复现观察，不计入自然调度存活。
- **根因**：`ci/run_group.py::_market_feed_observation_complete` 对`cross_source_sampled`只检查同日验证，没有独立检查观察年龄，导致超过75分钟的旧快照仍被判为可复用。
- **修复**：日期有效性与观察新鲜度分开验收；`source_timestamp`必须可解析、非未来且小于现有`WATCHDOG_INTRADAY_THROTTLE_MIN=75`分钟；`cross_source_sampled`优先使用显式`market_all.collected_at`，缺失时以组`started_at`作为保守采集时间下界；缺失/非法/未来/达到75分钟均fail-closed并触发U14刷新。不得把采集时间伪装成source_timestamp。
- **回归测试**：`tests/test_watchdog_group_receipts.py::test_cross_source_sampled_same_day_receipt_expires_after_refresh_window`、`test_cross_source_sampled_receipt_is_reusable_inside_refresh_window`、`test_cross_source_sampled_uses_explicit_collection_time_and_fails_closed_without_time`、`test_market_feed_receipt_rejects_malformed_and_future_source_time`、`test_stale_or_failed_market_receipt_triggers_u14_refresh`。
- **验证边界**：旧候选HEAD `3a35c217f44fd4480b1ea73fb3220d07be34b6aa` 的历史CI通过2879 tests；清洁主线候选需在当前HEAD重新验证。该修复不证明新U14 provider请求成功、source_timestamp完整或指数基准K线完整；不改生产Cron、Secret、Runner、通知、provider、评分或交易逻辑。


## E-170｜U27 target_day存在于原始组摘要但被安全runtime-data回执白名单丢弃（2026-12-31）

- **主指纹**：`runtime_state_persistence_gap`；关联：`receipt_semantics`、`runtime_readiness_mismatch`。
- **自然运行证据**：GitHub自然schedule Run `52865694560`（2026-12-31 07:53 +08，checkout `3363e9a9f960e7b4e1515f4ba6511931031b2bd9`）执行watchdog catchup；U27产出 `reports/closing_brief_2026-12-30.md`、coverage.day=`2026-12-30`。但runtime-data组回执 `data/logs/ci_watchdog_20261231_075328_178415_52865694560.json` 不含 `target_day`。
- **根因**：`ci/run_group.py`原始组摘要已包含`target_day`，但`ci/snapshot.py::_sanitize_ci_receipt`安全白名单未保留，导致净化后持久化证据丢失目标日参数血缘。
- **边界**：报告文件名和U27 coverage.day只能证明消费者输出日期，不能代替组回执直接证明调度参数；不得从文件名反推并声称target_day已持久化。
- **修复**：新增严格`_safe_ci_date`，仅接受规范`YYYY-MM-DD`；安全组回执保留`target_day`，非法/缺失为null。新增stage回读测试和启动preflight规则标记。
- **验证**：旧PR #476的历史候选曾通过2882 tests，但基于旧main，不能作为当前主线验收。清洁main候选必须以本PR最终精确HEAD重新跑U28/Core、preflight、freshness和fingerprint CI。
- **生产待验证**：下一次自然watchdog runtime-data回执必须直接出现合法`target_day`，并与U27 coverage.day、报告文件名和outbox日期一致；设备实收仍独立验收。


## E-172｜盘后watchdog把迟到auction自然schedule误判为afterhours新鲜活性（2026-12-31）

- **主指纹**：`schedule_entrypoint_drift`；关联：`scheduler_platform_delivery_loss`、`runtime_readiness_mismatch`。
- **现场证据**：自然schedule Run `52927349330`于15:57 +08到达，Cron=`20 1 * * 1-5`、runtime group=auction；16:05 Guard Run `52928398458`仍返回`skip_fresh`。盘后15:05–16:10需要的是afterhours/watchdog组，不能把迟到auction当作目标槽位活性。
- **根因**：旧守卫只按event=schedule和最近时间判断新鲜度，没有按run-name中的Cron映射到`SCHEDULE_MAP`并匹配当前目标业务组。
- **修复**：run-name输出Cron或manual group；盘后守卫仅接受afterhours/watchdog自然Cron；workflow_dispatch走独立30分钟watchdog冷却；扩展活动状态集合并对未知状态/时间fail-closed。
- **边界**：保留main已有GET HTTP 200、dispatch HTTP 204和schema校验；不改生产Cron表达式/Secret/Runner/通知/交易/runtime-data，不主动dispatch。
- **验证**：等待清洁main候选最终精确HEAD CI；代码通过不代表GitHub API display_title已在自然run中按预期呈现。
- **生产待验证**：下一次自然afterhours/watchdog回读event、display_title Cron、映射组别、业务组终态回执；业务成功、provider accepted、设备实收分层验收。


## E-173｜U27新闻去重键丢弃URL query，误合并同路径不同文章（2026-12-31）

- **主指纹**：`duplicate_execution`；关联：`coverage_scope_mismatch`。
- **发现证据**：PR #499精确候选HEAD `95a867ecdae089340e1ddfdda1a1e1d6df2f4aec` 的U27通知安全CI Run `52949962888`，测试`test_news_dedupe_preserves_distinct_query_article_ids`失败：同一host/path下`?id=1`与`?id=2`被压成一条，实际结果1而预期2。
- **根因**：`units/u27_display.py::_news_dedupe_key`只保留host/path，完全丢弃query参数；部分资讯源用query中的文章ID区分同路径内容。
- **修复**：去重键保留排序后的query键值对，fragment不参与身份；显式端口纳入host身份。同一ID在query顺序/fragment变化时仍去重，不同ID保持独立。
- **回归**：`tests/test_u27_stale_source_separation.py::U27RenderValueGuardTests.test_news_dedupe_preserves_distinct_query_article_ids`。
- **边界**：仅修复U27展示层新闻身份去重，不改U15/U16上游采集或内容，不改通知、调度、交易或runtime-data。
- **验证**：修复已写入PR #499新HEAD，等待全量CI重新运行；先前失败CI不计作通过。


## E-174｜U14跨源OHLC比较器把零样本空集误报为match（2026-12-31）

- **主指纹**：`assertion_contract_mismatch`；关联：`unknown_value_coercion`。
- **发现**：旧离线比较器在`left_rows=[]`、`right_rows=[]`时因日期差异/未知字段/mismatch均为空而返回`match`，但实际`compared_field_count=0`，没有任何字段被比较。
- **根因**：把空集上的“无不一致”错误解释成“已验证一致”，遗漏了实际比较样本数门槛。
- **修复**：`compare_index_kline_ohlc`仅当至少比较一个共同日期OHLC字段、无差异且无缺失时才返回match；零比较数、缺失日期/字段返回incomplete。
- **回归**：`tests/test_index_kline_normalize.py::IndexKlineNormalizerTests.test_cross_source_ohlc_empty_inputs_are_incomplete_not_match`。
- **安全边界**：仅离线纯函数与测试；不执行Sina/Tencent在线探针，不写生产facts/runtime-data，不接入U14生产collector。供应商许可仍NOT_VERIFIED。
- **验证**：旧PR #485历史CI基于旧main，不作为当前主线验收；清洁主线候选需精确HEAD重新跑CI。


## E-175｜U14历史回补的prior observation可能被错误提升为system-collected PIT证据（2026-12-31）

- **主指纹**：`pit_temporal_boundary_error`；关联：`runtime_readiness_mismatch`。
- **发现**：离线`attach_index_observation_metadata`原先只按data_date读取prior first_observed_at/collected_at，不检查prior的knowledge_mode与pit_eligible；若prior来自`public_history_reconstruction`，当前调用使用默认`system_collected_by_asof`，会沿用历史回补时间并把输出标为`pit_eligible=true`。
- **根因**：首次观察时间复用未限定知识模式，造成历史重建证据跨模式污染。
- **修复**：prior仅在`knowledge_mode`与当前模式一致且`pit_eligible`符合该模式时复用；历史回补或缺失模式的prior不进入系统采集PIT链。新增`test_historical_prior_observation_cannot_be_promoted_to_pit`。
- **边界**：仅离线纯函数与测试，不写生产facts/runtime-data、不接入U14生产collector；历史重建仍PIT=false，真实provider publish timestamp仍缺失。
- **验证**：清洁主线候选最终精确HEAD CI待完成；旧PR #485历史测试不作为当前HEAD证据。


## E-176｜schedule-loss-guard直接执行时无法导入ci.schedule_registry（2026-12-31）

- **主指纹**：`missing_import_or_fixture`；关联：`workflow_path_filter_mismatch`。
- **现场证据**：PR #499合并后push触发schedule-loss-guard Run `52950365276` / Job `163938252309`；checkout main SHA `192d66d9dfb6fc939749e083a816401b716845de`；step `python3 ci/schedule_guard.py`在守卫逻辑执行前报`ModuleNotFoundError: No module named 'ci'`。未执行GitHub API检查或dispatch。
- **根因**：workflow把`ci/schedule_guard.py`作为直接脚本运行，Python的`sys.path[0]`为`ci/`；新代码只用包导入`from ci.schedule_registry`，在该入口下找不到顶层包。
- **修复**：优先包导入；仅当缺失模块确为`ci`时回退到同目录`schedule_registry`，其他导入错误继续抛出。新增隔离子进程测试模拟workflow直接脚本导入。
- **安全边界**：不改workflow命令、Cron、Secret、Runner或API权限；失败Run没有发出dispatch。
- **验证**：PR #505最终HEAD `b987ec7d25ec7ed79cc770571b6c7fd75e041728` U28/U27各2964 tests / OK，fingerprint 6 tests / OK，freshness pass。合并后push Run `52953174629` / Job `163947566987` SUCCESS，且PR #507合并后push Run `52954034030` / Job `163950400075`再次SUCCESS；均返回`GUARD_RESULT=skip_outside_hours`，证明直接入口启动正常。两次都在窗口外早退，窗口内API/Cron分支仍待自然运行验收；PR #508进一步加入实际`python3 ci/schedule_guard.py`子进程测试，U28 2972 tests / OK，合并后push Run `52956375832` / Job `163958286353`再次SUCCESS并返回`skip_outside_hours`。


## E-177｜U30板块事件把非连续交易日差值误标为日涨幅加速度（2026-12-31）

- **主指纹**：`assertion_contract_mismatch`；关联：`runtime_readiness_mismatch`。
- **发现**：旧`build_board_event_timeline`只按最近两条观察计算涨跌幅差值，没有核对交易日间隔；同时允许degraded/unknown质量快照参与计算，并把两条观察但涨跌幅缺失误报为`observed_single_snapshot`。
- **修复**：仅接纳`quality_status=ok`；复用`core.calendar.is_trading_day`验证两端交易日和闭区间交易日数量；恰为2才标记加速/减速/不变；非连续、日历未知、休市日、指标缺失分别给出独立状态。
- **回归**：`tests/test_u30_cross_board.py`覆盖质量过滤、连续/非连续交易日、日历UNKNOWN、休市日和缺失涨跌幅。
- **边界**：仅U30研究原型，不注册、不调度、不改变上游单元，不代表生产运行或U13/U14事实恢复。
- **验证**：PR #510最终HEAD `3af633bec66b7b83f3628ef2edabbad56be6d8c7`，U28/Core各2971 tests / OK，fingerprint 6 tests / OK，manifest 29/0/2；merge `02d292d9f8db1c5e9fdc5fe7fb61cc2e9412dbfb`。旧PR #483含报告/outbox运行产物且落后主线，不整支合并。


## E-178 — U31 fact-lineage scope assertion stale
- 现象：fact-lineage范围措辞从“不可变事实快照”修正为“已存储事实快照内容哈希核对”并增加 `storage_immutability_state=not_verified` 后，精确HEAD `fd673934...` 的Core/U27/U28全仓测试均因同一个文档契约断言失败。
- 失败测试：`tests/test_u31_unified_contract_docs.py::test_source_independence_strings_are_not_promoted_to_authenticated_lineage`，仍硬编码旧字符串“本地不可变事实快照内容一致”。
- 根因：测试断言绑定过时文案，没有校验新的语义范围字段；不是fact-lineage运行逻辑失败，也不是生产数据失败。
- 修复：更新断言为新措辞，并校验 `verification_scope`、`storage_immutability_state` 和“存储层不可变性未验证”；矩阵聚合层同步增加范围断言。
- 防复发：合同测试优先断言状态字段和边界语义，不只依赖易变文案；改动术语时同步更新文档契约测试。
- 验证：修复后的精确HEAD `8f4fce48...` Core/U27/U28/Freshness四条工作流全部SUCCESS；Core/U28各3236 tests / OK；manifest 29/0/2。旧HEAD失败仅为测试契约不一致。


## E-179 — 规则/错误档案调用入口闭环遗漏
- 现象：在新增E-178并登记U31_FACT_LINEAGE_SCOPE_001后，精确HEAD `2bb212b3...` 的U28 preflight和error-fingerprint-map CI失败。
- 根因：只更新了ERRORS.md与AGENTS.md，未同步error-fingerprint-map的errors_blob_sha/entries/inventory，也未将新规则ID接入startup selfcheck和preflight REQUIRED_MARKERS，违反仓库既有四向规则标记闭环。
- 修复：将E-178纳入E-ID清单；新增E-179；同步更新fingerprint map的blob SHA、条目和inventory；将U31_FACT_LINEAGE_SCOPE_001加入startup selfcheck与preflight markers。
- 防复发：新增E-ID必须同提交更新fingerprint map；新增规则ID必须同时进入AGENTS、自检入口和preflight marker表；最终以精确HEAD CI验证。
- 验证：精确HEAD `abd04a5b...` 的Error fingerprint map、U28 preflight、Core/U27/U28/Freshness五条工作流全部SUCCESS；Core/U28各3237 tests / OK，manifest 29/0/2。旧HEAD `2bb212b3...` 的失败仅为治理登记/调用入口未同步，不涉及业务数据或生产运行。


## E-180｜U13/U19板块资金接口仍走push2标准路径，触发provider_transport（2027-01-02）

- **主指纹**：`provider_route_mismatch`；关联：`external_source_unclassified`。
- **现场证据**：runtime-data的U19回执 `u19_double_check-20261231172005-7bb609`（workflow Run `52938031925`）中 `sector_flow_failure_category=provider_transport`，`sector_flow_failure_code` 指向 `https://push2.eastmoney.com/api/qt/clist/get`；同一交易日U13 afterhours回执 `u13_fund_flow-20261231231507-fcca3e`（workflow Run `52988526245`）中 `sector_fetch_status=board_list_failed`、`sector_snapshot_failure_category=provider_transport`、`sector_industry_lookup_failed_this_run=2`。
- **根因**：`core/sector_fund_flow.py` 的push2 `clist/get` 与 `stock/get` 使用标准 `/api/qt/...` 路径。公开路由审计记录同主机标准路由502、`/webguest` 路由可用；这是端点路径级差异，不能据此推断IP封禁或限流。U13/U19这些调用已通过 `fetch_json -> core.httputil.fetch -> _throttle` 复用统一节流，板块快照重试有上限。
- **修复**：PR #588已合并，main commit `4fc3345db58dd4182125f3bbb8bfe1fe2bd7aeba`。push2 `clist/get` 和 `stock/get` 切换到 `/webguest/api/qt/...`；push2his `fflow/daykline/get` 保持标准路径，不把 `/webguest` 错套到无该路由的主机。
- **回归**：`tests.test_sector_fund_flow.EastmoneySectorFundFlowTests.test_sector_snapshot_uses_push2_webguest_route`、`test_stock_industry_lookup_uses_push2_webguest_route`，并断言push2his日级资金历史仍使用标准路径。
- **验证**：PR #588精确HEAD `a4f443bf3e3a54f5cd872f42d0a2c92203a42787` 的U28 full-mode Run `53258600285` SUCCESS，`3377 tests / OK`；manifest `29 units / 0 errors / 2 warnings`；freshness Run `53258600191` SUCCESS。
- **未验证边界**：CI只验证URL构造和mock行为；外部公开路由实测来自2026-09，当前GitHub Runner对新路径的实时可达性仍未核验。新增手动workflow `.github/workflows/u13-u19-webguest-route-probe.yml` 只在用户勾选确认后执行两次只读请求，不写runtime-data；本轮未dispatch，生产自然回执尚未证明恢复。
- **防复发**：把 `provider_route_mismatch` 与限流/超时分开分类；每个供应商主机/路由族独立核验，不把push2的 `/webguest` 规则机械套到push2his、push2delay等主机。
