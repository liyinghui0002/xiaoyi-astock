# 自我学习档案｜段 108 自然回执与交付链状态表只读对齐（2026-12-31）

规则 `RECEIPT_DELIVERY_CHAIN_ALIGNMENT_001`，契约 `docs/RECEIPT_DELIVERY_CHAIN_ALIGNMENT_CONTRACT.md`，工程入口 `ci/receipt_delivery_chain_alignment.py`。

## 触发与开工对账

Owner 04:47「继续优化推进」。主仓 `54010665`、云仓 `2b553ff9`、`runtime-data` **`9bcf8ef8`**（`52809554166`，02:08:03 +08，39 份回执，较段 107 +1）；22 开放 PR（21 Draft）/9 开放 Issue。段 106 `total_whitelist_gap_keys=0`、段 105 U30 9 gate 原状、段 107 `natural_run_receipt 0`，三视图在新回执下稳定——**上一段设的立项门槛没有被触发**，所以本段不是白名单登记。

## 学到的东西

1. **仓库自己承认的缺口最值得优先收口**：G1 `ci/delivery_chain_status.py` 的 `_early_stages` 明写 `upstream receipts not wired into this view yet`，前 7 阶段恒 `unknown`；§47.6 G3「12-30真实交付仍未形成闭环」、G5「未完成；不得以文档或测试代替生产验收」也一直挂着。自然回执已有组/阶段/交易日/单元终态，缺的只是把它们与同日官方简报汇合的只读视图，属授权面内。
2. **标题语义 ≠ 交付裁决**：12-31 02:08 的回执 `group=watchdog` / `phase=premarket` / `catchup_plan=["afterhours"]`，同批却产出「A股收盘复盘｜2026-12-31」简报，`运行模式：stale_or_nontrading`、`当日推荐合计 0`、`stale_input=false 2` / `stale_input=true 13`。把 `report_generated=ok` 或 `provider accepted` 读成微信实收/G3 闭环是误判；反向把 `stale_input=true` 读成生成失败也是误判。双负向守卫必须同时钉住两侧。
3. **AST 提取要覆盖 `AnnAssign`**：G1 的 `DELIVERY_STAGES: List[str] = [...]` 是带类型注解的赋值，第一版脚本只处理 `ast.Assign`，实测得到空阶段表；补 `ast.AnnAssign` 后才正确输出 12 阶段 / 前 7 upstream。这类"静默空结果"比抛异常更危险，测试必须显式断言 12 阶段。
4. **只读汇合不等于 G3 实现**：本段不改 G1、不改 reports/outbox、不碰 `core/notifications.py` 与 U27 通知链，只补「上游证据可一次回读」；G3/G5 的重启条件如实写进 `stage_evidence_gap`，微信实收仍须由用户确认，不从 provider 回执推断。
5. **数小时窗口也会前进**：段 107 的 `44198910`（38 份）到本段 `9bcf8ef8`（39 份）、main `c36a70e5` → `54010665`。每次「继续」先对账，用旧 SHA 会漏掉新回执与新报告。

## 本段实测汇合

| 项 | 值 |
|---|---|
| G1 | `DELIVERY_STAGES` 12 阶段、前 7 upstream、`upstream_receipts_wired=false` |
| 回执分布 | `group` watchdog 20 / intraday 4 / afterhours 3 / daily 3 / prelayout 3 / close 2 / premarket 2 / auction 2；`phase` afterhours 24 / premarket 7 / intraday 5 / close 2 / noon 1 |
| 当日对齐 | `premarket_vs_closing_title`、`g1_report_generated=ok`、`stale_input=false 2` / `true 13`、`recommendation_total=0`、`run_mode=stale_or_nontrading` |
| 最新回执 | `52809554166`、5 单元、62 coverage 键、`catchup_plan=["afterhours"]` |
| 裁决 | `adjudication=none`、`delivery_verdict=not_adjudicated` |

## 接线与验证

契约八节 + 只读脚本 + 行为 20 tests + 静态/双负向守卫 + AGENTS 规则段 + 启动自检段 + preflight REQUIRED_FILES（57 → 67/67）与两个必需标记元组（243/243 → 257/257）+ workflow 精确 paths（259 → 269）与两个专项步骤 + deployment 第二十一节 + 蓝图 §48.5 第五续节 + 权威索引 + PROGRESS 第一百零八段 + 自我学习档案 + 云仓资料权威回写。

## 下一段门槛

只有段 106 的 `summary.total_whitelist_gap_keys > 0` 才可按段 97 四项取证对单单元立项并三层同段登记受控标量。U30 并线须 Owner 单独授权后逐项核销段 105 的 G1–G9 再单独立项；12-31 08:30 后按段 104 R3 清单只读核对首次自然回执；G3 交付闭环、微信实收、G5 验收仍按 §47.6 挂着，不以文档或测试代替生产验收。代码在 main / 契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 自然回执到达 / 报告已生成 / outbox queued / provider accepted / 微信实收 / G3 交付闭环 / 当日有效推荐证据 / G5 稳定性验收 / 生产验收互不冒充。


## 段 108 证据驱动升级｜U30 投产准入核销（U30_PRODUCTION_ADMISSION_RECONCILIATION_001）

Owner 04:58「以上问题，你需要同时解决啊，不解决这个，U30还是无法实际投产啊」：段 105 的 3 个 gate 曾硬编码为 `not_observed` / `UNKNOWN` / `UNKNOWN`，段 106 只看 coverage 键，段 107 只补汇合视图，**判读链未闭环**。本段同时做两件事：① 在 `ci/u30_mainline_admission_audit.py` 内新增 `evidence_driven_phase_status`，把三项状态改为从 U30 蓝图文本标记判读（实测 `ci_synthetic_fixture_only` / `license_not_verified` / `not_started`），`static_status_eliminated=true`，段 105 守卫同步期望键集并新增 2 条禁止硬编码回归的静态守卫；② 新增 `ci/u30_production_admission_reconciliation.py`，把段 105/106/107/108 四张只读视图合成一张核销表，9 个 gate 各带 `evidence_source` / `evidence_tier` / `evidence_state` / `requires`。唯一契约 `docs/U30_PRODUCTION_ADMISSION_RECONCILIATION_CONTRACT.md`。

**证据驱动判读链已闭合，物理投产前置未到达**：`production_readiness.status=not_adjudicated`、`owner_authorization_required=true`，六项前置为 Owner 单独授权、P2 许可、P7 评审、U30 自然回执、G3 微信实收、G5 稳定性验收；不得以文档、契约、测试或只读视图代替生产验收（§47.6 G5 / §47.8）。`adjudication=none`、fail-open、双负向：既不把硬编码已消除/四视图已汇合报成 U30 已投产，也不因仍缺证据判代码未合入/部署失败/违规。不改 `registry.py`/`PLANNED`/`ci/run_group.py`/单元代码/三层白名单/调度/cron/Secret/Runner/通知/交易/U08/`runtime-data`，不注册 U30、不启动 P6/P7，不 `run_now`/dispatch/rerun/cancel。

## 2026-12-31｜跨日补跑必须贯通目标日期到报告消费者

- 触发：GitHub watchdog在次日凌晨为前一交易日执行`afterhours` catchup。调度层原始组摘要记录了`target_day`，但当时`run_units`没有把该日期传入U27；U27直接取系统当天日期，生成了错误日期的closing brief。
- 规则：任何跨日补跑，`target_day`必须从入口参数贯通至所有依赖目标日期的消费者；报告文件名、coverage、outbox事件日必须同源。当前最小修复只向U27传递，不擅自改变其他单元的日期语义。
- 安全：即使目标日补跑发生在次日凌晨，报告窗口门禁仍必须按真实当前时间执行；本次`report_window_before`正确阻止了凌晨入队，不得为补发而绕过窗口。
- 回归：测试必须同时断言(1)runner传入目标日；(2)系统日与目标日不同时，U27仍写目标日文件；(3)报告窗口关闭时outbox仍不入队。
- 验收：代码/测试通过不等于生产修复；需等下一次自然跨日catchup回执核对目标日文件、outbox状态和设备送达层级。

## 补充｜安全runtime-data回执曾丢失target_day（2026-12-31）

后续自然运行回读发现：虽然 \`ci/run_group.py\` 原始组摘要包含 \`target_day\`，但 \`ci/snapshot.py::_sanitize_ci_receipt\` 的安全白名单未保留该字段，故 runtime-data 中的净化组回执无法直接读取它。Run \`52865694560\` 的 U27 输出文件与 coverage.day 均为 \`2026-12-30\`，证明本次报告消费者日期正确；但这只能证明输出结果，不能证明持久化组回执字段完整。

修复规则与代码入口见 \`TARGET_DAY_SAFE_RECEIPT_001\`、\`ci/snapshot.py::_safe_ci_date\`、\`tests/test_snapshot_receipt_retention.py\` 和 \`docs/self_learning/2026-12-31-u27-target-day-safe-receipt.md\`。生产验收必须等新的自然runtime-data回执直接出现合法 \`target_day\`，再核对报告文件名、coverage.day和outbox日期一致；不得从文件名反推回执字段。
