# 段 95 自我学习：公开输出覆盖对齐（池公开输出·治理摘要·受控标量清单）

- **日期**：2026-12-30
- **规则**：`PUBLIC_COVERAGE_ALIGNMENT_001`（蓝图 §45.41，契约 `docs/PUBLIC_COVERAGE_ALIGNMENT_CONTRACT.md`）
- **触发**：段 94 后「继续优化推进」。段 94 把三层白名单中的 13 键补齐，但段 94 自己在 PROGRESS 里留下「pool 公开输出仍未登记段 92/93 的 U19/U13 标量键」——本段就近核实并一次性收口。

## D1 用「回执 vs 公开输出」逐键比对，而不是看单元源码

- 方法：把 34 份历史回执的 `receipts[].coverage` 过 `pool.safe_public_payload({"coverage": cov})` 与 `governance_summary._safe_coverage(cov)`，用差集定位丢失键。
- 结果：pool 层 8 类单元共 24 键丢失（`u19` 14→1、`u13` 7→2、`u01/u02/u03/u07` 4→1、`u28` 4→0、`u27` 丢 `file`），治理摘要另缺 8 键。
- 教训：回执非空 ≠ 公开输出可见。段 94 只修了「回执层变空」，公开输出层还空着——逐层比对才能看到。

## D2 不要照抄回执 `allowed` 全量

- `ci/snapshot.py::_safe_ci_coverage` 的 `allowed`（100 键）混入 `error_frame`、`cleanup_error`、`consumed_facts`、`u08_position_t`、`written`、`published_to_pool` 等机内诊断键。
- 公开输出/治理摘要的边界更严：只登记「受控标量/短枚举」。本段以「回执实测出现的标量键 + 段 92/93 已审受控标量」为准，并写测试断言 `error`/`error_frame`/`consumed_facts`/`u08_position_t` 等不在公开白名单里。
- 若图省事照抄，等于把回执机内键扩到公开面，违反最小暴露。

## D3 前瞻登记：段 92/93 新键不在回执但已在 pool 缺

- 段 92/93 合并晚于 17:13 回执，所以回执里看不到它们的键；但已在 `ci/snapshot.py` / `ci/governance_summary.py` 登记，pool 未登记——下一个自然回执一出现又会被剥。
- 处理：把段 92 U13 17 键与段 93 U19 2 键同时在 pool 补上（合计 43 键），并在 `PROGRESS.md` 记明「本次为前瞻登记，非实测回执」。
- 教训：白名单漂移要按「登记层 → 公开层」逐层补，不能只补「这周回执里出现过的」。

## D4 治理摘要层是独立一层，不能假定与 pool 同步

- 实际缺的是 `limitation`、`market_fact_date`（U29 六键里两项）与 `broad_path_status`/`broad_snapshot_rows_written`（U28 两键）；U29 六键此前只补了 pool。
- 处理：治理摘要 `SAFE_COVERAGE_FIELDS` 补 8 键（U29 六键 + U28 两键），测试断言 U29/U28 样本过 `_safe_coverage` 完整保留。

## D5 `file` 的公开面判断

- `u27_display` 的 coverage `file` 是 `reports/{path.name}` 相对路径；`core/pool.py` 已有顶层 `brief_file` 同型字段且不做 basename 净化。
- 处理：登记 `file` 进 pool 嵌套白名单，值与既有 `brief_file` 同层级暴露，未新增信息面；回执层 `ci/snapshot.py` 已有 basename 保护与 `_safe_ci_text(raw,160)`，不改。

## D6 边界与纪律

- 不改任何单元 `status` 判定/计数；不改评分/阈值/调度/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel。
- 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 下一次自然回执后公开池 `latest.json` coverage 完整 / 生产验收，互不冒充。
- 已知未做、段 96 另立项：回执层 U27（`units_in_brief`/`fresh_units`/`stale_units`/`unknown_units` 等）与 U28（`universe_eligible`/`sampled`/`max_scan`/`kline_coverage` 等）coverage 键在 `ci/snapshot.py` 也被丢弃——那属于回执层，与本段公开输出层分开处理。

## D7 验证口径

- 行为测试 12/12（`tests/test_public_coverage_alignment.py`）：实测 24 键、u19/u13 样本、前瞻 19 键、未知与自由文本丢弃、截断、白名单登记、治理 8 键。
- 契约守卫（`tests/test_public_coverage_alignment_contract.py`）：八节契约、四处标记、蓝图 §45.41、接口表、权威索引、PROGRESS 第九十五段、workflow paths、双负向守卫。
- 34 份历史回执重扫：pool/governance 丢失键 0。
