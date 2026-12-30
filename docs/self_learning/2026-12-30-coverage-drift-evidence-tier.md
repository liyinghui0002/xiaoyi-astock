# 自我学习档案｜段 106：coverage 漂移证据分层只读对账

- **日期**：2026-12-30 23:22– +08
- **规则 ID**：`COVERAGE_DRIFT_EVIDENCE_TIER_001`
- **触发**：Owner「继续优化推进」，承接段 97 结尾与中央治理审视报告留下的「其余单元 coverage 顶层键逐一取证再单独立项」候选。
- **权威契约**：`docs/COVERAGE_DRIFT_EVIDENCE_TIER_CONTRACT.md`；**工程入口**：`ci/coverage_drift_evidence_audit.py`。

## D1｜困难：155 个未登记键不是 155 个待办

治理审视报告记「AST 探针提取 30 单元、368 个 coverage 顶层键、177 个未在 `ci/snapshot.py` 白名单」，段 97 结尾又把 U30/U26/U23/U24/U25 等列为下轮候选。本轮实测口径为 342 AST 键 / 155 未登记，但**真实回执中出现且未登记的键为 0**。若下一段 AI 直接照 AST 批量登记，就是段 95 明令的反模式：照抄 AST 全量、放宽自由文本与机内键白名单、把「未产生运行态历史」误修成「白名单漂移」。

## D2｜困难：反向也不能误判

「回执未见键」也不能反推「代码没上线/部署失败」——段 97 已证明要靠前序登记键在最新自然回执中是否可见来区分「白名单漂移」与「部署未生效」。U28 3 次运行只见 5 键（源码 32），是广域路径真实运行条件未触发，不是段 96 的登记没生效。

## D3｜解决思路：四维合成 + 分层，而不是扩项

按 `EVIDENCE_DRIVEN_PROGRESS_001` 先同步到最新 main `afc24417` 与 `runtime-data` `508d69e7`；把 **AST 源码键集 / 真实回执键集 / 白名单登记态 / 每单元自然运行次数** 合成一张只读视图，输出 `whitelist_gap` / `runtime_evidence_gap` / `no_receipt` / `aligned` / `unknown` 五类分层与重启条件。按 `RULE_TO_CALLSITE_CLOSURE_001` 接到 AGENTS、启动自检、preflight、workflow 四处真实入口。

## D4｜解决办法：只读零裁决视图

`ci/coverage_drift_evidence_audit.py`：AST 解析 `units/u*.py`（只取 `coverage = {...}` 与 `coverage["k"] = ...` 顶层键，不 import 单元）、`ci/snapshot.py` 的 `allowed` 集合；可选 `--receipts-dir` 只读扫描 `ci_*.json`；输出每单元 `ast_key_count` / `receipt_key_count` / `natural_runs` / `unregistered_ast_key_count` / `whitelist_gap_keys` / `tier` / `requires`。`adjudication=none`、tier 是分类不是裁决、fail-open、双负向、`market_all` 恒排除；`policy` 固化 `no_ast_bulk_registration` / `only_controlled_scalars` / `tiers_are_classification_not_verdict`。

## D5｜关键结论（踩坑）

1. **只有 `whitelist_gap` 才可立项**：真实回执出现且三层未登记的受控标量，按段 97 四项取证（源码键集/运行次数/回执键集/三层探针）对单单元立项，三层同段登记、排除 `sampling_rule`/`broad_error` 等自由文本，再走精确 HEAD CI 与授权合并。
2. **`runtime_evidence_gap` 与 `no_receipt` 等自然证据**，不触发人工运行、不判违规；U24/U25/U30/U08/U12 无回执属单元未产生真实运行态历史。
3. **`pool_public_nested` 计数口径**：AST 可见常量 379，运行时 `_PUBLIC_NESTED_FIELDS` 真实 394（多处 `update` 中的集合并集未计入 AST 常量），只作登记规模线索，不作精确键集断言或裁决。
4. **每次「继续」先重跑对账**：`runtime-data` 半小时内从 `b87dee5a` 前进到 `508d69e7`，用旧结论会漏证据。
5. 讨论稿/草图、workflow 测试路径引用都不作权威记录（承接段 105 三条防误判口径）。

## D6｜硬边界

未改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`PLANNED`、`ci/run_group.py`、**三层白名单任何一条**、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；未注册 U30、未启动 P6/P7；未编辑或合并其他窗口 PR（22 开放 PR 中 21 Draft）；不 `run_now`/dispatch/rerun/cancel；未改 6 个自动化任务 cron/status/prompt/触发器；未追改云仓 160 条推荐与 154 条 provenance、`index.jsonl`、digest、固定五节结构、成员表既有单元格值。

## D7｜保护与状态分层

行为测试 18 项、静态/双负向守卫覆盖契约八节、脚本只读形状（禁 `run_now`/dispatch/写操作）、精确输出键集、零裁决键、五类分层、四处接线与负向删除规则标记。契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 真实运行态历史 / 白名单登记 / 12-31 首次自然回执 / 每日自动执行生效 / 微信实收 / G5 验收 / 生产验收互不冒充。

## D8｜下轮接手

1. 读 `PROGRESS.md` 第一百零六段、契约、只读脚本、§48.5 三个续节与段 97/105 契约。
2. 每次「继续」重跑 `python ci/coverage_drift_evidence_audit.py --root . --receipts-dir <只读回执目录>`，先看 `summary.total_whitelist_gap_keys`。
3. 只有 `whitelist_gap` 出现才对单单元立项；`runtime_evidence_gap` / `no_receipt` 等自然证据，不批量扩项。
4. 12-31 08:30 后按段 104 R3 清单只读核对三席位首次自然回执，未到达一律 UNKNOWN。
5. U30 并线、P2/P7、阶段 2 schema、R4 架构能力仍需 Owner 单独授权。

> 本档案为只读知识登记，不构成合并授权、部署指令或生产变更。
