# E-163/E-166 调度守卫与外部兜底审计修复（2026-12-31）

## 当前基线与发现

- 基线 main：`77e5ce032acddeb827a26be5d0861b9357988455`。
- Issue #481 的缺陷在当前 main 可复现于源码路径：`ci/schedule_guard.py::_api` 只看 curl 进程退出码，没有独立检查HTTP状态码；GET错误JSON可能被解释为空运行列表，进而误判为没有自然schedule；POST错误也可能被误报为dispatch成功。
- 当前 main 的 `docs/ops/external-alarm-runbook.md` 仍把六个当日一次性恢复位与持久触发器混写，仍要求Owner在会话提供PAT，并使用易丢失的`/tmp`路径；与受保护凭据边界冲突。
- `AGENTS.md`、`README.md`中的外部兜底表达式与`docs/deployment.md`及`ci/external_watchdog_health.py`的27槽位定义不一致。
- 外部日志只含时间与HTTP码，无法区分自然cron与手动触发；槽位重复/缺失只作覆盖异常，不归因具体触发源。

## 增量修复范围

1. 守卫只将`event=schedule`作为自然调度活性证据；仍保留所有活动运行的并发保护。
2. GitHub API调用分开校验curl传输状态、HTTP状态和JSON响应结构：GET必须HTTP 200且`workflow_runs`为list；dispatch必须HTTP 204。任何不确定性均退出，不派发、不报成功。
3. 外部兜底健康审计按精确北京时间27个槽位计算`missing_slots`、`duplicate_slots`和`unexpected_slot_times`；重复不能掩盖缺失。
4. Runbook区分27槽位持久cron与六个当日一次性恢复位；禁止在聊天粘贴PAT；只核对凭据权限元数据，不读取或回显凭据；明确宿主存在性核验尚无自动回执。
5. Runbook报告通知窗口与main当前`core/notifications.py`保持一致：早报08:30–09:40、尾盘14:30–15:10、收盘15:05–16:00。
6. AGENTS/README统一到`20,30,50 8-16 * * 1-5` Asia/Shanghai，并把新守卫测试、学习文档接入pre-layout CI路径过滤。

## 回归覆盖

- GET 403/500、传输失败、畸形JSON、缺失workflow_runs、非法run条目/时间戳均fail-closed且不dispatch。
- POST 403/500不输出accepted；HTTP 204只报告平台已受理。
- 自然schedule与workflow_dispatch分别识别；精确槽位缺失/重复/窗口外时点有反例测试。
- Runbook不得要求聊天提供PAT、不得使用`/tmp/.gh_pat`，并与通知窗口实现保持一致。

## 生产证据边界

- 2026-12-31 Run `52941413498`：event=`schedule`，created/started=`2026-12-31T09:40:20Z`（北京时间17:40:20），对应`25 2 * * 1-5`的prelayout槽位迟到；日志显示group=`prelayout`、状态`skipped`、原因是同一(group, trade_date, mode)已有完整终态回执；U27 outbox为`deferred=1`。这是自然schedule迟到与幂等跳过的证据，不是尾盘报告新生成或推送成功的证据。
- PR #489已将U27用户版展示清理合入main（merge `6fc32d3d877e9be00640176ef931c3c006766c7d`）。上述17:40 Run未执行close组/U27尾盘报告，故新版尾盘展示的生产自然验收仍待下一次自然close报告。
- 小艺Work宿主cron列表、脚本和凭据文件当前连接器不可读；27槽位持久cron的实际部署状态仍UNKNOWN。代码/文档/CI不能替代宿主存在性与自然双回执。
- provider accepted不等于设备实收；不执行人工dispatch、真实补发、生产cron/Secret/通知配置修改。

## 状态

- **代码/测试/运维文档：已合并 main**。PR #490 merge commit：`49934a57949d9297d5ee358dc4b243e524f8ab24`；PR HEAD：`6a462654825bcceacb0609b64f1f3d9219c093cf`。
- **精确HEAD CI：通过**。U28 pre-layout Run `52943987010` SUCCESS（Job `163916927665`）；U27 notification safety Run `52943987029` SUCCESS；branch freshness Run `52944300691` SUCCESS。
- **生产/宿主验收：仍待验证**。小艺Work宿主cron/脚本/凭据元数据不可读，27槽位持久cron状态UNKNOWN；下一自然槽位本地dispatch.log与GitHub Run双回执、下一次自然U27 close报告、设备实收均需分别验收。
- 本次合并没有执行生产dispatch、真实补发、生产cron/Secret/通知配置修改，也未修改runtime-data、报告outbox或交易逻辑。provider accepted不等于设备实收。
