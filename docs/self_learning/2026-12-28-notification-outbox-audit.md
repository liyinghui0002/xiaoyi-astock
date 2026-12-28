# 2026-12-28｜U27 通知 outbox 只读审计（阶段5 第3项）

## 背景
U27 通知已开启；今日 outbox 4 条（3 accepted、1 queued 17:42 窗口外 defer），只能逐文件读 → 缺回执概览入口。

## 实现
- `ci/notification_outbox_audit.py`（只读）：按 day 汇总 messages / by_status / by_final_status / 通道 attempts 分布 / queued 列表 + 最老 queued 等待时长（相对 `--now`）。
- **只输出元数据，不输出 content**（测试断言 SECRET BODY 不出现）。
- 不发送、不改回执、不联网（静态断言无 urllib/requests/smtplib/subprocess）。
- 6 tests；真实数据实测 4 条 → 3 accepted + 1 queued(age 4.6h)。

## 教训
- 审计工具输出必须"最小字段"，outbox 含通知正文，绝不能整包 dump。
- 等待时长用 --now 注入，测试可确定性断言（避免 datetime.now 抖动）。
