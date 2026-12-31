# E-170｜U27 target_day安全runtime-data回执（2026-12-31）

## 现场事实

自然schedule Run `52865694560`（2026-12-31 07:53 +08）触发watchdog catchup，U27生成`reports/closing_brief_2026-12-30.md`，coverage.day为`2026-12-30`。runtime-data组回执`data/logs/ci_watchdog_20261231_075328_178415_52865694560.json`却没有`target_day`。报告文件名和coverage只能说明输出归属，不能证明组调度参数已被持久化。

## 根因与修复

`ci/run_group.py`原始组摘要已有`target_day`，但`ci/snapshot.py::_sanitize_ci_receipt`的安全白名单丢弃该字段。清洁主线候选增加：

- `_safe_ci_date`：严格接受规范`YYYY-MM-DD`，非法/缺失返回null。
- `_sanitize_ci_receipt`：仅把已验证的`target_day`加入安全组回执。
- `tests/test_snapshot_receipt_retention.py`：stage路径验证最终JSON保留合法日期，并拒绝非法/缺失日期。
- AGENTS、自检规则和preflight标记：确保规则在启动检查入口可见，并有负向回归测试。

## 安全与验证边界

不改变run_group日期计算、U27报告生成、通知窗口、cron、Secret、Runner、收件人或交易逻辑；不写生产runtime-data、不dispatch/rerun。旧PR #476的历史2882 tests结果来自旧main，不能代表当前主线。

## 后续验收

1. 对清洁分支最终精确HEAD运行U28/Core、preflight、fingerprint和freshness CI。
2. 合并后等待下一次自然watchdog运行。
3. 回读runtime-data组回执，确认target_day直接存在且严格合法。
4. 将target_day与U27 coverage.day、报告文件名、outbox日期逐层对账。
5. provider accepted与设备实收继续独立验收。

