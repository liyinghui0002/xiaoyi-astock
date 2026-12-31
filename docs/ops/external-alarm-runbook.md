# 外部闹钟兜底 Runbook（外部触发器重部署手册）

**建立依据**：E-163（2026-12-28 首建）、E-166（2026-12-31 断崖复发 + 兜底随实例重置丢失）。
**用途**：GitHub Actions schedule 事件存在整仓投递丢失风险，且 GitHub 内部 watchdog 与业务 schedule 同通道，不能免疫平台级投递故障。本手册用于核对和恢复独立于 GitHub schedule 的小艺Work外部触发器。
**持久触发器规格**：小艺Work cron `20,30,50 8-16 * * 1-5`（Asia/Shanghai，每工作日27个槽位），任务名 `xiaoyi-astock-external-watchdog-dispatch`，调用 `~/bin/xiaoyi_watchdog_dispatch.sh`，只 dispatch `group=watchdog / mode=normal`。
**Owner 授权边界**：触发器重建、真实 dispatch、生产cron修改均按已有Owner授权执行；本手册不授予新的凭据、收件人、通知开关或生产权限。

## 一、持久触发器与当日恢复位

### 1. 持久触发器（不可用一次性任务替代）

| 项目 | 规格 |
|---|---|
| cron | `20,30,50 8-16 * * 1-5` Asia/Shanghai |
| 槽位 | 每工作日 27 个：08:20/08:30/08:50 … 16:20/16:30/16:50 |
| job name | `xiaoyi-astock-external-watchdog-dispatch` |
| 执行脚本 | `~/bin/xiaoyi_watchdog_dispatch.sh` |
| 目标 | `scheduled-run.yml`，group=watchdog，mode=normal |
| 日志 | `~/bin/dispatch.log`，每次写入 UTC 时间与 `dispatch_http=CODE`，不得包含token |

### 2. 当日临时恢复位（不是持久触发器）

以下一次性时点只用于实例重建后、当日剩余交易时段的临时补位；创建它们不代表27槽位持久cron已恢复，不能替代上表的长期任务。

| 时点 | 目的 | 说明 |
|---|---|---|
| 11:36 | 补 11:35 盘中 | 若调度器正常则 watchdog 直接 skip |
| 13:06 | 补 13:05 盘中 | 同上 |
| 13:36 | 补 13:35 盘中 | 同上 |
| 14:06 | 补 14:05 盘中 | 同上 |
| 14:37 | 补 14:35 尾盘 | close_watch 推送窗口 14:30–14:59，兜底在窗口内 |
| 15:12 | 补 15:10 盘后 | closing 推送窗口 15:05–15:30，兜底在窗口内 |

另建议（可选）：08:45 兜底位补 08:40 早盘；09:25 兜底位补 09:20 集合竞价。过窗即不补：auction 出窗不补（u17 按设计 skip）；早报过窗需 Owner 豁免一次性补发（见 `ops/u27-report-resend-*` 先例）。

## 二、重部署步骤（新实例）

1. **凭据安全**：绝不要求Owner在聊天中粘贴PAT，也不得把凭据放入工具参数、命令行历史、仓库、日志或提交。Owner必须在小艺Work宿主的受保护凭据入口直接配置；如没有安全输入/Secret Store能力，则暂停该项，不得索取聊天凭据。已有授权凭据应存于 `~/bin/.gh_pat_dispatch`（权限600，父目录仅Owner可读写），不得使用会随实例清理的 `/tmp` 路径。不得读取、回显或写入凭据内容。
2. **脚本核对**：确认 `~/bin/xiaoyi_watchdog_dispatch.sh` 存在且可执行；脚本从受保护文件读取PAT，调用GitHub API，日志只记录时间和HTTP状态码。缺失时按受控部署方式重建，不把token嵌入脚本。
3. **持久cron重建**：用实例的持久定时任务能力创建命名任务 `xiaoyi-astock-external-watchdog-dispatch`，cron表达式严格采用 `20,30,50 8-16 * * 1-5` Asia/Shanghai；不得只创建第二节的一次性恢复位后就报告持久触发器已恢复。
4. **并发保护**：每次触发先检查 `scheduled-run.yml` 最近运行；若存在 `in_progress/queued` 的同工作流任务，则不重复dispatch，并记录等待。否则只触发watchdog，不直接触发业务组。
5. **验证分层**：配置核对只检查cron任务名/表达式、脚本存在性/可执行性、凭据文件权限元数据，不读取凭据内容。若Owner已单独授权进行连通性验证，dispatch HTTP 204只代表平台接受请求；还必须回读新Run编号、事件类型、Job结论，并等待下一自然槽位的本地dispatch.log与GitHub Run双回执。
6. **汇报**：分别报告持久cron是否存在、脚本是否存在、凭据文件权限是否符合、dispatch是否接受、GitHub Run是否完成、下一自然槽位双回执是否一致。不得把其中任一项代替其他层。

## 三、兜底存在性自检（防单点）

- 每交易日08:35前，当前活跃实例应确认持久cron任务存在、表达式正确、脚本可执行、凭据文件权限符合要求；只核对凭据文件元数据，不读取内容。
- **自动化状态说明**：该08:35存在性核对目前是runbook规定的运维检查项；除非另有独立自动执行回执，不得宣称已部署自动自检或自动告警。当前连接器无法读取小艺Work宿主cron列表/本地文件，聊天内不能替代宿主核验。
- 若发现任务缺失，按第二节恢复持久cron；若无安全凭据入口，不索取PAT，报告阻塞并保留其余可执行事项。
- 实例重置会丢会话级任务；本runbook随仓库分发，但文档存在不等于宿主任务存在。

## 四、报告过窗的一次性豁免补发（先例）

早报（08:30–08:55）/尾盘（14:30–14:59）/收盘复盘（15:05–15:30）过窗后不自动外发；如Owner明确要求补发，按 `ops/u27-report-resend-20261230` 与 `ops/u27-report-resend-20261231` 模式建一次性分支workflow：校验报告内容关键词 → `U27_REPORT_WINDOW_EXEMPT=true` → `process_outbox(window_check=lambda: True)` → PushPlus accepted后回执持久化main。该豁免仅提升时间窗层，双重opt-in（vars）与provider门禁保持强制。

## 五、边界

- dispatch只用watchdog；不直接dispatch业务组（除非Owner另有明确授权）。
- 不改收件人、通知开关、Secret、Runner权限、策略阈值或U08私有数据。
- provider accepted ≠ 设备实收；实收以用户确认或可信设备回执为准（证据分级见 `docs/self_learning/fingerprints.md`）。
