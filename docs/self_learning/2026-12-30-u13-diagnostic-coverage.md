# 段 97 自我学习：U13 资金事实诊断余量覆盖对齐（27 键·三层白名单）

- **日期**：2026-12-30
- **规则**：`U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_001`（蓝图 §45.43，契约 `docs/U13_FUND_FLOW_DIAGNOSTIC_COVERAGE_CONTRACT.md`）
- **触发**：段 96 后「继续优化推进」。段 96 在契约/权威索引/PROGRESS 里明确另立「其余单元（U13/U30/U26/U23/U24/U25 等）coverage 顶层键在 `ci/snapshot.py` 仍被丢弃，需逐一取证再单独立项」——本段只就近核实并收口 **U13 一项**，不重做段 92/95/96、不批量扩大范围。

## D1 先确认「代码已上线、缺的是白名单登记」

- 段 92 给 U13 新增 17 键并在回执/治理摘要层登记、段 95 补进公开池层；最新自然回执 `be4e746c`（18:37:29 +08 watchdog `52732375996`）中 `u13_fund_flow coverage` 确实含 `fund_flow_time_evidence_date_only_records`、`fund_flow_internal_consistency_checked_records`、`sector_linkage_unknown` 等段 92 键，说明该分支代码已线上生效。
- 同一次运行里 `units/u13_fund_flow.py` 的 coverage 构造块有 52 个顶层键，回执只见 24 键；不是采集失败、也不是「代码没上线」，而是另外 27 个诊断标量从未登记进三层白名单。
- 教训：判断缺口前先用**最近一次自然回执**确认前序改动是否已生效，否则容易把「白名单漂移」误判成「部署未生效」，或反过来拿旧回执当新证据。

## D2 AST 顶层键 + 逐单元回执对照，避免理论推断

- 用 `ast.parse` 只取 `coverage = {...}` / `"coverage": {...}` 字面量字典的**顶层**字符串键（段 96 已证明正则会跨嵌套字典产生噪声），再对 35 份 `data/logs/ci_*.json` 按 `unit_id` 统计实际出现的 coverage 键。
- 结果：U13 源码 52 键、21 次运行、回执实际键集 24 个；27 个候选键出现次数为 **0**。三层探针（登记前）为回执 0/27、治理摘要 0/27、公开池 2/27。
- 教训：「需逐一取证再单独立项」不是套话：先把某个单元的源码键集、运行次数、回执键集、三层探针四项摆齐，才构成可复核的真实缺口。

## D3 三层同段登记，但 pool 已有两键不重复追加

- 三层链路任何一层缺登记，下游两层都拿不到值，因此 `ci/snapshot.py` 的 `allowed`、`ci/governance_summary.py::SAFE_COVERAGE_FIELDS`、`core/pool.py::_PUBLIC_NESTED_FIELDS` 同段登记同一 27 键清单。
- `target_date`、`run_mode` 早已在 pool 的其他用途白名单里，因此 pool 只追加 25 键；契约与接线文档明确写出「27 键清单 / pool 追加 25 键」，避免计数口径被误读成 25 或 27。
- 教训：三处白名单历史来源不同、键集不完全相同；「同段登记」指清单口径一致，不是三处机械写入相同行数。

## D4 只登记受控标量，机内 dict 映射明确排除

- `fund_flow_provider_by_symbol` 是逐票供应商归属的 **dict 机内映射**，不是标量；`sampling_rule`/`broad_error`/`error`/`error_frame`/`consumed_facts`/`u08_position_t`/`written`/`published_to_pool` 是描述文本、异常消息或机内键。
- 本段 27 键全部为 int / float / bool / 短枚举字符串 / ISO 时间戳 / `None`；`intraday_rank_failure_type` 只取 `type(exc).__name__`（与段 94 `index_failure_type` 同型），`fund_flow_history_status`/`fund_flow_calendar_status`/`intraday_rank_status`/`run_mode` 为 bounded 短枚举。
- 教训：延续段 95/96「白名单是最小暴露」口径；新增负向守卫固定「机内映射 + 自由文本仍被三层丢弃」，防止下一段顺手放宽。

## D5 不改 U13 单元判定，跨层截断口径沿用既有实现

- 本段**不改 `units/u13_fund_flow.py` 一行代码**：`status` 的 `success`/`partial` 判定表达式与 coverage 计数来源原样保留，行为测试里加静态断言守住这一边界。
- 治理摘要层 `_safe_coverage` 按既有口径不截断普通字符串（段 96 D5 已记），本段不因跨层一致性测试而收紧或放宽；pool 与 snapshot 的长串仍受 `_MAX_TEXT`（500）截断。
- 教训：可见性修复只碰白名单，不碰判定/评分；写跨层测试前先读各层净化实现。

## D6 边界与纪律

- 不改评分/阈值/策略/推荐逻辑、调度组/`UNIT_DEPENDENCIES`/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不关闭或编辑其他窗口 PR；不追改云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不构成买卖建议。
- 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / **下一次自然回执中 U13 coverage 诊断余量完整** / 生产验收，互不冒充；`be4e746c` 属段 97 合并前的运行，只作缺口实证、不作生效证据。
- 已知未做、下轮另立项：U30 24 键（需先确认是否有真实运行回执）、U26 18 键、U23 15 键、U24 12 键、U25 19 键等复盘/学习诊断键，且其中不少是嵌套结构；需逐一取证、单独立项。`22163013` 首次运行回执仍 UNKNOWN，不 `run_now`。
