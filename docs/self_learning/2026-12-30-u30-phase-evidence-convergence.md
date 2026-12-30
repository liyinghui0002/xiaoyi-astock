# 自我学习档案｜段 107 U30 阶段证据等级汇合只读对账（2026-12-30）

规则 `U30_PHASE_EVIDENCE_CONVERGENCE_001`，契约 `docs/U30_PHASE_EVIDENCE_CONVERGENCE_CONTRACT.md`，工程入口 `ci/u30_phase_evidence_convergence.py`。

## 触发与开工对账

Owner 23:38「继续U30优化推进」。主仓 `c36a70e5`、云仓 `fce7d752`、`runtime-data` **`44198910`**（`52781973000`，23:35:09 +08，38 份回执），半小时内从 `508d69e7` 又前进一次；回执内容与全树均无 `u30_cross_board`。22 开放 PR（21 Draft）/9 开放 Issue。段 105 视图：UNITS/PLANNED 各 29 且无 U30，9 gate 中 P6/P2/P7 为 `not_observed`/`UNKNOWN`、`redline_46_10=declared`。段 106 视图：U30 `no_receipt`（24 AST 键 / 23 未登记 / 0 自然运行）、全局 `total_whitelist_gap_keys=0`。

## 学到的东西

1. **「继续 U30 推进」不等于「注册 U30」**：U30 蓝图 28 节里 P0–P7 的 PR 合并 SHA、Actions Run、一次性探针、合成 fixture 烟测都已详细记录，但注册/运行组/调度/P2 许可/P7 评审/自然回执全部未到。缺的是**准入证据与 Owner 单独授权**，不是代码质量，也不是文档量。此时任何注册动作都是越过硬边界。
2. **文档里的「已合入 / SUCCESS / 通过 CI / 已验证」是高风险歧义源**：这些词描述的是**代码/测试/共享引擎合入 main 并过 CI**，不是 U30 已自然运行或已并线。段 105 gate 视图里 `mode_test_natural_run`、`p2_data_license`、`p7_production_review` 甚至还是硬编码静态状态；段 106 只看 coverage 键。三张视图互补但都不表达「阶段证据等级」，接手 AI 容易从散文里读出错误结论。
3. **解决办法是补证据等级语义，不是补裁决**：把 P0–P7 的 `evidence_tier` 分成 `ci_synthetic_fixture` / `one_off_read_only_probe` / `merged_in_main_code_or_test` / `blueprint_declared_only` / `natural_run_receipt` / `unknown` 六类，附 `tier_markers`、`evidence_refs`、`restart_condition`；`adjudication=none`、tier 是分类不是裁决。
4. **`runtime-data` 十分钟就能前进一次**：段 105 的 `b87dee5a` → 段 106 的 `508d69e7` → 本段 `44198910`。每次「继续」先重跑对账，用旧 SHA 或旧结论都会漏证据。
5. **coverage 预分类 ≠ 白名单登记**：U30 24 个 AST 键里 1 个已登记（`as_of`）、22 个受控标量候选、1 个机内键（`central_score_or_vote`）。段 106 已证明全局 `whitelist_gap=0`，所以本段只做 `registration_performed=false` 的候选划分，不改三层白名单任何一条；照 AST 批量登记就是段 95 反模式。
6. **双负向同样重要**：既不把蓝图声明/CI fixture 报成已并线，也不因缺自然回执把 U30 判成代码未合入、部署失败或违规。`not_observed` 恒附「不判违规、不触发任何运行」。

## 本段实测汇合

| 项 | 值 |
|---|---|
| 回执扫描 | 38 份、`status=not_observed` |
| 证据等级 | `ci_synthetic_fixture 1`（P6）/ `merged_in_main_code_or_test 2`（P3、P5）/ `blueprint_declared_only 5`（P0/P1/P2/P4/P7）/ `natural_run_receipt 0` |
| coverage 预分类 | `registered 1 / controlled_scalar_candidate 22 / excluded_free_text_or_internal 1`，`registration_performed=false` |
| 裁决 | `adjudication=none`、`admission_verdict=not_adjudicated` |

## 接线与验证

契约八节 + 只读脚本 + 行为 19 tests + 静态/双负向守卫 + AGENTS 规则段 + 启动自检段 + preflight REQUIRED_FILES（52 → 57/57）与两个必需标记元组（239/239 → 243/243）+ workflow 精确 paths（254 → 259）与两个专项步骤 + deployment 第二十节 + 蓝图 §48.5 第四续节 + 权威索引 + PROGRESS 第一百零七段 + 自我学习档案 + 云仓资料权威回写。

## 下一段门槛

只有段 106 的 `summary.total_whitelist_gap_keys > 0` 才可按段 97 四项取证对单单元立项并三层同段登记受控标量。U30 并线须 Owner 单独授权后逐项核销段 105 的 G1–G9 再单独立项；12-31 08:30 后按段 104 R3 清单只读核对首次自然回执，不提前宣告完成。契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / CI 合成 fixture / 一次性只读探针 / 蓝图声明 / 自然运行回执 / U30 注册 / 调度组接入 / P2 许可 / P6 自然运行 / P7 生产评审 / 微信实收 / G5 验收 / 生产验收互不冒充。
