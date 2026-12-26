# 2026-12-26 Issue #141全框架排查后的整合复核与修复续接

## 复核基准与边界

- 仓库：`liyinghui0002/xiaoyi-astock`
- main基准：`60fad9ab91aa405b1891e1dc9e2535cefdc8caed`
- Issue：[#141](https://github.com/liyinghui0002/xiaoyi-astock/issues/141)
- runtime-data基准：`4cd9959`（引用Issue #141中记录；本次未重新读取runtime-data分支）
- 复核时间：2026-12-26，Asia/Shanghai
- 本次实际回读：`AGENTS.md`、`PROGRESS.md`、`ERRORS.md`、`docs/blueprint.md`、`docs/cross-repository-architecture.md`、`docs/deployment.md`、既有并行工作台账、Issue #141及关键PR元数据/评论/patch。
- 本次不改生产代码、不合并PR、不触发Actions或生产任务，不修改cron、Secret、Runner权限、策略阈值、通知或U08私有数据。

## 蓝图与当前架构判定

保留单元独立判断、单元失败隔离、共享事实池契约、U08私有隔离、只提示不下单。闭市test允许运行，日历unknown不升级为全局休市门禁。G1/G2已在main的只读观测基础上继续演进；G3/G4仍按只读血缘、新鲜度、案例成熟度、变更与outbox视图推进。治理观察失败不得阻断业务单元。

Issue #141指出的关键缺口仍按其依赖图处理：U13盘后独立资金历史（#128→#130）、watchdog最新attempt/重复回执语义（#125）、回执写入血缘（#139）、G3/G4消费视图（#123）、U26生命周期与下游消费（#137→#140）、日历脚本入口（#121）。U24/U25/U28样本不足的pending/insufficient/warming是保护状态，不是故障。

## 当前PR回读快照

以下是本次GitHub元数据回读时的HEAD，不表示合并或生产上线：

| PR | HEAD | 当前base | 状态/依赖 |
|---|---|---|---|
| #121 | `cc6b877a8c52e36e863a47bbe6a1df835609d588` | main | Open；独立入口修复 |
| #123 | `d3d36621df2dd67f6270981da15f6464d290ec00` | main | Open；消费#139字段，需后续刷新 |
| #125 | `74832ff9a43b824354de6e7f0867f6456ec9ef3c` | main | Open；先完成安全复核/修复 |
| #128 | `e14fc65801978b442c6c03e671993ade6e46d147` | main | Open；先于#130 |
| #130 | `197c27731386a1586d14e1fd81daa2379db39c5f` | main | Open；共享U13主文件，等待#128 |
| #137 | `b35e592c875ff56a9388cd9289083d537afd8904` | main | Open/Draft |
| #139 | `757d9d65915dabce74f7d8e858c1cdf405af4032` | main | Open；等待#125整合 |
| #140 | `f625f3306275772e4f1b50140bc804eee502224e` | #137分支 | Open/Draft；等待#137 |

## 本轮独立审查结果

### PR #121

- 代码范围仅为`ci/watch_market_calendar.py`导入路径初始化和直接入口测试。
- ROOT_DIR从脚本路径推导，并在导入core前加入sys.path；测试用runpy模拟直接执行，网络异常被隔离。
- 已向PR提交GPT审查COMMENT，未发现该补丁范围内阻断问题。
- 历史精确HEAD CI回执：Run `51856085673`、`51856734799`，各244 tests / OK。PR仍未合并；合并后仍需自然schedule验证公告源。

### PR #125

- watchdog最新attempt、afterhours重复回执拒绝、U14来源时间校验、POOL_TEST callee边界的总体方向符合Issue #141。
- 发现新增`ci/restore_market_universe.py`存在路径逃逸风险：第116行直接把runtime-data事实中的`data_date`拼接为目标目录。绝对路径或`../`可使目标逃出POOL_TEST。
- 已向PR提交GPT审查COMMENT及行内意见。要求先校验真实规范日期（`date.fromisoformat(raw).isoformat() == raw`），并断言最终resolved destination位于resolved POOL_TEST之下；补绝对路径、路径穿越、非法日期负例，确认任何测试池外/生产路径都未创建或修改。
- 在该缺口修复并对最终HEAD重测前，不应将#125视为审查完成。未请求或执行合并。

## 整合依赖与写入锁

1. #121独立Review/决策；合并后自然schedule回读真实公告源。
2. #128先审查并确定整合；随后刷新#130到最新main、解决共享`units/u13_fund_flow.py`冲突、最终HEAD重测。
3. #125先完成安全问题修复和Review；随后刷新#139到最新main，解决共享`ci/run_group.py`变更并重测。
4. #139整合后刷新#123，核对G3/G4消费字段及严格新鲜度语义。
5. #137先独立审查/决策；#140保持stacked，待#137基线变化后刷新与复测。
6. 无硬依赖任务可并行做只读审查；同一共享文件与PROGRESS/ERRORS/蓝图/测试workflow写入必须串行。

## 防复发规则

- 动手前回读蓝图、进度、错误档案、跨仓库架构、部署说明和当前并行台账。
- 先回读开放PR、分支HEAD、base SHA、文件清单、评论、精确CI回执；先找已有成果，不重复造轮子。
- 一个共享文件同一时段只允许一个主写入分支；下游PR必须刷新上游整合后的main。
- 代码完成、精确HEAD CI、main合并、自然schedule、生产数据真实性、生产验收分别记录。
- 不以旧HEAD CI、workflow active、PR可合并或人工dispatch替代最新代码和自然生产回执。
- 测试/闭市运行不得依赖真实市场烟测；live smoke只在POOL_TEST，不成为普通开发前置。
- U08私有数据始终排除；通知保持default-off；未经Owner明确批准不改cron/Secret/Runner权限/真实外发。
- 修复验收条件满足后关闭对应待办；未满足时记录具体缺口和下一回读点，不因等待阻塞其他独立任务。

## 当前未完成项

- [ ] #125修复data_date路径逃逸并补负例，最终HEAD CI回读。
- [ ] #121按Owner流程完成PR决策；合并后等待自然schedule。
- [ ] #128→#130串行整合与最终HEAD复测。
- [ ] #125→#139→#123串行整合与最终HEAD复测。
- [ ] #137→#140串行整合与最终HEAD复测。
- [ ] 对照Issue #141逐项同步PROGRESS/ERRORS/蓝图和runtime-data自然回执；不把候选状态写成已完成。

## 2026-12-26｜PR #125 POOL_TEST路径逃逸缺口修复（候选分支回执）

- 独立审查发现runtime-data事实中的`data_date`未校验即用于目标路径拼接，可能通过绝对路径或`../`逃逸POOL_TEST。
- PR #125候选分支已修复：日期必须是规范有效YYYY-MM-DD；写入前及建目录后均解析最终destination并验证位于resolved POOL_TEST根目录内；symlink逃逸拒绝。
- 新增回归覆盖绝对路径、`../../../`、非法日期和POOL_TEST内部symlink指向外部目录；断言测试池外与生产池不被写入。
- 最终候选HEAD `eb6d68bd2726b00ad4703119cead32eab36164f7`；PR Run `51912261426` / Job `160500036528` SUCCESS，270 tests / OK；push Run `51912256089`亦SUCCESS。
- **状态分层**：候选分支沙箱CI通过；PR仍Open、未合并；生产/真实行情未验证。该修复不改变生产cron、权限、Secret、策略、通知或U08边界。待PR合并进入main后，再将该工程缺陷按规则登记E编号并做自然环境回读。

## 2026-12-26｜Issue #141续接最新回读（优先覆盖本文较早快照）

- 当前main：`1b108351339ef4b52a1b93522eb598a95d9d11cc`；本轮重新回顾AGENTS、业务蓝图、ERRORS、跨仓库架构、部署说明和关键PR评论/patch/Actions。runtime-data分支未重新读取。
- #121已把main三项文档检查点同步到候选分支；HEAD `2ab14869fd8c25ded14c29965e6753b74d615177`，compare ahead 3 / behind 0，PR差异仍仅日历脚本和测试；Run `51912762655` / Job `160501613067` SUCCESS，244 tests / OK。已补当前HEAD COMMENT review。
- #125最终HEAD `b5a18a000c6e772e949d414a4fd8222f0715d98c`，双事件CI均270 tests / OK；路径穿越/非法日期/symlink逃逸修复已验证。PR仍Open。
- #128当前HEAD `e14fc65801978b442c6c03e671993ade6e46d147`，250 tests / OK；#130当前PR HEAD `5d55f885d4b3406508ebb0dc6050149bac806be2`，代码/测试HEAD `5c213827a6c15a6f8092fcbd1c49b4da8df15d37`，244 tests / OK。严格#128→#130。
- #139当前HEAD `757d9d65915dabce74f7d8e858c1cdf405af4032`，精确HEAD push/PR专项248 tests / OK；仍等待#125整合。#123当前HEAD `d3d36621df2dd67f6270981da15f6464d290ec00`，259 tests / OK，等待#139。
- #124当前HEAD `089c38bda6654af25ef416fdcac27f366309101d`，256 tests / OK；新Review `6513026564`指出RSS item pubDate/updated未与as_of比较，需隔离未来发布时间并补回放测试。
- #137当前HEAD `50b5919f5c2e3f7a78af2c045760e349df66d3be`，265 tests / OK；新Review `6513021214`指出按返回日K行数计算60日成熟度，未验证预期交易日连续性且重复日期静默覆盖，需修复后重测。#140当前HEAD `12894277e528a03fb2364c306a8cee1a237223e2`，双事件274 tests / OK，仍stacked等待#137。
- 本轮未合并PR、未运行生产任务/自然schedule，未改cron/Secret/Runner权限/策略/通知/U08。候选CI通过不代表生产验收。

## 2026-12-26｜文档同步后的分支基线校正（优先于前文旧mergeability）

- 本轮代码基准为main `1b108351339ef4b52a1b93522eb598a95d9d11cc`；随后main完成三项文档同步：PROGRESS commit `5609d7bce748a18152f8f05368fb92f14ce0acbd`、并行台账commit `ee7f3dda22083f2173e819b69989a10652f9ed71`、Issue #141续接文档commit `eb406d66a3633e133d1ba05edcff7199b47780f1`。这些是文档提交，不改变业务代码。
- 因此候选分支的behind数量相对文档同步前增加；#121/#125/#128/#130/#139/#123/#124/#137/#140均须以最新main重新compare，整合前刷新并对最终HEAD重新CI。不得把旧base上的mergeable=true或旧HEAD CI当作当前整合验收。
- #121代码差异仍仅`ci/watch_market_calendar.py`与`tests/test_calendar_watch.py`，候选HEAD `2ab14869fd8c25ded14c29965e6753b74d615177`的244 tests / OK仍是有效的精确HEAD沙箱证据；刷新文档后需再次跑CI。
- #125路径隔离修复和双事件270 tests / OK仍绑定HEAD `b5a18a000c6e772e949d414a4fd8222f0715d98c`；因PR含多份同步文档，刷新时需谨慎处理文档冲突，不覆盖PR安全修复。
- 未合并任何PR；未触发生产运行；生产配置、策略和U08边界未变。

## 2026-12-26｜PR #121最终HEAD复测回执（覆盖前述旧HEAD）

- 最终文档同步HEAD：`c92254597bcfa5419ca1d5ec0a670071baffd647`；当时main基线`3bce76be4fb62cf41184600a1fe077b16ac7cbd2`；compare ahead 4 / behind 0，PR差异仅日历脚本与测试。
- 精确HEAD PR Run `51913290390` / Job `160503301530` SUCCESS，244 tests / OK；`test_direct_script_entrypoint_bootstraps_project_root`通过。
- 最终HEAD已补独立COMMENT Review，PR仍Open/未合并；自然schedule仍待Owner决策后观察。
- main此后如有文档提交，候选分支的behind仅代表文档同步差异；最终合并前仍需重新核对精确base/mergeability。

## 2026-12-26｜#124与#137独立边界修复及失败复盘

### PR #124 RSS item时间PIT
- 修复HEAD `d7ae724ee51f38a61f85840ed261d64ddf3b2732`；`core.sources.global_news(as_of=...)`解析RSS RFC2822 / Atom ISO时间，date-only按北京时间当日结束时点；未来/缺失/非法发布时间不进入有效新闻列表，feed_statuses保留future/unknown计数。
- U15回放传入ReplayContext.as_of；普通采集按每个feed完成抓取后的当前北京时间判断；公共池白名单同步保留隔离计数。
- Run `51913806130` / Job `160504940225` SUCCESS，258 tests / OK；普通future/unknown和feed已可访问但item pubDate未来的ReplayContext负例通过。
- 失败复盘：Run `51913726884`、`51913774480`、`51913778636`因测试文件行续接反斜线多写导致SyntaxError；修复后最终HEAD完整CI通过。防复发：写入Python多行with/续行后先回读源文件并检查尾部反斜线数量，再跑精确HEAD CI。

### PR #137 U26逐股交易日成熟度
- 修复HEAD `6b927e69d541e1ff1655aab798c284079d848209`；每个horizon按calendar缓存与is_trading_day生成预期交易日，缺任一日则该窗口insufficient_data；日历unknown保持insufficient；重复有效日K不再被字典静默覆盖。
- index/sector基准重复序列只降级基准，不阻断U26；合并case时显式保留完整data_quality_flags。
- Run `51913914667` / Job `160505282874` SUCCESS，268 tests / OK；缺日、重复日、日历unknown及两个原质量标记回归通过。
- 失败复盘：Run `51913625273`的两个失败由`{**base_case, **evaluation}`中evaluation空`data_quality_flags`覆盖先前合并质量标记；现于case构建时显式写回最终合并标记。

以上均为候选分支沙箱验证通过；PR仍未合并，生产/真实行情未验证。未改策略、生产调度、Secret、Runner权限、通知或U08。

## 2026-12-26｜PR #128独立Review完成状态校正
- #128最终HEAD `e14fc65801978b442c6c03e671993ade6e46d147`的GPT独立COMMENT Review `6513042955`已提交：as_of当日排除、日历override、calendar unknown和逐股坏历史隔离均已核实；本次审查范围未发现新阻断项。
- #128仍Open/未合并，等待Owner决策；#130共享U13主文件，必须等待#128整合后刷新/重测。
- #137已更新HEAD `6b927e69d541e1ff1655aab798c284079d848209`；#140当前base仍指向旧#137 HEAD `50b5919f5c2e3f7a78af2c045760e349df66d3be`，不得把新#137测试结论视为#140已同步；等#137整合后刷新#140。
- 最新main文档基线（本次回读时）`1814717c7209def69d8da93b37d63074b4fe8869`；以上PR均未合并。

## 2026-12-26｜PR #130 E-146采集入口重复日期修复（候选）

- 新发现：U13在采集入口用`(symbol,data_date,source)`字典合并，Eastmoney/Sina响应中同股同日重复行会被静默覆盖，无法触发#128聚合层的duplicate-day隔离。
- 修复：替换该股票旧历史前，先校验供应商响应严格YYYY-MM-DD与日期唯一；duplicate/invalid按单股fetch失败隔离，保留旧有效历史，不覆盖；其他股票继续运行。
- 新增Eastmoney直接重复、Sina fallback重复两条回归。
- 代码/测试HEAD `f1d5e802dd1af277dab488466c21fed0c4285b9c`；Run `51914310385` / Job `160506531741` SUCCESS，246 tests / OK。
- 最终PR HEAD `5b8badb5ad07bd6bc5ea0e2fd303786e86059a3f`；与代码/测试HEAD比较仅ERRORS.md、PROGRESS.md、U13自学习文档3份文档变化。E-146已写入PR候选ERRORS.md。PR未合并；#128→#130依赖不变。
- 失败/隔离口径：异常供应商响应不得覆盖旧有效历史；本股票partial，不阻断其他股票；生产自然回执仍待上游整合后验证。

## 2026-12-26｜PR #139独立Review完成
- 当前PR HEAD `757d9d65915dabce74f7d8e858c1cdf405af4032`；GPT独立COMMENT Review `6513081150`已回读，本次范围未发现新阻断项。
- facts_written仅安全fact refs，不含payload；events_written按单元SQLite events真实行数差统计（含runlog）；outputs_published与旧published_to_pool兼容；run_group透传字段正确。
- 精确HEAD push/PR专项Run `51909800513` / Job `160492213066`与`51909803603` / Job `160492223195`均SUCCESS，248 tests / OK。
- #139仍Open/未合并；与#125共享`ci/run_group.py`，先#125后#139；#123再消费字段。
