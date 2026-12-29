# 2026-12-29｜U28 窗口判定疑点归因 + runtime-data restore 冷启动根因与修复

> 只读排查 + 一处防御性修复（`ci/snapshot.py`）。未触发生产运行；未改 cron/阈值/Secret/通知/交易。
> 基线：main `7856952d`；runtime-data 快照（2026-12-29 02:23Z 前后）。

## 1. U28 重审计未达标归因（2026-12-28 数据）

复跑 `scripts/audit_u28_runtime_db.py`（`audit-request.json`，expected_date=2026-12-28）：

`ready_for_t1 = false`，checks：

| 检查 | 结果 | 说明 |
|---|---|---|
| sqlite_integrity_ok / normal_mode / run_success / same_day_fact_date / receipt_is_same_day | ✅ | — |
| broad_snapshot_rows_written_positive | ✅ | 5584 行 |
| sqlite_row_matches_receipt | ✅ | PR #248 修复后已一致（run_id `u28_pre_layout-20261228180309-e7da03`） |
| broad_baseline_ready_count_positive | ❌ | `broad_path_status="warming_up"`、`broad_baseline_ready_count=0` |
| prelayout_within_1025_window | ❌ | prelayout 回执 started_at `2026-12-28 18:03:09`（原定 10:25） |
| three_watchdog_windows_present | ❌ | 10:07 / 10:27 / 10:47 三窗口回执在 runtime-data 中不存在 |
| watchdog_catchup_plan_consistent | ❌ | 无 watchdog 回执可判 |

**归因结论：**
1. **唯一真实业务阻塞** = U28 宽基基线仍在 `warming_up`（快照已写 5584 行但 baseline ready = 0，需继续跨交易日累积）→ 不是审计错误。
2. 其余 3 项 = **证据链缺口**：①12-28 GitHub schedule 大面积延迟（17:40/17:50/18:03 CST 才跑）→ prelayout 出窗；②runtime-data 回执丢失（见 §2）。
3. P0 修复（target_day + 15:45 fallback + 兜底窗口 16:20，PR #296）针对①；§2 修复针对②。

## 2. runtime-data restore 冷启动根因（已修）

时间线（CST，来自各 run 的 job log）：

| 时间 | run | restore | save 保留回执 |
|---|---|---|---|
| 12-28 16:48 | 52259876098 | OK（facts 468） | **36 份** → runtime-data@d9779e26 |
| 12-28 17:40 | 52268190878 | **冷启动**：`fatal: couldn't find remote ref runtime-data` | 1 份 |
| 12-28 17:50 | 52269780694 | OK（facts 46） | 2 份 |
| 12-28 18:03 | 52271821799 | OK（facts 79） | 3 份 |
| 12-29 01:40 | 52349828610 | OK（facts 79） | 5 份 |

**根因**：17:40 的 `git fetch --depth=1 origin runtime-data` 瞬时失败（16:48 刚成功 push `d9779e26`，分支确实存在）→ 代码仅凭 fetch 非零返回就判定"分支不存在"→ 冷启动（本地 data/ 空）→ save 只带 1 份回执 force 覆盖 → **36 份历史回执丢失**，此后逐次累积（2/3/5 份）。

**设计缺陷**：restore 不区分"分支确实不存在"与"瞬时网络/API 错误"；save 无保护，冷启动后必然覆盖。

**修复（`ci/snapshot.py`）：**
- fetch 失败重试 3 次（间隔 5s）；
- 仍失败 → `ls-remote --heads origin runtime-data` 区分：确认不存在 → 冷启动；无法确认 → 不冷启动，设 `XIAOYI_SNAPSHOT_RESTORE_FAILED=1`；
- `save()` 见该标记 → 跳过覆盖并打印警告（丢一次回传，保护历史快照）；
- 新增 `tests/test_snapshot_restore_safety.py`（3 tests）；全量 **847 tests OK**。

## 3. 边界与后续

- 单提交 force 设计、14 交易日回执 retention 不变；本次只防"误冷启动覆盖"。
- U28 宽基 `warming_up` 继续观察（broad_baseline_ready_count 何时 >0）；不调整 U28 阈值/采样规则。
- 12-28 已丢失的 36 份回执不可恢复（单提交历史无保留）。
