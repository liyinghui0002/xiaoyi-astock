# 2026-12-25｜只读运行复核与治理深化独立审查

## 0. 原始材料与审查身份

- 原始材料：用户提供的《xiaoyi_astock_readonly_recheck_20261225(1).md》，已完整读取221行。
- 原始材料自述：分析人“豆包 MainAgent（李英辉侧只读复核）”，回读时间2026-12-25 07:54 Asia/Shanghai。此为文档署名，未通过Doubao平台身份接口独立认证。
- 本次独立复核：GPT；没有调用第二模型/外部Doubao私聊。
- 仓库：liyinghui0002/xiaoyi-astock。
- main HEAD：9e456c458e20e2417fabc6244d5cd32302fb9c8e。
- runtime-data HEAD：580478ba518fcfcd58912670f5025d20549915bc。
- 核查内容：Issue #72/#74、PR #75–#79、旧PR依赖、主分支代码、候选PR差异、Actions原始日志、runtime-data输出、U27简报、U13/U14历史事件。

## 1. 总结结论

Doubao原始报告的总体方向基本正确：D1–D7和N1–N3/N5/N6均有代码、数据或日志支撑；D8按基线预热/insufficient_history处理是合理的；N4属于尚未到期的时间窗口，不是故障。

本次发现两项需要补强的独立异议：
1. #76 afterhours验收仍可能假绿：未校验每个latest输出的run_id是否与receipt.run_id一致，也没有逐章节核验U27简报输入的新鲜度。
2. #78 U13 VWAP代理仍依赖“腾讯累计成交量单位为手”的假设；50%偏离护栏只能拒绝极端值，不能证明供应商字段单位正确。

## 2. D1–D9交叉核验

| 编号 | 原始判断 | 本轮证据与结论 | 剩余工作 |
|---|---|---|---|
| D1 | 坏JSON/空响应导致U01/U02/U03整单失败 | main core/httputil.py仍直接json.loads(txt)；旧日志有JSONDecodeError。#76候选加入异常隔离与测试，尚未合入main。 | 归一FetchError、schema校验、源异常回归、精确HEAD CI、Review与生产回执。 |
| D2 | afterhours复盘/学习/简报漏跑或被误判完成 | main catchup_plan没有afterhours消费者新鲜度验收；12-24 U22/U23/U26/U27 outputs均有同日版本，brief存在；但brief部分章节仍引用12-23/12-21。#76候选已增加输出日期与路径检查。 | 补receipt.run_id与latest.run_id绑定；对brief每个章节记录source unit、published_at、data_date/fact_date并标stale_input；不可只检查文件非空。 |
| D3 | U26案例未跨workflow持久化 | runtime-data U26目录只有state.sqlite，无cases.jsonl；#77候选增加snapshot白名单。 | 真实生产生成cases.jsonl、save到runtime-data、下一workflow restore并核对同一案例内容/hash。 |
| D4 | U13 VWAP异常值 | U13 events反复出现9974.03%、10175.3%等偏离；U14 12-23 800/5583、gap 4783，12-24 5583/5583、gap 0。#78 75项测试通过。 | 核验Tencent cum_volume单位、成交额/成交量换算和供应商契约；代理资金流不等于真实主力净流；保留负例和UNKNOWN。 |
| D5 | 在途能力未形成main闭环 | #76–#79仍Open/未合并；main缺少候选PR中的相应实现。 | 按共享文件和依赖顺序逐项集成，每一步刷新后续分支。 |
| D6 | 旧PR重复/陈旧 | #4/#62、#59/#67、#31/#70等旧候选仍Open；#51/#52/#56与#63/#64/#66存在旧父线/重复路径。 | 建立保留/替代/重复映射；未获Owner批准不关闭旧PR。 |
| D7 | 事实血缘不足 | main core/facts.py无fact_id/fact_version/consumed_fact_ids；#79候选增加血缘，60项测试通过。 | 生产单元必须输出实际消费fact_id/version的receipt，并能跨单元追溯。 |
| D8 | U28 broad_events=0 | runtime-data latest 2026-12-24 17:08:31，early_watch为空、broad_queue_pending=0。Doubao原报告记录SQLite market_history=16748、broad_events=0、broad_queue=0；本轮未解析SQLite二进制，数据库计数仍标为原报告陈述。 | 保持warming_up/insufficient_history；满20个交易日基线后再判断阈值或实现问题。 |
| D9 | 时区文档不一致 | core/clock.py采用Asia/Shanghai；历史文档有Asia/Taipei/UTC。 | 新文档统一Asia/Shanghai，历史记录保留原时区并注明转换，不静默改写。 |

## 3. N1–N6交叉核验

- N1状态混用：成立。必须区分docs_only、branch_candidate、ci_pass、production_receipt、merged_main、closed，并绑定SHA/Run/Job。
- N2简报陈旧输入：成立。12-24简报主线/补涨仍引用12-23 16:42结果，风险提示引用12-21 23:37结果。
- N3日志保留不足：成立。runtime-data可见日志仅ci_watchdog_20261225_041906.json，状态skipped、catchup_plan和receipts为空；snapshot.py只复制started_at为当日的ci_*.json。
- N4周度窗口：合理。weekly应在周五15:40 Asia/Shanghai后验收；本轮核查时为08:40，不能提前判失败。
- N5 PR依赖：成立但需补共享文件关系。#77与#78共同修改.github/workflows/test-pre-layout.yml；#76与#79共同修改ci/run_group.py，且#79分支包含与#76相同的afterhours helper。
- N6隔离Run不代表main：成立。Run 51586407187 / Job 159440791868实际checkout gpt/p0-fact-lineage-20261222，SHA 3da7ff0232f31030d0d81514fb4f26e900fe0235，且运行mode=test；不是main生产回执。

## 4. 当前PR状态与推荐集成路线

- #75：文档审计PR，Open、未合并。
- #76：D1/D2，70 tests通过，Open、未合并、正式Review=0。
- #77：D3与OPS-RECEIPT-001，60 tests通过，Open、未合并、正式Review=0。
- #78：D4，75 tests通过，Open、未合并、正式Review=0。
- #79：D7/G3，60 tests通过，Open、未合并、正式Review=0。
- 旧#4/#31/#59/#62/#63/#64/#65/#66/#67/#69/#70/#71/#73仍需按真实依赖映射，不能批量合并。

推荐顺序：#76 → #77 → #78 → #79；每一步集成后刷新下一PR，特别是#77/#78共享workflow文件、#76/#79共享run_group.py。#75文档PR需要独立Review；可先后合并，但无论何时集成都必须刷新PROGRESS和冲突文件。

## 5. G1–G4治理深化的理论依据

**目标不是建立中央决策器，而是补齐跨单元可观测性。** 小艺蓝图要求每个单元独立运行、独立评分、独立留痕；公共共享池只承担事实/输出共享，协调层只能观察、提示和记录，不得否决单元结论。

- G1调度/单元清单：从registry派生unit/cycle/group/uses_facts/outputs/expected window，核对cron、SCHEDULE_MAP、GROUPS、workflow dispatch与watchdog。
- G2回执liveness：不仅检查“workflow启动”，还检查unit status、coverage、facts/events/outputs、data_date、source_timestamp、published_at和补跑回执。
- G3事实血缘与质量：稳定fact_id/fact_version；单元回执记录真实消费版本；指标需单位/分母/离群值检查；历史重建不得冒充当时消费。
- G4学习/变更/通知状态：案例生命周期与成熟窗口；PR/Run/规则版本/人工批准留痕；通知outbox区分accepted/delivered/failed/unknown，默认关闭。

护栏：不汇总覆盖单元独立评分；不建立中央推荐/否决/全局门禁；生产者失败不阻断无依赖单元；消费者对旧事实只标stale/partial；不自动改策略、阈值、权重、cron、持仓；不触碰U08私有数据。

## 6. T1–T5额外状态核对

Doubao T1–T5是独立认领范围，不与Issue #74混为一项：
- T1预约automation 6b2d7d98a74c8191804e09daa40c6e6a实际paused/disabled，next_run=10:55、last_run=null；未授权前不擅自启用，不能把计划时间当运行回执。
- T2 PR #42 Draft/Open，HEAD 1f9475a544ec7a36a34161ba20ce9326c7735371，270 ahead/0 behind；未合并。
- T3 PR #51/#55/#56 Draft/Open并依赖#42；旧#52不可与#56重复整合。
- T4 PR #54/#57 Draft/Open；外部AI生产接入仍缺身份认证、只读ACL、独立research Runner、网络出口deny和跨Runner归档。
- T5 ai-cloud-workstation PR #136 Draft/Open，HEAD 57ad415e37a7a6324132884373ba641b69be6113，23 ahead/0 behind，仅184行评估文档；mergeable=true，但只有COMMENTED、无正式APPROVED review。

## 7. 本轮已做与未做

已做：读取Doubao原始报告全文；复核Issue #74、PR元数据、候选代码、历史Actions job日志、runtime-data输出和U27简报；识别#76新鲜度验收缺口与#78供应商单位假设；核对T1预约自动化实际paused状态。

未做：未合并PR；未修改main/runtime-data生产代码或配置；未启用T1 automation；未触发T1自然schedule审计；未解析U28 SQLite二进制；未调用Doubao平台私聊或身份验证接口；未进行交易。

## 8. 后续执行清单

1. #76补run_id绑定与简报分节新鲜度；测试陈旧分节、receipt/latest错配。
2. #77真实验证cases.jsonl save/restore跨workflow。
3. #78核验Tencent累计成交量单位和供应商字段契约；保留UNKNOWN与负样本。
4. #79验证真实消费receipt与fact_id/version对应。
5. 逐项清理旧PR依赖关系，保留历史，不擅自关闭。
6. T1到窗口后核对自然schedule与watchdog事件；当前automation paused，不提前宣称成功。
7. 每完成一项更新PROGRESS、对应自学习记录、Issue/PR评论，并写后回读。

## 9. T1审计artifact复核

- 读取Run 51332210677 artifact 17662452517（u28-runtime-sqlite-audit-51332210677.zip）。ready_for_t1=false；sqlite_integrity_ok/normal_mode/run_success/same_day_fact_date/broad_snapshot_rows_written_positive/sqlite_row_matches_receipt/receipt_is_same_day为true，但prelayout_within_1025_window=false、three_watchdog_windows_present=false。
- 实际U28 run started_at=2026-12-23 16:57:02，不在10:25–10:45窗口；broad_snapshot_rows_written=5583、broad_path_status=warming_up、broad_baseline_ready_count=0；三个预期watchdog窗口均未匹配。故该artifact正确说明当日不满足T1就绪条件。
- 代码审查发现：sqlite_row_matches_receipt没有比较SQLite run_id与unit receipt run_id，也未明确校验receipt mode=normal；watchdog检查只确认容差时间内有receipt，不验证status=done/success或catchup_plan内容。需要补四类回归：wrong run_id、wrong mode、skipped watchdog、missing catchup group。
- 当前PR #60 HEAD 707e661无CI、26 behind main；request/trigger仍为12-23，自动化paused。此处只读复核，未改生产数据。

## 10. 2026-12-25盘前schedule业务回执复核

- 真实schedule Run 51694664167 / Job 159801284520 的GitHub job conclusion=success，但run_group.py实际输出group=watchdog、status=skipped、catchup_plan=[]、receipts=[]；这属于“调度器成功执行并判断不补跑”，不是业务单元成功。
- runtime-data HEAD 769e6d55047dab81341ed9ae191dac752c446434；日志ci_watchdog_20261225_041906.json、ci_watchdog_20261225_083256.json均skipped且无receipt。U22/U23/U26/U27 latest仍指向12-24 22:48附近；不能据此认定12-25盘前单元已运行。
- 维修PR最新状态：#76/#77/#78/#79各自当前HEAD精确CI success（Runs 51691317893/51691181340/51691942781/51691977505），但对当前main d144bfd71369099460d3bd0bdf15070fc773aac2均2 behind、无独立Review、未合并。#75文档PR 20 ahead/0 behind，无CI/独立Review。
- 规则：workflow/job success ≠ business group receipt success；watchdog skipped + receipts=[]必须保持“没有业务执行回执”，不能写成系统已跑完。对照当天计划窗口和每组最新有效receipt，未完成的组应在合法补跑窗口内安排补跑；不擅自改cron或业务策略。

## 11. 维修PR安全追平与新HEAD CI

- 证据：main HEAD d144bfd71369099460d3bd0bdf15070fc773aac2与旧基准9e456c458e20e2417fabc6244d5cd32302fb9c8e的Git tree SHA完全相同（4abf5c945eb9f78d9c851887ff8f9321d10a1e87），main仅有审查文档添加后撤回的净零树变更。
- 因此用PR head作为第一父、当前main作为第二父、保持PR原tree不变，创建非强推merge commit；#76/#77/#78/#79各自tree SHA未变，分支ref以expected_sha非强推更新成功。
- 新HEAD：#76 43be029a4cede7e56a9150d7d17ce04092ae08c5；#77 dbe3e475bd32db514bf8d680fb3da09e0ceb625b；#78 2a5e4aa633797354c657537526df73f43b457615；#79 145edcfb55a5dc599552933960114104d22264ff。四条PR对main均0 behind、mergeable=true、仍Open/未合并。
- 精确CI回执：#76 Run 51703689385 / Job 159830903371，70 tests OK；#77 Run 51703701847 / Job 159830944349，60 tests OK。#78 Run 51703713168、#79 Run 51703724132当时in_progress，10:10预约回读。
- 此次只刷新分支祖先关系，不改变PR代码树、不合并PR、不改变生产配置。CI成功仍只属于分支验证，不等于main生产上线；四条PR均待独立Review与生产验收。

## 12. 四条维修PR新HEAD CI全部通过

- #76 HEAD 43be029a4cede7e56a9150d7d17ce04092ae08c5，Run 51703689385 / Job 159830903371，70 tests OK。
- #77 HEAD dbe3e475bd32db514bf8d680fb3da09e0ceb625b，Run 51703701847 / Job 159830944349，60 tests OK。
- #78 HEAD 2a5e4aa633797354c657537526df73f43b457615，Run 51703713168 / Job 159830980524，75 tests OK。
- #79 HEAD 145edcfb55a5dc599552933960114104d22264ff，Run 51703724132 / Job 159831017319，60 tests OK。
- 四条PR的精确HEAD均与对应CI run head_sha一致，四个job steps完整，测试输出明确为Ran N tests / OK。四条PR均0 behind当前main、mergeable=true、Open/未合并、独立Review=0。
- 265 tests是分支候选验证，不是main生产上线；仍按#76→#77→#78→#79依赖顺序逐条审查与集成，且每次集成后重验消费者。

## 13. watchdog auction窗口边界纠正

main ci/run_group.py catchup_plan()明确auction补跑窗口为09:20–09:40。09:47 watchdog已出窗，因此只能补premarket（08:40–12:00）和符合75分钟节流的intraday（09:35–14:30），不能补auction。竞价组出窗后不补历史竞价，是U17时段设计，不应误报为watchdog漏补；若09:20 schedule丢失，应单独记窗口错过。daily从10:15开始，prelayout从10:25开始进入catchup窗口。

## 14. 09:50盘中回执检查结果

- 截至09:50，GitHub schedule事件最新仍为08:32 Run 51694664167；09:47预期watchdog run尚不可见。runtime-data HEAD未变：769e6d55047dab81341ed9ae191dac752c446434。
- 12-25 04:19与08:32两份watchdog JSON均skipped、catchup_plan=[]、receipts=[]。U22/U23/U26/U27 latest仍为data_date=2026-12-24，run_id集中在12-24 22:48附近；无12-25盘前/盘中组业务回执。
- 根据main catchup_plan代码，10:07窗口若watchdog正常运行，premarket可补（08:40–12:00）、intraday可补（09:35–14:30且满足75分钟节流）；auction 09:20–09:40已出窗不补；daily 10:15开始，prelayout 10:25开始。此为预期窗口，不是已执行结果。
- 未修改cron/策略/Secret、未手动替代自然schedule、未触发交易/通知。下一自然检查点10:07，继续并行处理其他任务。


## 2026-12-25 09:54｜09:47 watchdog预期窗口后盘中回执复核

- GitHub Actions schedule查询截至北京时间09:54：今日最新且唯一的 `xiaoyi-scheduled-run` 仍为 Run `51694664167`（run #37，created 08:32:47，head main `9e456c458e20e2417fabc6244d5cd32302fb9c8e`）；09:47预期窗口没有新的schedule run。该Run Job `159801284520` 全部steps success，但日志明确 `group=watchdog`、`status=skipped`、`catchup_plan=[]`、`receipts=[]`，原因“今天计划内的组均已运行或不在补跑窗口，无需兜底”。这是watchdog流程成功执行并跳过，不是业务组成功。
- runtime-data HEAD仍为 `769e6d55047dab81341ed9ae191dac752c446434`。当日仅有 `ci_watchdog_20261225_041906.json` 与 `ci_watchdog_20261225_083256.json` 两份watchdog记录；二者均skipped、catchup_plan为空、receipts为空。08:32 Run artifact成功上传，仅836 bytes，包含的也只有两份watchdog回执；没有新增业务组receipt。
- 业务输出回读：U01 latest仍为2026-12-23；U13 latest为2026-12-24 16:43；U14 latest为2026-12-24 22:48；U18 latest为2026-12-24 16:43；U22/U23/U26/U27 latest均为2026-12-24 22:48附近。故截至09:54没有12-25当日premarket/auction/intraday真实业务完成回执。
- 分窗口判定：08:40 premarket未见有效当日业务组receipt，不能判通过；09:20 auction窗口（09:20–09:40）已错过，未见竞价receipt，09:47 watchdog也不会补历史auction；09:35 intraday未见当日receipt，09:47 watchdog预期run本身缺失，当前没有catchup_plan实际运行结果可确认。不得把schedule/job success当业务完成。
- 下一合法观察点：按main现有catchup窗口规则，10:07 watchdog若真实触发，可评估补跑premarket（08:40–12:00）与符合75分钟节流的intraday（09:35–14:30）；auction不回补。10:15起daily进入补跑窗口，10:25起prelayout进入窗口。以上是代码窗口推导，不代表已排队或已执行。
- 本次只读；未手动dispatch、未重试、未修改cron/策略/Secret/真实通知，未访问U08私有持仓。独立任务继续，不因09:47窗口缺失而阻塞。


## 2026-12-25 10:08｜预约回执：10:07调度缺失与维修PR日志验收

- 重新查询main对应schedule事件：今日仍仅见08:32 Run 51694664167；09:47及10:07附近均未发现新的schedule/watchdog Run。10:07查询为空，没有Job/steps/logs，也没有业务组receipt；不得把“未出现”写成watchdog skipped，更不能写成业务成功。
- runtime-data HEAD仍为 769e6d55047dab81341ed9ae191dac752c446434，未出现10:07新快照或业务回执。08:32 watchdog的已知状态仍是job success、业务status skipped、catchup_plan=[]、receipts=[]，只证明兜底流程执行后判定无需补跑。
- #76–#79精确HEAD日志复核：#76 Run 51703689385 / Job 159830903371，70 tests OK；#77 Run 51703701847 / Job 159830944349，60 tests OK；#78 Run 51703713168 / Job 159830980524，75 tests OK；#79 Run 51703724132 / Job 159831017319，60 tests OK。各自测试步骤成功，日志均有Ran N tests/OK。
- 四条PR均基于当前main d144bfd71369099460d3bd0bdf15070fc773aac2，0 behind、mergeable=true、Open/未合并，正式独立Review=0。CI成功仍是候选分支验证，不是main生产验收。
- #76 afterhours仍未绑定receipt.run_id与latest.run_id，也未逐章节输出简报来源及published_at/data_date/fact_date/stale_input；其当前patch仅做同日data_date、brief非空和路径安全检查。#79共用helper也含此缺口。D2继续未闭合。
- 处理边界：未合并、未触发生产补跑、未改cron/策略/Secret/通知，未访问U08私有数据。等待10:07回执未阻塞其余CI日志与文档同步工作。

## 2026-12-25 10:39｜U28自然调度回执缺失与PR76负例审查

- 10:20–10:55（北京时间）Actions查询未发现10:25 schedule或10:27 watchdog；10:47 watchdog在本次检查时尚未到点。最近schedule为08:32 Run 51694664167，Job 159801284520虽SUCCESS，但业务回执group=watchdog/status=skipped/catchup_plan=[]/receipts=[]。
- runtime-data当前HEAD 769e6d55047dab81341ed9ae191dac752c446434，提交时间2026-12-25T00:32:57Z；U28 latest仍是2026-12-24 17:08:31，run_id u28_pre_layout-20261224170453-73f910。U28 state.sqlite/latest.json blob未变化；10:25没有业务运行，因此本次快照写入行数为0。SQLite总行数未解读。没有10:25 run可验证跨workflow restore。
- U28状态记为WAITING_RECEIPT；下一检查点10:50回读10:47 watchdog与业务产物。未手动dispatch或更改cron。若继续缺失，按现有catchup窗口检查合法补跑并并行处理其他PR。
- PR #76代码HEAD 5ecb7212d24ddcfdf71bff90bf44bdda5680a569，Run 51710319692 / Job 159852681170 SUCCESS，74 tests；实际checkout merge ref HEAD 742f8065c5c9746061b961d36dc2d0d8c9f789c7。#79同步HEAD 653e791b4fabbccb4263404f26765e5f9ccb3801，Run 51710488876 / Job 159853227955 SUCCESS，74 tests。
- #76现有负例覆盖run_id错配/缺失、章节元数据缺失、UNKNOWN事实日期、旧data_date、单元失败、test模式、brief缺失与路径安全。剩余缺口：没有明确测试来源data_date/fact_date落后时stale_input=true写入并保留在简报；也没有来源unit/run_id与U27消费快照错配测试。helper允许true/unknown状态通过，因此需明确“标记后可发布”还是“陈旧输入阻止afterhours完成”的业务契约。
- 状态：U28 WAITING_RECEIPT；#76审查完成、契约待确认；PR #76/#77/#78/#79均候选分支，未合并、未生产验收。
- current_task=U28 10:47 watchdog回执；next_task=10:50回读，若缺失则转#78供应商单位契约/#77持久化；waiting_tasks=U28业务receipt、快照行数与restore、#76 stale-input契约、#77生产cases.jsonl；blocked_owner_actions=目前无，只有业务契约确认或合并/生产变更时需Owner批准。
- 保护边界：不手动替代schedule，不改cron/策略/Secret/通知，不访问U08，不写生产runtime-data。


## 2026-12-25 10:41｜PR #77生产持久化接力复核

- PR #77 HEAD d5b30d088f637c32303504a1e7357dbcea565b94，Run 51710860230 / Job 159854436924 SUCCESS，63 tests；实际CI checkout merge ref HEAD 7dd21c0bda5d1bf1d8fe86303b620d20819f56ce。
- PR候选ci/snapshot.py把U26生产cases.jsonl加入allowlist；临时Git仓库端到端测试验证stage→push→新workflow restore同一case内容，test/cases.jsonl和U08目录排除。此证据只证明隔离测试逻辑。
- runtime-data HEAD 769e6d55047dab81341ed9ae191dac752c446434完整树显示data/units/u26_learning仅有state.sqlite（blob 0598500fa32bc1015de876fbfbb83529b937fff8），无正式cases.jsonl。生产持久化与真实跨workflow restore仍未完成。
- 状态：#77 branch_candidate/ci_pass；生产cases.jsonl和后续workflow restore为WAITING_RECEIPT。下一次自然U26产生案例后回读文件、case key/revision与后续workflow恢复；不手工写runtime-data或手动触发生产。
- current_task=U28 10:47 watchdog回执；next_task=10:50回读，之后等待自然U26新案例并验证restore；waiting_tasks=U28 receipt、#76 freshness契约、#77生产cases.jsonl及restore；blocked_owner_actions=目前无，生产合并/配置仍需审批。


## 2026-12-25 16:27｜小艺工作模式：全盘断点复核与跨系统经验

### 复核证据
- 当前小艺main `d144bfd71369099460d3bd0bdf15070fc773aac2`；runtime-data `6101f3f31bc1a9cd1cc5eee88bf7c8759255cd87`；schedule Run `51751870745` / Job `159986407216`实际checkout SHA与workflow head均为`d144bfd71369099460d3bd0bdf15070fc773aac2`。
- 运行工作流成功完成162文件、18.0MB runtime-data快照回传；U14全市场快照覆盖5584只，U21写入10条观察；watchdog catchup为daily/close。U28没有当日prelayout receipt，latest仍为12-24，SQLite blob不变；因此U28业务成功、当日快照新增行数和跨workflow恢复均不能宣称通过。
- U26生产cases.jsonl仍未进入runtime-data；PR #77候选测试不能替代生产生成/后续workflow恢复。
- PR #76–#79精确HEAD CI分别为76/66/76/76 tests OK；全部Open/未合并。#78仅单只茅台单时点支持成交量手数假设；跨板块契约仍UNKNOWN。

### 豆包T1–T5的现状分层
- T1 U28自然schedule与跨workflow SQLite验收：WAITING_RECEIPT。
- T2 watchdog生产者先行PR #56：候选测试已过，Draft/未合并/未生产验收。
- T3 PR #51/#55：候选测试已过，仍依赖#42父线，Draft/未合并。
- T4 多AI协作：协议与比较候选存在，但Doubao身份、独立会话、accepted/started receipt、read-only ACL和research runner未验证；不伪造第二模型调用。
- T5 中央协调评估：PR #136仅文档候选，必须保持只读协调层，不升级为中央门禁/评分/交易决策。

### 通用学习规则（本轮复核确认）
1. 每次续接同时读取当前main、运行分支、runtime-data和任务看板；历史回执只用于定位，不能替代当前SHA。
2. 对自动化严格分层：workflow event → job/steps → 实际checkout SHA → 单元receipt → runtime-data commit → 下一workflow restore。任一层缺失，只能标明该层WAITING，不得向下推断成功。
3. 回执等待先登记`current_task/next_task/waiting_tasks/blocked_owner_actions`，然后并行推进无依赖任务；不重复空等。
4. 只在确实拥有证据时写明行数、数据日期、写入量；SQLite二进制未解读时明确行数UNKNOWN。
5. PR依赖链先看父线当前SHA和文件重叠；测试成功、mergeable和文档完成都不等于合并/生产上线。
6. 跨AI来源必须保留来源归属；没有可验证会话身份和接受回执，不把用户提供的豆包任务记录说成已调用豆包。
7. 每次完成一项都同步更新小艺PROGRESS/概览、自学习记录和关联Issue，再逐项回读；等待项不得阻塞独立任务。

### 下一阶段任务
- 首要：U28自然prelayout生产receipt与U26 cases.jsonl/restore闭环；不手动替代自然schedule。
- 并行：#76–#79按依赖顺序完成独立Review和生产验收准备；#78取得科创板/深市同时间样本；#42/#56父子分支按当前main重核。
- 全局学习：以ai-cloud-workstation当前main `5dc0ac3bf0de3d886be9a0e222620332af6e3414`为准，canonical task index仍是12-24快照且inventory_complete=false；PR #105/#114为旧候选，优先审查当前#137/#139/#150/#151的依赖和最新SHA。


## 2026-12-25 16:29｜供应商单位契约审查经验

- 复核PR #78发现source adapter将Tencent minute/query原始累计量/累计额直接输出，未附单位元数据；消费者U13对所有证券固定乘100计算VWAP。
- 单样本价量自洽只能支持该证券/该时点假设，不能证明全市场单位契约。偏差阈值是异常检测，不是单位验证；单位未知必须保留UNKNOWN，不能靠阈值自动推断。
- 后续供应商审查应分开验证volume与amount单位、市场/证券类型、原始响应时间、fact_date和字段版本；跨板块同时间正例与单位不一致/缺字段负例应成对覆盖。
- 已将具体发现和最小修复建议写入PR #78评论；本轮只审查，不改供应商代码、阈值或交易策略。


## 2026-12-25 16:31｜U26持久化链路的双根因区分

- U26生产cases.jsonl缺失不能只归因于snapshot.py：需同时核对单元是否自然执行、是否在执行前触碰/创建文件、snapshot allowlist是否包含该文件、runtime-data commit是否包含、下一workflow是否真实restore。
- 今日workflow runs中没有15:10 afterhours事件；15:06 watchdog catchup只含daily/close，16:02 delayed schedule实际解析为close，故U26没有业务receipt。与此同时main snapshot allowlist也不包含cases.jsonl，PR #77候选才补入该路径。
- PR #77的临时git测试只证明候选代码的stage/restore机制，不等于生产afterhours已触发、文件已生成、快照已提交或下一workflow已恢复。
- 后续按五层验收：自然调度→U26业务receipt/文件生成→runtime-data持久化→下一workflow restore→内容/哈希一致。缺层即等待，不用手动dispatch掩盖自然调度缺口。


## 2026-12-25 16:53｜续接复核：认领先行、旧PR去重、证据分层
- 先回放全局claim JSONL并检查活动租约；存在有效同scope claim时沿用，不重复创建重叠claim。租约过期后新任务才新建claim，不能倒填时间。
- PR维护先比较当前main SHA与每个PR的base/head；旧分支dirty或大幅behind时，优先定位当前main上的替代PR，不盲目合并旧分支。
- schedule验证必须读真实run/job/runner/steps/checkout SHA，并继续核对单元receipt、runtime-data提交和下一workflow restore；任何上游SUCCESS不得推断下游业务完成。
- 无steps/runner_id=0归类PRE_RUNNER/NOT_RUN，停止同类无证据重试；继续其他独立任务，并保留预约检查点。
- 当前实例：小艺U28自然schedule缺失与U26 cases文件缺失是独立问题；PR #77快照白名单修复不解决自然afterhours未触发。PR #78单样本不构成全板块单位契约。
- 任务板快照若未刷新或inventory_complete=false，必须标注快照时间和未知外部队列，不将配置仓Issue清单说成全局完整库存。


## 2026-12-25｜共享文件集成审查与多线并行规则补充

- 不能只看PR列表或单条CI；必须对共享文件逐项比较精确blob和内容，判断是相同实现、字段扩展还是路径集合扩展。
- 本次#76/#79 afterhours检查测试与U27展示文件相同；#79只在分组receipt中扩展consumed_facts/error_type/error_frame。#78的sources.py包含#76 schema guards并增加Eastmoney适配器；#78测试工作流包含#77 U26路径并扩展U13/U14路径。
- 因此按#76→#77→#78→#79顺序集成，并在每一步后重读文件、测试；不得并行合并共享文件PR，也不得把建议顺序写成已执行。
- 自学习仓PR #150/#151虽落后9提交，但变更路径分别为治理文档与Cloud Vault/任务索引代码，适合拆成两条当前main上的独立迁移；#137/#139落后454提交，必须模块级提取，禁止整支rebase。
- 任务索引`inventory_complete=false`时，任务认领只覆盖已配置仓可见范围；外部队列继续标UNKNOWN。等待外部回执期间，继续无依赖的代码审查、模块盘点和文档同步。


## 2026-12-25 17:05 +08（Run 51759454895）｜自然运行恢复后的分组业务回执

- 最新自然schedule Run `51759454895` / Job `160010978744`，head/main SHA `d144bfd71369099460d3bd0bdf15070fc773aac2`，workflow SUCCESS；steps完整执行，非PRE_RUNNER。
- 实际运行参数：group=`daily`、mode=`normal`、phase=`afterhours`、trade_day=true。运行恢复了runtime-data中76份facts；分组receipt仅包含U03/U04/U05/U07/U10，五单元均status=success，fact_date=2026-12-25；日志没有U26/U28条目。
- 快照保存成功：164个文件、18.6MB，runtime-data新提交短SHA `31eb08a7`；完整分支HEAD回读为`31eb08a755753fca1415b769d0fecd579052e31b`。报告步骤显示“无新报告”；CI回执artifact ID `17838816568`，SHA256 `63b72b3bfeea58826ffb094776b3b8ee8f4c1bb3a9f83c582c8ef8a77f0705a8`。
- 本轮runtime-data树中U28 latest/events仍为12-24旧输出；U26 latest/events仍为12-24，生产`data/units/u26_learning/cases.jsonl`仍不存在。故该成功schedule只证明daily组五单元运行和快照保存成功，不代表U28 prelayout或U26 afterhours业务运行成功。
- 下一动作：保持U28/U26各自自然调度预约检查点；期间继续PR #76–#79审查/集成准备和全局自学习PR #152/#153迁移验证。不得用daily组成功替代U28/U26专属receipt，也不手动dispatch补造生产回执。
- 未执行：未手动dispatch/rerun、未修改cron/策略/Secret/通知、未合并PR、未写生产runtime-data；本次runtime-data保存由自然schedule自身完成。


## 2026-12-25 17:16｜并行复核补充

本轮重新核验小艺维修PR #76–#79：共同base为main `d144bfd71369099460d3bd0bdf15070fc773aac2`；四条PR均Open、mergeable=true、无正式Review。精确merge-ref CI日志分别确认76/66/76/76项单测实际执行并OK。共享文件依赖维持#76→#77→#78→#79分步整合，不自动合并。

并行核验ai-cloud-workstation当前main候选PR #152/#153/#154：均Open/Draft/mergeable；最新对应job均无steps，日志BlobNotFound，统一标记PRE_RUNNER_UNKNOWN / TESTS_NOT_RUN / ROOT_CAUSE_UNKNOWN。旧PR #150/#151不再作为当前主线验证入口；不重复空重试。当前有效claim `gpt-xiaoyi-cloud-parallel-continuation-20261225-0902`仍在租期内，继续沿用。


## 2026-12-25 17:20 +08｜U28/U26预约回执检查点确认

- U28预约 `6b2e2f83e3088191bf412ebeebc2ce78`：is_enabled=true、schedule_status=active、next_run_time=2026-12-28 10:40 Asia/Taipei、last_run=null。
- U26预约 `6b2e2f89cfdc81918efde2be04a4ca00`：is_enabled=true、schedule_status=active、next_run_time=2026-12-28 15:25 Asia/Taipei、last_run=null。
- 两项均为只读回执复核，不会手动dispatch或写生产数据；缺回执时记录WAITING_RECEIPT与fallback_route，继续其他无依赖任务。它们是预约检查，不是U28/U26业务已经运行的证据。


## 2026-12-25 17:22｜自然运行复核与等待分流

自然schedule Run 51759454895 / Job 160010978744是daily组，U03/U04/U05/U07/U10成功；不能误记为afterhours或U26回执。Run 51758557429没有U26 receipt。U28自然prelayout Run 51761559724成功，68条写入（watch37/candidate19/recommend12），80只K线成功、5584行全市场快照保存，baseline仍warming_up。

runtime-data commit 31eb08a755753fca1415b769d0fecd579052e31b包含U26 state.sqlite/latest/events，但不含生产cases.jsonl；latest仍为2026-12-24，new_cases=15。U26 afterhours自然回执/生产cases/下一workflow restore分开验收。PR #77候选代码已有66项测试通过，仍Open未合并。

U26预约17:47只读回执检查；其间并行继续PR #76–#79审查准备及自学习#152–#154 Runner问题之外的独立任务。无PR合并、生产写入、手动dispatch/rerun或私有持仓访问。


## 2026-12-25 18:49 +08｜四项审查回应与Runner证据复核

- #76 afterhours边界：HEAD `8ed7fbd08d8e2adbb924606fb374383a910bdef6`，Run `51772715570` / Job `160053679722`，精确HEAD测试步骤SUCCESS，日志 `Ran 80 tests`。U14是producer，仍要求success receipt、run_id绑定latest、当日market_all且quality=ok；U22/U23/U26/U27是四个输出consumer。自然afterhours生产receipt仍待。
- #77 U26快照隔离：HEAD `31cdf2481378c2fe67e2b9ae6c8a981835bb8fbf`，Run `51769931907` / Job `160044591214`，`Ran 68 tests` / OK。拒绝symlinked units根、unit目录和白名单文件，resolve必须留在unit目录；含U26 cases.jsonl/目录指向U08私有路径负例。runtime-data无生产cases.jsonl，跨workflow restore NOT_TESTABLE_YET；未访问U08。
- #78 U13单位契约：HEAD `5774663b33c50f2f71fb90dbdf642e03a1d7ab72`，Run `51771912606` / Job `160051045998`，`Ran 89 tests` / OK。跨vendor/amount_unit/flow_definition混合拒绝求和并置金额null；Sina native未验证单位保持unit_unverified。真实跨板块供应商契约样本仍待。
- #79 G3外围异常血缘：HEAD `b5c25410491ae70e03e0c6e0407be3e704ed5c08`，Run `51772978882` / Job `160054545950`，`Ran 83 tests` / OK。constructor/close/primary+cleanup双失败结构化回执通过；cleanup不覆盖primary；afterhours helper/tests与#76一致。
- 四条代码PR均Open/未合并；Review API只有作者本人COMMENTED，无独立APPROVED。候选CI不等于main上线或生产回执。
- #152 HEAD `862438c1207f25a1c5dce8ba7b3d113920c7e820`：Runs `51763317427`/`51763317400`，Jobs `160023370215`/`160023370055`；#154 HEAD `3503da1c2c49f5e9580382ebbb06a69db39d5752`：Run `51763259806` / Job `160023200365`。本轮Job steps均为空，日志下载返回BlobNotFound；无有效Runner/测试回执，分类PRE_RUNNER_UNKNOWN / TESTS_NOT_RUN / ROOT_CAUSE_UNKNOWN。旧HEAD结果不移植为新HEAD通过。
- 依赖顺序#76→#77→#78→#79；不合并、不改生产代码/调度/策略/Secret/权限/通知、不访问U08。等待自然afterhours、U26 cases/restore、跨板块样本及独立Review不阻塞其他READY任务。

### 2026-12-25 19:09 +08｜E-54再次出现可量化的schedule延迟样本

- 自然Run `51761559724`的GitHub Actions Job `160017743166`原始日志显示：`EVENT_SCHEDULE=25 2 * * 1-5`，即计划北京时间10:25的U28 prelayout schedule；但实际脚本开始时间为北京时间17:17:00，约晚6小时52分钟。日志中的 `group=prelayout`、`phase=afterhours`、U28 success彼此一致；phase仅是运行时钟阶段，不是调度分组。不能把该Run算作afterhours组。
- 19:08:56回读event=schedule最新20条仍无19:07 watchdog新Run。该证据与E-54记录的GitHub schedule延迟/丢弃模式一致，但单个样本不能证明19:07事件被平台丢弃的具体原因；当前精确状态仍为`SCHEDULE_EVENT_NOT_OBSERVED/ROOT_CAUSE_UNKNOWN`。
- 结论：每小时三次watchdog仍依赖同一GitHub schedule事件通道，不能宣称对持续schedule延迟/丢弃完全免疫。外部触发器属于E-54后续方案，需用户另行授权配置；本轮不改cron/Secret、不手动dispatch。
- 下一步：保持19:27只读复核；若继续无自然事件，记录连续未观察窗口和精确时间，不以旧Run代替。等待不阻塞T1/T2/T4/T5的其他工作。
