# 公开输出覆盖对齐契约（池公开输出 · 治理摘要 · 受控标量清单）

**规则**：`PUBLIC_COVERAGE_ALIGNMENT_001`
**日期**：2026-12-30（第九十五段）
**适用**：`core/pool.py::_PUBLIC_NESTED_FIELDS`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`（回执层 `ci/snapshot.py::_safe_ci_coverage` 已是权威集合，不改）
**目的**：回执里已登记的受控标量 coverage 键，在**池公开输出**和**治理摘要**两层缺失 → 公开 `payload.coverage` 被整块剥空。本契约只补「公开输出覆盖对齐」：把受控标量键同段登记，使公开输出、治理摘要与回执覆盖一致；不改单元判定、不改评分、不放宽自由文本边界。

---

## 一、先对账再动手（既有能力与真实缺口）

| 既有能力 | 位置 | 本段如何处理 |
|---|---|---|
| 回执 coverage 净化（权威集合，含段 92/93/94 全部新键） | `ci/snapshot.py::_safe_ci_coverage` | 不改；作为对齐基准 |
| 池公开输出嵌套白名单 | `core/pool.py::_PUBLIC_NESTED_FIELDS` | 同段登记实测缺失 24 键 + 段 92/93 前瞻 19 键 |
| 治理摘要 coverage 白名单 | `ci/governance_summary.py::SAFE_COVERAGE_FIELDS` | 同段补 U29 六键 + U28 两键 |
| U29 覆盖可见性先例（阶段 5 第 2 项） | `tests/test_u29_coverage_visibility.py` | 沿用同一模式，不重造净化函数 |
| 段 92 U13 资金事实质量（17 键） | `docs/U13_FUND_FACT_QUALITY_CONTRACT.md` | 回执/治理已登记，本段补 pool |
| 段 93 板块快照可用性（2 键） | `docs/SECTOR_FLOW_SNAPSHOT_AVAILABILITY_CONTRACT.md` | 回执/治理已登记，本段补 pool |
| 段 94 回执覆盖可见性（13 键） | `docs/CI_COVERAGE_VISIBILITY_CONTRACT.md` | 三层已登记；本段不动 |

**三层白名单规格（不变）**：`ci/snapshot.py` 只透传标量（str 经 `_safe_ci_text` 截断 240、int/bool/None/有限 float；`file` 只留 basename）；`ci/governance_summary.py` 仅接受标量；`core/pool.py` 公开输出按嵌套白名单过滤 coverage 子键，str 经 `_MAX_TEXT`（500）截断。**三者都不原样持久化自由文本**。

## 二、实测缺口（`runtime-data` 分支 `29d9eef`，只读回读 `data/logs/ci_*.json` 共 34 份）

扫描 34 份回执全部 receipts 的 coverage，过三层净化函数比对保留/丢失键：

| 单元 | 回执 coverage 键数 | pool 公开输出保留 | pool 被剥掉的键 |
|---|---|---|---|
| `u19_double_check` | 14 | 1 | 13 键（`fund_attitude_*` 5、`fund_flow_fact_available`、`fund_flow_fact_date`、`sector_flow_*` 3、`sector_industry_lookup_failed`、`sector_alignment_annotated`、`minute_live_requests`） |
| `u13_fund_flow` | 7 | 2 | 5 键（`symbols`、`fund_flow_fact_available`、`fund_flow_priority_*` 3） |
| `u01/u02/u03/u07` | 4 | 1 | `kline_ok`、`kline_fail`、`fund_attitude_annotated`（u03 另 `scanned`） |
| `u04/u06/u05/u10/u18/u20/u21` | 2 | 1 | `fund_attitude_annotated` 或 `symbols` |
| `u27_display` | 2 | 1 | `file` |
| `u28_pre_layout` | 4 | 0 | `kline_ok`、`kline_fail`、`broad_path_status`、`broad_snapshot_rows_written` |

治理摘要层另缺：`limitation`（u10、u13）、`market_fact_date`（u13）、`broad_path_status`、`broad_snapshot_rows_written`（u28），以及 U29 六键（`source_units_expected`/`source_units_available`/`watch_count`/`pending_count`/`market_fact_date`/`limitation`，U29 回执本段未在样本中，但按 U29 先例回执层已有）。

结论：pool 层被剥键合计 **24 个**；治理摘要缺 **8 个**。均属「白名单漂移」同型，不是单元故障。

## 三、受控标量清单（同段登记）

### 3.1 pool 层实测缺失 24 键（有回执证据）

| 键 | 来源单元 | 值域 |
|---|---|---|
| `symbols` | U05/U10/U13/U18/U20/U21 | 非负整数 |
| `kline_ok`、`kline_fail`、`scanned` | U01–U04/U07/U28 | 非负整数 |
| `fund_attitude_annotated` | U01–U07 | 非负整数 |
| `fund_attitude_backed/withdrawing/divergent/balanced/insufficient` | U19 | 非负整数 |
| `fund_flow_fact_available` | U13/U19 | bool |
| `fund_flow_fact_date` | U19 | 日期串 |
| `fund_flow_priority_targets/covered/fetched_this_run` | U13 | 非负整数 |
| `sector_flow_available` | U19 | bool |
| `sector_alignment_annotated` | U19 | 非负整数 |
| `sector_flow_failure_category` | U19 | 受控枚举（9 类） |
| `sector_flow_snapshot_rows`、`sector_industry_lookup_failed` | U19 | 非负整数 |
| `minute_live_requests` | U19 | 非负整数 |
| `broad_path_status` | U28 | 受控枚举（`warming_up` 等） |
| `broad_snapshot_rows_written` | U28 | 非负整数 |
| `file` | U27 | 相对路径串（`reports/...`） |

### 3.2 pool 层前瞻 19 键（段 92/93 新增，回执/治理已登记）

- 段 92 U13（17）：`fund_flow_time_evidence_full_timestamp_records`、`fund_flow_time_evidence_date_only_records`、`fund_flow_time_evidence_observed_only_records`、`fund_flow_time_evidence_unclassified_records`、`fund_flow_internal_consistency_checked_records`、`fund_flow_internal_consistency_mismatch_records`、`fund_flow_provider_switch_count`、`fund_flow_cross_source_sign_checked`、`fund_flow_cross_source_sign_disagree`、`sector_linkage_fact_available`、`sector_boards_covered`、`sector_boards_known`、`sector_linkage_annotated`、`sector_linkage_unknown`、`sector_fetch_status`、`sector_boards_fetched_this_run`、`sector_industry_lookup_failed_this_run`。
- 段 93 U19（2）：`sector_flow_failure_code`（≤80 字符的失败码）、`sector_snapshot_order`（受控排序口径枚举）。

### 3.3 治理摘要层 8 键

`source_units_expected`、`source_units_available`、`watch_count`、`pending_count`、`market_fact_date`、`limitation`（U29 六键，pool 已有）；`broad_path_status`、`broad_snapshot_rows_written`（U28 两键）。

### 3.4 明确**不**登记

`error`、`error_frame`、`consumed_facts`、`written`、`u08_position_t` 等回执机内字段，以及任何错误消息正文/带 URL/令牌的自由文本——即使它们出现在 `ci/snapshot.py::_safe_ci_coverage` 的 `allowed` 里（那是回执内部白名单，不是公开输出）。

## 四、为什么只对齐「受控标量」而不是照抄回执 allowed

`ci/snapshot.py::_safe_ci_coverage` 的 `allowed`（100 键）里混有 `error_frame`、`cleanup_error`、`consumed_facts`、`u08_position_t` 等机内诊断键；公开输出与治理摘要的边界更严，**只能登记经过审查的标量/受控枚举**。本段以「回执实测出现的标量键 + 段 92/93 已审受控标量」为准，其余不登记。

## 五、行为与保护

- 未知键、`error`/`sector_error_frame`/`raw_note` 等自由文本仍被丢弃；
- `sector_flow_failure_code` 等长字符串仍受 `_MAX_TEXT`（500）截断；
- 不改任何单元的 `status` 判定、计数、评分、调度、存储路径。

## 六、硬边界与状态分层

**不改**：评分/阈值/策略/推荐逻辑、调度组与 `UNIT_DEPENDENCIES`、cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel；不追改云仓 `recommendations.jsonl` 160 条、154 条历史 provenance、`index.jsonl` 与 digest。

**状态分层（互不冒充）**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / **下一次自然回执 `pool` 公开输出 coverage 完整** / 生产验收。

## 七、接手清单

1. 读 `PROGRESS.md` 第九十五段与 `docs/blueprint.md` §45.41；
2. 跑 `python3 tests/test_public_coverage_alignment.py` 与 `tests/test_public_coverage_alignment_contract.py`；
3. 核对新自然回执：`data/show`/公开池 `latest.json` 中 `u19_double_check.coverage` 应含 14 键（含 `sector_flow_failure_code`、`sector_snapshot_order`）；
4. 若仍缺键，先查是否出现新键未登记，**不改单元判定、不放宽自由文本**。

## 八、验证

- 行为测试：`tests/test_public_coverage_alignment.py`（12 tests：24 实测键 + 19 前瞻键 + 治理 8 键、未知/自由文本丢弃、截断、白名单登记）；
- 契约守卫：`tests/test_public_coverage_alignment_contract.py`（静态与双负向）；
- 回归：34 份历史回执重扫，pool/governance 丢失键 **0**；
- 全量：`python3 -m unittest discover -s tests`；preflight 必需文件 34 → 35/35、标记 215 → 219/219；workflow paths 225 → 228。
