# 自我学习档案｜段 105：U30 并线准入只读对账 + coverage 生效证据登记

- **日期**：2026-12-30 22:44– +08
- **规则 ID**：`U30_MAINLINE_ADMISSION_AUDIT_001`
- **触发**：Owner「好，现在你去接管！把剩下的工作全部弄完」，承接「U30 还不具备并入主线？」的只读事实核对。
- **权威契约**：`docs/U30_MAINLINE_ADMISSION_CONTRACT.md`；**工程入口**：`ci/u30_mainline_admission_audit.py`。

## D1｜困难：容易被误读的「29 + 1」

29 个已注册实现单元（U01–U29）与第 30 个 U30 研究原型并存，但 U30 的代码、专属蓝图、测试、审计、PIT 引擎核心都已随多个 PR 进入 main。上传的治理草图又把 U30 画进「各业务单元独立运行层（U01…U30）」与「U30 跨单元研究单元」。接手 AI 面对「代码在 main + 草图入图」极易宣告 U30 已并入主线，而 §46.10 红线、§47.4 不授予中央控制权、§47.8 只批准架构方向、§47.6 G5 不得以文档或测试代替生产验收都还在。

## D2｜困难：证据到达却仍挂在 UNKNOWN

段 96/97/104 结尾都写「生效证据待下一次自然回执」，`runtime-data` 长期停在 `be4e746c`。本轮开工对账发现它已前进到 `b87dee5a`（`52771959657`，22:40:48 +08），且主仓 main 也新增 `ed797c6` 自动报告产出。若不重新对账就按旧结论继续挂 UNKNOWN，等于把已核实事实当缺口；若直接宣告「每日自动执行生效」又是扩权解释。

## D3｜解决思路：先对账、再拆缺口、只做只读收口

按 `EVIDENCE_DRIVEN_PROGRESS_001` 同步双仓并逐项回读；按 `RULE_TO_CALLSITE_CLOSURE_001` 把口径接到真实入口；按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 不把讨论稿当现行方案。把「全部弄完」拆成：授权面内能收口的（契约/只读视图/测试/接线/生效证据登记）与物理上未到达或需 Owner 单独授权的（12-31 首跑、微信实收、G5、P2/P7、身份认证/物理隔离、U30 并线），后者如实保留 UNKNOWN，不冒充完成。

## D4｜解决办法：一张零裁决只读视图

`ci/u30_mainline_admission_audit.py`：AST 解析 `registry.py`（不 import，避免副作用）、`ci/run_group.py`，文本读取 U30 蓝图与主蓝图红线，可选只读扫描 runtime-data 展开目录；输出 G1–G9 九项 `gate_items`，每项只有 `key/title/status/evidence/requires`。`adjudication` 恒 `none`、`admission_verdict` 恒 `not_adjudicated`；缺文件/解析失败降 `unknown`/`not_observed`/`absent`，绝不抛异常；`workflow_reference_note` 明确测试路径 ≠ 运行组或调度。契约八节固化三条防误判口径。

## D5｜解决办法：生效证据按粒度登记，不扩权

对 `ci_close_20261230_223901_690969_52771959657.json` 的 4 单元 64 个 coverage 顶层键逐一跑 `ci/snapshot.py::_safe_ci_coverage`、`ci/governance_summary.py::_safe_coverage`、`core/pool.py::_safe_nested`：丢弃 0 / 0 / 1（仅 `market_all` 嵌套 dict，由 `_safe_public_tree` 处理）。U13 48 键含段 97 的 27 键、U27 10 键含段 96 的 8 键 → 段 96/97/104 的 **coverage 可见性生效证据**已核实。明确不证明：U28 coverage（close 组不含该单元）、每日自动执行生效、身份认证/物理隔离/生产验收、12-31 三席位首次自然回执。

## D6｜保护：双负向守卫 + 状态分层

行为测试 23 项、静态/双负向守卫覆盖契约八节、脚本只读形状（禁 `run_now`/dispatch/写操作）、精确输出键集、零裁决键、四处接线、workflow 专项步骤与负向删除规则标记。既不把「源码在 main」「草图入图」「workflow 测试路径」报成已注册/已调度/已生产运行，也不因缺声明判 U30 不存在或违规。

## D7｜硬边界

未改 U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、`PLANNED`、`ci/run_group.py`、调度组/cron/Secret/Runner/通知/交易/U08/`runtime-data`；未注册 U30、未启动 P6/P7；未编辑或合并其他窗口 PR（22 开放 PR 中 21 个 Draft）；未 `run_now`/dispatch/rerun/cancel；未追改云仓 160 条推荐与 154 条 provenance、`index.jsonl`、digest、固定五节结构、成员表既有单元格值。

## D8｜下轮接手

1. 读 `PROGRESS.md` 第一百零五段、契约、只读脚本、§48.5 两个续节与段 104 契约。
2. 每次「继续」重跑 `python ci/u30_mainline_admission_audit.py --root .`；U30 回执用 `--runtime-tree` 只读展开目录。
3. 12-31 08:30 后按段 104 R3 清单只读核对三席位首次自然回执，未到达一律 UNKNOWN。
4. U30 并线须 Owner 单独授权 → 逐项核销 G1–G9 → 单独立项走五道门与授权合并；不得以文档或测试代替生产验收。

> 本档案为只读知识登记，不构成合并授权、部署指令或生产变更。
