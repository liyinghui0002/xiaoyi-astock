# 2026-12-25 Issue #74 二次复核与并行维修记录

## 审计边界与基准
- 仓库：`liyinghui0002/xiaoyi-astock`；生产基准分支：`main`。
- 复核时间：2026-12-25 07:59–08:05 Asia/Shanghai。
- main HEAD：`9e456c458e20e2417fabc6244d5cd32302fb9c8e`；runtime-data HEAD：`580478ba518fcfcd58912670f5025d20549915bc`。
- 依据：豆包上传的 `xiaoyi_astock_readonly_recheck_20261225.md`、GitHub Issue #74、当前 main/runtime-data refs、PR 元数据/比较结果/Review 列表/Actions 回执。
- 本轮已将 Issue #74 指派给仓库所有者账号 `liyinghui0002`；指派回读成功。
- 本文将文档、分支、CI、合并和生产验收分层记录；不把候选分支或旧 Run 结果冒充 main 生产能力。

## 最新基线回读
- `main` 仍为 `9e456c458e20e2417fabc6244d5cd32302fb9c8e`（2026-12-24 20:21:47Z）。
- `runtime-data` 仍为 `580478ba518fcfcd58912670f5025d20549915bc`（2026-12-24 20:19:07Z）。
- 本轮回读确认 PR #73/#62/#63/#70/#69/#71 均仍 Open、未合并；其 base SHA 均为旧 main `7b2f7ab75f738eb579b4a881b3fdb80794db387e`，相对当前 main 均为 diverged，当前 API mergeable=false。
- PR #73 最新 HEAD 为 `088561c4b8b65c7398cd19c1947c9a0d3d258693`，相对当前 main 27 ahead / 7 behind；Review 列表为空。PR #62 为20 ahead/7 behind；#63 为35 ahead/7 behind；#70 为25 ahead/7 behind。#69/#71 也仍基于旧 base，且没有独立 APPROVE。
- PR #73 的 exact-head run 列表能回读到 Run `51588690174`（U28 pre-layout research tests，success），但这不是 #73 的独立全量 CI/生产回执；PR 正文记录的 68 tests success 对应历史精确 SHA，不得替代当前 HEAD 的重新验证。
- 当前 #73/#62/#63/#70/#69/#71 均无独立 APPROVE；PR #63 有 COMMENTED，不等于批准。
- 由于分支落后且 diverged，不能直接合并；应先基于当前 main 做逐文件差异/冲突协调，保留 main 新提交，重新跑精确 HEAD CI，再等待独立 Review。不得用 force-push 覆盖已有提交。

## D1–D9 状态（以当前 main 为准）
| 项 | 当前判定 | 下一步 |
|---|---|---|
| D1 坏 JSON/空响应隔离 | main 未闭合；修复候选在 #73 | 先追平 main，复核异常归一化和 schema 测试，再做精确 HEAD CI |
| D2 afterhours 新鲜度验收 | main 契约未闭合；#73 候选 | 验证 U22/U23/U26/U27 同日 success、U27 简报非空及安全路径 |
| D3 U26 案例跨 workflow 持久化 | main 未闭合；#62 候选 | 先核验快照白名单/restore 路径，再验证 cases.jsonl 跨 workflow 回读 |
| D4 U13 VWAP 异常值护栏 | main 未闭合；#63 候选 | 追平后验证单位、分母、缺字段、离群值处理和负例 |
| D5 在途能力 main 闭环 | 未闭合 | 依赖顺序：#73 → #62 → #63 → #70 → #69；随后 #64/#65/#66；#71 独立评估 |
| D6 重复/陈旧 PR | 未闭合 | 建立保留/替代/重复映射；未经 Review/批准不关闭旧 PR |
| D7 事实血缘/回执结构 | main 未闭合；#70 候选 | 先核验 fact_id/version/consumed_fact_ids，再叠只读治理摘要 #69 |
| D8 U28 宽基事件为 0 | 暂按 warming_up/insufficient_history，不判失败 | 继续积累 20 个交易日基线；窗口不足时保留明确状态 |
| D9 时区文档 | main 文档待统一 | 后续新增文档统一 Asia/Shanghai；历史记录保留原始时间并注明原时区，不静默改写 |

## N1–N6 新发现与治理路线
- N1：进度必须分层为 docs_only / branch_candidate / ci_pass / production_receipt / merged_main / closed；每项绑定 SHA、Run、Job 和回读证据。
- N2：U27 对每个输入标注 published_at/data_date/fact_date；旧输入显式 stale_input，不与当日新鲜结论等强度混排。
- N3：CI/生产回执保留最近 7–14 个交易日（建议值，待实现评估），并记录 group/mode/run_id/unit status/coverage/fact_date/error/consumed facts。
- N4：周度任务只在周五 15:40 Asia/Shanghai 后判断是否逾期；月度 U25 仅在月初窗口验收。
- N5：PR 依赖按 D5 顺序整理；先解决共同旧父线，不在冲突未明时批量合并。
- N6：治理报告必须分别记录 workflow head_sha、job 实际 checkout SHA、运行单元代码 SHA。

## 中央治理深化边界
G1 调度/单元清单、G2 回执 liveness、G3 事实血缘与质量、G4 学习/变更/通知状态仅作为只读协调观测层。不得覆盖单元独立评分、不得中央推荐/否决/门禁；生产者失败不得阻断无依赖单元；不自动改策略、权重、cron、真实持仓；通知 outbox 默认关闭，未经 Owner 批准不配置 Secret 或发送真实通知；不读取 U08 私有持仓。

## 执行/等待/下一检查点
1. 已完成：Issue #74 指派回读。
2. 已完成：main/runtime-data refs 与重点 PR 元数据、比较结果、Review 列表回读。
3. 待执行：将 #73/#62/#63/#70 等候选逐个安全追平当前 main，先做无冲突/低风险独立项；不能因一个 PR 等待 Review 阻塞其他独立项。
4. 待执行：针对当前精确 HEAD 重新运行/读取 Actions，并逐个记录 checkout SHA。
5. 待执行：生产回执只在实际 schedule/dispatch 运行后验收；CI success 不等于生产验收。
6. 本轮未合并 PR、未改生产代码/策略/cron/Secret、未启用通知、未访问 U08 私有数据。


## 2026-12-25 并行维修回执补充（当前main刷新分支）

| 新PR | 对应能力 | 精确代码/测试HEAD | Actions回执 | 当前状态 |
|---|---|---|---|---|
| #76 | D1/D2：JSON异常隔离、afterhours新鲜输出验收 | `7f89ad640631d480274bc2676423b7eddbd91fb2` | Run `51691205903` / Job `159789806734`，70 tests SUCCESS | Review/生产回执待验 |
| #77 | D3：U26 cases.jsonl快照持久化；OPS-RECEIPT-001严格布尔回执 | `2f7361fce0a5b0206c4eda4ddf13466f59a6968f` | Run `51691083108` / Job `159789402749`，60 tests SUCCESS | Review/生产cases.jsonl恢复待验 |
| #78 | D4：U13/U14资金事实、VWAP proxy_outlier | `5b0f2a6ca190d4fb34030b85a09c9a21dd68bf81` | Run `51691642217` / Job `159791241585`，75 tests SUCCESS | Review/生产覆盖待验 |
| #79 | D7/G3：fact_id/version/consumed_facts/error_frame | `87ae96cdb76c0111391cb10bd0e9538d59a1c623` | Run `51691876791` / Job `159792021157`，60 tests SUCCESS | Review/生产血缘回执待验 |

- 四个新PR均以当前main `9e456c458e20e2417fabc6244d5cd32302fb9c8e`为共同基准；最新compare分别为16/14/15/11 ahead、0 behind，GitHub mergeable均为true；均Open、未合并，Review列表为空。
- #77首轮CI失败7项，根因为已有main文件未被覆盖；已修复并保留失败记录，第二轮60/60通过。不得删除失败证据。
- 旧#73/#62/#71/#63/#70继续保留为历史候选并已追加迁移说明；未关闭。#31/#4/#59等重复/旧父线仍待Owner统一处置。
- #64/#65/#66/#69仍依赖旧父线，已在各自PR留言标明新依赖，待#77/#78/#79 Review/集成后再刷新，不让旧分支覆盖新实现。
- 本次所有新PR均未合并；没有真实afterhours、U26 cases.jsonl跨workflow恢复、供应商生产覆盖或事实血缘生产验收。
- 当前没有可用的独立Reviewer/第二模型审批回执；不得把作者自检或CI成功写成独立批准。


### 当前集成路线修订（替代本报告前段的旧PR依赖编号）
- #75：只读复核报告/项目概览/PROGRESS文档PR，docs-only。
- #76：P0坏JSON隔离 + afterhours业务新鲜度验收。
- #77：U26 cases.jsonl快照持久化 + OPS-RECEIPT-001严格布尔回执。
- #78：U13/U14资金事实与VWAP护栏；workflow路径已包含#77的测试路径，保留P0 sources schema guards。
- #79：G3事实身份/消费血缘；run_group回执已包含#76 afterhours实现。
- 推荐集成顺序：#76 → #77 → #78 → #79；随后按依赖刷新#64（基于#78）、#65（基于#77+#78）、#66（基于#65+#78）、#69（基于#79）。
- 以上PR均Open/未合并、当前compare 0 behind、mergeable true；Review列表均为空。独立Review和Owner批准前不合并。


### D1–D9刷新后的当前状态（以新PR/CI回执为准）
| 项 | 最新状态 | 尚缺 |
|---|---|---|
| D1 坏JSON/空响应隔离 | #76 当前main候选，70 tests CI通过 | 独立Review、合并、生产源异常回执 |
| D2 afterhours新鲜度验收 | #76 同一候选，已加schema/符号链接路径护栏，70 tests通过 | 真实afterhours四单元当日输出与watchdog补跑回执 |
| D3 U26案例持久化 | #77 当前main候选，60 tests通过；OPS-RECEIPT-001严格布尔同步纳入 | 正式cases.jsonl生成、runtime-data保存与下一workflow恢复同一案例 |
| D4 U13/U14 | #78 当前main候选，75 tests通过 | 供应商长期可用性、单位确认、生产覆盖与历史数据边界 |
| D5 依赖闭环 | #76→#77→#78→#79候选顺序已整理 | 独立Review/集成后再刷新#64/#65/#66/#69 |
| D6 重复PR | 已识别#4/#62、#59/#67、#31/#70等旧/重复关系；已留言标注替代关系 | Owner确认后再关闭，不擅自关闭 |
| D7 事实血缘 | #79当前main候选，60 tests通过 | 生产facts与consumed_facts回执、跨单元追溯验收 |
| D8 U28宽基事件为0 | 继续按warming_up/insufficient_history | 满20个交易日基线后复核 |
| D9 时区 | 新增/更新文档统一Asia/Shanghai；README/PROGRESS入口已更新 | 等PR #75独立Review/合并，历史Asia/Taipei记录不静默改写 |



## 2026-12-25 10:08｜10:07 watchdog预约回执 + PR #78/#79精确日志复核

### 调度与runtime-data
- 已按main对应schedule head查询 `xiaoyi-scheduled-run` 的Actions schedule事件：可回读的今日schedule仍只有Run `51694664167`（08:32，北京时间），没有发现09:47或10:07附近新建的schedule/watchdog Run。针对10:07的查询结果为空；因此本轮没有可读取的10:07 Job/steps/logs，也没有业务组执行回执，不能写成watchdog已运行或已补跑。
- main HEAD仍为 `d144bfd71369099460d3bd0bdf15070fc773aac2`；runtime-data HEAD仍为 `769e6d55047dab81341ed9ae191dac752c446434`。runtime-data未出现新提交，当前仍不能确认12-25 premarket/intraday真实业务成功。此前08:32 Run的job success但group=watchdog、status=skipped、catchup_plan=[]、receipts=[]，仍只算watchdog流程正常跳过，不算业务组成功。
- 09:20–09:40 auction窗口已过，不补历史竞价；10:07未触发补跑不能据此认定premarket/intraday完成。后续只在真实run与业务receipt出现后再验收。

### PR精确HEAD CI / Review / 集成边界
| PR | 精确HEAD | Run / Job | 日志测试数 | HEAD CI | Review | 当前状态 |
|---|---|---|---:|---|---:|---|
| #76 | `43be029a4cede7e56a9150d7d17ce04092ae08c5` | `51703689385 / 159830903371` | 70 | success | 0 | Open、mergeable；D2补强缺口仍在 |
| #77 | `dbe3e475bd32db514bf8d680fb3da09e0ceb625b` | `51703701847 / 159830944349` | 60 | success | 0 | Open、mergeable；生产cases.jsonl跨workflow恢复未验收 |
| #78 | `2a5e4aa633797354c657537526df73f43b457615` | `51703713168 / 159830980524` | 75 | success | 0 | Open、mergeable；成交量单位契约待核实 |
| #79 | `145edcfb55a5dc599552933960114104d22264ff` | `51703724132 / 159831017319` | 60 | success | 0 | Open、mergeable；生产事实消费血缘未验收 |
- 四条PR base均为当前main `d144bfd71369099460d3bd0bdf15070fc773aac2`，均0 behind；CI日志的测试步骤明确输出 `Ran N tests ... OK`，不是只看run总状态。所有正式独立Review仍为0，均未合并。测试只证明候选分支精确HEAD。

### PR #76 afterhours防假绿复核
- 当前PR #76代码仍只检查四个receipt status=success、latest output的data_date为当日、U27 brief路径安全且文件非空。
- **尚未实现**：receipt.run_id与对应latest.json.run_id逐单元绑定；U27简报逐章节标注source unit、published_at、data_date、fact_date，并对陈旧输入输出stale_input/UNKNOWN。
- 因此09:48提出的独立意见仍未闭合；PR #79的run_group helper也带有相同旧逻辑，不应在后续集成时重复带入未补强版本。D2继续保持OPEN/待修订，不影响#77/#78/#79各自独立工作。

### 本轮动作与安全边界
- 仅读取Actions、Job steps/logs、PR差异/元数据/Review和runtime-data ref，并同步本分支文档；未手动dispatch、未重跑生产任务、未合并PR、未修改main/生产cron/策略/Secret/真实通知，未访问U08私有数据。


## 2026-12-25 10:50｜本轮并行接力复核增量

- 当前main仍为 `d144bfd71369099460d3bd0bdf15070fc773aac2`；runtime-data仍为 `769e6d55047dab81341ed9ae191dac752c446434`。Actions API按今日schedule过滤仅返回08:32 Run `51694664167`；截至10:50未见09:47、10:07、10:27、10:47新schedule/watchdog Run。08:32 workflow SUCCESS但业务watchdog=skipped、catchup_plan=[]、receipts=[]；runtime-data的U26目录仅有state.sqlite，无cases.jsonl。自然生产案例与后续workflow restore仍未发生/未证实。
- 当前PR HEAD已刷新：#76 `c847d8a4b94438cd47b0eca3c5c69cb68f91ac5b`（Run 51711497234 / Job 159856497044，76 tests）；#77 `de07c10dbdc2c383ae06f480295e3ef20762b045`（Run 51712033161 / Job 159858218475，65 tests）；#78 `ea131cb4a4fa04000ed53b6dc54ae28b0776daf1`（Run 51711762544 / Job 159857338518，76 tests）；#79 `e0dd55141580be47be028c90069684dd2e06f52e`（Run 51711502377 / Job 159856514160，76 tests）。四条Job steps均成功，日志分别为Ran 76/65/76/76 tests OK；均0 behind、mergeable=true、Open未合并、独立Review=0。
- 新增afterhours负例修复：#76分支提交 `76bd521760b07263cb664dace3291ede7bb54ff2` 加强guard，提交 `20f4fdd7afb2a8eb78c0b76989c7e73c0900d69e` 更新测试；#79分支提交 `cb0454ff58f82bfe8f70b9cff3efa0ba2c94e5b0` 与 `6b36572b648426717a3fdda620c78b197f9fe872` 同步同一规则。陈旧/未知章节仍可展示，但不能使afterhours验收返回fresh。#76新HEAD CI Run 51712241182已queued；#79新HEAD尚未发现精确HEAD CI，均登记WAITING_RECEIPT，不阻塞#77/#78工作。旧HEAD通过不代替新HEAD验证。
- #77：代码保证normal无新案例也touch生产cases.jsonl，test模式使用cases.test.jsonl；snapshot白名单只打包cases.jsonl，排除test文件。runtime-data当前U26目录仍无cases.jsonl；临时Git stage/restore测试不等于生产下一workflow真实恢复。
- #78：腾讯minute/query当前仅有sh600519单只单时点样本（2026-12-25 09:55:29，4576手、成交额698,464,089，换算VWAP约1526.36、价格偏差约0.09%）；仅支持该样本假设。科创板与深市样本、跨板块单位契约仍WAITING_RECEIPT，50% outlier/UNKNOWN护栏保留。
- 安全边界：不合并PR、不改生产策略/阈值/Cron/Secret、不启用真实通知、不访问U08私有持仓。所有CI与候选代码状态均不等于生产验收。


## 2026-12-25 10:51｜afterhours新HEAD测试夹具纠正

- 首轮补强CI失败（#76 Run 51712241182 / Job 159858898111；#79 Run 51712252181 / Job 159858935697），日志定位为测试夹具问题：默认fact_date设为UNKNOWN，正常fresh用例因此被guard拒绝；unknown负例漏定义brief变量。
- 已修正夹具：fresh正例默认当天fact_date + stale_input=false；unknown负例显式设置UNKNOWN并验证仍可展示但验收不fresh。
- #76新HEAD d4094c82531ef457602aba91d801db408a9edb4b / Run 51712435814 queued；#79新HEAD c449c1d513f4492f0da7aaf21f6bae8c2718e772 / Run 51712440025 queued。两个精确HEAD CI尚未完成，不提前宣称修复通过。
- 失败后已继续修正并排队新验证；无生产配置变更、无合并、无手动生产dispatch。


## 2026-12-25 10:52｜精确HEAD CI最终回执（修复后）

- 当前PR HEAD：#76 7512d8162fe582d03c0146405ab23674fba16069；#77 b1f91a8d94faafb4bcdc4dee8243328d5afa5585；#78 ea131cb4a4fa04000ed53b6dc54ae28b0776daf1；#79 712f8ad6b57808ecd01ce2634b910ff4feaaac42。
- 当前HEAD精确CI：#76 Run 51712453895 / Job 159859585698，76 tests OK；#77 Run 51712495191 / Job 159859715739，66 tests OK；#78 Run 51711762544 / Job 159857338518，76 tests OK；#79 Run 51712458518 / Job 159859600650，76 tests OK。各Job测试步骤及日志均回读，均Ran N tests / OK。
- 四条PR均0 behind、mergeable=true、Open/未合并、独立Review=0。#76/#79中间一次负例测试失败已记录，根因是测试夹具；修正后当前HEAD精确CI成功。
- #76/#79现要求U27各章节source manifest与source latest.json的published_at/data_date/fact_date/run_id逐项相等，stale_input与来源状态相符；stale/unknown可展示但不得令验收fresh。生产afterhours真实回执仍待自然运行。
- #77 runtime-data当前仍无cases.jsonl，仅有state.sqlite。normal无新案例物化空cases.jsonl、test文件隔离及快照白名单有候选CI/临时Git测试支持，但生产生成+后续workflow真实restore未闭合。
- #78单只茅台minute/query样本仅支持样本级手×100换算；科创板与深市样本、跨板块单位契约仍待。
- WAITING_RECEIPT：自然schedule/watchdog 11:07复查；U26真实cases.jsonl及后续restore待自然生产运行；#78跨板块样本待取得。等待不阻塞独立任务。


## 2026-12-25 17:28 +08｜自然运行与U26回执复核增量

- 当前main分支HEAD经GitHub branches API回读为 `d144bfd71369099460d3bd0bdf15070fc773aac2`；PR #75–#79的base_sha均为该提交，基线一致。此前README的 `ec060450...` 是文件blob SHA，不是commit SHA，已纠正口径。
- 自然schedule Run `51759454895` / Job `160010978744` 的真实日志显示：group=daily、mode=normal、phase=afterhours、trade_day=true；receipt仅含U03/U04/U05/U07/U10，均成功。该次不含U26，不能作为U26回执。
- 自然schedule Run `51761559724` / Job `160017743166` 为U28独立prelayout，业务receipt成功，runtime-data HEAD `930048a99ba263db0087b4a24e10429717968d7f`。U28状态已在前节记录；下一workflow restore仍待验证。
- runtime-data当前 `data/shared_pool/outputs/u26_learning/latest.json` 仍指向 `2026-12-24` / run_id `u26_learning-20261224224847-24fc85`；events.jsonl最后一条同为12-24。递归树确认U26目录只有state.sqlite，没有生产 `data/units/u26_learning/cases.jsonl`。
- U26状态：当日afterhours业务receipt未取得；生产cases文件及下一workflow restore未验收。预约17:47（Asia/Taipei）仍启用且尚未运行；预约不等于业务回执。下一自然检查点继续按U26合法afterhours schedule，不手动dispatch/rerun冒充自然运行。
- 本轮未修改生产调度/策略/Secret/权限/通知，未合并PR，未写生产runtime-data，未访问U08私有持仓。


## 2026-12-25 17:36 +08｜U13新浪资金源异常行隔离增量

- 继续审查小艺PR #78时发现新浪资金流排行/历史接口只验证顶层list，未验证每个元素为dict；异常元素会导致AttributeError穿透U13源级FetchError降级。
- 已在PR #78分支增加两处行级schema guard：`sina_moneyflow_rank_row_not_object`、`sina_moneyflow_history_row_not_object`，并新增两项非对象行回归测试。实现commit `9194663baaa6654e12ac9788a0201093b5fa8a7b`，测试HEAD `5a40cf67d7a5bc1a7cc4c8eeddabcbf7531c32a0`。Contents API回读确认写入；新HEAD尚无Actions Run，等待精确CI回执，不能沿用旧75 tests通过结论。
- PR #78仍Open/未合并；core/sources.py与#76共享，必须在整合时保留#76 P0 schema/JSON隔离修复，不并发合并。
- 自学习PR #152两个Job及#154一个Job最新HEAD CI均在Runner分配前失败：runner_id=0、runner_name空、steps=[]、日志BlobNotFound。分类为PRE_RUNNER_UNKNOWN/TESTS_NOT_RUN/ROOT_CAUSE_UNKNOWN，不归因代码测试失败；不重复空重试。
- U26 17:47（Asia/Taipei）自然回执预约仍待执行；此前已确认17:00 daily没有U26业务回执。预约未执行前不更新为完成。
- 未合并PR，未改生产调度/策略/Secret/权限/通知，未写生产runtime-data，未访问U08私有持仓。


## 2026-12-25 17:36 +08｜U13新浪异常行隔离精确CI验收

- PR #78独立审查发现新浪资金流排行/历史接口顶层list内若含非dict行，会因row.get/item.get抛出AttributeError，绕过U13源级FetchError降级。已增加两处行级schema guard及两项回归测试。
- 最新测试HEAD `5a40cf67d7a5bc1a7cc4c8eeddabcbf7531c32a0` 对应Run `51763777154` / Job `160024816121` SUCCESS；日志确认新增两项测试通过，全套78 tests / OK。该证据精确匹配HEAD。
- PR #78仍Open/未合并，独立Review与生产数据验收仍待完成；shared core/sources.py与#76依赖须按序整合，不能并发合并。新浪金额单位/方法未验证，东财字段属于供应商订单分类估算，不是实际主力账户流。
- 自学习PR #152两个Job及#154一个Job最新HEAD仍为PRE_RUNNER_UNKNOWN（runner_id=0、steps=[]、BlobNotFound），不把它们误记为测试失败或通过。U26 17:47自然回执预约仍待执行。
- 未合并PR、未改变生产调度/策略/Secret/权限/通知，未写生产runtime-data，未访问U08私有持仓。


### PR #76–#79共享文件整合顺序复核｜2026-12-25 17:38 +08

- 逐分支回读blob SHA确认：#76与#78的`core/httputil.py`不同（#76 b2e6c00…，#78 90d8316…），#78未携带#76 JSON异常归一化实现；两者`core/sources.py`也不同（#76 967fdf6…，#78 c32c71d…）。整合#78必须保留#76 FetchError/schema隔离。
- #77与#78的`.github/workflows/test-pre-layout.yml`不同（#77 8b24c47…，#78 00327d8…）；先保留#77 snapshot/receipt测试触发路径，再叠加#78 U13/U14测试路径。
- #76与#79的`ci/run_group.py`不同（#76 b030ee7…，#79 cf50ca5…），#79需在#76整合后刷新并保留G3 lineage增量。
- 建议顺序仍为#76→#77→#78→#79；不并发合并，不代表已授权合并。#78当前精确HEAD 78 tests通过，Review/Owner合并与生产验收仍待完成。


## 2026-12-25 17:40 +08｜PR #76–#79精确HEAD日志复核与自然调度接力

- 当前PR HEAD逐一回读并匹配精确SHA：
  - #76 `7512d8162fe582d03c0146405ab23674fba16069`：Run `51712453895` / Job `159859585698` SUCCESS；日志 `Ran 76 tests`。
  - #77 `b1f91a8d94faafb4bcdc4dee8243328d5afa5585`：Run `51712495191` / Job `159859715739` SUCCESS；日志 `Ran 66 tests`。
  - #78 `5a40cf67d7a5bc1a7cc4c8eeddabcbf7531c32a0`：Run `51763777154` / Job `160024816121` SUCCESS；日志 `Ran 78 tests`，包含新增新浪资金流异常行隔离测试。
  - #79 `712f8ad6b57808ecd01ce2634b910ff4feaaac42`：Run `51712458518` / Job `159859600650` SUCCESS；日志 `Ran 76 tests`。
- 四条PR均Open、非Draft、mergeable=true、未合并；正式Review仍为0。以上仅为精确分支HEAD测试回执，不等于main生产上线。共享文件依赖顺序维持#76→#77→#78→#79，不并发合并。
- 今日schedule事件回读：截至17:40 +08，最新自然schedule为Run `51761559724`（17:16，prelayout）；此前Run `51759454895`、`51758557429`虽workflow成功，但业务组为daily且未产出U26 receipt。17:47 U26自然回执预约仍待执行；不手动dispatch/rerun，不以预约代替业务回执。
- 当前main仍为 `d144bfd71369099460d3bd0bdf15070fc773aac2`；PR #75文档变更仅落在本PR分支，未合并。未改生产调度/策略/Secret/权限/通知，未访问U08私有持仓。


## 2026-12-25 17:42 +08｜afterhours自然补跑窗口规则复核

- main workflow `.github/workflows/scheduled-run.yml` blob `c060b7edcd8c590e4d550c212ebb66bc47c2fbd2`：afterhours cron 为 `10 7 * * 1-5`（Asia/Shanghai 15:10）；watchdog cron 为 `7,27,47 * * * 1-5`。
- main `ci/run_group.py` blob `c87f382f36de159a5c017f157778d52a85e3d85c`：afterhours组包含U14/U22/U23/U26/U27；`catchup_plan()` 在15:10–23:59若当天afterhours未运行，仍将afterhours列入补跑计划。
- 今日Actions自然schedule最新仍是17:16 prelayout Run `51761559724`；尚未观察到15:10 afterhours或其后watchdog实际补跑。17:47是下一自然watchdog检查点，预期核验实际schedule event、group=watchdog、catchup_plan是否含afterhours、五个单元receipt及runtime-data更新；这只是配置推导，不是未来运行成功承诺。
- 同时保留17:47只读预约，不能把预约、workflow success或watchdog success替代U26业务receipt。若自然补跑成功，再检查生产cases.jsonl和后续workflow restore；若未触发/未补跑，记录具体缺口并预约下一自然检查点，继续其他独立工作。
- 未手动dispatch/rerun，未改cron/生产配置/策略/Secret/权限/通知，未写runtime-data，未访问U08私有持仓。


## 2026-12-25 17:49 +08｜17:47自然watchdog复核（只读）

- GitHub Actions REST `event=schedule` 当日查询仍为76条总记录；最新自然Run仍是 `51761559724`（2026-12-25 17:16 Asia/Taipei，prelayout）。17:47目标窗口之后没有新schedule Run；因此本轮未出现可证明的自然watchdog事件，不能声称group=watchdog或取得实际catchup_plan。
- 代码配置仍显示watchdog cron `7,27,47 * * * 1-5`，`SCHEDULE_MAP`将其解析为watchdog；`catchup_plan()`在15:10–23:59且当天afterhours未完成时会将afterhours列入计划。但这是代码规则，不是本次执行回执。由于没有17:47 workflow/job，U14/U22/U23/U26/U27五个业务receipt均未产生/未取得。
- runtime-data分支HEAD仍为 `930048a99ba263db0087b4a24e10429717968d7f`。U26 `latest.json`仍为2026-12-24 22:48:52（run_id `u26_learning-20261224224847-24fc85`，blob `dc29bbec7be670ecb11a4968ba84e9ffe2493f82`）；`events.jsonl`最后记录仍为12-24（blob `f68cf01c5b5332eb4622d1f103adebaa476519cf`）；`state.sqlite`存在（blob `0598500fa32bc1015de876fbfbb83529b937fff8`）；生产 `data/units/u26_learning/cases.jsonl`在runtime-data tree中不存在。未发生U26新写入，因此没有可供下一独立workflow验证的新增文件/SQLite快照；restore连续性保持未验收，而不是判为恢复失败。
- **下一自然检查点：18:07 Asia/Taipei watchdog**（UTC 10:07）。到点后只读核对真实schedule event、workflow/job日志、实际group/catchup_plan、五单元业务receipt和runtime-data新HEAD；若U26产出cases.jsonl，再在其后的下一独立workflow检查restore文件与SQLite连续性。等待不阻塞T1–T5其他独立工作。
- 边界：没有手动dispatch/rerun，没有合并PR，没有修改cron/策略/Secret/权限/通知，没有写runtime-data，没有访问U08私有持仓。


## 2026-12-25 17:59 +08｜自然schedule缺失边界复核

- 仓库元数据确认 `xiaoyi-astock` Public、default branch=main；`xiaoyi-scheduled-run` workflow id `462675744` 状态active，不是disabled。
- 当日 `event=schedule` 仍只有8条自然运行，最新Run `51761559724`（17:16 Asia/Taipei）；17:47之后及17:59复核时均无新schedule事件。当前只能排除workflow被禁用，不能推断GitHub schedule平台根因、quota或权限根因；分类 `SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`。
- runtime-data HEAD `930048a99ba263db0087b4a24e10429717968d7f`；U26 latest/events仍为12-24，state.sqlite存在，生产cases.jsonl不存在。未发生新U26产出，下一workflow restore无法验收。
- Issue #74已追加本轮原始证据评论 `8062899218` 并回读。18:07 Asia/Taipei自然检查点已创建，Automation `6b2e3dd50b4881919fc9c0f6deca8973`；预约不是运行回执。
- 未手动dispatch/rerun、未合并PR、未改workflow/cron/生产策略/Secret/权限/通知、未写runtime-data、未访问U08私有持仓。


## 2026-12-25 18:07 +08｜18:07自然schedule复核与维修并行接力

- 18:07:19 Asia/Taipei直接查询Actions API：当日event=schedule仍只有8条，最新Run `51761559724`（17:16 prelayout）；18:07窗口无新Run。仓库Public/default main、`xiaoyi-scheduled-run` workflow active；仅能分类 `SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`，不能推断平台、quota或权限根因。
- runtime-data HEAD仍为 `930048a99ba263db0087b4a24e10429717968d7f`。U26 latest/events仍为12-24；state.sqlite存在；生产cases.jsonl不存在。没有U26新生产输出，下一workflow restore无对象可验，状态继续WAITING而非restore failure。
- PR #76–#79当前精确HEAD仍分别为 `7512d8162fe582d03c0146405ab23674fba16069` / `b1f91a8d94faafb4bcdc4dee8243328d5afa5585` / `5a40cf67d7a5bc1a7cc4c8eeddabcbf7531c32a0` / `712f8ad6b57808ecd01ce2634b910ff4feaaac42`，对应精确HEAD测试为76/66/78/76项成功；四条仍Open、未合并、无正式Review。测试只代表候选分支。
- PR #76新增独立COMMENT审查（review 6506562521）：要求澄清afterhours完成判定为何仅检查U22/U23/U26/U27，而afterhours组还包含U14；建议补U14缺失/failed负例或明确排除理由。未提交批准/拒绝，不合并。
- PR #77代码检查确认生产cases.jsonl白名单、无新案例时touch空文件、test模式隔离cases.test.jsonl；临时git snapshot/restore测试不能替代生产生成与下一自然workflow restore。
- PR #78仍仅有样本级Tencent手×100假设和provider-specific资金流估算；未形成跨板块单位契约，资金流不冒充真实主力账户净流。
- 安全边界不变：无手动dispatch/rerun、无合并、无生产配置/策略/Secret/权限/通知变更、无runtime-data写入、无U08访问。


### 18:09 +08｜Review计数更正
- PR #76 review `6506562521`已由GitHub Review API回读为 `COMMENTED`（review ID `PRR_kwDOWb5OA88AAAABg9JD2Q`，2026-12-25T10:08:36Z），不是“正式Review=0”。#76当前有一条COMMENTED审查，尚无APPROVED；#77/#78/#79本轮仍未见正式Review。四条PR仍Open/未合并。


## 2026-12-25 18:11 +08｜18:07自然watchdog最终复核（只读）

- Actions `event=schedule`按当前main精确HEAD `d144bfd71369099460d3bd0bdf15070fc773aac2`查询：目标18:07（UTC 10:07）之后没有新的schedule Run。今日已观察到的自然schedule仍为此前8条，最新可回读Run `51761559724` / Job `160017743166`；日志时间17:17–17:18 +08，`EVENT_SCHEDULE=25 2 * * 1-5`，实际 `group=prelayout`、`mode=normal`、`phase=afterhours`，仅U28成功（watch=37、candidate=19、recommend=12；broad_snapshot_rows_written=5584）。这不是18:07 watchdog，也不是afterhours业务组。
- 同日最近daily Run `51759454895` / Job `160010978744`实际group=daily，仅U03/U04/U05/U07/U10成功；不是U14/U22/U23/U26/U27。两条workflow的job steps均完成，日志可读；但目标18:07没有Run，因此没有该目标的workflow/job/steps/logs，也没有实际watchdog `catchup_plan`回执。静态代码计划不得冒充本次执行计划。
- 分类严格拆分：① `SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`：18:07自然schedule事件未出现，workflow active/default main/Public仅排除workflow disabled，不能推断平台/quota/权限根因；② `BUSINESS_NOT_RUN_OR_NOT_RECEIPTED`：目标watchdog及afterhours组未实际执行，U14/U22/U23/U26/U27均无本轮业务receipt；③ `DATA_NOT_MATERIALIZED`：runtime-data未出现本轮U26新数据；④ `RESTORE_NOT_TESTABLE_YET`：没有新cases文件/新SQLite快照可供下一独立workflow恢复验收，不等于restore失败。
- runtime-data分支文件回读仍为：U26 `latest.json` blob `dc29bbec7be670ecb11a4968ba84e9ffe2493f82`，data_date=2026-12-24、published_at=2026-12-24 22:48:52、run_id=`u26_learning-20261224224847-24fc85`、new_cases=15；`events.jsonl` blob `f68cf01c5b5332eb4622d1f103adebaa476519cf`末条同为12-24；`state.sqlite` blob `0598500fa32bc1015de876fbfbb83529b937fff8`存在，base64解码前缀为SQLite format 3；生产 `data/units/u26_learning/cases.jsonl`仍404不存在。未执行SQLite integrity_check或跨workflow restore，不能称完整性/恢复已通过。
- 下一自然检查点：**2026-12-25 18:27 Asia/Taipei（UTC 10:27）**，只读核对新的 `event=schedule`、真实group/catchup_plan/receipt和runtime-data HEAD；若出现U26 cases.jsonl，继续等下一条独立workflow验证同一cases文件与SQLite恢复。18:07检查未触发不是业务失败，也不暂停T1–T5其他READY工作。
- T1–T5并行接力：继续#76 afterhours U14成员验收边界、#77生产cases持久化实现/测试审查、#78 U13/U14供应商单位与样本覆盖、#79事实血缘审查；外部Review/生产回执等待独立登记，不让U26等待阻塞其他任务。#76已有1条COMMENTED（6506562521）而非APPROVED；#77/#78/#79尚未见独立批准。
- 安全边界：未手动dispatch/rerun，未合并PR，未改生产cron/策略/Secret/权限/通知，未写runtime-data，未访问U08私有持仓。


## 2026-12-25 18:19 +08｜PR #77/#78独立审查新增安全与数据质量边界

- PR #77 HEAD `b1f91a8d94faafb4bcdc4dee8243328d5afa5585`：COMMENT review `6506632832`指出snapshot._stage对U26 cases.jsonl的copy2默认跟随symlink，可能由U26白名单路径链接到U08私有文件而绕过目录排除。要求禁止symlink、resolve限制在单元目录内并补跨目录symlink负例。当前未修复/未合并。
- PR #78 HEAD `5a40cf67d7a5bc1a7cc4c8eeddabcbf7531c32a0`：COMMENT review `6506630978`指出Eastmoney CNY与Sina provider_native_unverified历史记录可能跨日期混入同一窗口，聚合器不校验单位却可能标complete。要求拒绝/分组混合单位并补负例。当前未修复/未合并。
- PR #76 COMMENT review `6506562521`仍待回应：afterhours组含U14，但消费者验收只检查U22/U23/U26/U27，需明确边界或补U14负例。
- 三条均为COMMENTED，不是APPROVED或REQUEST_CHANGES。CI通过不替代Review及生产验收。
- 生产边界不变：无runtime-data写入、无U08访问、无合并、无生产调度/策略/Secret/权限/通知变更。


## 2026-12-25 18:20 +08｜PR #79 G3错误血缘独立审查

- PR #79 HEAD `712f8ad6b57808ecd01ce2634b910ff4feaaac42`：COMMENT review `6506640112`指出UnitBase.run内部分析异常有error_type/error_frame，但run_group.run_units的构造异常/close异常只写error字符串，结构化错误字段会丢失；close异常还可能覆盖原run错误。建议统一异常归一化并补constructor/close负例，保留primary与cleanup错误。
- Review API回读为COMMENTED，不是批准/修改请求；尚未修复/未合并。
- #76/#77/#78/#79均有独立COMMENTED审查意见；逐条等待作者回应/新HEAD并复核修复与精确CI。未批准/合并任何PR。


## 2026-12-25 18:27 +08｜18:27自然watchdog复核

- Actions API按event=schedule筛选：截至18:27窗口无新schedule Run。今日最新自然Run仍为 `51761559724`（17:16 +08），Job `160017743166` SUCCESS；日志确认 `EVENT_SCHEDULE=25 2 * * 1-5`、实际group=`prelayout`、U28成功。不能将其当成watchdog/afterhours运行；无18:27 Run/Job/steps，因此没有实际catchup_plan或afterhours业务receipt。
- runtime-data HEAD仍为 `930048a99ba263db0087b4a24e10429717968d7f`。U26 latest/events仍为12-24 run `u26_learning-20261224224847-24fc85`、new_cases=15；state.sqlite存在，生产cases.jsonl不存在。
- U14 market_feed已于16:02:57 +08产出当日数据（run `u14_market_feed-20261225160210-2c7b26`，5584 symbols，quality=ok）；U22/U23/U26/U27仍指向12-24 22:48附近，缺少12-25 afterhours消费者回执。没有U26新生产cases文件，下一workflow restore无对象可验，WAITING/NOT_TESTABLE，不判成功或失败。
- 不推断quota/权限/平台根因；不手动dispatch/rerun、不合并、不改生产cron/策略/Secret/权限/通知、不访问U08。


## 2026-12-25 18:29 +08｜PR #76–#79四项独立审查意见候选修复回执

本轮在四条候选分支补齐修复和负例，均已精确HEAD CI成功；PR仍Open/未合并，Review均为COMMENTED、无APPROVED：
- #76 U14 producer receipt/latest/fact当日质量校验 + U22/U23/U26/U27消费者与U27简报来源新鲜度：HEAD `598a395bb2cacd2600333ddc7e2a7ca0202c4d8f`，Run `51770462504` / Job `160046349802`，79 tests OK。
- #77 snapshot拒绝symlinked units根目录/单元目录/白名单文件并限制resolve在单元目录，补U26指向U08私有文件/目录负例：HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`，Run `51769931907` / Job `160044591214`，68 tests OK。
- #78 强制provider/source/amount_unit/flow_definition契约，跨供应商/单位/定义窗口标mixed_provider_contract，Sina未知单位标unit_unverified并不输出净额；HEAD `cb3df6396ab5af614e0655ca333cd6f0d9751a7a`，Run `51770063991` / Job `160045017053`，81 tests OK。中间HEAD曾因旧fixture缺字段失败，修正fixture后新HEAD成功，保留失败记录。
- #79 run_group构造/关闭异常统一结构化error_type/error_frame，cleanup错误不覆盖primary，补constructor/close/双异常负例：HEAD `b4ce65f1f345d6b5a5c08e8b520a9e638ca0996e`，Run `51770150081` / Job `160045309849`，79 tests OK。
- 四条PR最终均Open、非Draft、未合并、mergeable=true；COMMENTED不是APPROVED。候选CI不代表main生产上线。U26真实生产cases.jsonl和下一workflow restore仍待自然回执。


## 2026-12-25 18:35 +08｜复核修复结果与证据分层纠正

本轮回到GitHub API重新读取PR对象、Review、精确HEAD Actions Run/Job/步骤日志、schedule事件清单和runtime-data文件，不沿用旧文档中间态。当前main=d144bfd71369099460d3bd0bdf15070fc773aac2；runtime-data=930048a99ba263db0087b4a24e10429717968d7f。

### 已验证的候选分支修复
- #76：U14不是四个close-cycle输出消费者之一，但作为afterhours组内producer，组级验收要求其receipt成功、run_id有效、latest绑定、当日market_all fact且quality_status=ok；四个close-cycle消费者继续独立验证。精确HEAD `598a395bb2cacd2600333ddc7e2a7ca0202c4d8f`，Run/Job 51770462504/160046349802，79 tests OK。
- #77：snapshot stage拒绝symlinked units根、unit目录和白名单文件，解析路径必须仍位于对应unit目录；补U26 cases.jsonl或目录指向U08私有路径的负例。精确HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`，Run/Job 51769931907/160044591214，68 tests OK。
- #78：资金流窗口聚合必须保持provider/source/amount_unit/flow_definition契约一致；跨provider或定义混合不得继续输出伪完整net_amount，未知金额单位保持unit_unverified。精确HEAD `cb3df6396ab5af614e0655ca333cd6f0d9751a7a`，Run/Job 51770063991/160045017053，81 tests OK。仍缺跨板块真实源样本矩阵，不宣称全市场单位契约已证实。
- #79：run_group构造、run、close外围异常统一结构化error_type/error_frame；cleanup异常不得覆盖primary执行错误。精确HEAD `b4ce65f1f345d6b5a5c08e8b520a9e638ca0996e`，Run/Job 51770150081/160045309849，79 tests OK。

### 证据状态与剩余工作
- 四个代码PR均Open/非Draft/mergeable、以当前main为base、未合并。当前Review API记录是COMMENTED，提交者为仓库所有者账号；无独立APPROVED。COMMENTED是审查意见记录，不是批准。
- 今日event=schedule共有8条自然Run。最新Run 51761559724 / Job 160017743166 workflow成功，但日志显示实际group=prelayout，只有U28业务receipt；不能冒充afterhours或watchdog业务完成。
- runtime-data U26 latest仍是2026-12-24 / run_id `u26_learning-20261224224847-24fc85`；生产`cases.jsonl`不存在（Contents API 404），state.sqlite存在。当前没有新的cases文件供后续workflow restore，故restore为NOT_TESTABLE_YET，而不是失败或通过。
- 当前只推进候选分支验证和任务文档，不把CI success转成main上线/生产验收。继续保留依赖顺序#76→#77→#78→#79，整合时须保留共享文件增量，尤其#76的FetchError/schema隔离、#77的snapshot allowlist和workflow测试触发、#78的U13/U14路径、#79的G3 receipt字段。
- 预约检查点为2026-12-25 19:07 Asia/Shanghai；若无自然业务receipt，登记SCHEDULE_EVENT_NOT_OBSERVED/ROOT_CAUSE_UNKNOWN并继续其他READY任务，不手动dispatch掩盖自然调度问题。

### 本轮执行边界
仅更新PR #75文档分支并回读验证；未修改main/runtime-data，未合并PR，未手动触发工作流，未改生产cron/Secret/策略/通知，未访问U08私有数据。


## 2026-12-25 18:37 +08｜避免共享文件版本漂移：#79最小同步案例

本轮没有重写#79功能，而是对共享文件做差异复核后，发现#79保留旧版`_afterhours_observation_complete()`，缺少#76后续增加的U14 producer验收。正确做法是只替换同一函数和对应测试，不复制整条PR，也不覆盖G3功能：
- #79 `ci/run_group.py`采用#76精确helper，纳入U14 receipt成功、run_id、latest绑定、当日market_all fact与quality_status=ok；保留#79 G3 `_exception_fields`、异常结构化字段和cleanup_error。
- #79 `tests/test_afterhours_liveness.py`同步#76的afterhours测试集，包含U14 producer失败/事实日期过期/事实结构错误负例，并保留U27逐章节来源核验。
- 提交helper `d2403090a0220becee876ab5b3c3f36f86fc9df0`，测试提交/当前HEAD `ebca510cd3c535ab897bdc4f61984836e600d615`。已回读代码和测试内容；精确HEAD CI尚未出现，状态WAITING_CI，不能沿用旧HEAD 79 tests作为新HEAD通过证据。

经验规则：并行PR有同名共享文件时，先比较blob/内容和依赖差异，再按“上游成熟实现为底、只移植本分支增量”的最小合并方式刷新；必须保留上下游测试；新HEAD必须重新验证，旧HEAD CI不能继承。等待CI期间继续其他独立任务。


## 2026-12-25 18:38 +08｜#79受控同步后的精确HEAD CI回执

- PR #79新HEAD `ebca510cd3c535ab897bdc4f61984836e600d615`，Run `51771627117` / Job `160050104517`，event=pull_request且head_sha精确匹配，Job/test step SUCCESS，日志回读`Ran 82 tests`。
- U14 producer失败/过期market_all fact/错误fact refs结构三类负例均执行通过；U27逐章节来源新鲜度/路径边界通过；G3 constructor/close异常及primary/cleanup双异常保留通过。
- 复核文件内容：#79 afterhours helper与#76完全一致，afterhours测试文件与#76完全一致；#79 G3异常结构化字段和consumed_facts仍在。该次属于受控最小同步，未覆盖G3功能。
- PR仍Open、未合并，Review COMMENTED、无独立APPROVED；候选CI不等于生产afterhours receipt或main上线。


## 2026-12-25 18:39 +08｜#78依赖对齐：只补缺失HTTP隔离，不重复复制sources

复核#76/#78共享文件blob和实际内容后，确认#78的`core/sources.py`已经包含#76的三项schema guard（market_page顶层list、boards顶层object、Tencent minute顶层object/TypeError归一），同时带有U13资金源适配与Sina非对象行guard。因此不复制整个sources.py，避免覆盖U13新实现。

真正缺失的是#78的`core/httputil.py`仍与main相同，且workflow未触发#76新增的坏JSON隔离测试。已仅做三项增量：将httputil替换为#76精确文件；新增`tests/test_fetch_json_isolation.py`；workflow追加该测试路径并保留#77/#78原有测试路径。提交链为`c88e31f1d65b8fd8e243b708d17430d030c09d6c`、`4219d6ff8b466bdc7f027dfcc2920bd6dc4810cb`、`5774663b33c50f2f71fb90dbdf642e03a1d7ab72`。回读确认文件内容和触发路径；新HEAD CI仍WAITING_CI，不能继承旧HEAD 81 tests。

经验规则：共享文件整合前比较内容而非只看文件名；若一个分支已包含上游增量，只补真正缺失文件与测试触发，不整文件覆盖。

## 2026-12-25 18:40 +08｜#78共享HTTP隔离同步后的CI验证

- 新HEAD `5774663b33c50f2f71fb90dbdf642e03a1d7ab72`：Run `51771912606` / Job `160051045998`，精确head_sha匹配，Job/test step SUCCESS，日志回读`Ran 89 tests`。
- 新增坏JSON隔离测试实际执行通过：空响应、HTML错误页、有限长度诊断、Content-Type保留、market_page错误顶层schema。不是只看workflow绿色，日志包含具体测试名称。
- #78 httputil与#76精确文件一致；sources.py保留#76三项schema guard及#78的U13供应商适配；workflow包含#77 snapshot/receipt与#78 U13/U14及新增JSON隔离测试路径。
- 真实供应商跨板块单位契约仍未由样本矩阵验证；当前实现对未知金额单位和跨provider混合保持UNKNOWN/null，不以测试通过冒充实盘单位证据。


## 2026-12-25 18:41 +08｜并行PR共享文件的集成图与防冲突经验

GitHub compare相对main `d144bfd71369099460d3bd0bdf15070fc773aac2`显示：#76 32 ahead/0 behind，#77 32/0，#78 25/0，#79 26/0。四条PR仍Open/mergeable/未合并。

代码文件重叠已做最小对齐：#76/#79 afterhours helper与测试文件完全一致，#79保留G3字段；#76/#78 httputil完全一致，#78 sources包含#76 schema guards和U13适配；#77/#78 workflow由#78保留snapshot/receipt触发路径并增加U13/U14/JSON隔离测试路径。

尚存文档重叠：PROGRESS由#76/#77/#78/#79同时追加；ERRORS由#76/#77同时追加。不能盲目并行合并；后续按#76→#77→#78→#79集成时逐项保留各自记录，最后由#75统一更新总览/进度文档。该步骤是合并前准备，不代表PR已经堆叠、批准或合并。

经验规则：并行PR共享代码文件，先比较blob和内容，优先把下游候选同步到上游成熟实现并重新跑精确HEAD CI；共享文档若同基线追加，则明确集成顺序和单次冲突处理责任，不能用CI绿色替代合并准备。无Owner批准/独立审查时不擅自合并。


## 2026-12-25 18:47 +08｜U14职责边界补测

复核原审查意见后，确认U14是afterhours组的市场数据producer；U22/U23/U26/U27才是四个close-cycle输出消费者。候选实现已经要求U14 receipt success、run_id绑定latest、market_all事实日期为当日且quality=ok，并单独验证四个消费者新鲜输出。为避免缺失receipt未被直接锁定，新增缺失U14 receipt负例。

PR #76精确HEAD `8ed7fbd08d8e2adbb924606fb374383a910bdef6` / Run `51772715570` / Job `160053679722`：新增负例实际执行通过，Job/test step SUCCESS，80 tests OK。生产afterhours自然receipt仍未观测，不把分支CI当作生产验收。


## 2026-12-25 18:49 +08｜共享afterhours测试同步到G3分支

#76补入U14 producer receipt缺失负例后，为避免#79共享afterhours helper和测试漂移，将同一测试文件同步到#79，保留G3异常血缘字段和测试。#79新HEAD `b5c25410491ae70e03e0c6e0407be3e704ed5c08` / Run 51772978882 / Job 160054545950，精确HEAD成功，日志实际执行新增U14负例并回读83 tests OK。#76/#79测试文件重新对照一致。生产自然afterhours receipt仍未观测。


## 2026-12-25 18:49 +08｜自然生产回执核验：不把daily/prelayout当afterhours

event=schedule最新可见8条自然Run。16:54 Run `51758557429`的U14 producer失败；17:00 Run `51759454895`是daily且单元success，但不是afterhours；17:17 Run `51761559724`执行U28 prelayout success。18:49未见afterhours组Run/receipt。runtime-data HEAD `930048a99ba263db0087b4a24e10429717968d7f`：U14 latest 12-25 16:02；U22/U23/U26/U27 latest仍12-24 22:48，U27 brief仍12-24。不能将workflow成功或daily成功误判为afterhours闭环。

U26 latest输出仍有15个案例统计，但正式`data/units/u26_learning/cases.jsonl`缺失，只有state.sqlite。PR #77的本地git save/clone/restore回归测试通过，但生产文件生成和后续独立workflow restore仍未发生。结论保持WAITING_PRODUCTION_RECEIPT。


## 2026-12-25 18:54 +08｜四条候选PR共享代码文件交叉核对

本轮按changed-files清单重新计算#76–#79所有文件交集，并逐个回读代码文件：
- #76/#78：`core/httputil.py`与`tests/test_fetch_json_isolation.py`完全一致；#78的`core/sources.py`前304行与#76版本完全一致，后续仅追加Eastmoney/Sina资金流适配器（193行），保留#76 parser/schema guards。
- #76/#79：`tests/test_afterhours_liveness.py`与`units/u27_display.py`完全一致；#79的`ci/run_group.py`保留与#76一致的`_afterhours_observation_complete`，并额外包含G3的`consumed_facts/error_type/error_frame/cleanup_error_*`字段与外围异常捕获。
- #77/#78：#78 workflow保留#77全部测试路径，额外加入U13/U14/Eastmoney及JSON隔离测试路径；没有覆盖删除U26 snapshot/receipt测试触发项。
- 文档重叠仍为PROGRESS（四PR）和ERRORS（#76/#77），应按#76→#77→#78→#79顺序保留追加，最后由#75统一更新总览。

结论：共享代码并非全部逐字相同，但非相同部分已逐项确认是有意叠加而非互相覆盖；当前候选集成顺序可保持。该核对不等于PR已堆叠或合并；四条仍Open/未合并，独立Review和生产回执继续等待。


## 2026-12-25 18:49 +08｜四项审查回应与Runner证据复核

- #76 afterhours边界：HEAD `8ed7fbd08d8e2adbb924606fb374383a910bdef6`，Run `51772715570` / Job `160053679722`，精确HEAD测试步骤SUCCESS，日志 `Ran 80 tests`。U14是producer，仍要求success receipt、run_id绑定latest、当日market_all且quality=ok；U22/U23/U26/U27是四个输出consumer。自然afterhours生产receipt仍待。
- #77 U26快照隔离：HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`，Run `51769931907` / Job `160044591214`，`Ran 68 tests` / OK。拒绝symlinked units根、unit目录和白名单文件，resolve必须留在unit目录；含U26 cases.jsonl/目录指向U08私有路径负例。runtime-data无生产cases.jsonl，跨workflow restore NOT_TESTABLE_YET；未访问U08。
- #78 U13单位契约：HEAD `5774663b33c50f2f71fb90dbdf642e03a1d7ab72`，Run `51771912606` / Job `160051045998`，`Ran 89 tests` / OK。跨vendor/amount_unit/flow_definition混合拒绝求和并置金额null；Sina native未验证单位保持unit_unverified。真实跨板块供应商契约样本仍待。
- #79 G3外围异常血缘：HEAD `b5c25410491ae70e03e0c6e0407be3e704ed5c08`，Run `51772978882` / Job `160054545950`，`Ran 83 tests` / OK。constructor/close/primary+cleanup双失败结构化回执通过；cleanup不覆盖primary；afterhours helper/tests与#76一致。
- 四条代码PR均Open/未合并；Review API只有作者本人COMMENTED，无独立APPROVED。候选CI不等于main上线或生产回执。
- #152 HEAD `862438c1207f25a1c5dce8ba7b3d113920c7e820`：Runs `51763317427`/`51763317400`，Jobs `160023370215`/`160023370055`；#154 HEAD `3503da1c2c49f5e9580382ebbb06a69db39d5752`：Run `51763259806` / Job `160023200365`。本轮Job steps均为空，日志下载返回BlobNotFound；无有效Runner/测试回执，分类PRE_RUNNER_UNKNOWN / TESTS_NOT_RUN / ROOT_CAUSE_UNKNOWN。旧HEAD结果不移植为新HEAD通过。
- 依赖顺序#76→#77→#78→#79；不合并、不改生产代码/调度/策略/Secret/权限/通知、不访问U08。等待自然afterhours、U26 cases/restore、跨板块样本及独立Review不阻塞其他READY任务。

## 2026-12-25 18:57 +08｜main历史前进复核（避免无意义rebase）

- main从上一轮基线`d144bfd71369099460d3bd0bdf15070fc773aac2`前进到`60d4f51fe740f12debdd6a95a0da74f79740cced`。新增4条提交为两次`docs: sync exact PR review and runner receipts`及两次`revert: restore main after misplaced documentation sync`。
- GitHub compare `d144bfd...60d4f51`结果ahead=4、behind=0、files=[]：这4条历史提交净效果不改变仓库树。故#76/#77/#78/#79显示behind=4属于历史分叉，不是文件差异；当前PR相对新main分别ahead 33/32/25/27、behind均4。#75文档PR ahead 191、behind4。
- 不为追平这4条无净文件变化的历史提交而rebase/改写四条候选分支；保持原定依赖集成顺序，集成前再检查精确文件差异和CI。
- 18:56 +08核对预约自动化仍active，next=19:07 +08，尚无last_run/latest_result。自然schedule最新仍17:17 U28 prelayout；runtime-data仍为`930048a99ba263db0087b4a24e10429717968d7f`，U26目录仍只有state.sqlite。


## 2026-12-25 18:58 +08｜afterhours自然补跑路径确认

- main的`scheduled-run.yml`保留每小时07/27/47分watchdog；`ci/run_group.py::catchup_plan`在15:10–23:59发现当天无afterhours组receipt时，会把`afterhours`加入补跑计划。
- runtime-data今日日志中有`ci_close_20261225_160307.json`（16:02–16:03，group=close，仅U14和U21），以及17:18 U28 prelayout；没有`group=afterhours`回执。不要把close/prelayout误当afterhours。
- 因此19:07 +08自然watchdog理论上应补跑afterhours（前提是届时当天receipt仍缺失、交易日守卫通过）；这是代码路径预期，不是已发生事实。当前不手动dispatch。
- afterhours组应观察U14 producer及U22/U23/U26/U27四个输出consumer。运行后需检查精确run/job/log、runtime-data最新输出和U26 cases.jsonl/下一workflow restore；若失败则记录receipt并继续其余T1/T2/T4/T5，不停工。
- 19:07预约自动化仍active，next=19:07 +08，18:56 peek无last_run/latest_result。


## 2026-12-25 18:59 +08｜T1与T3生产回执的自然依赖链

- 回读#77的`units/u26_learning.py`：U26生产模式在分析开始时创建`data/units/u26_learning/cases.jsonl`（`parent.mkdir` + `touch(exist_ok=True)`），即使本轮`new_cases=0`也会保留空文件；test模式使用独立`cases.test.jsonl`。
- 同一分支`ci/snapshot.py::_stage`仅当正式`cases.jsonl`存在且为单元目录内的真实文件时才复制到runtime-data；restore从runtime-data的`data/`取回。symlink拒绝和U08排除仍生效。
- 因此19:07 watchdog若自然补跑afterhours并成功执行U26，可能同时产生T3的U14/U22/U23/U26/U27回执及T1的正式cases.jsonl快照；但下一独立workflow restore才是T1生产跨workflow验证，不能用同一次save替代。
- 当前缺文件的直接原因是当天尚无afterhours组执行（16:03 close只运行U14/U21），不是已证实的U26写文件逻辑故障。此判断由代码路径和runtime日志共同支持，等待自然运行验证。


## 2026-12-25 19:00 +08｜T2发现真实生产VWAP异常样本

- runtime-data `data/shared_pool/outputs/u13_fund_flow/latest.json`：run_id `u13_fund_flow-20261225165432-20f9ae`，published_at 16:54:41，data_date=2026-12-25。生产输出active列表有3个极端值：`sh688256`（寒武纪）9791.38%、`sh688815`（N羲禾）9170.76%、`sh688825`（长鑫科技）9896.52%。
- 对照main的`units/u13_fund_flow.py`仍是直接`cum_amount/(cum_volume*100)`后计算偏离，没有有限值/正值/±50%异常护栏；#78候选分支增加`_validated_price_vs_vwap`，对异常返回`proxy_outlier/None`，并有超阈值测试。该真实生产输出说明T2不是纯理论防护，当前main仍能产出极端VWAP代理值。
- 不从输出反推未知原始tick单位，不把异常原因武断归因于特定vendor；目前可确认的是旧生产公式未拦截极端偏离。#78 CI 89 tests通过，但未合并前不能称生产已修复。后续合并并自然运行U13后，应确认极端值转为UNKNOWN/None而非数千百分比。


## 2026-12-25 19:01 +08｜T3真实U14坏JSON失败回执

- runtime-data `data/logs/ci_intraday_20261225_165509.json`记录U14在16:53:46–16:55:09因`JSONDecodeError: Expecting value: line 1 column 1 (char 0)`失败；同组U01/U02/U06/U09/U11/U13/U18/U19/U20均success，group status=done。
- U14 latest仍是16:02:57，失败没有覆盖旧latest。该生产异常对应#76/#78新增的empty/bad JSON归一化隔离；改进是把错误转成有界、可诊断的FetchError并保持单元隔离，不是上游异常时伪造success。
- 19:07 watchdog自然afterhours将重新尝试U14，并独立运行U22/U23/U26/U27；最终以精确receipt和新鲜度验收。若U14仍失败，T3保持未完成，其他单元结果照实保留。


## 2026-12-25 19:02 +08｜T4真实失败receipt与结构化异常对照

runtime-data的16:53 U14失败receipt当前main只提供error文本/traceback，没有独立`error_type/error_frame/cleanup_error_type/cleanup_error_frame`字段。#79候选`core/unit.py`增加异常类型、首个应用栈帧及cleanup异常保留，并已有constructor/close/primary+cleanup双异常测试（83 tests CI通过）。此为机器可读诊断增强，不把失败改为success；合并后需用真实失败receipt回验。


## 2026-12-25 19:07 +08｜19:07自然watchdog首轮回读

- 19:07:02 +08查询GitHub Actions `event=schedule` 最新5条Run，最新仍为Run `51761559724`（17:16 +08，实际group=prelayout/U28）；截至本次查询未返回19:07新Run。该结果只表示当前API回读时尚未观察到新Run，不推断调度根因，也不把尚未出现的Run判为失败。
- runtime-data HEAD仍为 `930048a99ba263db0087b4a24e10429717968d7f`（17:18 snapshot）。U26目录经GitHub contents API回读仅有 `state.sqlite`，正式 `cases.jsonl`仍不存在；因此T1生产生成/保存/下一独立workflow restore仍WAITING_RECEIPT/NOT_TESTABLE。
- PR #75–#79仍Open、未合并、mergeable=true。精确当前HEAD：#75 `998d73b0d20fee2a8829504347c1816b3ae7ace9`；#76 `8ed7fbd08d8e2adbb924606fb374383a910bdef6`；#77 `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`；#78 `5774663b33c50f2f71fb90dbdf642e03a1d7ab72`；#79 `b5c25410491ae70e03e0c6e0407be3e704ed5c08`。
- 当前HEAD检查：#76/#77/#78/#79 unit-tests均completed/success（分别80/68/89/83 tests）；#75当前HEAD未发现check-run。Review API：#75无Review；#76–#79只有作者本人COMMENTED，无独立APPROVED。候选CI通过不代表生产上线。
- 19:07预约任务已提前于19:02完成并显示finished/disabled，不能再视为待执行；第二段19:27只读复核仍active，next=19:27 +08。保持不手动dispatch/rerun/cancel、不合并、不改生产配置、不访问U08。
- 当前处理：T1/T3继续等自然afterhours及业务receipt；T2真实VWAP异常和T4结构化错误候选均已通过当前HEAD CI但待审查/上线；T5文档同步在本分支持续更新。等待不阻塞其他独立工作。


## 2026-12-25 19:09 +08｜自动复核报告回读与审查闭环复核

- 重新读取19:07预约自动化的完整结果：该复核实际于19:02:20启动、19:04:40完成（run id `36b81344-0624-8327-acdf-67e9f14f7cd1`）。报告确认最新自然schedule Run `51761559724`虽phase标记afterhours，但实际group为`prelayout`，仅运行U28；不能把phase误认成group，更不能算U14/U22/U23/U26/U27业务回执。该Run workflow success、job success、U28 success均不替代目标组验收。
- 19:08:56再次直接回读Actions `event=schedule`最新20条，最新仍是Run `51761559724`；当前API回读未见19:07后新Run。runtime-data HEAD仍为`930048a99ba263db0087b4a24e10429717968d7f`，U26生产目录仍只有state.sqlite，cases.jsonl不存在。T1生产生成→snapshot→下一独立workflow restore仍WAITING/NOT_TESTABLE。
- 重新逐项回读PR #76–#79的完整讨论时间线，原COMMENT审查点均有候选修复回执：#76补U14 producer receipt缺失/failed/过期fact/错误fact结构负例（80 tests）；#77补cases.jsonl及目录symlink逃逸到U08的拒绝和隔离负例（68 tests）；#78补跨provider/amount_unit/flow_definition混合拒绝聚合、未知单位UNKNOWN及VWAP异常保护（89 tests）；#79补constructor/run/close结构化错误、primary+cleanup双异常和U14 producer负例（83 tests）。以上均为候选分支精确HEAD CI，不是生产上线。
- Review API仍只有仓库所有者本人对#76–#79提交的COMMENTED审查记录，未见独立APPROVED；#75无Review。不得将作者自己的COMMENTED作为独立批准。
- 再核对main：旧基线`d144bfd71369099460d3bd0bdf15070fc773aac2`至`60d4f51fe740f12debdd6a95a0da74f79740cced`比较结果ahead=4、behind=0、files=[]。这4条提交没有净文件变化，当前PR base仍显示d144旧SHA不构成文件冲突证据；不为纯历史差异rebase，不改写PR分支。
- 19:27只读复核仍active，next=19:27 +08。保持只读自然观察，不手动dispatch/rerun/cancel、不合并、不改Cron/Secret/策略/通知/runtime-data、不访问U08私有数据。
- 下一步并行：等待19:27复核检查新自然Run；其他工作继续保持PR候选代码和文档一致性，不重复修已通过的负例。若仍无目标组回执，登记为调度事件未观察/根因未知，不能凭空推断为权限、quota或业务失败。


补充E-54实证：读取自然Run 51761559724的原始Job日志，EVENT_SCHEDULE=`25 2 * * 1-5`（北京时间计划10:25），实际脚本17:17:00启动，延迟约6小时52分钟；实际group=prelayout、phase=afterhours、U28成功。phase不等于group。该样本支持schedule严重延迟现象，但不能单独确定19:07 watchdog未出现的具体原因；仍标记ROOT_CAUSE_UNKNOWN。详细证据和后续授权边界见ERRORS.md的E-54增量记录。


## 2026-12-25 19:11 +08｜19:07自然watchdog窗口复核（只读生产证据）

- GitHub Actions API按 `event=schedule`、创建日期 `2026-12-25` 回读：今日共8条schedule Run；最新仍为 `51761559724`（2026-12-25 09:16:49Z / 17:16:49 +08），其后截至19:11未观察到19:07 watchdog窗口对应的新Run。目标状态：`SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`。不推断quota、权限或平台根因。
- 最新自然Run `51761559724` workflow `xiaoyi-scheduled-run`、head `d144bfd71369099460d3bd0bdf15070fc773aac2`、Job `160017743166` SUCCESS；steps 1–9均完成。原始Job日志：`EVENT_SCHEDULE=25 2 * * 1-5`，该cron对应计划北京时间10:25，实际启动17:17:00 +08，延迟约6小时52分，输出 `group=prelayout`、`phase=afterhours`、`status=done`，仅U28 `u28_pre_layout` success。phase字段不能替代实际group；该Run不是watchdog，也不是U14/U22/U23/U26/U27 afterhours回执。
- 19:07目标窗口没有Run，因此没有该窗口的Job、steps、日志、EVENT_SCHEDULE、group、catchup_plan或业务receipt；不得填造或从其他Run移植。
- workflow元数据回读：`.github/workflows/scheduled-run.yml` state=active，默认分支main；静态watchdog cron为 `7,27,47 * * * 1-5`。配置存在与自然事件实际出现是两类证据。
- runtime-data HEAD：`930048a99ba263db0087b4a24e10429717968d7f`。最近可见watchdog日志 `ci_watchdog_20261225_150651.json`（15:04:45–15:06:51 +08）记录实际 `group=watchdog`、`catchup_plan=[daily, close]`；该历史Run含U14 producer receipt（5584 symbols、56 pages、quality status=ok），但没有U22/U23/U26/U27 receipts。它不是19:07窗口的替代证据。
- 业务latest逐项回读：U14为12-25 16:02:57、data_date=12-25、run `u14_market_feed-20261225160210-2c7b26`、quality=ok、5584 symbols；U22仍为12-24 22:48:47；U23仍为12-24 22:48:47；U26仍为12-24 22:48:52、new_cases=15、verified success=7/fail=1/pending=7；U27仍为12-24 22:48:52，brief为 `reports/daily_brief_2026-12-24.md`。U22/U23/U26/U27均无12-25新业务latest。
- U26 runtime-data：`data/units/u26_learning/state.sqlite`存在（blob `0598500fa32bc1015de876fbfbb83529b937fff8`）；生产 `data/units/u26_learning/cases.jsonl` 不存在。U26 events.jsonl最新仍为12-24 run `u26_learning-20261224224847-24fc85`。没有新生产cases.jsonl，本轮不启动也不宣称下一独立workflow restore验证；状态 `WAITING_RECEIPT / NOT_TESTABLE`，无case key/revision可核验。
- 后续：等待下一自然schedule窗口；若自然U26产出生产cases.jsonl，记录其case key/revision与文件SHA，再由下一独立workflow的restore日志/回执核验。等待不阻塞其他READY任务。
- 安全边界：未手动dispatch/rerun，未合并PR，未修改生产cron/策略/Secret/权限/通知，未访问U08私有持仓。本文档更新仅发生在PR #75候选分支；不是main生产部署。


## 2026-12-25｜T1–T5 PR共享文件集成兼容性复核

- 只读列出PR变更路径：#75=5、#76=9、#77=11、#78=16、#79=12。共享路径不自动等于冲突，已逐文件比较当前分支blob及关键内容。
- #76/#78：`core/httputil.py`与`tests/test_fetch_json_isolation.py` blob完全相同；`core/sources.py`虽不同，但`market_page`、`boards`、`tencent_minute`三个共享JSON隔离函数内容相同，#78在此基础上增加U13 Eastmoney/Sina资金流适配器，属于扩展版，集成时保留#78完整文件，不能用#76整文件覆盖。
- #76/#79：`tests/test_afterhours_liveness.py`与`units/u27_display.py` blob完全相同；`ci/run_group.py`有差异，#79保留相同afterhours验收逻辑并叠加G3 constructor/run/close结构化异常及cleanup_error字段。集成时以#79完整文件保留G3，不得用#76整文件覆盖。
- #77/#78：`.github/workflows/test-pre-layout.yml`不同；逐行核对#77全部paths均包含在#78，#78额外包含U13/U14相关触发路径，因此#78为触发路径扩展版。
- #76–#79均修改PROGRESS.md；#76/#77同时改ERRORS.md；这些文档冲突统一留到代码PR集成完成后由#75最后合并，避免早期文档覆盖。依赖顺序维持#76→#77→#78→#79→#75。
- 当前精确HEAD候选CI日志已回读：#76 80 tests OK、#77 68 tests OK、#78 89 tests OK、#79 83 tests OK；五个PR仍Open/未合并，未见独立APPROVED。以上是集成准备与候选CI，不是合并或生产验收。
- 安全边界：本轮仅读取PR变更路径、分支文件与CI日志；没有合并、rebase、改写代码分支、改生产配置或访问U08私有数据。


## 2026-12-25｜T2腾讯分时成交量单位补充抽样

- 只读查询腾讯公开分钟接口（`https://web.ifzq.gtimg.cn/appstock/app/minute/query?code=sh600519` 与 `...code=sh600000`），响应交易日均为2026-12-25。
- 贵州茅台（sh600519）14:42末条可用tick：price=1535.00、cum_volume=17965、cum_amount=2,750,156,618；按“手×100股”换算VWAP约1531.60，和价格量级一致。
- 浦发银行（sh600000）接口返回末条可用tick 11:07：price=10.94、cum_volume=196761、cum_amount=215,234,014；按“手×100股”换算VWAP约10.94，和价格量级一致。
- 这两个样本都属于沪市普通股票，只能作为两个沪市样本对“成交量按手计”的交叉支持；不是供应商正式单位契约，也不构成科创板/创业板/北交所验证。sh688256、sz300750本次接口抓取未能成功，不能补写为已验证。
- 因此#78仍保留单位假设标签与±50%离群保护；跨板块单位契约状态保持UNKNOWN，不扩大为全市场已验证。后续需要至少覆盖沪市、深市主板、创业板、科创板（及适用时北交所）的同步样本，并对照独立成交额/成交量口径后，才能考虑将单位声明升级为已验证。
- 本轮仅公开接口只读采样与文档更新；未改资金流算法、未放宽UNKNOWN、未写runtime-data、未合并PR。


## 2026-12-25｜PR与main当前基线差异复核

- 当前main HEAD为`60d4f51fe740f12debdd6a95a0da74f79740cced`。PR #76/#77/#78/#79相对该HEAD分别为33/32/25/27 ahead、均4 behind；PR #75为233 ahead/4 behind。不能只沿用PR原base SHA上的mergeable状态。
- 进一步比较旧共同基线`d144bfd71369099460d3bd0bdf15070fc773aac2`至当前main：4 commits ahead、0 behind、changed files=[]。说明这4个main提交没有文件树差异；但GitHub比较仍显示PR分支历史落后4提交。集成前仍须按依赖顺序重新检查PR base/mergeability和精确CI，不能仅凭changed files=[]直接合并。
- 当前PR状态仍Open/未合并；本轮不擅自rebase、更新base或合并。由Owner在独立审查和集成窗口授权后处理。


## 2026-12-25｜U26 runtime-data与afterhours组二次核验（19:20 +08）

- runtime-data分支树（248 paths）只包含`data/units/u26_learning/state.sqlite`，未包含正式`data/units/u26_learning/cases.jsonl`；共享池U26只有`events.jsonl`与`latest.json`。events最后一条published_at为2026-12-24 22:48:52，run_id=`u26_learning-20261224224847-24fc85`，new_cases=15、success=7、fail=1、pending=7、library_total=15。没有2026-12-25 U26案例生成回执。
- 当日最近watchdog日志`ci_watchdog_20261225_150651.json`实际started_at=15:04:45、finished_at=15:06:51 +08，group=watchdog、phase=afterhours、catchup_plan=[daily, close]；receipts只有U03/U04/U05/U07/U10/U14/U21，没有U22/U23/U26/U27。U14 producer receipt为5584 symbols、56 pages、quality/coverage状态ok。该日志不是目标afterhours业务组回执。
- 两个较早watchdog日志（04:19:06、08:32:56）均status=skipped、catchup_plan=[]、receipts=[]。
- main当前`ci/run_group.py`明确afterhours组成员为U14/U22/U23/U26/U27；`scheduled-run.yml`的schedule事件由EVENT_SCHEDULE映射组，workflow_dispatch的group默认值afterhours不能反推schedule事件组。最新Actions schedule Run仍为51761559724（北京时间17:16:49创建），job日志group=prelayout、phase=afterhours，只运行U28；截至19:19:57 +08没有新watchdog或afterhours自然Run。
- #77候选分支的U26实现会在无新案例时先touch正式cases.jsonl；snapshot.py白名单显式包含该文件，排除测试文件与U08私有数据。候选测试覆盖save→独立clone/restore、空文件、测试文件隔离及symlink隔离；但这些仅为候选分支单测，不是生产真实闭环。
- 结论：T1生产cases.jsonl生成、runtime-data快照保存、下一独立Workflow restore三步仍未验证；T3真实afterhours验收仍WAITING。预约19:27 +08复核保持启用，等待自然Run，不手动dispatch。


## 2026-12-25｜T1主线与#77候选差异根因定位

- 直接比较main与#77候选文件：main的`units/u26_learning.py`在`new_cases`为空时直接返回skipped，不创建cases.jsonl；只有存在新案例时才以append方式打开文件。main的`ci/snapshot.py`仅复制每个单元的state.sqlite/config.json，没有U26案例文件白名单。
- #77候选在U26增加按运行mode分离的`cases.jsonl/cases.test.jsonl`，并在分析开始时创建对应文件，即使无新案例也会留下空正式文件；snapshot增加U26正式cases.jsonl allowlist，并拒绝单元目录/文件symlink逃逸，排除测试文件与U08私有数据。
- 因此当前生产runtime-data缺少cases.jsonl与main代码机制一致，是可由#77候选修复的明确缺口，不是仅凭runtime-data缺文件推断运行故障。候选分支尚未合并部署，所以生产现状仍保持原样。
- 候选测试证明本地模拟save→独立clone/restore的文件保留路径；尚缺生产自然afterhours执行、实际snapshot commit包含该文件、下一独立workflow restore后的文件内容/哈希回读三个运行证据。T1不能提前关闭。


## 2026-12-25｜U14生产JSONDecodeError与#76候选修复映射

- runtime-data日志`data/logs/ci_intraday_20261225_165509.json`：group=intraday，started_at=16:53:46、finished_at=16:55:09 +08；U14 status=failed，error=`JSONDecodeError: Expecting value: line 1 column 1 (char 0)`。同组U01/U02/U06/U09/U11/U13/U18/U19/U20均success，说明异常被限制在U14单元，没有扩散为全组失败。
- 同日U14另有成功回执：watchdog 15:04:45–15:06:51、close 16:02:10–16:03:07；但不能用其他时段成功覆盖16:53这次真实失败。
- main U14已有针对`sources.FetchError`的分页、市场计数、指数、板块局部捕获与降级；但main的`core.httputil.fetch_json`会把空/非JSON响应的原始JSONDecodeError直接抛出，未进入这些FetchError分支。
- #76候选将空JSON、错误JSON、错误编码/类型等规范化为`FetchError`，诊断信息限制长度并保留content_type；新增测试覆盖空响应、HTML错误页、非JSON正文、JSONP、错误schema及content-type。故它与这条真实U14故障直接对应：使来源异常进入U14已有局部降级，而不是逃逸成整单元failed。
- 状态边界：#76候选精确HEAD的80 tests CI成功，但未合并部署；生产U14 JSONDecodeError尚未证明修复。需要部署后再观察相同来源异常是否转为FetchError并保持其它来源/单元运行，不能仅凭单测关闭。


### E-55运行证据补充（Actions原始Job日志回读）
- 对应自然schedule Run `51758557429` / Job `160008064950`，workflow job日志实际执行`ci/snapshot.py restore`成功（facts解压76份），随后`EVENT_SCHEDULE=5 2,3,5,6 * * 1-5`、`IN_GROUP`为空，由SCHEDULE_MAP映射为intraday；U14于16:54:05 +08失败，最终summary仍为group=intraday，snapshot save步骤随后启动。日志原文确认U14错误为JSONDecodeError，非仅runtime-data二次摘要。
- 该Run整体结论success只表示workflow步骤正常完成；业务receipt中U14 failed，不能把Actions绿色Run等同于U14业务成功。


## 2026-12-25 19:27 +08｜第二次预约watchdog回执复核

- 19:27:01、19:27:15、19:27:30 +08多次回读Actions `event=schedule`最新100条，最新仍为Run `51761559724`（17:16:49 +08）；未出现19:27 watchdog自然Run，也没有新的runtime-data快照提交，HEAD仍为`930048a99ba263db0087b4a24e10429717968d7f`。
- 预约只读复核自动化仍为enabled/active，next显示19:27，但截至19:27:30 last_run/latest_result仍为null；不能将预约设置本身当成已执行回执。
- runtime-data日志目录仍只有9份当日组日志：premarket、auction、intraday、close、daily、prelayout和3份watchdog；没有`ci_afterhours_*.json`。U26正式目录仍只有state.sqlite，没有cases.jsonl。
- 状态保持`SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`。本次只记录观测窗口，不推断GitHub具体丢弃原因；不手动dispatch、不改cron/Secret/生产配置。下一次继续利用后续自然事件或下一预约复核，同时不阻塞T1/T2/T4/T5其他工作。


## 2026-12-25 19:28 +08｜跨系统自学习与认领写回增量

- **GPT自学习PR #154**：严格布尔观察证据修复已完成。steps_observed/logs_observed只接受严格bool；字符串"false"、0、1、None均不能算作观察回执。精确SHA `05782facca5e1c4b8efbaa844296457c7df86c50`，复用公共只读Runner Run `51777774023` / Job `160069858715`，checkout SHA匹配，三组测试22+13+8=43项通过。PR仍Draft/Open/未合并，Review仍COMMENTED；不代表ChatGPT平台hook/daemon或自动规则晋升。
- **GPT任务认领PR #152**：已修复首次GitHub Issue GET与紧邻POST的preWrite GET均未检查Issue状态的问题；两处现在要求state=open，新增初次关闭及GET期间关闭负例，断言POST=0；worker fixture同步增加state=open。最新HEAD `9b50c8fe34deff2fa4ccdc62903522faf6fc7b97`，逐文件回读通过，精确HEAD CI尚待，状态WAITING_CI；PR仍Draft/Open/未合并。
- **小艺T1自然回执**：19:27窗口只读复核仍未观察到新event=schedule Run；runtime-data HEAD仍为 `930048a99ba263db0087b4a24e10429717968d7f`，没有当日afterhours组日志，U26生产cases.jsonl仍不存在，下一workflow restore为NOT_TESTABLE。不得把预约自动化卡片当成自然Run回执。
- 等待不阻塞独立任务；复用既有PR/Runner，不另造实现。未合并PR、未手动dispatch/rerun、未改生产cron/策略/Secret/权限/通知，未访问U08私有持仓。


## 2026-12-25 19:30 +08｜审查意见回归验证与预约回执边界

### 本轮新核验

1. **预约任务不是执行证据**：`Automation_24422985bb608191b0a88e76f66b4522`仍enabled/active，next为19:27，但last_run/latest_result为空、run_history为空。不得将预约卡片显示的计划时间写成已执行。
2. **自然schedule未观察到新事件**：Actions `event=schedule`最新记录仍为Run `51761559724`，17:16:49 +08创建，实际group=prelayout/U28。19:27后未出现新Run；不能把phase=afterhours解释成group=afterhours，也不能从无Run推断具体平台根因。
3. **生产数据仍未闭环**：runtime-data HEAD仍为`930048a99ba263db0087b4a24e10429717968d7f`；当日没有`ci_afterhours_*.json`；U26正式`data/units/u26_learning/cases.jsonl`不存在。T1生产生成→snapshot save→下一独立workflow restore与T3真实afterhours均保持WAITING/NOT_TESTABLE。
4. **审查意见对照当前代码HEAD**：
   - #77当前HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`的`ci/snapshot.py`拒绝文件/目录symlink并限定resolve路径；`tests/test_snapshot_stage.py`含U26 cases.jsonl指向U08私有文件、以及U26目录指向U08目录的负例，并含save→独立restore测试。
   - #78当前HEAD `5774663b33c50f2f71fb90dbdf642e03a1d7ab72`的`tests/test_u13_fund_flow_windows.py`含Eastmoney CNY与Sina provider_native_unverified混合时拒绝求和、Sina未知单位不宣称金额窗口complete的负例。
   - #79当前HEAD `b5c25410491ae70e03e0c6e0407be3e704ed5c08`的`ci/run_group.py`复用结构化异常归一化，并保留primary run error与cleanup error；`tests/test_run_group_lineage_receipt.py`覆盖constructor、close和双异常。
   - #76–#79对应精确HEAD的unit-tests均completed/success。上述说明代码当前包含修复和负例测试，不代表生产已部署，也不代替独立审查。
5. **独立审查状态**：当前Review API只见仓库所有者账号的COMMENTED记录，未见独立APPROVED；#75没有Review。必须继续将作者自审与独立Review分开标注。

### 可复用经验

- 对审查意见不能只看评论文字，也要检查评论之后的精确HEAD、测试文件和CI结果；若后续HEAD已包含修复与负例测试，应更新状态，避免重复造轮子。
- 生产文件缺失要同时核对生产代码路径、snapshot allowlist和自然运行回执；临时Git仓库测试只能证明机制候选，不能替代生产save/restore。
- 等待自动化回执时，记录预约ID/计划时间/last_run/latest_result，并继续所有无依赖的代码、测试和文档任务；没有执行记录就明确写WAITING，不推断失败原因。
- 对外部供应商字段保留vendor、amount_unit、flow_definition契约；不同单位不能混加，UNKNOWN不能靠代理数据填补。
- 结构化错误应覆盖构造、执行、关闭三层；cleanup异常不得覆盖primary error。

### 当前边界

PR #75–#79均Open/未合并；#76–#79精确HEAD单测通过，#75当前HEAD无check-run。未手动dispatch/rerun/cancel，未合并/rebase，未改生产配置/runtime-data，未访问U08。下一步按#76→#77→#78→#79→#75继续独立Review和集成前核验。


## 2026-12-25 19:33 +08｜预约回执启动与并行继续

- 预约任务 `Automation_24422985bb608191b0a88e76f66b4522`已从无回执转为真实`in_progress`：run_id=`4a8f1576-8d94-8331-b97b-80a3575c1475`，scheduled_for=19:27 +08，started_at=19:31:42 +08，尚无completed_at/latest_result；不能提前写成完成。
- 同一任务已成功安排下一次只读检查：next_run_time=19:47 +08，enabled/active。当前in-progress回执与下一次预约分别记录，不相互覆盖。
- 等待该回执期间继续独立代码核对与文档同步；不dispatch/rerun/cancel自然workflow，不修改生产调度。


## 2026-12-25 19:35 +08｜PR与main基线差异再次核对

- 当前main HEAD=`60d4f51fe740f12debdd6a95a0da74f79740cced`；PR #75–#79的base仍显示旧SHA `d144bfd71369099460d3bd0bdf15070fc773aac2`，相对main均落后4 commits。
- 精确比较旧base→当前main：ahead=4、behind=0、changed_files=0，说明这4个main提交没有文件树差异；但PR的Git历史仍显示behind=4，不能将其改写成behind=0。
- 当前代码PR相对main比较：#76 33 ahead/4 behind（9 files），#77 32/4（11 files），#78 25/4（16 files），#79 27/4（12 files）；PR #75文档分支5个文件，ahead计数随本轮文档提交继续变化，behind仍4。
- 所有PR保持Open/未合并；本轮不rebase、不更新base、不合并。集成时仍按#76→#77→#78→#79→#75顺序复核精确HEAD、CI和独立Review。


## 2026-12-25 19:31 +08｜19:07自然watchdog专项复核

本节与PROGRESS中的同时间记录配套，强调事实、源码推断和等待状态不得混写。

- **事实**：Actions按event=schedule查询北京时间19:00–19:25（11:00–11:25Z）结果total_count=0；全日schedule共8条，最新Run 51761559724为17:16:49 +08。19:07没有Run，因此无对应job/steps/logs，不能写成failed/skipped。
- **最近watchdog**：Run 51744383227 / Job 159962502405于15:04–15:06 +08完成，steps 1–9成功；日志的EVENT_SCHEDULE为watchdog表达式。runtime回执catchup_plan=[daily, close]，U14/U21 success，无U22/U23/U26/U27。该窗口早于15:10 afterhours补跑窗口。
- **延迟样本**：Run 51761559724 / Job 160017743166于17:17 +08实际执行EVENT_SCHEDULE=25 2 * * 1-5，group=prelayout、U28 success；phase=afterhours仅表示执行时钟阶段，不是afterhours组。该Run与19:07 watchdog无关。
- **运行数据**：runtime-data HEAD 930048a99ba263db0087b4a24e10429717968d7f；当日无ci_afterhours日志。U14 latest为16:02:57 +08、data_date=12-25；U22/U23 latest仍为12-24 22:48:47，U26/U27仍为12-24 22:48:52。故U14有当日刷新，但U22/U23/U26/U27未完成当日afterhours刷新。
- **U26持久化**：正式data/units/u26_learning/cases.jsonl不存在；目录只有state.sqlite。main snapshot.py白名单只有state.sqlite/config.json，不含cases.jsonl。生产生成和snapshot save未发生证据；下一独立workflow restore不可测试。PR #77候选测试不能替代生产回执。
- **源码推断**：19:07没有run，故没有实际catchup_plan可读；当前catchup_plan在15:10–23:59且当天没有afterhours receipt时应加入afterhours，GROUPS包含U14/U22/U23/U26/U27。这是源码推断，不是执行证据。
- **根因**：SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN。workflow active且cron/SCHEDULE_MAP登记一致；没有证据证明本次因配置禁用。GitHub官方说明schedule可能延迟/丢弃，但不能据此认定本次具体根因。
- **PR**：#75 Open/未合并，HEAD cbfce8bc30e179f01d052db4fd99bdf1c9538a22，无check-run/Review；#76–#79 Open/未合并，当前HEAD精确unit-tests均success，但Review API只有COMMENTED、无APPROVED，且各分支相对当前main落后4 commits并diverged。
- **下一步**：继续等自然schedule事件，出现后读run/job/steps/logs；自然afterhours须验证U14/U22/U23/U26/U27 receipt与fresh latest；cases.jsonl生成后再验证后续独立workflow restore。禁止dispatch/rerun/cancel、合并、改cron/Secret/策略/通知/runtime-data、读取U08或交易。


## 2026-12-25 19:47 +08｜自然schedule与生产回执复核

- 当日可读到8条自然 `event=schedule` Run：#37 `51694664167`（Job `159801284520`，watchdog/skipped，08:32）；#38 `51743078963`（`159958346513`，premarket，14:54）；#39 `51744383227`（`159962502405`，watchdog，15:04）；#40 `51749105909`（`159977623692`，auction，15:40）；#41 `51751870745`（`159986407216`，close，16:02）；#42 `51758557429`（`160008064950`，intraday，16:53）；#43 `51759454895`（`160010978744`，daily，17:00）；#44 `51761559724`（`160017743166`，prelayout，17:17）。8条Run的workflow Job均completed/success，steps已逐项读取，日志均回读；最新自然Run仍为#44，未见afterhours schedule Run。
- 业务receipt不能用workflow绿色代替：#39 watchdog仅catchup daily/close，U14/U21等有receipt而U22/U23/U26/U27无；#41 close仅U14/U21成功；#42 intraday中U14 failed（空响应触发JSONDecodeError），同组其余9单元success；#43 daily成功；#44 prelayout仅U28成功。当天没有观察到afterhours组Run/receipt。
- runtime-data最新HEAD仍为 `930048a99ba263db0087b4a24e10429717968d7f`（由Run #44快照提交，17:18:09 +08）。U14 latest为16:02:57、data_date=12-25；U22/U23 latest为12-24 22:48:47；U26/U27 latest为12-24 22:48:52。U26正式 `cases.jsonl` 不存在；`state.sqlite` 存在（blob SHA `0598500fa32bc1015de876fbfbb83529b937fff8`）；U26 `latest.json` 与 `events.jsonl` 均停留在12-24，events最后run_id为 `u26_learning-20261224224847-24fc85`。因此分别记为：afterhours schedule event未观察到、当日afterhours业务receipt缺失、生产cases文件缺失、restore未测试（无新文件可证明后续独立workflow恢复），不得合并成一个“运行失败”。
- #76–#79精确HEAD仍分别为 `8ed7fbd08d8e2adbb924606fb374383a910bdef6`、`31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`、`5774663b33c50f2f71fb90dbdf642e03a1d7ab72`、`b5c25410491ae70e03e0c6e0407be3e704ed5c08`；对应Run/Job分别为 `51772715570/160053679722`（80 tests）、`51769931907/160044591214`（68）、`51771912606/160051045998`（89）、`51772978882/160054545950`（83），日志均显示OK。四条仍Open/未合并；Review仅COMMENTED，无APPROVED，不能当作独立批准。
- GPT PR #154当前HEAD `05782facca5e1c4b8efbaa844296457c7df86c50`。复用公共只读Runner Run `51777774023` / Job `160069858715`，只读checkout该SHA；日志显示SOURCE_SHA=EXPECTED_SHA，Python测试22+13+8=43项通过。私仓原生Actions Run `51777426142` / Job `160068715154` failure、steps=null、日志BlobNotFound，归类PRE_RUNNER_UNKNOWN/TESTS_NOT_RUN，不覆盖公共Runner的精确SHA测试回执。PR仍Draft/Open、Review COMMENTED、未合并；不是平台runtime hook或生产接入。
- 本轮未dispatch/rerun/cancel、未合并/rebase、未改生产cron/策略/Secret/权限/通知/runtime-data，未访问U08。下一checkpoint只读观察下一自然schedule/afterhours业务回执，并在cases.jsonl首次生成后再等待下一独立workflow验证restore；等待不阻塞PR独立审查与文档工作。


## 2026-12-25 19:49 +08｜第二次只读回读（19:07与19:47自然watchdog）

### 本轮新增事实
- 重新从GitHub Actions API读取当日 `event=schedule` 历史（76条总记录，按创建时间倒序）；最新自然Run仍为 `51761559724`，创建于17:16:49 +08（09:16:49Z）。19:07（11:07Z）及19:47（11:47Z）均无schedule Run；因此两时点均无可对应的run/job/steps/logs，也不能将其标记为failed或skipped。19:47回读时仍未观察到新触发。
- 重新读取最近watchdog Run `51744383227` / Job `159962502405`：Job completed/success，steps 1–9全部completed/success；日志内业务回执显示catchup_plan为[daily, close]，实际包含U14/U21成功回执，没有U22/U23/U26/U27。该Run发生在15:04–15:06 +08，早于afterhours补跑窗口，不是19:07/19:47对应运行。
- 重新读取最近自然Run `51761559724` / Job `160017743166`：completed/success，steps 1–9全部成功；日志确认group=prelayout、U28成功，phase=afterhours仅为时钟阶段，不是afterhours组。save日志将165个文件写入runtime-data HEAD `930048a99ba263db0087b4a24e10429717968d7f`。
- 重新读取runtime-data五个latest：U14 2026-12-25 16:02:57（data_date=12-25）；U22/U23 仍为12-24 22:48:47；U26/U27仍为12-24 22:48:52。runtime-data树中U26正式目录仅有state.sqlite，无 `data/units/u26_learning/cases.jsonl`（内容API 404）。main `ci/snapshot.py` 当前stage白名单仍仅复制state.sqlite/config.json；未包含cases.jsonl。故正式生成和snapshot保存均无证据，独立workflow restore尚不可验收。
- PR #75当前HEAD为 `131a61d3ec27e593edab0a2f897d2d4643458f3d`，Open/未合并；本轮回读的PROGRESS及本学习文档已含本次前序19:47检查记录。#76–#79当前HEAD分别为 `8ed7fbd08d8e2adbb924606fb374383a910bdef6`、`31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`、`5774663b33c50f2f71fb90dbdf642e03a1d7ab72`、`b5c25410491ae70e03e0c6e0407be3e704ed5c08`；对应精确HEAD unit-tests Run分别为 `51772715570`、`51769931907`、`51771912606`、`51772978882`，均completed/success。
- Review API回读：#75无Review；#76–#79各有一条COMMENTED，作者均为仓库Owner账号 `liyinghui0002`，属于Owner自己的审查意见，不是独立Reviewer批准；没有APPROVED。PR #75–#79均Open/未合并。#76意见要求澄清U14与四个close-cycle消费者验收边界；#77意见要求防U26 cases.jsonl符号链接逃逸；#78意见要求禁止CNY与未验证单位跨源混合聚合；#79意见要求构造/close异常结构化归一化。这些COMMENT均为待处理审查意见，不视为修复完成。

### 推断与边界
- 19:07和19:47均没有run对象，故没有这两个时点的实际catchup_plan。依据main既有cron/SCHEDULE_MAP与catchup_plan源码，15:10–23:59且当天无afterhours receipt时应计划afterhours，成员为U14/U22/U23/U26/U27；这仍是代码推断，不是执行证据。
- schedule事件缺失根因继续标记 `SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`。当前证据无法区分未生成、平台延迟或丢弃；GitHub官方文档只说明高负载时schedule可能延迟/丢弃，不证明本次具体根因。
- 生产afterhours未闭合；U26生产案例生成→snapshot保存→后续独立workflow restore三段均未闭合。PR精确HEAD CI成功只证明分支测试通过，不证明生产部署。

### 下一步
1. 继续只读观察自然schedule；出现run后读取精确run/job/steps/logs/catchup_plan及五单元receipt，不手动dispatch/rerun/cancel。
2. afterhours需验证U14/U22/U23/U26/U27当日receipt及latest新鲜度；不可用phase=afterhours或workflow success替代。
3. U26正式cases.jsonl首次生成并进入runtime-data后，再检查时间上更晚的独立workflow restore日志及文件内容/哈希回读。
4. PR #76–#79先处理上述审查意见，再做独立Reviewer复核；不因CI success或mergeable=true而合并。
5. 本轮未手动dispatch/rerun/cancel，未合并PR，未改cron/Secret/策略/通知/runtime-data，未访问U08私有数据，未交易。


## 2026-12-25 19:52 +08｜T1–T5接力与T2腾讯快照单位修复

- 当前并行认领沿用 `gpt-xiaoyi-cloud-parallel-continuation-20261225-1812`（lease截至22:19 +08），不重复创建重叠claim。主线仍按#76→#77→#78→#79→#75。
- #76 T3 HEAD `8ed7fbd08d8e2adbb924606fb374383a910bdef6`：Run 51772715570 / Job 160053679722，80 tests OK。
- #77 T1 HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`：Run 51769931907 / Job 160044591214，68 tests OK。
- #78 T2新HEAD `d9e6c5e6a76b271b250cd71b0e3f6bf7b27cdf11`：Run 51780567872 / Job 160078822809，92 tests OK。新增3项腾讯快照成交量单位回归；688/689按股，其余沪深A股按手×100转股，输出显式volume_unit/volume_source_unit。依据与代码边界见PR #78评论8065061280。只修复qt.gtimg.cn快照，不改tencent_minute分时接口。
- #79 T4 HEAD `b5c25410491ae70e03e0c6e0407be3e704ed5c08`：Run 51772978882 / Job 160054545950，83 tests OK。
- 以上#76–#79均Open/未合并；正式Review仍仅COMMENTED、无独立APPROVED。候选CI不等于main生产上线。
- 19:47预约回执Run `d22b47af-e1f8-832d-b6cd-1c91a7ca2a4c`已完成（19:48:59启动、19:50:32完成）。19:07和19:47均未观察到自然watchdog schedule Run；最新自然Run仍为17:17的prelayout/U28。当天无afterhours生产receipt；U22/U23/U26/U27 latest仍为12-24；U26正式cases.jsonl不存在，下一workflow restore NOT_TESTABLE。调度根因维持SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN。
- 本轮未dispatch/rerun/cancel、未合并PR、未改生产cron/策略/Secret/通知/runtime-data，未访问U08私有数据，未交易。

### 后续并行项
1. 等待独立Reviewer APPROVED/Owner决策，不因CI success或mergeable=true自动合并。
2. 等待下一自然afterhours生产回执；按U14 producer与U22/U23/U26/U27消费者逐项核验新鲜度和run_id。
3. U26按生产cases生成→snapshot保存→后续独立workflow restore三段分别验收；等待期间继续其他独立PR/文档核对。


## 2026-12-25 19:56 +08｜T1–T5依赖集成图复核

- #76/#78：`core/httputil.py` blob完全一致（`b2e6c00ccc9299c8bdcf68b97a9979b44a7239ab`）。#78 `core/sources.py`包含#76的market_page/boards/tencent_minute schema guards，并保留U13 provider adapter及本轮快照单位修复；blob不同是预期的功能叠加。
- #76/#79：`tests/test_afterhours_liveness.py` blob完全一致（`0778c4c0778b458bb87f8e8be9750b8eb06c8643`）。#79 `ci/run_group.py`保留G3 exception_fields、cleanup_error_type、consumed_facts，同时含#76 afterhours helper与U14 producer receipt/market_all质量校验。
- #77/#78：#78 workflow保留#77的`test_snapshot_stage.py`与`test_receipt_progress.py`，并包含U13/U14和JSON isolation测试路径。
- 当前main HEAD `60d4f51fe740f12debdd6a95a0da74f79740cced`；PR #76/#77/#78/#79对main分别33/4、32/4、27/4、27/4（ahead/behind），状态diverged。main相对旧base `d144bfd71369099460d3bd0bdf15070fc773aac2`为4 commits ahead、0 behind、compare files=[]，所以不为消除behind数字做无意义rebase；当前GitHub mergeable均true。
- 四条PR精确HEAD CI分别80/68/92/83 tests success；仍Open/未合并、无独立APPROVED。依赖文件检查只证明候选分支携带预期改动，不等于PR堆叠、生产部署或业务验收。
- 后续按#76→#77→#78→#79→#75顺序，等待独立Review/Owner决策；不自动合并、不强行改写历史。


## 2026-12-25 19:56 +08｜下一预约回执状态确认

- 只读回读自动化任务“豆包任务20:07回执复核”，ID=`6b2e592d344c8191a2ff978f92898897`。截至19:56:36 +08，任务为enabled/active，计划时间20:17 +08；`last_run=null`、`latest_result=null`、run_history为空。故当前只证明预约已创建并启用，尚无执行回执，不能写成已运行/已完成。
- 现有认领沿用 `gpt-xiaoyi-cloud-parallel-continuation-20261225-1812`，Issue #74记录lease截至22:19 +08；不另建重叠claim。
- 复核PR #75–#79：均Open、未合并、mergeable=true；#76–#79精确HEAD CI分别80/68/92/83 tests success；#76–#79仍无独立APPROVED，COMMENTED记录来自仓库Owner。#75为文档同步PR。
- 生产等待项保持不变：19:07与19:47自然watchdog均未观察到schedule Run；U26正式cases.jsonl缺失，后续独立workflow restore仍NOT_TESTABLE；调度根因维持 `SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`。预约状态不替代自然生产回执。
- 下一检查点：20:17 +08回读该预约任务实际run/result，并复核20:07自然schedule窗口；若无自然Run，记录无事件而非failed/skipped。等待期间继续READY代码/文档工作，不手动dispatch/rerun/cancel，不合并PR，不改生产cron/策略/Secret/通知/runtime-data，不访问U08私有数据。


## 2026-12-25 20:00 +08｜T1持久化与私有数据隔离代码复核

- 只读复核PR #77精确HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`：`units/u26_learning.py`在mode=test时使用`cases.test.jsonl`，normal模式使用生产`cases.jsonl`；`core/unit.py::run`要求历史Replay必须mode=test，避免Replay写生产案例库。
- `ci/snapshot.py::_stage`已拒绝units根目录/单元目录/白名单文件符号链接，并对解析路径做单元目录内约束；U26 cases.jsonl→U08私有文件和U26目录→U08目录两种symlink负例均已加入测试。PR #77精确HEAD CI Run 51769931907 / Job 160044591214，68 tests OK，包含快照保存/下一workflow restore、空案例文件和symlink隔离测试。
- 这是候选代码静态回读与CI验证，不是生产U26 cases生成、runtime-data保存或下一独立workflow restore的真实回执；生产验收仍NOT_TESTABLE，PR仍Open/未合并。
- 本轮未修改代码、未运行生产单元、未访问U08私有数据。下一步继续等自然生产receipt，同时并行保持T2–T4和Review状态检查。


## 2026-12-25 20:00 +08｜下一检查点预约已建立并回读

- 20:17回执任务 `6b2e592d344c8191a2ff978f92898897`仍enabled/active，计划20:17 +08；截至本次回读尚无run/result。
- 为覆盖20:27自然watchdog并让等待不阻塞其他任务，另建立20:37一次性回执任务 `Automation_da14722562ec8191b967937b0e2d8eba`，已回读enabled/active、next_run_time=20:37 +08；尚未执行，不能记为完成。
- 两个预约分别检查20:07与20:27自然schedule事件、业务receipt、runtime-data/U26跨workflow链、PR #75–#79状态，并按证据同步Issue/PR文档。均不dispatch/rerun/cancel、不合并、不改生产配置、不访问U08私有数据。
- 等待期间继续独立代码审查；预约创建成功不等于自然schedule或生产验收成功。


## 2026-12-25 20:02 +08｜OPS-RECEIPT-001执行入口差异复核

- 回读main的`ERRORS.md`与`docs/self_learning/receipt-driven-parallel-progress.md`：OPS-RECEIPT-001要求先核验回执、等待不阻塞独立任务、禁止空转、同步Issue/PR/PROGRESS/学习案例并回读；规则明确自动化集成未完成不得伪称自动触发。
- 对比main与PR #77精确HEAD的`ci/receipt_progress.py`：main仍以`bool(acceptance_met)`宽松转换，且未强制`next_action`及等待时的`next_check/fallback_route`；PR #77候选版改为严格JSON boolean、必填next_action、等待必须有复查点与备用路线，并显式输出安全边界。PR #77对应测试在精确HEAD Run 51769931907 / Job 160044591214的68 tests中通过。
- 结论：候选分支已把OPS-RECEIPT-001从文档规则向可测试入口推进；main尚未合入，不能宣称全局入口已升级。自动接入总调度器也仍未验收。


## 2026-12-25 20:06 +08｜T3/T2/T4审查意见复核关闭候选项

- T3（PR #76）：afterhours验收边界已明确为U14 producer receipt必须存在且success、latest事实日期/run_id与receipt一致；U22/U23/U26/U27四个消费者另行按当日新鲜输出验收。负例覆盖缺失U14 receipt、U14 failed、U14 latest与receipt/当日事实不一致。精确HEAD `8ed7fbd08d8e2adbb924606fb374383a910bdef6`，Run `51772715570` / Job `160053679722`，日志确认80 tests OK。
- T2（PR #78）：U13每条资金记录必须有vendor/source/amount_unit/flow_definition；每个窗口必须保持同一provider contract，跨provider/定义混合时标记mixed_provider_contract且净额为null；非CNY或未验证单位标记unit_unverified且净额为null。回归覆盖Eastmoney+CNY与Sina未知单位混合、Sina未知单位窗口、缺失provider contract。腾讯快照成交量板块单位修复仍在同一候选HEAD。精确HEAD `d9e6c5e6a76b271b250cd71b0e3f6bf7b27cdf11`，Run `51780567872` / Job `160078822809`，日志确认92 tests OK（含混合单位/未知单位负例及688/689快照单位回归）。
- T4（PR #79）：构造、run、close外围异常统一经`_exception_fields`输出error/error_type/error_frame；close失败不覆盖原始run失败，作为cleanup_error单独保留。新增constructor failure与close failure结构化回执测试。精确HEAD `b5c25410491ae70e03e0c6e0407be3e704ed5c08`，Run `51772978882` / Job `160054545950`，日志确认83 tests OK，两个新增异常测试实际执行通过。
- 本次复核结论：此前T3 U14边界、T2跨供应商单位聚合、T4构造/关闭异常的COMMENT意见，在当前候选HEAD均已有对应实现与负例测试；可标记为“候选代码已响应/CI已验证”，但不代表独立Reviewer已APPROVED或生产已验收。PR #76–#79仍Open/未合并；U26生产案例生成、runtime-data snapshot与下一独立workflow restore仍NOT_TESTABLE。
- 未改生产cron/策略/Secret/通知/runtime-data，未dispatch/rerun/cancel，未合并PR，未访问U08私有数据，未交易。


## 2026-12-25 20:17 +08｜20:07自然watchdog复核

- GitHub Actions REST按`event=schedule`查询北京时间19:55–20:30（UTC 11:55–12:30），`total_count=0`；包含20:07目标窗口仍未观察到自然schedule Run。结论：`SCHEDULE_EVENT_NOT_OBSERVED / ROOT_CAUSE_UNKNOWN`。没有Run，因此没有可检查的Job、Steps、Logs或catchup_plan；不将无Run记为failed/skipped。
- 因无本次afterhours Run，无法从本次执行核验U14 producer及U22/U23/U26/U27 consumer业务receipt、runtime-data新鲜度，亦无法证明U26正式`cases.jsonl`生成→snapshot保存→下一独立workflow restore链。该生产链继续标记`NOT_TESTABLE`，不得以候选测试代替生产证据。
- PR状态（本轮重新读取）：#75文档同步前HEAD `79e4d544f076ed154c44639d600c078f9b2fcd9e`，#76 `8ed7fbd08d8e2adbb924606fb374383a910bdef6`，#77 `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`，#78 `d9e6c5e6a76b271b250cd71b0e3f6bf7b27cdf11`，#79 `b5c25410491ae70e03e0c6e0407be3e704ed5c08`；五项均Open、未合并、mergeable=true，均以main为base（不是Git stacked branch）。
- 精确HEAD对应CI：#75本轮未检出PR CI run；#76 Run `51772715570` success（此前日志80 tests OK）；#77 Run `51769931907` success（68 tests OK）；#78 Run `51780567872` success（92 tests OK）；#79 Run `51772978882` success（83 tests OK）。CI成功只证明候选代码测试，不等于独立批准或生产验收。
- 独立Review：#75无review；#76–#79目前均只有COMMENTED记录，未见APPROVED。依赖仍按#76→#77→#78→#79→#75推进，但PR base均为main，依赖顺序不是分支堆叠关系。未经授权不合并。
- 下一检查点：20:37预约复核（核实其真实run/result；同时看20:27自然watchdog窗口）。等待期间不手动dispatch/rerun/cancel，不改生产cron/策略/Secret/通知/runtime-data，不访问U08私有数据，不交易。


## 2026-12-25 20:35 +08｜自然运行复核与集成状态变化

- GitHub Actions schedule窗口20:20–20:36出现20:22:42 Run `51784398273`，success；另有20:32:14 Run `51785570568`和20:32:37 Run `51785618099`仍in_progress。20:22 Run是temporary-intraday-live-observation，不是精确20:27 afterhours生产任务。
- 完成Run实际checkout branch/SHA：`gpt/p0-fact-lineage-20261222` / `3da7ff0232f31030d0d81514fb4f26e900fe0235`；run head SHA为`54c78a154a135ad7b135168c9a7794a649bb9eff`。runtime-data恢复2026-12-25 market_all快照5584 symbols。U14 producer、U22/U23/U26/U27消费者均success，然而全为mode=test，不是正式生产receipt。
- U26日志显示new_cases=11、library_total=11、verified.pending=11、written.total=0；没有`cases.jsonl`或snapshot保存证据，故正式案例持久化→runtime-data snapshot→下一独立workflow restore仍NOT_TESTABLE。日志未出现catchup_plan字段。
- PR #75–#79已全部merged，合并时间和merge SHA见Issue #74的20:35评论；本自动化未执行merge。Review仍无独立APPROVED证据，CI通过/合并均不等于生产验收。
- 20:32两个schedule run仍运行，日志接口暂报BlobNotFound；待下一次自然回执复核，不手动rerun。

### 20:32自然schedule完成回执补充（20:36 +08）

- Run `51785570568` / Job `160094791365`已success；实际checkout branch `gpt/p0-fact-lineage-20261222`，SHA `3da7ff0232f31030d0d81514fb4f26e900fe0235`，Run head `29c4238e152894934c993344aebad25622408b34`。
- runtime-data恢复2026-12-25 market_all快照5584 symbols；U14 `u14_market_feed-20261225203223-c3f06b`、U22 `u22_close_archive-20261225203532-6db8d8`、U23 `u23_daily_review-20261225203532-4f7252`、U26 `u26_learning-20261225203532-5b8fbe`、U27 `u27_display-20261225203537-f708b3`均success，但全部mode=test。
- U26 new_cases=11、library_total=11、verified.pending=11、written.total=0；没有cases.jsonl/snapshot证据，生产持久化闭环仍NOT_TESTABLE。日志未找到catchup_plan字段。
- Run `51785618099`与`51786011089`仍in_progress，尚未形成最终日志回执。详情见Issue #74 comment 8066333018。

### 2026-12-25 20:40 +08 后续回读纠正

- 20:32–20:36期间仍运行的三个隔离schedule现均已完成：Run `51785618099`（Job `160094941172`）、`51786011089`（Job `160096178477`）、`51786104717`（Job `160096480237`）全部SUCCESS。
- 三个Job均实际checkout `gpt/p0-fact-lineage-20261222` / SHA `3da7ff0232f31030d0d81514fb4f26e900fe0235`，并非Run head SHA `29c4238e152894934c993344aebad25622408b34`；三轮均为`mode=test`，恢复2026-12-25 market_all快照5584 symbols。
- 每轮U14/U22/U23/U26/U27均success。U26三轮均处理11个案例、全部pending；`written.total=0`不应解释为cases文件写入失败：该字段统计的是UnitStore新增事件数，不是cases.jsonl行数。代码审查发现`UnitStore.record_finding()`对首次raw输入先插入raw，再重复插入同一唯一键，导致首次插入成功但返回None、回执计数为0。该计数缺陷已另开PR #84最小修复并添加回归测试；U26正式生产案例文件跨workflow保存/恢复仍因这三轮均为test模式而未被生产回执验证。
- 不再将这三轮标记为in_progress；它们是隔离测试成功证据，不是afterhours生产workflow自然触发或生产持久化证据。


## 2026-12-25 原始发现箱写入回执计数修正（PR #84）

- 根因：`UnitStore.record_finding()`首次写入业务箱前会先登记`raw`；当输入箱本身就是`raw`时，旧逻辑随后再次插入相同唯一键，第二次插入被忽略并返回None，导致真实首次写入被回执统计为`written.total=0`。
- 最小修复：首次输入箱为`raw`时，直接返回首次插入的事件ID；重复raw仍按“只记一次”返回None，不改变箱体状态机和其他单元业务规则。
- 回归测试：新增`tests/test_store_raw_finding_write_count.py`，覆盖首次写入返回ID、数据库只存在一条事件、重复raw不重复计数。
- 验证：本地隔离SQLite逻辑复现通过；GitHub Actions精确PR HEAD CI尚待回执，不提前标记完成。
- 不改生产调度、策略、runtime-data或私有数据。
