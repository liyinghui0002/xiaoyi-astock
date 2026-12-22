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
| E-27 | U01/U02/U03/U04/U06/U07内部已有个股watch箱，但未发布到共享池；U09只读recommend/candidate，早期观察样本无法进入Candidate-T研究 | 各策略publish契约遗漏watch字段，非评分或行情问题 | 六个单元追加精简watch公开字段；U09补读watch，保持既有recommend/candidate归属优先；watch仅研究入口，不升级为交易信号 |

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
| E-22/E-23 | 盘中双环境复现，已修复并本地验证（前后对照见 docs/self_learning/2026-12-22-fix-schedule-intraday-marketfeed.md） | ✅ 已修复 |
| E-24 | watchdog 已落地；待后续交易日验证 GitHub schedule 是否恢复注册（首个验证点：修复推送后的下一个计划 cron 时点） | 🟡 观察中 |
| E-26 | 2026-12-22 已修复（snapshot.py sys.path + 本地直接运行冒烟）；随后 main HEAD 运行 50955919479 / Job 157306492473 的 snapshot save 成功中转102个文件（5.4MB）至 runtime-data@5f9ff087，artifact上传成功 | ✅ 已修复并经Runner验证闭环 |
| E-25 | 同左 | ✅ 已治理（2026-12-22）：两个泄漏测试文件已从 main 移除（属未合并分支工作，待其随模块一起回归）；main unittest 恢复全绿（新增 tests/test_trade_calendar.py 6 项通过） |

（注：E-19/E-20/E-21 由并行分支 gpt/unit-runtime-health-fix-20261222 登记，尚未合入 main；编号已避开）


### E-27 修复边界（2026-12-22，隔离分支）

- 该问题是共享池输出契约的功能缺口，不是单元运行崩溃；不修改 core/pool.py、core/unit.py、registry、调度器或单元锁。
- watch字段为可选增量。旧输出没有watch时，U09继续按原recommend/candidate路径工作；某个来源缺失不影响其他来源。
- U09仍先按原顺序收集recommend/candidate，再补入watch-only股票；watch不覆盖已存在的recommend/candidate来源归属。
- 原market_all过滤、分钟行情观察、评分公式、阈值均不变；未达到原有行情条件的观察样本不会因此变成T候选或推荐。
- 测试须单独验证watch-only、原推荐优先、异常watch条目忽略；生产Runner与真实盘中验证另行记录。


**E-27 Runner验证补记（2026-12-22）**：首次Runner run `50961619141` 中，事实追踪4项通过，Candidate-T新增测试2项通过、1项因测试断言误用空候选回执字段名失败（测试期望 `candidates_in`，U09原有空输入分支实际字段为 `candidates`）。未改动U09空输入行为，只修正测试断言。后续PR检查 run `50961711313` / job `157325470283`：事实追踪4/4、Candidate-T入口3/3均通过。后续Runner run `50961827938` / job `157325860415`：七个触及单元 `compileall` 成功，事实追踪4/4、Candidate-T入口3/3通过；导入冒烟检查加入下一轮Runner。


**E-27 最终专项验证补记**：Runner run `50961935108` / job `157326218498` 成功：U01/U02/U03/U04/U06/U07/U09 七个模块compileall通过、模块导入冒烟通过；事实追踪4/4与Candidate-T入口3/3通过。验证范围是语法/导入/隔离单测，不等同于真实市场数据下的CLI单元运行或盘中生产验收。


### E-27 运行级验证扩展（2026-12-22）

新增 `tests/test_candidate_t_runtime.py`：通过仓库真实CLI入口 `cli.main(["run","u09_candidate_t","--test"])`，在临时目录内创建测试事实与U04共享池watch输出，执行U09完整UnitBase生命周期；仅将 `_intraday` 网络边界替换为固定测试回包。断言覆盖事实消费引用、Candidate-T候选输出、测试库/测试池写入、生产库/生产池未创建及selfcheck。该测试验证CLI与运行基座集成，不代表外部行情API或真实盘中生产链路。


**E-27 CLI运行级验证结果（2026-12-22）**：Runner run `50962371372` / job `157327673492` Success。U09经真实CLI入口 `run u09_candidate_t --test` 完整执行；事实追踪4/4、watch入口3/3、CLI运行级1/1通过。验证包含market_all事实消费引用、watch样本进入candidate、测试库/测试池落盘、生产库/生产池未创建、发布成功及selfcheck通过。分钟行情函数使用固定回包，未验证外部API和真实盘中模式。


### E-27 六个策略单元运行级验证扩展（2026-12-22，Runner通过）

- 新增U01/U02/U03/U04/U06/U07完整CLI测试：U01/U02使用测试板块事实与替身板块成员，U03/U04/U07使用固定K线回包，U06仅使用测试行情事实。
- 所有用例经真实CLI入口执行 run <unit_id> --test，在临时目录内隔离测试库与测试共享池；断言watch样本进入公开输出，生产库/生产池不创建。
- 测试不调用真实行情接口，不代表真实盘中验收；Runner结果待补记。


**六策略首轮测试夹具修正记录**：Runner `50963089429` 的事实追踪4/4、U09 watch输入3/3、U09 CLI运行1/1均通过；六策略新测试中U01/U02/U06通过，U03/U04/U07因合成样本未进入watch分箱而断言失败。根因是合成样本未落入watch区间，不是单元运行崩溃。调节合成K线形态与行情字段后，六策略测试在Runner `50963146055` 通过。最终测试未覆盖或修改任何分箱阈值，使用各单元原有评分路径。最终代码与文档同步后的Runner `50963226839` / job `157330498819` Success；compileall、模块导入、事实追踪、U09 watch输入、U09 CLI运行及六策略CLI运行测试全部通过。六策略测试覆盖U01/U02/U03/U04/U06/U07逐个完整CLI test运行、watch样本发布、测试库/测试池存在且生产库/生产池未创建。


### E-27 U09多来源兼容补测（2026-12-22，Runner通过）

- 新增两个U09 watch输入测试：同一股票被多个watch来源重复发布时保留先读取来源归属；某个订阅单元没有共享池输出时，其他可用来源仍能进入研究箱。
- Runner `50963385245` / job `157331040036` Success；新增重复来源归属与缺失来源不阻断两项测试通过。仅扩展测试，不修改U09来源优先级、去重逻辑、评分公式或阈值。


### E-27 腾讯分时真实接口只读探针（Runner通过，存在数据限制）

- 为U09实际使用的 `core.sources.tencent_minute()` 增加独立只读探针 `ci/probe_tencent_minute.py` 与独立工作流 `.github/workflows/tencent-minute-probe.yml`。
- 探针只请求单只公开行情，不创建状态库、不写共享池、不调用U09、不触发交易；输出仅含代码、前后tick时间、tick数量、昨收字段存在性和末笔价格有效性。
- 独立工作流不作为六策略单元测试的依赖，探针失败不得阻断其他测试或单元。Runner `50963557499` / job `157331631485` Success：返回121条tick（09:30至11:30），末笔价格有效；响应未提供prev_close，且无可核验交易日期。只证明接口可访问/可解析，不证明数据实时性或盘中生产链路。


### E-28 独立只读探针脚本直接执行时无法导入core（2026-12-22，已修复并Runner复验）

- 现象：腾讯分时探针Runner `50963507104` 在运行脚本时出现 `ModuleNotFoundError: No module named 'core'`，请求尚未发出。
- 根因：脚本位于 `ci/`，直接执行时Python将脚本目录置于 `sys.path[0]`，仓库根目录未自动加入导入路径；与E-26的snapshot.py直接执行问题同类。
- 修复：在探针脚本顶部按E-26既有方案计算仓库ROOT并插入sys.path，再导入core.sources；不改sources.py、U09或数据源接口。
- 验证：修复后Runner `50963557499` / job `157331631485` Success，实际请求成功，返回121条tick，首末时间09:30/11:30，末笔价格有效。响应未提供prev_close，且该接口结果未携带可核验交易日期，因此只证明接口可达与解析成功，不证明时间新鲜度。


### E-29 U05运行测试误判既有publish字段（2026-12-22，已关闭）

- **现象**：U05完整CLI运行后，新增测试读取共享池 `payload.watch` 时触发KeyError。
- **定位**：回读 `units/u05_ecosystem.py`，确认U05内部 `boxes.watch` 用于单元自身状态/事件；对外publish契约是 `market_stage`、`emotion_phase`、`breadth`、`top_boards`、`fact_ref`，并不承诺公开 `watch` 字段。
- **根因**：测试把内部boxes结构误当作共享池publish结构，测试断言与现有契约不一致；不是U05运行崩溃，也不是业务代码缺陷。
- **处理**：只修正 `tests/test_ecosystem_runtime.py`，改为核验既有publish字段与合成事实计数；未改U05业务逻辑、评分或输出契约。
- **证据**：首次Runner `50964760768` compile/import及事实追踪4项、Candidate-T 5项、U09 CLI 1项、六策略CLI 1项均通过；仅U05测试断言失败。修正提交 `d4f465f5bc37fda21e8f61e6902f7c036c6f72d6`，后续Runner复验待补。


**E-29复验结果（2026-12-22）**：修正后Runner `50964842016` / job `157335835809` Success；日志回读确认U05 CLI运行测试通过，原有事实追踪、Candidate-T、六策略测试也全部通过。E-29为测试断言问题，已修正并验证关闭；U05业务代码未修改。


### E-30 U11运行测试错误假设嵌套回执字段（2026-12-22，已关闭）

- **现象**：U11完整CLI运行Runner `50965198761` 在最后一条 `receipt.result.coverage` 断言失败。
- **定位**：日志确认U11已成功运行并发布；测试此前已通过顶层 `receipt.coverage` 检查板块总数、概念数与行业数。CLI回执不承诺再嵌套一个 `result.coverage` 对象。
- **根因**：新增测试添加了重复且不符合回执结构的断言；不是U11业务运行失败。
- **处理**：仅删除冗余断言，保留顶层coverage、事实消费、发布内容、selfcheck及测试/生产路径隔离断言；不改U11业务代码、评分、阈值或回执契约。
- **证据**：首轮Runner编译/导入成功，事实追踪4项、Candidate-T输入5项、U09 CLI、六策略CLI、U05 CLI、U10 CLI均通过；U11用例仅因该末尾断言失败。修正提交 `39297bf2af38051c4cb2fdf79f0bd5d1c8335d70`，待复验。


**E-30复验结果（2026-12-22）**：修正提交 `39297bf2af38051c4cb2fdf79f0bd5d1c8335d70` 对应Runner `50965252195` / job `157337206314` Success；compileall、导入和完整测试步骤均Success。E-30属于测试侧多余断言，已修正并通过Runner复验；U11业务代码未修改。



### E-31 U14隔离运行测试误用事实引用键名（2026-12-22，已关闭）

- **现象**：U14完整CLI运行首轮Runner `50966033325` / job `157339761628` 在验证共享池facts引用键时失败。
- **定位**：回读 `units/u14_market_feed.py` 的既有publish结构，事实引用键为 `market_all`、`indexes`、`industry`、`concept`；其中底层事实kind仍分别是 `boards_industry`、`boards_concept`。
- **根因**：新增测试把共享池publish字典键名误当成facts目录kind，测试断言与现有契约不一致；U14已完成采集、去重、facts写入与publish。
- **处理**：只将测试断言改为匹配既有publish键名，保留对底层 `boards_industry` / `boards_concept` facts存在性的单独检查；不改U14业务代码、来源、分页、去重、fallback或质量判断。
- **证据**：首轮compile/import及既有测试均通过；失败仅发生在U14测试最后的publish键名断言。修正提交 `13454653d8856347f40aede4d9ef796f138bb2b1`，契约测试Runner 50970182078 / job 157353394725 Success，PLANNED与UNITS键集合完全一致且每个类unit_id与键一致，E-41关闭。


**E-31复验结果（2026-12-22）**：修正提交 `13454653d8856347f40aede4d9ef796f138bb2b1` 对应Runner `50966123300` / job `157340063503` Success；日志回读确认U14完整CLI运行用例1/1通过。U14业务代码未修改，E-31为测试契约断言问题，已修正并关闭。



### E-32 U14真实采集Runner找不到新建脚本（2026-12-22，已关闭）

- **现象**：真实U14隔离采集Runner `50966320080` / job `157340720102` 在执行入口时提示 `ci/run_market_feed_live_test.py` 不存在，尚未运行U14或请求行情接口。
- **定位**：回读Git提交与分支文件：脚本创建提交 `378aad2e9137b96bf6330c108f0542067347e925` 存在，但未进入当前建设分支历史；工作流提交 `3dd45a072f81a9e35b34ed1e21c21c60ac45c5f4` 已进入分支并触发，因此Runner checkout中只有工作流没有脚本。不是Python导入问题，也不是行情接口失败。
- **根因**：脚本文件提交与工作流提交发生分支历史未衔接，造成工作流引用的入口文件在其checkout版本中缺失。
- **处理**：重新将同一脚本显式创建到建设分支，提交 `bdd6a05449abe6d36db8e6f3361411997779d1aa`；随后通过分支ref回读确认文件存在且blob SHA一致。原脚本逻辑未改变，U14业务代码未改。
- **复验**：新提交触发的真实采集Runner待回查；本次失败未触碰生产数据库/共享池，也未发出行情请求。



### E-33 GitHub文件创建操作意外落到main（2026-12-22，文件内容已恢复）

- **现象**：创建U14真实采集脚本时，工具返回提交 `378aad2e9137b96bf6330c108f0542067347e925`，后续回读发现该提交意外成为main分支提交，而非仅进入建设分支。
- **定位**：main HEAD一度指向该提交；main上的唯一新增文件为 `ci/run_market_feed_live_test.py`。建设分支另有独立的同内容脚本提交，且文件已在建设分支回读存在。
- **处理**：为恢复main原有文件树，删除main上误加的该脚本，恢复提交 `26a41a6d1b45c8ea5c481760a1c5588d821527fd`；随后分别回读确认main该路径404（不存在）、建设分支该文件存在且blob SHA为 `67accbe2e612c63412c440b2028c301d23b3a693`。
- **影响边界**：main文件内容已恢复，但main提交历史新增了“误加/删除”两条记录；没有重写main历史或强制推送。后续继续只在建设分支操作，任何创建后立即回读分支ref与文件路径，防止再次发生。
- **复验**：建设分支修复后的Runner `50966424830` / job `157341071453` Success；日志回读确认脚本执行完整，真实U14 CLI返回status=success、5582条市场快照、官方总数5582、gap=0、56页成功/0页失败、5个指数、49个行业板块、172个概念板块；测试库/测试池写入成功，生产库/生产池不存在。E-32因分支入口文件缺失已修复并验证关闭；本轮未改U14业务代码。


### E-34 U15合成测试对情绪均值档位预期错误（2026-12-22，已关闭）

- 现象：U15合成CLI测试在情绪档位断言失败，实际结果为“中性”，测试预期为“偏暖”。
- 定位：四个样本涨跌幅为 +0.8%、+1.4%、+1.1%、-0.2%，平均值为 +0.775%，低于U15既有 strong_up=1.0 阈值，因此正确输出应为“中性”。
- 根因：测试作者按个别指数涨幅推测总体情绪，未按实际算术平均值计算阈值。
- 处理：只修正测试预期为“中性”，不修改U15业务公式、阈值或分类逻辑。
- 证据：Runner 50966950308 / job 157342785190 与PR检查Runner 50966942970 / job 157342760870均在U15该断言失败；来源失败降级测试通过。修正提交 d0a03650edc110c32b96aada17f6f57b9d2c326a 后，Runner 50967054381 / job 157343123647 Success，U15合成CLI两项测试均通过，E-34关闭。

### E-35 U15真实数据Runner入口未加入仓库根路径（2026-12-22，已关闭）

- 现象：U15真实来源Runner 50966950409 / job 157342785280 执行时出现 ModuleNotFoundError: No module named 'cli'，尚未请求外部市场接口。
- 根因：脚本位于ci/，直接执行时Python搜索路径未包含仓库根目录；与E-26、E-28同类。
- 处理：在脚本导入CLI前计算仓库ROOT并插入sys.path，沿用历史已验证修复方式；不改U15或sources业务逻辑。
- 证据：修复提交 5543d62f1b77b1d6663a206a335020940eb8bac0 后，真实来源Runner 50967186720 / job 157343546759 Success，日志确认真实U15 CLI status=success、4个指数、测试池发布与生产路径隔离通过，E-35关闭。


### E-36 U16注册表规划ID与实际实现ID不一致（2026-12-22，已关闭）

- 现象：U16 CLI测试执行 run u16_warmup 时返回 not_implemented，而不是进入UnitBase。
- 定位：units/u16_prewarm.py 与 registry.UNITS 中实际 unit_id 为 u16_prewarm；registry.PLANNED 却使用 u16_warmup，导致CLI规划清单与实际注册键不一致。
- 根因：注册表的PLANNED键与类的unit_id不一致，U16代码虽然存在且被UNITS注册，但以规划表中的旧别名启动会被CLI判为未实现。
- 处理：将 registry.PLANNED 的键统一为 u16_prewarm；测试和真实数据Runner均改用实际注册ID。未修改U16业务逻辑、候选汇总、关键价位计算或公告拼接。
- 证据：Runner 50967265362 / job 157343801880 与PR检查Runner 50967271690、50967305699均复现 not_implemented；修复提交 registry ac71625fb3b0212c76aaad884b3f0496d3ce73ea、测试 4083722afbefbbfe2684f55603a77696bb7743f2、真实数据Runner脚本 e9dfa58590acca38ecd0f0ddbb46c88624137e1b；Runner 50967523548 / job 157344642616 完整测试通过，真实数据集成Runner 50967401214 / job 157344243049 Success，E-36关闭。


### E-37 U16测试错误假设raw箱写入计数（2026-12-22，已关闭）

- 现象：U16完整CLI运行已成功生成watch清单并发布，但测试在读取 receipt.written.raw 时KeyError。
- 定位：回读 core/store.py record_finding：首次发现时raw作为初始事件插入，但该函数的返回计数只统计随后目标箱的事件ID；raw初始化插入不是written.raw计数契约。watch箱计数为2，CLI运行状态与共享池输出正常。
- 根因：测试误把raw初始化事件数量当作UnitBase written计数承诺，属于测试断言过度假设，不是U16业务运行失败。
- 处理：删除written.raw断言，保留watch数量、事实消费、共享池发布、自检及测试/生产隔离断言；不改store或U16业务代码。
- 证据：Runner 50967437947 / job 157344361180 compile/import与既有单元测试均通过，U16两个测试中缺事实降级测试通过，完整运行测试仅该断言失败。修正提交 6e764b538117a9cc1c04e3d00ae1e4fd47ccb9ac；Runner 50967523548 / job 157344642616 Success，U16两项CLI测试均通过，E-37关闭。


### E-38 U18真实新浪快照源时间未落入事件证据（2026-12-22，已关闭）

- 现象：U18真实数据Runner 50968170550 / job 157346774291 中，新浪快照与腾讯分钟数据均成功、replay=false，但两条事件的source_timestamp记录为missing。
- 定位：回读core.sources.sina_quotes返回结构，实时快照提供source_timestamp以及date/time字段，不提供ticktime；U18原代码只读取cur.ticktime，导致源时间已到达却未写入事件证据。
- 根因：U18事件时间字段未兼容新浪快照的source_timestamp契约。不是来源不可达或行情数据缺失。
- 处理：source_timestamp优先读取cur.source_timestamp，其次ticktime，再回退date+time；测试增加对新浪source_timestamp持久化的断言。不改E-22涨幅换算、VWAP、异动阈值或业务结论。
- 证据：原真实Runner确认U14 market_all 5582行、U18两只股票quote_fail=0/minute_fail=0、phase=noon/replay=false；修复提交a5432eb48eda452692908e9efc06d629ad36fdc4、测试提交f9357faf2a0523d1e3441340f5aca87f68218b26后，合成CLI测试Runner 50968493508 / job 157347829674 Success；真实U18 Runner 50968488886 / job 157347814225 Success，事件source_timestamp已记录为2026-12-22 11:30:00，E-38关闭。


### E-39 U21午休/盘中回放把上午末段误判为尾盘（2026-12-22，已关闭）

- 现象：新增U21完整CLI测试时，noon阶段只有上午分钟tick，单元仍把最后8条上午数据算作“尾盘”，触发尾盘拉升/跳水分类。
- 定位：首轮Runner 50969077178 / job 157349748237中，完整尾盘样本测试通过；上午-only样本测试失败，尾盘拉升计数实际为1而预期0。
- 根因：U21原实现直接取ticks[-tail_vol_window:]，没有按14:30后的时间窗口过滤；121条上午tick也满足len(ticks)>=20，因此会把上午末段当成尾盘。
- 处理：先把源时间统一去冒号/日期前缀，再只保留time>=14:30的tick；只有尾盘窗口内tick数量达到tail_vol_window才计算尾盘涨跌和量能倍数；head改为尾盘窗口之前的数据。保留既有tail_up/tail_down阈值、tail_vol_window与模式分档，不改策略规则。
- 证据：修复提交9dae2c297c37ca74d26e63b2baa4593b9f1405df后，CLI Runner 50969190154 / job 157350113761 Success，两项测试通过；真实U21 Runner 50969314056 / job 157350525434 Success，noon/replay=true、minute_fail=0、两只股票均无尾盘tick、尾盘pattern全部为正常、published_signals为空。E-39关闭。


### E-40 U22测试误把私有归档证据当成共享池公开输出字段（2026-12-22，已关闭）

- 现象：U22归档测试首轮在读取shared_pool.outputs/u22_close_archive/latest.json的payload.outputs时KeyError。
- 定位：U22的真实契约是：私有归档明细（facts_index、上游outputs列表）保存在U22自身state事件的evidence_snapshot；共享池只发布kind/day/facts类别清单/units_published数量摘要，不发布私有归档明细。
- 根因：测试把UnitBase私有事件证据层与共享池公开摘要层混为一谈。
- 处理：测试和真实Runner改为从U22自身test SQLite读取evidence_snapshot验证私有归档，再单独验证共享池公开摘要；未修改U22业务代码或隐私边界。
- 证据：首轮Runner 50969424500 / job 157350897658 与复跑 50969455146 / job 157351002429均复现KeyError；修正提交8d4d27a77e177a26ecb41ae5325e136c74e9962a、Runner 50969527254 / job 157351250962 Success。真实归档Runner 50969527361 / job 157351251884 Success，facts三类、输出副本3份，test路径隔离通过。E-40关闭。


### E-41 registry.PLANNED多单元标识与UNITS实际unit_id不一致（2026-12-22，已关闭）

- 现象：U16启动时已暴露PLANNED与UNITS标识不一致；继续回读registry发现U15、U19、U20、U21、U22、U24、U26、U27也存在规划键与实现类unit_id不一致。
- 定位：UNITS按各实现类的unit_id注册；PLANNED仍保留部分旧命名（如u15_premarket、u19_review、u20_afternoon、u21_close、u22_archive、u24_weekly_eval、u26_self_learning、u27_notify），导致列表/规划标识和真实CLI入口不统一。
- 处理：PLANNED所有键统一为实现类unit_id；新增test_registry_contract.py，强制断言set(PLANNED)==set(UNITS)且每个类unit_id与键一致。U16历史E-36修复保留，不改任何单元业务逻辑。
- 证据：统一修复提交c510344712b83873884aa46161b1778078d573b1；契约测试提交8c24db5d2f259667f67af37d9588879004090f86；工作流提交3008930201bb93fcd151463a2d21db7dcd7f4266，等待Runner复验。


### E-42 U23历史夹具换行字符串转义错误（2026-12-22，已关闭）

- 现象：U23合成测试与真实集成Runner在导入阶段SyntaxError: unterminated string literal，尚未执行U23。
- 根因：生成events.jsonl历史记录时，Python字符串中的换行转义在文件写入过程被展开为源码物理换行，导致字符串字面量断裂。
- 处理：测试和Runner均将换行写为显式\\n转义；不改U23业务代码、历史读取规则或统计逻辑。
- 证据：Runner 50969977394 / job 157352726740、50970030291 / job 157352899489与真实集成Runner 50970072715 / job 157353035876均在脚本导入阶段复现。修正提交test 7a7c37903495c4be43d9e8fb458bfa21fcae9b78、runner aa947c1020b6b11e083d6434456628b084146860，测试Runner 50970182078 / job 157353394725 Success；U23真实集成Runner 50970187458 / job 157353416704 Success，历史写入/读取与日报聚合均通过，E-42关闭。


### E-43 U24周评收益基准未按推荐日期对齐（2026-12-22，已关闭）

- 现象：真实U24 Runner 50970519398 / job 157354496061显示推荐日期2026-12-22，但新浪K线最新交易日为2026-12-21；原单元仍输出浦发银行+0.96%、平安银行-2.49%作为“推荐后表现”。
- 定位：回读真实K线源：日线按日期升序返回，sh600000样本从2026-12-08到2026-12-21；原代码却用closes[horizon_days]作基准、closes[-1]作现价，实际跨越约数周且完全早于推荐日期。
- 根因：U24没有按pool历史data_date定位推荐日收盘，而是误把K线数组固定第N项当作推荐日前基准；对当天推荐无后续日线的情况仍生成虚假收益。
- 处理：按day升序排序，精确匹配pick_date，取推荐日收盘及其后第N个交易日收盘；推荐日缺失或后续交易日不足时只记raw pending，不进入watch和策略收益排名。新增当前日尚未成熟样本测试。保留horizon_days、样本数门槛和原有排名算法。
- 证据：原真实Runner确认K线升序、最后日2026-12-21；修复提交5dd27b610eb35f06bdf7e56d20338802899731a，测试提交8c97abe8f6d7fb0124b18a79fd96fa08292bb3cb，待Runner复验。


### E-44 U26案例学习未按推荐日期对齐且pending不重试（2026-12-22，已关闭）

- 现象：回读U26发现其用最近K线末端固定索引计算收益，不使用pick_date；且pending案例的key被加入done集合，后续K线到达也不会重新验证。
- 根因：案例库去重把“已处理过”与“验证已成熟”混为一谈；K线基准也未按推荐日期定位。
- 处理：按pick_date精确匹配推荐日，取后续N个交易日收盘；未成熟pending保留为可重试状态，后续日线到达后追加新版本，success/fail或成熟中性结果才终结；library_total按唯一key计算，cases.jsonl继续append-only私有保存。
- 证据：修复提交5e4aa8d36ca303f075ed8e7b8a9aa03cf11a14f4、c161299ddc4b7a94af6be339aec2e25a60ca4917；测试提交c01031ca617c64f364c063eb92af3c6629b1346b；真实Runner脚本d9cef346cf7779742568f6dfbc996622e7130563，合成CLI Runner 50971646016 / job 157358222810三项测试通过；真实K线Runner 50971608868 / job 157358104144 Success：浦发银行/平安银行均取得真实日线，最新日2026-12-21早于pick_date 2026-12-22，首次pending2，第二次pending_retry=2，仍不产生收益结论；私有cases.jsonl留在单元目录、公共池只发布摘要，生产路径未创建。E-44关闭。


### E-45 新建U08真实分钟测试工作流时漏传branch参数（2026-12-22，文件树已恢复）

- 现象：创建 `.github/workflows/u08-live-minute-test.yml` 时漏传目标branch参数，GitHub Contents API按默认分支main创建了文件。
- 根因：新增文件调用没有显式传入隔离分支；与本仓库“只在gpt/p0-fact-lineage-20261222建设”的安全要求冲突。
- 立即处理：回读main文件SHA后，仅删除误建文件；删除提交 `a23c5f79000ce970f3a368eacc74386d915e7a6a`。随后显式指定branch，在隔离分支重新创建；分支提交 `2a36464eb223feb5450021a05e183311e4a878ae`。
- 验证：main读取该路径返回NOT_FOUND，隔离分支读取成功；没有修改main业务代码、PR或合并状态。main提交历史保留新增/删除两条审计记录，文件树已恢复。
- 预防：今后所有GitHub create_file/update_file/delete_file写操作必须显式传入 `branch: gpt/p0-fact-lineage-20261222`；写后并行回读main与目标分支，确认目标仅存在于隔离分支。


### E-46 全公开单元真实行情Runner误判U08排除标记（2026-12-22，已关闭）

- 现象：首次all-market-live-test已实际运行26个公开单元，24 success、2 skipped、0 failed、无缺失/意外单元、生产路径为空，但Runner因 `private_u08_excluded` 断言失败退出。
- 根因：U08本来就不在 `ci/run_group.py` 的GROUPS/all清单中，summary.private_excluded因此为空；测试错误要求该字段必须显式列出U08。
- 修复：改为验证U08在注册表中、未出现在公共组回执中，且公共组预期数为26；不修改生产分组或业务代码。
- 复验：修正后Runner `50973622410` / job `157364737914` Success；26/26公开单元均有回执，24 success、2 skipped、0 failed，missing/unexpected均为空，生产SQLite与生产共享池输出均为空。两项skipped分别为U16无历史策略候选、U17当前不在集合竞价时段，属于输入/时段状态，不是数据接口故障。




### E-47 专项测试工作流新增命令误写为字面量换行（2026-12-22，已关闭）

- 现象：单元回执可观测性改动提交后，GitHub Actions run `50978029271` 立即失败，未生成Job；不是Python单测失败，也没有单元被执行。
- 定位：回读 `.github/workflows/fact-lineage-tests.yml` 发现新增测试路径和命令前带入字面量 `\\n`，而不是实际换行，破坏YAML/脚本块格式。
- 根因：通过GitHub文件内容API拼接YAML时，字符串转义层级处理错误；与历史E-42“换行转义错误”同类，属于工作流文件生成错误。
- 修复：仅把两个误写的字面量换行恢复为真实换行；不改Python业务代码、单元入口、调度配置或生产文件。
- 证据：失败Runner `50978029271` / commit `42ec7d96deccdbc549e9c76bd954eb48a64d940a`；修复后Runner `50978099186` / job `157379358569` Success（编译、27单元导入、既有测试及新增回执测试通过）；扩展JSON落盘断言后Runner `50978184056` / job `157379636528` Success，新增测试明确验证回执JSON可读回。
- 预防：更新YAML/多行脚本后，必须立即回读原文件，检查新增行是否真实分行；再触发Runner。凡涉及换行的内容，优先使用完整文件内容重写或逐行拼接，禁止未经回读就宣称测试已启动成功。已按该规则回读修复后的YAML并取得两轮成功Runner。


### E-48 盘中隔离测试缺少默认分支定时触发器（2026-12-22，观察中）

- 需求：多个盘中时点使用最新真实行情反复运行公开单元，便于边观察边修复；业务代码继续留在隔离分支。
- 处理：经用户授权，在main新增独立工作流 `.github/workflows/temporary-intraday-live-observation.yml`。它只负责按时触发、检出 `gpt/p0-fact-lineage-20261222` 并运行测试隔离脚本，不执行main业务代码。
- 时间：工作日北京时间13:22、13:32、13:36、13:41、13:45、13:48、14:00、14:10、14:22、14:25、14:28、15:00、15:10。
- 验证：GitHub API已确认工作流状态active、文件位于main；首次schedule运行尚未出现，首个计划时点及后续实际回执待核验。GitHub schedule可能延迟或漏触发，不得将配置存在误报为运行成功。
- 13:22首个计划时点后回查（北京时间13:24及13:25）仍无`schedule`事件记录；main上的工作流文件存在且active，cron `22 5 * * 1-5`对应北京时间13:22。暂未发现配置/默认分支错误，不能把未出现的回执归因于某个具体根因。GitHub官方说明schedule在负载高时可能延迟或丢弃，继续观察13:32及后续时点：https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows。
- 13:32计划时点后（北京时间13:32）再次查询仍无schedule事件。最新分支push触发的18个工作流在13:34回查时均处于queued（包括fact-lineage-tests与all-market-live-test）；这说明Actions队列当前拥堵，可能增加schedule延迟，但尚无证据证明它是唯一根因。继续观察13:36及后续时点，不做配置性猜测。
- 13:36计划时点后（北京时间13:36）回查仍无schedule事件；fact-lineage-tests Run 50982166241与all-market-live-test Run 50982166226仍queued。当前更符合Actions队列积压下的延迟/漏触发现象，但因果关系仍待后续自然回执验证。
- 13:41计划时点后再次回查，仍无schedule事件。此时18个push触发workflow已全部结束（17 success、1 failure；failure为已定位并修正的U15旧测试预期），说明队列已消化；因此schedule未触发不能再单纯归因于队列积压，继续检查schedule事件/默认分支配置与GitHub平台延迟。
- 配置复核发现同一workflow中原有13:36→13:41、13:41→13:45、13:45→13:48等小于5分钟的间隔，不符合GitHub官方“最短5分钟”规则。已在main拆分为两套临时观察workflow：主组13:22/13:32/13:41/13:48/14:00/14:10/14:22/14:28/15:00/15:10；补充组13:36/13:45/14:25。每套内部间隔均≥5分钟，仍全部checkout隔离分支并运行test模式。主组更新commit be6bdba28f10643ac3d68363836b53424dea0294，补充组新增commit 17bbc6a3ef5c7322d7e3d0c190423958e57434be。下一观察点13:45/13:48；修复已提交，自动触发结果待自然回执验证。
- 修正后回查：13:45补充组与13:48主组均未在计划分钟立即出现schedule事件；截至13:50，main HEAD=17bbc6a3ef5c7322d7e3d0c190423958e57434be的schedule runs仍为空。13:45事件已超过5分钟仍无回执；13:48事件仅过去2分钟，继续观察至14:00，不宣称修复成功。


### E-49 全市场真实行情摘要错误读取source字段（2026-12-22，已修复并验证）

- 现象：真实U14事实已成功采集，但ci/run_all_market_live_test.py机器摘要中的real_market_fact.source为null。
- 根因：事实来源按契约存放在market.quality.source，摘要脚本却读取market.get(source)，导致日志丢失sina_rank等来源标识；不是U14数据采集失败。
- 修复：新增market_fact_summary()，从quality读取source和quality_status，并明确输出source_timestamp；不改U14、共享事实结构或任何策略单元。
- 验证：新增test_live_market_summary_reads_source_from_quality_and_keeps_missing_source_time；Runner 50979492397 / job 157383879950 Success，日志确认该测试通过。
- 防止误判：测试明确断言source_timestamp仍为missing时，不得用collected_at代替。

### E-50 U14全市场事实缺少可证明的源时间（已确认源端限制，保持missing）

- 现象：真实U14行情采集5582只、56页、失败0、重复0、对账差0，但market_all.source_timestamp为missing；同轮indexes.source_timestamp可记录真实时间。
- 真实源探针：Runner 50982166200 / job 157392593680 Success；Sina rank market_count=5582，样本行ticktime为13:36:44（仅时分秒），探针明确记录rank rows可能不含源交易日期/时间，必须保留missing。indexes quote返回5条且有完整时间戳样例13:36:48/13:36:50。
- 单股快照探针：Runner 50982166208 / job 157392594000 Success；Sina HQ对2个指定股票返回source_date=2026-12-22、source_time=13:34:56、source_timestamp=2026-12-22 13:34:56。此结果只证明按股票请求的HQ快照可提供完整时间，不能推导5582只rank全市场行均有同样时间。
- 备用源线索：腾讯quotes适配器可从完整14位字段解析逐股票source_timestamp，合成测试Runner 50980572819 / job 157387420284 Success；但U14仅在新浪主源无行时才调用腾讯降级重建，当前新浪rank主路径没有使用腾讯时间。
- 结论：不是分页/采集故障，而是新浪rank数据契约不提供完整源时间。当前将market_all.source_timestamp保持missing、行级ticktime原样保留，是正确且已验证的处理；不得拼接采集日期伪造源时间。若未来需要全市场完整时间戳，需另行评估全市场报价源的覆盖率、时间一致性与请求成本。
- 状态：源端限制已确认，安全处理完成；作为替代全市场时间源的数据能力待办继续观察，不阻断单元运行。

### E-51 下游单元把时分秒/日期值写入source_timestamp（已修复并验证，2026-12-22）

- 现象：真实U14新浪全市场行只提供时分秒ticktime；U01/U02/U03/U04/U06/U07/U08/U09/U12/U13/U16/U19/U20/U21直接把ticktime写入source_timestamp。U17读取sina_quotes时错误读取不存在的ticktime；U18在实时报价缺失、回退market_all行时也可能把time-only ticktime写入source_timestamp。U10公告列表页无发布时间，却把today_str()日期写入source_timestamp；U15可能把仅时分秒或hk realtime写入该字段；U22/U23/U24/U25把归档/复盘日期或周期标签写入source_timestamp。
- 根因：各单元局部复制时间字段，未统一遵循数据时间三分离；把时分秒、日期或周期标签当成完整源时间戳。
- 修复：core/sources.py新增quote_source_timestamp()，仅接受完整YYYY-MM-DD HH:MM:SS/ISO日期时间，或明确date+time组合；time-only ticktime返回missing。相关行情策略单元、U17/U18/U15/U22改用该规范化函数；U10无发布时间时写missing，U23/U24/U25的日期/周期信息不再写入源时间字段。不改策略评分、筛选、阈值或推荐判断。
- 专项CI：Runner 50982671014 / job 157394245065 Success。时间规范化测试通过；U08私有持仓隔离测试通过；U15外盘测试通过；U18盘中回归测试通过；其余runtime测试、编译与模块导入步骤通过。
- 真实隔离验收：Runner 50982166226 / job 157392593500 Success。26个公开单元，24 success、2按职责/时段skipped、0 failed；missing_units/unexpected_units均为空。U14采集5582只、56页、失败0、重复0、对账差0；U18 afternoon/replay=false运行12只、quote_fail=0、minute_fail=0、alerts=12；production_state_dbs=[]、production_shared_outputs=[]。
- 状态：已修复并通过专项CI与全市场真实行情隔离Runner；无需改策略规则。

### E-52 分支push触发工作流扇出造成Actions队列积压（已定位并缓解，2026-12-22）

- 现象：最新广泛代码提交一次触发18个workflow；逐文件提交又造成多个push事件重复扇出。最初18个workflow最终17 success、1 failure（U15旧测试预期），已修正。
- 根因：本轮相关文件拆成多次GitHub提交，触发多组Live Test/source probe/fact-lineage/all-market工作流重复排队；属于本轮提交节奏不当，不是业务代码故障。
- 绕行：文档更新改用commit message包含[skip ci]；验证文档提交d8a81aa89142e21335dd90f02f8c239e18822737的push事件未产生新workflow runs。后续代码修改尽量合并为一个最小提交，再用一组完整CI和all-market Runner验收。
- 限制：当前连接的GitHub工具未提供取消queued workflow run的操作；未关闭或修改小艺已有工作流。
- 状态：本轮18个工作流均已结束；fact-lineage最终Run 50982671014与all-market Runner 50982166226均Success，队列已消化。后续继续按批量提交与文档[skip ci]纪律执行。


### E-53 U09分钟观察CLI测试混淆私有证据与共享池摘要（2026-12-22，已修复）

- 现象：新增分钟窗口证据后，首轮完整CLI测试在读取共享池`payload.candidate[0].evidence`时KeyError。
- 根因：U09原有publish契约只向共享池发布symbol/name/score精简摘要；完整证据由UnitBase写入U09私有events表。测试错误地假定公开摘要包含内部evidence。
- 处理：不修改U09共享池发布契约；CLI测试改为从`state.test.sqlite`的events表按run_id、box=watch、symbol回读evidence_snapshot，另断言共享池摘要不包含evidence。
- 证据：首轮Run `50985866397` / job `157404633712`复现；修正后Run `50986020167` / job `157405129431` Success，U09入口8项、CLI完整生命周期1项通过，编译/导入和同工作流其余runtime测试通过。
- 防错：私有事件证据、共享池公开摘要、运行回执是三个不同契约层；测试必须按真实存储边界验证，不能为了方便扩大公开数据面。

### E-54 Git Tree批量提交使用旧base tree导致前序文件改动被遗漏（2026-12-22，已恢复）

- 现象：连续批量提交时，后续create_tree误沿用前一轮旧tree SHA，而不是最新分支HEAD对应tree，导致上一轮U09时间格式校验补丁未包含在中间提交。
- 定位：写后立即读取分支文件与最新commit tree，发现datetime格式校验未保留；没有等到测试失败或继续叠加功能。
- 处理：重新以最新分支HEAD的tree SHA为base，恢复时间格式校验；后续提交仅在确认最新HEAD与tree后继续。当前分支文件回读确认包含datetime.strptime校验、1/3/6窗口证据和私有事件CLI断言。
- 影响：问题发生在隔离分支；未修改main、未合并PR；已在专项CI成功前恢复。
- 防错：Git Data API批量写入每轮必须从最新branch HEAD读取commit.tree.sha作为base_tree_sha；提交后回读branch HEAD、commit tree和所有本轮改动文件，不能复用旧tree SHA。


### E-55 临时盘中schedule配置active但未观察到自然触发事件（2026-12-22，根因待查）

- 现象：main分支上的两套临时盘中观察workflow均可读取且状态为active；主组workflow ID `463424770`、补充组workflow ID `463449745`，cron已按GitHub单workflow最短5分钟间隔拆分并保留原13个北京时间计划点。但仓库Actions运行列表当前仅有5条旧的`workflow_dispatch`运行；按`event=schedule`查询结果为0，未发现两套临时workflow的自然schedule回执。
- 已核对：main HEAD为`17bbc6a3ef5c7322d7e3d0c190423958e57434be`；两份workflow文件确实位于默认分支main；workflow API状态均为active；workflow内容均checkout隔离分支`gpt/p0-fact-lineage-20261222`并以test模式运行。不存在因checkout main业务代码造成的解释。
- 尚未确认：GitHub schedule平台延迟/丢弃、workflow刚启用后的触发行为、cron事件实际生成与Actions列表可见性之间的关系。当前证据不足以判定具体根因，不得猜测为业务代码或行情源故障。
- 处理纪律：不改既定计划时间、不更改main业务代码、不关闭原工作流；继续通过Actions运行列表、workflow状态、运行事件与日志逐点检查。若后续自然触发，记录计划时点、created_at、run_started_at、job开始时间、完成时间和单元回执，区分平台调度延迟与单元运行耗时。
- 状态：未解决；配置存在且active已验证，自然schedule触发未验证。


### E-55范围复核补充（2026-12-22）

- 进一步检查原有主调度workflow `.github/workflows/scheduled-run.yml`：文件在main，workflow ID `462675744`，API状态同样为active，且原本就配置多组schedule cron（包括每小时第7分钟watchdog）；但当前仓库Actions运行列表中的5条记录全部是`workflow_dispatch`，仓库级`event=schedule`查询仍为0。
- 本轮全市场Runner `50986012568` 的事件类型是`push`，不是schedule；它的Success只能证明push触发的隔离Runner执行成功，不能证明定时调度层工作正常。
- 由于旧主调度与两套新观察workflow均active、都位于默认分支main，而schedule事件在仓库级查询为0，问题范围更像是仓库/平台的schedule事件生成或注册层，而不是某个新workflow的单独cron配置；这只是基于当前证据的定位方向，仍不能宣称根因已确认。
- 官方文档确认schedule只在默认分支workflow文件存在时触发、默认运行于默认分支，且高负载时可能延迟或丢弃；这能解释延迟风险，但不能单独解释目前整个仓库0条schedule事件。后续保持cron不变，避免反复编辑重置观察窗口；下一个交易日继续查自然事件。若持续无事件，整理workflow ID、默认分支SHA、cron和0事件证据，交由有权限者向GitHub Support核查。


### 调度关联Actor排查（2026-12-22）

- Git历史显示原主调度文件`.github/workflows/scheduled-run.yml`最近一次涉及cron的提交为`482b2ad9795f05cea29d52066354d5dd41d62f22`；commit author/committer身份字符串为`xiaoyi-work <xiaoyi-work@users.noreply.github.com>`，不是当前用户账号。GitHub官方排障文档说明：即使workflow仍enabled且手动dispatch可运行，如果关联actor账号被suspend、deleted或deprovisioned，schedule也可能停止；有写权限的用户提交cron变更可重新激活。当前未能核实`xiaoyi-work`账号状态，因此这是一个需核查的风险点，不是已确认根因。
- 两套临时观察workflow的cron提交`be6bdba28f10643ac3d68363836b53424dea0294`与`17bbc6a3ef5c7322d7e3d0c190423958e57434be`的author/committer均为`liyinghui0002`；该账号近期成功提交main变更。它们仍无schedule事件，因此旧workflow关联actor风险不能单独解释整个仓库的零schedule事件。
- 未擅自改动原主调度workflow的cron或生产启动时刻。若后续证据确认旧workflow关联actor失效，需要用户明确授权后，才以保持所有原定时刻不变的方式调整cron提交actor/重新激活；在此之前继续观察新workflow自然触发并保留当前配置。


### E-56 腾讯分钟tick时间为HHMM，U09窗口解析器只接受带冒号格式（修复后真实复验已通过）

- 现象：全市场隔离Runner `50988315973` / job `157412564835` Success，但U09 10条watch事件的1/3/6窗口全部标记`invalid_tick_data`；证据结构已落库，不能把Runner Success误读为窗口数值有效。
- 根因：`core/sources.py:tencent_minute()`保留腾讯分钟源原始时间字符串；只读探针Runner `50982166320` / job `157392595272`显示158个tick，首个时间`0930`、末个时间`1336`。U09的`_tick_window_observations()`此前只解析`%H:%M:%S`与`%H:%M`，因此HHMM格式被整体判为invalid_tick_data。
- 修复：`units/u09_candidate_t.py`在不改源数据、不改评分和推荐逻辑的前提下，补充支持`%H%M`与`%H%M%S`；U09 CLI测试改用HHMM tick样本，经过真实`_intraday`、窗口计算、私有events落库与回读。
- 联合验收补充：Runner只读回查U09私有events；分别报告证据结构是否完整与窗口数据质量，避免将上游分钟源缺失误判为U09自身失败。若intraday缺失，必须与receipt.minute_fail数量一致并标记source_unavailable；invalid_tick_data/order单独计入data_quality_failures。
- 修复提交：be798469c267115915d4154a07f6c8d2e9131491。专项CI push Run 50989248167与PR Run 50989256098均Success。修复后全市场真实行情隔离Runner 50989248046 / job 157415601844 completed/success：U09 10条watch事件的1/3/6窗口各10条均为observed，data_quality_ok=true、data_quality_failures=0、source_unavailable=0、minute_fail=0、missing_window_evidence=0、invalid_window_status=0。E-56根因修复与本轮真实行情窗口计算均已验证通过。


## 2026-12-22 14:28｜E-56修复后真实全市场联合复验通过

- 精确运行：全市场真实行情隔离Runner 50989248046 / job 157415601844，head SHA be798469c267115915d4154a07f6c8d2e9131491，run/job均completed/success。
- 全市场行情：market_all 5,582行，Sina分页56/56成功，0失败，5,582唯一symbol，0重复，reported count 5,582，对账差0；data_date 2026-12-22，采集时间14:22:35。
- 26个公开单元：24 success、2职责/输入条件skipped、0 failed。U16因watchlist=0合理跳过；U17当前phase=afternoon，集合竞价只在09:15–09:30运行，合理跳过。U08私有持仓单元未进入公共Runner。
- U09：38个候选输入、10个实际评估、10条watch、1条candidate、8条recommend；minute_fail=0。Runner按run_id只读回查私有events，10条watch的1/3/6窗口各10条全部observed；data_quality_ok=true、data_quality_failures=0、source_unavailable=0、missing_window_evidence=0、invalid_window_status=0。
- U18：12条watch/12条alerts，quote_fail=0、minute_fail=0，replay=false。
- 隔离：生产state DB列表为空、生产shared outputs列表为空，test shared pool存在；未把测试输出写入生产库。
- 结论：E-56的HHMM解析兼容修复已通过专项CI和修复后真实行情端到端验证。该结论只覆盖本次隔离Runner与采集时段；盘中定时schedule自然触发仍需单独观察，不能由push Runner Success替代。


### E-57 U11自检依赖声明未覆盖实际读取的板块事实（已修复，2026-12-22）

- 根因：U11实际读取market_all、boards_concept、boards_industry，但uses_facts只声明market_all，导致UnitBase.selfcheck无法完整检查板块依赖。
- 修复：U11 uses_facts补齐三类事实；增加三类依赖正向断言与缺少板块事实时的负向CLI测试。业务评分、排序、阈值和输出不变。
- 证据：fact-lineage push Run 50991382920 / PR Run 50991391639均Success。缺少板块事实时仅U11自检报告依赖失败，不影响其他单元执行。

### E-58 U11板块事实的lead_symbol字段兼容性（已修复，2026-12-22）

- 现象：接通U11→U06时，U11新增发布领涨股票代码；首轮专项CI发现旧版/合成板块事实不含lead_symbol，直接索引导致U11 KeyError。
- 根因：新增的可选关联字段被错误当成必填字段；真实Sina板块适配器提供该字段，但历史数据和部分测试夹具未提供。
- 修复：改为b.get("lead_symbol")，缺失时保留None，不阻断U11；测试夹具补齐正常字段样本。U06仅在有有效代码匹配时增加主题上下文。
- 证据：修复后fact-lineage Run 50992672814 Success；全市场Runner 50992769055 Success，U11覆盖221板块。

### E-59 Python源码写入时把换行误转义为字面量\\n（已修复，2026-12-22）

- 现象：U06和U19多行notes字典被写成字面量反斜杠+n，触发SyntaxError: unexpected character after line continuation character，编译步骤及时阻止后续测试。
- 根因：通过GitHub内容写入时对JavaScript字符串换行做了双重转义，产生源码层面的非法续行字符；不是运行时业务逻辑错误。
- 修复：回读受影响文件，将非法字面量序列还原为真实换行；后续写入后增加源码回读检查，随后由compile/import与fact-lineage CI验证。
- 证据：最终fact-lineage Run 50993636481 Success，compile、import、runtime测试全部成功。此前失败Run 50992406207、50992578505、50993201270、50993386063均在compile阶段明确暴露该问题。

### E-60 U19集成测试在变量初始化前读取测试数据库（已修复，2026-12-22）

- 现象：U19资金流旁证测试在创建unit_dir前使用该变量读取SQLite，触发UnboundLocalError。
- 根因：新增断言插入到原测试中间，误将原本位于后面的测试路径初始化语句留在了读取操作之后。
- 修复：将unit_dir初始化移动到SQLite读取之前，保持测试路径与生产隔离断言不变。
- 证据：最终fact-lineage Run 50993636481 Success；独立U19真实分钟Runner 50993434910 Success，2个候选、2确认、minute_fail=0，U13输出缺失时U19仍正常完成。


### E-55 14:50再次回查（仍未解决）

- 仓库级Actions查询event=schedule仍为0；main HEAD仍为17bbc6a3ef5c7322d7e3d0c190423958e57434be。14:50前后的push Runner均不属于schedule事件。
- 本轮全市场Runner 50993434926 Success只能证明隔离模式下业务单元与共享池链路运行成功；不能证明既定盘中schedule自然触发恢复。
- 未改main cron或既定启动时刻；继续保留E-55待查，下一交易日按计划点逐一核对自然事件。


### E-61 U06配套情报消费范围不足（U10/U11/U12/U13代码接线与专项CI已通过；真实全市场回执待完成）

- 现象：U06原先只消费U11达到hot阈值的板块；普通排名但未达到hot阈值的板块无法进入U06题材上下文。U10对外仅发布公告分类，不含标题/链接，U06无法回读具体公告线索；U12已有high_risk摘要但U06尚未消费。
- 根因：配套单元之间只接通了部分输出字段，未按总蓝图核对每条依赖的上下游字段契约与用途。
- 修复：U11分别发布top与hot；U10增加每股最多5条公告标题/链接/分类；U06可选读取同日U10公告、U11题材、U12风险并按symbol旁挂证据。缺失/过期/无匹配均降级记录，不阻断U06。
- 安全边界：不修改U06评分、排序、分箱与阈值；U12风险不作自动否决；共享池只读；不要求等待真实盘中行情才完成代码接线。
- 专项测试：fact-lineage Run 51001666824 / job 157456000055 Success；日志明确test_demon_theme_integration.py 3项测试全部通过，覆盖U10公告+U12风险匹配、U11热点匹配、U11 top-only匹配、分数不变和缺少可选输出时独立运行。
- 扩展测试：fact-lineage Run 51002895667 / job 157460026258 Success；U06配套测试5/5通过，新增U13资金代理匹配与无输出独立运行；U12 runtime测试同时验证persistent_risk仅保留持续性flags，不带入当日跌停动态标记。
- 代码提交：969c92414470f7965fadf8ef98d6152c5d1e7c49；专项测试纳入workflow提交：b64ec87607b586ea777aadea119c1d5dc5b5fa39。
- 全市场真实隔离Runner 51001269289仍in_progress，尚未核实真实行情下U06正向匹配与U10/U11/U12消费数量；不得提前写成真实联合验收通过。


### E-55补充：主调度自然事件实际晚到约6小时14分（2026-12-22 15:34）

- 新证据：workflow run `51001463829`，job `157455335751`，`event=schedule`，workflow=`xiaoyi-scheduled-run`，head为main SHA `17bbc6a3ef5c7322d7e3d0c190423958e57434be`。事件cron=`20 1 * * 1-5`，对应北京时间09:20集合竞价任务。
- GitHub run的created_at/run_started_at均为`2026-12-22T07:34:18Z`，即北京时间15:34:18，较计划时刻晚约6小时14分。工作流实际运行phase=afterhours；U17按职责skipped，U14成功采集5,582只（56页成功、0失败、0重复、对账差0）。
- 结论：原主调度workflow并非完全没有自然schedule事件，但严重迟到，导致竞价职责时窗已过。不能把该run的workflow success等同于09:20准时成功，也不能把U17的afterhours skip视为单元故障。
- 原因尚未确认：当前证据证明事件创建/启动时间晚，不足以单独判定是GitHub平台排队、schedule事件投递延迟、仓库时钟/运行队列或其他原因。下一步需比较同一workflow其他cron事件的计划时间、created_at、run_started_at和步骤日志。
- 保持main cron与生产配置不变；临时观察workflow的自然schedule状态另行核验，不与原主调度run混为一谈。


### E-62 U12周度风险快照无法被U06后续交易日消费（已修复，2026-12-22）

- 现象：U12每周五15:40运行，U06盘中运行；原U06只接受同日U12输出，因此按既定生产时序，U12风险档案在下一交易日即被判为stale，配套功能实际上无法被U06消费。
- 根因：依赖关系只校验了数据日期相等，没有结合U12周度刷新频率和风险字段的时间属性区分持久性风险与日内动态风险。
- 修复：U12新增persistent_risk公开摘要，保留ST/市值/估值等持续性风险flags，排除当日跌停/接近跌停动态标记；U06允许读取7个自然日内的周度风险快照，证据记录snapshot_date、age_days与matched_prior_snapshot。超期/未来/无匹配不使用，U06仍独立运行。
- 不改变U12周度启动时间，不改变U06评分、排序、阈值、分箱；风险仅提示，不作自动否决。
- 验证：fact-lineage Run 51002373181 / job 157458323573 Success；U06配套集成测试4/4通过，包含周五2026-12-18快照在周一2026-12-22被以4日龄消费的正向测试。
- 全市场真实Runner 51002373151尚待最终回执，不能提前宣称真实盘中链路已验收。


### E-63 U06在同轮运行中早于U13，无法消费当轮资金代理摘要（已修复顺序，真实复验待回执）

- 现象：全市场隔离Runner `51002895602` / job `157460026115`中，U06于15:44:58–15:44:59运行，回执为`u13_output_available=false`、`u13_fund_flow_context_matched=0`；U13于15:45:09–15:45:18随后成功发布25条watch，分钟请求10成功、0失败。U19在其后读取U13输出并匹配2只。
- 根因：`ci/run_group.py` 的intraday列表把U06排在U13之前；U06只读共享池最新输出，不能读取尚未产生的当轮U13结果。这是供给时序与蓝图消费关系未对齐，不是U06策略或U13采集失败。
- 修复：仅在隔离分支将U13移动到U06之前；不改变独立单元、各自运行入口/周期/私有状态，不增加U13为U06启动的硬前置，不修改评分、排序、阈值或推荐。
- 防回归：`tests/test_demon_theme_integration.py`新增断言U13和U06各出现一次且U13先运行；原有测试继续保证U13缺失时U06独立运行、存在时只增加旁证且评分不变。
- CI证据：Run `51007046571` / job `157473736861` completed/success；编译、导入及runtime测试成功；`test_demon_theme_integration.py` 6/6通过。
- 真实复验：全市场隔离Runner 51007561986 / job 157475455947，head SHA 70e44a9a2a81825da66b6c5f78b81cdb05478297，completed/success；U13发布25条观察，U06同轮读取成功，u13_output_available=true、fund_flow_context_matched=1。该Runner为真实行情输入的test隔离模式，未写生产state DB/共享输出；自然schedule仍单独验收。
- 安全边界：只修改隔离分支`gpt/p0-fact-lineage-20261222`，PR #31保持Draft/open/未合并，main业务代码不变。


### E-64 U10公告日期解析正则双重转义（已修正，CI待回执，2026-12-22）

- 现象：新增公告列表日期解析时，首轮实现同时出现双重转义和行结束位置边界错误：前者已改正；CI进一步暴露日期提取器用匹配结束位置查找tr结束标记，在HTML行边界不稳时返回missing。
- 根因：通过GitHub内容API写入源码时，对JavaScript模板字符串与Python raw string进行了重复转义；静态阅读初次回读未及时识别运行语义差异。
- 修复：将日期正则和标题空白正则改为Python源码中的单层正则转义；行结束标记改从公告链接起始位置查找，并增加直接辅助函数断言；保留同一HTML表格行限定、缺失降级和不伪造完整source_timestamp的边界。
- 回归保护：tests/test_announcement_runtime.py新增同一行日期提取、无日期返回missing两项测试；由fact-lineage工作流运行。
- 提交：修正提交30b27c50c005f4fec6efc7ac016e9316606d60da；代码/测试/文档各自留在隔离分支。
- 验证状态：首轮CI Run 51008156785失败，明确定位为日期正向测试返回missing；修正提交后等待下一轮fact-lineage CI。


### E-64 U09早期策略观察样本被日内T门槛静默丢弃，且未隔离过期上游输出（2026-12-22，专项CI通过，全市场Runner待验证）

- 现象：U09虽订阅U01/U02/U03/U04/U06/U07的watch/candidate/recommend，但候选在进入T评估前必须满足涨幅、成交额、振幅三个条件；未满足者直接continue，既没有分钟评估，也没有U09研究观察留痕。订阅输出也未校验data_date，存在旧策略输出与当前market_all混用风险。
- 根因：把研究观察入口和当前日内T适配条件合并为一个过滤门槛；未把共享池输出日期纳入跨单元消费契约。
- 修复：U09只消费与当前market_all同data_date的上游输出；过期/缺失来源显式计数。未达T条件的watch样本进入U09私有watch事件和公开精简watch摘要，标记not_eligible_yet及原因，不调用分钟源、不评分、不升级。达到条件的样本维持原评分与分钟观察流程。保留同股多策略source_refs。
- Runner修复：区分research_watch与t_eligible，只对t_eligible检查1/3/6分钟证据；分别核对事件行数和coverage。
- 回归测试覆盖早期样本留存、过期输出排除、分钟评估样本隔离、共享池精简输出及test/production隔离。
- 预防：任何候选入口必须分别定义研究留存条件和子任务执行条件；数据日期不一致的上游输出不得与当前行情事实混合。


- E-64验证过程补充：首轮CI发现旧mock输出缺少共享池必有的data_date；补齐fixtures后，第二轮CI发现测试在同一run_id下重复插入已由宽入口写入watch的symbol，触发既有events唯一键保护。现将源缺失夹具使用独立symbol；不修改唯一键、不放宽事件去重契约。


### E-65 U07遗漏扫描误把策略watch当作未发现，并可能被下游单元输出掩盖（2026-12-22，专项CI通过，全市场Runner待验证）

- 现象：U07此前只对照其他单元recommend/candidate，没有纳入五套策略watch；同时遍历共享池所有单元，U09/U18等下游输出也可能被误当成策略已发现。
- 根因：遗漏审计的比较范围未按业务蓝图限定为五套独立选股策略，且未区分策略观察箱与下游消费单元。
- 修复：仅比较U01/U02/U03/U04/U06的recommend/candidate/watch；记录other_strategy_refs；下游U09/U18输出不改变“是否被策略发现”的判断。U27新增U09早期研究观察展示，明确不具备日内T条件。
- 测试：新增U07三项归因测试，覆盖策略watch已发现与仅下游T/盘中单元出现两种相反情况；U27测试覆盖早期研究观察展示。
- 预防：任何漏选/覆盖率指标必须先定义业务比较对象集合、输出箱范围和上下游边界，不能把所有共享池输出混成一个集合。


- E-65补充：U07策略来源还必须与当前market_all.data_date一致；过期策略watch不得掩盖当日遗漏。coverage分别记录fresh/stale/missing策略输出；新增stale-watch测试。


- E-64验证状态更新：专项CI Run 51010941948 / 51010949824 Success，覆盖U09同日来源过滤、早期观察留存、分钟窗口样本分层及CLI生命周期；U09新逻辑全市场隔离Runner仍待最终回执。
- E-65验证状态更新：专项CI Run 51010941948 / 51010949824 Success，覆盖U07策略范围/同日watch归因、过期来源排除和U27简报早期观察展示；U07/U09/U27最新全市场隔离Runner仍待最终回执。


### E-66 U09跨组订阅生产者晚于消费者运行，导致本轮来源未消费（已定位；后置刷新修复待CI/Runner，2026-12-22）

- 现象：真实行情隔离Runner `51010895285` / job `157486635046`中，U09于16:31:34运行，source_coverage fresh仅U01/U02/U06，missing为U03/U04/U07；U03、U04、U07随后均success产出，本轮日志未见U09再次刷新。
- 根因：U09订阅六个单元，但分布于intraday与daily两个运行组。intraday先执行U09，daily后执行U03/U04/U07；只验证订阅配置和单元success，没有验证生产者完成后消费者是否再次读取。
- 分类：跨组integration/timing defect；不是U09自身崩溃，也不是U03/U04/U07产出失败。U09自身分钟窗口证据正常：1/3/6各10条observed，source_unavailable=0、minute_fail=0、missing_window_evidence=0。
- 最小修复：保留intraday原运行点，在daily组U07之后增加U09后置刷新；不改cron、不设硬依赖、不改业务评分/阈值、不动共享池公共契约、不引入中央调度。
- 回归：新增组顺序断言，要求U09保留intraday入口且daily顺序为U07→U09→U10；原U09缺少可选上游仍独立运行测试继续保留。
- 状态：修复代码与测试已提交隔离分支，专项CI及修复后全市场Runner待回执。修复前Run 51010895285不能作为修复后通过证据。
- 另一个未解决问题：data_date只代表业务日期，不能证明所有输出基于同一行情快照；需要先盘点全体27单元共享输出生产/消费契约，再单独设计fact lineage增强。


### E-66补充：全量隔离Runner也必须验证后置刷新顺序

- 二次复核发现`GROUPS[all]`原先通过去重保序只保留U09在intraday组的第一次出现，即使daily组已增加U09后置刷新，全量隔离Runner仍可能只运行早期U09一次。
- 已调整全量验收组构造：保留生产intraday组中的U09；全量验收组跳过其intraday位置，改在daily组U07之后运行一次。避免在同一测试run重复写同一单元事件，同时让全量验收直接核验六个订阅源的最终消费。
- 新增回归断言：U09在intraday组和daily组均存在；在`GROUPS[all]`仅出现一次且位于U07之后。
- 新一轮全市场Runner待回执；此前Run 51013011597使用前一版全量顺序，不能证明六源消费已修复。


### E-67 共享输出缺少上游消费谱系，单元回执无法完整还原跨单元证据链（已实现兼容增量，验证待回执，2026-12-22）

- 现象：`facts`层已有fact_id/fact_version及UnitBase消费追踪，但`pool.publish()`原先只保存发布者、发布时间、业务日期、run_id、rule_version和payload；消费者读取其他单元公开输出时没有统一登记实际读取引用。即使每个单元success，也无法从共享输出完整追溯其上游来源。
- 根因：事实消费追踪与共享输出消费追踪分属两套契约，未在UnitBase运行上下文和公开输出发布记录中贯通。
- 最小实现：共享池新增`track_consumed_outputs()`，由read_output/read_all_outputs/read_output_history登记实际读取引用；UnitBase在analyze期间同时追踪consumed_facts和consumed_outputs，并将两者写入本次公开输出lineage与运行回执；分组Runner回执增加consumed_outputs及计数。
- 兼容边界：pool.publish新增可选lineage参数；旧调用仍可用并标记untracked。旧latest/events不迁移，读取时标记legacy_untracked。只保存引用元数据，不复制上游payload，不触碰私有SQLite/持仓，不改变单元算法和调度。
- 回归：新增test_pool_lineage.py覆盖新lineage写入、latest/history/all读取去重、旧输出读取、旧publish签名兼容；CI workflow已纳入该测试。
- 状态：实现已提交隔离分支，专项CI及全市场Runner待回执；修复前或head较早的Runner不能替代本次验收。若CI失败先按最小差异修复，不放宽兼容边界。


- E-67验证补充：fact-lineage Run `51014572663` completed/success；最新提交`99608b18517da78022240015ac7ec48431455e93`的Run `51014997086`、`51014989049` completed/success。`test_pool_lineage.py` 3/3、`test_display_runtime.py` 2/2、U06资金代理集成测试新增消费引用断言通过。
- 首轮测试失败根因是隐私断言口径错误：U27会扫描共享池公开输出列表，因此记录U08公开输出的元数据引用；lineage不复制payload。测试已改为断言引用中无私有哨兵内容，且日报仍不展示U08私有字段。不是实际持仓泄露。
- 全市场隔离Runner `51014732756` head `c0fde5732d3fb587f15b0e5e842401b7b7ad0a3a`已completed/success，验证26个公开单元、U09六源消费和生产/测试隔离；该Runner早于逐输出lineage_audit脚本，机器级输出lineage核验由后续Run `51015640290`继续执行。
- 修复验收触发遗漏：all-market workflow原push paths未包含`core/unit.py`，已加入，后续UnitBase变化会触发全市场Runner。


- E-67补充：首轮`test_unit_lineage_receipt`失败（Run `51015707925`），原因是测试fake store缺少`close()`方法，属于测试夹具不完整；补齐后Run `51015736517` completed/success。
- 全量审计发现UnitBase早期phase skip在进入analyze前返回，未提供consumed_facts/consumed_outputs字段。现将两类字段在初始回执中设为空数组，保证所有状态的回执结构稳定；新增早期跳过回归测试。
- `ci/run_all_market_live_test.py`新增输出谱系机器审计：核对所有published输出lineage、run_id匹配、consumed引用结构及不复制payload；正反向单测已通过。带该机器审计的全市场Runner `51015640290`仍in_progress，等待最终结果。


### E-68 全量验收重复U14采集导致同日不同market_all事实版本（已修复并全市场验证，2026-12-22）

- 现象：Run `51015640290`的26单元回执中，U16预热单元消费market_all fact_version `ea691b...`，U14 feed receipt引用`c653c5...`，而后续策略/盘中单元消费`b7fe9c...`。业务日期相同，但底层事实版本不同。
- 根因：`run_all_market_live_test.py`先单独执行U14预热market_all，随后`GROUPS[all]`又执行U14；且U14在全量组内位于U16之后。造成U16先读第一次快照，后续单元读第二次快照。
- 最小修复：`GROUPS[all]`调整为U14首位且全量只运行一次；移除Runner单独的U14预热调用，完成全量组后再读取market_all；U09仍在U07之后运行一次。只改变隔离验收顺序，不改生产组/cron时间、不改任何业务策略。
- 新增`market_fact_version_audit`，将下游消费的market_all fact_version与本轮U14最终fact_version比较；同data_date不同版本明确判失败。新增正反向测试及GROUPS all顺序测试。
- 专项CI Run `51016882741` completed/success，版本一致性正反向测试与全量组顺序测试通过。新全市场Runner `51016828692`（head `967202cdb755f56ada114189aa68c22ea127bad5`）仍在执行，等待确认单一版本审计通过。
- 源端时间戳仍缺：sina_rank没有提供source_timestamp，不能把collected_at冒充source_timestamp；这是下一项数据源时间证据增强任务。


### 2026-12-22｜单一market_all事实版本全市场复验通过

- 最新全市场隔离Runner `51016828692` completed/success，head `967202cdb755f56ada114189aa68c22ea127bad5`。全量组先运行U14一次，U16及后续消费者均读取同一个`market_all` fact_version：`06894ba70f180204b96b06403a0e9da8e2c3758538fea92ac49d94b1f791d3d7`；`market_fact_version_audit.ok=true`，唯一消费版本数=1。
- 市场事实：5582行、56/56页、0失败、重复0、对账差0；26/26公开单元有回执，24 success、2按职责/时段skipped、0 failed，U08私有持仓仍排除。
- 输出谱系：25/25本轮发布输出通过run_id和lineage核对；110条消费引用；缺失、错配、untracked、malformed均为0。
- U09：六个订阅策略来源全部fresh，missing/stale=0；26条watch事件，其中10条T eligible、16条研究观察；1/3/6窗口各10条observed，minute_fail=0。
- 隔离：production_state_dbs=[]、production_shared_outputs=[]、test_shared_pool_exists=true。
- 结论：E-66跨组U09后置刷新、E-67共享输出谱系、E-68全量重复U14导致同日快照分叉，均已在隔离全市场Runner中得到对应验证。生产自然schedule长期稳定性与源端source_timestamp仍未验证/解决。

### E-69 新浪排行time-only时间字段精度未显式保留（已做兼容增强，CI待验证）

- 现象：`market_page`原先只保留`ticktime`，下游容易把“字段存在”误读为完整行情时间；但该接口没有在行记录中提供可靠日期。
- 修复：增加`source_time`与`source_time_precision=time_only`，U14质量摘要统计源时间覆盖/缺失；`source_timestamp`继续missing，除非来源提供完整日期时间。
- 边界：`collected_at`仅表示系统采集时间；不得拼接`data_date`伪造源时间。策略既有输入与评分不变。
- 回归：新增新浪排行time-only适配断言；现等待专项CI。真实上游接口响应字段需再用实际运行日志抽样确认。

### E-70 Candidate-T缺少可复用5m/30m结构观察（已接入候选级聚合，CI待验证）

- 修复：新增分钟tick→5m/30m OHLC聚合，U09将bar列表加入候选intraday evidence。
- 边界：bar仅覆盖被选入分钟评估的候选，不是全市场bar服务；只保留供应商累计量额，不推导未经校验的增量；源端仅提供时分时，bar日期引用同轮market_all.data_date，不伪造source_timestamp。
- 风险：跨午休分桶、首尾不完整bar、重复tick及供应商累计字段重置仍需更细回归；乱序tick明确返回空bar列表，不排序掩盖源问题。
- 验证：新增单测已提交，专项CI待回执；真实盘中bar覆盖尚未验证。

### E-70验证补充（专项CI通过；真实全市场bar覆盖待验证）

- 首轮Run `51019326423`失败原因是测试预期错误：输入tick仅09:30/09:31/09:35，全部落在同一个30分钟桶，测试错误期待2条bar。
- 已将断言修正为1条bar，聚合逻辑未改；最终head `ba0276f0767a4e9c1ae1779d73889490927a9f14`的fact-lineage Run `51019580661` completed/success，新增U09 bar测试通过。
- 其余限制不变：跨午休、重复tick、供应商累计字段重置仍需专项验证；全市场真实候选bar覆盖尚未取得回执。

### 2026-12-22｜真实全市场行情隔离Runner补充验证（代码head 92b1664）

- all-market-live-test Run `51019173559` completed/success，job `157514517185`，运行head `92b166490a9fcf25a8918fc6611f6c079672a4a8`。该head已包含源时间精度与U09候选5m/30m聚合代码。
- U14采集5,582只，56页成功、0页失败；source_time_rows=5,582、source_time_missing=0、精度为time_only；完整source_timestamp仍missing，符合不伪造源端日期的规则。
- 全量26个公开单元均有回执：24 success、2 skipped；U08私有Position-T排除；production_state_dbs=[]、production_shared_outputs=[]。
- market_fact_version_audit.ok=true，所有下游消费者使用同一market_all fact_version；谱系机器审计未发现mismatched output run_id、untracked published outputs或malformed lineage。
- U09本轮success：82个输入候选、10个进入日内T评估、16个研究观察；六个策略来源全部fresh，missing/stale=0；minute_fail=0。此回执证明候选与分钟数据链路实际运行，但Runner日志没有输出bar条数，因此5m/30m bar具体数量仍待增加机器审计后确认。
- 本次是17:13–17:15北京时间的真实行情输入、test隔离运行，不代表生产库写入、自然schedule准时触发或长期运行稳定性。

### 2026-12-22｜Candidate-T多周期bar机器覆盖计数

- U09 coverage新增`bar_profile_symbols`、`bars_5m_count`、`bars_30m_count`和`bar_time_precision`，将候选级bar实际形成数量带入Runner回执，避免只凭minute_fail=0推断bar已经形成。
- fact-lineage Run `51020362223`已在head `83ab96fb0315c9404f6d7f0dcb4516c4b264caf7` completed/success。
- all-market-live-test Run `51020362399`同head仍在运行；待回执后才能写入真实候选bar数量。

### E-70最终验证补充（CI与真实行情bar计数均通过）

- Run `51020362399` completed/success；U09实际评估10只候选，10只均形成bar profile，5m 100条、30m 60条，minute_fail=0。
- 运行使用真实行情、test隔离数据库和共享池；不代表生产自然schedule或长期运行验收。

### E-71 U09跨运行前瞻结果回标

- 目标：为原始Candidate-T watch观察追加真实后续1/3/6分钟结果，不能将同一轮历史窗口当作未来收益。
- 实现：读取同日先前watch事件的last_time/last_price；仅在后续分钟tick达到对应目标时间后，向history旁挂箱追加收益率、基准/回标时间和实际间隔；按原观察事件ID和已成熟区间去重。
- 保护：不覆盖原watch，不修改评分/阈值/排序/推荐；跨日、乱序、源缺失、目标未成熟不生成标签。
- 首轮CI Run `51022450068`失败根因：新增JSON历史解码路径漏导入json；已修复，Run `51022776455` completed/success，合成测试通过。
- 限制：尚未积累真实盘中跨运行成熟样本；当前属于功能试运行，不能报告真实前瞻命中率。

### E-72 U07跨日遗漏样本反向复盘

- 目标：复查此前五套策略均未发现的U07原始遗漏样本，观察跨日后价格变化及策略是否补发现。
- 实现：读取历史raw遗漏事件，按source_data_date与当前market_all.data_date确认跨日；对当前仍可匹配的标的追加价格变化、五套策略当前引用和picked_up/still_omitted状态至history旁挂箱。
- 保护：原始遗漏事件不覆盖；当前快照缺失仅计pending；不把下游U09/U18当作五套策略发现；不改变策略评分。
- 验证：Run `51022776455` completed/success，新增跨日复盘测试通过。
- 限制：需要真实后续交易日数据才能产生实际跨日复盘结果；当前没有成熟真实样本。

### E-71验证补充：测试夹具、长间隔和无新候选续标

- 首轮新增CI发现漏导入json，补齐生产模块import后通过。
- 后续测试发现FakeStore watch记录缺少symbol字段，补齐测试夹具后通过；不是业务逻辑错误。
- 增加长间隔保护：若实际后续tick距离目标间隔超过目标+1分钟，不生成该区间标签，防止午休/长缺口冒充分钟级前瞻结果。
- 无新策略候选时仍从同日历史watch事件恢复待回标标的，继续拉取分钟源成熟结果；不依赖当天上游再次推荐。
- fact-lineage Run `51023573665` completed/success，覆盖1/3/6成熟、乱序拒绝、无新候选待回标恢复、午休长间隔拒绝。

### E-72验证补充：跨日复盘测试通过

- fact-lineage Run `51023573665` completed/success；测试验证历史raw遗漏事件跨日后追加价格变化，并正确识别五策略补发现。
- 真实跨日回执仍需下一交易日积累；当前不报告真实改善率。

### E-73 公共HTTP JSON解析异常越过来源失败边界（已修复，隔离Runner待复验）

- 现象：all-market Run `51023302675`中U26学习单元调用新浪K线，源端返回空/非JSON文本，`json.loads`抛出JSONDecodeError；U26只捕获FetchError，最终被记为failed。
- 根因：`core.httputil.fetch_json`仅将网络传输异常归一化为FetchError，未将HTTP成功但响应体不是JSON的情况归一化。
- 修复：`fetch_json`解析失败时抛出FetchError并保留原异常为cause；合法JSON行为不变。U26已有FetchError捕获路径可将该样本计为kline_fail/pending，不让单个坏响应造成单元崩溃。
- 测试：新增空响应、HTML/坏JSON、合法JSON三项边界测试；fact-lineage Run `51024238249` completed/success。
- 验证：修复后all-market Runner Run `51024416247`正在执行；完成前不宣称全市场回归已通过。


### E-73最终验证补充（真实行情隔离全市场Runner通过）

- 修复后Run `51024416247` completed/success；26公开单元24 success/2 skipped/0 failed，U26未再因JSONDecodeError失败。
- 本次新浪55/56页成功，第28页失败由腾讯fallback 2/2批次补齐100只；最终5,582行、对账差0、quality_status=ok。
- 结论：公共HTTP坏JSON已由专项单测与真实行情隔离Runner验证；不声称生产自然schedule长期稳定性通过。


### E-74 Candidate-T bar累计量额被误读为单bar增量风险（已加保护，CI待回执）

- 风险：分钟源提供的是session累计量额；若直接展示为单根5m/30m成交量额，或跨缺失桶/午休相减，会产生伪增量。
- 修复：bar保留累计值；仅在相邻观察桶、前后累计值均有效且单调时计算delta。首根bar、桶缺口、累计值重置/缺失均返回null并附状态。
- 同步补充tick覆盖状态、重复时间戳最后值去重、非有限价格剔除；乱序tick继续拒绝。
- 新增正反向测试：连续桶delta、首根无基线、午休/缺口、累计重置、重复时间戳、NaN价格。最新测试回执待确认。

### E-75 U14源时间精度统计过粗（已补逐源分类，CI待回执）

- 原有source_time_rows只检查source_time字段，不能区分供应商完整日期时间、仅时分秒、完全缺失，也可能让报表误读为完整时间覆盖。
- 新增source_time_evidence()：优先识别合法完整日期时间；否则只将显式time/ticktime/source_time记为time_only；没有则missing。
- U14新增逐源分类统计full_datetime/time_only/missing；全局market_all source_timestamp仍保持missing，绝不使用collected_at冒充源时间。
- 新增三类精度单测；最新CI待回执。

### E-76 U07跨日复盘可能过早消费不可比价格样本（已修复，CI待回执）

- 风险：历史raw样本跨日后若当前快照价格缺失或非正数，旧逻辑仍可能追加history并将原始事件视为已复盘，无法等待后续完整快照。
- 修复：只有历史基准价、当前价均为有效正数且日期可解析、确实跨日时才写history；否则增加pending计数并保留原始raw事件供后续重试。
- 新增无效当前价格保持pending测试；最新CI待回执。


### E-74验证补充（专项CI通过；共享bar真实隔离运行通过）

- fact-lineage Run 51032721966 completed/success；连续桶增量、首bar无基线、午休/长缺口、累计重置、重复时间戳去重、NaN价格测试通过。
- all-market Run 51032478751 completed/success：U09实际10只候选写入共享intraday_bars，5m 100条、30m 60条，minute_fail=0；shared fact绑定同轮market_all fact_version。
- 增量仍仅为供应商单位，未完成官方单位口径确认，不得当作交易所真实逐笔成交量。

### E-75验证补充（专项CI与真实行情隔离统计通过）

- fact-lineage Run 51032721966 completed/success，完整/仅时分秒/缺失三类分类测试通过。
- all-market Run 51032478751 completed/success：5,582行均为time_only，full_datetime=0、missing=0；来源为Sina rank。market_all source_timestamp仍missing，正确保留源端缺日期事实。
- 新增source_time_audit机器核验Run 51033233779仍in_progress，待最终回执。

### E-76验证补充（专项CI通过，真实跨日样本待下一交易日）

- fact-lineage Run 51032721966 completed/success；当前价格为0时cross_day_reviewed=0、cross_day_review_pending=1、无history事件，原始raw可留待后续重试。
- 真实跨日复盘效果仍需后续交易日数据验证；不能把合成测试说成实际复盘收益。


### E-74最终验证补充（CI+全市场共享bar机器审计通过）

- fact-lineage Run 51032721966 completed/success；bar连续性、首根无基线、午休/缺口、累计重置、重复tick、NaN价格测试通过。
- all-market Run 51033233779 completed/success；u09_shared_bar_fact_audit.ok=true，10/10标的唯一，market_all fact_version匹配，5m 100条、30m 60条，malformed=[]。
- 成交量额delta仍是供应商累计值差分，不代表已验证的交易所逐笔成交口径。

### E-75最终验证补充（源时间精度机器审计通过）

- fact-lineage Run 51033302594 completed/success，source_time_evidence三类分类和逐source计数审计测试通过。
- all-market Run 51033233779 completed/success；source_time_audit总数与逐source总数均与5,582行情行一致：full_datetime=0、time_only=5,582、missing=0，来源全部为Sina rank。
- 结论是源端只提供time-only，不是完整源端时间覆盖；source_timestamp继续missing。

### E-76最终验证补充（CI通过；真实跨日数据待成熟）

- fact-lineage Run 51032721966 completed/success；无效当前价格保持pending且不产生history事件。
- all-market Run 51033233779中cross_day_reviewed=0，原因是全新隔离库没有前一交易日历史事件；这不代表真实跨日效果已验证。


### E-77 U18共享bar复用改造遗漏market fact引用初始化（已修复，实时Runner待回执）

- 现象：首轮U18共享bar复用改造后，原有live/replay两个CLI测试均失败，回执错误为NameError: fact_ref is not defined。
- 根因：改造了事件证据字段，将旧的内联market_all引用替换为fact_ref，但代码插入时初始化片段未命中，导致变量未定义。
- 修复：在U18读取market_all后统一构造fact_ref，包含kind、data_date、collected_at、fact_id、fact_version。
- 回归：fact-lineage Run 51034993533 completed/success；新增共享bar过期版本拒绝测试、原有live测试、原有replay测试均通过。
- 实时U18隔离Runner Run 51034993596和全市场Runner Run 51034993592仍待回执；CI成功不能替代真实运行验收。
- 预防：改动证据字段时同步检查定义点和所有引用点；至少保留live/replay两个原入口测试，再增加共享事实正反向测试。



### E-77验证补充（U18真实行情fallback通过）

- intraday-live-test Run 51034993596 completed/success：U14 5,582行；U18扫描2只，afterhours replay=true，quote_fail=0、minute_fail=0；共享bar不存在时shared_bar_fact_usable=false，2只均由Tencent minute fallback完成。
- U18 test DB/output存在，production DB/output不存在。共享bar复用路径由专项CLI测试通过；全市场Runner仍待回执。


### E-77失败回执补充：全市场Runner也捕获到同一变量遗漏

- all-market Run 51034756968 completed/failure，回执中U18为唯一failed单元，错误同样为NameError: fact_ref is not defined；其余单元继续执行，体现单元隔离未被破坏。
- 修复提交5495832398183ac817ad033e6173c7d2b6b1d0c7后，fact-lineage Run 51034993533 completed/success，U18 live/replay与共享bar版本校验测试通过；U18独立真实行情Runner Run 51034993596 completed/success。
- 修复后的全市场Run 51034993592仍在执行，最终以其回执确认全市场无failed unit。

### E-78 bar完整度按tick条数误判，partial bar可能产生有效delta（已修复，隔离全市场复核中）

- 现象：旧逻辑以bar内tick条数达到5/30判断完整；同一分钟出现多个秒级tick时可能把缺分钟bar误标为observed。累计量额差在当前或前一桶不完整时也可能被标为observed。
- 修复：以不同分钟数计算observed_minute_count；必须等于interval_minutes才标记observed。任一相邻桶不完整时volume/amount delta置空并标记partial_bar。
- 审计：全市场共享bar审计检查周期、分钟覆盖、bucket_start、完整bar前后关系及delta证据，拒绝partial bar携带observed delta。
- 测试：fact-lineage Run 51037930353 completed/success；覆盖同一分钟不同秒、partial delta拒绝及共享bar审计反例。
- 首轮失败根因：旧测试仍按旧契约期待不完整桶delta=observed；同步更新测试夹具与预期后通过。不是生产运行失败。
- 全市场Runner Run 51037873816仍在执行，最终以回执确认实际bar输出审计。

### E-79 U14源时间汇总行数与逐源精度分类口径不一致（已修复，隔离全市场复核中）

- 现象：source_time_rows/source_time_missing旧计数只看row.source_time字段，可能忽略source_timestamp字段中已经存在的完整日期时间。
- 修复：抽取sources.source_time_audit统一分类，U14的source_time_rows=full_datetime+time_only，source_time_missing=missing，by_source计数与总计使用同一来源。
- 测试：混合新浪time-only、腾讯full_datetime（无source_time字段）和真正missing样本，fact-lineage Run 51037930353 completed/success。
- 说明：完整时间戳仍必须满足源端完整日期时间格式；不使用collected_at补造。
- 全市场Runner Run 51037873816仍在执行；当前真实行情运行若无腾讯fallback，只能证明Sina time-only统计，不证明Tencent完整时间字段在自然数据中的覆盖率。


### E-78最终验证补充（专项CI+全市场bar机器审计通过）

- fact-lineage Run `51037930353` completed/success，分钟覆盖、partial delta拒绝、共享bar审计反例测试通过。
- all-market Run `51037873816` completed/success；u09_shared_bar_fact_audit.ok=true，10/10唯一标的，5m 100条、30m 60条，malformed=[]。
- 26公开单元24 success、2 skipped、0 failed；生产状态DB/共享输出为空。
- 真实隔离Runner未产生跨运行forward label；这只证明bar采集与审计路径，不代表真实策略前瞻收益验证。

### E-79最终验证补充（统一源时间分类+全市场隔离Runner通过）

- fact-lineage Run `51037930353` completed/success，Sina time-only、Tencent full timestamp无source_time字段、missing三类混合fixture通过。
- all-market Run `51037873816` completed/success；5,582行source_time_rows=5,582、source_time_missing=0；source_time_audit full_datetime=0、time_only=5,582、missing=0，来源均为Sina rank。
- 本轮没有腾讯fallback记录，因此Tencent完整时间字段由fixture验证，不声称本轮真实市场源出现full_datetime。

### E-80 U09 CLI fixture依赖真实交易时段，夜间CI将正确skipped误判为失败（已修正测试入口）

- 现象：2026-12-23凌晨执行fact-lineage CI时，U09完整CLI fixture返回status=skipped，测试却硬性期待success。
- 证据：Run 51120332280 / Job 157863945624；U09前置单测通过，test_cli_test_run_consumes_watch_and_persists_only_to_test_paths断言失败，回执为skipped != success。
- 根因：该fixture目的是验证CLI生命周期、共享池消费和test路径隔离，却调用cli.main(["run","u09_candidate_t","--test"])，没有显式绕过真实时钟时段检查；在非intraday时段UnitBase按契约正确skipped。
- 修复：仅将fixture入口改为cli.main(["run","u09_candidate_t","--test","--force"])；不改U09 expected_phases、不改生产调度、不改变单元时段保护。
- 验收：fact-lineage Run 51123365541（push）和51123382158（PR）均success，116项/28组通过。
- 预防：纯CLI生命周期fixture若不测试时段行为，必须使用--force或注入固定交易时钟；时段校验本身另设正反向测试。不得为迎合测试移除生产时段保护。

### E-81 GitHub文件编辑将换行写成字面反斜杠n导致可选资金适配模块导入失败（已修复）

- 现象：首次加入Eastmoney轮换参数后，core/capital_flow.py在collector的selected表达式中出现字面字符\n，Python将其解析为非法行续接。
- 证据：fact-lineage Run 51120440734 / Job 157864312120；compile touched units成功，但Import touched units失败，错误为SyntaxError: unexpected character after line continuation character，定位core/capital_flow.py第284行。
- 根因：通过GitHub Contents API更新文本时，编辑脚本把转义字符串\n作为字面内容写入文件，没有在提交前回读检查关键行/语法。
- 修复：回读文件，确认字面反斜杠n后替换为真实换行；随后将U13轮换逻辑和测试一起纳入最新代码提交。
- 验收：最终fact-lineage Run 51123365541/51123382158 success，116项/28组通过，compile/import成功。
- 预防：对通过API写入的Python文件，提交后必须回读关键片段并检查是否存在意外字面\n；至少等待compileall/import步骤成功，再判断业务测试。


### E-80复核更正（2026-12-23 01:22）：根因不是时段限制，而是fixture日期错配

- 后续Run 51121520585在测试断言中回显完整U09回执，确认--force已生效；真实原因是fixture的market_all.data_date仍固定为2026-12-22，而U04通过pool.publish按当前上海日期写成2026-12-23。
- U09按契约拒绝消费与market_all日期不一致的U04输出，候选数为0，并因无可回标历史样本返回skipped。状态skipped本身是正确的；测试期望success与夹具日期不一致才是问题。
- 因此，E-80原先“测试未使用--force”的根因判断被本更正取代；--force保留为显式绕过时段的CLI选项，但不是本次根因修复。
- 最小修复：测试日期通过core.clock.today_str()动态生成；market_all行source_timestamp和fact data_date使用同一fixture_date；U04发布自然使用当日日期；U03 stale样本动态设为前一日；intraday_bars日期断言改为fixture_date。未修改U09日期校验、数据血缘或生产逻辑。
- 修复后fact-lineage Run 51123365541/51123382158 success，U09日期夹具测试通过。


### E-82 U10 CLI fixture把retrieved_at固定为历史日期（已修正测试断言）

- 现象：修正U09日期夹具后，fact-lineage CI继续执行并暴露U10 CLI fixture失败；断言期望retrieved_at日期固定为2026-12-22，但Runner实际运行于2026-12-23（北京时间）。
- 证据：Run 51121752491 / Job 157868929224、Run 51121864254 / Job 157869315412，均在test_u10_runs_from_cli_and_publishes_mocked_bulletin_evidence失败，实际retrieved_at日期为2026-12-23。
- 根因：测试验证的是系统采集时间retrieved_at，却把断言写成固定旧日期；与U10业务逻辑无关。
- 修复：测试改为与core.clock.today_str()比较；不改公告发布时间、market_all.data_date、U10解析或生产逻辑。
- 验收：fact-lineage Run 51123365541/51123382158 success；U10公告测试通过。
- 预防：源发布时间、行情data_date、系统retrieved_at是三个不同时间字段；测试必须明确比较对象，固定fixture日期不能用来断言系统当前采集时间。


### E-83 U19资金旁证CLI fixture的market_all日期与U13输出日期不一致（已修正测试夹具）

- 现象：修正U10采集日期断言后，CI进入U19联合测试，fund_flow_output_available=False，导致测试无法验证U13匹配路径。
- 证据：Run 51122129009 / Job 157870249095；失败点为tests/test_double_check_runtime.py第119行，断言fund_flow_output_available。
- 根因：market_all fixture固定data_date=2026-12-22，而U13公开输出通过pool.publish按Runner当前上海日期写为2026-12-23；U19按设计拒绝消费日期不一致的资金输出。业务日期保护正确。
- 修复：U19正向资金匹配和无U13输出两套fixture均使用core.clock.today_str()生成market_all.data_date；未改U19同日校验、资金匹配逻辑或U13输出契约。
- 验收：fact-lineage Run 51123365541/51123382158 success；U19同日资金输出匹配测试通过。
- 预防：所有联合CLI fixture必须让共享market_all与同轮pool.publish输出使用同一测试日期；若要验证stale路径，应单独构造前一日输出，不应让正常正向测试隐含日期错配。


### E-84 U23每日复盘fixture只固定review日期、未固定pool.publish日期（已修正测试）

- 现象：修复U19同日资金输出fixture后，CI继续进入U23日复盘测试，今日推荐增量和风险重叠统计为0，预期为3条推荐。
- 证据：Run 51122518459 / Job 157871608462；test_u23_summarizes_daily_history_and_risk_overlap_without_private_db_access断言失败，total_recommend实际0、预期3。
- 根因：测试只patch了units.u23_daily_review.today_str为2026-12-22，但core.pool模块已单独导入today_str；pool.publish仍使用Runner真实日期2026-12-23，U23按日期分组时将这些输出排除。
- 修复：两个U23测试场景都同时patch pool.today_str为同一个固定日期；不改U23业务筛选逻辑、生产日期或共享池契约。
- 验收：fact-lineage Run 51123365541/51123382158 success；U23每日复盘测试通过。
- 预防：凡测试patch某模块导入的时钟函数，检查所有生产者/消费者模块是否各自持有独立导入别名；需要同日发布时必须同时固定pool.publish的时钟。


### E-85 U06多单元上下文fixture未固定共享池publisher日期（已修正测试）

- 现象：U23时钟夹具修复后，CI继续执行U06联合上下文测试，U10/U11/U13输出被标记为stale，4个测试断言期望matched/matched_top_only失败。
- 证据：Run 51122976313 / Job 157873232953；test_demon_theme_integration.py中U10/U11/U13匹配状态均失败。
- 根因：测试market_all事实日期固定为2026-12-22，但pool.publish默认使用Runner当前日期2026-12-23；该文件没有像U23测试那样patch pool.today_str。U12特定历史快照测试已有单独patch，保留其前一日/多日前语义。
- 修复：在run_u06共享fixture上下文中固定pool.today_str为2026-12-22；嵌套的U12 prior snapshot仍可覆盖为2026-12-18。未改U06跨单元新鲜度校验、评分或生产共享池日期。
- 验收：fact-lineage Run 51123365541/51123382158 success；U06跨单元主题/公告/资金证据匹配测试通过。
- 预防：多单元集成fixture必须统一market_all事实日期和所有pool.publish日期；若有历史快照测试，显式保留其日期偏移并单独断言。


### E-80至E-85最终验证回执（2026-12-23）

- fact-lineage Run 51123365541（push）和51123382158（PR）均completed/success，代码/测试SHA=706ca56a4eb2b736f43811f4fd3754c1382d5d23。
- 28组测试合计119项通过；compile touched units、import touched units、Run fact lineage and unit runtime tests全部成功。
- U13专项：test_fund_flow_runtime 3/3通过（含供应商估算增量、缺依赖不阻断代理），test_capital_flow_sources 12/12通过（含adapter_version、午夜ISO日线日期和非午夜时间精度边界）（金额单位、THS/Eastmoney、日期精度、错配、过期、单源失败、私有轮换游标）。
- U09/U10/U19/U23/U06跨单元日期夹具修复全部通过；业务same-date/freshness校验未修改。E-81语法修复后的compile/import成功。
- 以上只证明fixture和单元/集成测试通过；不证明真实THS/Eastmoney接口可用或可信。all-market Run 51123739414及adapter_version基线Run 51125259195均已completed/success，均为真实行情事实+test隔离模式，不代表生产schedule或供应商源验证。


### U13全市场隔离Runner最终回执（2026-12-23）

- all-market-live-test Run 51123739414 / Job 157875895976 completed/success，checkout SHA=0965778c30d7563150a90a064387ee85db5616b4。
- 26个公开单元全部被识别：24 success、2职责/时段skipped、0 failed；U08私有持仓路径排除。
- U13 v2.1.0 success，发布25条watch，minute_ok=10、minute_fail=0；vendor_flow.enabled=false、status=disabled_by_default、records=0，证明默认关闭时原代理路径保持运行，没有请求THS/Eastmoney。
- U09 1/3/6分钟窗各10条观察，source_unavailable=0、minute_fail=0；共享bar审计10/10标的唯一、5m 100条/30m 60条、malformed=[]。
- U14采集5,582行，56页，来源时间全部time_only（full_datetime=0、missing=0）；该数据精度边界保持不变。
- 隔离证明：production_state_dbs=[]、production_shared_outputs=[]。本Run为真实行情事实+test隔离模式，不是生产schedule运行，也不验证供应商资金源。

### U13 AkShare版本留痕补强（2026-12-23）

- optional依赖从旧参考版本更新为AkShare 1.20.88（PyPI发布于2026-12-21）；每条vendor evidence与coverage audit保存adapter_version。
- fact-lineage Run 51125341990（push）completed/success，SHA=23df1f48cb4ba3f4cdb94268f692bee4e098261f；28组、117项测试通过；test_capital_flow_sources 10/10，test_fund_flow_runtime 3/3。
- PR Run 51125364649 completed/success。
- THS即时接口曾出现13列/字段名漂移问题（AKShare issues #5130/#5777）；当前适配器按单源失败隔离，不能因此阻断原代理。
- all-market复验Run 51125259195在代码SHA bedcb7b54ba40cb175b94f544bb42e66d601088c completed/success；26公开单元24 success/2 skipped/0 failed，U13默认关闭供应商时代理路径正常。


### U13 adapter_version代码基线全市场隔离复验（2026-12-23）

- Run 51125259195 / Job 157881220086 completed/success，代码SHA=bedcb7b54ba40cb175b94f544bb42e66d601088c。
- 26个公开单元24 success、2职责/时段skipped、0 failed；U13 v2.1.0成功发布25条，minute_ok=10/minute_fail=0，vendor_flow默认关闭、records=0；新增adapter_version元数据不影响原代理路径。
- U09 1/3/6分钟窗各10条，5m/30m bar 100/60、10/10标的唯一；U14 5,582行、56页、来源时间time_only 5,582条。
- production_state_dbs=[]、production_shared_outputs=[]；未写生产库或生产共享输出，未请求THS/Eastmoney。

### E-86 一次性U13只读探测脚本从ci子目录启动时未加入仓库根路径（已修复并复探通过）

- 现象：新建u13-vendor-source-probe工作流成功安装AkShare 1.20.88，但运行probe脚本时ModuleNotFoundError: No module named 'core'，THS/Eastmoney请求尚未发起。
- 证据：Run 51126833667 / Job 157886753019；依赖安装step success，probe step failure，日志定位ci/probe_u13_vendor_source.py第12行import core.capital_flow。
- 根因：直接执行ci目录下脚本时，Python的sys.path[0]是脚本所在目录，不自动包含仓库根目录。
- 修复：脚本通过Path(__file__).resolve().parents[1]计算仓库根目录，并在导入core包前插入sys.path；不改运行时模块，不触发任何数据源请求。
- 验收：修复后Run 51127037325 / Job 157887453020 completed/success；AkShare 1.20.88安装成功，core导入成功，THS/Eastmoney各一次请求均完成，Artifact 17576557715已生成。
- 预防：仓库子目录脚本必须显式锚定repo root再导入项目包；首次失败时先核对运行目录/sys.path和日志，不把导入失败误判成数据源不可用。


### E-87 AkShare日线日期序列化为午夜ISO时间后被误判为full_datetime（已修正并真实源复探通过）

- 现象：首次只读探测Run 51127037325成功请求THS与Eastmoney，但Eastmoney的日线字段“日期”被AkShare DataFrame JSON序列化为2026-12-22T00:00:00，原解析器将其分类为full_datetime。
- 证据：Run 51127037325 / Job 157887453020；AkShare 1.20.88；THS排行5215行、600000匹配1条、金额字段1条有效；Eastmoney单标的请求成功、有效历史记录1条；Artifact u13-vendor-source-probe id=17576557715。
- 根因：AkShare把pandas日线日期列序列化成ISO午夜字符串，字符串形式带T00:00:00并不代表源端提供了真实时分秒。
- 修复：core/capital_flow.py对午夜时间值保守归类为trading_date，source_timestamp保持missing；新增fixture把2026-12-22T00:00:00作为日线日期回归测试。
- 另一个重要发现：同一标的600000，THS“净额”字段返回+142,000,000 CNY；Eastmoney“主力净流入-净额”返回-36,066,679 CNY。字段语义不同、方向相反，不得相加、平均或视为相互确认；两者均保持unverified。
- 验收：复探Run 51127684943 / Job 157889725333 completed/success；Eastmoney data_date=2026-12-22、source_timestamp=missing、source_time_precision=trading_date、status=source_date_present_uncompared；THS日期仍missing；Artifact 17577785021已生成。
- 预防：凡数据源字段语义为交易日期/日线日期，即使序列化为午夜ISO datetime，也不得升级为full_datetime；只有源端明确提供非午夜时间才可标full_datetime。必须保留原字段和原始值。


### U13日期精度修复后的全市场隔离Runner最终回执（2026-12-23）

- all-market-live-test Run 51127497594 / Job 157889080393 completed/success，运行时代码SHA=a55e332794a909e6cc481a0480fd7510881e3a0f。
- 26个公开单元24 success、2职责/时段skipped、0 failed；U08私有持仓排除。U13 v2.1.0发布25条watch，minute_ok=10/minute_fail=0，vendor_flow默认关闭；无生产库/生产共享输出写入。
- U09 1/3/6分钟窗各10条，shared bar 5m 100/30m 60、10/10标的唯一；U14 5,582行、56页。
- 日期精度修复后的fact-lineage Run 51127684969 completed/success，午夜ISO日期fixture通过；只读probe复探Run 51127684943 completed/success。

### U13日期精度修复后的最新CI与真实源探测回执（2026-12-23）

- fact-lineage Run 51128936970（push）和51128949072（PR）均completed/success，SHA=ade2d6dd36f5a349d8f2f744e45e72df5d137ad2；28组共119项通过，U13 source tests 12/12、U13 CLI tests 3/3。
- 真实只读探测Run 51127037325与修正后复探Run 51127684943均completed/success；AkShare 1.20.88，THS/Eastmoney各一次请求、retries=0、writes=[]。
- 修正后Eastmoney日线日期data_date=2026-12-22、source_timestamp=missing、source_time_precision=trading_date；THS来源日期missing。两供应商字段口径不同且方向相反，均保持unverified。
- all-market日期精度修复Run 51127497594 completed/success；26公开单元24 success、2 skipped、0 failed；U13 25条watch、10/10分钟请求成功；production_state_dbs=[]、production_shared_outputs=[]。


### E-88 U10重复采集覆盖事件首次可用时间（已修复，隔离CI通过）

- 现象：U10为同一公告事件生成稳定event_id/event_version，但每次重复采集都把available_at写成本轮observed_at，导致“首次可获得时间”被后续观察覆盖。
- 根因：事件规范化函数原先无历史输入，available_at直接等于当前采集时间；事件ID/版本虽稳定，但首次观察时间没有从U10自己的追加式事件历史回读。
- 修复：U10仅从自身events表读取历史event_records，以(symbol,event_id,event_version)为键恢复最早available_at；observed_at仍记录本轮采集。不同内容版本分别记录首次观察时间。历史回读失败时降级使用本轮观察时间，不阻断采集。
- 回归：测试覆盖重复观察保持首次时间、历史记录乱序时取最早时间、date-only精度、缺ID确定性回退；fact-lineage Run 51133236174 / Job 157909230211 completed/success，29组/125项测试通过。
- 边界：当前只验证事件列表的身份/时间语义，不代表公告正文已抓取或核验；全市场最新U10首次时间代码Runner仍以Run 51133224908最终回执为准。
- 预防：任何字段名含first/available/created/observed的时间都必须定义跨轮次语义；若字段声称“首次”，必须有历史回读或幂等持久化证据，不能每轮直接写now。


### E-89 U07将策略输出缺失/过期误判为确认遗漏（已修复）

- 现象：U07只要五策略输出里未出现某股票，就把omitted_by_others设为true；即使只有部分策略输出fresh、其他策略输出缺失或stale，也会给出“被五套策略遗漏”的结论。
- 根因：代码把“未观察到候选”与“已完整检查五套当日策略输出且没有候选”混为一谈，遗漏结论没有受策略输出覆盖率约束。
- 修复：只有U01/U02/U03/U04/U06五套输出全部存在且data_date与market_all一致时，才设置omitted_by_others=true；任一缺失/过期时标记null与unknown_incomplete_strategy_output_coverage，仍保留研究样本。实际被任一策略观察到时仍为false。
- 影响范围：U07跨日复盘只消费已确认遗漏；coverage新增unknown计数与完整性状态。U07 rule_version升至v2.1.1；不改策略评分/阈值、不改其他策略。
- 首次CI Run 51133871980 / Job 157911443273失败，日志明确为旧测试仍断言部分策略覆盖时true；更新测试口径后Run 51133886117 / Job 157911494135 success，29组/126项测试通过。
- 预防：所有“全量未命中/漏选”结论必须先证明比较集合完整且同一业务日期；覆盖不完整时保留unknown，不把数据缺口转成业务结论。


### E-90 U09为无分钟基线的research-only观察重复请求前瞻回标（已修复）

- 现象：U09在无新候选时回看历史watch记录，会把早期research-only观察也加入待回标名单；这类记录没有intraday.last_time/last_price基线，无法形成可计算的next-1/3/6-bar路径，却会重复请求分钟源。
- 根因：_pending_forward_symbols只按同data_date、非当前run去重，未检查历史观察是否具备前瞻标签所需的基线。
- 修复：仅保留t_eligibility非not_eligible_yet且具有intraday.last_time与last_price的观察；缺基线样本继续留在research watch，不触发无效分钟请求。U09 rule_version提升为v2.1.1。
- 回归：fact-lineage Run 51134477435 / Job 157913600797 completed/success，29组/127项测试通过；新增测试覆盖research-only排除、无基线排除、eligible基线保留。
- 全市场复验：Run 51134496986 / Job 157913665010，精确SHA cebc7df20ef14fd73c7a8337859d001a2f6a0129 completed/success；26公开单元24 success/2 skipped/0 failed；U09 1/3/6窗口各10条observed，minute_fail=0，bar audit 10/10通过。forward_label_events=0因隔离库无成熟前序样本，不作失败解释。
- 边界：该修复减少无效请求，不代表真实跨运行标签已成熟；实际next-1/3/6路径仍需持续盘中观察。


### E-91 U12独立公告观察箱的股票名称映射错误（已修复）

- 现象：新增announcement_watch后，U12在真实market_all payload为list时调用rows.get(symbol)，触发AttributeError，单元回执failed。
- 根因：为关联事件展示公司名称时，把行情行列表误当成symbol->row字典；原U12风险扫描仍按list遍历，错误只出现在新增观察箱的名称映射。
- 修复：建立row_by_symbol索引，仅用于事件观察箱名称回填；没有匹配行时回退显示股票代码，不影响原风险扫描。
- 测试夹具问题：首次回归把“正常样本”第二条股权公告放在第一只股票的bulletins数组下，导致两个事件只对应一个symbol；已改为分别放在sh600001和sz000002的独立symbol对象中。
- 验证：fact-lineage Run 51136431050 / Job 157920420721 completed/success，29组/128项测试通过；覆盖已触发风险与未触发快照风险但存在公告线索两种情况，并核验名称与unverified_listing。
- 全市场隔离Runner Run 51136258324针对修复后的U12代码仍在执行；未用旧失败回执或fixture代替真实行情验收。

- 全市场复验回执：Run 51136258324 / Job 157919821288，精确SHA 5ddea2cb5afe7e62a8b07ac4aa213ed725505389 completed/success；26公开单元24 success/2 skipped/0 failed；U12 v2.0.2 flagged 60/5582、同日U10上下文matched、announcement_watch 5个股票/7条事件；生产库与生产共享输出均为空。该回执验证代码运行和隔离输出，不代表7条线索正文已核验。


### E-92 U12自定义announcement_watch箱未进入UnitStore持久化（已修复）

- 现象：U12 v2.0.2的共享池payload含announcement_watch，但本地receipt.written未出现announcement_watch，UnitBase.report也无法回读该箱。
- 根因：core/store.py的BOXES只接受标准box（raw/candidate/watch/recommend/exit/risk/failed/history等）；自定义announcement_watch作为boxes key会被record_finding拒绝并跳过。
- 修复：本地持久化改用标准watch箱；公开共享池仍保留announcement_watch字段。UnitBase.report原生支持watch，无需扩展全局存储枚举。
- 回归：fact-lineage Run 51138906083 / Job 157929044677 completed/success，29组/128项测试通过；receipt.written.watch=2，重新实例化test-mode单元后report.watch=2。
- U12 rule_version提升至v2.0.3。全市场隔离Runner Run 51138750983仍在执行，待真实数据下回读本地watch持久化数量；此前v2.0.2共享池发布回执不替代本地落库验证。
