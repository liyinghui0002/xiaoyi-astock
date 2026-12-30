# 2026-12-30｜U27定时报告窗口与14:35尾盘观察恢复

**规则**：U27_REPORT_WINDOW_DELIVERY_001  
**as_of**：2026-12-30（Asia/Shanghai）  
**source_main_sha**：`ca44740c3fb8758ada0ec3061e4a0f2a24be9230`  
**候选分支**：`fix/u27-report-windows-and-close-watch-20261230-r2`

## 一、运行证据与故障归因

### 08:40盘前早报
- 2026-12-29 premarket Run `52474443329` 实际于北京时间15:38:21运行，回执状态为 `skipped`。
- 幂等回执显示此前 premarket Run `52432217940` 于10:20:15已完成，因此这次迟到事件被正确去重。
- 当时 `GROUPS["premarket"]` 只有U15/U16，没有U27；即使盘前组完成，也不会生成U27早报。

### 14:35尾盘观察
- 当日Actions记录未见14:35对应的GitHub schedule运行；这符合E-163平台schedule事件投递丢失的既有模式。
- 独立Work cron于北京时间14:50:06 dispatch，Run `52467606276`（Actions event=`workflow_dispatch`，actor为仓库所有者），回执 `catchup_plan=["close"]`、group状态 `done`；U21尾盘观察 `success`，U13资金流为 `partial`。
- 当时 `GROUPS["close"]` 不包含U27，因此尾盘扫描确实被补跑，但没有U27生成报告或入队通知。

### 15:10收盘复盘
- afterhours Run `52555489926` 实际于北京时间23:44:02执行，group状态 `done`，U27状态 `success`，生成 `reports/daily_brief_2026-12-29.md`。
- 同一Run的worker Job `162608683983`日志显示U27覆盖字段 `notification_outbox_status="already_queued"`；`U27_NOTIFICATION_RECEIPTS`为`processed=0, accepted=0, deferred=1`。这证明worker运行了但普通消息在盘后被门禁延后；没有证据表明完整收盘报告曾作为独立报告事件入队。
- 原 `enqueue_fresh_events()` 只挑选新增推荐/候选/盘中异动，不会把完整简报作为独立消息入队。
- 原 `is_market_notification_window()` 刻意排除15:00后的afterhours；worker按普通盘中消息门禁运行，故盘后无法发送。
- 结论：报告生成成功不等于报告已入队；workflow完成不等于渠道接受，更不等于手机实际收到。

## 二、已实施的候选修复

1. 将14:35 cron从多时点盘中表达式拆成独立UTC cron `35 6 * * 1-5`，并在schedule registry显式映射为`close`；盘中09:35/10:35/11:35/13:35保留独立intraday表达式。旧表达式只保留兼容解析。
2. 将U27加入`premarket`、`close`、`afterhours`组并确保最后执行；watchdog补跑时仍只运行一次U27，并按组选择报告类型。
3. 新增三个显式报告类型与独立窗口（北京时间、仅确认交易日有效）：
   - `morning_report`：08:30–08:55；
   - `close_watch_report`：14:30–14:59；
   - `closing_report`：15:05–15:30。
4. U27按类型分别生成早报、尾盘观察、收盘复盘文件，并使用同日、类型化、幂等outbox事件入队。
5. 普通盘中事件继续使用原`is_market_notification_window()`；报告只允许匹配自身窗口，过窗标记`expired_window`，不跨日补发。
6. 保留双重opt-in、worker CLI `--confirm-external-delivery`、provider二次门禁与既有渠道fallback；不改Secret、仓库变量、收件人或真实发送配置。

### watchdog窗口内补跑安排

- GitHub schedule `7,27,47 * * * 1-5`为UTC每小时07/27/47分watchdog；对应北京时间08:47、14:47、15:27等时点。独立Work cron另有08:20/08:30/08:50…16:50等dispatch时点。
- 08:47/14:47/15:27是GitHub schedule watchdog的窗口内补跑机会；08:50/14:50/15:20是独立Work cron的窗口内补跑机会。已核实的14:50 Run `52467606276`属于后者（workflow_dispatch），不能作为GitHub schedule触发证据。
- 独立15:45 watchdog仍可补跑afterhours归档，但已经超出closing_report窗口时不得外发旧报告。

## 三、验证与状态边界

- 已读取并核对：权威启动规则、蓝图、部署表、通知代码、调度注册表、工作流、U27实现、通知测试、调度契约测试、preflight调用入口。
- 候选分支已创建并完成源码/测试/规则文档增量修改；PR #341的精确HEAD CI已通过（详见第五节）；**PR仍未合并，生产自然运行待验证**。
- 未合并main；未触发真实渠道发送；未验证PushPlus/邮箱/公众号的真实接收；未声称手机送达。
- U27真实外发仍依赖仓库双重opt-in、worker CLI确认和可用渠道凭据。GitHub Secrets值不可读取，本次不检查、不修改。
- 下一验收点：PR精确HEAD的全量unittest、preflight、schedule registry/workflow一致性、fingerprint map校验全部通过；合并需遵守显式授权规则。合并后再观察下一个A股交易日08:40、14:35/14:50、15:10的自然运行回执。


## 四、共享文件与协作边界

- 本轮回读所有15个开放PR的changed files。PR #38（behind 1388）也修改`core/clock.py`、`ERRORS.md`、`docs/blueprint.md`；PR #34（behind 1409）修改`.github/workflows/test-pre-layout.yml`、`ERRORS.md`、`docs/blueprint.md`；PR #305（behind 97）修改`PROGRESS.md`、`docs/blueprint.md`。这些PR仍Open/Draft，不能仅因落后就抹除其独有内容。
- 为遵守共享文件单写者，候选分支已恢复`core/clock.py`、`docs/blueprint.md`、`.github/workflows/test-pre-layout.yml`、`ERRORS.md`及其fingerprint map到本轮main基线；报告窗口逻辑放在未被这些开放PR触碰的`core/notifications.py`，统一调用`core.clock.market_context()`。
- 因`ERRORS.md`和`PROGRESS.md`仍有其他开放PR写入，本轮E-166式故障事实保存在本档案，暂不写入共享错误索引/进度顶部；待相关共享文件写入责任明确后再同步，不覆盖其他分支成果。

## 五、精确HEAD验证回执（2026-12-30）

- CI验证所针对的源码HEAD：`d56ce770cc13109f367b89ba33abecd1e30635b9`；base `main`；behind=0。 此后仅追加本节验证回执，未再改动源码/工作流。
- `U27 notification safety tests` Run `52629141158`：success；日志 `Ran 1289 tests ... OK`。其中新增报告窗口、报告outbox幂等、报告worker类型窗口、过窗/unknown、14:50 close与15:27 afterhours补跑测试全部通过。
- `U28 pre-layout research tests` Run `52629141026`：success；完整隔离单测1289项通过，governance preflight、schedule manifest audit均通过。
- `Receipt write lineage validation` Run `52629141076`：success。
- `Pull request branch freshness` Run `52629141054`：success；`G2G3 derived STATUS` Run `52629141043`：success。
- 最新PR源码HEAD `528d3a9d7886e5fcc132b154fb867a02114941b2` 的U27 Run `52629492962`、U28 Run `52629492985`、Receipt lineage Run `52629492971`、branch freshness Run `52629492947`、G2G3 Run `52629492920`均success；两个全量测试工作流均为1289 tests OK。
- 以上是GitHub Actions测试环境验证，不是生产运行，也不是渠道发送或手机收件验证。PR仍为Draft/Open，未合并；需Owner明确批准后才可合并。合并后仍需观察下一交易日08:40、14:35/14:50、15:10/15:20/15:27自然回执。


## 六、报告来源新鲜度补强（2026-12-31）

### 真实自然运行证据
- 自然 schedule watchdog Run `52809554166`（2026-12-31 02:07:59，Asia/Shanghai）日志中的 `target_day=2026-12-30`，但 U27 生成 `closing_brief_2026-12-31.md`。这是跨日目标日期未传入 U27 的真实复现，PR #475 修复该传递。
- 同一报告把 15 个来源中的 2 个标为 fresh、13 个标为 stale；其中 U13 的报告输出日期为 2026-12-31，但 `market_fact_date=2026-12-30` 仍被标为 fresh；U23 也没有完整来源时间/质量证据却被标为 fresh。这说明仅核对输出日期会把陈旧或不可验证的事实误标为新鲜。
- 该次 watchdog 的报告通知为 `not_queued`，原因 `report_window_before`；worker 处理 0 条、provider accepted 0 条。这是窗口门禁状态，不是 provider 发送失败。
- 另有 2026-12-30 的 PushPlus outbox 记录为 API code 200 / `accepted`，但 `delivery_state=pending_confirmation`；这只证明 provider 接受请求并返回查询流水号，不证明设备实际收到。
- PushPlus 官方文档说明 `/send` 的 code 200 只表示服务端收到异步请求；最终 provider 发送状态可用返回的 `shortCode` 查询，回调也可提供发送结果。开放查询 API 需要用户 token（不支持消息 token）+ 账户 `secretKey` 获取短时 AccessKey（当前文档说明有效期约 2 小时），请求需带 `access-key` header，并要求在开发设置启用开放接口、配置安全 IP。查询结果 `status=2` 表示 provider 层「已发送」；多渠道汇总时仍须检查 `errorMessage`，因为状态 2 可能伴随部分渠道失败。这不等于 Android 设备通知已显示/用户已收到。
- 当前仓库 workflow 只注入 `PUSHPLUS_TOKEN`，代码没有 AccessKey 获取/刷新、开放接口查询或 callbackUrl 接收端；未读取或修改任何 Secret，也未假设 `PUSHPLUS_TOKEN` 是用户 token、不是消息 token，或可替代 `secretKey` / AccessKey。若以后接入查询，需先评估 GitHub Actions 出口 IP 白名单和密钥刷新方案；不应把短时 AccessKey 当静态 Secret。
- 官方依据：发送接口说明 `https://www.pushplus.plus/doc/guide/api.html`；AccessKey 与发送结果查询说明 `https://www.pushplus.plus/doc/guide/openApi.html`。

### 新鲜度契约
- U27 对每条来源同时核对输出 `data_date`、底层事实引用 `fact_ref.data_date`、完整 `source_timestamp` 与 `quality_status`。
- `source_timestamp` 必须是可解析的完整日期时间（支持带时区 ISO 时间及 RFC 邮件日期），转换为北京时间后按报告类型核对：盘前A股事实日期允许目标交易日或本地交易日历确认的上一交易日；尾盘/收盘A股事实要求目标交易日；全球指数/新闻项目来源时间允许上一交易日至目标日。未来日期或超出对应窗口为 stale；date-only、time-only、missing 均不构成来源时间证据。盘前无法取得上一交易日历时标记 unknown，不猜测。
- `quality_status` 必须显式为 `ok` 才能标记 fresh。缺失、partial、failed 或其他非 ok 状态均标记 unknown；已知事实日期/来源时间不匹配标记 stale。绝不以 `collected_at` 代替来源时间。
- 守卫标记：source_timestamp必须是完整日期时间，且北京时间日期必须落在报告窗口允许的来源日期内；quality_status必须为ok才可标记fresh；缺失或非ok时stale_input=unknown。
- 事实引用元数据通过 `facts.public_ref()` 输出，并由 `core.pool` 受控白名单保留；U27报告文本的来源明细包含 `source_timestamp`、`quality_status`、`freshness_reason`、`stale_input`；机器可读事实引用只透传安全的来源时间与质量字段。
- U13既有覆盖和代码保护边界不变；其缺少来源时间/质量状态的事实在U27中保持 unknown，不能为了抬高fresh数量而改写U13单元。

### 验证与边界
- 新增回归覆盖：旧来源时间即使输出日期为当天也判 stale；来源时间缺失、质量 partial 不得判 fresh；pool 必须保留安全的来源时间与质量元数据；嵌套列表中的来源时间必须被检查。
- PR #477 精确 HEAD 的 U27 / 核心回归 / 全量单测 / branch freshness 已通过；随后 #474/#475/#477 均已合并，最终 main 树复用该精确测试树并完成 2868 tests / OK。
- 不改调度、报告窗口、双重 opt-in、Secret、Runner、收件目标、worker 外发逻辑；不手动触发、不发送测试消息、不把 PushPlus accepted 说成设备实收。
- 后续需在 PR 合并且 main 完整回归后，等待自然运行核对目标日期、事实日期、来源时间、质量状态、outbox、provider 查询结果和设备收件。

## 2026-12-31 implementation and CI recovery

- Freshness must be report-window aware, not a blanket equality check against report date:盘前A股事实可能来自上一交易日收盘；收盘/尾盘A股事实必须是目标交易日；全球指数与新闻项目时间允许上一交易日至目标日。若本地日历无法证明上一交易日，不得猜测或标 fresh。
- CI initially caught a U11 declared-dependency drift after changing its displayed fact date: `market_all` remained in the unit manifest, so the unit must keep reading it and expose its safe `market_fact_ref` alongside board fact references. The fix preserved the declared dependency rather than editing the manifest to hide the drift.
- CI also caught the first previous-trading-day helper missing the `core.calendar` import. The helper now uses the local `is_trading_day` calendar path, including overrides/year-boundary scan; if calendar evidence is unavailable, prior-date data becomes UNKNOWN rather than guessed fresh.
- Regression coverage now includes previous-trade-day morning facts, same-day close facts, global/news context windows, missing calendar, missing fact date, missing/invalid source time, and non-`ok` quality. These failures occurred on the PR branch and were corrected before merge; no production workflow or outbox was modified.

## 2026-12-31｜PR合并与最终main回归

- PR #474 已合并：`afdc850d1ec6ac1571f6980434c07c2c2ab2f9ac`；PR #475 已合并：`68ead3e1166cf04bbfbf650fca8c91b1b2689bbf`；PR #477 已合并：`753608fdc3c3e71cee6c0b2055f3227bd3f31823`。
- PR #475 合并后将当前main同步进 #477，保留跨日 `target_day` 行为；PR #477 合并后最终main tree SHA `0215ffb51bf6fd44462c0cc979a0fc136baeeb8b` 与经过全量测试的PR HEAD tree完全一致。
- 精确测试结果：`unit-tests` 2868 tests / OK；`notification-safety` SUCCESS；`receipt-lineage` SUCCESS；branch freshness SUCCESS；main push只读audit SUCCESS。
- main源码回读确认：U27通过 `params["target_day"]` 优先确定报告日；事实新鲜度同时检查输出日期、底层事实日期、完整来源时间及 `quality_status=ok`；缺失或非ok继续为 UNKNOWN，不将 `collected_at` 冒充来源时间。
- 本次只合并代码/测试/文档；未改生产Cron、Runner权限、Secrets、通知开关、收件人、报告窗口或真实发送策略。
- **生产验收仍未完成**：等待08:40盘前自然报告及下一次自然跨日watchdog补跑，核对真实schedule run、目标日期、source_sections、报告文件、outbox和provider回执；设备实收仍UNKNOWN，必须由可信设备回执或用户确认。
