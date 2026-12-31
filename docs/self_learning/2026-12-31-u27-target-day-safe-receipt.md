# U27 target_day 持久化回执血缘缺口（2026-12-31）

规则 ID：`TARGET_DAY_SAFE_RECEIPT_001`。

## 发现

自然 schedule Run \`52865694560\`（main checkout \`3363e9a9f960e7b4e1515f4ba6511931031b2bd9\`，北京时间 2026-12-31 07:53）执行 \`group=watchdog\`、\`catchup_plan=["afterhours"]\`。U27 实际产出 \`reports/closing_brief_2026-12-30.md\`，coverage.day 为 \`2026-12-30\`，与 08:30 前归属上一交易日的目标日期一致；报告因 \`report_window_before\` 未入队，通知 worker 未接受任何发送。

但 runtime-data 的净化组回执 \`data/logs/ci_watchdog_20261231_075328_178415_52865694560.json\` 只有 group/mode/started_at/phase/trade_day/catchup_plan/receipts 等字段，没有 \`target_day\`。核对发现：

- \`ci/run_group.py\` 的原始组摘要确实构造 \`target_day\`；
- \`ci/snapshot.py::_sanitize_ci_receipt\` 的安全白名单未保留它；
- 因此 runtime-data 只能通过 U27 输出文件名和 coverage.day 间接核对目标日，不能从持久化组回执直接核对参数血缘。

这不是本次报告日期已错；这是“调度目标日 → 持久化组回执”证据链缺项。不得把输出文件名推断伪装成回执字段。

## 规则

1. 非敏感业务日期若用于跨日调度、审计或消费者归属，必须在 runtime-data 安全净化层以严格 \`YYYY-MM-DD\` 格式保留。
2. 缺失或非法日期写 \`null\`，不得猜测、回填系统日或从报告文件名反推。
3. 日期字段不得放宽其他回执白名单；自由文本、URL query、token、绝对路径、U08 私有内容仍必须被剔除。
4. 测试必须覆盖有效日期、非法日期、缺失日期，并经过 \`snapshot._stage\` 验证最终 staged/runtime-data JSON，而非只测内存对象。

## 实现

- \`ci/snapshot.py::_safe_ci_date\`：严格解析 ISO 日期并回写规范值；非法/缺失返回 null。
- \`ci/snapshot.py::_sanitize_ci_receipt\`：将受控 \`target_day\` 纳入 safe group receipt。
- \`tests/test_snapshot_receipt_retention.py\`：验证 stage 后回执保留目标日，并验证非法/缺失日期 fail-closed。
- 本变更只影响 runtime-data 的安全回执可见性，不改变 \`run_group.py\` 日期计算、U27 报告生成、outbox 窗口或任何生产调度/通知设置。

## 验收状态

- 代码/测试树在 PR #476 HEAD `d411a9244f1db5d410b1d725712945e39a82df9` 验证：U28 pre-layout、core/receipt regression、notification-safety 均 `2882 tests / OK`，fingerprint SUCCESS。该 HEAD 的 freshness 仅因 `main` 后续报告提交 `b95c75abedc75000ab5243405978156b27241cea` 而落后 1 个 commit；其后仅追加学习/进度文档，当前分支tip仍是该测试HEAD的文档-only后继，精确SHA以PR #476当前HEAD为准；待与下一次自然报告提交后的main同步并复验freshness。
- 生产自然验证仍需后续 watchdog 回执直接出现 \`target_day\`，并核对 U27 coverage.day、报告文件名和 outbox 日期一致。
- Provider accepted 不等于设备收件；设备收件无可信回执或用户确认时仍为 UNKNOWN。

## 操作恢复记录

- 在更新 \`ci/xiaoyi_full_mode_preflight.py\` 的双位置标记时，第一次使用的切片式字符串拼接偏移错误，短暂生成了缺少标记的候选文件。
- 同一轮立即回读检查发现目标标记数量为 0；未写入 main、未触发生产 workflow、未改 runtime-data 或任何生产设置。
- 从已核验的 main 文件 blob \`d5742bb12fa5ca937e3f74c3f40fa00390e71794\` 恢复候选分支文件，再用精确锚点和出现次数校验分别写入两个标记；最终回读确认 \`TARGET_DAY_SAFE_RECEIPT_001\` 在两个必需标记元组中各出现一次。
- 预防：多位置文本更新先断言锚点数量，再逐次 \`replace\`；写后回读文件长度、标记计数、blob SHA 和精确 HEAD，不使用未经验证的切片偏移。
