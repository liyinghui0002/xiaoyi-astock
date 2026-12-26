# 豆包MainAgent D6-D8状态对账（2026-12-26）

## D6：PR去重与关闭边界
- 旧PR替代关系已只读盘点：#98→#108、#99→#112、#100→#113、#87/#93→#102等；通知线#58→#59→#67，其中#67关闭未合并且已无差异，安全mock-only候选由#133承接。
- D6的归并表可以完成，但“可关闭”不等于“已关闭”；issue原规则要求Owner批准，未获批准不关闭旧PR。
- 多窗口协作以Issue评论锁和文件范围锁避免重叠编辑；同一文件/分支变更串行刷新。

## D7：事实血缘
- PR #79已合并，main具备fact_id/fact_version基础事实身份；PR #120已合并，具备G1/G2只读跨日账本。
- PR #123 G3/G4仍Open未合并，HEAD `3728144f35f9f7da81304cc616b1f3d9c5ed012e`；CI通过不等于独立Review或main生效。D7只能记部分完成。

## D8：U28预热状态
- main `units/u28_pre_layout.py::_broad_snapshot_watch()`在baseline_ready_count为0时返回warming_up；coverage回传broad_path_status。
- PR #36合并后，watchdog要求status为ready/warming_up且snapshot_rows_written>0，避免把无快照写入误判为完成。
- PR #36 Run `51187464230` / Job `158097616416` SUCCESS，49/49 tests。
- 20个交易日基线需要自然积累；未满基线时warming_up是预期状态，不是系统失败。

## 未执行边界
- 未关闭任何旧PR；未修改U28策略阈值、cron、Secret或生产SQLite。
- 未把PR #123的未合并内容写成main已生效。
# 豆包MainAgent D5-D8当前状态对账｜2026-12-26 14:15 +08

> 本文件覆盖此前D5/C4-C6/D7的旧状态结论；历史记录保留，不再作为当前缺口。以GitHub当前精确HEAD和对应Run为准。

## D5：旧PR替代与候选现状
- #62→#77/#108（U26持久化/去重已合并）；#63→#78（U13/U14资金基座已合并）；#66→#114（U23-U25已合并）；#69/#70→#120（G1/G2已合并）；#71严格boolean能力已在main。
- #64/#73 afterhours/watchdog由#76/#103部分合并，剩余隔离回归由#125承接。#125 HEAD `74832ff9a43b824354de6e7f0867f6456ec9ef3c`，Runs `51887960117`/`51887965066` SUCCESS，265 tests；重复必需回执两种顺序拒绝，未合并。
- #65 U26生命周期候选：#137为唯一canonical，HEAD `b35e592c875ff56a9388cd9289083d537afd8904`，Run `51903089599` SUCCESS，260 tests。#138同12文件重叠，停止编辑，不与#137并合。
- **C4已在#137候选实现**：来源策略分类、显式分类优先、策略角色不推断股票身份；false_positive/false_negative要求60日成熟证据；数据质量flags显式标注缺股价事实、source_timestamp/collected_at未知、质量元数据/基准缺失、非PIT历史回补。
- **C6已在#137候选实现**：learning_candidates仅供人工复核，成熟60日样本至少5个、同类错误至少2次；含证据、反例、适用条件、失效边界、验证与审批状态；默认not_approved且strategy_change_applied=false；U28 research_only隔离。
- **C5在#140候选实现**：HEAD `f625f3306275772e4f1b50140bc804eee502224e`，base #137；Runs `51903172815`/`51903176761` SUCCESS，266 tests。U23读取U26成熟度，U24消费最新revision/outcomes并保留空历史fallback，U25按revision优先去重、统计insufficient与learning候选审批状态。需#137先集成再刷新#140。
- #67通知线由#133安全mock-only/default-off候选承接：HEAD `a94405bb52651cbdf61fd34265ee0169b6bb2501`，Runs `51896023962`/`51896023985` SUCCESS，259 tests。过期/畸形/缺day消息标stale并跳过；未发送真实消息、未配置Secret、未启用渠道。
- D5整体状态：代码/沙箱候选阶段部分完成；#125/#133/#137/#140仍未合并。生产/真实股市验证是非阻塞后续预约。

## D6：PR去重与关闭边界
- 替代关系已盘点；关闭superseded PR仍需Owner决定。PR #137是#138的canonical候选，但未获Owner批准不自动关闭#138。
- 多窗口共享文件锁：#123/#124/#125共享workflow；#128/#130共享U13主文件；#132独占PROGRESS.md；#136负责ERRORS/blueprint/D1-D9自学习，已恢复PROGRESS为main原文；#133与#136共享blueprint，须在#136集成后刷新。

## D7：事实血缘与治理观察
- #79事实身份、#120 G1/G2已合并。
- PR #139负责facts_written/facts_written_count/events_written/outputs_published写入计数和run_group透传；HEAD `757d9d65915dabce74f7d8e858c1cdf405af4032`，push Run `51909800513`与PR Runs `51909803530`/`51909803603` SUCCESS，248 tests / OK。E-146修复：date-only source_timestamp映射UNKNOWN、clock-only映射time_only，避免被误当完整时间戳。
- PR #123负责G3/G4只读观察；HEAD `d3d36621df2dd67f6270981da15f6464d290ec00`，Run `51896530008` SUCCESS，259 tests。损坏消费引用UNKNOWN、完整ISO日期解析、北京时间周度窗口、legacy fact identity和动态Markdown围栏已通过测试。
- 集成顺序：先#139，再将#123刷新到新main并验证新回执字段消费。consumed_fact_ids覆盖仍partial；不能把当前候选说成全入口完整血缘，也不能宣称生产G3/G4已验证。

## D8：U28预热
- PR #36已合并；warming_up与watchdog最小写入验收已通过49/49。20交易日基线自然积累中，warming_up是预期状态，不是代码失败。

## 边界
- 所有PR仍Open/未合并；CI通过只代表精确候选HEAD沙箱通过。
- 未自动合并、未改生产Cron/Secrets/Runner权限/策略阈值/真实通知/U08私有数据；不交易。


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
| #125 Watchdog | `9136e5abcd287c78916ace9d776ecb72e27c1635`；Run `51930714238`，271 tests / OK | base main；当前main...HEAD ahead59/behind0；#139前置 | Open，未合并 |
| #139 写入血缘 | `7f7119b12f5bf1f376e250f819eb02b239ddf106`；Run `51928223989`，专项7+6、全仓275 tests / OK | base #125旧共同祖先；相对#125当前HEAD ahead7/behind4；唯一共享代码文件`ci/run_group.py`，需先吸收#125最新改动再重测 | Open，未合并；当前回执基于旧父线 |
| #142 同秒事实快照 | `139ec216fce15e1bc33eeee29210bebec3e16f25`；Run `51929552280`，专项8+6、全仓276 tests / OK | stacked #139；当前#139...#142 ahead7/behind0；待#139重基线后再刷新 | Draft/Open，未合并 |
| #123 G3/G4 | `289330f88230634c9fe3340a91d2b6579f6b4859`；Run `51928605256`，291 tests / OK | base #139当前HEAD；消费写入血缘字段 | Open，未合并 |
| #124 U15/U16全球情报 | `a1475a5e1ca9c1363a48b1cd956bec533c76627b`；Run `51928791531`，306 tests / OK | base #123当前HEAD；与#133共享`units/u27_display.py` | Open，未合并 |
| #128 U13历史隔离 | `2309944c18dc9083f1132ce6ef166bec686aef8b`；Run `51928859267`，252 tests / OK | base main；#130前置 | Open，未合并 |
| #130 U13盘后资金历史 | `c1b4347cc596b9b1ecc9ac73d0f63f2f4097629e`；Run `51929041098`，257 tests / OK | base #128当前HEAD | Open，未合并 |
| #131 U15板块适配器 | `a26a076d80620a953198fa06ecd497d6b5b06927`；Run `51929980149` / Job `160556552456`，253 tests / OK | base main；ahead11/behind0；独立候选，不接U13生产轮转 | Open，未合并 |
| #137 U26生命周期 | `7810e58d17d3587de634c31a1ea5efe211473f5f`；Run `51926849754`，269 tests / OK | base main旧SHA；main...HEAD ahead46/behind27；#140前置，需刷新基线 | Draft/Open，未合并 |
| #140 U23-U25消费者 | `da63bcdfdac79d4ff1637ba18ba09ecfbc420c2a`；Run `51927717417`，281 tests / OK | stacked #137；随#137刷新后重测 | Draft/Open，未合并 |
| #133 U27 default-off outbox | `a94405bb52651cbdf61fd34265ee0169b6bb2501`；PR Runs `51896023962`/`51896023985`，259 tests / OK | base main旧SHA；main...HEAD ahead6/behind27；与#124共享`units/u27_display.py`，与#136共享blueprint | Draft/Open，未合并 |
| #143 U27并发硬化 | `7b09e77f18c984e49979b55de63487ab875b94d1`；仅Push Run `51929397204`，261 tests / OK；**未查到同SHA PR事件Run** | stacked #133；main...HEAD ahead12/behind27；待上游重基线并触发PR事件CI | Draft/Open，未合并 |
| #132 PROGRESS实时快照 | `2dda78d9d2e8bba4ad7780504db1eed554bb0e4c`；PR Run `51930562374` SUCCESS（文档PR，不以此宣称代码测试数） | base main；ahead4/behind0；PROGRESS唯一写入owner | Open，未合并 |
| #126 启动自检/AGENTS | `5693c9caed96f5b5a54f0cf0101010d07b50061f`；当前HEAD无PR事件Run | base #132；ahead1/behind0；只改AGENTS与启动自检文档 | Draft/Open，未合并 |
| #136 ERRORS/blueprint/D1-D9 | 最新HEAD以当前PR元数据为准；本轮新增E-147与D5/D6实时快照 | base #132；仅负责ERRORS/blueprint/D1-D9，不修改PROGRESS | Open，未合并；文档变更无代码测试回执 |

### 当前依赖与回执边界
- 主线顺序：#125 → #139 →（#142、#123）→ #124；#128 → #130；#137 → #140；#132 → #126/#136；#124/#136完成上游整合后再刷新#133 → #143。
- #139当前与#125最新HEAD有4个提交差异，且共享`ci/run_group.py`；不能把#139旧父线的275 tests当作吸收#125后新基线的验收。先逐文件合并，再对新HEAD重跑。
- #143的261 tests是Push事件，不是PR事件；待重基线后必须检查同SHA PR事件Run。
- #131：沙箱通过；供应商金额为估算、source_available_at UNKNOWN；真实API连通、全板块覆盖、字段/单位稳定性和U13生产接线未验证。
- 所有PR均Open/未合并；本快照不授权自动合并。生产Cron、Secret、Runner权限、策略阈值、真实通知和U08私有数据保持不动。

## 串行重基线后最新实时状态｜2026-12-26（覆盖上一节快照）

> 所有HEAD、base、事件类型和测试数字均在本轮重基线后回读；上一个实时快照保留为历史。PR未合并，沙箱回执不等于生产验收。

| PR | 最新HEAD | 精确HEAD回执 | 当前base/依赖与状态 |
|---|---|---|---|
| #125 | `01cd1e9a5cccad3ed118c28897d021e0a2713b03` | PR Run `51935082778` / Push Run `51935077339`：273 tests / OK | base main；ahead62/behind0；Open未合并 |
| #139 | `a31b579dbdae6981e2549ef757d8a976ad5ede02` | PR Run `51936043986` / Push Run `51936038086`：专项7+6、全仓278 tests / OK | base #125 HEAD `01cd1e9...`；ahead8/behind0；Watchdog坏回执隔离与facts写入血缘共存；Open未合并 |
| #142 | `68c5493146dbb5b763742c7681202cae59d1894e` | PR Run `51936170995`：专项8+6、全仓279 tests / OK | base #139 HEAD `a31b579...`；ahead3/behind0；Draft/Open |
| #123 | `47e666c15e9a8f603838e10ea7a9aad6c297d44d` | PR Run `51936232265` / Push Run `51936226321`：294 tests / OK | base #139 HEAD `a31b579...`；ahead4/behind0；#124下游；Open未合并 |
| #124 | `aeac1d455abdecfc7f3c1c06b6f33a5b2c87bb23` | PR Run `51936752872` / Push Run `51936747807`：309 tests / OK | base #123 HEAD `47e666c...`；ahead9/behind0；U15/U16与U27展示安全渲染；Open未合并 |
| #128/#130 | #128 `2309944c18dc9083f1132ce6ef166bec686aef8b` / #130 `c1b4347cc596b9b1ecc9ac73d0f63f2f4097629e` | #128 Run `51928859267`：252 tests；#130 Run `51929041098`：257 tests；均OK | #128 base main；#130 base #128；Open未合并 |
| #131 | `a26a076d80620a953198fa06ecd497d6b5b06927` | PR Run `51929980149`：253 tests / OK | base main；ahead11/behind0；E-147已入ERRORS/blueprint；source_available_at UNKNOWN，真实API/覆盖/生产接线未验证 |
| #137/#140 | #137 `609214893e21d982400fc816a57f975cd6cea936` / #140 `bd648ba366050eabfe10aff5f8519ad49774373e` | #137 Run `51931766066`：269 tests；#140 Run `51931797121`：281 tests；均OK | #137 base main；#140 base #137；均ahead1/behind0；Draft/Open |
| #133 | `6c0a8d741eaaab445202708f0e88862ea8279cd1` | PR Run `51936869117` / Push Run `51936865014`：325 tests / OK | base #124 HEAD `aeac1d4...`；ahead6/behind0；workflow目标base过滤已修复；Draft/Open，真实发送关闭 |
| #143 | `9f4434456c6b4916a07bad6200f3abdb25deb0af` | 精确HEAD PR Run `51936938862`：328 tests / OK | base #133 HEAD `6c0a8d7...`；ahead3/behind0；含线程+多进程锁回归；Draft/Open，provider mock、真实通知关闭；当前HEAD无Push事件回执 |
| #132 | `b1f76202dd2adb77e5996cd4c3d4220b14966b57` | 当前HEAD未检出PR事件Run；上一已验HEAD `300a4e47...` PR Run `51935343110`：243 tests / OK | base main；PROGRESS唯一owner，Open未合并 |
| #126/#136 | #126 `e979c1f5f556ba0a675e6f687cc5d6fc28859fb3` / #136 `86e95814261bb82bec4582257e0647494698ea32` | 文档静态回读，均无精确HEAD PR事件Run | 两者base #132 HEAD `b1f7620...`；#126 ahead2/behind0；#136 ahead9/behind0；#126仅AGENTS/启动自检；#136负责ERRORS/blueprint/D1-D9，E-147已入档；Open未合并 |

### 本轮集成闭环与边界
- 已完成并重测：#125→#139（双事件278 tests）；#142/#123刷新到新#139（279/294 tests）；#124刷新到新#123（双事件309 tests）；#133刷新到新#124（双事件325 tests）；#143刷新到新#133（PR事件328 tests）。#137→#140及#128→#130依赖线保持独立。
- #139新HEAD同时包含#125的Watchdog异常coverage/market_all类型隔离、损坏JSON根节点跳过及事实写入计数；精确HEAD双事件278 tests / OK。
- #143最新HEAD `9f443445...`含独立进程Worker锁回归，重基线后精确PR事件CI 328 tests / OK；旧261 tests Push-only与旧326 tests回执均保留为历史。
- #133最新HEAD `6c0a8d7...`已补实际PR目标base过滤，重基线后PR/Push双事件均325 tests / OK；#143已随之刷新。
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

## D6-D8当前状态覆盖｜2026-12-26

- #137 U26生命周期候选HEAD `609214893e21d982400fc816a57f975cd6cea936`，PR Run `51931766066` SUCCESS；#140 U23/U24/U25消费候选HEAD `cdeed3347fd310d0397f63c3a965924262949b49`，PR Run `51943252276` SUCCESS；compare #137→#140 ahead7/behind0。C6学习只输出人工复核候选，不自动改阈值/权重/策略。
- #139写入血缘最新HEAD `92651ac273ab4ccac6d02a14477ce20a62342ccf`，Push Run `51945755964` SUCCESS；#123 G3/G4最新HEAD `59024ebf869776f35801b11be92107b3fcf50d30`，Push/PR Runs `51945803008`/`51945808634` SUCCESS；#142同秒快照HEAD `3703a65b1f4560da4fa57650f5f051b21783a175`，公共Runner Run `51945911142` / Job `160606720968` SUCCESS。
- #133 U27 outbox HEAD `7d71e1d3a4d5371b59536c35f664dea7c7e0aa80`，PR Run `51946128883` SUCCESS；#143并发写入锁HEAD `fba6fc9e33837c7dd5f575a34c32bf90f9aab315`，PR Run `51946148377` SUCCESS。默认仍关闭真实外发，mock/沙箱通过不等于用户手机送达。
- #132文档主线HEAD `7d462f3396c690585cd04d3884e3791584fc9e2f`，PR Run `51946010574` SUCCESS；#136当前base已刷新到该HEAD。PROGRESS由#132独占；本PR只负责ERRORS/blueprint/D1-D9学习记录。
- 上述候选均未合并main；生产自然receipt与真实通知送达仍分别待自然运行/用户明确批准。

## 2026-12-27断点续验：B4/A4跨线状态

- B4：BaoStock对Qlib all.txt三只缺daily-close证券完成定向历史查询，Run `51962173445` / Job `160657686339` SUCCESS；000787.SZ 3,785行、000805.SZ 3,590行、600003.SH 2,547行。此为独立供应商样本，不等于Qlib归档修复或全量退市覆盖认证。source_available_at、系统历史PIT、底层数据使用/再分发权利仍UNKNOWN；复权basis隔离；停牌日空量额UNKNOWN。
- A4：新增Tushare `moneyflow_ind_ths`日级历史候选（每日盘后、2024-09-10起、6000积分、最多5000行），但非已确认免费源且无精确provider publication timestamp；THS多周期排行仍是当前快照，不当作逐日历史。A4仍未通过免费、授权、来源可用时间和跨源同义对账验收。
- PR #145/#146、#131、父Issue #61与Issue #74均已同步本轮回执；未更改PROGRESS.md（由#132独占）。本PR #136仅负责ERRORS/blueprint/D1-D9学习文档。
- 安全边界不变：研究/沙箱状态不提升为生产；不改策略、Cron、Secret、Runner权限、真实通知或U08私有数据。


## 2026-12-27官方数据契约与授权补充

- BaoStock官方K线说明其停牌日OHLC=前收盘、成交量/额为0、换手率为空，并采用涨跌幅复权法，和同花顺/通达信可能不同。实际查询接口有空字符串样本，必须按接口原始返回保留UNKNOWN，不能将空值统一补0。官方说明：https://www.baostock.com/mainContent?file=stockKData.md 。
- BaoStock免责声明没有明确授予底层行情数据再分发/生产使用权；权利仍UNKNOWN。https://www.baostock.com/disclaimer 。
- A4第二日级候选`moneyflow_ind_dc`（东方财富板块资金流）与`moneyflow_ind_ths`（同花顺行业资金流）均每日盘后、6000积分门槛，前者最多5000条且含trade_date/content_type/ts_code/net_amount；两套供应商口径需独立映射/对账，不能直接混合。官方说明：https://tushare.pro/document/2?doc_id=344 与 https://tushare.pro/document/2?doc_id=343 。两者均未证明精确来源发布时间或永久免费可用。


## 网络重复对话/多窗口并发防重复实现协议｜2026-12-27

网络抖动、客户端重连或重复对话可能让同一任务同时出现在多个聊天窗口。窗口之间不共享实时执行上下文，不能假设“我已经做过”或“另一个窗口没有在做”。所有窗口一律视为潜在并发执行者，按以下协议防止重复造轮子和互相覆盖：

1. **先查唯一任务入口，再碰代码。** 对豆包线以父Issue #61为唯一业务主线入口；先读取最新评论/任务认领回执，再搜索目标仓全部Open PR、对应分支、changed files、HEAD/base、compare及精确SHA的PR/Push/公共Runner回执。#68/#72/#74是治理/复查关联，不另算独立业务任务。旧PR #42/#51/#52/#55/#56等已存在替代关系，不因聊天窗口重复而新建替代分支。
2. **任务身份按语义而非标题去重。** 每项工作以“目标/验收条件 + Issue + canonical PR/branch + 文件范围”识别；同一目标已有代码/测试/分支时，其他窗口默认只读复核并把发现写到同一PR/Issue，不另开PR、不复制实现。
3. **认领回执是协作锁，不是平台原子锁。** 开始写入前在#61追加短claim：工作包、执行者/窗口标识、目标PR/branch、允许修改的文件、起始HEAD、开始时间、下次检查/过期时间。结束或转入等待时追加release/预约回执。当前xiaoyi-astock未发现独立canonical active-task-index，Issue评论锁只是人工可见的advisory lock，不能声称有原子租约或自动防重；若发现两个窗口的claim重叠，停止写入，先只读协调。
4. **同文件单写者 + HEAD/Blob CAS。** 同一文件/共享workflow同一时刻只允许一个写者。每次写入前重新读取PR HEAD和目标文件Blob SHA；若任一值与上次检查不同，说明其他窗口已推进，立即放弃基于旧快照的写入，重新审阅最新diff/测试，不得覆盖或force-push。写后回读分支HEAD、文件Blob SHA和PR diff。
5. **CI绑定实际受测对象。** 优先要求当前PR HEAD精确Run；若使用临时base/PR merge ref/公共Runner，必须记录实际checkout/merge SHA，并比较源代码与测试文件Blob SHA。只有代码和测试Blob完全一致时，才可说明“同一代码/测试已由该沙箱验证”；不能把它写成当前PR HEAD原生CI，也不能把文档-only后续提交伪装成代码重测。
6. **状态冲突时以最新远端事实为准。** 评论、聊天摘要、旧Run、旧HEAD都可能滞后；报告前再次读取PR元数据和Run。若新HEAD已推进，旧回执只保留为历史，不能继续标记当前HEAD已通过。
7. **等待不扩散。** 一个窗口/一个CI等待只阻塞直接依赖；为等待项写next_check_at和备用路线，其他无依赖工作继续。不得为抢进度重复触发有副作用的采集、通知或生产任务。
8. **替代PR只标记superseded，不擅自关闭。** 保留历史diff/证据；关闭旧PR或合并任何候选仍按Owner授权执行。

**本轮碰撞案例（事实回读）：** PR #130在本次只读核对期间HEAD连续推进（曾观察到f6b08f...、4b1ad0...，随后为65ca777...）；较新的PR评论仍记录较早HEAD，证明仅凭评论/聊天快照会产生过期结论。当前65ca777...对应代码/测试Blob与公共沙箱Run 52008962608所测试merge tree的三个核心文件Blob一致，273 tests / OK；这只证明相同代码/测试内容的沙箱证据，不等于当前PR HEAD原生PR CI。后续所有窗口必须先回读HEAD再行动。
