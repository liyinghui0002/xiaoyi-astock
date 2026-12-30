# 2026-12-30｜U27报告未入队与E-163外部兜底dispatch缺口复核

**规则**：`U27_REPORT_WINDOW_DELIVERY_001` / `NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001` / `E-163`
**检查时点**：2026-12-30 11:35 Asia/Shanghai
**main基线**：`3a53215d3a51113c3e3ac1a80b0f2db896ae39eb`
**范围**：只读GitHub Actions/报告/outbox核验；没有访问小艺Work/OpenClaw宿主、cron列表或本地dispatch.log。

## 一、实际运行证据

### 1. 早报已生成，但报告事件没有入队

- scheduled-run workflow当前为active；14:35独立cron `35 6 * * 1-5` 仍在工作流中，并在 `ci/schedule_registry.py` 映射到 `close`。
- 2026-12-30唯一可见的 `xiaoyi-scheduled-run` 自然schedule运行：Run `52667749208`，event=`schedule`，创建于 `2026-12-30T03:03:11Z`（北京时间11:03:11），最终SUCCESS。
- 该Run在北京时间11:08:13执行watchdog，`catchup_plan=[premarket,daily,prelayout,intraday]`；U27实际success并生成 `reports/morning_brief_2026-12-30.md`。
- U27回执：`notification_outbox_status=queued`、`notification_report_type=morning_report`、`notification_report_outbox_status=not_queued`。
- 早报窗口为08:30–08:55；11:08已经过窗。报告按设计不跨窗补发，故没有进入报告outbox。
- 本次唯一消息是普通新增事件：outbox文件 `f63c23d241edffda57b69db611c1d3c2c0536f4b51c50f4b8b082afa67201ad0.json`，`event_count=74`，`final_status=accepted`，provider=PushPlus，API code=200。worker统计 `processed=1, accepted=1`。这只能证明PushPlus接受了一条74条事件汇总消息，不能证明设备实际送达，更不能证明完整早报已发送。
- 当前渠道配置中微信公众号独立API字段未配置；本次走的是PushPlus HTTP API，不能称为公众号API直发。

### 2. 独立Work兜底dispatch没有今日回执

- 对GitHub `workflow_dispatch` 事件列表进行实时查询：最近一条 `xiaoyi-scheduled-run` dispatch为Run `52471844642`，创建于 `2026-12-29T07:20:03Z`（北京时间15:20:03）。
- 截至本档案检查时点，GitHub API未返回任何2026-12-30的 `xiaoyi-scheduled-run` / `workflow_dispatch` 运行。
- 今日自然schedule仅见Run `52667749208`（11:03 watchdog）；08:40盘前计划触发没有对应的 `xiaoyi-scheduled-run` 自然运行记录。
- 因此，当前可确认的是：**独立兜底没有在GitHub留下今日dispatch回执**。仅凭GitHub端证据不能断言本地cron job一定不存在；还需检查OpenClaw cron、dispatch脚本、受保护PAT文件元数据和本地日志，区分cron未触发、agentTurn失败、脚本失败、HTTP失败或GitHub未创建run。

## 二、根因分层

1. **报告未发送的直接原因已确认**：早报补跑在11:08发生，已超出08:55报告窗口，`enqueue_report_event`按既有设计返回`not_queued/report_window_expired`。这是时效保护，不应通过放宽窗口或跨日补发来掩盖。
2. **为什么只收到一条消息**：本次outbox只有普通新增事件汇总被worker处理并获PushPlus accepted；完整早报没有独立报告outbox事件。
3. **调度侧根因尚未最终定位**：GitHub端没有今日外部`workflow_dispatch`记录。小艺Work/OpenClaw宿主不在本轮可访问工具范围，尚不能核验cron job `5bead22e`、脚本和本地日志。因此当前标记为`EXTERNAL_DISPATCH_NOT_OBSERVED`，不能虚构为“cron已删除”或“已恢复”。

## 三、代码与规则现状

- PR #341及其后续通知修复已进入main；当前主线已有U27 default-off outbox、双重opt-in、CLI显式确认、报告类型窗口、报告幂等入队、PushPlus/QQ邮件/公众号分层fallback。
- `premarket`、`close`、`afterhours`均已包含U27且U27最后运行；14:35独立cron与schedule registry已对齐。
- 本次不改渠道顺序、不改收件人、不改Secret、不改双重opt-in、不放宽静默窗口、不新增第二套调度器。
- 本候选仅补充两项可审计性：U27回执明确输出报告未入队原因；外部watchdog健康审计的docstring与27 slots实际规格一致，并用测试防止回退到旧的“每30分钟/18 slots”描述。

## 四、宿主恢复与验收步骤（待有权访问OpenClaw宿主时执行）

1. 查看OpenClaw cron列表，确认任务 `xiaoyi-astock-external-watchdog-dispatch` / job id `5bead22e`存在、启用、时区Asia/Shanghai、表达式与代码单一源一致（`20,30,50 8-16 * * 1-5`），且delivery为none。
2. 核对 `~/bin/xiaoyi_watchdog_dispatch.sh`存在且可执行；只核对 `~/bin/.gh_pat_dispatch`文件存在及权限为600，不读取或回显内容。
3. 运行只读审计：`python ci/external_watchdog_health.py --days 2`；本地日志与GitHub workflow_dispatch run必须按日期/时间逐条对齐。
4. 若三件套缺失，按 `docs/deployment.md`第十二节及 `docs/self_learning/2026-12-29-e163-third-migration-recovery.md`恢复；恢复后只做一次受控watchdog dispatch，要求同时取得本地`dispatch_http=204`和GitHub run回执。
5. 2026-12-30 14:35自然close组及14:50兜底是下一个关键观察点。验收必须看到：close组含U21/U27、U27生成`close_watch_brief`、报告outbox queued、worker在14:30–14:59窗口内获provider accepted；另由用户确认微信设备实际收到。任何一层缺失都单独记录，不能用上一层替代。

## 五、当前状态

- 报告生成：已执行，成功。
- 普通事件入队：已执行，queued。
- PushPlus provider：已accepted（74条事件汇总）。
- 完整早报报告入队：未发生，窗口已过期。
- 微信设备实际收件：无独立证据，UNKNOWN。
- 14:35 close自然运行：检查时尚未到时点。
- OpenClaw外部cron三件套：本轮未能读取，待宿主访问。
- 生产恢复：未宣称完成。

## 2026-12-31 02:08 +08｜跨日 afterhours 补跑目标日未传入 U27（Run 52809554166）

- **运行证据**：GitHub `scheduled-run.yml` Run `52809554166` / Job `163467477528`，event=`schedule`，checkout SHA `9fe6a31af1b8e01a4d6a39043f0b2ba0d5a210e9`；Job SUCCESS。日志：`EVENT_SCHEDULE=7,27,47 * * * 1-5`、`group=watchdog`、`target_day=2026-12-30`、`phase=premarket`、`catchup_plan=["afterhours"]`。
- **通知边界**：同一回执 `notification_report_type=closing_report`、`notification_report_outbox_status=not_queued`、`notification_report_outbox_reason=report_window_before`；因此该凌晨报告没有入队，不构成provider accepted或微信实收。该Run是GitHub schedule事件，不是外部Work `workflow_dispatch`。
- **实际错误**：Job日志写入 `reports/closing_brief_2026-12-31.md`，但catchup目标日是2026-12-30。源码交叉核验：`ci/run_group.py::catchup_plan`正确选中前一交易日afterhours；`run_units`原先没有target_day参数/传递；`units/u27_display.py::analyze`直接调用`today_str()`，故将系统日期12-31用于目标日12-30的补跑。
- **根因判断**：目标交易日停留在run_group回执/计划层，未传到U27简报生成层；不是14:35 cron未配置，也不是报告窗口门禁失效。窗口门禁正确阻止了凌晨报告入队。
- **修复已合并**：PR #475 将`target_day`从`run_group.main`经`run_units`仅传给U27；U27用目标日生成报告文件、coverage与outbox日期。PR #475 merge commit：`68ead3e1166cf04bbfbf650fca8c91b1b2689bbf`。PR #477 随后在同一主线上合并来源事实日期、完整来源时间和质量状态校验，最终main：`753608fdc3c3e71cee6c0b2055f3227bd3f31823`。
- **验证**：最终main树与PR #477精确HEAD测试树相同（tree `0215ffb51bf6fd44462c0cc979a0fc136baeeb8b`）；全量`unit-tests` 2868 tests / OK，`notification-safety`、`receipt-lineage`、branch freshness均SUCCESS；main push只读audit SUCCESS。
- **仍待生产核验**：下一次自然跨日补跑必须生成与target_day一致的`closing_brief_2026-12-31.md`，并在报告窗口关闭时保持`report_window_before` / `not_queued`。OpenClaw外部cron/脚本/PAT仍不可访问；设备实收仍UNKNOWN。未改cron、调度、窗口、Secret、Runner或真实通知配置。
