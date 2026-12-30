# 段 93 自我学习：板块资金快照可用性（稳定排序重试·原始失败码·排序口径）

- **日期**：2026-12-30
- **规则**：`SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001`（蓝图 §45.39，契约 `docs/SECTOR_FLOW_SNAPSHOT_AVAILABILITY_CONTRACT.md`）
- **触发**：段 92 后「继续优化推进」。回读 `runtime-data` 自然回执发现 U19 板块资金呼应自 12-28 有记录以来从未成功。

## D1 先发现「能力一直在，但结果一直是 false」

- 现象：`data/logs` 里 U19 共 6 条回执，`sector_flow_available` 全为 false/缺键、`sector_alignment_annotated` 恒 0；12-30 11:03 `provider_transport`、12-30 16:26 `snapshot_pagination`；`sector_flow_snapshot_rows=0`、`sector_industry_lookup_failed=10`。
- 教训：段 92 做「板块联动」时只对账了「读取器存在」，没有查「读取器在自然回执里是否成功过」。能力存在 ≠ 能力生效；下一段开工先看自然回执的 `*_available` 是否曾为 true。

## D2 只看分类看不到是哪一种分页失败

- `classify_sector_flow_failure` 把 `total_changed_during_pagination` / `pagination_incomplete` / `coverage_incomplete` 全归成 `snapshot_pagination`，回执只记类别，无法区分「要更多页」还是「去重后覆盖不全」还是「翻页间 total 漂移」。
- 处理：新增 `sector_flow_failure_code`（`sector_snapshot_failure_code(exc)` 原样错误文本截断 80 字符）进 U19 回执，不改既有类别与值域；根因由下一次自然回执判定，不臆测。

## D3 沙箱无法复现线上失败

- 直接对 `push2.eastmoney.com` 的只读 GET 被出口代理 HTTP 502，项目内 `fetch_json` 同理；无法确认是 total>300、动态排序漂移还是去重减少。
- 处理：不猜，先加「可分辨的诊断 + 有界的稳定排序重试」；状态分层写清「下一次自然回执才是证据」；不启用 THS 备用（需 Owner 显式映射，段 59 已定）。

## D4 稳定排序为什么可能有效

- 现状 `fid=f62, po=1` 按主力净额榜动态排序，翻页期间成员会漂移，跨页重复/缺失 → `coverage_incomplete` 或 `pagination_incomplete`；`fid=f12, po=0` 按板块代码升序，分页成员稳定，是分页失败的合理兜底。
- 保留默认动态路径，只在 `snapshot_pagination` 且 `stable_retry=True` 时重试一次；页数上限 `min(6, max(max_pages, stable_retry_max_pages))`，硬顶 6 页（600 行）以兼容「total 比预期大」的可能；稳定排序仍不完整仍抛错（fail closed）。

## D5 不给重试扩大权限面

- 传输失败（`provider_transport`）、字段缺失（`snapshot_field`）、响应错误（`snapshot_response`）**不重试**——重试只解决「分页不稳定」，不解决网络/字段问题。
- 不换源、不新增第二备用源、不改 `classify_sector_flow_failure` 值域、不改 `ci/sector_flow_diagnostics.py` 既有输出（`--probe` 仍只调一次默认路径）。
- 不改 `sector_flow_available` 判定、`sector_alignment_annotated` 计数、`fund_score_delta`：本段只让「读得到 + 读全 + 标明排序口径」。

## D6 新键必须进双白名单才会出现在回执

- `sector_flow_failure_code`、`sector_snapshot_order` 两个标量键同段登记 `ci/snapshot.py::_safe_ci_coverage` 与 `ci/governance_summary.py::SAFE_COVERAGE_FIELDS`；测试同时断言两个净化器保留键。
- U13 不加 coverage 键（避免回执面继续膨胀），只把排序口径写进板块事实 `quality.board_list_pagination_order`。

## D7 保留默认参数，防止改坏既有断言

- `eastmoney_sector_fund_flow_snapshot` 的默认 `stable_retry=False` 逐字保持既有行为；`_sector_snapshot` 内部重构后 `fid=f62`/`po=1` 与 `pagination_order`/`coverage_status` 字符串不变，既有 31 个测试全过。
- 新测试覆盖：稳定排序参数与标签、单次重试成功、传输不重试、重试仍不完整 fail closed、默认不重试、失败码截断、U19 两个新键、双白名单。

## D8 状态分层与遗留

- 已写契约 / 已接线 / 精确 HEAD CI / 已合并 / 云仓回写 / **下一次自然回执是否恢复** / 生产验收互不冒充。
- 若下一次自然回执仍 `sector_flow_available=false`：先看 `sector_flow_failure_code` 归一（分页→考虑页数上限或 total 口径；传输→网络/限流；字段→provider 字段变更），再决定是否立项；不在无证据时改评分、启用备用源或调调度。
- 另记：`runtime-data` 12-30 16:26 `ci_intraday` 回执含 U19 success，可作为段 91 台账 B4 的「下一交易日 `intraday` 自然回执」证据（已在台账补记，不改历史表）。
