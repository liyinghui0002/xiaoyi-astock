# 板块资金快照可用性契约（稳定排序重试 · 失败码 · 排序口径）

**规则**：`SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001`
**日期**：2026-12-30（第九十三段）
**适用**：`core/sector_fund_flow.py` 的 `eastmoney_sector_fund_flow_snapshot`；调用方 `units/u19_double_check.py`、`units/u13_fund_flow.py`
**目的**：U19 的板块资金呼应（`FUND_ATTITUDE_003`）与 U13 的板块联动都依赖东财行业板块当日快照；自然回执里该快照**从未成功**（`sector_flow_available` 恒 false、`sector_alignment_annotated` 恒 0）。本契约只补「快照可用性」：分页失败时以板块代码升序稳定排序**重试一次**、把原始失败码与本次排序口径写进回执，不改评分、不改判定、不换源。

---

## 一、先对账再动手（既有能力与真实缺口）

| 既有能力 | 位置 | 本段如何处理 |
|---|---|---|
| 东财行业/概念板块当日主力净额快照（`f62`/`f184`，fail-closed） | `core/sector_fund_flow.py::eastmoney_sector_fund_flow_snapshot` | 保留默认行为；新增 `stable_retry` 与 `order` 能力 |
| 失败分类只读诊断（bounded 9 类） | `core/sector_fund_flow.py::classify_sector_flow_failure`、`ci/sector_flow_diagnostics.py` | 不动分类与既有诊断入口；新增原样失败码透出 |
| THS 有序备用降级（需 Owner 显式映射，默认空映射不启用） | `units/u19_double_check.py`、`core/sector_flow_taxonomy.py` | 不动；不新增第二备用源、不启用 THS |
| 板块-截面映射（个股行业归属 / 四态呼应） | `core/fund_attitude.py`、`core/sector_flow_taxonomy.py` | 不动语义 |
| coverage 双白名单 | `ci/snapshot.py`、`ci/governance_summary.py` | 新标量键同段登记 |

**开工实测（`runtime-data` 分支 `087667a`，只读回读 `data/logs/*.json`）**：全部 **6 条 U19 回执**中 `sector_flow_available` 从未为 true；`sector_alignment_annotated` 恒为 0：

| 起始时间 | 文件 / 组 | 关键字段 |
|---|---|---|
| 2026-12-28 17:40:39 | `ci_intraday_20261228_174039_259590_52268190878.json` | 无诊断键（早回收据） |
| 2026-12-29 09:52:25 / 11:20:17 | `ci_watchdog_...52428537197 / 52440094702` | 无诊断键（早退形态） |
| 2026-12-29 17:24:33 | `ci_intraday_20261229_172433_756552_52490623668.json` | `sector_flow_available=false`、`sector_alignment_annotated=0` |
| 2026-12-30 11:03:20 | `ci_watchdog_20261230_110320_413872_52667749208.json` | `sector_flow_available=false`、`failure_category=provider_transport`、`snapshot_rows=0`、`industry_lookup_failed=10` |
| 2026-12-30 16:26:19 | `ci_intraday_20261230_162619_161154_52711605912.json` | `sector_flow_available=false`、`failure_category=snapshot_pagination`、`snapshot_rows=0`、`industry_lookup_failed=10` |

补充：本会话对东财接口的唯一真实只读探测被出口拒绝（HTTP 502），**未能在沙箱复现**，因此「哪一种分页条件失败」留待下一次自然回执的 `sector_flow_failure_code` 判定（不猜）。

## 二、失败仍先分类，但额外给出「原始失败码」

- 既有 `sector_flow_failure_category`（bounded 9 类）**值域与判定不变**：`none` / `empty_net_map` / `provider_transport` / `snapshot_response` / `snapshot_pagination` / `snapshot_field` / `industry_lookup` / `invalid_argument` / `unknown`。
- 新增 U19 coverage 标量 `sector_flow_failure_code`：`core.sector_fund_flow.sector_snapshot_failure_code(exc)` 原样返回错误文本（截断 **80 字符**），成功时为空串 `""`。例如 `snapshot_pagination` 下面可分辨是 `eastmoney_sector_snapshot_pagination_incomplete` 还是 `eastmoney_sector_snapshot_coverage_incomplete` 或 `eastmoney_sector_snapshot_total_changed_during_pagination`。
- 只读诊断：不联网、不求值、不改分类；新增键进双白名单，确保自然回执里可见。

## 三、稳定排序重试（单次、有界、仍 fail closed）

- `eastmoney_sector_fund_flow_snapshot(kind, *, page_size=100, max_pages=3, stable_retry=False, stable_retry_max_pages=6)`。
- **默认 `stable_retry=False`**：既有路径（含既有测试与诊断 `--probe`）逐字不变。
- `stable_retry=True` 时：先按现状动态 `f62` 排序取数；**仅当**抛出的错误被 `classify_sector_flow_failure` 判为 `snapshot_pagination`（`total_changed_during_pagination` / `pagination_incomplete` / `coverage_incomplete`）时，以 **`fid=f12`、`po=0`（板块代码升序）** 重试 **一次**。
- 重试页数上限 `min(6, max(max_pages, stable_retry_max_pages))`，硬顶 6 页 × 100 行 = 600 行；**只重试一次**，无循环；`provider_transport` / `snapshot_field` / `snapshot_response` 等**不重试**。
- 返回行的 `pagination_order` / `coverage_status` 标明本次实际口径：
  - 动态 `f62`：`dynamic_f62_main_net_flow` / `unverified_dynamic_rank_pagination`（不变）
  - 稳定 `f12`：`stable_board_code_ascending` / `stable_code_order_pagination`
- 语义声明：稳定排序下分页期间成员不随主力净额榜漂移，**仍不是 PIT 数据**（`source_available_at=None`、`pit_eligible=False` 不变），也不加总/换算/补零；稳定排序仍不完整时继续抛 `FetchError`，上层照旧降级。

## 四、U19 调用与回执键

- 调用改为 `eastmoney_sector_fund_flow_snapshot("industry", stable_retry=True)`；不再传更多参数，沿用默认 `page_size=100, max_pages=3`。
- 成功时 `sector_snapshot_order` 取返回行 `pagination_order`（区分常规动态 / 稳定重试）；失败时 `sector_flow_failure_code` 给原码、`sector_snapshot_order=""`。
- 新标量键（同段双白名单登记）：`sector_flow_failure_code`、`sector_snapshot_order`。
- **不改**：`sector_flow_available` 判定、`sector_alignment_annotated` 计数、评分/`fund_score_delta`、`sector_flow_failure_category` 值域、THS 备用链、`source_ids`。

## 五、U13 调用（同一读取器，同样单次重试）

- `units/u13_fund_flow.py` 板块段：`eastmoney_sector_fund_flow_snapshot(SECTOR_BOARD_KIND, page_size=100, max_pages=2, stable_retry=True)`；重试页数同样受 6 页硬顶约束。
- 本次板块列表排序口径写入 `sector_fund_flow_industry_daily` 事实 `quality.board_list_pagination_order`（不新增 coverage 键，避免扩大回执面）。
- 其余「只比方向、外呼硬上限、失败降级 UNKNOWN、test/回放零外呼」口径逐字沿用段 92 契约。

## 六、硬边界与状态分层

- 不换源、不新增第二备用源、不启用 THS、不改 taxonomy 映射、不改 `classify_sector_flow_failure` 与 `ci/sector_flow_diagnostics.py` 的既有输出。
- 不改评分/阈值/策略/调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel。
- 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / **下一次自然回执里快照是否恢复** / 生产验收**互不冒充**。本段无法证明稳定排序能修复线上：若下一次自然回执仍 `sector_flow_available=false`，`sector_flow_failure_code` 会给出下一步根因；不据此改评分或切换备用源。

## 七、接手清单

1. 先读本契约与 `docs/blueprint.md` §45.39、`PROGRESS.md` 第九十三段、`docs/U13_FUND_FACT_QUALITY_CONTRACT.md`（上游读取器语义）。
2. 看自然回执：`coverage.sector_flow_failure_category` → `sector_flow_failure_code` → `sector_snapshot_order`；`sector_alignment_annotated` 是否 > 0。
3. 若仍失败：按 `failure_code` 归一（分页 / 传输 / 字段 / 响应）；不在无证据时把「重试」说成「修复」，不改评分或启用备用源。
4. 复跑：`python3 -m unittest discover -s tests -p "test_sector_snapshot_availability*.py"`、`docs` 里四处接线与 preflight。

## 八、验证

- 行为：`tests/test_sector_snapshot_availability.py`（12 tests：排序参数与标签、单次重试成功、传输不重试、重试后仍不完整 fail closed、U19 两个新键、双白名单净化）。
- 静态/双负向：`tests/test_sector_snapshot_availability_contract.py`。
- 规则四处接线：`AGENTS.md` / 启动自检 / preflight 两个 `REQUIRED_MARKERS` 元组（加 `SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001`、`板块快照可用性`）+ `REQUIRED_FILES` 增 `docs/SECTOR_FLOW_SNAPSHOT_AVAILABILITY_CONTRACT.md`（32 → **33/33**）、两个必需标记列表 207 → **211/211**；workflow 精确 paths 219 → **222** 与专项步骤。
