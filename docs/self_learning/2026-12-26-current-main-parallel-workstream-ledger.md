# 2026-12-26 全小艺模式断点续接与并行工作台账

## 执行规则
- 每次开始/恢复前回读AGENTS、PROGRESS、ERRORS、docs/blueprint、cross-repository architecture、deployment、Issue/PR/Actions、成功与失败案例。
- 先核对当前main和开放分支/PR，查唯一owner/写入scope；有重叠时先确定唯一主分支，不同时改同一文件。
- 无硬依赖的任务并行推进；共享文件改动按顺序整合；等待CI时继续其他独立审查。
- 单元失败只隔离本单元；不把数据质量warning升级为全局门禁。
- 明确区分：代码完成、精确HEAD CI、单元动态运行、自然schedule、生产数据真实性、生产验收。
- 不擅自修改生产cron、Secret、Runner权限、交易策略或U08私有数据；未获批准的调度变更保持未合并候选。
- 不声称其他AI/窗口已接单，除非收到其真实accepted/started回执。

## 当前认领
- canonical claim：`gpt-xiaoyi-full-parallel-resume-20261226-1700z`
- owner：GPT（当前会话）
- scope：xiaoyi-astock Issue #74 与 ai-cloud-workstation Issues #155–#158 的当前主线对账、独立修复与并行协调。
- claim租期：2026-12-25T17:00:36Z 至 2026-12-25T21:00:36Z；租期后须重新检查/续领，不能沿用过期claim。
- 本次回读基线：main `a6ce189899a508691faf309bfcbce2e216a9f53b`。
- 已在Issue #74和ai-cloud-workstation任务台账登记；没有声称其他窗口或外部Agent心跳已确认。

## 当前并行线
| 线 | 当前范围 | 事实状态 | 依赖/下一步 |
|---|---|---|---|
| 时间/日历/周末采集 | PR #104 | 已合并；统一`core.clock.market_context()`，test闭市放行，unknown不全局拦截，U15周末global_collect，公告候选监测 | 首次自然schedule/公告监测回执仍待观察 |
| U27陈旧来源 | PR #105 | 已合并；fact_date→fact_ref.data_date→payload.data_date；已知旧日期优先stale | PR #67 worker仍未接统一通知窗口保护，保持default-off |
| U26案例去重 | PR #108 | 已合并；`done`与本轮`seen`分离，新增案例立即更新seen | 既有生产4条重复历史不回写；下一次normal U26运行观察新增是否停止 |
| Runner单元隔离 | PR #112 | 已合并；insufficient_data/构造异常/close异常/未注册单元均不阻断后续单元 | 只证明测试契约，不等于27个公开单元生产烟测 |
| 治理观测G1/G2 | PR #110（唯一候选） | PR #109与其代码/测试重复，#109已duplicate关闭；#110精确HEAD旧基线CI 214 tests成功 | #110需刷新到最新main；manifest观察step必须continue-on-error，不能成为门禁；G3 PR #79已合并 |
| Watchdog + live-market test | PR #89/#96 | 两者共享`ci/run_group.py`与test workflow，必须合成一个入口整合线；PR #111仅重复15:45 cron | #96 restore目标误写POOL而非POOL_TEST；#89/#111新增15:45生产cron未获用户明确批准，不合并/不启用 |
| Public pool + U23-U25 | PR #94→#95 | #95依赖#94；#94已有public_boxes helper和字段白名单，但真实`pool.publish()`未调用helper，净化尚未生效 | 必须接入canonical publish path并端到端回读latest/events；保留U05-U27非box公共摘要字段 |
| Notification worker | PR #67 | default-off；worker每5分钟触发但当前未检查`is_market_notification_window()` | 盘前/午休/盘后/非交易日/unknown均须静默，修复后仍不自动启用Secret |
| 旧分支收敛 | PR #90/#98/#99/#109 | 已分别由#105/#108/#112/#110替代并duplicate关闭 | 保留历史，不重复推进 |
| 文档/总规矩 | PR #100旧分支 | 旧base过时，当前规则移植到本分支 | 合并后关闭#100为duplicate |

## 精确验证回执
- PR #104 merge：`918bfff35f4e942ac54b4b72c2cd5100e1326909`；功能/测试HEAD `21916d0fae0d44d13ab72b3db58c7aff3223c96e`，Run `51817350812` / Job `160196035002`，188 tests / OK。
- PR #105 merge：`0faaca7319400d21ffa2e3a41d4fdad78d21396d`；HEAD `34f2a6531a233c729dba6a4ab16ebe46433b8963`，Run `51818493691` / Job `160199707120`，190 tests / OK。
- PR #108 merge：`3c5bcab681ed92ad4164d2e86a2c66d5ee2b689f`；HEAD `eb90fa32b2fa42f4576d85295a03544e7d5a7518`，Run `51819071530` / Job `160201518054`，191 tests / OK。
- PR #112 merge：`9f75404fd7400184a22222dd63ce7e0123ca9467`；HEAD `ae8e8abbcb1c82e98fefd5843a72fe5efbddb6db`，Run `51819382704` / Job `160202504350`，195 tests / OK。
- 以上CI均是各自精确候选HEAD的GitHub Actions测试回执；不等于生产自然调度或实时行情烟测。
- PR #110旧候选HEAD `3254fddbaba447257ba2487488357b46508bdc9e` Run `51819173332` / Job `160201831655`，214 tests / OK；manifest回读28 units、0 consistency errors、19 alias/compatibility warnings。因base旧且观察step可能阻断CI，不可直接合并。

## 并行冲突记录
- U27 #90/#105：同一fresh/stale/unknown范围；#105刷新后合并，#90关闭duplicate。
- U26 #98/#108：同一same-run case dedup；#108刷新后合并，#98关闭duplicate。
- Runner #99/#112：同一unit failure isolation regression；#112刷新后合并，#99关闭duplicate。
- Governance #109/#110：同一G1/G2 manifest/summary及测试；#110的workflow覆盖更完整，#109关闭duplicate。
- Watchdog #89与live test #96：共享run_group和test workflow；需单一整合分支。
- PR #89与#111：都包含15:45 afterhours watchdog cron候选；未获用户明确批准，不得合并。
- PR #94与#95：公共池schema与消费端有依赖，必须先修复真实publish净化再刷新消费端。
- PR #100：旧文档branch基线落后；只移植规则，不复制旧HEAD/PR状态。

## 禁止误判
- PR存在≠已合并；workflow active≠已自然运行；CI success≠生产验收。
- schedule配置存在≠自然schedule成功；公告watcher active≠已收到新公告。
- U15周末global_collect只实现海外指数快照，不代表完整全球新闻/产业链报告已完成。
- PR #96 live-market smoke要求真实market_all仅是独立烟测验收，不得成为普通闭市test/代码开发前置。
- U27 fresh/stale/unknown是展示分类，不是新的全局质量门禁。
- 公共池字段白名单helper未接入publish前，不得宣称共享池已完成净化。



## 2026-12-26 17:20Z之后的增量回读
- PR #114已合并：`1777fd78a565d1d2b9c95dfa98ebc8154b29cfef`；HEAD `ef3372f856fb7e7d563d046ea40f8dc835e2b517`，Run `51820808272` / Job `160207079493`，201 tests / OK。
- 公共池净化修复已从旧PR #94刷新为PR #116：真实`pool.publish()`调用safe_public_payload，端到端latest.json/events.jsonl回读测试；旧PR #94仍待替代版本合并后关闭。PR #116当前HEAD `736ecaa9d6ba8c038c1df255cdf4e541814f582b`，CI待回执。
- PR #115是刷新前的旧父线版本，待PR #116成功合并后duplicate关闭。
- U23-U25代码已合入，但真实normal输出、U14历史事实覆盖率、跨workflow持久化仍待运行证据。


## 2026-12-26 17:26Z之后的增量回读与独立审查

- PR #114已合并main：U23/U24/U25多阶段复盘与U19乱序修复；merge 1777fd78a565d1d2b9c95dfa98ebc8154b29cfef，精确HEAD ef3372f856fb7e7d563d046ea40f8dc835e2b517，Run 51820808272 / Job 160207079493，201 tests / OK。真实normal输出、U14历史覆盖率、跨workflow持久化仍待自然运行。
- PR #115为当前public-pool canonical write path唯一Open候选：pool.publish调用safe_public_payload，Run 51820843504 / Job 160207195440，199 tests / OK；PR #116已关闭未合并。独立Review发现3个阻塞：非box嵌套对象原样复制；未按unit_id明确排除U08；NaN/Infinity未过滤。已在PR #115留言，修复前不合并。PR #94 helper旧分支和PR #65旧父线不直接合并；本会话创建的临时分支gpt/public-pool-boxes-integration-mainline-20261226未开PR，发现PR #115/#116后停止继续写入。
- PR #95/#66 U23-U25部分已由PR #114合入，U13/U14/core/sources与当前main逐文件一致；PR #95/#66已duplicate关闭。PR #90/#88/#92及本轮临时PR #106/#107/#109已duplicate关闭。
- G1/G2唯一候选仍为PR #110。当前HEAD 75e99fb4b8896263fcf59ec8728648f4cb99cc77；先前功能HEAD 3254fddbaba447257ba2487488357b46508bdc9e Run 51819173332 / Job 160201831655 214 tests / OK，manifest artifact回读28 units、0 errors、19 warnings。新HEAD已把manifest audit改为continue-on-error、summary加缺文件保护、artifact上传设为always/ignore/continue-on-error；该新HEAD尚无CI回执，且base旧，合并前必须refresh+精确CI。
- PR #111仍是15:45 afterhours cron候选，最新HEAD d3872595540f75f71559bcb1a56b7c843a1e9b76；先前功能HEAD e105405864836e4fe6efab8149847ac53fed1e7c Run 51819325183 / Job 160202320831 193 tests / OK；同步PROGRESS/ERRORS/最新workflow后的HEAD尚无新CI。该cron需Owner单独批准，未获批准不合并/不启用；外部cron workflow_dispatch也未授权。
- #155–#158 Issues已追加进度/审查评论；ai-cloud-workstation governance/active-task-index.json已人工同步，commit 254caa8e9dcc4011b26859bd20a5d6af615ed48d，回读待复核。私有仓Actions runner/自动刷新仍未恢复，不把手动更新写成自动刷新。
- 权限边界：未合并PR #110/#111/#115；未配置外部cron/Secret/Runner权限/通知；未触碰U08私有数据、交易策略或阈值。


## 2026-12-26 17:40Z后续增量回读（纠正早期候选状态）
- PR #114 U23-U25复盘层已合并：`1777fd78a565d1d2b9c95dfa98ebc8154b29cfef`；201 tests / OK。
- PR #115共享池净化已合并：`cdb30804e736980d880ec0965a7b033d80d5a39b`；功能/测试HEAD `e38a19159d4138c65b90dd73078a412327963791`，Run `51822756648` / Job `160213292244`，208 tests / OK。已在canonical pool.publish递归净化、排除U08共享池写入、过滤NaN/Infinity，端到端回读latest/events。
- 旧PR #94 helper-only分支已关闭superseded；PR #116已关闭，不再推进；PR #95已关闭/由#114范围替代。
- PR #117是N3回执保留唯一候选，当前211 tests / OK；review指出cutoff需逐日使用calendar.status()应用临时override，并检测缺失年份/未解释的工作日，未知或不完整时fallback 30天，避免错误提前删除。该项等待修正/复核。
- PR #110 G1/G2候选已将manifest观察step改为continue-on-error，214 tests / OK；但仍基于旧main，且scheduled-run.yml新增只读生产观察step尚未获得单独确认，暂不合并。
- PR #89/#96仍共享run_group/test workflow；#96需修复restore_market_universe目标POOL_TEST；#89/#111 15:45生产cron未经用户明确批准不得合并/启用。
- PR #67通知worker仍缺`core.clock.is_market_notification_window()`发送时段保护；保持default-off，不启用Secret/通道。


## 2026-12-26 17:45Z｜N3 override-aware回执保留合入与回读

- PR #118已合入main：merge `9fe93d02fa8c2c34e2ad773f29f2f5aa7766befd`；功能/测试HEAD `e378aa0c1ad3d2030c4919a9ce6b5b3d82c16b0a`，Run `51823848233` / Job `160216779112` SUCCESS，217 tests / OK。
- runtime-data现在保留最近14个A股交易日及其间周末/节假日的normal-mode CI回执；逐日calendar.status()并尊重force_open/force_closed override；任一unknown、年度日历缺失或工作日闭市未由workday_closed/override解释时，保守回退30自然日。test/replay、symlink、越界路径和U08私有数据不进入runtime-data。
- watchdog现有分组窗口回归已合入：afterhours 15:10、周五weekly 15:40、每月1日monthly 15:50；已完成afterhours不重复补跑。此PR不增加生产cron。
- 失败复盘：Run `51823739873` / Job `160216436275`有8项错误，仍因`_stage()`内局部`from datetime import date`遮蔽模块级date；删除局部导入后217 tests通过。前一版PR #117用list_trading_days忽略override，已关闭superseded，不合并。
- **生产验收待办**：下一个自然runtime-data save/restore周期回读跨日ci_*.json，确认14交易日留存真实生效；CI成功不等于生产数据回读完成。
- PR #115 public pool递归净化已合并（208 tests / OK）；PR #114 U23-U25已合并（201 tests / OK）；PR #65/#94/#66/#95/#4旧父线/Draft按替代关系关闭。
- 权限边界不变：PR #111 15:45 cron未经Owner单独批准不得合并/启用；外部cron workflow_dispatch未授权；PR #67通知outbox default-off，未设置Secret/发送渠道；PR #110 G1/G2仍待刷新main和精确HEAD CI。


## 2026-12-26 17:45Z｜任务看板与索引回读

- ai-cloud-workstation `governance/active-task-index.json`人工同步commit `71d1710410c3e1c82604cd495536d534db320c09`，写后回读JSON成功，#155–#158均保留in_progress并更新PR/Run/Job/下一步边界。
- ai-cloud-workstation `TASK_SYSTEM_PROGRESS_BOARD.md`同步commit `02ce26070bbc55f1cf91d2f74a327a42e663d18a`，回读确认最新#155–#158状态、PR118合并、N3生产回读待办、15:45 cron审批边界。
- 自动active-task-index刷新仍依赖私有仓Actions runner；本次是人工同步，不宣称workflow自动刷新。


## 2026-12-26 17:47Z最终状态校正
- N3跨日CI回执保留已由PR #118合并main（merge `9fe93d02fa8c2c34e2ad773f29f2f5aa7766befd`）；override-aware功能/测试HEAD `e378aa0c1ad3d2030c4919a9ce6b5b3d82c16b0a` Run `51823848233` / Job `160216779112` SUCCESS，217 tests / OK。PR #117旧候选已关闭未合并，PR #118为实际合并PR；自然runtime-data save/restore回读仍待验证。
- PR #67通知worker仍关闭/未合并。main当前U27只生成简报、不主动外发；本轮quiet-window worker代码/测试仍是关闭分支候选，不进入main。永久规则已写入AGENTS/blueprint/self-learning：worker和每个provider sender复核统一市场通知窗口；窗口中途关闭退回queued；schedule/Secret/收件范围需Owner单独批准。
- PR #115公共池递归净化已合并，PR #114 U23-U25复盘层已合并；PR #94/#95/#116关闭superseded。
- PR #110仍需刷新main并确认scheduled-run.yml只读生产观察步骤是否获授权；PR #89/#96共享Runner链仍未整合；PR #111 15:45 cron未批准。


## PR #94/#95历史父子关系核对更正
- PR #95文件清单仅包含U23/U24/U25单元、专项测试、蓝图/进度和测试workflow；它曾合并到PR #94分支（merge `61e111741b9b7d7d213491264924245bf6372936`），但PR #94最终关闭未合并main。
- PR #114随后从旧PR #95选择性移植U23-U25到最新main并合并（201 tests / OK）。
- PR #94自身文件清单仅有`core/pool.py`、公共池测试、测试workflow和PROGRESS；它只加了helper，未接入canonical publish。该缺口现由PR #115递归净化合并解决（208 tests / OK）。
- 因此不应把PR #95描述成包含U13/U14/core/sources改动；这两条PR的实际文件范围如上，旧父线其他PR需单独审查。


## PR #96 live-market测试隔离复核（2026-12-26）
- 发现`run_all_market_live_test.py`原先把runtime-data的market_all事实恢复到production shared_pool；已在PR #96候选分支修正为默认/显式`POOL_TEST`。
- 测试回读test-pool文件并确认production shared_pool不创建/不修改；功能/测试HEAD `4b51059166373ddaf2275bddc7659c95722e7399` Run `51826372068` / Job `160224790716` SUCCESS，146 tests / OK；之后只有文档同步。
- PR #96当前HEAD因文档同步为`0e6d6b61bca4b4ce434fe90c222fef15d7f79df0`，仍基于旧main `4a7a1457`；需刷新最新main。
- 两个temporary-intraday workflows包含生产schedule/permissions，未经Owner单独批准不得合并/启用；live acceptance脚本不得成为普通mode=test、闭市测试、修复或独立单元运行前置。


## 2026-12-26 18:07Z｜PR #120 G1/G2只读观测合入与公开回执净化

- PR #120已合入main：merge `14e2a9e3857bafe05b1dcbced018058e3ee70edf`。功能/测试HEAD `eba10d975498c54f98a4a8c686f904005e0db26e`；Run `51826455677` / Job `160225050842`与Run `51826484457` / Job `160225142573`均SUCCESS，243 tests / OK。manifest audit：28 units、0 errors、19 warnings（兼容/别名观察，不是门禁）。
- G1：从registry/GROUPS/SCHEDULE_MAP/workflow/snapshot allowlist/docs派生只读manifest；测试和生产观察均continue-on-error，不阻断单元。
- G2：治理摘要消费PR #118保留的滚动14交易日回执，输出window_start/end、daily/group/unit status counts、recurrence_counts；历史run_id缺失写UNKNOWN，不冒用当前workflow ID。
- E-123公开持久化安全：runtime-data快照只保存字段白名单净化后的CI回执，移除raw error/cleanup_error、URL query/token、绝对路径、任意嵌套payload和U08 receipt；scheduled-run artifact仅上传governance-observation.json，不上传raw ci_*.json。现有runtime-data历史未手动重写，等待下一个自然save覆盖。
- G4只观察U26案例成熟度计数和U27 outbox状态；outbox保持default-off，无Secret/渠道/通知外发。G3代码PR #79已合并，生产consumed_fact_ids回执仍待回读。
- 旧候选PR #110（旧G1/G2）、PR #119（过时refresh分支）均已关闭superseded；PR #120是实际合并PR。PR #117 list_trading_days旧实现也已关闭，因未尊重calendar override。
- ai-cloud-workstation `governance/active-task-index.json`人工同步commit `471ccfb825688b812e65718133fba8c586235f66`；`TASK_SYSTEM_PROGRESS_BOARD.md`同步commit `54ab3a73fed0b2c52eae5512ddb5028d0b274887`。写后已回读索引JSON和看板尾部；自动刷新仍受私有仓Actions runner状态限制，本次为人工同步。
- #155仍待自然afterhours receipt/fresh output验证；PR #111 15:45 cron及外部workflow_dispatch未获Owner授权。#156待自然runtime-data save/restore回读。#157待G3生产事实血缘回读。#158剩PR #67通知外发仍default-off且需Owner授权。


## G1/G2观察工具最新主线状态（2026-12-26）
- PR #110旧候选已关闭未合并；只读manifest/summary与跨14交易日账本由main commit `14e2a9e3857bafe05b1dcbced018058e3ee70edf`纳入。
- 功能/测试HEAD `eba10d975498c54f98a4a8c686f904005e0db26e` Run `51826455677` / Job `160225050842` SUCCESS，243 tests / OK；另一次Run `51826484457`亦SUCCESS。
- manifest audit和scheduled-run summary步骤均continue-on-error；不改变现有cron、不增加Runner权限、不阻断业务；只上传净化后的governance-observation artifact。


## 2026-12-26 22:30Z｜Watchdog/live smoke合并整合候选
- 新整合分支 `gpt/watchdog-live-smoke-refresh-20261226` 基于当前main `60fad9ab91aa405b1891e1dc9e2535cefdc8caed`，将PR #89的分组回执完整性/U14优先顺序与PR #96的可选live smoke/POOL_TEST隔离合并为单一工作流。
- 明确剔除PR #89/#111的15:45生产cron；不改scheduled-run.yml cron，不更改Secret/Runner权限/策略参数。
- PR #96的`--group all` normal拒绝保护已加入；临时live-observation workflow checkout改为`github.ref_name`，使用workflow自身代码；live smoke只运行test模式、POOL_TEST、排除U08，普通闭市测试不依赖它。
- PR #89/#96仍保持原Open，待PR #122 CI成功并审查后再关闭为superseded；PR #111保留为未批准cron候选，不合并。
- PR #121修复calendar watcher import路径：244 tests CI成功，PR仍Open；代码/测试回执与后续文档同步分开记录。


## 2026-12-26｜全小艺模式断点续接增量（当前会话）

### 重新确认的任务认领
- 跨仓canonical claim：`gpt-xiaoyi-full-parallel-resume-20261226-2213z`；owner/executor=GPT；ai-cloud-workstation `governance/active-task-index.json`在22:26Z快照中记录该claim有效至00:13Z。后续继续操作前仍需重新核对租期和写入scope。
- 当前唯一小艺业务源码主仓：`liyinghui0002/xiaoyi-astock`；本轮main基线：`60fad9ab91aa405b1891e1dc9e2535cefdc8caed`。控制仓、实际Runner和runtime-data位置继续按`docs/cross-repository-architecture.md`逐项识别，不凭仓库名推断。

### 并行线更新
| 线 | 最新证据 | 当前状态/下一步 |
|---|---|---|
| Calendar watcher入口 | PR #121 HEAD `cc6b877a8c52e36e863a47bbe6a1df835609d588`；Run `51856734799` / Job `160322035822`；244/244 SUCCESS，直接脚本入口测试通过 | PR Open未合并；合并后等待自然schedule验证真实交易所站点访问 |
| Watchdog + optional live smoke | PR #122基于main `60fad9ab91aa405b1891e1dc9e2535cefdc8caed`；分组回执完整性、U14 best-effort顺序、`--group all` test-only、POOL_TEST隔离；明确不含15:45 cron | PR唯一整合分支；旧#89/#96不再单独扩展，待#122审查/合并后再关闭superseded |
| Live-smoke restore callee隔离 | 代码/测试HEAD `fdbad355c835b75752233323fd07ba96b172f3a7`；Run `51857464180` / Job `160324404304`；261/261 SUCCESS，显式生产路径与POOL_TEST/POOL别名两项负例通过 | 其后新增CLI显式生产路径拒绝测试，代码/测试HEAD `6bc404c0d68949c23de6185ab731d17e2d2ffcae`；最新HEAD CI待回执，不继承旧261/261 |
| G1/G2治理观测 | PR #120已合入；manifest 28 units、0 errors、19 warnings；观察步骤continue-on-error | 不重复推进旧PR #110；G3生产消费事实回执仍待独立审计 |
| U27通知 | PR #67保留default-off；尚缺统一通知窗口保护的已验收实现 | 仅可继续做不启用外发的代码/测试；不设置Secret、不启用worker/provider、不改收件范围，生产发送需Owner单独批准 |
| 15:45 afterhours cron | PR #111候选 | 未获Owner单独批准，不合并、不启用、不以外部workflow_dispatch替代 |

### 本轮新发现与修复
- E-125：watchdog组级done不等于组内每个预期单元都有有效终态回执；PR #122按单元回执核验，partial作为质量警告终态，缺失/failed重试。
- E-126：calendar watcher直接执行脚本时`sys.path[0]`指向`ci/`，导致找不到`core`；PR #121在脚本入口加入仓库根目录，244 tests验证。
- E-127：`restore_market_universe(target_pool)`原先只靠默认`POOL_TEST`和调用方传参，没有在callee强制隔离；现在强制`POOL_TEST != POOL`且目标路径必须解析后严格等于`POOL_TEST`。发现的是接口可被误用的风险，没有证据表明生产池曾被该函数写入。
- E-127测试扩展：显式传入生产池拒绝、POOL_TEST误配置为生产POOL拒绝、CLI传入生产路径时在git fetch前拒绝；最新CLI负例已写入候选，等待最新HEAD CI。

### 同步与验收边界
- 已同步PR #122分支的`AGENTS.md`、`ERRORS.md`、`PROGRESS.md`、`README.md`、`docs/blueprint.md`及本台账；错误档案新编号E-125/E-126/E-127。
- 当前PR #122最新分支HEAD以GitHub回读为准；截至本条写入前，PR基于main 38 ahead / 0 behind，尚未合并。
- 不改生产cron、Secret、Runner权限、通知配置、策略参数、交易决策或U08私有数据；未执行真实行情烟测；PR #121/#122均未合并。
- 沙箱/单元测试通过只证明精确候选HEAD；calendar watcher真实自然schedule、live smoke真实市场源质量、生产runtime-data自然回读仍分别独立验收。


## 2026-12-26｜Watchdog反向时序与重复回执二次审查

- 对PR #122的候选`catchup_plan()`做反向时序审查后，发现初版仍存在false-green：较早complete后若较晚attempt失败，`ran`只保留较早成功；此外重复unit_id会被dict comprehension后值覆盖。
- 已在唯一整合分支修正：按每个group最新attempt记录complete/failed；最新失败/不完整覆盖旧成功，后续最新成功可解除；重复unit_id直接判不完整。
- 新增测试：`test_latest_incomplete_attempt_supersedes_earlier_complete_group`、`test_duplicate_unit_receipts_cannot_hide_a_failed_receipt`。
- 最新watchdog代码/测试HEAD `7408ad3d10faaa9e874f2068323dad87011eea64`，精确HEAD CI待回执。之前259/259、261/261分别属于旧HEAD，不能继承。
- 这次是对既有候选的二次修复，不另开分支/PR；AGENTS、ERRORS、PROGRESS、README、蓝图均已同步最新尝试语义。生产cron/Secret/权限/策略/U08均未改。


## 2026-12-26｜PR #121/#122最终精确HEAD回执同步

- PR #121 calendar watcher：代码/测试HEAD `cc6b877a8c52e36e863a47bbe6a1df835609d588`；Run `51856085673`/Job `160319943720`与Run `51856734799`/Job `160322035822`均SUCCESS，244/244；直接脚本入口测试通过。PR仍Open、未合并。
- PR #122 watchdog/live smoke：最终代码/测试HEAD `7408ad3d10faaa9e874f2068323dad87011eea64`；Run `51857819979`/Job `160325533344`SUCCESS，264/264；latest-attempt supersession、duplicate receipt rejection、CLI restore target rejection、POOL_TEST alias rejection均通过；manifest 28 units、0 errors、19 warnings。
- PR最新HEAD以实时PR元数据及跨仓任务索引为准；已测试代码/测试HEAD之后仅同步6个文档文件，compare确认无代码/测试/workflow变更。PR base仍是main `60fad9ab91aa405b1891e1dc9e2535cefdc8caed`，PR Open未合并。
- #89/#96继续作为被#122整合的旧共享文件候选，不再各自改写；待#122审查/合并后按替代关系关闭。#111 15:45 cron未经Owner单独批准不得合并/启用；#67通知外发仍default-off且本轮未配置Secret/渠道。
- 自然schedule/真实市场/生产回执仍独立待验：PR #121合并后需自然schedule验证公告源；PR #122 live smoke尚未执行；runtime-data自然跨日save/restore回读仍待下一自然周期。


## 2026-12-26｜通知时间接口是否被利用的主线核查

- 回读main `core.clock.is_market_notification_window()`确认查询函数存在；回读main `units/u27_display.py`确认U27只生成简报、不主动外发；`ci/process_notifications.py`、通知worker和对应workflow在main均不存在；PR #67为closed/unmerged。
- 结论不是“通知接口已经接通”，而是`NOT_CONNECTED_BY_DESIGN`：目前没有生产sender调用方，所以helper无生产调用点符合当前“不主动外发”的主线边界。
- 旧PR #67候选worker未调用该helper，曾被指出会绕过盘前/午休/盘后/日历unknown静默规则；不恢复、不启用、不配置Secret。
- 未来获Owner批准建立sender时，必须在每次provider调用前调用统一时间口；窗口关闭或unknown时保留queued、不写失败attempt、不切fallback。
- 交叉核验的其他实际调用链：`UnitBase.run()`→`pool.publish()`→`safe_public_payload()`；`scheduled-run.yml`→`ci/snapshot.py restore/save`与`ci/governance_summary.py`。这些接口已有实际调用路径，不重复建设。
- 本项已同步AGENTS、ERRORS E-128、PROGRESS、README、蓝图和本台账；没有新增通知sender或真实外发动作。


## 2026-12-26｜PR #124 U15 offhours终态与回放时间边界

- PR #124在U15第二轮审查中发现E-129：历史周末offhours_context已成功读取，但当日指数/RSS为空时旧has_data忽略历史上下文并返回insufficient_data，导致watchdog可能重复补跑。
- 已在PR #124唯一分支修复：offhours_context计入has_data；仅有历史上下文时返回partial终态。测试 `test_saved_offhours_context_counts_as_data_when_current_sources_are_empty` 通过。
- 回放边界核查：`sources.global_news → core.httputil.fetch → active ReplayContext.fetch_text`，历史模式不走live网络；fixture缺失或source_available_at/collected_at晚于as_of会拒绝。新增 `test_replay_blocks_live_rss_and_future_source_fixtures` 通过。
- 精确代码/测试HEAD `239afed82022b992fec38dac93c15c8d0c169c86`；Run `51859209068` / Job `160329983681` SUCCESS，252/252；manifest 28 units、0 errors、19 warnings。后续只追加PR内学习文档，代码/测试SHA不变。
- PR #124仍Open未合并；真实RSS自然global_collect回执待下一自然周期。PR #124与PR #122共享 `.github/workflows/test-pre-layout.yml`，合并前需按顺序refresh/rebase保留双方触发分支和paths；不得在未刷新时覆盖对方工作。

## 2026-12-26 续作｜PR #122执行上下文风险拆分
- 复核PR #122发现：两个已有schedule的temporary-intraday-live-observation workflow从固定隔离分支改为GitHub workflow ref，会使schedule事件从main checkout并执行main代码；这属于执行上下文变化，不是纯测试修复。
- 未获Owner授权不应合并该变化。已建立PR #125安全替代，排除这两个workflow文件；保留watchdog最新attempt、duplicate receipt拒绝、POOL_TEST callee强制隔离与回归。
- PR #125 HEAD 9f1bafa93555e7c7b26a1bb33395fa2ec8c7f943，Run 51861125693 / Job 160336132012 SUCCESS，264/264；manifest 28/0/19。PR #122关闭superseded；PR #125仍待独立Review。
- 该发现已写入E-130、AGENTS、PROGRESS、README、蓝图与部署说明；live smoke不作为普通CI/修复前置。

## 2026-12-26｜#158旧父线/Draft替代关系核验
- #62由#77/#85替代并合入；#63由#78替代并合入；#65由#77/#115替代并合入；#66由#114替代并合入；#67关闭未合并、通知default-off；#69/#70由#79/#120替代并合入；#71由#77替代并合入；#73由#76替代并合入；#80的unsupported mode guard已在当前main实现（旧#87/#93候选关闭）；#82由#77/#85替代并合入。
- #64/#81原#89旧候选已关闭；其watchdog最新attempt/组回执/POOL_TEST callee隔离现由PR #125承接，264/264通过但尚未合并main。旧PR关闭不等于功能已合入，#125仍需独立Review与合并后生产回读。
- #122因定时workflow checkout ref风险关闭superseded；PR #125为安全代码候选。#111 15:45 cron仍需Owner批准。


## E-143｜PR分支与workflow push allowlist必须一致
- PR #125真实head为gpt/watchdog-live-smoke-code-only-refresh-20261226，但test-pre-layout.yml仍列旧分支gpt/watchdog-live-smoke-refresh-20261226；pull_request CI可运行，push事件过滤器却不会命中。
- 已修正push.branches并新增测试锁定真实分支名、排除旧名称。以后刷新/改名分支后同时检查workflow push filter，不以PR触发成功推断push入口正确。


## E-144｜U14回执复用必须解析完整时间且拒绝未来时间
- 发现watchdog仅用source_timestamp前10字符与today比较；损坏字符串或同日未来时间可能抑制U14刷新。
- 已改为完整ISO解析；供应商无偏移的完整本地市场时间按Asia/Shanghai解释，有偏移则转换；要求日期为today且不晚于当前时间。新增合法本地时间/损坏格式/同日未来时间测试。

- 首轮E-143 CI失败原因是新增测试使用未定义ROOT变量；已改用Path(__file__).resolve().parents[1]定位仓库根目录。记录为测试夹具错误，最终HEAD需重新验证。

## 2026-12-26｜Issue #141全框架排查后的当前整合检查点（本节优先于旧状态描述）

- 本次复核基准：main `60fad9ab91aa405b1891e1dc9e2535cefdc8caed`；Issue #141；runtime-data基准 `4cd9959`（该runtime-data SHA来自Issue #141报告，本次未重新读取runtime-data分支）。
- 已重新回顾 `AGENTS.md`、`docs/blueprint.md`、`ERRORS.md`、`docs/cross-repository-architecture.md`、`docs/deployment.md`、本并行台账和Issue #141。业务主干保持：单元独立、失败隔离、共享池只读消费、U08私有隔离、只提示不下单；G1-G4只读观测，不做中央否决/统一评分/自动改策略。
- 当前关键PR状态（本次GitHub元数据回读；均未合并）：#121 HEAD `cc6b877a8c52e36e863a47bbe6a1df835609d588`；#123 `d3d36621df2dd67f6270981da15f6464d290ec00`；#125 `74832ff9a43b824354de6e7f0867f6456ec9ef3c`；#128 `e14fc65801978b442c6c03e671993ade6e46d147`；#130 `197c27731386a1586d14e1fd81daa2379db39c5f`；#137 `b35e592c875ff56a9388cd9289083d537afd8904`；#139 `757d9d65915dabce74f7d8e858c1cdf405af4032`；#140 `f625f3306275772e4f1b50140bc804eee502224e`。#140以#137分支为base；其余上述PR当前base为main。
- 独立审查动作：已对#121当前HEAD提交GPT代码审查COMMENT，未发现该小范围补丁阻断问题；仍需自然schedule验收。对#125提交GPT审查COMMENT，并在`ci/restore_market_universe.py`第116行指出路径逃逸风险：未校验的事实`data_date`直接拼接目标目录，绝对路径/../可能逃逸POOL_TEST。修复要求：严格验证规范YYYY-MM-DD、对resolved destination做POOL_TEST边界断言，并补路径穿越/非法日期负例。#125未获合并或生产验收。
- 依赖关系继续锁定：#128先于#130（共享`units/u13_fund_flow.py`）；#125先于#139（共享`ci/run_group.py`）；#139先于#123（G3/G4消费新增写入血缘字段）；#137先于#140（stacked PR）。#121可独立推进。共享文件不并行写入，不以旧HEAD CI替代最新HEAD CI。
- 状态口径：历史评论中记录的CI通过只适用于所列精确HEAD；不等于main已合并、自然schedule成功或真实市场生产验收。U24/U25/U28的pending/insufficient/warming仍是保护性状态，不误记为失败。
- 本轮未改生产代码、未合并PR、未触发Actions/生产运行、未修改cron/Secret/Runner权限/策略参数/通知，未访问U08私有数据。新的路径逃逸审查项先留在PR审查记录，修复回读后再决定是否登记E编号。

## 2026-12-26｜PR #125 POOL_TEST路径逃逸缺口修复（候选分支回执）

- 独立审查发现runtime-data事实中的`data_date`未校验即用于目标路径拼接，可能通过绝对路径或`../`逃逸POOL_TEST。
- PR #125候选分支已修复：日期必须是规范有效YYYY-MM-DD；写入前及建目录后均解析最终destination并验证位于resolved POOL_TEST根目录内；symlink逃逸拒绝。
- 新增回归覆盖绝对路径、`../../../`、非法日期和POOL_TEST内部symlink指向外部目录；断言测试池外与生产池不被写入。
- 最终候选HEAD `eb6d68bd2726b00ad4703119cead32eab36164f7`；PR Run `51912261426` / Job `160500036528` SUCCESS，270 tests / OK；push Run `51912256089`亦SUCCESS。
- **状态分层**：候选分支沙箱CI通过；PR仍Open、未合并；生产/真实行情未验证。该修复不改变生产cron、权限、Secret、策略、通知或U08边界。待PR合并进入main后，再将该工程缺陷按规则登记E编号并做自然环境回读。
