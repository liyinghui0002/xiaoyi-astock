# 自然回执与交付链状态表只读对齐契约（RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001）

> 唯一权威契约；工程入口 `ci/receipt_delivery_chain_alignment.py`；模式 `read_only_zero_adjudication_fail_open`（只读、零裁决、fail-open）。
> 第一百零八段，2026-12-31。Owner 04:47「继续优化推进」；沿用 07:28 +08「授权你 Owner」与 `SANDBOX_PASS_MERGE_WITHOUT_PROD_DATA_001` 的代行合并决策，不扩张生产副作用。

## 一、对账与实测

开工只读对账（04:47 +08）：

| 对象 | 实测 |
|---|---|
| 主仓 main | `54010665`（`reports: 自动运行产出 2026-12-30T18:08Z`，02:08 +08），PROGRESS 顶部段 107 |
| 云仓 main | `2b553ff9`（段 107 资料权威回写） |
| `runtime-data` | **`9bcf8ef8`**（`52809554166`，02:08:03 +08），`data/logs/ci_*.json` **39 份**（较段 107 的 38 份 +1） |
| 新增自然回执 | `ci_watchdog_20261231_020759_993917_52809554166.json`：`group=watchdog`、`phase=premarket`、`status=done`、`trade_day=true`、`trade_day_status=true`、`catchup_plan=["afterhours"]`、5 单元（u13 48 / u22 1 / u23 1 / u26 2 / u27 10 个 coverage 顶层键，共 62） |
| 同批自动报告 | `reports/closing_brief_2026-12-31.md`（138 行）：标题「A股收盘复盘｜2026-12-31」、「当日有效来源」空、`运行模式：stale_or_nontrading`、`当日推荐合计 0`、`stale_input=false 2` / `stale_input=true 13` |
| 开放对象 | 22 个开放 PR（21 Draft）/ 9 个开放 Issue，16:00Z 后无新增 PR |
| 段 106/105/107 视图 | `total_whitelist_gap_keys=0`、U30 9 gate 原状（无自然回执）、P0–P7 `natural_run_receipt 0`；三视图在新回执下稳定 |
| G1 | `ci/delivery_chain_status.py` 的 `DELIVERY_STAGES` 12 阶段，前 7 阶段 `_early_stages` 恒 `unknown`，evidence 为 `upstream receipts not wired into this view yet` |

39 份回执分布：`group` = watchdog 20 / intraday 4 / afterhours 3 / daily 3 / prelayout 3 / close 2 / premarket 2 / auction 2；`phase` = afterhours 24 / premarket 7 / intraday 5 / close 2 / noon 1；`catchup_plan` = afterhours 9 / close 4 / premarket 4 / intraday 3 / daily 2 / prelayout 2。

## 二、真实缺口

**G1 自述「上游回执未接入本视图」**：交付链状态表把 `planned` / `trigger_observed` / `run_started` / `unit_terminal` / `facts_published` / `output_published` / `consumer_receipt` 七阶段恒定为 `unknown`，只能从 `report_generated` 起按「文件存在」给出 `ok`。而 39 份自然回执已经携带组、阶段、交易日、单元终态与 catchup_plan，却没有一张视图把它们与同日官方简报对齐。

后果是双重的：12-31 02:08 的 `phase=premarket` watchdog 回执同批产出标题为「A股收盘复盘」的简报，接手 AI 既可能把「简报存在 / `report_generated=ok` / `provider accepted`」读成 §47.6 G3 交付闭环、微信实收或当日有效推荐证据，也可能因 `stale_input=true 13`、「当日有效来源」为空把简报读成生成失败、部署失败或违规。§47.6 明确 G3「12-30真实交付仍未形成闭环」、G5「未完成；不得以文档或测试代替生产验收」，并规定「用户微信实收 ← 唯一不可降级验收锚点【G3】」。

本段补的是**只读证据汇合**（G1 上游证据面），不是 G3 闭环实现、不是通知/outbox 修复、不是报告生成逻辑变更，也不是新的裁决或挂项。

## 三、对齐定义与重启条件

`ci/receipt_delivery_chain_alignment.py`（`--root . --runtime-tree <只读 runtime-data 展开目录> [--day YYYY-MM-DD]`）输出四块只读证据：

1. `g1`：AST 提取 `DELIVERY_STAGES`（12 阶段）、`upstream_stages`（前 7）、`upstream_receipts_wired`（当前 false）；**不 import、不修改 G1**。
2. `receipts`：每份回执的 `group` / `phase` / `status` / `trade_day` / `trade_day_status` / `catchup_plan` / `workflow_run_id` / `unit_count` / `unit_ids` / `unit_statuses` / `coverage_key_count`，并汇成 `group_counts` / `phase_counts` / `catchup_plan_counts`；不验证 Run/SHA 真实性。
3. `alignment`：按目标日（缺省最新回执日）把当日回执与 `reports/closing_brief_{day}.md` 对齐，输出 `receipt_phases`、`latest_receipt`、`report`（标题 / `stale_input_true` / `stale_input_false` / `recommendation_total` / `run_mode`）、`g1_report_generated`、`phase_report_alignment`、`requires`。四类 `phase_report_alignment`：`premarket_vs_closing_title`（本轮实测）、`afterhours_vs_closing_title`、`report_absent`、`title_phase_unclassified`；它是**语义分类不是裁决**。
4. `stage_evidence_gap`：`upstream_stage_count=7`、`upstream_receipts_wired=false`、G3 与 G5 重启条件；前 7 阶段恒 unknown 是 G1 自述的观测边界，不是违规判定、不是部署失败。

**G3 重启条件**：贯通 U13/U14 → 消费单元 → U27 → outbox → 渠道回执，区分 `accepted` / `provider delivered` / `user confirmed`；`unknown` 不冒充成功，微信实收是唯一不可降级验收锚点。**G5 重启条件**：多个交易日真实运行、逐层对账无静默漏项；不得以文档或测试代替生产验收。本段不触发任何运行、不查询渠道状态、不推进 G3/G5。

## 四、为什么只做只读对齐

- **不动生产面**：不改 `ci/delivery_chain_status.py`（G1）、`reports/`、`reports/notifications/outbox/`、`core/notifications.py`、U27 展示与通知链、评分/阈值/调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`。
- **不冒充状态**：`report_generated=ok` 只表示文件存在；`provider accepted` 不是送达；用户侧确认绝不从 provider 回执推断（G1 既有 STATUS-LAYERING 口径）。
- **fail-open**：缺 G1 文件、缺回执目录、缺简报、JSON 解析失败分别降级为 `parse_status=missing/parse_failed`、`scanned_files=0`、`report_absent`、`parsed_records` 跳过坏文件，不抛异常、不伪造成功。
- **AST 不 import 单元/注册表/G1**：`DELIVERY_STAGES` 用 `ast.parse` 同时支持 `Assign` 与带类型注解的 `AnnAssign`；本轮实测曾因只处理 `Assign` 得到空阶段表，已修正为 12 阶段。

## 五、行为与保护

- **零裁决**：`adjudication=none`、`delivery_verdict=not_adjudicated`；`policy` 固化 `no_g1_mutation`、`no_report_or_outbox_mutation`、`title_semantics_not_equal_delivery_verdict`、`stale_input_not_equal_failure`、`upstream_evidence_not_equal_g3_closure`。
- **双负向守卫**：既不把「简报存在 / G1 `report_generated=ok` / `provider accepted`」报成 G3 交付闭环、微信实收或当日有效推荐证据；也不因 `phase=premarket`、`stale_input=true` 或「当日有效来源为空」把简报判成生成失败、部署失败或违规。
- **回执线索不作验收**：`workflow_run_id`、`catchup_plan`、`coverage_key_count` 只是只读摘要，不验证 Run/SHA 真实性，不等于渠道回执或验收结论。
- **状态分层**：代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 自然回执到达 / 报告已生成 / outbox queued / provider accepted / 微信实收 / G3 交付闭环 / 当日有效推荐证据 / G5 稳定性验收 / 生产验收 **互不冒充**。

## 六、硬边界与状态分层

不改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`PLANNED`、`ci/run_group.py`、三层白名单、段 105/106/107 脚本、G1 脚本、报告与 outbox、`core/notifications.py`、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；未注册 U30、未启动 P6/P7；未编辑或合并其他窗口 PR；不 `run_now`/dispatch/rerun/cancel；未改 6 个自动化任务 cron/status/prompt/触发器；未追改云仓 160 条推荐与 154 条历史 provenance、`index.jsonl`、digest、固定五节结构、成员表既有单元格值；不构成买卖建议。

## 七、接手清单

1. 每次「继续」先重跑 `python ci/receipt_delivery_chain_alignment.py --root . --runtime-tree <只读 runtime-data 展开目录>`，并同跑段 105/106/107 三个只读视图；`runtime-data` 与 main 可能在数小时内前进，不得沿用旧 SHA 或旧结论。
2. 先看 `alignment.phase_report_alignment` 与 `stage_evidence_gap.upstream_receipts_wired`；仍为 `premarket_vs_closing_title` / `false` 时，不得宣称 G3 闭环、微信实收、G5 验收或当日有效推荐已成立。
3. 12-31 08:30 后按段 104 R3 清单只读核对首次自然回执；微信实收须由用户确认，不从 provider 回执推断。
4. 只有段 106 的 `summary.total_whitelist_gap_keys > 0` 才可按段 97 四项取证对单单元立项；U30 并线须 Owner 单独授权后逐项核销段 105 的 G1–G9 再单独立项。

## 八、验证

- `tests/test_receipt_delivery_chain_alignment.py`：行为测试（G1 阶段提取含 `AnnAssign`、回执摘要、简报标记、四类对齐、fail-open、零裁决、双负向、JSON 可序列化）。
- `tests/test_receipt_delivery_chain_alignment_contract.py`：契约静态守卫与双负向守卫（脚本不得改 G1/报告/outbox、不得触发运行、必须声明模式与状态分层）。
- `ci/xiaoyi_full_mode_preflight.py` REQUIRED_FILES 与两个必需标记元组、`.github/workflows/test-pre-layout.yml` 精确 paths 与两个专项步骤、AGENTS 规则段、启动自检段、`docs/deployment.md` 第二十一节、`docs/blueprint.md` §48.5 第五续节、`docs/DOCUMENT_AUTHORITY_INDEX.md`、`PROGRESS.md` 第一百零八段、自我学习档案、云仓资料权威回写。
- 全量单测 + preflight + manifest + 精确 HEAD CI（两项 check-runs 全 success）+ 授权合并 + 合并后 main 复验 + PROGRESS 回执 + 云仓写后回读。
