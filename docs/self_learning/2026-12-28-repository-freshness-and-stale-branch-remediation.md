> HISTORICAL_ONLY：本文件记录截至2026-12-27T23:24:54Z的主线复盘快照（source_main_sha=0112aff185f58aff392a154d53f2d3d348922210）。PR #234随后已合并为main 52ae5d00c6a8e6cfe5bd1a633954330ee98dc716；本文历史回执不可替代当前PROGRESS与GitHub实时状态。

# REPOSITORY_FRESHNESS_AND_STALE_BASE_001｜主干新鲜度与陈旧分支防复发

日期：2026-12-28
状态：PR #214、#217、#220、#221、#223、#224、#228、#231、#232、#233均已合并；主线新鲜度库存/小时兜底、跨仓workflow_call、事件base SHA竞态修复和通知/错误档案回执已部署。公共仓跨仓调用已实测成功；中央私仓Runner仍PRE_RUNNER失败、根因UNKNOWN。中央PR #185任务索引实时刷新已合并并经公共Runner exact-ref测试通过；历史Gmail→PushPlus邮件触发→微信路线已用户设备实收确认；U27生产worker仍default-off。

## 最新状态回执（as_of 2026-12-27T22:48:29Z）

- 当前main：`9ad73afef4bf9ee7986c77a8283b34188ada2205`。PR #220单元数量动态同步、PR #221主线新鲜度库存/小时兜底、PR #224跨仓workflow_call、PR #223错误档案/指纹/状态同步、PR #228 U29豆神教育摘帽后风险复发研究均已合入。
- PR #228精确HEAD `40de2049c401826a19e52dc6e2c64c372ef5372e`：619 tests / OK、preflight14/14文件和49/49标记、manifest29/0/1、freshness0 behind；合并后main数据集8家公司/19事件，仍`research_only_not_pit_complete`，未知PIT时间不补造。
- 公共跨仓烟测PR #91 Run `52182803200` / Job `161364005771` SUCCESS；调用小艺公开仓Reusable Workflow的7个步骤全部执行，PR事件freshness status=pass。该诊断PR已关闭未合并。
- 中央私仓PR #181已合入，但其PR事件和main push调用在Runner步骤前失败（steps空、日志BlobNotFound）；同轮node-tests/active-task-index也无steps/log archive。公共调用成功说明通用Reusable Workflow跨仓机制可用，中央私仓执行环境/额度/仓库策略仍UNKNOWN；不能仅凭现象断言额度耗尽，未改权限或账单设置。
- main push库存Run `52183545132` / Job `161366404535` SUCCESS，运行时检查25个开放PR、25个陈旧；随后旧PR #213/#222已被#228替代并关闭，分支未删除。PR #227当前旧HEAD落后5，PR #226旧文档候选落后18，均不得沿用旧CI。
- 每小时UTC第17分钟schedule已进入main，但首个自然schedule tick尚未取得Run回执；PR/main push事件成功不能替代schedule自然触发证明。
- 本次GitHub Contents API隔离分支写入和Blob回读已验证；这只证明文件Contents API写入，不证明仓库About/Description元数据可写。About仍27，metadata写动作当前未提供。

## 最新状态回执（as_of 2026-12-27T22:58:59Z）

- 当前main：`75074e62b3e78451544595e0ec05c8abed4a1e5e`。PR #220单元数量动态同步、PR #221主线新鲜度库存/小时兜底、PR #224跨仓workflow_call、PR #223错误档案/指纹/状态同步、PR #228 U29研究增量、PR #231事件base SHA竞态修复均已合入。
- PR #231精确HEAD `7df530d532b1f353ede93b302cd983e6a4d97008`：freshness Run `52184156039` / Job `161368383225` SUCCESS；全量测试Run `52184156066` / Job `161368383175` 621 tests / OK、manifest29/0/1。现在当前远端refs/ancestry是pass/fail权威，webhook中的历史base SHA只作诊断。
- PR #228精确HEAD `40de2049c401826a19e52dc6e2c64c372ef5372e`：619 tests / OK、preflight14/14文件和49/49标记、manifest29/0/1、freshness0 behind；合并后main数据集8家公司/19事件，仍`research_only_not_pit_complete`，未知PIT时间不补造。
- PR #223合并为`4e3641b4825796761e6513c4052878a7e1d4f1f8`；PR #224合并为`62b09296b9c37686d314006228c6b121d5d8842a`；PR #221合并为`cb918610578b0cf909b4a228990d8b40b10983f0`；PR #220合并为`01c1a4b5a30bd4f4664efe060075f2f46ee90d1d`。
- 主线push库存Run `52184718610` / Job `161370231589` SUCCESS，检查24个开放PR、24个陈旧；只读报告，不自动rebase/merge/push/删除分支。
- 公共跨仓烟测PR #91 Run `52182803200` / Job `161364005771` SUCCESS；调用小艺公开仓Reusable Workflow的7个步骤全部执行，PR事件freshness status=pass。诊断PR已关闭未合并。
- 中央私仓PR #181已合入；PR事件与main push的Reusable Workflow、governance-ledger、active-task-index jobs均PRE_RUNNER失败（steps空、日志BlobNotFound）。PR #183将runner image改为ubuntu-24.04后仍失败并关闭未合并。中央私仓Actions分配/执行可用性或仓库/账户策略根因仍UNKNOWN；不把现象直接归因额度，不改权限/账单。
- PR #227 exact-checker-pinning仍Open，HEAD `5ba09bbd6dd05c8fc92c93334bd1b2bde0010d19`相对当前main 5 ahead / 3 behind，须基于最新main重验。旧PR #229文档候选落后1、旧PR #226落后19；两者独有文档已移植至新文档候选分支`docs/current-main-and-contents-write-receipts-20261228-r3`，待PR/CI回执。
- U27真实通知：Gmail于`2026-12-27T20:50:50Z`发送单条邮件至既有PushPlus邮件触发目标，用户于北京时间`2026-12-28 04:50:55`确认微信设备实收。这验证Gmail→PushPlus邮件触发→微信路线，不验证U27 worker或直接PushPlus API。U27 worker仍default-off，QQ SMTP→PushPlus API→WeChat Official为fallback非广播，双重opt-in和市场通知窗口才外发；未读取Secret、未改变量/收件人/生产开关、未重复发送。
- 定时边界：`pr-branch-freshness.yml`每小时UTC第17分钟schedule已合入；截至北京时间07:00，首个自然schedule tick尚未出现。ChatGPT Automations当前3/3活动任务槽（U15/U13/U26原预约保留），没有创建新的每日任务，也未找到已启用的08:00每日A股报告automation。GitHub `scheduled-run.yml`工作日08:40、周末08:00；08:40不在U27通知窗口，09:20集合竞价任务才可能触发通知。
- GitHub Contents API隔离分支写入/更新/Blob回读已验证；这只证明Contents API文件写入，不证明About/Description元数据可写。仓库About仍27。
## 最新状态回执（as_of 2026-12-27T23:20:15Z）

- 当前main：`b9acf2e0a81e4bff500f0f90ae56dc6bcc1d640d`。PR #232合并为当前主线；候选HEAD `a8c126937d5c9d6d832d77f7bbcb84e13725adbf`，621 tests / OK、manifest29/0/1、fingerprint map54/54/72、freshness0 behind，merge-ref tree与候选HEAD tree完全相同。
- PR #231 E-161事件base SHA竞态修复已在main `75074e...`；当前远端refs/ancestry是pass/fail权威，webhook历史base SHA只作诊断字段。
- PR #227 exact-checker-pinning当前HEAD `8af05390c452fd69a9a9b757be68ae3a6034e14c`、base `4e3641b...`，相对main `b9acf2e...`为6 ahead / 12 behind。历史上相对main `75074e...`时6 ahead / 0 behind，freshness Run `52185156280` / Job `161371634267` SUCCESS，621 tests Run `52185156359` / Job `161371634329` OK；PR #232合并后旧绿灯已过期，须刷新重验。未替其rebase或关闭。
- 旧PR #229/#226均已关闭未合并、分支保留；PR #232保留了两者有价值的Contents API/客户端通道文档。PR #229的Freshness代码/测试与main相同，旧PROGRESS/指纹快照不再作为实时依据。
- 主线push库存Run `52186344550` / Job `161375473764` SUCCESS，检查24个开放PR、24个陈旧；随后#229/#226关闭，当前开放PR清单22项，关闭后尚无新库存Run。
- 公共跨仓烟测PR #91 Run `52182803200` / Job `161364005771` SUCCESS；调用小艺公开仓Reusable Workflow的7个步骤全部执行，PR事件freshness status=pass。
- 中央私仓PR #181已合入；PR事件与main push的Reusable Workflow、governance-ledger、active-task-index jobs仍PRE_RUNNER失败（steps空、日志BlobNotFound）。PR #183改runner image为ubuntu-24.04后仍失败并关闭未合并；根因仍UNKNOWN，未改权限/账单。
- 中央PR #185任务索引修复已合并为`7b46d9664ee93fe9b5f2b44a95183ce6aebee7bd`。三仓实时GitHub API inventory：21 open / 6 closed / 27 issue records / 277 PRs excluded；五个缺失Issue #163/#164/#165/#166/#180新增为parked，30卡/6 active/20 parked/4 terminal，cap15未超。SHA-256 inventory hash已写入；inventory_complete=false保留，因为Cloud Vault D1、CloudOps host-local queue等外部源未观察。
- PR #185公共Runner exact-ref Run `52186232207` / Job `161375103086` SUCCESS：检出精确中央私仓分支，node syntax checks通过，governance tests123/123，Cloud Vault Worker/bootstrap tests95/95。中央私仓Actions仍PRE_RUNNER失败，不能将其说成测试成功。
- 中央PR #184仍Open，head `2a148dc6f84002a63b96a20315a3bf86aa207734`、base `6df661f...`，相对当前main9 ahead/6 behind；它持有`TASK_SYSTEM_PROGRESS_BOARD.md`。已评论提醒刷新；未并发修改共享板。任务索引auto summary block待PR184解决后同步。
- `pr-branch-freshness.yml` workflow状态active，main上的cron为每小时UTC第17分钟；截至北京时间07:20:15，首个自然schedule run仍未出现（workflow_dispatch/PR/push事件已跑过）。根因UNKNOWN；下一自然tick预计UTC 00:17（北京时间08:17），继续观察，不把push事件当schedule证明。
- 中央`task-index-refresh.yml` workflow状态active，cron每15分钟；当前尚无schedule event回执，PR/main触发的私仓Actions仍PRE_RUNNER失败。PR #185是一次手工实时API reconciliation，不等于自动刷新恢复。
- U27真实通知：Gmail于`2026-12-27T20:50:50Z`发送单条邮件至既有PushPlus邮件触发目标，用户于北京时间`2026-12-28 04:50:55`确认微信设备实收。这验证Gmail→PushPlus邮件触发→微信路线，不验证U27 worker或直接PushPlus API。U27 worker仍default-off，QQ SMTP→PushPlus API→WeChat Official为fallback非广播，双重opt-in和市场通知窗口才外发；未读取Secret、未改变量/收件人/生产开关、未重复发送。
- ChatGPT Automations当前3/3活动任务槽（U15/U13/U26原预约保留），没有创建新的每日任务，也未找到已启用的08:00每日A股报告automation。GitHub `scheduled-run.yml`工作日08:40、周末08:00；08:40不在U27通知窗口，09:20集合竞价任务才可能触发通知。
- GitHub Contents API隔离分支写入/更新/Blob回读已验证；这只证明文件Contents API写入，不证明仓库About/Description元数据可写。仓库About仍27。
## 最新状态回执（as_of 2026-12-27T23:24:54Z）

- 当前main：`0112aff185f58aff392a154d53f2d3d348922210`。PR #232和PR #233均已合并。PR #233精确HEAD `635b509584529df089da43e3bd1b3f58a4eb8e92`：621 tests/OK、manifest29/0/1、fingerprint map54/54/72、freshness0/0/reasons=[]，merge-ref tree完全一致。
- machine-readable fingerprint map现已通过PR #234候选将`source_ref`指向`refs/heads/main`，`source_head_sha=0112aff...`，`errors_blob_sha=ee6a63...`与当前main `ERRORS.md` Blob一致；待PR234验收。
- PR #227当前HEAD `8af05390c452fd69a9a9b757be68ae3a6034e14c`、base `4e3641b...`，相对main `0112aff...`仍6 ahead / 12 behind。历史上相对main `75074e...`时6 ahead / 0 behind，freshness Run `52185156280`和621 tests Run `52185156359`均通过；PR232/233合入后旧绿灯已过期，须刷新重验。未替其rebase/关闭。
- PR #229/#226均已关闭未合并、分支保留；PR #232已保留其有价值的Contents API/客户端通道经验。
- 中央PR #185任务索引已合并为`7b46d9664ee93fe9b5f2b44a95183ce6aebee7bd`；三仓21 open/6 closed/27 issues/277 PR excluded，新增5个parked卡，30卡/6 active/20 parked/4 terminal。公共Runner exact-ref Run `52186232207` / Job `161375103086` SUCCESS，governance123/123、Cloud Vault95/95。
- 中央PR #184仍Open，head `2a148dc6f84002a63b96a20315a3bf86aa207734`、base `6df661f...`，相对main9 ahead/6 behind；它持有`TASK_SYSTEM_PROGRESS_BOARD.md`，已提醒刷新，未并发修改。
- `pr-branch-freshness.yml` workflow active，cron每小时UTC第17分钟；截至北京时间07:24:54仍未见自然schedule run，根因UNKNOWN，下一tick UTC00:17（北京时间08:17）。push/PR事件不是schedule证明。
- 中央`task-index-refresh.yml` workflow active，cron每15分钟，但尚无schedule event回执；中央私仓PR/main触发仍PRE_RUNNER失败。PR #185是手工实时API reconciliation，不等于自动刷新恢复。
- U27 Gmail→PushPlus邮件触发→微信真实设备实收已确认（北京时间04:50:55）；U27 worker仍default-off，不重复测试/不擅自打开生产通知。
- ChatGPT Automations仍3/3活动任务槽，未找到已启用的08:00每日A股报告automation；GitHub About仍显示27。
历史起点基线`789eb36c76825ef16285969f04f6bb41a33e6122`仅用于解释最初根因，不是当前main；任何后续行动必须重新读取实时main和PR。
## 复发问题与根因

历史流程已有 `RUN_PR_EVIDENCE_RECONCILIATION_001`，要求PR相对本轮main比较ahead/behind；但小艺启动preflight只检查本地文档标记，明确不联网、不检查远端PR/分支。PR workflow也没有对所有PR执行轻量分支新鲜度检查。于是“规则已写”被误当成“每次实际执行”，旧分支和旧base SHA仍可能被当作当前状态。

2026-12-28实查证据（main HEAD `789eb36c76825ef16285969f04f6bb41a33e6122`）：
- 旧U26蓝图分支 `gpt/company-multiunit-blueprint-20261223`：87 ahead / 843 behind，diverged。
- U26子分支 `gpt/u26-ai-unit-comparison-20261223`：123 ahead / 843 behind，diverged；其目标父分支也是陈旧的。
- U26共享采集分支 `gpt/multi-ai-shared-ingestion-20261223`：115 ahead / 843 behind，diverged。
- U14 Baostock探测分支：17 ahead / 90 behind。
- U14 Qlib探测分支：9 ahead / 90 behind。
- Watchdog旧分支：9 ahead / 322 behind。
- PR #211：6 ahead / 11 behind，diverged；不能把它的旧base/CI作为当前主干状态。
- PR #213：6 ahead / 0 behind，当前新鲜；说明必须按实际父分支和祖先关系判断，不能一律重建/废弃。

## 纠正后的工作机制

1. 每轮行动先读取当前main HEAD；所有分支、PR、文档快照和CI回执都绑定 `repo/ref/SHA/as_of`。
2. 每个PR必须实时比较目标base和head；不仅检查PR head是否落后于其目标base，还要检查stacked PR的目标base是否已包含当前main。
3. 新增轻量GitHub Actions检查：对每个PR fetch main、目标base和PR head，验证祖先关系及behind计数；旧base/旧head fail该PR自己的freshness check，不影响其他PR、单元、报告或生产调度。
4. 新鲜度检查只读，不自动rebase/merge/push/删除分支；遇到冲突由任务owner在隔离分支解决，先比较patch和文件Blob，保留独有实现，再对更新后HEAD重跑测试。
5. 历史分支仅作为历史证据/选择性提取源，不能因仍存在于GitHub就被当作活跃实现；先查是否已被main/其他PR替代。
6. 文档中的旧状态快照保留历史，但必须明确标注历史日期与被哪条最新回执替代。PROGRESS顶部维护当前快照，旧记录不反复改写成当前事实。

## 防止误伤与适用边界

- 不设置全局开发/运行门禁；freshness check只作用于对应PR的集成资格。
- 不自动同步/改写其他窗口或协作者分支；不强制清理旧分支。
- main推进后，所有待合并PR需重新compare；旧HEAD绿色只作历史证据。
- 外部fork PR若当前检查无法读取其head，标记UNKNOWN/不通过freshness证明，不得伪装新鲜；应通过可读的PR ref补充核验。
- GitHub Actions检查通过只证明本次PR base/head祖先关系，不证明业务代码正确、已合并或生产运行。

## 验收

- 正向：head包含当前main且基于目标base时通过。
- 负向：PR head落后main时失败。
- 负向：stacked PR的父分支落后main时失败。
- 负向：PR事件缺字段时失败关闭。
- 最终PR HEAD须有专用workflow Run/Job成功、日志回读及文件SHA回读；合并后从main回读规则、脚本、workflow、测试和PROGRESS。


## 错误档案与初始验证补充

- ERRORS新增E-160，主指纹stale_evidence_sha_mismatch，关联superseded_pr_duplication/stale_input_unlabeled；fingerprint map已同步到53个唯一E ID、67个标题块，ERRORS Blob SHA已绑定。
- 首轮代码/规则HEAD freshness Run 52177349169 / Job 161346428451 SUCCESS；main/base/head祖先关系通过。首轮全量测试Run 52177349122 / Job 161346428427 SUCCESS，607 tests / OK，manifest 29/0/1，artifact 18003590352。
- 因首轮测试后追加E-160和map，首轮CI仅作为历史证据；最终HEAD必须重跑fingerprint-map CI与全量测试后才可标记候选验证完成。
- GitHub branch-protection API读取403，required-check是否硬性保护merge按钮未知；不得宣称硬拦截已启用。


## 第二层补强：主干推进后重新盘点开放PR

PR #214合并后，main从789eb36c76825ef16285969f04f6bb41a33e6122推进到e9fe3e4963df612eef19f992dcbd9d014ee5353e。此前新鲜的PR #213由6 ahead/0 behind变为6 ahead/19 behind；并行PR #215由14 ahead/0 behind（创建时）变为17 ahead/19 behind。原因是pull_request的opened/synchronize/reopened/edited事件不保证在base分支每次推进时为所有现存PR重新触发。

因此在同一workflow增加push-main库存审计：main每次推进时通过只读GitHub API读取所有开放PR，逐个核验其目标base和head。审计发现陈旧PR时在Actions summary列出PR号、base/head和behind计数，但返回成功以保护main和其他业务继续运行；对应PR在下一次head更新/编辑/重开时由PR专属检查给出失败结果。该审计不自动修改任何分支。

新增回归：mainline audit逐个报告fresh/stale PR，并验证陈旧发现不会改变主干push结果；preflight负向测试验证main push库存审计调用口缺失时失败。

## PR #217实际开放PR库存回执

- Run 52178619086 / Job 161350475075 SUCCESS；PR #217自身base/head新鲜度通过；同一Job执行开放PR库存审计，读取25个开放PR，发现23个陈旧、2个新鲜。新鲜PR为#216（unit-registry同步替代分支）与#217；陈旧清单包括#213（19 commits behind）、#211（30）、#146/#145（109）、#111（341）、#39/#57/#54（旧U26蓝图堆栈862）及多条2026-12-22堆叠父线（905）。完整PR编号和原因以该Run Actions summary/log为准。
- Run 52178619030 / Job 161350474856 SUCCESS：609 tests / OK，preflight missing_rule_markers=[]，manifest 29 units / 0 errors / 1 warning，artifact 18003710707。
- Run 52178619027 / Job 161350474898 SUCCESS：53 fingerprint entries / 53 unique E IDs / 68 heading blocks。
- 本轮首次候选HEAD测试曾发现两个实际缺陷：preflight未将新inventory marker接入selfcheck required markers；E-160补充标题使heading_blocks从67变为68且duplicate E-160计数漏更新。两项均已修复并在当前HEAD重新验证。旧失败Run保留，不抹除。


## Final merge and main-push verification

- PR #217 merged to main as commit 8984170aafb3e6df3feaed6dbb17f030ce01c6ed. PR #214 is also merged as e9fe3e4963df612eef19f992dcbd9d014ee5353e.
- Post-merge main push Run 52179022553 / Job 161351782809 SUCCESS; all 24 currently open PRs were audited and all 24 were stale at that snapshot. Representative behind counts: #216=44, #213=55, #211=134; old stacked parents #57=887 and several 2026-12-22 parent lines=930.
- This confirms the second layer runs after the mainline advances. Inventory findings do not block main; each stale PR must be refreshed selectively before integration. No branches were automatically modified or deleted.
- Current branch-protection/required-check setting remains UNKNOWN because read access returned 403.


## PR #221：定时兜底Hook实际部署（2026-12-28）

- PR #221 HEAD `172934dbed17bc0e8acd9d740bff1a08923e1898` merged as `cb918610578b0cf909b4a228990d8b40b10983f0`。
- Trigger matrix: PR opened/synchronize/reopened/edited; push main; hourly schedule at minute 17 UTC; workflow_dispatch. Existing read-only inventory script is reused.
- Exact-head Run `52181575439` / Job `161360072905`: SUCCESS, preflight markers empty, 619 tests / OK, manifest 29/0/1, artifact `18004657722`. Freshness Run `52181575412` / Job `161360072521`: SUCCESS.
- Post-merge main-push Run `52181666511` / Job `161360359513`: SUCCESS, checked 23 open PRs, 23 stale. This is an actual event-hook execution proof.
- The first scheduled tick is still pending at snapshot time; do not mark scheduled runtime verified until a schedule-event Run exists.
- Branch protection GET returned 403; repository rulesets list returned `[]`. Required-check hard enforcement remains unverified.
- A ChatGPT-wide on-message webhook is unavailable. The practical path is same-turn assistant write/update to canonical GitHub Issue/PR, which then triggers repository event checks. Cloud Issue #180 tracks this. Daily ChatGPT conversation-sync automation could not be created because the plan has 3/3 active task slots and does not support hourly schedules; existing U15/U13/U26 tasks were not disabled.


## PR #224 merge、主干再推进与非强推刷新（2026-12-28）

- PR #224 merged as `62b09296b9c37686d314006228c6b121d5d8842a`; workflow_call added to the canonical Xiaoyi freshness workflow. Exact-head tests: 619 / OK, manifest 29/0/1; freshness audit checked 27 PRs, 23 stale / 4 fresh.
- Post-merge main-push Run `52182208241` / Job `161362091266` SUCCESS; 26 open PRs checked, 26 stale. PR #223 was detected as stale after base advanced; the workflow correctly did not trust its earlier CI.
- PR #223 branch refreshed without force: merge commit `32189b9ad129c003a3640e24fc6922e995ea5880`, parents old PR HEAD and main `62b092...`, tree based on main plus the four PR doc blobs. `update_ref` with `expected_sha` succeeded; compare is now 6 ahead / 0 behind. New exact-head CI pending.
- PR #222 is the fresh-base continuation of the U29 work; its three implementation blobs exactly match PR #213. PR #213 remains open/stale (6 ahead / 66 behind); its unique PROGRESS delta is not discarded and requires selective review.
- Central PR #181 merged, but central PR/push reusable jobs failed before steps (empty/null steps, BlobNotFound); cross-repo runtime remains unverified.


## 2026-12-28｜实时PR事件base SHA陈旧导致误拒绝（E-161）

- **复现对象**：PR #227刷新后，实时远端main/base为`9ad73afef4bf9ee7986c77a8283b34188ada2205`，PR head为`5ba09bbd6dd05c8fc92c93334bd1b2bde0010d19`；Git ancestry显示`base_behind_main=0`、`head_behind_base=0`。
- **失败Run**：`52183873023` / Job `161367468635`。日志的`base_sha_from_event`仍是旧`4e3641b...`，旧实现把`target_base_advanced_since_workflow_event`作为fatal reason，导致已刷新分支被误判陈旧。
- **推理与修复**：PR事件base SHA可能是历史快照；必须用实时fetch的main/base/head refs及祖先关系判断当前状态。事件base SHA不一致保留为诊断元数据`event_base_sha_stale`，但不单独判fail；head事件SHA变化仍保留竞态保护；当前head不包含当前base仍fail。
- **正反测试**：新增旧event base + current head已包含current base的PASS测试；新增旧event base + current head未包含current base的FAIL测试；保留head推进竞态负例。
- **候选PR #231**：HEAD `7df530d532b1f353ede93b302cd983e6a4d97008`；freshness Run `52184156039` / Job `161368383225` SUCCESS；全量Run `52184156066` / Job `161368383175` SUCCESS，621 tests / OK，manifest29/0/1，artifact `18005089326`。该修复尚未合并，PR #227的旧freshness失败不能据此再判定其分支陈旧。
- **中央私仓Runner替代诊断**：PR #183在隔离分支将`ubuntu-latest`改为`ubuntu-24.04`，Run `52183671927` / Job `161366822557`仍失败且steps/logs为空；PR #183关闭未合并。换runner image不是根因，中央私仓Actions分配/策略仍UNKNOWN。
