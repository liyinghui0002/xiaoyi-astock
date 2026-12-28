# 2026-12-28｜U29 coverage 两层白名单剥空 → partial 不可归因（阶段5 第2项）

## 现象

- 12-28 daily 回执：`u29_early_risk` `status=partial`、`written=12`、`coverage={}`。
- `runtime-data` 的 `shared_pool/outputs/u29_early_risk/latest.json`：`payload.coverage={}`（watch 0 / pending 12）。
- 单元 `analyze()` 明确返回 6 个 coverage 字段 → 说明是"产出后被过滤"，不是没产出。

## 定位思路

1. 先读 `units/u29_early_risk.py` 确认 coverage 结构（source_units_expected/available、watch_count、pending_count、market_fact_date、limitation）。
2. 再沿发布链路逐层看：
   - `core/pool.py::safe_public_payload` → `_safe_public_tree` 只保留 `_PUBLIC_NESTED_FIELDS` 内的嵌套键；
   - `ci/snapshot.py::_safe_ci_coverage` → 回执 coverage 有独立 allowed 集合。
3. 两处都未登记这 6 键 → 两层都剥空。

## 解决

- 两处白名单同步增补 6 键（注释标注阶段5 第2项）。
- 新增 `tests/test_u29_coverage_visibility.py`：公开输出保留 / 回执快照保留 / 未知键仍丢弃 / 与 u29 源码键一致。
- 全量 799 tests OK。

## 教训（可复用）

- **"产出有了但看不到"要按链路逐层查白名单**：发布层（pool）与中转层（snapshot）是两套独立白名单，修一处还会被另一处剥掉。
- 新增 coverage/字段后要同时在两处登记并加静态守卫（对照单元源码键）。
- partial 的归因依赖 coverage 可见性；coverage 为空时先查白名单，不要先怀疑采集失败。
