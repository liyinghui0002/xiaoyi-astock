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
