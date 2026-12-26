# U13 afterhours独立资金历史采集规则｜2026-12-26

## 发现的根因

U13个股资金历史由东财日级历史优先、 新浪历史作为回退；这些数据源有自己的交易日期与source_available_at。此前U13在`trading_phase == afterhours`时还要求`market_all.source_timestamp`有效，否则落入`stale_or_nontrading`，从而把U14行情快照的时间质量问题错误地传播到U13独立资金历史采集。

这违反了多单元独立原则：一个消费者对某个共享事实的质量判断，不应关闭另一个单元拥有独立来源、独立时间戳和独立校验的采集工作。

## 权威规则

1. **按事实/消费者隔离质量门槛。** `market_all`时间戳缺失时，禁止U13把该快照用于自动选股排名或当前行情判断；但不得因此禁止U13从有独立来源时间/交易日期的资金流供应商采集历史。
2. **盘后允许独立历史采集。** 当交易日历确认`afterhours`且不是历史回放时，U13可进入`same_day_afterhours_no_baseline`，调用既有东财/新浪历史资金流适配器；资金历史的PIT `as_of`取本轮历史源拉取完成后的`fetched_at`，分钟行情的`cutoff_time`仍严格为15:00。
3. **不伪造、不抬级。** 不得把采集日期拼接到只有时分秒的行情时间字段；不得把collection_date冒充source_timestamp；缺失源时间仍标UNKNOWN/partial。
4. **状态必须诚实。** 缺少可信`market_all`基线时，U13整体状态保持`partial`，不声称市场排名或全市场选股成功；独立资金历史的采集覆盖单独回报。
5. **时间边界继续严格。** 只接受交易日期不晚于target_date、source_available_at不晚于as_of的数据；缺日保持UNKNOWN/insufficient_data，不补0、不使用未来数据。
6. **不改策略。** 该修复只恢复独立数据采集，不调整资金评分、权重、阈值、买卖决策、调度、通知或U08私有数据。

## 实现与验证

- U13新增`same_day_afterhours_no_baseline`分支；市场快照仍UNKNOWN，整体状态仍partial。
- 回归测试：`test_afterhours_collects_fund_history_without_current_market_snapshot`，验证独立资金历史仍被调用/持久化、market baseline保持false、`as_of`取历史拉取完成时刻、分钟行情仍受15:00截止、overall status不升为success。
- PR #130最新HEAD `5c213827a6c15a6f8092fcbd1c49b4da8df15d37`；Run `51912528257` / Job `160500912831` SUCCESS，244 tests / OK，28 units / 0 errors / 19 warnings。

## 未验证边界

- 沙箱测试通过不等于生产自然运行通过。
- U13 v2.2.0须在下一交易日自然盘后回执中确认`same_day_afterhours_no_baseline`、资金历史fact、source日期、3/5/10/20窗口和partial状态。
- 真实市场数据质量、供应商长期可用性和选股收益仍未验证。

## E-145｜盘后知识时点与分钟行情截止时间分离

- 第一层修复将盘后资金历史as_of与分钟行情15:00截止分开；随后二次复核发现：如果as_of在供应商请求前取值，而新记录的`collected_at`在请求后生成，聚合器会按PIT规则正确拒绝`collected_at > as_of`，使刚拉取的前一交易日历史无法在同一盘后run参与窗口。
- 最新修复：完成所有资金历史源拉取后，以`fetched_at`刷新`as_of`，适用于`same_day_afterhours_replay`与`same_day_afterhours_no_baseline`；因此as_of不早于本轮记录采集时间。分钟行情`cutoff_time`仍固定15:00。
- date-only `source_available_at`仍保守解释为当日23:59:59.999999，所以当天尚未公开的日级资金流水不会提前进入当日窗口；前一交易日已公开且在盘后实际采集的记录可以参与窗口。
- 回归测试使用单调时钟：18:00:00启动、18:00:02记录采集、18:00:03历史拉取完成、18:00:04后续排名采集；断言最终`as_of=18:00:03`、`collected_after_as_of=0`，并保留`market_all` UNKNOWN、整体partial。
- 精确验证：HEAD `5c213827a6c15a6f8092fcbd1c49b4da8df15d37`，Run `51912528257` / Job `160500912831` SUCCESS，244 tests / OK；manifest 28 units、0 errors、19 warnings。
- 生产自然盘后回执仍待#128先完成串行集成、#130刷新到main后，再于下一交易日观察；本回归不代表生产验收。


## E-146｜U13供应商重复日期在采集合并时被字典静默覆盖（2026-12-26，PR #130候选）

- **现象**：Eastmoney/Sina历史响应若对同一股票返回重复data_date，U13原先以`(symbol, data_date, source)`为字典键写入`merged`，后行覆盖前行；重复行未进入`aggregate_fund_flow_windows()`，绕过#128的逐股重复日期隔离。
- **根因**：采集入口先用字典去重，聚合入口再检测重复，两个层级的契约不一致；且旧历史删除发生在完整校验之前。
- **修复**：替换该股票旧历史前，先逐行校验严格YYYY-MM-DD与日期唯一性；重复日期标记`duplicate_provider_dates`，非法日期标记`invalid_provider_dates`，该股票本轮fetch失败隔离；保留此前有效历史，不覆盖；其他股票继续运行。
- **回归测试**：分别模拟Eastmoney重复日响应、Eastmoney失败后Sina回退重复日响应；断言旧有效历史仍保留、重复响应不写入、该股票标记失败、整体U13保持partial。
- **验证**：PR #130候选HEAD `f1d5e802dd1af277dab488466c21fed0c4285b9c`；Run `51914310385` / Job `160506531741` SUCCESS，246 tests / OK；两条新供应商负例实际通过。
- **边界**：仅候选分支沙箱验证；PR仍Open/未合并；#128先整合后再刷新#130。未改评分、权重、阈值、cron、Secret、通知、Runner权限或U08。


## 2026-12-26｜迭代验收口径更新：沙箱通过即可继续（闭市期间）

- 用户确认：当前闭市期间，沙箱测试通过即视为本轮开发/迭代验收合格；不得把真实行情、真实资金流、自然盘后生产回执设为当前代码开发、沙箱测试或继续推进的前置门禁。
- 状态展示统一区分：
  - **沙箱验证：通过**——满足本轮开发验收，可继续后续迭代与集成。
  - **生产运行：尚未验证**——如实标注当前证据边界，但不阻断开发或沙箱验收。
  - **真实市场数据：待自然运行观察**——市场开放且自然运行机会出现后补充观察回执；不是当前迭代门槛。
- 代码依赖、分支冲突、Review、CI及合并授权仍按既有规则处理；本口径只取消真实市场数据门禁，不代表未解决的代码依赖可以跳过。
- 当前PR #130精确HEAD `ddb69e81ffdd28617772989a788d8ecdf6040737` 的PR CI Run `51918862404` SUCCESS，248 tests / OK；manifest 28 units、0 errors、19 warnings。按用户确认，本轮沙箱验收通过。
- PR #130仍Open / 未合并；#128仍为代码串行依赖。生产/真实市场回执继续标记为未验证，但不再列为当前迭代阻断项。


## 2026-12-26｜PR #130闭市期间验收回执复核补充

- 最新文档提交 `c0b95d7fc458847863e27094ee5065eefdf0254c` 的Run `51919265412` 与 `be5d598d63ea934a7984dd61ec52b8d30625a46a` 的Run `51919279965` 均已SUCCESS；此前“queued”状态已过期，须以实际完成结果为准。
- 代码/测试HEAD `a2ab29b25f486fbee647746e31ac2e44221c16ff` 的Run `51918781011` 为SUCCESS，248 tests / OK；后续两个提交只改文档，没有改变代码/测试。
- 按用户确认：沙箱通过即满足当前闭市期间开发/迭代验收；生产运行和真实市场行为仍如实标注未验证/待观察，但不得阻断继续开发。
- 代码依赖不随该验收规则豁免：#128正常路径重复历史行问题仍须先修复和授权整合，随后#130刷新并接入`expected_trading_days`。


- 最新精确PR HEAD `c1aef77472c2a72fbe572e9c871119200a00feb5` 的PR CI Run `51919427286` / Job `160522902248` 已SUCCESS；本轮完整HEAD的unit/replay测试与只读manifest审计步骤均通过。该HEAD相对代码/测试HEAD `a2ab29b25f486fbee647746e31ac2e44221c16ff` 只追加文档回执，不改变248项已通过的代码/测试。

## 跨分支整合复核：正常采集路径不能提前压缩历史（2026-12-26）

- **发现**：窗口聚合器的重复行隔离只有在原始重复行抵达聚合器时才有效。若`analyze()`在`replay is None`正常路径先把持久化历史转为`(symbol,data_date,source)`字典，重复行已被覆盖，后续聚合层再严格也无法识别。
- **现有测试为何漏过**：重复历史回归使用`ReplayStub()`，没有经过正常路径上的字典合并入口。因此helper层测试通过，不代表持久化历史读取/合并路径安全。
- **永久规则**：历史事实在校验前必须保留原始list及重复证据；只允许对本轮成功且通过供应商日期唯一性校验的symbol替换旧历史。失败或未轮到采集的symbol保留原始历史（包括重复行），由单symbol聚合边界降级invalid/UNKNOWN；其他symbol继续运行。禁止先全局dict去重再做异常校验。
- **整合顺序**：#128先修复并增加`replay=None`真实路径回归，精确HEAD CI通过并由授权Owner整合；随后#130刷新到新main，保留E-146供应商日期校验，再接入`expected_trading_days`，执行跨路径联合回归。不可在两条并行分支分别重写同一入口造成接口漂移。
- **当前证据**：#128 HEAD`e14fc65801978b442c6c03e671993ade6e46d147`，250 tests / OK，但上述正常路径缺口仍可在源码中复现；#130 HEAD`d5a438f22cac0442221efd3876e959937327ad93`，代码/测试HEAD`a2ab29b25f486fbee647746e31ac2e44221c16ff`，248 tests / OK。两者均Open/未合并。
- **验收口径**：沙箱通过即可继续迭代；生产环境未验证、真实股市接入待验证，不阻断沙箱开发。合并授权、依赖顺序和真实生产状态仍必须分别如实记录。


## 最新精确HEAD沙箱回执同步（2026-12-26 16:20 +08）
- PR #130最新HEAD：`000f4b2ead2e0a7ff4541aee0bf7cf946f708d1d`；Run `51920592325` / Job `160526649602` SUCCESS。
- 日志实际回读：`Ran 248 tests ... OK`；只读manifest审计：28 units、0 errors、19 warnings。
- HEAD相对前一版本仅三个文档文件变化，U13代码和测试未变化；此次完整HEAD CI已再次验证沙箱。
- PR保持Open / 未合并。#128仍是串行依赖，其`replay=None`路径中持久化重复历史被提前字典折叠的问题仍未解除；待其修复并经授权整合后，再刷新本分支、接入交易日历expected days并做联合回归。
- 验收边界：沙箱已通过；生产环境未验证；真实股市接入待验证（非当前门禁）。


## 最新HEAD/CI同步｜2026-12-26 16:35 +08
- 当前PR #130 HEAD：`ff020bea7bfc7ae76c93f7955151898ecb57d782`；相对前一HEAD `000f4b2ead2e0a7ff4541aee0bf7cf946f708d1d`只有ERRORS/PROGRESS/自学习文档变化，没有代码或测试变化。
- 精确HEAD Run `51920759196` / Job `160527184196` SUCCESS；日志确认248 tests / OK，manifest 28 units、0 errors、19 warnings。
- #128仍Open / 未合并，HEAD `e14fc65801978b442c6c03e671993ade6e46d147`；正常`replay=None`路径提前字典折叠持久化重复历史的缺口仍待修复。依赖顺序仍是#128修复并经授权整合→刷新#130→接入`expected_trading_days`并联合回归。
- 沙箱已通过；生产环境未验证；真实股市接入待验证（不阻断迭代）。


## 最新精确HEAD回执（2026-12-26 16:20 +08）
- 当前PR #130 HEAD：`21156c0c4105d1ce8894a353de001331cf2c46fa`；Run `51920850136` / Job `160527481255` SUCCESS，248 tests / OK；manifest 28 units、0 errors、19 warnings。
- 相对main ahead 41 / behind 27，diverged；merge base `60fad9ab91aa405b1891e1dc9e2535cefdc8caed`。
- 本次最新HEAD与代码/测试HEAD `a2ab29b25f486fbee647746e31ac2e44221c16ff`之间仅为文档同步，未改变U13可执行逻辑或测试。
- #128仍Open / 未合并，正常`replay=None`路径持久化重复历史被提前字典折叠的问题仍未解决。待#128修复并授权整合后，刷新本分支、接入`expected_trading_days`、完成联合沙箱验证。
- 验收：沙箱已通过；生产环境未验证；真实市场数据待自然观察，不阻断迭代。


## 测试设计规则补充：无基线不只验partial，还要验字段不泄漏（2026-12-26）
- 对盘后/盘中无可信市场基线场景，测试必须构造一个“payload有值但source_timestamp缺失/date_basis未核验”的反例；只断言overall partial不足以证明旧行情未被消费。
- 显式断言当前观察证据中的amount、turnover、change_pct、volume、price_vs_vwap_pct均为空，且run_mode明确为no_baseline；独立资金历史采集仍可继续，窗口不足保持insufficient_data，整体保持partial。
- 本轮仅在既有盘后无基线测试中增加字段隔离断言，未改生产业务逻辑。精确测试HEAD `a82b27e8f7d57e2f99fa73a2701f6c8e85ac9e76` Run `51921099519` / Job `160528264856` SUCCESS，248 tests / OK；manifest 28/0/19。
- 上游重复历史正常路径缺口仍由#128负责；不得用本项测试补强替代#128修复或#130交易日历接口整合。


## 2026-12-26｜盘后无基线自动选股边界与测试编辑故障复盘
- 新增场景：无可信market_all基线时，市场payload中存在成交额极高的未跟踪旧行；Sina资金榜同时返回净额极高但仅有collection_date_unverified日期依据的未跟踪行。二者均不得自动扩展U13观察名单或发布active名单。
- 回归断言：watch/publish.active仅保留明确跟踪股票；score保持None；旧行情金额/换手/涨幅/成交量/VWAP字段为空；资金历史独立采集仍成功；3日窗口因样本不足保持insufficient_data；整体partial。
- 测试HEAD `55e1b9235ae0f656db4cd161db47c625ae838ecb` Run `51921682578` / Job `160530152629` SUCCESS；248 tests / OK；manifest 28/0/19。
- 测试编辑复盘：重复mock片段不能做全文件首个字符串替换。Run `51921549601`和`51921597677`因目标测试mock未绑定而NameError；恢复时从已验证基线重建目标方法并对比，最终diff仅17 additions / 1 deletion于该测试文件，其他mock未变。
- 共享U13业务代码和#128分支未改；#128正常replay=None重复历史入口仍待修复并授权整合后，#130再刷新接入expected_trading_days。


## 最新精确文档HEAD回执（2026-12-26）
- PR #130当前文档HEAD `8e5936670aba4b0b55d2f3a497e4238d63e51dfe`，Run `51921964306` / Job `160531138863` SUCCESS，248 tests / OK；manifest 28 units、0 errors、19 warnings。
- 当前代码/测试HEAD仍为`55e1b9235ae0f656db4cd161db47c625ae838ecb`；本次文档时间戳校正未改测试或业务逻辑。
- #128正常`replay=None`历史重复行覆盖缺口仍待修复并经授权整合；生产环境未验证、真实市场数据待自然观察，不阻断沙箱迭代。


## U13独立复核与接口整合合同补充（2026-12-26）
- 当前#130精确文档HEAD `c7c264a3a2cf160d8be3a48895a36853268d9426` Run `51922045957` / Job `160531394851` SUCCESS，248 tests / OK；manifest 28/0/19。
- E-145验证边界：实际历史源请求完成时刻作为fetched_at/as_of；盘后分钟采样仍截止15:00；回归确认新采集记录没有被同次run判为collected_after_as_of。
- E-146验证边界：供应商响应必须是严格YYYY-MM-DD且每股日期唯一，失败不替换该股旧历史，其他股票继续处理。
- 无基线候选隔离：旧market_all高成交额行和未核验Sina榜单行不得进入watch/publish候选。
- #128正常replay=None路径的持久化重复历史被dict提前折叠问题未修复；其当前重复行测试走ReplayStub。依赖解除后，#130需传入calendar-derived expected_trading_days并补正常路径隔离测试。等待仅限共享代码整合，不阻塞独立复核和其他不冲突工作。


## 16:37独立复核回执（2026-12-26）
- 当前#130文档HEAD `656ca63a34ce85a44c65026e0a298a0f8748ee32` Run `51922822636` / Job `160533892570` SUCCESS，248 tests / OK；manifest 28 units、0 errors、19 warnings。
- E-145的fetched_at/as_of与盘后15:00分钟线截止语义、E-146严格日期/单股唯一性、无基线旧行情和未核验榜单候选隔离均已从精确代码与测试复核。
- 当前唯一串行代码依赖仍为#128正常replay=None持久化历史重复行的入口覆盖；其修复/授权整合前不改共享U13代码。其他独立复核与任务巡检继续并行。


## 精确HEAD CI补充（2026-12-26）
- 文档更新前HEAD `03d8c529266293d6c38daeac64ea5508b3d2814a` Run `51922904901` / Job `160534165988` SUCCESS，248 tests / OK；manifest 28/0/19。
- 代码/测试HEAD仍为`55e1b9235ae0f656db4cd161db47c625ae838ecb`；后续仍按#128先整合、#130再刷新expected_trading_days的串行合同推进。


## 最新串行整合状态｜2026-12-26

- PR #128已将正常`replay=None`路径重复历史保留、逐股隔离与交易日历expected_trading_days接入统一到当前候选；精确HEAD `2309944c18dc9083f1132ce6ef166bec686aef8b`在公共执行环境通过14项U13测试、18项窗口测试及全仓252 tests / OK。
- PR #130现已基于#128当前HEAD串行整合：盘后无基线仍可独立采集资金历史；供应商响应严格校验日期唯一性；成功刷新前不删除旧历史；资金窗口继续使用#128提供的交易日历expected_trading_days；PIT as_of取fetched_at，分钟线截止15:00。
- 本轮合并不带入共享`ERRORS.md`/`PROGRESS.md`改动，分别由文档责任PR维护。
- 新整合HEAD需完成专项与全仓沙箱测试后，才可标记沙箱通过；生产运行和真实市场行为仍待后续自然观察，不阻塞迭代。


## 父线#128严格as_of日期校验同步（2026-12-26）

PR #128新增的交易日历截止日严格校验属于本PR共享的U13入口。本分支在保留afterhours无基线独立资金历史采集逻辑的同时，同步`_expected_fund_flow_trading_days`：完整ISO日期往返校验；完整ISO日期时间解析；非法后缀/非法日历日期返回UNKNOWN，不再通过前10位切片进入交易日窗口。对应负例已同步至本PR测试。交易日窗口的data_date/expected_trading_days严格校验由父线#128提供，本PR不重复复制窗口聚合模块。

当前仍需保持串行关系：#128先于#130合入；父线更新后以精确HEAD重新compare并跑本PR测试。沙箱通过不代表生产自然盘后行为验证；缺少可信market_all时仍保持partial，不把资金历史当作当前市场排名/价格证据。


## 来源可用时间上界修复｜2026-12-26

Eastmoney/Sina个股资金历史端点仅返回交易日期，不能把date-only字段解释为可验证的盘中发布时间。原U13把该日期交给窗口聚合器按当日23:59:59.999999解释，同时`collected_at`记录为盘中/盘后实际抓取时刻；这会导致`collected_at < source_available_at`，同一条已成功抓取的事实永久因时间顺序冲突而被拒绝。

修复后：
- 若供应商提供可严格解析的完整时间戳，保留其`source_available_at`，并标记provider_full_timestamp。
- 若只有交易日期/缺失时间，则保留原始值到`provider_reported_available_at`，把`source_available_at`设置为系统首次成功观测时间；`availability_basis=first_observed_by_system_at`，`source_time_quality=observed_at_collection_upper_bound`。
- 最终`collected_at`与该观测上界使用同一时间，证明数据最迟在成功抓取时已可用；不声称供应商实际发布时间。
- 历史回放仍按`collected_at <= as_of`过滤，不能把今天补抓的历史数据冒充过去已知。

新增测试验证date-only字段保留、观测时间上界、完整时间戳严格保留与非法日期时间拒绝。此改动不改变供应商估算资金口径，不提升Sina单位为CNY，不改变评分或生产参数。


## A3连续性指标与数值门禁｜2026-12-26

- 3/5/10/20日窗口必须由本地交易日历提供expected_trading_days；缺日返回`insufficient_data`，日历未知返回`calendar_unavailable`，不再仅取最后N条记录凑窗口。
- 新增positive/negative/flat日比例、最长连续净流入/净流出天数、尾部连续天数、按交易日排序的每日方向序列，以及与窗口净方向一致的尾部连续天数。
- net_amount拒绝bool、NaN和±Inf；turnover_amount对bool/非有限/非正数保留UNKNOWN并计数，不污染净流入窗口。
- 最新源HEAD `ea23ffc2cd94742b900ebe38dee053288427d483`；公共Runner精确HEAD Run `51961035055`排队中，完成后补全测试回执。

## E-148｜供应商返回未来交易日时不得覆盖既有有效历史（2026-12-27）

- **发现**：E-146已校验日期格式和重复日期，但尚未拒绝`data_date > target_date`。如果供应商错误返回未来日期，旧逻辑会先删除该股票历史并写入未来行；窗口聚合器随后虽会拒绝未来事实，却无法恢复已被覆盖的旧有效历史。
- **修复**：供应商响应校验阶段新增未来日期门禁；只要本轮该股票响应含未来日期，就标记`future_provider_dates`并保留旧历史，不进入替换/成功列表。Eastmoney和Sina fallback分别覆盖回归。
- **验收**：测试断言两种供应商的未来日期响应均不覆盖既有有效历史、失败股票不计为本轮成功、U13保持partial。
- **边界**：仅验证供应商日期不晚于本轮target_date；交易日成员完整性仍由expected_trading_days聚合器负责。未改评分、权重、阈值、cron、Secret、通知、Runner权限或U08。

## 2026-12-27｜堆叠PR公共CI触发与回执闭环

- **发现**：PR #130的base是#128分支；仓库现有`test-pre-layout.yml`的pull_request只监听base=main，push分支白名单也不包含#130，因此直接查询#130 HEAD没有原生PR/Push Run。不得把旧HEAD的Run挪作当前HEAD验收。
- **失败尝试与清理**：曾在#130分支临时增加branch-local push workflow；GitHub没有触发该工作流。临时workflow文件已删除，未进入PR最终文件差异。
- **成功绕行**：临时将PR base改为main，再追加临时文档文件触发PR synchronize；现有公共GitHub Actions workflow成功运行Run `52008962608` / Job `160806573877`，对应PR HEAD `a0126ba485687e50c748e815c334b81290c34440`，**273 tests / OK**；manifest 28 units、0 errors、19 warnings；artifact `17934718788`。这是PR事件公共runner测试，默认checkout的是PR合并验证树，不宣称为独立detached checkout。
- **回滚临时验证状态**：测试完成后已将PR base恢复为#128精确HEAD `ea825b690578a8c53806909e95573f68a19086a4`，并删除临时文档触发文件。最终HEAD `4b1ad02954b15245adea58c02e3b14727a409919`相对受测HEAD只删除该临时文档，U13代码/测试树未变；compare #128→#130 ahead27/behind0，mergeable=true。
- **资源与边界**：仅使用公开仓库自身的GitHub-hosted runner；未触发私仓Actions；未修改main工作流、生产Cron、Secret、Runner权限、策略、真实通知或U08。PR仍Open/未合并。

## E-150｜供应商报告的source_available_at晚于本轮观察时刻时保留旧历史（2026-12-27）

- **发现**：即使data_date不晚于target_date，供应商仍可能返回一个未来的完整source_available_at。窗口聚合器会按PIT拒绝该记录，但旧逻辑在聚合前已经替换旧历史，导致该股票可用历史丢失。
- **修复**：在替换前将完整供应商时间戳解析并统一转换到Asia/Shanghai；无时区值按上海本地时间解释。若source_available_at晚于本轮观察时刻，标记`future_provider_source_time`并保留旧历史，不进入本轮成功列表。date-only/缺失时间仍按first_observed_by_system_at保守上界处理。
- **回归**：Eastmoney与Sina fallback分别返回晚于固定观察时刻1秒的完整时间戳；断言旧有效历史保留、该股票本轮失败、U13保持partial。
- **边界**：仅在采集替换入口拦截未来完整时间；聚合器仍保留独立PIT拒绝。未改评分、权重、阈值、cron、Secret、通知、Runner权限或U08。

## E-150精确沙箱回执｜2026-12-27

- 代码/测试HEAD `0e17728ceef698bf087dd0da569cac6f4f4e85e3`新增未来完整source_available_at门禁：将供应商时间解析并归一到Asia/Shanghai，晚于本轮观察时刻则标记`future_provider_source_time`，保留旧有效历史；Eastmoney/Sina fallback分别回归。
- 公共PR Run `52009532692` / Job `160808400295` SUCCESS，**275 tests / OK**；日志明确确认两条未来供应商时间负例通过；manifest 28 units、0 errors、19 warnings；artifact `17935997676`。
- Run对应PR HEAD `95f9ec414ff8669c168da9c23901bdcfbb21022c`；最终PR HEAD `8b4ae6c790645fc1b3f68ed83e9e8a1a218ea802`只删除临时触发文档，U13源文件/测试未变化。base已恢复为#128精确HEAD `ea825b690578a8c53806909e95573f68a19086a4`；临时文件不在最终PR diff。
- 仅使用公开仓库自身公共GitHub-hosted runner，无私仓Actions消耗；未改main workflow、生产Cron、Secret、Runner权限、策略、真实通知或U08。PR仍Open/未合并。


## 2026-12-27｜E-150最终PR HEAD与受测Blob一致性更正

- 当前PR #130 HEAD：`185569de45e2ef3941d62131ddbe193429bd18da`。本次审计发现它在E-150精确测试之后新增了自学习文档回执；当前HEAD与受测代码/测试HEAD `0e17728ceef698bf087dd0da569cac6f4f4e85e3` 的四个业务源码/测试Blob逐一相同：
  - `units/u13_fund_flow.py`：`12d769c72dc98cce9b4e59e5e899ace8de9207aa`
  - `tests/test_u13_fund_flow.py`：`87ab1504367d5bbb75f00d03bd307de85cdd7f6d`
  - `tests/test_u13_fund_flow_windows.py`：`d9858512e2e520d2322cf37523b4230abd79336a`
  - `units/u13_fund_flow_windows.py`：`4515da8588c48858b89abb0fe9289769002bc4fa`
- 公共Runner Run `52009532692` / Job `160808400295` SUCCESS，275 tests / OK；两项E-150未来完整source_available_at回归已执行通过；manifest 28 units、0 errors、19 warnings。
- 因此：E-150业务代码与测试精确覆盖已成立；当前HEAD比受测HEAD只增加文档，不把文档同步误写成新代码测试。PR仍Open、未合并；生产运行/真实行情验证仍未完成。


## E-151｜非上海时区 as_of 的交易日截面统一（2026-12-27）

### 根因
`aggregate_fund_flow_windows` 的未来 `data_date` 拦截曾使用带时区时间戳自身的 `cutoff.date()`，而交易日历筛选已使用 `cutoff.astimezone(SHANGHAI).date()`。当调用方传入非上海时区且时间跨越日界时，两处日期口径不一致：可能把上海截面尚未到达的日期计入 `eligible_trading_days`。

### 修复
- 未来交易日判断统一使用 `cutoff.astimezone(SHANGHAI).date()`。
- 新增 `test_future_data_date_uses_shanghai_calendar_date_for_non_shanghai_as_of`，覆盖 `2024-08-22T00:30:00+10:00`（上海仍为前一日）的边界，确认未来记录被拒绝、eligible计数为0、窗口保持 `insufficient_data`。
- 不改变生产评分、资金代理口径或适配器启用状态。

### 验收回执
- 代码提交：`ae554f9092ff93f0d8138cf8100d9174f77950fc`；测试提交：`a5968eae74f350cf3f1ff036c45abddfcd300c08`。
- 公共PR Run `52012611163` / Job `160818278318` SUCCESS；全仓 **276 tests / OK**；日志包含新增跨时区回归；manifest 28 units、0 errors、19 warnings；artifact `17937585911`。
- Run触发HEAD为临时触发提交 `1abf8bbc9e059b531d2591b9c73f6200a4651648`；清理临时触发文件后的最终PR HEAD为 `2d66b80f6c3a6a71e214e060836413ed010a2c21`。回读确认最终HEAD与受测HEAD的 `units/u13_fund_flow_windows.py`、`tests/test_u13_fund_flow_windows.py` 两个Blob完全一致；临时触发文件已删除。
- PR base已恢复到#128精确HEAD `ea825b690578a8c53806909e95573f68a19086a4`；compare ahead39/behind0，mergeable=true。
- 状态：沙箱已通过；PR仍Open/未合并；生产环境和真实市场验证未完成。


## E-152｜盘后已完成交易日纳入U13资金窗口（2026-12-27）

### 根因
交易日窗口辅助函数无条件排除 as_of 当日。该规则对盘中截面正确，但PR #130已把缺少供应商发布时间的历史数据标记为系统首次观察时间上界；盘后采集到的当日记录因此已知可用，却仍被expected_trading_days排除，导致3/5/10/20日窗口落后一交易日。

### 最小修复
- 完整时间戳先统一转换到Asia/Shanghai；仅当本地时间达到15:00收盘，且交易日历明确返回该日为交易日时，才把as_of当日纳入窗口。
- 盘中、date-only as_of、非交易日及日历UNKNOWN仍不纳入/不猜测；保留人工force_open/force_closed日历语义。
- 不改变资金来源、单位、评分、排名或生产启用范围。

### 回归覆盖
- 14:59:59排除、15:00纳入、date-only仍排除、UTC与上海等价盘后时刻结果一致。
- afterhours无market_all基线场景使用三日资金记录（含当日），验证3日窗口complete且净额为三日之和；整体U13仍partial，不把缺失行情基线升级为success。

### 验证边界
- 本次代码/测试修改已写入候选分支；精确HEAD CI待执行。
- 沙箱验证通过前不标记测试完成；PR保持Open/未合并。
- 生产自然盘后回执、真实供应商可用性和真实股市行为仍待后续验证；不阻塞其他独立沙箱工作。


### E-152公共Runner验证触发记录
- 为使现有仅监听main目标分支的pull_request测试工作流覆盖本PR的堆叠父子代码，临时将PR #130 base指向main触发公共Runner；验证完成后恢复base到PR #128精确HEAD。仅用于沙箱验证，不合并、不改生产配置。


## E-152｜盘后已完成交易日纳入窗口——精确HEAD验收回执（2026-12-27）

- 最新代码/测试HEAD：`aa8399a46067e8ce57e1d07759c10cc77b57adb1`。
- 精确PR Run `52013283228` / Job `160820400499` SUCCESS，**278 tests / OK**；manifest 28 units、0 errors、19 warnings。
- 日志覆盖当前PR完整U13改动（交易日窗口、供应商重复日期隔离、盘后as_of刷新与E-152收盘后当日纳入）。E-152新增回归确认：14:59:59排除、15:00纳入、date-only仍排除、UTC与上海等价盘后时刻结果一致；缺market_all时整体状态仍partial。
- PR曾临时以main为base触发公共Runner；精确Run完成后已恢复base到PR #128分支`fix/u13-duplicate-flow-history-isolation-final-20261226`。当前#128→#130 compare ahead42/behind0、mergeable=true，PR #130只保留U13独有5个文件。
- 状态：沙箱测试通过，可继续后续迭代；PR仍Open/未合并；生产自然盘后运行和真实市场数据质量未验证，不阻塞开发。未改评分/权重/阈值/Cron/Secret/真实通知/U08。
