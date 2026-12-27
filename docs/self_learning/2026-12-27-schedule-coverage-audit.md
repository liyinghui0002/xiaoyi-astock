# 2026-12-27｜调度覆盖只读审计（中央调控观测层第一块）

## 任务介绍

12-27 复核发现两类调度问题：① 周末 `global_collect` 应触发却没有 Run（GitHub schedule 丢失）；② 12-25 同一天 afterhours/close/daily/weekly 既直接运行又被 watchdog catchup 再跑一次（重复执行）。此前只有“事后人工看日志”，缺少可重复、可回归的**应触发 vs 实际回执**审计。

本轮新增 `ci/schedule_coverage_audit.py`（规则 `SCHEDULE_COVERAGE_AUDIT_001`），把“触发审计”做成可调用、可测试的只读观测工具。

## 设计

- 输入：`runtime-data` 的 `data/logs/ci_*.json` 持久化回执 + `ci/schedule_registry.py` 的声明式分组 + `core/calendar.py` 交易所日历。
- 输出（按北京自然日）：
  - `expected_groups`：交易日模板（premarket/auction/intraday/daily/prelayout/close/afterhours，周五加 weekly，1 日加 monthly）；休市日只有 global_collect；日历未知时标 `certainty=unknown`，不伪装成休市。
  - 每组 `state`：`ok`（直接终态成功/partial/skipped 或被 watchdog catchup 覆盖）、`incomplete`（只有 failed/error/not_implemented）、`missing`（无回执）。
  - `duplicates`：同组同日直接终态成功 >1，或“直接成功 + watchdog catchup”同时发生。
  - `unexpected`：非预期分组在当日出现（例如休市日跑 business group）。
  - `schedule_missed`：仅报告标签，不是生产门禁。
- 边界：不调用 GitHub API、不写 runtime-data、不改 cron/阈值/Secret/通知/U08；只读回执。

## 真实回执复核结果（runtime-data `4cd9959a`）

- 2026-12-25（交易日）：全部预期组 direct 覆盖；但 `afterhours`、`close`、`daily`、`weekly` 均被 watchdog catchup 再次执行 → 审计标记 4 组重复（对应 E-54/组级幂等之前的重复执行）。
- 2026-12-26（休市）：`global_collect` ok。
- 2026-12-27（休市）：`global_collect` **missing** → `schedule_missed=true`（与当日 Actions 无 scheduled-run 一致）。
- 说明：审计只证明“持久化回执里有没有”，不证明平台调度是否触发；无回执可能来自未触发、未持久化或日志未快照，需结合 Actions Run 复核。

## 回执更新（runtime-data `68e1c2c2`，12-27 11:44 +08）

- 新增回执 `ci_global_collect_20261227_114448_564866_52052363091.json`：`group=global_collect`、`status=done`、`u15_global_review=partial`，开始时间 11:44:48（比 08:00 计划时点晚约 3h44m）。
- 该文件名带额外后缀（`_564866_52052363091`）；审计正则已放宽为允许后缀，否则真实补跑回执会被误判为 missing。
- 结论更新：12-27 不再是 `schedule_missed`，而是 **late**（计划 08:00、实际 11:44）；属于“平台 schedule 丢失后人工/延迟补跑”，需在时点偏差字段中单列 `late`，不能当作按时运行。

## 调用与 CI

- CLI：`python3 ci/schedule_coverage_audit.py --logs-dir <runtime-data/data/logs> [--date YYYY-MM-DD] [--json]`
- 回归：`tests/test_schedule_coverage_audit.py`（12 项：周末缺失、直接成功、交易日缺失、重复、watchdog 覆盖、catchup+直接重复、failed 仅 incomplete、test 模式忽略、unexpected、日历未知、坏 JSON 跳过、Markdown 边界）。
- 自动运行：`.github/workflows/schedule-coverage-audit.yml`，main push 精确路径触发，只读拉取 runtime-data 并上传 `schedule-coverage-audit.json/.md` artifact。

## 自我学习（可复用规则）

1. 调度问题先分层：平台未触发 / 未持久化 / 业务失败 / 重复执行；只用持久化回执下结论时必须写明“未证明平台触发”。
2. “预期分组”必须从声明式注册表和交易日历派生，禁止在审计脚本里另写一份硬编码 cron 清单。
3. 日历未知（None）不得当作休市；输出 `certainty=unknown` 并保留待确认。
4. 审计/观测工具只读、只报告，不得成为单元运行门禁或自动改调度。
5. 任何 workflow 的 `paths` 过滤器都要与真实文件名逐字一致（E-156），新增 workflow 同时补回归测试。
6. 对“直接成功 + watchdog catchup”要显式判重复，否则重复执行会被绿色回执掩盖。

## 下一步（不阻塞其他 READY 任务）

- 用本审计结果驱动“周度自学习报告”：新增 E、复发 top、未闭合清单、schedule_missed/duplicate 统计。
- G2/G3 摘要与 STATUS 单一来源可复用本工具的 `expected_groups` 口径，避免两套“预期”定义。
- 生产边界不变：未改 cron、Secret、Runner 权限、真实通知、策略阈值或 U08 私有数据。

## 闭环回执（2026-12-27 12:05）

- PR #180 合并：main `3cec4afb888aba4db443a3a64bb2819cb12e654f`；PR 精确 HEAD `63bec70474a5f6f91ae0d420e6da17bcf969a6cf`，CI `unit-tests` SUCCESS，549 tests。
- 合并后自动运行：Run `52054251198` / Job `160952207098` SUCCESS；Artifact `17953093226` 实测 `dates_with_missing=0`、`duplicate_groups=4`，12-27 global_collect 判 ok（late 补跑）。
- 通道教训：单一客户端通道 401/404 不等于无权限（fingerprint `client_channel_false_negative`）；改用授权通道后读写均成功。凭据不写入仓库/日志/文档。
