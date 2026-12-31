# 2026-12-31｜U27早报可读性与E-166调度守卫误识别修复

**关联规则/错误**：E-166（scheduler_platform_delivery_loss）；U27 report-window resend lineage  
**基线**：main `ba107c4d0529dfabbaa815e4c544d816a76ff62d`  
**候选分支**：`fix/u27-report-readability-and-schedule-guard-20261231`

## 一、复核发现

1. 手动补发并非没有标识。2026-12-31一次性补发工作流显式设置 `U27_REPORT_WINDOW_EXEMPT=true`；当它重置一条此前因无发送尝试而过期的outbox记录时，还写入 `resend_authorized=owner_window_exempt_20261231`。这是一次性报告窗口豁免标识，不等于自然schedule事件标识。
2. `ci/schedule_guard.py` 读取scheduled-run最近运行时，原先没有按GitHub run的`event`过滤。手动`workflow_dispatch`可能被当作最近的调度活性证据，掩盖自然schedule事件仍然缺失；这与补发授权标识属于不同层，不能混为一谈。
3. guard原先只检查curl进程退出码，没有显式检查HTTP状态码。HTTP 403/404/5xx响应可能在未校验时被错误解释为请求成功。
4. U27已经在后台保存`source_sections`完整血缘，但用户Markdown把unit_id、run_id、原始时间戳和内部freshness_reason逐项打印出来；这属于展示层泄漏，不应通过删除后台证据解决。
5. U15全球新闻与U16继承的同一批新闻被重复展示；应在报告层去重，不改上游单元输出。

## 二、本轮增量修复

- E-166守卫只把`event=schedule`的运行当作自然调度活性证据；`workflow_dispatch`完成记录不再掩盖schedule缺失。
- 仍对scheduled-run工作流的任何活动运行（queued/in_progress/waiting）做并发保护，避免重复派发watchdog。
- 对schedule时间戳无法解析的记录返回`skip_unknown_schedule_time`，不把未知时间当作新鲜运行。
- GitHub Actions API调用使用curl HTTP失败保护、10秒连接超时/30秒总超时并显式解析状态码：运行列表必须HTTP 200，workflow_dispatch必须HTTP 204；只报告dispatch request accepted，不宣称新run已启动或任务已完成。
- U27用户版仅显示中文单元名称、业务内容和可读时效标签；完整unit_id、run_id、时间戳、质量字段及freshness_reason仍保留在后台`source_sections`。
- U15/U16及闭市上下文复用的全球新闻按链接/标题去重，避免同一新闻重复堆叠。

## 三、回归覆盖

- guard：手动已完成运行不冒充自然schedule；手动活动运行与自然活动运行均阻止重复watchdog；无自然schedule时仍触发补跑判断；异常时间戳保持UNKNOWN；API HTTP状态与响应体分离。
- U27：用户版不暴露内部单元ID、run_id与内部原因码；后台血缘字段仍存在；U15/U16相同新闻只显示一次。
- 本轮仅在独立修复分支修改代码和测试；没有修改main、生产cron、Secret、Runner权限、通知开关、收件人、交易策略或runtime-data。

## 四、状态边界

- **已执行**：建立独立分支并提交上述代码与回归测试。
- **精确代码候选HEAD验证通过**：`622faa2628a02b27a69dcb2768eb011929881e36` 的 `U27 notification safety tests` Run `52899747455` SUCCESS；`U28 pre-layout research tests` Run `52899747457` SUCCESS（preflight SUCCESS、`2887 tests OK`、manifest 29 units / 0 errors / 2 warnings）；`Error fingerprint map CI` Run `52899747341` SUCCESS；`Pull request branch freshness` Run `52899747375` SUCCESS。测试日志已回读。文档同步后的HEAD `a0df31f66be3b808b9835b1ebb5112af12a3f15e` 也已通过四项CI：U27 Run `52899908461`、U28 Run `52899908376`（`2887 tests OK`、preflight SUCCESS、manifest 29/0/2）、fingerprint Run `52899908432`、branch freshness Run `52899908438`；日志已回读。
- **首轮失败已修正**：前一轮发现用户展示旧断言、测试续行语法和ERRORS Blob索引未同步；修复后上述精确HEAD四项检查全部SUCCESS。
- **未执行**：合并、生产schedule自然运行、真实补发、渠道发送及设备送达验证。
- **重要区分**：`resend_authorized`记录一次性窗口豁免来源；`event=schedule`识别自然调度事件；两者是不同字段、不同用途。provider accepted不等于手机已送达。

## 五、后续防复发

1. 任何调度存活判定必须按GitHub run event筛选自然schedule，不能只看最近一次运行时间。
2. 任何HTTP调用必须同时校验传输退出码、HTTP状态码和响应schema；dispatch HTTP 204只代表平台接受请求。
3. 用户报告与后台诊断必须分层：前台显示业务语义，后台保留可追溯血缘。
4. 同一上游事实被多个单元继承时，在展示层去重，不改写单元独立结论。
5. 最终验收必须绑定最终分支HEAD与对应CI；合并后再核对自然运行和通知回执，不以测试替代生产验证。


## 六、E-163 外部兜底槽位审计与文档一致性补强

- **复核发现**：`docs/deployment.md` 与 `ci/external_watchdog_health.py` 已声明 `20,30,50 8-16 * * 1-5`、每工作日27个槽位；但 `AGENTS.md` 仍写 `20,50 8-15 * * 1-5`，README快照仍写成08:20–15:20每30分钟。两处是陈旧描述，不代表实际Work宿主cron已变更。
- **代码补强**：审计器现在按27个精确北京时间HH:MM槽位统计覆盖，额外输出 `observed_expected_slots`、`missing_slots`、`duplicate_slots`、`unexpected_slot_times`。重复槽位不能再用总日志行数掩盖缺失槽位；若发现重复，健康标签降为 `degraded`。
- **重要限制**：`dispatch.log` 当前不记录触发来源，无法区分自然cron与人工dispatch；因此重复槽位只代表证据覆盖异常，不直接归因cron故障。此工具仍只读，不改cron、不触发dispatch。
- **文档接线**：AGENTS与README已统一到deployment声明的表达式；增加回归测试，防止三个入口再次漂移。
- **生产边界**：本会话无法读取小艺Work宿主的cron列表、本地脚本和受保护PAT文件，也未读取任何凭据；实际触发器是否当前存活仍为UNKNOWN，须由宿主侧存在性与自然双回执核验。
- **验证状态**：精确代码候选HEAD `622faa2628a02b27a69dcb2768eb011929881e36` 已通过上述四项CI；新增的精确槽位、重复掩盖缺失、AGENTS/README/deployment文档一致性测试均在U28全量测试中通过。不把这些测试当成宿主cron已部署证明。最终文档HEAD `a0df31f66be3b808b9835b1ebb5112af12a3f15e` 的上述四项CI也全部SUCCESS。

- **Runbook持久性与凭据安全修复**：将27槽位持久cron与六个当日一次性恢复位明确分开，避免临时补位被误报为长期兜底已恢复；移除“在会话中提供PAT”和易被清理的`/tmp`凭据路径，要求宿主受保护凭据入口、权限元数据核验、不读取/回显token；明确08:35存在性检查目前是runbook运维项，未有独立自动执行回执前不得称为自动告警。新增runbook安全/持久性契约测试；候选HEAD `be1f4c870b6a98fb2e591bc8d8ce19c4321581c3` 的U28 Run `52900325022` SUCCESS（`2888 tests OK`、preflight SUCCESS、manifest 29/0/2），U27 Run `52900324995` SUCCESS，fingerprint Run `52900325069` SUCCESS，branch freshness Run `52900325016` SUCCESS；日志已回读。后续仅有进度/学习文档同步，最终文档HEAD需再复验。


## 七、跨PR重叠整合与健康审计反例修复（2026-12-31）

- 实时库存发现PR #482与本PR #480均基于同一main修改`ci/schedule_guard.py`及pre-layout workflow；#482补充HTTP/响应schema fail-closed测试，#480保留`event=schedule`自然运行筛选。不能直接以任一分支覆盖另一分支。
- 将#482的独立改动选择性整合到本分支，保留自然schedule事件筛选与活动run并发保护；新增GET/POST传输码、HTTP码、JSON schema、run条目和自然schedule时间戳校验。API不确定时退出，不触发dispatch；204只表示accepted。
- 复核发现`tests/test_schedule_loss_guard.py`旧辅助运行记录缺少`event`，与新守卫契约不一致；已将fixture显式设为schedule，并增加completed workflow_dispatch不得掩盖自然schedule缺失的回归。
- E-163健康审计新增反例：27条日志中若一个计划槽位缺失、另一个日志落在计划时段外，当前实现曾可能仅凭总数报healthy。现将unexpected_slot_times与duplicate_slots同列为degraded证据，并增加精确回归；不将其归因于cron故障，因为日志尚不含trigger_kind。
- 本轮改动仅在候选分支，精确HEAD CI待触发/回读；不改生产schedule、外部Work cron、Secret、通知设置、运行数据或交易策略。


## 八、最新main续接与最终集成验收（PR #484）

- **主干新鲜度**：原PR #480在本轮提交期间main新增运行产物提交`6d1c2819c263d9df378421371fc67b39e6464f7c`，旧分支因此behind 1，branch-freshness正确失败；未忽略该失败，也未直接合并。
- **恢复路线**：从新main建立`fix/u27-report-readability-and-schedule-guard-20261231-r2`，逐文件选择性移植原PR #480的16个改动文件；将PR #482独立的API响应schema验证与mock测试整合进同一候选，避免两条开放PR重复修改共享workflow和守卫代码。
- **代码候选HEAD**：`b1dd0958e7f9b3e8b611c2b316b7ebb4e61cd0c2`，PR #484，base main `6d1c2819c263d9df378421371fc67b39e6464f7c`，16 ahead / 0 behind。
- **最终验证**：U28 Run `52903624040` SUCCESS（`Ran 2902 tests`；preflight成功；manifest 29 units / 0 errors / 2 warnings；artifact上传）；U27 notification safety Run `52903624049` SUCCESS；Error fingerprint map Run `52903624038` SUCCESS；branch freshness Run `52903624051` SUCCESS。日志逐项回读，新API失败路径、event筛选、精确槽位反例均显示测试通过；上述Run绑定代码候选HEAD `b1dd0958e7f9b3e8b611c2b316b7ebb4e61cd0c2`。后续本学习档案与PROGRESS文档同步后形成新的文档HEAD，仍须以该新HEAD的CI作最终验收。
- **失败闭环**：旧分支第一轮全量测试有2项API响应分隔断言失败；根因是测试仍假设裸换行状态码，而新实现使用唯一状态标记。调整测试契约后，最新main上的最终精确HEAD全量2902项通过。
- **PR治理**：PR #480/#482已加替代说明并关闭（未合并），其分支保留；Issue #481保留开放，待PR #484合入后再关闭。
- **生产边界**：PR #484仍Draft、未合并；未改生产cron/Secret/Runner/通知/交易/runtime-data，未触发dispatch或真实发送。宿主cron、脚本、受保护凭据元数据和自然双回执仍UNKNOWN，CI成功不等于生产运行或设备实收。


## 九、蓝图中历史cron表达式的时效边界修正（2026-12-31）

- 启动复核发现：main的`docs/blueprint.md` §25.2仍把2026-12-26历史配置`20,50 8-15 * * 1-5`写成当前入口；而`docs/deployment.md`、健康审计器和本PR已使用27槽位表达式`20,30,50 8-16 * * 1-5`。
- 修正采用历史保留而非覆盖：保留旧表达式和单次10:50历史Run，明确其仅代表当时配置/单次成功；新增当前计划契约，并声明计划表达式不证明宿主cron当前存在或存活。
- 在`tests/test_external_watchdog_health.py`增加蓝图时效契约回归；workflow原已包含`docs/blueprint.md`和对应测试的精确paths，无需新增平行触发入口。
- 生产边界不变：没有读取或修改小艺Work宿主cron；宿主部署仍须cron列表+本地日志+GitHub Run双回执验证。


## 十、新闻URL身份去重边界修正（2026-12-31）

- **发现**：原去重键只保留URL host/path，会把同一路径下通过query参数区分的不同文章（例如`?id=1`与`?id=2`）错误合并，造成用户报告漏新闻。
- **修复**：去重键保留query参数并按键值排序，fragment不参与身份；显式端口纳入host身份。相同文章即使query参数顺序或fragment不同仍去重，不同文章ID保持独立。
- **回归**：新增`test_news_dedupe_preserves_distinct_query_article_ids`，用两篇同路径不同ID和一条同ID参数顺序/fragment变化的重复项验证结果为两篇。
- **精确代码候选HEAD**：`4d08f2771c7a26052801b261345b7a959a0750af`；U28 Run `52907330409` / Job `163796159176` SUCCESS，`2903 tests / OK`；U27通知安全 Run `52907330546` / Job `163796159218` SUCCESS；fingerprint Run `52907330361` / Job `163796159049` SUCCESS；freshness Run `52907330437` / Job `163796159581` SUCCESS。
- **边界**：仅调整U27报告层新闻身份去重，不修改U15/U16原始输出、数据采集、通知渠道、调度、交易或runtime-data。


## 十一、PR #484 最新main运行产物同步与精确HEAD复验（2026-12-31）

- main从`6d1c2819c263d9df378421371fc67b39e6464f7c`推进到`db6ec5262fa6b3f6ea16efddc862f896fa45ed03`，差异仅为报告outbox的worker lock与一条回执文件；与PR #484变更路径无重叠。
- 通过双父merge commit `867cbbeffce2b1cd69d87a0e1af11cf1ec0c1493`把最新main同步进候选分支，保留原PR分支`5339d719c01f606b121831a24888e1505885358c`及main父提交；没有覆盖或丢失main运行产物。PR base更新为最新main，compare 29 ahead / 0 behind。
- 精确HEAD U28 Run `52907924730` / Job `163798116659` SUCCESS（2903 tests / OK；manifest 29/0/2；artifact `18306632208`）；U27通知安全 Run `52907924726` / Job `163798116425` SUCCESS；fingerprint Run `52907924705` / Job `163798116460` SUCCESS；freshness Run `52907924687` / Job `163798116356` SUCCESS。
- PR仍Draft/未合并；未改生产调度、Secret、Runner、通知配置、策略或runtime-data；未触发生产dispatch或真实通知。


## 十二、13:18 +08 自动watchdog触发后业务组skipped：自然调度事件误判现场

### 现场证据
- Guard Run `52907499171` / Job `163796714514`：实际输出 `GUARD_RESULT=dispatch_watchdog`、`GUARD_DISPATCHED_WATCHDOG=1`。
- 后续 scheduled-run Run `52907522406` / Job `163796797245`：workflow/job均SUCCESS，但业务回执为group=watchdog、target_day=2026-12-31、status=skipped、catchup_plan=[]、receipts=[]。因此只能说平台接受并执行了watchdog入口，不能说业务单元补跑成功。
- 同一Run通知步骤 `processed=1, accepted=1, failed=0`；outbox `fd4cc8645b55788148d2ca974a04162d9baa36e9db0f4e2c6b50b41939a3a522.json` 为complete/accepted/PushPlus。用户设备实收仍UNKNOWN。
- 后续Guard Run `52907644135` / Job `163797208945` 输出 `GUARD_RESULT=skip_fresh`。回读main旧版 `ci/schedule_guard.py` 后，确认它把刚才的workflow_dispatch run计入“fresh run”，所以自然schedule缺失可能被手动/自动dispatch掩盖。

### 根因与修复
- 根因不是“dispatch API失败”，而是旧守卫的自然调度判据未隔离GitHub event类型；workflow_dispatch完成后可错误重置自然schedule的liveness窗口。
- PR #484候选已要求自然运行记录必须满足 `event=schedule`；活动run仍防止重复派发；GET API必须验证HTTP状态及JSON/列表schema，POST仅204记accepted，其他响应fail-closed。
- 新增/既有回归覆盖手动dispatch不掩盖自然schedule缺失、GET 403/500、JSON/schema异常、POST 403/500与204成功路径。当前PR精确HEAD `867cbbeffce2b1cd69d87a0e1af11cf1ec0c1493` 全量2903 tests / OK，mock notification safety、fingerprint和freshness均SUCCESS。

### 预防规则
1. 把GitHub workflow event类型作为自然调度证据字段；`workflow_dispatch`只能证明手动/守卫触发，不得重置自然schedule liveness。
2. “Guard已dispatch”“workflow成功”“业务组已运行”“单元有有效回执”“provider accepted”“设备实收”分别验收。
3. status=skipped且receipts=[]时，记录为“触发入口成功、业务补跑未发生”，继续追查no_due_task/窗口/状态判定，不把它记作补跑成功。
4. 只在候选PR精确HEAD测试通过后再讨论合入；合入后还须等下一自然schedule事件与业务回执。不得手动dispatch伪造自然tick。

本轮只回读真实Run/Job日志与outbox；未手动dispatch/rerun、未读取Secret/收件人、未改变生产Cron、通知开关或交易策略。


## 十三、13:18–13:26主干自然调度活性误判的独立回读（2026-12-31 +08）

- 13:18:15主干旧守卫Run `52907499171` / Job `163796714514` 输出`GUARD_RESULT=dispatch_watchdog`及`GUARD_DISPATCHED_WATCHDOG=1`；后续Run `52907522406` event=`workflow_dispatch`，runtime-data回执`ci_watchdog_20261231_131829_739671_52907522406.json`状态为`skipped`、`catchup_plan=[]`、`receipts=[]`。
- 13:26:03主干旧守卫Run `52908450744` / Job `163799832602` 输出`GUARD_RESULT=skip_fresh`。对照前一Run的event可确认：旧实现把刚完成的`workflow_dispatch`计为新鲜调度，造成自然schedule缺失被人工/守卫触发记录掩盖。
- PR #484候选只将`event=schedule`作为自然活性证据，并保留任何活动run的并发保护；`test_recent_manual_dispatch_does_not_mask_missing_schedule`已在2903项全量回归中通过。PR仍Draft/未合并，故main仍可能复现。
- 13:18 watchdog没有unit receipts，不能视为U13/U14新数据。runtime-data HEAD `d74631c6cd971b0113c3bc446cfef553d4a80f71`；U13行业联动/完整来源时间与U14上证基准日K仍未满足U30真实互验门槛。
- 未触发生产dispatch/rerun，未改main生产配置、cron、Secret、Runner、通知、交易或runtime-data。


## 十四、afterhours目标槽位识别与watchdog补跑冷却（2026-12-31）

- **现场复现**：15:15到达的GitHub自然schedule事件实际携带08:40盘前Cron 40 0 * * 1-5，映射到premarket；该业务回执为status=skipped、receipts=[]。15:17与15:19守卫仍把它当成fresh，掩盖15:10 afterhours目标槽位缺失。证据Run：scheduled-run 52921953650，守卫Run 52922292139 / 52922452803。
- **根因补充**：仅检查GitHub event=schedule仍不足以证明目标组匹配；GitHub API原始run对象未直接暴露github.event.schedule，旧run-name默认不包含Cron。
- **候选修复**（PR #484分支，不代表main已生效）：
  1. scheduled-run.yml run-name显式携带schedule Cron；手动触发标记为manual:<group>。
  2. schedule_guard.py复用ci.schedule_registry.SCHEDULE_MAP，15:05–16:10仅接受afterhours或watchdog自然槽位作为该时段活性；迟到的premarket/auction不再重置盘后活性。
  3. workflow_dispatch watchdog单独使用30分钟冷却，输出skip_recent_watchdog_dispatch，不伪装成skip_fresh；过期补跑不再节流。
  4. active状态扩展到requested/pending/waiting/queued/in_progress；未知status在API schema校验时fail-closed。
- **回归覆盖**：迟到premarket不算盘后fresh；afterhours/watchdog目标Cron可算fresh；15:17近期dispatch冷却；31分钟过期dispatch不节流；非watchdog人工组不节流；requested/pending阻止重复派发；未知状态拒绝。
- **验证边界**：本节记录候选代码和测试设计；精确HEAD CI结果另行回写。run-name在生产Actions API中的实际display_title表现，必须等候选合并后由真实自然Run验证。未改main生产Cron、Secret、Runner权限、通知开关、runtime-data或交易策略；未手动dispatch/rerun。


### 十四补充｜迟到auction事件的独立回归与最新自然运行证据（2026-12-31）

- 15:55 workflow_dispatch Run 52927036575，watchdog catchup_plan=[afterhours]，status=done；U22/U23/U27成功，U13/U26 partial。该运行不是自然schedule。
- 15:57自然schedule Run 52927349330的Cron为20 1 * * 1-5（09:20 auction），不是15:45 watchdog；runtime回执ci_auction_20261231_155748_192062_52927349330.json：phase=afterhours、group=auction、status=done，U14 success但written=0，U17 skipped，skip_reason_code=phase_outside_auction_window。故它不能证明盘后afterhours组已运行。
- 新增test_afterhours_ignores_delayed_auction_schedule，直接覆盖这条真实Cron映射；既有premarket迟到反例保留。候选分支CI在HEAD 4338278f65b38bdbb098f3e551854396b73e5d63已通过2914 tests / OK、fingerprint map、U27 notification safety及Freshness；本补充测试写入后的新HEAD需再次精确验收。
- 数据事实边界：该U14回执仍source_timestamp=missing、market_all为cross_source_sampled，指数基准日K仍未形成；不作为U30合格输入。PR #484仍Draft/Open/未合并，未改生产调度、Secret、Runner或通知。


## 十五、目标槽位修复候选的精确HEAD最终回归（2026-12-31）

- **最终代码HEAD（本轮验收点）**：735c5bda4218537646a2441fe77b9e8efa804070；main=e0aae18710e78ca31eb10d8270999a29017e4bdb；分支47 ahead / 0 behind。
- **CI**：U28 Run 52928336936 / Job 163864768428 SUCCESS，2915 tests / OK（含迟到premarket和auction反例）；U27 notification safety Run 52928336977 SUCCESS；fingerprint map Run 52928337013 SUCCESS；Freshness Run 52928337002 SUCCESS，main SHA精确、head behind=0、reasons=[]。
- **生产反例仍在main**：16:05:44 +08 Guard Run 52928398458仍输出skip_fresh；其最新自然schedule为15:57的09:20 auction事件。该事件不属于盘后目标组。候选分支在同一输入下会忽略auction schedule；若15:55 workflow_dispatch watchdog仍在30分钟内，则输出skip_recent_watchdog_dispatch，不把dispatch伪装成自然fresh，也不重复派发。
- **生产验证限制**：PR #484仍Draft/Open/未合并；候选的run-name Cron在GitHub Actions API中的display_title表现尚未由合并后的自然运行验证。没有在本轮执行dispatch/rerun或更改生产配置。
- **下一验收**：候选经审查/合并后，回读真实workflow run display_title中的Cron标签、15:10 afterhours/15:45 watchdog自然事件及其runtime组回执；继续分别核验单元成功、U14 source_timestamp、指数基准K线、报告outbox和设备实收。
