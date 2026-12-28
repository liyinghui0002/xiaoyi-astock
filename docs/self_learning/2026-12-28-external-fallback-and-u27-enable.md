# 2026-12-28 外部兜底触发器与 U27 通知开关落地（E-163）

## 1. 背景（承接 PR #240 的根因报告）

PR #240 已查明三重根因：
1. 单元无法启动：GitHub Actions `schedule` 事件自 2026-12-26 起整仓断崖丢失（非单元代码问题），watchdog 兜底 cron 同走 schedule 通道，无法免疫整仓级投递丢失。
2. 私人仓额度耗尽（`ai-cloud-workstation` 最后成功 Run 2026-12-15；Free 额度自然月重置为 2027-01-01）。
3. 微信无通知：U27 三重阻断——未被叫醒、仓库 vars 为空（双重 opt-in 未开）、仓库 secrets 为空（渠道凭证未配）。

用户在本轮明确指示："先处理启动项和微信渠道的通知，再继续 1-3 项的决定"，并授权本轮同步更新上传处理过程。

## 2. 本轮已执行（经 Owner 授权）

### 2.1 外部兜底触发器（治"没叫醒"）
- 在小艺Work侧创建交易时段定时任务（OpenClaw cron）：`20,50 8-15 * * 1-5`（Asia/Shanghai），isolated agentTurn 执行 `~/bin/xiaoyi_watchdog_dispatch.sh`。
- 脚本读取受保护本地文件中的 GitHub PAT，调用 GitHub API `workflow_dispatch`：`scheduled-run.yml`，`group=watchdog`，`mode=normal`。
- 手动验证：dispatch 返回 HTTP 204。
- 说明：watchdog 自身幂等（按当日回执补跑，无缺失秒退），外部触发不产生重复业务执行；该定时任务独立于 GitHub schedule 通道。

### 2.2 U27 通知双重 opt-in（治"vars 阻断"）
- 通过 GitHub API 创建仓库 variables（此前 total_count=0）：
  - `U27_NOTIFICATIONS_ENABLED=true`
  - `U27_NOTIFICATIONS_APPROVED=true`
- 回读确认 total_count=2。

### 2.3 仍未完成（需 Owner 操作）
- 仓库 secrets 仍为空（total_count=0）。U27 worker 渠道顺序 QQ SMTP → PushPlus → WeChat Official；任一渠道 `accepted` 即停止。渠道凭证（如 `PUSHPLUS_TOKEN` 或 SMTP 凭证）须由 Owner 在 GitHub 网页端 Settings → Secrets and variables → Actions 添加，切勿在聊天中传明文。
- 在 secrets 配置前，通知 worker 仍会 `not_configured`，真实微信送达未验证。

## 3. 本轮同步的文档
- `ERRORS.md`：新增 E-163（主指纹 `scheduler_platform_delivery_loss`）。
- `docs/self_learning/error-fingerprint-map.json`：新增 E-163 条目，inventory 更新为 74 heading blocks / 56 unique E IDs。
- `docs/self_learning/fingerprints.md`：新增 E-163 回填行与候选快照。
- `docs/deployment.md`：新增第十二节 外部兜底触发器。
- `PROGRESS.md`：新增本轮记录。

## 4. 安全边界
- 未删除/移动任何分支；未改生产 cron、Runner 权限、策略阈值、U08 私有数据。
- 凭证未写入仓库、日志或提交；PAT 仅存于小艺Work本地受保护文件。
- U27 真实外发仍需渠道 Secret 配置；本轮未发送真实通知。
- 已暴露于聊天的 PAT 仍建议轮换。

## 5. 待观察
- 外部兜底定时任务的自然时点回执（下一次 20/50 分触发）。
- U27 vars 生效后、配置 secrets 后的真实通知送达回执。
- 私仓额度方案（1-3 项决策）待用户确认。

## 6. 后续进展（同日）

### 6.1 渠道 Secret 已由 Owner 提供并配置
- 经 Owner 提供，已在仓库 Actions secrets 配置 6 项：`SMTPHOST`、`SMTPPORT`、`SMTPUSER`、`SMTPPASS`、`MAILTO`、`PUSHPLUSTOKEN`。回读确认 total_count=6。凭证值未写入仓库/日志/提交。
- workflow 环境映射：QQ SMTP → `SMTPHOST/SMTPPORT/SMTPUSER/SMTPPASS/MAILTO`；PushPlus → `PUSHPLUSTOKEN`。

### 6.2 发现并修复 E-164：U27 vars 未传入单元运行步骤
- 现象：vars 与 secrets 均已配齐，dispatch intraday（Run `52212202760`）后 `U27_NOTIFICATION_RECEIPTS` processed=0、`notification_outbox_status=disabled`，outbox 无消息。
- 根因：`scheduled-run.yml` 只在「处理U27通知outbox」worker 步骤传入 U27 vars，未在「分组运行单元」步骤传入；U27 单元 `enqueue_fresh_events(env=os.environ)` 读不到 vars，永远 default-off。
- 修复：在「分组运行单元」步骤 env 增加 `U27_NOTIFICATIONS_ENABLED`、`U27_NOTIFICATIONS_APPROVED`（来自 vars）；default-off 语义不变。
- 待验证：修复合并到 main 后重新 dispatch intraday，确认 outbox 产生且 worker 送达。

### 6.3 端到端验证通过（E-164 修复合并后）
- PR #241 合并（merge e0ceb37d）；重新 dispatch intraday（Run `52213343253`）SUCCESS。
- `notification_outbox_status=queued`；`U27_NOTIFICATION_RECEIPTS={processed:1, accepted:1}`。
- outbox 回执：`reports/notifications/outbox/d65d5705....json` status=complete / final_status=accepted；attempt channel=`qq_email` accepted（76 events）。
- 渠道顺序 QQ SMTP→PushPlus→WeChat Official，首个 accepted 即停止，本轮走 QQ 邮箱，未尝试 PushPlus/微信。
- 外部兜底 cron 于 10:50 自然触发，dispatch 成功（Run `52212376878` SUCCESS）。
