# 外部闹钟兜底 Runbook（外部触发器重部署手册）

**建立依据**：E-163（2026-12-28 首建）、E-166（2026-12-31 断崖复发 + 兜底随实例重置丢失）。
**用途**：GitHub Actions 平台 schedule 事件存在整仓投递丢失风险（`scheduler_platform_delivery_loss`），且 watchdog 兜底 cron 与业务 cron 同走 schedule 通道、无法免疫。本 runbook 让任意新的小艺Work实例在发现兜底缺失或平台断崖时，5 分钟内重建外部触发器。
**Owner 授权边界**：外部触发器须 Owner 单独授权（E-163/E-166 两轮均已授权建立）；dispatch 仅使用 group=watchdog / mode=normal，watchdog 自带幂等去重与补跑窗口，重复触发无害。

## 一、兜底时点表（Asia/Shanghai，交易日）

| 时点 | 目的 | 说明 |
|---|---|---|
| 11:36 | 补 11:35 盘中 | 若调度器正常则 watchdog 直接 skip |
| 13:06 | 补 13:05 盘中 | 同上 |
| 13:36 | 补 13:35 盘中 | 同上 |
| 14:06 | 补 14:05 盘中 | 同上 |
| 14:37 | 补 14:35 尾盘 | close_watch 推送窗口 14:30–14:59，兜底在窗口内 |
| 15:12 | 补 15:10 盘后 | closing 推送窗口 15:05–15:30，兜底在窗口内 |

另建议（可选）：08:45 兜底位补 08:40 早盘（morning 窗口 08:30–08:55 内）；09:25 兜底位补 09:20 集合竞价（auction 补跑窗口 09:20–09:40）。
过窗即不补：auction 出窗不补（u17 按设计 skip）；早报过窗需 Owner 豁免一次性补发（见 `ops/u27-report-resend-*` 先例）。

## 二、重部署步骤（新实例）

1. **凭证**：Owner 在会话中提供 GitHub PAT（建议细粒度、仅 Contents/Actions 权限）。实例侧写入受保护本地文件（如 `/tmp/.gh_pat`，`umask 077`），不回显、不写仓库/日志/提交。凭证已暴露于聊天时应撤销轮换（手册 3.6）。
2. **自检**：`curl -s -H "Authorization: Bearer $(cat /tmp/.gh_pat)" https://api.github.com/user` 只输出 login 字段确认有效（单通道 401/404 不作结论，换通道复核，见 `client_channel_false_negative`）。
3. **建兜底任务**：用实例的定时任务能力（如 OpenClaw cron）建上表时点的一次性任务（`at` 型，跑完即删）。每个任务执行：
   - 查询最近运行：`GET /repos/liyinghui0002/xiaoyi-astock/actions/workflows/462675744/runs?per_page=5`
   - 若存在 in_progress/queued 的 xiaoyi-scheduled-run → 不重复触发，汇报等待（concurrency group `xiaoyi-runtime` 会排队）。
   - 否则 dispatch：`POST /repos/liyinghui0002/xiaoyi-astock/actions/workflows/462675744/dispatches`，body `{"ref":"main","inputs":{"group":"watchdog","mode":"normal","force":"false","target_day":""}}`，期望 204。
4. **汇报**：每个时点向 Owner 发一条简短中文汇报（时间、是否触发、Run 编号）。

## 三、兜底存在性自检（防单点）

- 每交易日 08:35 前，当前活跃实例应确认：兜底任务已存在（列 cron 任务）；若不存在且无前手实例记录，立即按第二节重建并向 Owner 告警一次。
- 实例重置会丢会话级任务；本 runbook 是唯一持久载体，随仓库 main 分发。

## 四、报告过窗的一次性豁免补发（先例）

早报（08:30–08:55）/尾盘（14:30–14:59）/收盘复盘（15:05–15:30）过窗后不自动外发；如 Owner 明确要求补发，按 `ops/u27-report-resend-20261230`（12-30 首例）与 `ops/u27-report-resend-20261231`（12-31 复用）模式建一次性分支 workflow：校验报告内容关键词 → `U27_REPORT_WINDOW_EXEMPT=true` → `process_outbox(window_check=lambda: True)` → PushPlus accepted 后回执持久化 main。该豁免仅提升时间窗层，双重 opt-in（vars）与 provider 门禁保持强制。

## 五、边界

- dispatch 只用 watchdog；不直接 dispatch 业务组（除非 Owner 指定）。
- 不改生产 Cron、Secret、Runner、收件人、通知开关、策略阈值或 U08 私有数据。
- provider accepted ≠ 设备实收；实收以用户确认或设备回执为准（证据分级见 `docs/self_learning/fingerprints.md`）。
