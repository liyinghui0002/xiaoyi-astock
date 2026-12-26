# U27默认关闭通知outbox与并发安全｜2026-12-27

## 功能边界

- U27只从公开pool的当日新鲜候选/推荐和U18非回放盘中异动构建事件；显式排除U08私有持仓。
- U27Display只尝试写公开事件outbox，不在业务单元内发送。默认必须同时满足U27_NOTIFICATIONS_ENABLED=true和U27_NOTIFICATIONS_APPROVED=true才会入队。
- 独立worker仅由人工命令触发；本次增加额外CLI门槛--confirm-external-delivery。未带该参数时，即使进程环境意外存在opt-in值，也强制关闭发送。
- 真正渠道发送还需渠道凭据；微信公众平台额外要求WECHAT_OFFICIAL_ENABLED=1和AppID/Secret/OpenID/Template ID。此次未读取、创建或修改任何Secret/凭据/通知开关。
- worker还要求市场通知窗口明确为True；UNKNOWN/窗口关闭时延期，不外发。
- 服务商accepted只代表API/SMTP接受请求，不等于手机/收件箱实际delivered；receipt状态分为accepted/failed/unknown/not_configured。

## 并发与去重

- enqueue专用内核advisory lock覆盖已入队event_key扫描、过滤、message_id计算与O_EXCL创建整个临界区，防止重叠批次TOCTOU重复入队。
- worker使用独立非阻塞flock；释放时只解锁/关闭fd、不unlink共享锁文件；进程异常退出由内核释放锁。
- 多进程回归验证持锁时子进程返回BUSY，释放后可重新获取。
- 前日/日期无效消息标记stale，不在新交易日重发；中断中的sending状态记unknown并推进fallback，不重复同一渠道。

## 工作流与安全

- U27专项workflow只在PR(main)和手动workflow_dispatch运行mock测试；不push自动触发，不含schedule，不执行ci/process_notifications.py。
- 所有provider在测试中mock；工作流显式设置两个opt-in为false。
- 本次不配置QQ SMTP、PushPlus、微信公众号凭据，不触发真实网络发送，不改收件人范围或生产通知策略。
- 不改生产Cron、Secret、Runner权限、真实通知开关、U08私有数据、策略阈值或交易行为。
- 真实渠道送达、设备通知、自然盘中触发和生产worker运行仍未验证。


## Validation repair note

- Initial combined-PR test run exposed a test-fixture NameError because the new CLI guard tests used os.environ without importing os at module scope. Added the explicit module import; no production notification code or provider behavior changed. Exact final HEAD CI must re-run before merge.
