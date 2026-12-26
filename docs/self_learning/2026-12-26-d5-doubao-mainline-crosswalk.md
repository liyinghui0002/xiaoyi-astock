# 豆包MainAgent D5旧PR去重与当前承接表（2026-12-26）

## 核查原则
旧PR关闭、旧分支有merge commit字段、CI成功都不等于main已合并。只有GitHub PR的merged=true及merge SHA才作为合并证据。先比对旧PR、当前main实现、替代PR和精确HEAD，再决定是否开发。

## 旧任务映射
| 旧任务 | 当前main/替代关系 | 现状 |
|---|---|---|
| #62 U26持久化 | #77合并快照白名单；#108合并同轮去重 | 已完成持久化子项；生命周期不在此范围 |
| #63 U13/U14事实/VWAP | #78合并 | 核心护栏已在main |
| #64 watchdog顺序 | #76合并部分afterhours/P0隔离；#125继续补回执完整性与隔离烟测 | #125待Review/合并 |
| #65 U26生命周期 | 旧代码未合入；#115只补公共池递归净化；#77/#108只补持久化/去重 | PR #137复用旧代码并刷新main，C1-C3沙箱通过，未合并；C4-C6未闭合 |
| #66 U23-U25 | #114合并 | 已在main |
| #67 U27通知 | #133重建default-off outbox | CI通过，未合并，真实渠道关闭 |
| #69/#70 G1/G2 | #120合并 | 已在main |
| #69/#70 G3/G4 | #123承接 | Open未合并，等待独立Review |
| #71严格boolean | main的ci/receipt_progress.py现有类型检查和9项测试 | 能力在main |
| #73 afterhours完成判定 | #76/#103合并；#125继续补重复回执拒绝 | #125待Review/合并 |

## 当前候选证据
- PR #125 HEAD `74832ff9a43b824354de6e7f0867f6456ec9ef3c`，CI SUCCESS，未合并。
- PR #133 HEAD `a1253950f667fbae8f57859906f55ee434b28712`，257 tests / OK，未合并。
- PR #137 HEAD `d25d08e22355775d7914d5e44b4281c402e4a3dd`，Run `51895149073` / Job `160445468575` SUCCESS，253 tests / OK，未合并。
- PR #123在多窗口协作期间HEAD已更新至`39a8411147f8d37c58295f1552edc62b1e0a3bc8`；当前Run `51894841063`失败，测试夹具JSONL换行转义问题已在PR评论提示。本窗口不覆盖该分支。

## 并行集成规则
- #123/#124/#125共享workflow，串行整合。
- #133/#136共享PROGRESS与blueprint，串行整合；任一合并后另一PR必须刷新base再复核。
- #137只负责U26 C1-C3，C4-C6不在本阶段范围。
- 任何候选PR CI通过仍不等于main合并或生产验证；不自动合并、不改生产Cron/Secret/策略阈值/真实通知/U08。

## 多窗口重复候选记录
- 2026-12-26发现PR #137/#138重叠同一批12个文件。
- 推荐#137为唯一canonical候选，因为包含legacy v1迁移、fact_id/version、volume_change_pct和保守峰谷回撤；#138有独立workflow但未包含这些增量。
- 已在Issue #61与PR #138留言。未自动关闭任何PR；Owner决定前保持两条PR Open但停止重复编辑。

## D7并行候选最新状态（2026-12-26）
- PR #139：receipt写入计数和run_group透传，HEAD `ebeff1bae7ef2ddaa9e2cc04bc80b86d36ae5cec`，专用5+6 tests及全量246 tests SUCCESS，未合并。
- PR #123：G3/G4只读摘要，最新HEAD `e278f864c6e0676492946d9987bd5b75231dc99f`，259 tests SUCCESS，未合并；无独立APPROVED review。
- 集成建议#139先合并，刷新#123再审查消费字段；当前两个窗口各自持有文件锁，本窗口不修改其代码。

## 2026-12-26｜U27 outbox跨日过期保护
- PR #133最新HEAD `a94405bb52651cbdf61fd34265ee0169b6bb2501`，Run `51896019585` / Job `160448251682` SUCCESS，259 tests / OK。
- outbox消息写入严格ISO day；worker仅处理day等于当前Asia/Shanghai日历日的queued/sending消息；前日、畸形或legacy无day消息标记stale并跳过，不调用provider。
- 双重opt-in、市场窗口、worker锁、channel fallback不变；未发送真实消息、未改Secret/schedule/生产outbox。PR #133仍Draft/Open/未合并。

## C4-C6复核
- C4未完成：无可靠结构化案例分类、错误类型、反例边界与传闻核验状态；U26预留UNKNOWN不等于已完成。
- C5部分完成：U23箱体统计、U24 3/5/10/20/60日周度case_summaries、U25月度汇总均在main；U24自行从公开箱体重建样本，尚未读取U26 append-only ledger。U26候选择一合并后应统一消费接口。
- C6边界存在但候选流程未闭环：U25仅声明研究建议、不自动改策略；缺learning_candidates完整字段与人工审批状态。


## 当前实时快照｜2026-12-26（覆盖以上历史状态）

以main `f483972cfb245479c52f57bbfd94934cf91f61f8`为本轮回读基线；以下均为Open候选，不把CI通过写成main已生效或生产已运行。

| 责任线 | 当前候选HEAD | 精确沙箱回执 | 当前依赖/状态 |
|---|---|---|---|
| #121日历公告入口 | `836c0eeb616305ec12a74990197265446e15709a` | 公共runner Run `51928576410`：专项3、全仓244 tests / OK | main基线ahead1/behind0；Open未合并 |
| #125 Watchdog | `3460fd9078b5e08fdc2e52f4f51e521640e0d03a` | Run `51927937735`：270 tests / OK | main基线ahead55/behind0；#139前置，Open未合并 |
| #139事实写入血缘 | `7f7119b12f5bf1f376e250f819eb02b239ddf106` | Run `51928223989`：专项7+6、全仓275 tests / OK | base #125；#142下游，Open未合并 |
| #142事实快照不可变写入 | `139ec216fce15e1bc33eeee29210bebec3e16f25` | 前一代码HEAD `1b52067e...` Run `51928286388`：专项8+6、全仓276 tests / OK；新增学习文档后的新精确HEAD Run `51929560515` SUCCESS：专项8+6 tests、全仓276 tests / OK | base #139；#125→#139→#142，Draft/Open |
| #123 G3/G4 | `289330f88230634c9fe3340a91d2b6579f6b4859` | Run `51928605256` SUCCESS，manifest/隔离审计步骤通过 | base #139；#124下游，Open未合并 |
| #124 U15/U16全球宏观情报 | `a1475a5e1ca9c1363a48b1cd956bec533c76627b` | Push/PR Runs `51928791428`/`51928791531`：306 tests / OK | base #123；Open未合并 |
| #137 U26生命周期 | `7810e58d17d3587de634c31a1ea5efe211473f5f` | Run `51926849754`：269 tests / OK | #140前置，Draft/Open |
| #140 U23-U25消费者 | `da63bcdfdac79d4ff1637ba18ba09ecfbc420c2a` | Run `51927717417`：281 tests / OK | base #137；Draft/Open |
| #128 U13重复历史与交易日历 | `2309944c18dc9083f1132ce6ef166bec686aef8b` | 公共runner Run `51928883072`：主测试14、窗口测试18、全仓252 tests / OK | main基线ahead1/behind0；#130前置，Open未合并 |
| #130 U13盘后独立资金历史 | `c1b4347cc596b9b1ecc9ac73d0f63f2f4097629e` | Run `51929041098`：全仓257 tests / OK | base #128，ahead1/behind0；Open未合并 |
| #133 U27通知基础安全 | `a94405bb52651cbdf61fd34265ee0169b6bb2501` | 原候选mock-only测试已通过 | #143下游；Draft/Open，真实发送关闭 |
| #143 U27并发硬化 | `7b09e77f18c984e49979b55de63487ab875b94d1` | Run `51929397204`：261 tests / OK | base #133；Draft/Open，真实发送关闭 |

### 当前集成顺序
- #125 → #139 → #142；#123 → #124；#137 → #140；#128 → #130；#133 → #143。
- #121为独立日历入口线。
- #132继续独占PROGRESS；#136负责ERRORS、blueprint与D1-D9自学习；共享文档不由业务PR重复争写。
- PR #142新增不可变事实快照自学习文档；#143新增通知Outbox并发安全自学习文档；#128/#130各自保留U13专属自学习记录。

### 统一验收边界
- 沙箱精确HEAD通过即满足当前闭市迭代验收，可继续后续开发。
- 生产运行未验证、真实市场数据待自然观察；不得作为当前代码开发/沙箱验收门禁。
- CI成功不等于PR合并；所有合并由Owner决定。本轮没有自动合并任何PR。
- 未修改生产Cron/Secret/Runner权限/策略阈值/真实通知，未触碰U08私有数据。


## U15板块历史适配器最新精确HEAD补充｜2026-12-26
- PR #131当前HEAD `a26a076d80620a953198fa06ecd497d6b5b06927`，base=当前main `f483972cfb245479c52f57bbfd94934cf91f61f8`，ahead11/behind0、mergeable=true、Open未合并。
- 精确Run `51929980149` / Job `160556552456` SUCCESS，253 tests / OK；严格规范日期、as_of请求前拒绝、provider历史日期fail-closed、板块列表total缺失/非法拒绝均通过。
- 适配器仍是独立候选，不接U13生产轮转；source_available_at仍UNKNOWN，真实API连通、全板块覆盖、单位稳定性及生产接线未验证。

## 当前实时快照｜2026-12-26复核（覆盖前述旧表的当前状态结论）

> 本节是本轮按GitHub PR元数据、compare和精确HEAD Actions回读形成的当前快照。上方14:15/14:25等旧记录保留为历史证据，不再代表当前HEAD。CI成功只适用于下列精确HEAD；不等于APPROVED、main已合入或生产已运行。

| PR | 当前HEAD / 精确PR事件回执 | base与依赖状态 | PR状态 |
|---|---|---|---|
| #121 日历入口 | `836c0eeb616305ec12a74990197265446e15709a`；Run `51928546538`，244 tests / OK | base main；独立候选 | Open，未合并 |
| #125 Watchdog | `01cd1e9a5cccad3ed118c28897d021e0a2713b03`；PR Run `51935082778` / Push Run `51935077339`，273 tests / OK | base main；ahead62/behind0；异常coverage及JSON根节点隔离已纳入Watchdog | Open，未合并 |
| #139 写入血缘 | `a31b579dbdae6981e2549ef757d8a976ad5ede02`；PR Run `51936043986` / Push Run `51936038086`，专项7+6、全仓278 tests / OK | base #125 HEAD `01cd1e9...`；ahead8/behind0；Watchdog坏回执隔离与facts写入血缘共存 | Open，未合并 |
| #142 同秒事实快照 | `68c5493146dbb5b763742c7681202cae59d1894e`；PR Run `51936170995`，专项8+6、全仓279 tests / OK | base #139 HEAD `a31b579...`；ahead3/behind0；同秒不同payload独立快照 | Draft/Open，未合并 |
| #123 G3/G4 | `47e666c15e9a8f603838e10ea7a9aad6c297d44d`；PR Run `51936232265` / Push Run `51936226321`，294 tests / OK | base #139 HEAD `a31b579...`；ahead4/behind0；只读治理摘要 | Open，未合并 |
| #124 U15/U16全球情报 | `aeac1d455abdecfc7f3c1c06b6f33a5b2c87bb23`；PR Run `51936752872` / Push Run `51936747807`，309 tests / OK | base #123 HEAD `47e666c...`；ahead9/behind0；与#133共享`units/u27_display.py`，已整合 | Open，未合并 |
| #128 U13历史隔离 | `2309944c18dc9083f1132ce6ef166bec686aef8b`；Run `51928859267`，252 tests / OK | base main；#130前置 | Open，未合并 |
| #130 U13盘后资金历史 | `c1b4347cc596b9b1ecc9ac73d0f63f2f4097629e`；Run `51929041098`，257 tests / OK | base #128当前HEAD | Open，未合并 |
| #131 U15板块适配器 | `a26a076d80620a953198fa06ecd497d6b5b06927`；Run `51929980149` / Job `160556552456`，253 tests / OK | base main；ahead11/behind0；独立候选，不接U13生产轮转 | Open，未合并 |
| #137 U26生命周期 | `7810e58d17d3587de634c31a1ea5efe211473f5f`；Run `51926849754`，269 tests / OK | base main旧SHA；main...HEAD ahead46/behind27；#140前置，需刷新基线 | Draft/Open，未合并 |
| #140 U23-U25消费者 | `da63bcdfdac79d4ff1637ba18ba09ecfbc420c2a`；Run `51927717417`，281 tests / OK | stacked #137；随#137刷新后重测 | Draft/Open，未合并 |
| #133 U27 default-off outbox | `6c0a8d741eaaab445202708f0e88862ea8279cd1`；PR Run `51936869117` / Push Run `51936865014`，325 tests / OK | base #124 HEAD `aeac1d4...`；ahead6/behind0；workflow已纳入真实目标base分支 | Draft/Open，未合并；真实发送关闭 |
| #143 U27并发硬化 | `9f4434456c6b4916a07bad6200f3abdb25deb0af`；精确HEAD PR Run `51936938862`，328 tests / OK | base #133 HEAD `6c0a8d7...`；ahead3/behind0；多进程Worker锁测试通过 | Draft/Open，未合并；当前HEAD无Push事件回执，真实发送关闭 |
| #132 PROGRESS实时快照 | `b1f76202dd2adb77e5996cd4c3d4220b14966b57`；当前HEAD未检出PR事件Run；上一已验HEAD `300a4e47...` PR Run `51935343110`：243 tests / OK | base main；PROGRESS唯一写入owner；Open未合并 | Open，未合并 |
| #126 启动自检/AGENTS | `e979c1f5f556ba0a675e6f687cc5d6fc28859fb3`；文档静态复核，无PR事件CI | base #132 HEAD `b1f7620...`；ahead2/behind0；只改AGENTS与启动自检文档 | Draft/Open，未合并 |
| #136 ERRORS/blueprint/D1-D9 | `86e95814261bb82bec4582257e0647494698ea32`；文档静态回读，无PR事件CI | base #132 HEAD `b1f7620...`；ahead9/behind0；仅负责ERRORS/blueprint/D1-D9，不修改PROGRESS | Open，未合并 |

### 当前依赖与回执边界
- 主线顺序：#125 → #139 →（#142、#123）→ #124 → #133 → #143；#128 → #130；#137 → #140；#132 → #126/#136。
- #139已重基线并包含#125最新修复，精确HEAD双事件278 tests / OK；#142、#123已分别刷新到新#139并取得279、294 tests PR回执；#124已刷新到新#123并取得双事件309 tests。
- #133已刷新到新#124，workflow目标base过滤已补齐，精确HEAD双事件325 tests / OK；#143已刷新到新#133，精确HEAD PR事件328 tests / OK，当前HEAD无Push事件回执。
- #143旧261 tests Push-only结论为历史，不能覆盖当前精确HEAD 328 tests PR事件回执。
- #131：沙箱通过；供应商金额为估算、source_available_at UNKNOWN；真实API连通、全板块覆盖、字段/单位稳定性和U13生产接线未验证。
- 所有PR均Open/未合并；本快照不授权自动合并。生产Cron、Secret、Runner权限、策略阈值、真实通知和U08私有数据保持不动。

## 串行重基线后最新实时状态｜2026-12-26（覆盖上一节快照）

> 所有HEAD、base、事件类型和测试数字均在本轮重基线后回读；上一个实时快照保留为历史。PR未合并，沙箱回执不等于生产验收。

| PR | 最新HEAD | 精确HEAD回执 | 当前base/依赖与状态 |
|---|---|---|---|
| #125 | `9136e5abcd287c78916ace9d776ecb72e27c1635` | PR Run `51930714238`：271 tests / OK | base main；当前main...HEAD ahead59/behind0；Open未合并 |
| #139 | `13494d6afd2e308b994a097f7a7e5daae203faab` | PR Run `51931551112`：专项7+6、全仓276 tests / OK | base #125当前HEAD；ahead1/behind0；保留Watchdog回执验收与事实写入血缘；Open未合并 |
| #142 | `bd006b39adf2a35666700461343fc43794dc29cd` | PR Run `51931627331`：专项8+6、全仓277 tests / OK | base #139当前HEAD；ahead1/behind0；Draft/Open |
| #123 | `cc1b722a4b2a7e749bc1a568b511757e1fdfd9fc` | PR Run `51931670321`：292 tests / OK | base #139当前HEAD；ahead1/behind0；#124下游；Open未合并 |
| #124 | `0e2e15adcaac7f539d1b72b8665a9f55ada05eb7` | PR Run `51931706011`：307 tests / OK | base #123当前HEAD；ahead1/behind0；U15/U16与U27展示安全渲染；Open未合并 |
| #128/#130 | #128 `2309944c18dc9083f1132ce6ef166bec686aef8b` / #130 `c1b4347cc596b9b1ecc9ac73d0f63f2f4097629e` | #128 Run `51928859267`：252 tests；#130 Run `51929041098`：257 tests；均OK | #128 base main；#130 base #128；Open未合并 |
| #131 | `a26a076d80620a953198fa06ecd497d6b5b06927` | PR Run `51929980149`：253 tests / OK | base main；ahead11/behind0；E-147已入ERRORS/blueprint；source_available_at UNKNOWN，真实API/覆盖/生产接线未验证 |
| #137/#140 | #137 `609214893e21d982400fc816a57f975cd6cea936` / #140 `bd648ba366050eabfe10aff5f8519ad49774373e` | #137 Run `51931766066`：269 tests；#140 Run `51931797121`：281 tests；均OK | #137 base main；#140 base #137；均ahead1/behind0；Draft/Open |
| #133 | `b7fd914aa25c42fe7be3553e9a8fc2bae879fab3` | 当前HEAD Push Run `51932071800`：323 tests / OK；上一HEAD `de7b7af...` PR Run `51931890859`：323 tests / OK | base #124；ahead2/behind0；U15/U16展示与default-off outbox组合；Draft/Open，真实发送关闭 |
| #143 | `f4d1d6dc907944fde91c38e890819ca8461bdbf6` | 精确HEAD PR Run `51932272730`、Push Run `51932266731`：均326 tests / OK | base #133；ahead1/behind0；含线程+多进程锁回归；Draft/Open，provider mock、真实通知关闭 |
| #132 | `cb61e116bd2bc8af45889c46278ae2ce68a6e706` | 最新PROGRESS文档提交后无该HEAD PR事件CI；前一HEAD Run `51930562374` SUCCESS | base main；ahead5/behind0；PROGRESS唯一owner，Open未合并 |
| #126/#136 | #126 `90459cc45f911f551877e6d50ede07ecb099d08e` / #136 `5d373ee4f089680bf2690f2ed794708fd31b5fc9` | 文档PR，均无精确HEAD PR事件Run | 两者base #132；各ahead1/behind0；#126仅AGENTS/启动自检；#136负责ERRORS/blueprint/D1-D9，E-147已入档；Open未合并 |

### 本轮集成闭环与边界
- 已完成并重测：#125→#139；#142与#123刷新到新#139；#124刷新到新#123；#137追平main；#140刷新到新#137；#133合并U27展示与U15/U16全球情报；#143刷新到新#133并获得精确HEAD PR事件CI。
- #139新HEAD同时包含#125的Watchdog重复回执/分组顺序/POOL_TEST隔离修复与事实写入计数；旧275 tests已由新HEAD 276 tests取代。
- #143最新HEAD含独立进程Worker锁回归，精确PR事件CI 326 tests / OK；不再沿用旧261/262 tests或push-only结论。
- #133最新HEAD仅有Push事件323 tests；上一HEADPR事件323 tests。当前HEAD与上一HEAD差异为workflow分支过滤配置，当前HEADPR事件Run尚未回读到。
- E-147已写入ERRORS与蓝图索引：严格日期往返、缺失/非法total fail-closed；#131真实API、全板块覆盖、字段/单位稳定性和U13生产接线仍未验证。
- 所有PR仍Open/未合并；不自动合并、不改生产Cron/Secret/Runner权限/策略阈值/真实通知/U08。

## #143最终多进程回执更新｜2026-12-26
- #143当前HEAD `015a5f2d019323dfcaeec8dbc811c7b2201383e6`，base=#133当前HEAD `b7fd914aa25c42fe7be3553e9a8fc2bae879fab3`，compare ahead3/behind0；PR Draft/Open/未合并。
- 精确HEAD Push Run `51932491392` / Job `160564452023` 与PR Run `51932496680` / Job `160564469310`均SUCCESS；两份日志均确认326 tests / OK。
- `test_worker_lock_is_exclusive_across_processes`通过；同时保留并发入队、双Worker互斥和锁文件不误删回归。全部provider mock，真实通知default-off，真实渠道送达未验证。
- 本节覆盖上一实时快照中#143 HEAD `f4d1d6dc907944fde91c38e890819ca8461bdbf6`及ahead1状态；历史回执保留，不再作为当前HEAD。

## #143最新文档提交后最终双事件回执｜2026-12-26
- #143当前HEAD `e79ad87474ba48e46b6f61e99aed8bfff65c8a67`，base=#133 HEAD `b7fd914aa25c42fe7be3553e9a8fc2bae879fab3`，compare ahead5/behind0，PR Draft/Open/未合并。
- 精确HEAD Push Run `51932834414` 与PR Run `51932839919`均SUCCESS；两份Job日志均确认326 tests / OK。
- 本次提交为最新自学习/状态回执更新；代码保留多进程Worker锁测试 `test_worker_lock_is_exclusive_across_processes`、并发入队去重和双Worker互斥。真实通知仍default-off，provider mock，真实渠道送达未验证。
- 本节覆盖前述#143 HEAD `015a5f2d019323dfcaeec8dbc811c7b2201383e6`（326 tests）历史快照；当前HEAD以本节为准。

## 文档owner最终基线与回读｜2026-12-26
- #132 PROGRESS owner当前HEAD `8368c698bb4be2292797eb78eb67d981913ec4b7`；精确PR Run `51933097590` / Job `160566381446` SUCCESS，243 tests / OK。
- #126当前HEAD `9f561d040cfac24ee8c4224f31acba45b12e3d4b`，base=#132当前HEAD，ahead1/behind0；仅AGENTS与启动自检文档，无精确HEAD PR事件Run。
- #136当前HEAD以PR #136元数据为准，base=#132当前HEAD；仅ERRORS/blueprint/D1-D9文档，无精确HEAD PR事件Run；E-147在ERRORS与蓝图索引均已回读。
- #143当前HEAD `e79ad87474ba48e46b6f61e99aed8bfff65c8a67`，base=#133 `b7fd914aa25c42fe7be3553e9a8fc2bae879fab3`，ahead5/behind0；Push Run `51932834414` 与PR Run `51932839919`均SUCCESS，326 tests / OK。
- #133当前HEAD `b7fd914aa25c42fe7be3553e9a8fc2bae879fab3`，base=#124 `0e2e15adcaac7f539d1b72b8665a9f55ada05eb7`，ahead2/behind0；当前HEAD Push Run `51932071800` 323 tests / OK，上一HEAD PR Run `51931890859` 323 tests / OK。当前HEAD同SHA PR事件Run仍未回读到。
- 本节覆盖此前文档PR HEAD/回执记录；所有候选仍Open、未合并。生产运行、真实市场数据接入、真实通知送达仍分别待验证，不阻塞沙箱迭代。

## 当前D5-D7父子分支与回执覆盖｜2026-12-26

以下为最新实时状态入口，前文旧HEAD/旧Run均保留为历史记录。

- **#125 Watchdog**：HEAD `2d37beb3acd8575c3bbf5db36fc47a2861a96b58`，PR/Push Runs `51943549688`/`51943545135` SUCCESS，276 tests；新增market_all symbol/计数严格校验。
- **#139写入血缘**：已基于最新#125刷新，HEAD `92651ac273ab4ccac6d02a14477ce20a62342ccf`，compare #125→#139 ahead10/behind0；Push Run `51945755964` SUCCESS。父线非法UTF-8单文件隔离与子线写入计数透传共存；回归文件保留真实bytes([0xFF])夹具。
- **#123 G3/G4**：已基于最新#139刷新，HEAD `59024ebf869776f35801b11be92107b3fcf50d30`，compare #139→#123 ahead5/behind0；Push/PR Runs `51945803008`/`51945808634` SUCCESS。
- **#142事实快照**：已基于最新#139刷新，HEAD `3703a65b1f4560da4fa57650f5f051b21783a175`，compare #139→#142 ahead4/behind0；公共Runner Run `51945911142` / Job `160606720968` SUCCESS，same-second不同payload独立落盘。
- **#137 U26**：HEAD `609214893e21d982400fc816a57f975cd6cea936`，PR Run `51931766066` SUCCESS；#140 C5消费者HEAD `cdeed3347fd310d0397f63c3a965924262949b49`，PR Run `51943252276` SUCCESS；#137→#140 ahead7/behind0。C6仅生成人工复核候选，不自动修改策略。
- **#133/#143通知链**：#133新HEAD `7d71e1d3a4d5371b59536c35f664dea7c7e0aa80`，PR Run `51946128883` SUCCESS；#143新HEAD `fba6fc9e33837c7dd5f575a34c32bf90f9aab315`，PR Run `51946148377` SUCCESS。#124→#133→#143已刷新；outbox默认关闭，真实发送仍未批准/未验证。
- **#132/#136文档顺序**：#132最新HEAD `7d462f3396c690585cd04d3884e3791584fc9e2f`，PR Run `51946010574` SUCCESS；#136已将#132最新HEAD纳入base刷新，本PR只维护ERRORS/blueprint/D1-D9学习记录，不修改PROGRESS。

所有PR保持Open/未合并；CI成功不等于生产自然运行。

## B3市场广度候选交叉引用｜2026-12-26

- PR #144：`0d5709ec0474dd00e33b6d5bb3d2b9c981dca097`；Native PR Run `51947284266` SUCCESS，公共Runner精确HEAD Run `51947294160` / Job `160611022781` SUCCESS。
- 当前仅为U14 opt-in隔离候选，默认关闭；东方财富池仅近期数据且没有可验证盘中source_available_at，故事实保持partial，不可用于ASOF_READY或生产评分。
- ST、停牌、新增/退市状态仍unknown；同语义第二源与完整历史仍待补齐。

## B2/B3 U14市场历史与广度候选交叉引用｜2026-12-26

- PR #144最新HEAD `480049d66ecb4b6a25844ffb369b232ced4a4eda`；Native PR Run `51947689464` SUCCESS；公共Runner精确HEAD Run `51947722112` / Job `160612352955` SUCCESS。
- B2：新增最多10只股票的Tencent分钟观察事实；累计量额delta只按观测值计算，counter reset不插值；HH:MM无可验证日期，source_timestamp保持missing；当前仅append-only per-run，不宣称rolling retention完成。
- B3：Sina涨跌/板块广度与Eastmoney近期涨停/跌停/炸板池；qdate仅诊断，池/快照只做代码重叠；ST/停牌/上市退市与第二独立同语义源仍缺。
- 两个适配器默认关闭，质量partial，不进入ASOF_READY，不接生产评分。

## PR #144 B2/B3最终回执｜2026-12-26

- 最新HEAD `aca1e924d436373c65f998a43a687cdf2330f68f`；Native PR Run `51948232747` SUCCESS；公共Runner Run `51948248257` / Job `160614030305` SUCCESS。
- B2分钟事实索引保留每只股票最近20个data_date引用，物理fact不删除；Tencent返回日期不可验证，source_timestamp missing。
- B3涨跌/板块广度及Eastmoney近期涨停/跌停/炸板池；池与快照只做代码重叠诊断，源时间缺失，ST/停牌/上市退市unknown。
- 两适配器默认关闭，质量partial；不进入ASOF_READY或生产评分。

## D1-D9并行依赖与候选审计增量｜2026-12-26

- 父子分支链 `#125→#139→#123→#124→#133→#143`、`#139→#142`、`#137→#140`已刷新，所有compare ahead且behind=0；每个更新后HEAD均有SUCCESS CI。
- #136最新HEAD仍为 `6127f3f7714f0b4634ced80de77ba66ba5c7901a`，base #132 HEAD `7d462f3396c690585cd04d3884e3791584fc9e2f`，ahead16/behind0；本次只更新blueprint与D4/D5自学习文档，`PROGRESS.md`仍由#132独占。
- B4 Qlib/BaoStock与A4 THS仅为研究候选；授权、来源可用时间与系统历史PIT未通过，不得标记生产验收。


## 旧父线PR #42/#51/#52/#55/#56逐项对账｜2026-12-26

- PR #42 HEAD `d7a8882552f6dd86f95df7244e431254da17cc7c`，相对main 268 ahead/561 behind，GitHub mergeable=false/dirty；不得整支合并。
- PR #51 U13/U14旧实现的逐日资金窗口、U14日线历史/缺口基座已在当前main存在；进一步的U13 PIT、板块源和U14分钟/广度分别由#128/#130/#131/#144增强。旧PR的Actions workflow与过期PROGRESS/ERRORS契约测试不复制。
- PR #52的逐组逐单元回执终态校验、PR #56的U14先行/U28-U16后置已由当前main-based PR #125承接；#125 HEAD `c00655e0cb510139420c5a6a243ce9b4465bd8e1`，PR/Push Runs `51958087491`/`51958082711` SUCCESS。
- PR #55 research-mode fail-closed guard已存在于main `core/unit.py`与`tests/test_unsupported_unit_mode_guard.py`；真实research sandbox仍未实现。
- 旧PR均未自动关闭或合并；剩余A2只等待Owner决定旧PR归档/关闭，以及是否从#42提取其它未覆盖的独立文件。该等待不阻塞当前独立修复任务。

## A2旧PR对账及A3连续性最新回执｜2026-12-26

- #42仍为268 ahead/561 behind、mergeable=false/dirty；不整支合并。
- #52/#56有价值的watchdog receipt/order功能已由#125承接；#55 research guard已在main；#51 U13/U14旧实现由#128/#130/#131/#144新候选替代。旧PR未自动关闭。
- #130最新HEAD `32386efaa82ef5869b7431587a4f66f26d6ef896`；代码HEAD `ea23ffc2cd94742b900ebe38dee053288427d483`，Run `51961035055` / Job `160654120299` SUCCESS，48专项/268全仓测试。
- #144 U14严格ticktime HEAD `21ae23b7e40c5d66dfb1cf4a144ffa0cbfd19c69`，267 tests/OK。
- #131 THS支持即时/3/5/10/20日行业90行、概念387行快照，但data_date/source_available_at缺失，不是历史PIT。
- #145 Qlib full manifest通过；#146 BaoStock四日全市场样本通过，但停牌volume/amount为空需保留UNKNOWN，底层数据授权与系统PIT未知。

## B4/A4断点续验增量｜2026-12-27

- **B4 Qlib缺失日线定向补查**：PR #146最新定向查询Run `51962173445` / Job `160657686339` SUCCESS。BaoStock 0.9.4对Qlib all.txt三只缺daily-close证券返回历史日线：000787.SZ 3,785条（1997-06-26至2013-02-08，7个复权因子事件）；000805.SZ 3,590条（1998-05-29至2013-03-27，2个事件）；600003.SH 2,547条（1999-08-10至2010-02-26，7个事件）。三只均在最后历史交易日证券池中。该证据只说明独立供应商样本存在，不代表Qlib归档文件已修复或完整退市覆盖已认证。
- **B4限制**：BaoStock无可核验source_available_at；当前API回查不能证明小艺在历史as-of当时已知；底层数据再分发/生产使用权利UNKNOWN；复权basis不可与Qlib/Tushare混用；停牌日空成交量额保持UNKNOWN，不补0。B4整体仍非ASOF_READY。
- **A4源候选**：Tushare `moneyflow_ind_ths`官方文档称每日盘后更新、始于2024-09-10、单次最多5000条、需6000积分，含trade_date及行业字段。它是需授权/积分的日级历史候选，不是已确认永久免费源，且未提供精确provider publication timestamp；不能直接填source_available_at或宣称PIT合格。AKShare THS即时及3/5/10/20日接口是当前时刻排行快照，不等于逐日历史。
- 证据入口：BaoStock回执见PR #146；Tushare接口说明 https://tushare.pro/document/2?doc_id=343；AKShare接口说明 https://github.com/akfamily/akshare/blob/main/docs/data/stock/stock_board.md。
- 已将本轮回执同步至父Issue #61、PR #145/#146、PR #131及Issue #74。生产接线、策略/阈值、Cron、Secret、真实通知和U08均未改动。


## B4/A4官方文档交叉核验补充｜2026-12-27

- BaoStock官方K线文档说明：停牌日OHLC通常等于前收盘，成交量/成交额为0、换手率为空；并明确其复权采用“涨跌幅复权法”，与同花顺/通达信等可能不同。参见 https://www.baostock.com/mainContent?file=stockKData.md 。本次实际批量/定向查询中部分停牌成交量额返回空字符串，因此仍按接口原始值保留UNKNOWN，不擅自把空字符串转换为0；不同接口的空值/零值行为须分接口记录。
- BaoStock官方免责声明只描述网站内容知识产权及第三方权利责任，没有明确授予底层行情数据的再分发/生产使用权；故底层数据授权继续UNKNOWN，不因Python客户端BSD许可或免费API推断可商用/再分发。参见 https://www.baostock.com/disclaimer 。
- A4新增独立口径候选：Tushare `moneyflow_ind_dc`（东方财富板块资金流）每日盘后更新、6000积分、最多5000条；字段含trade_date、content_type、ts_code、name、net_amount等。可与`moneyflow_ind_ths`形成供应商来源不同的候选对账，但必须保留不同口径、单位与分类，先做映射覆盖测试，不能直接相加。官方说明 https://tushare.pro/document/2?doc_id=344 。两接口均非已确认永久免费，且无精确provider publication timestamp；仍不满足已验证免费PIT源。


## D1 Watchdog回执时间元数据修复｜2026-12-27

- PR #125精确HEAD `2317003472f9877dfdb0d9095f1d5d142510c65c`：修复`_latest_unit_attempt_summary()`筛选单元最新回执时丢弃组级`started_at/finished_at`的问题，现保留原summary元数据，仅替换过滤后的receipts。
- 根因证据：前一HEAD PR Run `51964112985` / Job `160663815460`，290 tests中1项失败；日志显示完整当日U14 market feed被误判为不可复用，watchdog重复纳入U14。失败点`test_complete_market_feed_receipt_prevents_duplicate_u14_fetch`。
- 修复后精确HEAD PR Run `52007842889` / Job `160802947411` SUCCESS；日志回读 **290 tests / OK**，只读manifest **28 units / 0 errors / 19 warnings**，manifest artifact已上传。
- PR #125相对main compare ahead82/behind0，Open/未合并。子线#139、#142仍需在父线更新后重新对齐；不将当前PR125通过等同于子线全部同步。
