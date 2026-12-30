# U13 资金事实诊断余量覆盖对齐契约（U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001）

> 段 97｜2026-12-30｜规则 `U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001`｜蓝图 §45.43
> 状态：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 /
> **下一次自然回执中 U13 coverage 诊断余量完整** / 生产验收，互不冒充。

## 一、先对账再动手（既有能力与真实缺口）

按 `EVIDENCE_DRIVEN_PROGRESS_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、
`RULE_TO_CALLSITE_CLOSURE_001` 与 V2 防重复开发：先确认这不是「U13 没产出」，
而是「U13 已产出、被三层净化器剥掉」。

- 段 92（`U13_FUND_FACT_QUALITY_001`）给 U13 新增 17 个受控标量并在回执层/治理摘要层
  登记；段 95（`PUBLIC_COVERAGE_ALIGNMENT_001`）把这 17 键补进公开池层。
- 段 96（`RECEIPT_COVERAGE_ALIGNMENT_001`）收口 U27/U28 后，结尾明确另立项：
  「其余单元（U13/U30/U26/U23/U24/U25 等）coverage 顶层键在 `ci/snapshot.py` 仍被丢弃，
  需逐一取证再单独立项」。本段**只收口 U13 这一项**，不重做段 92/95/96、不扩展到其余单元。
- 净化链路（三层，各自独立白名单）：
  `units/u13_fund_flow.py` 返回 `coverage` → `ci/snapshot.py::_safe_ci_coverage`（回执层）
  → `ci/governance_summary.py::_safe_coverage`（治理摘要层）
  → `core/pool.py::safe_public_payload` / `_PUBLIC_NESTED_FIELDS`（公开池层）。
- U13 是**有真实运行证据**的单元：`runtime-data` 最新自然快照 `be4e746c`
  （18:37:29 +08 watchdog `52732375996`）中 `u13_fund_flow status=partial` 且 coverage
  含段 92 的时间证据/一致性/板块联动 17 键，证明该分支代码已在线上生效；
  因此这里缺失的不是「代码没上线」，而是「同一次运行里另外 27 个诊断标量被剥掉」。

## 二、实测缺口（`runtime-data` 分支 `be4e746c`，35 份 `data/logs/ci_*.json`）

用 AST 精确提取 `units/*.py` 里 `coverage = {...}` / `"coverage": {...}` 的**顶层**字符串键，
再与历史回执中实际出现的 coverage 键逐单元对照（只读，不猜、不改 `runtime-data`）：

| 项目 | 数值 |
|---|---|
| `units/u13_fund_flow.py` coverage 顶层键 | 52 |
| 35 份历史回执中 U13 运行次数 | 21 |
| 回执中实际见到的 U13 coverage 键 | 24 |
| 27 个候选受控标量在回执中出现次数 | **0** |

典型回执原文（`ci_watchdog_20261230_183729_368740_52732375996.json`）：

```
u13_fund_flow partial {"market_fact_date":"2026-12-30","symbols":47,
  "fund_flow_fact_available":true,"fund_flow_priority_targets":10,
  "fund_flow_time_evidence_date_only_records":600, ..., "limitation":"..."}
```

`market_fact_current`、`minute_ok/minute_fail/minute_missing`、`complete_3d_symbols`、
`fund_flow_history_status`、`intraday_rank_failure_type` 等**一个都没有**。
三层白名单对 27 键的探针结果（**登记前**）：回执层 `0/27`、治理摘要层 `0/27`、
公开池层 `2/27`（`target_date`、`run_mode` 已在 pool 其他用途中登记），
即**回执层与治理摘要层 27/27 全丢**，与段 95/96 同型「白名单漂移」。

被剥掉的诊断分四组：分钟线代理质量与离群值、资金抓取/日历/历史覆盖、
盘中排名状态与失败类型、3/5/10/20 日完整窗口计数与运行口径（`run_mode`/`as_of`/
`target_date`）。这些直接支撑段 92 的「时间证据、历史资金窗口、多源校验」可复核性。

## 三、受控标量清单（三层同段登记，共 27 键）

`ci/snapshot.py::_safe_ci_coverage` 的 `allowed`、
`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`、
`core/pool.py::_PUBLIC_NESTED_FIELDS` 三处**同段**追加下列键：

**运行口径与基准（4）**
`target_date`、`market_fact_current`、`tracked_symbols`、`fund_flow_records`

**分钟线代理质量（4）**
`minute_ok`、`minute_fail`、`minute_missing`、`minute_proxy_outlier`

**资金抓取与日历/历史覆盖（10）**
`fund_flow_fetch_succeeded_symbols`、`fund_flow_fetch_failed_symbols`、
`fund_flow_fetch_fallback_symbols`、`fund_flow_fetch_attempted`、
`fund_flow_calendar_status`、`fund_flow_calendar_expected_trading_days`、
`fund_flow_history_status`、`fund_flow_history_selected_symbols`、
`fund_flow_history_covered_symbols`、`fund_flow_history_uncovered_symbols_count`

**盘中排名、完整窗口与运行口径（8）**
`intraday_rank_status`、`intraday_rank_symbols`、`intraday_rank_failure_type`、
`complete_3d_symbols`、`complete_5d_symbols`、`complete_10d_symbols`、
`complete_20d_symbols`、`run_mode`

**时点（1）**
`as_of`

> 口径说明：4 + 4 + 10 + 8 + 1 = **27 键**；pool 只追加其中 25 键
> （`target_date`、`run_mode` 已在 `_PUBLIC_NESTED_FIELDS` 其他用途中登记）。段 92 已登记的
> `fund_flow_provider_switch_count`、`fund_flow_cross_source_sign_checked` 等 17 键
> 与段 95/96 的键**不在**本段新增清单内、不重复追加。

全部为 int / float / bool / 短枚举字符串 / ISO 时间戳 / `None`；`intraday_rank_failure_type`
只取 `type(exc).__name__` 的异常类名（与段 94 的 `index_failure_type` 同型），
`fund_flow_history_status` / `fund_flow_calendar_status` / `intraday_rank_status` /
`run_mode` 为 bounded 短枚举，`as_of` 为 ISO 时间戳。均属 `_safe_ci_coverage`
既有标量接受分支覆盖的类型；不新增净化分支、不改 `_safe_ci_text` 与 URL 主机化。

## 四、为什么只对齐「受控标量」而不是照抄全量

1. U13 coverage 中 `fund_flow_provider_by_symbol` 是 **dict 机内映射**（逐票供应商归属），
   不是标量；登记它会改变公开面形状，明确排除。
2. `limitation` 是已有的描述文本（三层已按既有口径处理），本段不新增任何自由文本；
   `error`/`error_frame`/`consumed_facts`/`u08_position_t`/`written`/`published_to_pool`
   等机内键与自由文本仍被三层净化丢弃，不放宽段 94 定下的边界。
3. 其余单元（U30 24 键、U26 18 键、U23 15 键、U24 12 键、U25 19 键等）属**另一批**
   漂移，且部分键是嵌套结构或尚无真实运行回执，需各自单独取证、单独立项；
   本段不顺手扩大范围、不照抄 AST 全量。
4. 本段收口的是段 96 已立、且有 35 份回执 / 21 次 U13 运行实证的 U13 项。

明确排除：`fund_flow_provider_by_symbol` 及 `error`/`error_frame`/`consumed_facts`/
`u08_position_t`/`written`/`published_to_pool`/未知键仍被三层净化丢弃。

## 五、行为与保护

- 三层净化后，U13 样本的 27 键**逐键等值**保留（不丢键、不改值），
  与段 92 已登记的 17 键、段 95/96 的键互不冲突、不回退。
- 标量类型（bool / float / int / `None`）原样透传；pool 与 snapshot 的长串仍受
  `_MAX_TEXT`（500）截断，治理摘要按既有口径不截断普通字符串（不因本段收紧或放宽）。
- `market_all` 嵌套白名单、`file` 路径主机化分支、`limitation` 既有处理均不变。
- 不改 `units/u13_fund_flow.py` 任何代码：`status` 判定（`success`/`partial` 的
  `market_current and flow_fact_available and all(v == len(watch)) ...` 表达式）、
  coverage 计数来源、评分/阈值、调度组、`UNIT_DEPENDENCIES`、通知/交易/U08 一律不动。

## 六、硬边界与状态分层

- 不改评分/阈值/策略/推荐逻辑、cron/Secret/Runner/通知/交易/U08/`runtime-data`；
  不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；
  不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、
  `daily_feedback/index.jsonl` 与 digest；不写 U08 私有数据；不构成买卖建议。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 /
  **下一次自然回执中 U13 coverage 诊断余量完整** / 生产验收**互不冒充**。
  登记进白名单 ≠ 线上回执已显示；18:37:29 +08 的 `be4e746c` 属段 97 合并前的
  运行，只作「缺口实证」，不作「本段已生效」证据。

## 七、接手清单

1. 先读 `PROGRESS.md` 第九十七段、蓝图 §45.43、本契约与
   `docs/self_learning/2026-12-30-u13-diagnostic-coverage.md`；
2. 回读 `runtime-data` 新快照，核对 `u13_fund_flow.coverage` 是否含
   `minute_ok`、`fund_flow_history_status`、`intraday_rank_failure_type`、
   `complete_3d_symbols` 等 27 键；注意 `be4e746c` 之前的回执不算生效证据；
3. 若仍缺键，先查三处白名单是否再次漂移（新键未登记），**不改单元判定、不放宽自由文本**；
4. 下一段候选（另立项）：U23/U25/U26 的复盘/学习诊断标量、U30 的 24 键（需先确认
   是否有真实运行回执），逐一取证后再决定是否登记；
5. `22163013` 首次运行回执仍 UNKNOWN，不 `run_now`。

## 八、验证

- `tests/test_u13_diagnostic_coverage.py`：三层透传、27 键探针、白名单静态一致性、
  排除键负向、类型保真、截断不放宽、前段键不回退、边界。
- `tests/test_u13_diagnostic_coverage_contract.py`：八节契约、规则四处接线、
  蓝图 §45.43、接口唯一权威表、workflow 精确 paths 与专项步骤、PROGRESS 第九十七段、
  自我学习档案、real root pass、两个双负向守卫。
- 全量 `python3 -m unittest discover -s tests`；`ci/xiaoyi_full_mode_preflight.py --root .`；
  `ci/governance_manifest.py --check`；35 份历史回执重扫三层丢失键 = 0。
- PR 精确 HEAD 的 `unit-tests`、`receipt-lineage`、
  `Compare PR base and head with current main` 三项 check-runs 与 `mergeable_state=clean`。
