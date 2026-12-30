# 段 96 自我学习：回执层受控标量覆盖对齐（U27 简报·U28 盘前布局·三层白名单）

- **日期**：2026-12-30
- **规则**：`RECEIPT_COVERAGE_ALIGNMENT_001`（蓝图 §45.42，契约 `docs/RECEIPT_COVERAGE_ALIGNMENT_CONTRACT.md`）
- **触发**：段 95 后「好，继续」。段 95 在 PROGRESS 与自我学习档案里明确另立「回执层 U27/U28 其余 coverage 键在 `ci/snapshot.py` 也被丢弃」——本段就近核实并一次性收口，不重做段 94/95。

## D1 三层漂移要分方向：段 95 是「公开层缺」，本段是「回执层本身缺」

- 段 94 修「回执层 `coverage={}`」，段 95 修「回执层已登记、pool/治理摘要缺键」，本段修「**回执层 `ci/snapshot.py::_safe_ci_coverage` 的 `allowed` 从没登记过**」。
- 三层链路：`units/*.py` 返回 coverage → `ci/snapshot.py::_safe_ci_coverage`（回执层）→ `ci/governance_summary.py::_safe_coverage`（治理摘要层）→ `core/pool.py::safe_public_payload`（公开池层）。任何一层缺登记，下游两层即使补了也拿不到值，所以**三层必须同段登记**。
- 教训：同一个「白名单漂移」现象，漂移发生的**层**不同、修法相同；先定位是哪一层，再动手。

## D2 用 AST 精确取顶层键，正则会把嵌套字典的键也抓进来

- 首次用正则 `(?:"coverage"\s*:\s*\{|coverage\s*=\s*\{)(.*?)\n\s*\}` 扫描，得到 388 键、318 个「回执层丢失」——严重虚高，因为跨越了嵌套字典，把 `boxes`/`notes`/`publish` 内部的行字段也当成 coverage 键。
- 改用 `ast.parse` + `ast.Dict.keys` 只取字面量字典的**顶层**字符串键：30 单元、262 键，其中 193 键未登记。这才可与回执实际出现的键逐单元对照。
- 教训：判断「哪些键被净化器丢掉」时，先保证提取出的键集与净化器输入是同一层级；否则结论是噪声。

## D3 实证：`u27` 10→2、`u28` 32→5

- `u27_display` 源码 coverage 10 键，34 份历史回执只见 `day`、`file` 两键；`u28_pre_layout` 源码 32 键，回执只见 `fact_date`、`kline_ok`、`kline_fail`、`broad_path_status`、`broad_snapshot_rows_written` 五键。
- 三层白名单对 32 个受控标量键探针重扫 **32/32 全丢**。被剥掉的诊断包括：简报覆盖单元数、新鲜/陈旧/未知单元数、通知 outbox 状态与报告类型、全市场扫描完成率、K 线覆盖率、广域路径预算与复用数、输出箱计数、U29 上下文可用性。
- 教训：回执里「只见 2 键」不等于「单元只产出 2 键」；对照源码 coverage 构造块才知道丢了什么。

## D4 不照抄 193 键全量，只登记 32 个受控标量

- AST 全仓 262 键中 193 个未登记，跨 30 单元；但其中大量是复合对象（`fact`/`boxes`/`notes`）、描述文本（`sampling_rule`）、异常消息（`broad_error`/`index_error`）与机内键（`error`/`error_frame`/`consumed_facts`/`u08_position_t`/`written`/`published_to_pool`）。
- 处理：只登记 U27 八键 + U28 二十四键，全部是 int/float/bool/短枚举/`None`，恰是 `_safe_ci_coverage` 既有标量接受分支覆盖的类型；`sampling_rule`、`broad_error` 明确排除，并写负向守卫断言。
- 教训：段 95 的「不要照抄回执 `allowed` 全量」在本段升级为「不要照抄源码 coverage 全量」；白名单是**最小暴露**，不是同步全部字段。

## D5 治理摘要层不截断普通字符串，不要顺手改它

- 新测试最初断言三层都把 900 字符串截到 ≤500，治理摘要层 FAIL：`ci/governance_summary.py::_safe_coverage` 只对 `file` 截 240、`market_all` 嵌套值限 256，普通字符串原样保留。
- 处理：不改净化逻辑（超出本段范围），把测试改为「pool/snapshot 既有截断能力不放宽，治理摘要按既有口径只断言键存在」。
- 教训：写跨层一致性测试前先读各层净化实现，别把某一层的能力当成全链路约定。

## D6 边界与纪律

- 不改任何单元 `status` 判定/计数、评分/阈值/调度组/`UNIT_DEPENDENCIES`/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不改 U27 双重 opt-in 与 U28 广域路径/top80 逻辑；不 `run_now`/dispatch/rerun/cancel。
- 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 下一次自然回执中 U27/U28 coverage 完整 / 生产验收，互不冒充；18:37 +08 回读 `runtime-data` 仍 `29d9eef`（17:39 prelayout 为最新），当日工作日已过、无新回执可验。
- 已知未做、下轮另立项：其余单元（U13 28 键、U30 24 键、U26 17 键、U23/U24/U25 等）coverage 顶层键在 `ci/snapshot.py` 仍被丢弃，需逐一取证、单独立项，不在一段里大批量扩大范围。
