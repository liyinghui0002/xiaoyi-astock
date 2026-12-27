# 通知通道历史成功路径恢复与分层验收

日期：2026-12-28（Asia/Shanghai）
规则ID：NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001
关联规则：HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001、RULE_TO_CALLSITE_CLOSURE_001

## 1. 事件结论

用户确认于2026-12-28 04:50:55在微信收到标题为“A股系统微信推送通道复测”的测试消息。该消息通过此前历史成功的Gmail邮件→PushPlus邮件触发→微信路线发送；本次使用原有历史收件目标，没有在学习档案中记录该目标地址，也没有包含股票、持仓或账户信息。

本次已验证：历史邮件触发路线端到端到达微信设备。

本次未验证：当前U27 worker是否会走这条邮件触发路线；GitHub Actions直连PushPlus HTTP API是否已配置；U27生产双重opt-in、自动定时推送是否启用；下一交易日的自然调度与业务简报自动送达。

## 2. 排查纠偏与根因

此前至少存在两类不同的失败证据，不能合并为“PushPlus坏了”：

1. 公开Runner历史烟测Run 52118107353 / Job 161156358415的发送环境没有PushPlus/SMTP通道变量，输出channels=none、no_notification_channel_configured。这是执行环境/Secret作用域缺失，发送请求未发生，不是服务商拒绝。
2. 当前业务主仓直连PushPlus API测试Run 52153037394报告PUSHPLUS_TOKEN_NOT_CONFIGURED_IN_XIAOYI_REPO。它只说明该仓库自己的Secret作用域未配置/不可见；不会自动读取其他仓库的私有Secret，也不能证明邮件触发路线失效。

历史成功路径是另一条独立路线：Gmail发送邮件到已配置的PushPlus邮件触发目标，再由PushPlus投递微信。本次恢复动作是从历史已发送邮件找回该路线，复用同一目标发送单条固定测试消息，回读Gmail已发送邮件，并由用户确认微信实际收到。

## 3. 必须区分的四层证据

| 层级 | 证据 | 能证明什么 | 不能证明什么 |
|---|---|---|---|
| 调用/执行尝试 | worker或脚本启动、请求构造 | 已尝试调用 | 服务商收到请求 |
| 邮件发送/回读 | Gmail已发送记录与邮件内容回读 | 邮件进入发件记录 | 邮件触发器已投递微信 |
| 服务商接受 | PushPlus/API明确accepted回执 | 服务商接受请求 | 手机微信最终显示 |
| 设备送达 | 用户确认微信实际收到，或可信设备送达回执 | 本次路线端到端送达 | U27自动化和未来每次发送稳定 |

不得把“无Secret”写成服务商拒绝；不得把邮件Sent/API accepted写成设备delivered。

## 4. 恢复标准流程

1. 检索历史聊天、已发送邮件、成功日志、错误档案和旧实现，重建实际成功路线；不从脱敏凭据猜测或重构Secret。
2. 将SMTP邮件、邮件触发PushPlus、PushPlus HTTP API、微信公众号API视为不同渠道，逐项核对入口、仓库/Runner、Secret作用域、目标与回执。
3. 对无凭据环境，标记BLOCKED_ENVIRONMENT或NO_PROVIDER_REQUEST，不得继续把请求发往错误环境。
4. 优先复用用户已确认成功的路线和原目标；单次发送固定、无敏感数据的测试消息。没有新授权或必要性时不重复发送。
5. 回读发送端记录，并取得终端实际收件确认；证据缺失则保留对应层级状态。
6. 真实通道复测成功后，继续独立核查业务worker与定时调度接线；不因测试成功自动打开生产开关。

## 5. 安全与运行边界

- 不把私有Secret复制到公开仓库/Runner；不在聊天、文档、日志或commit中保存token、邮件触发地址或完整凭据。
- 不因路线复测而更改U27双重opt-in、CLI显式确认、渠道Secret、收件人、workflow/cron、Runner权限或外部触发器。
- U27当前default-off状态保持；本次未执行U27 worker，未改生产配置、未创建新定时任务、未读取U08持仓。
- 邮件触发路线可用不代表U27 worker已集成该路线；两者须分别验收。

## 6. 本次回执与状态

- 历史Gmail测试邮件：已发送并回读。
- 退信检索：未发现对应退信记录（只作辅助证据）。
- 微信设备：用户明确确认收到，时间为2026-12-28 04:50:55。
- 端到端路线状态：VERIFIED_FOR_THIS_TEST。
- U27自动worker/生产定时推送：NOT_VERIFIED，default-off保持。
- 未公开历史邮件触发地址或任何凭据。

## 7. 防复发接入

- 权威工作规则：AGENTS.md中的NOTIFICATION_ROUTE_LAYER_DIAGNOSIS_001。
- 启动自检：docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md同ID章节。
- 程序入口：ci/xiaoyi_full_mode_preflight.py的required markers。
- 回归：tests/test_xiaoyi_full_mode_preflight.py验证标记缺失即失败。
- 本档案是流程规则，不更改U27发送逻辑；未来如要把Gmail邮件触发纳入U27，需要单独设计worker adapter、凭据管理、幂等/回执和mock/集成测试，再走生产授权。
