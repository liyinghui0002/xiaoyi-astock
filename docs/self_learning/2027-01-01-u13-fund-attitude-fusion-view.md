# 自我学习箱｜全权决定推进、夹具确定性修复与 U13 资金证据全盘融合（2027-01-01）

> **署名：混元英钊**。触发：Owner 08:51 +08「继续优化推进，只要框架进度需要，经过验收的，不触碰红线的，你可以全权决定」；08:57 +08「对于U31需要的，你可以扩展同步到其他单元，比如U31需要资金验证，但是资金小单元目前还没做到，那你可以先帮其按这个小单元的设定综合全盘融合设定，去完善」。
> 本档案汇总段 120 / 段 121 的困难 × 解决思路 × 解决办法 × 防复发；只做只读核查、可验收优化与记录，不改生产行为、不替代 main 权威母版。

## 一、本轮交付

| 对象 | 内容 | 状态 |
|---|---|---|
| 夹具确定性修复（段 120） | `tests/test_calendar_clock.py` 1 行 + `tests/test_multi_ai_xiaoyi1_emit.py` 2 行，与 #518/#526/#527 字节一致 | 全量 3005 tests OK / 0 failures |
| 四方接线只读对账（段 120） | 精确 HEAD `git show` 计数 + 决定不接线的依据 + 可核销清单 | 报告已产出 |
| U13 融合视图（段 121） | `ci/u13_fund_attitude_fusion_view.py` + 契约 + 16 项守卫 | 87 行并列资金证据 |
| U31 可选消费（段 121） | `--fund-fusion` + `_fund_fusion_map()` + 5 项守卫（33→38 项） | 55/127 行获并列证据、主判定 0 变化 |
| 一览表/记录/接口 | PROGRESS 段 120/121、`docs/blueprint.md` §48.5 两段续节、四份契约/蓝图、deployment 第二十二节、两份报告、云仓摘要 | 已同步 |
| 大蓝图标记 | PR #525 §9 新增 M-16 / M-17 与 O21–O28 | 本段同步 |
| 精确 HEAD CI | 另段补记，本地验收不冒充 CI | 待回执 |
| 合并 / 注册 / 调度 / 部署 / 生产验收 | 均未由本档案宣称完成 | 待 Owner 决策 |

## 二、困难 × 解决思路 × 解决办法 × 防复发

### 困难 1｜「全权决定」授权边界容易越界
- **现场**：授权措辞宽泛（框架进度需要、经过验收、不触碰红线），但历史待决策项含调度、main 母版、注册、部署等红线级事项。
- **解决思路**：把授权拆成**三项同时满足**的判定表，并显式列出「明确不在本轮范围」清单，逐项对照 M-00 / M-13 / 不写 main / 不复活 #519 加权排序。
- **解决办法**：只做① 3 行测试夹具确定性修复、② 四方接线**只读**对账；后者还明确「决定不接线」而非「接线后补说明」。
- **防复发**：授权类推进一律先写授权三判定与排除清单，再做代码；报告 §一保留判定表可复核。

### 困难 2｜覆盖他人认领共享文件会造成集成冲突
- **现场**：3 行修复落在 `tests/test_calendar_clock.py` 与 `tests/test_multi_ai_xiaoyi1_emit.py`，这两个文件被 #518/#526/#527 三方认领。
- **解决思路**：先拉三个 PR 的 patch 做字节比对，判断是「新造语义」还是「已验收的同一修复」。
- **解决办法**：确认三方 patch 逐字节一致后复用，合并时收敛为同一修复、不制造新差异；不合并任何 PR、不写 main。
- **防复发**：对认领文件先回读各分支精确 HEAD 的 patch；相同改动才复用，不同改动一律避让。

### 困难 3｜四方接线易变成 #519 Review 禁止的「各自独立绿勾」
- **现场**：#519 `6d9c2259` 已在 AGENTS / preflight / 启动自检 / workflow 登记 `UNIFIED_RESONANCE_SCREEN_001`（1/3/2/1），main 与 #532 四文件均无 U31 登记。
- **解决思路**：读 Review 第二条原文与 AGENTS §746 共享文件单写者纪律，判定单独追加就是违规。
- **解决办法**：**只读显式对账**，用 `git show` 计数并把契约 §五 4 项清单固化为可核销证据；不追加规则 ID、不触碰四类文件。
- **防复发**：把「对账」与「接线」分成两个状态层，报告标题与 PROGRESS 都明确「决定不接线」；待集成 HEAD 再核销。

### 困难 4｜U31 资金验证缺口被误判为「U13 单元没实现」
- **现场**：U31 127 行里 117 行 `fund_support=not_observed`，直觉会以为 U13 没产出资金能力。
- **解决思路**：先做只读数据核查，区分「能力缺失」与「证据未被融合」。
- **解决办法**：确认 `fund_flow_daily/2026-12-31` 已有 10202 条事实、`core.fund_attitude.build_symbol_attitudes` 既有单一语义源可用；U31 只是**只读 U13 `active` 10 行**，未消费公共事实。定位为融合缺口而非实现缺口。
- **防复发**：先列「证据来源 / 现状 / 消费情况」三栏核查表再动手，避免重造已存在的能力。

### 困难 5｜按 U13 设定融合时容易新造第二套语义
- **现场**：U13 细化蓝图与 `U13_FUND_FACT_QUALITY_CONTRACT.md` 已定义窗口聚合、五态、板块呼应、时间证据分层；若另写分类会破坏单一语义源。
- **解决思路**：契约 §三先列「U13 既有设定 → 复用位置 → 本视图如何处理」，再列「不重造」清单。
- **解决办法**：全部经 `core.fund_attitude` 的 `classify_fund_attitude` / `build_symbol_attitudes` / `classify_sector_flow_alignment`，窗口聚合由 `build_symbol_attitudes` 内部复用 `units.u13_fund_flow_windows`。
- **防复发**：静态守卫 `test_reuses_single_semantics_sources` 断言源码含这些函数名与 `core.fund_attitude`。

### 困难 6｜融合视图可能反向成为 U31 前置门槛（M-13 红线）
- **现场**：M-13 要求「综合层只消费各单元已产出的结果，不反向成为各单元的前置门槛」，M-00 禁止 U31 控制/参与上游自我选票机制。
- **解决思路**：把「非门禁」做成可核验恒值与 bounded 早退，而非只写在说明里。
- **解决办法**：`not_a_u31_prerequisite=True` / `modifies_u13_selection=False` / `fund_fusion_is_gate=False` / `fund_fusion_does_not_change_attitude=True`；`--fund-fusion` 缺省关闭，四种异常状态均早退且矩阵仍 `matrix_ready`；启用时只在 `fund_support` 并列追加 `fusion`，不改 `attitude` 主判定、不改 `ticket_arrival`。
- **防复发**：5 项 U31 消费守卫逐条断言缺省不变、主判定不变、bounded 早退、字段描述性、治理恒值。

### 困难 7｜PIT 与 UNKNOWN 纪律在历史重建事实下容易失守
- **现场**：`fund_flow_daily` 是历史多日序列，`time_evidence_tier` 等新字段为 `None`，容易把采集时间冒充源端时间或把缺窗口补零。
- **解决思路**：沿用 U31 `price_shape` 已验证的 PIT 纪律与 U13 契约的「缺日不补零」。
- **解决办法**：只取 `data_date <= --data-date` 且质量合格的最新事实，`excluded_future` / `excluded_quality` 分列；`knowledge_mode=public_history_reconstruction`、`source_timestamp_state=missing`、`pit_eligible_claim=False`；`insufficient_data` 净额为 `None`、`sector_flow_unknown` 诚实标注。
- **防复发**：守卫 `test_latest_fact_is_pit_bounded` 与 `test_unknown_is_not_padded_with_zero`（注意 `False == 0` 陷阱，只检查净额字段）。

### 困难 8｜守卫误报：`False == 0` 与中文「非排名」
- **现场**：`assertNotIn(0, dict.values())` 命中 `sustained=False`；`assertNotIn("排名", markdown)` 命中标题「非评分、非排名、非门禁」。
- **解决思路**：守卫应检查**具体语义字段**与**具体列名**，不用宽泛等值/子串。
- **解决办法**：改查 `net_3d`/`net_5d`/`net_pct_of_turnover_5d` 不为 0 且非 bool；Markdown 守卫改查 `| 排名 |` 等列式表达并保留「非评分、非排名、非门禁」正面断言。
- **防复发**：与 U31 既有 `test_markdown_has_no_score_column` 写法对齐；守卫失败先判断是否守卫自身过严，不改生产代码迁就。

## 三、状态分层

只读核查 / 授权三判定 / 3 行夹具修复 / 本地全量全绿 / 四方只读对账 / 按 U13 设定融合 / 融合视图代码 / 16 项守卫 / U31 可选消费 / 5 项消费守卫 / 本地 3026 tests OK / 文档与接口同步 / 云仓摘要 / 精确 HEAD CI / 已合并 / 四方接线执行 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 生产验收互不冒充。

**双负向**：CI 全绿不等于已合并、已注册、已调度、已部署或架构审查通过；87 行与 22 个 `fund_backed` 不等于 U13 已改变选票、U31 已启用评分或 M-00 到达条件已满足；`sector_flow_unknown` / `insufficient_data` 不等于资金不认可或板块无资金流；只读对账不等于四方接线已核销，融合视图不等于 U31 前置门槛。
