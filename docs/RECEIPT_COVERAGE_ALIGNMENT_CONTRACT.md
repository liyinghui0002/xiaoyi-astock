# 回执层受控标量覆盖对齐契约（RECEIPT_COVERAGE_ALIGNMENT_001）

> 段 96｜2026-12-30｜规则 `RECEIPT_COVERAGE_ALIGNMENT_001`｜蓝图 §45.42
> 状态：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 /
> **下一次自然回执中 U27/U28 的 coverage 完整** / 生产验收，互不冒充。

## 一、先对账再动手（既有能力与真实缺口）

按 `EVIDENCE_DRIVEN_PROGRESS_001`、`HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001`、
`RULE_TO_CALLSITE_CLOSURE_001` 与 V2 防重复开发：先确认这不是「单元没产出」，
而是「产出被净化器剥掉」。

- 段 94（`CI_COVERAGE_VISIBILITY_001`）修的是**回执层** `coverage={}`：U17 跳过原因与
  U15 索引失败类型被三层白名单剥空；段 95（`PUBLIC_COVERAGE_ALIGNMENT_001`）修的是
  **公开输出层**：回执非空但 `pool.safe_public_payload` / 治理摘要丢 24+8 键。
- 段 95 结尾明确另立项：「回执层 U27/U28 其余 coverage 键在 `ci/snapshot.py` 也被丢弃」。
  本段只收口这一项，不重做段 94/95，不扩展到其余 28 个单元。
- 净化链路（三层，各自独立白名单）：
  `units/*.py` 返回 `coverage` → `ci/snapshot.py::_safe_ci_coverage`（**回执层**）
  → `ci/governance_summary.py::_safe_coverage`（治理摘要层）
  → `core/pool.py::safe_public_payload` / `_PUBLIC_NESTED_FIELDS`（公开池层）。

## 二、实测缺口（`runtime-data` 分支 `29d9eef`，34 份 `data/logs/ci_*.json`）

用 AST 精确提取 `units/*.py` 里 `coverage = {...}` / `"coverage": {...}` 的**顶层**字符串键，
再与 34 份历史回执中实际出现的 coverage 键逐单元对照（只读，不猜、不改 `runtime-data`）：

| 单元 | 源码 coverage 顶层键 | 回执中实际见到 | 结论 |
|---|---|---|---|
| `u27_display` | 10 | 2（`day`、`file`） | 8 个受控标量全部被回执层丢弃 |
| `u28_pre_layout` | 32 | 5（`fact_date`、`kline_ok`、`kline_fail`、`broad_path_status`、`broad_snapshot_rows_written`） | 27 键被丢弃，其中 24 个是受控标量 |

典型回执原文：

```
ci_watchdog_20261230_110320_413872_52667749208.json
  u27_display success {"day":"2026-12-30","file":"reports/morning_brief_2026-12-30.md"}
ci_watchdog_20261230_110320_413872_52667749208.json
  u28_pre_layout success {"fact_date":"2026-12-30","kline_ok":80,"kline_fail":0,
                          "broad_path_status":"warming_up","broad_snapshot_rows_written":5584}
```

被剥掉的诊断包括：简报覆盖单元数 / 新鲜·陈旧·未知单元数、通知 outbox 状态与报告类型、
全市场扫描是否完成、K 线覆盖率、广域路径预算与复用数、输出箱计数、U29 上下文可用性。
三层白名单（回执/治理摘要/公开池）对这 32 个键的探针重扫结果为 **32/32 全丢**，
与段 95「回执层已登记、公开层未登记」是**相反方向**的漂移：本段是**回执层本身**就没登记。

## 三、受控标量清单（三层同段登记，共 32 键）

`ci/snapshot.py::_safe_ci_coverage` 的 `allowed`、
`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`、
`core/pool.py::_PUBLIC_NESTED_FIELDS` 三处**同段**追加下列键：

**U27 简报覆盖（8）**
`units_in_brief`、`fresh_units`、`stale_units`、`unknown_units`、
`notification_outbox_status`、`notification_report_type`、
`notification_report_outbox_status`、`notification_report_outbox_reason`

**U28 基础扫描与 K 线覆盖（6）**
`universe_eligible`、`sampled`、`max_scan`、`too_short`、`kline_coverage`、`universe_scan_complete`

**U28 广域路径诊断（11）**
`broad_baseline_ready_count`、`broad_missing_ticktime`、`broad_chronology_invalid`、
`broad_new_events_today`、`broad_active_watchlist_count`、`broad_queue_pending_before`、
`broad_kline_budget`、`broad_kline_fetched`、`broad_kline_reused_from_top80`、
`broad_kline_processed`、`broad_kline_fail`

**U28 输出箱计数与 U29 上下文（7）**
`watch_box_count`、`candidate_box_count`、`recommend_box_count`、`recommend_min`、
`u29_context_available`、`u29_context_data_date`、`u29_context_matched_items`

全部为 int / float / bool / 短枚举字符串 / `None`，恰是 `_safe_ci_coverage` 既有的
标量接受分支所覆盖的类型；不新增净化分支、不改 `_safe_ci_text` 与 URL 主机化。

## 四、为什么只对齐「受控标量」而不是照抄全量

AST 全仓扫描得到 262 个 coverage 顶层键、其中 193 个未被回执层登记，跨 30 个单元。
**不照抄 193 键全量**，理由与段 95 的反模式一致：

1. 大量键是复合对象或自由文本（`sampling_rule` 描述文本、`broad_error` 异常消息、
   `index_error`、`global_news_feeds`、`fact`/`boxes`/`notes` 等嵌套结构），登记它们
   会放宽公开面、违背段 94「不放宽自由文本白名单」的约束；
2. 机内诊断键（`error`、`error_frame`、`consumed_facts`、`u08_position_t`、
   `written`、`published_to_pool`）明确不登记，段 95 的负向守卫已固定这一口径；
3. 其余单元（U13 28 键、U30 24 键、U26 17 键、U23/U24/U25 等）属**另一批**漂移，
   需各自单独取证、单独立项，不在本段顺手扩大范围；
4. 本段收口的是段 95 已立、且有 34 份回执实证的 U27/U28 项。

明确排除：`sampling_rule`、`broad_error`（及 `error`/`error_frame`/`consumed_facts`/
`u08_position_t`/`written`/`published_to_pool`/未知键）仍被三层净化丢弃。

## 五、行为与保护

- 三层净化后，U27 样本 10 键与 U28 样本 32 键**逐键等值**保留（不丢键、不改值）。
- 标量类型（bool / float / int / `None`）原样透传；pool 与 snapshot 的长串仍受
  `_MAX_TEXT`（500）截断，治理摘要按既有口径不截断普通字符串（不因本段收紧或放宽）。
- `file` 仍走既有路径主机化 / 文件名化分支；`market_all` 嵌套白名单不变。
- 不改任何单元 `status` 判定、计数、评分/阈值、调度组、`UNIT_DEPENDENCIES`、
  通知 outbox 触发条件、U27 双重 opt-in 逻辑、U28 广域路径与 top80 逻辑。

## 六、硬边界与状态分层

- 不改评分/阈值/策略/推荐逻辑、cron/Secret/Runner/通知/交易/U08/`runtime-data`；
  不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；
  不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、
  `daily_feedback/index.jsonl` 与 digest；不写 U08 私有数据；不构成买卖建议。
- **状态分层**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 /
  **下一次自然回执中 U27/U28 coverage 完整** / 生产验收**互不冒充**。
  登记进白名单 ≠ 线上回执已显示；当日工作日已过（18:37 +08 回读 `29d9eef` 无新回执）。

## 七、接手清单

1. 先读 `PROGRESS.md` 第九十六段、蓝图 §45.42、本契约与
   `docs/self_learning/2026-12-30-receipt-coverage-alignment.md`；
2. 回读 `runtime-data` 新快照，核对 `ci_watchdog_*` / `ci_prelayout_*` 里
   `u27_display.coverage` 是否含 `units_in_brief` 等 8 键、`u28_pre_layout.coverage`
   是否含 `universe_eligible`、`kline_coverage` 等 24 键；
3. 若仍缺键，先查三处白名单是否再次漂移（新键未登记），**不改单元判定、不放宽自由文本**；
4. 下一段候选（另立项）：其余单元（U13/U30/U26/U23/U24/U25 等）coverage 顶层键
   在 `ci/snapshot.py` 仍被丢弃，需逐一取证后再决定是否登记；
5. `22163013` 首次运行回执仍 UNKNOWN，不 `run_now`。

## 八、验证

- `tests/test_receipt_coverage_alignment.py`：12 tests（三层透传、32 键探针、
  白名单静态一致性、排除键负向、类型保真、截断不放宽、前段键不回退、边界）。
- `tests/test_receipt_coverage_alignment_contract.py`：八节契约、规则四处接线、
  蓝图 §45.42、接口唯一权威表、workflow 精确 paths 与专项步骤、PROGRESS 第九十六段、
  自我学习档案、real root pass、两个双负向守卫。
- 全量 `python3 -m unittest discover -s tests`；`ci/xiaoyi_full_mode_preflight.py --root .`；
  `ci/governance_manifest.py --check`；34 份历史回执重扫三层丢失键 = 0。
- PR 精确 HEAD 的 `unit-tests`、`receipt-lineage`、
  `Compare PR base and head with current main` 三项 check-runs 与 `mergeable_state=clean`。
