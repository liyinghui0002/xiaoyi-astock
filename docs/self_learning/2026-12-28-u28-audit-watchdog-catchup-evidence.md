# U28 审计 watchdog catchup 证据通道修复 + auction missing / watchdog 10:47 窗口归因

**日期：** 2026-12-28
**背景：** 12-28 13:05–13:35 段遗留三项待归因：U28 重审计（Run `52230732232`）中 `prelayout_within_1025_window` 实际 10:39 运行在 10:25–10:45 窗口内却判 false；盘中覆盖审计 auction missing；以及修复过程中新发现的 watchdog 10:47 窗口 `status_ok=false`。
**验证方式：** 本地只读复跑 `scripts/audit_u28_runtime_db.py`（runtime-data ref `0c1a954f`）修复前后对照 + 新增 7 个单测（合计 648 tests OK）。

## 一、prelayout 窗口判 false 的根因：证据通道不匹配（非时间窗口数学错误）

### 根因

`scripts/audit_u28_runtime_db.py` 的 prelayout 证据链**只认独立组回执**：文件名 `ci_prelayout_*.json` 且 `group == "prelayout"` 且 `mode == "normal"`。

但 12-28 受 E-163 平台 schedule 断崖影响，prelayout 组没有独立运行，而是经 **watchdog catchup 通道**执行（watchdog Run `52210732617`，`catchup_plan=["daily","prelayout"]`，10:36:45 启动），回执文件名为 `ci_watchdog_*.json`、`group="watchdog"`，不进 prelayout_receipts 列表。

结果：`receipt=None` → `receipt_is_same_day / normal_mode / run_success / sqlite_row_matches_receipt / prelayout_within_1025_window` 全部 false。而 sqlite 中明明有当日成功行（`u28_pre_layout-20261228103938-6d3665`，10:39:38，status=success，mode=normal，fact_date=2026-12-28，broad_snapshot_rows_written=5584）。

**教训：** 审计判 false 必须区分「真实数据缺口」与「证据通道缺口」；调度兜底通道改变了回执文件的 group 归属，审计的取数谓词若只绑定单一路径就会漏认等价证据。

### 附带发现：`_match_sqlite_run` 全键比较在真实回执上从未成立

对比 12-25 独立 prelayout 回执（`ci_prelayout_20261225_171808.json`）确认：u28 单元回执携带的 coverage 一直是**精简版**（仅 fact_date/kline_ok/kline_fail/broad_path_status/broad_snapshot_rows_written），而 sqlite 行 coverage 是完整版（含 broad_baseline_ready_count/watch_box_count 等）。全键 COVERAGE_KEYS 相等性检查在真实回执上从未匹配成功过——`sqlite_row_matches_receipt` 是先在缺陷。

### 修复（本 PR）

1. **watchdog catchup 等价证据**：当日无独立 prelayout 回执时，`_watchdog_catchup_prelayout_evidence()` 从当日 watchdog 回执中取 `mode=normal`、`catchup_plan` 含 `prelayout`、u28 单元回执 `status=success` 的最新一条，构建等价 prelayout 证据；`started_at` 优先从 u28 `run_id`（`u28_pre_layout-YYYYMMDDHHMMSS-hash`）解析真实单元运行时间（10:39:38），解析失败回退 watchdog 组时间。
2. **`_match_sqlite_run` 按回执存在的键比较**：run_id + status + mode 已精确锚定行，coverage 仅比较回执中实际存在的 COVERAGE_KEYS；不允许零键匹配（保守底线）。
3. 输出新增 `prelayout_evidence_source`（`direct_prelayout` / `watchdog_catchup`）便于审计读数追溯证据来源。
4. 优先级不变：存在当日独立 prelayout 回执时仍走原路径，fallback 仅补证据通道缺口，不降低 u28 success / mode=normal / 窗口内 的判定标准。

### 修复后本地复跑结果（12-28 请求）

- 转绿：`normal_mode`、`run_success`、`receipt_is_same_day`、`prelayout_within_1025_window`、`sqlite_row_matches_receipt`；`prelayout_complete=true`，`evidence_source=watchdog_catchup`。
- 仍 false（真实缺口，见下）：`broad_baseline_ready_count_positive`、`three_watchdog_windows_present`。

## 二、剩余 false 项归因（均为真实缺口，非脚本缺陷）

### broad_baseline_ready_count_positive=false（真实数据缺口）

12-28 sqlite 行 `broad_path_status=warming_up`、`broad_baseline_ready_count=0`、`broad_kline_fetched=0`。全市场同时间槽快照路径需要多日积累才能产出首条 baseline-ready 行（设计如此），与上段判断一致，继续等待多日积累，无代码动作。

### three_watchdog_windows_present=false（E-163 下游效应 + 既有语义）

- `watchdog_expected_times=["10:07","10:27","10:47"]` 对应平台 schedule 的 07/27/47 节奏；10:47 窗口匹配到 10:51:49 外部兜底 tick（Run `52212376878`），但该次 watchdog 因 10:36 catchup 刚完成、组幂等跳过，回执 `status=skipped`。
- 既有测试 `test_skipped_watchdog_is_not_counted_as_a_successful_window` 明确 skipped 不算成功窗口——这是既有设计语义，**本轮未改**。是否应把「窗口内 tick 到达但幂等 skipped」视为窗口存活证据，属语义决策，交 Owner 决策，未擅动。
- 10:07（09:59:56 人工补跑）与 10:27（10:36:45，容差 9.75min 内）两窗口均 matched+status_ok。

## 三、盘中覆盖 auction missing 归因：时效性豁免设计，非缺陷

`ci/run_group.py` `catchup_plan()` 中竞价组补跑条件为 `"09:20" <= t <= "09:40"`，且注释明确「竞价组只在窗口内补（出窗不补，u17 按设计 skip）」。12-28 断崖期间 09:20–09:40 窗口内无任何 watchdog tick（外部兜底 12:27 才重建，首个 tick 09:59:56 已出窗），auction 因此 missing。**结论：设计行为，非 run_group.py 白名单遗漏；竞价数据出窗后失效，补跑无意义，无需代码动作。**

## 四、可复用教训

1. 审计谓词若绑定特定证据文件名前缀/group，必须覆盖所有能产生等价结果的调度通道（独立组、watchdog catchup、外部兜底），否则兜底通道的成功会被误判为 missing。
2. 「实际发生过」的证据可能在另一条回执通道里——「没读到」不等于「没有发生」（与 `client_channel_false_negative`、回执文件名后缀两案例同源）。
3. 等价性比较的键集应取交集（回执实际携带的键），全集比较会在精简回执上永远失败；但需保留非空交集底线防零键误匹配。
4. 时间窗口判定前先确认证据锚点：单元真实运行时间（run_id 时间戳）优先于组运行时间。

## 五、安全边界

- 仅修改 `scripts/audit_u28_runtime_db.py`（只读审计脚本，不写 runtime-data）与测试文件。
- 未改生产 cron、Secrets、通知开关、Runner 权限、策略阈值、U08 私有数据。
- 未删除、移动任何分支 ref；未擅改 watchdog skipped 语义。
