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



## 2026-12-30 16:43 +08｜14:35 close / 14:50 external fallback 后验回读

**回读基线**：main `6b8f23fb058927af57df39379ad5ca1b2b650e60`；runtime-data `087667a307c370ab1aea4321f37ffbdadd5bb140`；仅使用GitHub公开Actions与runtime-data公开输出，不访问OpenClaw宿主。

### 1. 14:35自然close组

- 重新读取 `scheduled-run.yml` 的最近100条schedule事件；12月30日实际存在的 `xiaoyi-scheduled-run` schedule Run 只有：
  - Run `52667749208`：11:03:11 +08，`EVENT_SCHEDULE=40 0 * * 1-5`；
  - Run `52700763887`：15:11:04 +08，`EVENT_SCHEDULE=40 0 * * 1-5`；
  - Run `52706990481`：15:55:01 +08，`EVENT_SCHEDULE=20 1 * * 1-5`；
  - Run `52711605912`：16:26:09 +08，`EVENT_SCHEDULE=35 1,2,3,5 * * 1-5`。
- 未发现12月30日 `EVENT_SCHEDULE=35 6 * * 1-5`（14:35 close）对应的 `scheduled-run` 事件。其他schedule工作流（如market-calendar-watch）不算close组回执。
- 16:26 Run `52711605912` / Job `163134965922` SUCCESS，但其EVENT_SCHEDULE是09:35/10:35/11:35/13:35盘中组合，不是14:35 close。该Job通知worker汇总为 `processed=0, accepted=0, deferred=1, stale=0`；日志中的 `notification_report_type=null`、`notification_report_outbox_status=null`，不能当作close报告入队或发送。
- runtime-data最新commit `087667a307c370ab1aea4321f37ffbdadd5bb140`（snapshot Run `52711605912`）；U27 display最新 `published_at=2026-12-30 16:29:15`、`brief_file=reports/daily_brief_2026-12-30.md`。它不是 `close_watch_brief`，不能替代14:35 close回执。

### 2. 外部14:50 watchdog dispatch

- 重新读取 `event=workflow_dispatch` 最近100条（当前共35条，已覆盖全部返回结果）：最新仍为Run `52471844642`，时间 `2026-12-29T07:20:03Z`（15:20:03 +08）。
- 未发现2026-12-30任何 `scheduled-run.yml` workflow_dispatch运行；因此14:50外部dispatch仍是 `EXTERNAL_DISPATCH_NOT_OBSERVED`。
- 未读取OpenClaw cron job `5bead22e`、`~/bin/xiaoyi_watchdog_dispatch.sh`、`~/bin/dispatch.log`或PAT文件元数据；本轮没有外部宿主访问能力，不推断cron已删除/已触发，也不读取或要求PAT明文。

### 3. 当前分层结论与边界

- 14:35 close自然运行：未观察到。
- 14:50外部dispatch：未观察到。
- 16:26盘中组合自然Run：已执行、GitHub Job SUCCESS；但不是close组。
- 16:29 U27 display：已发布daily_brief；不等于close_watch_brief，也不证明报告outbox queued。
- Provider accepted / device receipt：本轮无新设备送达证据，仍UNKNOWN。
- 根因仍需在OpenClaw宿主侧区分cron触发、agentTurn、脚本、HTTP与GitHub dispatch各层；未授权/未访问的宿主项保留UNKNOWN。
- 未修改production cron、workflow schedule、Runner权限、Secret、recipient/opt-in、静默窗口、真实通知或交易阈值；不新增第二调度器。

### 4. 配置层交叉核验（区分“未配置”与“触发未观察到”）

- GitHub workflow API显示 `scheduled-run.yml` 状态为 `active`（workflow id `462675744`）。
- 当前YAML仍配置14:35 `35 6 * * 1-5`、15:45 watchdog `45 7 * * 1-5`、每小时 `7,27,47 * * * 1-5` 三组schedule；`ci/schedule_registry.py` 分别映射为 `close`、`watchdog`、`watchdog`。
- 12月30日最近100条schedule事件中，`scheduled-run.yml` 仅见11:03、15:11、15:55、16:26四次自然运行；没有14:35 close、15:45 watchdog或当日每小时watchdog事件。Schedule配置和映射存在，缺的是对应触发回执。
- 这把故障范围缩小到GitHub schedule事件未触发/未送达（或被平台延迟/丢弃）与外部watchdog未触发/未dispatch两层；没有宿主cron日志，不能判定OpenClaw本地cron根因，也不能将其归因于workflow未启用。
