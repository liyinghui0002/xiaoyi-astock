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


## 六、2026-12-23 全单元独立整改审计风险登记

- **E-38（能力/验证风险，不是已确认生产故障）**：U23回放日期锚点、U24/U26未来收益对齐、U22/U27输出日期过滤、U18/U20/U21实时分钟源与回放语义存在需整改/验证的风险。具体证据和逐单元方案见 `docs/self_learning/2026-12-23-independent-unit-optimization-roadmap.md`。
- **治理规则**：历史评估必须按pick_date/as_of精确对齐交易日；禁止用K线数组尾部近似位置推算推荐后收益。没有精确行情时标pending/UNKNOWN，不输出准确收益/胜率。
- **治理规则**：盘后同日复盘与历史回放不是一回事；只有目标历史时间戳、点时快照和消费回执齐全时才可称point-in-time replay。
- **治理规则**：U22/U27必须按目标data_date筛选并披露缺失/过期单元；不得把latest文件存在等同目标日期输出存在。
- **治理规则**：逐单元修复前先回读该单元代码、相关测试、错误和成功案例；最小差异；独立test库；回读验证；同步更新README/PROGRESS/blueprint/ERRORS。
- **当前状态**：已完成审计登记与路线图，尚未完成对应代码修复；不得将风险登记描述为已经修复。


### E-39：U23历史回放仍使用系统当前日期

- **现象**：U23读取ReplayContext注入的历史输出，但`day=today_str()`仍使用运行机器当前日期，导致历史as_of回放筛选不到目标日期记录。
- **根因**：业务日期未从ReplayContext注入，消费者日期与点时输入边界脱节。
- **修复**：回放模式改用`replay.as_of[:10]`；普通运行保持today_str。
- **回归测试**：新增`tests/test_u23_daily_review_asof.py`，同时注入目标日和未来日输出。
- **状态**：代码和测试已写入整改分支，CI尚待回执；未合并main。


- **E-39状态更新**：U23日期锚点修复已通过Actions run `51158123367` / Job `157995951884`，7/7测试通过；完整ReplayContext端到端测试待其基础设施进入同一代码基线后补做。

### E-40：测试错误引用未进入基线的ReplayContext模块

- **现象**：首次U23测试CI run `51157841006` 在导入阶段失败：`ModuleNotFoundError: No module named 'core.replay'`。
- **根因**：本轮整改分支以main SHA `701c5c32` 为基线；ReplayContext属于仍在独立PR #33中的后续研究分支能力，并未存在于main。测试错误地假设并行PR能力已进入当前分支。
- **处理**：不复制/引入整套未合并ReplayContext，也不把PR #33并行改动混入本PR；将U23测试改为直接注入ReplayStub.as_of并mock公共输出读取，先验证单元自己的日期锚点逻辑。
- **验证**：修正后Actions run `51158123367` / Job `157995951884` SUCCESS，7/7通过。
- **预防规则**：测试/改造前先核对当前分支基线中的模块和依赖；并行PR未合并的能力不能假定存在。若只验证单元逻辑，使用最小接口stub；若需要端到端验证，必须明确采用stacked PR及其base，不得无意复制另一分支实现。


### E-41：U24前向收益测试未显式设置horizon

- **现象**：首次U24测试断言推荐后2个交易日结束日为2024-01-03，实际为2024-01-04。
- **根因**：单元默认`horizon_days=3`，测试样本按2日窗口编写却未覆盖默认参数；计算器按默认3日正确返回。
- **处理**：测试显式注入`horizon_days=2`，不改正确的计算器逻辑。
- **预防**：测试fixture必须显式固定所有影响结果的业务参数；不要为了通过测试而放宽生产逻辑。

### E-42：U26待验证案例可能丢失后续复核机会

- **发现**：原U26将pending key也视为done，且只从共享池最近输出历史重新取样；pending一旦写入就不会随新交易日重试，或在原输出超出历史读取窗口后无法恢复。
- **处理**：U26私有案例库保存最新pending状态并在后续运行独立重试；原上游输出即使不可用，pending仍由本单元私有历史驱动；无新数据时不重复追加相同pending快照。
- **隔离修复**：`mode=test`使用`cases.test.jsonl`，不再写生产`cases.jsonl`。
- **验证**：Actions run `51160881838` 24/24通过，覆盖pending升级、无上游历史仍可重试、无新bar不重复追加和测试文件隔离。

### E-43：U27简报可能混入其他交易日latest并污染生产报告目录

- **发现**：原U27汇总所有latest输出，不核对data_date；test模式也写入生产reports目录。
- **处理**：按目标日过滤，列出missing/stale单元；test模式写reports/test；U08仍排除。
- **验证**：Actions run `51160881838` 24/24通过，覆盖过期输出排除、空池coverage和测试目录隔离。

### E-44：U22归档latest快照不等于目标日归档

- **发现**：原U22不核对outputs/facts的目标日期，且只保存输出摘要，不能完整重建当时公开结论。
- **处理**：按目标日期筛选；过期输出列stale并排除；U22私有归档文件追加保存当日公开payload完整快照；test模式使用archive_test；显式排除U08私有持仓。即使facts缺失也继续归档已有公开输出。
- **验证**：Actions run `51160881838` 24/24通过，覆盖目标日筛选、完整payload留存、过期输出排除和U08排除。

### E-45：U22归档测试fixture使用了当前机器日期

- **现象**：U22“缺facts但仍归档当日outputs”测试返回insufficient_data而不是partial。
- **根因**：测试注入2024-08-23 outputs，却未注入today_str；代码按当前runner日期2026-12-23正确判定这些outputs不是目标日。
- **处理**：测试固定today_str为2024-08-23；不改变生产日期规则。
- **预防**：日期相关测试必须显式注入as_of或固定时钟，不依赖runner真实日期。

### E-46：U18把所有非盘中时段统称replay，可能读取错误日期分钟数据

- **发现**：原U18在盘后/非交易日也调用当前分钟接口，并将其统一标成replay；同时market_all缺失会直接阻断实时快照路径。
- **处理**：区分historical_replay、same_day_afterhours_replay、live_intraday、live_intraday_stale_baseline、live_intraday_no_baseline、stale_or_nontrading；历史分钟按as_of时分截断；非交易日/过期事实不调用当前分钟源；无market_all基准仍可运行实时快照并把delta标UNKNOWN/partial。
- **验证**：Actions run `51160881838` 24/24通过，覆盖历史截断、无基准降级和非交易日不请求分钟源。


### E-47：U07回归测试patch了不存在的模块路径

- **现象**：首次U07测试在mock阶段失败，模块没有`units.u07_omission_scan.pool`属性。
- **根因**：U07在函数内部`from core.pool import read_all_outputs`，并未在模块顶层导入pool；测试mock路径与实际依赖位置不一致。
- **处理**：改为patch实际函数来源`core.pool.read_all_outputs`。
- **验证**：Actions run `51162507332` SUCCESS，37/37测试通过。
- **预防**：写测试前先检查被测函数实际import位置；不要根据其他单元的import习惯推测mock路径。

### E-48：U13多周期资金窗口测试把盘后发布数据放进盘中as_of

- **现象**：U13测试期望3日窗口完整，实际只剩2条有效记录；另一个测试没有输出watch。
- **根因**：第一项测试将2024-08-23当日15:00发布的资金流记录放入10:00的as_of截面，正确被helper排除；第二项测试的目标行情日期与runner today不一致。
- **处理**：资金窗口改用as_of之前已完整发布的三个历史交易日（2024-08-20至22）；第二项测试固定today_str为2024-08-23。生产时间边界逻辑不放宽。
- **验证**：Actions run `51164076768` / Job `158016615346` SUCCESS，55/55通过。
- **预防**：日线资金流通常在收盘后可得；盘中as_of不得包含当日收盘后数据。日期相关测试必须注入时钟/as_of。

### E-49：U11/U12/U13消费者接口已建但生产事实源尚未连接

- **风险边界**：`public_narratives`、`company_profiles`、`company_relations`、`fund_flow_daily`目前仅完成消费者契约与点时校验，不代表已接入公开社交平台、公司档案或资金流生产源。
- **规则**：缺事实源必须显示missing/partial/UNKNOWN；不得用板块涨幅替代社媒传播、不得用概念标签替代公司业务、不得用成交额/VWAP替代净资金流。
- **验证边界**：合成fixture测试只证明消费者时间边界和分层逻辑，不证明生产数据采集能力或历史预测有效性。


### E-50：单个单元/单个细节深挖导致全局整改停滞

- **现象**：局部优化不断追加字段、测试、样本与边界处理，挤占其他小单元基础整改和整体同步测试时间。
- **根因**：没有给单点深挖设时间盒，也没有将非阻断问题明确降级为可追踪待办。
- **纠偏规则**：先确保U01-U27正式单元各自基础独立闭环；单点达到当前可测试阶段后暂停扩展。未完成细节按P0/P1/P2记录影响、证据、依赖、下一路线，继续并行推进其他单元。全体基础整改完成后，统一向用户报告细化选项及重要性，由用户决定。
- **防回归**：每次推进前先看全局矩阵；除阻断级缺陷/数据安全/未来数据泄漏外，不因一个局部非阻断问题暂停整体主线。


### E-51：正式单元数量与研究单元U28口径冲突

- **现象**：README/PROGRESS/registry定义正式单元为27个（U01-U27），本轮整改路线图却将U28预布局研究版计入28个正式单元。
- **根因**：把独立研究PR #33的U28研究代码/测试误当成当前主仓库已注册单元；registry.py的UNITS/PLANNED并无U28。
- **纠正**：正式统计以当前分支registry.py的UNITS/PLANNED及units目录为准：27个。U28单独列研究状态，不计入正式单元完成率、不进入生产调度。
- **预防**：每次全局统计先对比README、registry、units目录、blueprint和PR分支，统计代码存在、注册、运行、CI和生产接入分别计数。

### E-52：PR #35当前HEAD的CI失败被旧成功回执覆盖

- **现象**：旧run 51165219427为SUCCESS 63/63，但当前HEAD 999cb24对应run 51175274394失败。
- **根因**：汇报引用了较早commit的CI结果，没有先按HEAD SHA查最新Actions。
- **失败证据**：run 51175274394 / job 158055316750，tests/test_pre_layout_signal.py导入时SyntaxError；该测试引用的U28实现不在27单元基线。
- **处理**：在PR #35分支隔离该研究测试为明确skip占位，等待新CI回执；U28原研究PR保持独立，不复制其实现、不擅自合并。
- **预防**：任何CI结论必须同时记录run_id、head_sha、job结论；当前HEAD无成功CI时不得称分支全绿。

### E-53：U08私有持仓损坏文件被误判为无持仓

- **现象**：原_load_positions把JSON解析失败、非数组结构统一返回空列表，容易把“数据损坏”误报成“用户没有持仓”。
- **处理**：当前PR分支改为区分文件不存在（合法空持仓）与文件损坏/结构畸形/数量范围错误（partial并给出修复提示）；不读取其他单元私有数据、不发布持仓明细。
- **验证**：新增独立测试覆盖缺文件、JSON损坏和可卖数量大于持仓数量；等待本轮CI。


### E-54：U25历史月度统计未按as_of截断且首次修复漏取params

- **现象**：U25读取共享池outputs历史时可能把目标as_of之后的月份计入历史评估；首版修复在analyze中引用未定义的p，CI测试暴露NameError。
- **根因**：U25原统计默认遍历全部历史记录，没有明确历史截止日；修复时未先从ctx读取params。
- **处理**：当前分支改为从ctx.params读取可选as_of（未指定时使用上海时区today），仅统计data_date<=as_of的输出，并在coverage回执中记录as_of与截断规则。
- **验证**：新增U25未来月份排除测试；首次CI run 51179965277失败暴露NameError，已修正并等待后续CI回执。
- **预防**：修改分析函数必须检查ctx契约，新增as_of逻辑同时覆盖有/无参数两种路径。

- **E-54状态更新**：修正ctx.params读取后，run `51180058845` / Job `158071919389` SUCCESS，68项测试67通过、1项U28研究测试skip；U25未来月份排除测试通过。


### E-55：第二批并行回归测试暴露U17发布字段假设与U19测试前置条件

- **U17现象**：缺少竞价实时报价时已保留quote_missing待观察项，但publish.gaps仍无条件读取gap_pct，导致KeyError。
- **U17处理**：publish.gaps仅包含有效gap_pct记录；缺失报价另列missing_quotes，不伪造竞价幅度。
- **U19测试现象**：测试使用空market_all payload，按代码契约会提前返回insufficient_data，无法覆盖“快照存在但某目标股票缺失”的场景。
- **U19处理**：将测试fixture调整为包含其他股票的非空目标日快照，确保验证目标股缺失时pending保留逻辑。
- **验证**：run 51180303772暴露上述问题；修复后run 51180591293等待最终回执。

- **E-55状态更新**：run `51180591293` / Job `158073815065` SUCCESS，73项测试72通过、1项U28研究测试skip；U17缺竞价报价发布、U19目标股缺行情保留pending、U09/U15/U16新逻辑均通过对应回归。


- **E-24状态更新（2026-12-23）**：已出现真实schedule事件。run 51088593849完成U14/U22/U23/U26/U27五个单元success并成功回传状态/报告/回执；run 51088419018为隔离真实行情观察，26个公开可运行单元24 success、2 expected skipped，U08因私有持仓边界未上公共Runner；run 51123534306为schedule触发但单元组skipped。故“schedule=0/完全未触发”只代表早期观察窗口，当前状态改为“自动触发已验证，周期覆盖/漏跑补偿仍观察中”。


### E-56：注册表计划键与运行单元ID不一致

- **现象**：UNITS与PLANNED表面上均为27项，但U15/U16/U19/U20/U21/U22/U24/U26/U27的PLANNED键使用旧别名，不等于实现类真实unit_id。
- **根因**：统计只比较数量和编号，没有校验键集合；文档表格沿用旧命名，导致同数不同映射。
- **修复**：PLANNED键统一改为实际unit_id；新增注册契约测试，断言27项、U01-U27连续编号、UNITS与PLANNED键集合相同、每个模块文件存在。
- **防复发**：新增单元必须先进入运行注册表，再同步PLANNED与文档；CI契约测试失败即阻止该次代码验收，但不阻断其他独立任务推进。

### E-57：CI成功结果与当前分支HEAD错配

- **现象**：Run 51180591293为success，但Actions记录的tested SHA是8ff64be7eaa308035b72149fd23bebad5d937608；之后分支HEAD前进到947047c6cfaf5f1ad09c12a300bab17b7946d275。
- **根因**：进度文档引用run结论时没有同时记录并比较tested SHA与当前HEAD SHA。
- **修复/规则**：CI证据必须同时记录run_id、job_id、tested_sha、当前branch_head_sha、测试数和结论。SHA不相同只能写“该历史SHA通过”，不得写“当前HEAD通过”；任何后续提交都使旧的精确HEAD结论失效。


### E-58：注册表文档契约测试正则多重转义（已修复并验证）

- **现象**：注册表与文档同步修复后的首轮CI Run 51182990995 / Job 158082062190，77项测试中1项新增契约测试失败。
- **根因**：新增测试中的Python raw regex被多转义一层，导致匹配结果包含大量空字符串；注册表数量、映射和模块路径检查均通过。
- **修复**：将PROGRESS与路线图表格行正则改为单层转义，并保留精确U01-U27顺序断言。
- **验证要求**：以修复后新SHA的CI回执为准；不得把本次失败隐藏或将旧SHA测试结果沿用。

- **最终回执**：修复提交 `f0c4369c9a127cb0bf40054b4159e7aaf1871fc3` 对应Run 51183187888 / Job 158082726752 SUCCESS；77项测试，76 passed、1 skipped（仅U28研究占位）。四项注册表契约测试全部通过。


### E-53：U13资金窗口有消费者但缺少日级资金事实生产者（已接入双源）

- **现象**：U13具备3/5/10/20日资金窗口计算，但`fund_flow_daily`长期没有稳定生产者，窗口持续insufficient_data。
- **根因**：只建设点时消费契约和合成测试，未把日级资金源接入U13运行路径。
- **处理**：PR #40接入东方财富日级资金流优先源、新浪个股历史资金流回退源；每轮默认5只轮转、每只最多120条；记录实际provider、逐股成功/失败、游标和覆盖缺口。新浪历史主力净额按r0_net+r1_net计算，成交额缺失时净额窗口仍可算、成交额占比保持UNKNOWN。
- **真实探测**：Run 51216883637 / Job 158196959855，tested SHA 58be167917022d1bcb5b558a0c32ca5bec3e82c2；东方财富120行、新浪个股历史资金流120行、新浪当日排行5行均成功。
- **边界**：两家供应商均为订单规模分类估算，不代表真实主力账户；新浪榜单不进入历史窗口；北交所映射不猜。
- **防复发**：缺日保持insufficient_data；不以成交额/VWAP/价格涨跌补0或补净额；历史Replay不调用实时数据源。

### E-54：U14全市场快照成功但个股日线历史没有形成供给闭环（已接入滚动采集）

- **现象**：U14可采集全市场快照、指数和板块，但没有按股票保存可回放日线历史。
- **根因**：已有`sina_kline`适配器，但U14缺少历史调用、轮转进度、覆盖索引和缺失对象账本。
- **处理**：PR #40新增每轮5只优先+10只轮转、每股最多120根；按`market_kline_daily_<symbol>`独立事实存储，`market_kline_daily`轻量索引，`market_history_gaps`记录未覆盖/失败。
- **真实探测**：Run 51216883637 / Job 158196959855，tested SHA 58be167917022d1bcb5b558a0c32ca5bec3e82c2；新浪日线接口返回120条。
- **边界**：当前全市场历史仍滚动部分覆盖；公开历史回补不等于系统历史时点已知；当日15:05前不收录未完成日线。
- **防复发**：全市场快照覆盖不得推导为日线历史全覆盖；必须分别报告快照覆盖、日线覆盖、历史长度、缺口与源时间精度。



### E-55：资金流双源的字段口径与网络可用性波动

- **现象**：东方财富历史资金流接口在不同Runner尝试中出现短时FetchError/字段缺失；新浪历史资金流HTTPS也曾间歇超时。
- **排查与修复**：真实Runner确认东方财富f64为成交额字段、f65保留为额外字段；U13使用东方财富优先、新浪历史回退。新浪历史接口增加HTTP优先、HTTPS回退；两路失败时保留逐股失败原因，不清空旧数据、不填0。
- **验证**：Run 51216883637 / Job 158196959855 / SHA 58be167917022d1bcb5b558a0c32ca5bec3e82c2，东方财富日级资金流120行、新浪个股历史资金流120行、新浪排行5行均成功；Sina K线120行。
- **防复发**：源字段必须按实际API字段位置映射并有模拟测试；供应商探针与代码测试分开记录；短时不可用不能被描述成永久不可用，也不能据一次成功宣称长期稳定。


### E-56：文档一致性测试把语义要求写成过窄的固定措辞

- **现象**：首轮文档契约测试要求蓝图出现字面字符串“不设置全局门禁”，但蓝图原文为“不引入中央调度或全局启动门禁”，语义一致但字面不同。
- **根因**：测试断言绑定了单一措辞，没有按同义表达验证规则是否存在。
- **处理**：断言改为检查蓝图实际的“全局启动门禁”及“不得阻断其他单元”两项约束；未改动业务运行逻辑。
- **验证**：最终Run 51217644293 / Job 158199514069，tested SHA c972dbea235a016b5ec8bf1bd4cd30691ae104e3，95项测试94通过、1项研究占位skip。
