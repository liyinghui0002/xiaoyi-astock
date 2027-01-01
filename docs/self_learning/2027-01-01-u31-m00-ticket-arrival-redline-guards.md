# 自我学习箱｜U31「继续优化推进」M-00 红线代码级可核验落地与负向守卫（2027-01-01）

> **署名：混元英钊**。触发：Owner 08:06 +08「继续优化推进」（断点续传）；沿用 07:45 +08 Owner 授权、唯一红线 M-00、M-12 口径一致化、M-13「U31 自动遵循 GPT 设置原始要求」。
> 本档案汇总段 116 的困难 × 解决思路 × 解决办法 × 防复发；只做只读核查、原型可核验性优化与记录，不改生产行为、不替代 main 权威母版。

## 一、本轮交付

| 对象 | 内容 | 状态 |
|---|---|---|
| 到达层代码 | `ci/u31_resonance_evidence_matrix.py`：`DECLARED_TICKET_PREFIXES`、`TICKET_ARRIVAL_BASE`、`_ticket_arrival()`、顶层 `ticket_arrival`、`GOVERNANCE` 4 个恒值、Markdown 头部一行 | 已完成 |
| 负向守卫 | `tests/test_u31_resonance_evidence_matrix.py` 18 → **27 项**（新增 9 项，含 M-03 测试侧） | 27 tests OK |
| 唯一契约 | `docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md` §二恒值 / 新增 §三之一 / §四实测 / §六② / §七验收 | 已同步 |
| 单元蓝图 | `docs/unit_blueprints/U31-cross-unit-resonance.md` 一览表、§5、准入清单 #1、新增 §6.3 | 已同步 |
| 一览表/记录/接口 | PROGRESS 第一百一十六段、`docs/blueprint.md` 段 115 措辞修正 + 段 116 续节、`docs/deployment.md` 第二十二节、优化报告、云仓摘要 | 已同步 |
| 大蓝图标记 | PR #525 演进补充稿 §9 新增 **M-14** 索引行（记录与标记，不改红线本体） | 本段同步 |
| 精确 HEAD CI | #532 `1a95247a`：freshness SUCCESS；unit-tests / notification-safety 均因同样 3 项基线 fixture 失败（2999 tests / 3 failures）；#525 `c6366839`：freshness SUCCESS | 见 PROGRESS 第一百一十七段 |
| 合并 / 注册 / 调度 / 部署 / 生产验收 | 均未由本档案宣称完成 | 待 Owner 决策 |

## 二、困难 × 解决思路 × 解决办法 × 防复发

### 困难 1｜「继续优化推进」容易顺手去碰被认领的四方接线文件
- **现场**：契约第五节列了 `AGENTS.md`、preflight 两元组、启动自检、workflow paths/steps 四类共享文件，被 Draft #518/#519 认领；#519 Review 第二条要求「同一精确集成 HEAD 上显式对账，而非各自独立绿勾」。
- **解决思路**：先做只读 PR 对账（#518 `edcb71e5`、#519 `6d9c2259` 仍 Draft/Open），确认认领未释放；本轮优化选择**不动共享文件**的落点。
- **解决办法**：只在 #532 分支自有文件（`ci/u31_*`、`tests/test_u31_*`、契约、单元蓝图、deployment、PROGRESS、主蓝图续节、报告、自我学习箱）内施工；四方接线待办与契约第五节清单一字不改。
- **防复发**：每轮「继续」先跑 PR 文件清单对账，把「本轮可写文件集合」写进报告 §五；新增守卫位于 `tests/` 由现有 U28 全量 unit-tests 自动发现，不需要改 workflow 也有覆盖。

### 困难 2｜M-00 只写在文档里，运行时无法核验
- **现场**：段 115 把红线写进了演进稿 §9 / 矩阵 §G / README §11 / 契约 / 单元蓝图 / 主蓝图续节，但唯一入口只有 `--review-lag-hours` 元数据，输出里没有任何「是否接到 30 个单元推荐票」的证据。
- **解决思路**：把红线拆成可观测事实（到达前缀、收到数、缺失差集、到达状态）与不可观测红线（不等待/催办/阻塞/凑数、不参与选票），前者用只读字段登记，后者用恒值 + 静态/功能负向守卫证明。
- **解决办法**：新增 `ticket_arrival` 顶层字段与 `_ticket_arrival()`；`review_eligible` 仅 `all_declared_tickets_received` 为真，但恒 `review_eligible_is_gate=False`/`review_eligible_is_score_trigger=False`/`matrix_emission_independent=True`。
- **防复发**：契约 §三之一列全字段语义与恒值；静态守卫断言 NAME token 无 `sleep/wait_for/poll/retry/backoff/dispatch_workflow/run_group/registry/adjudicate/cast_vote`；功能守卫断言调用前后上游 `latest.json` 字节不变。

### 困难 3｜「30 个单元」若直接读 registry 会造出假名单
- **现场**：`registry.py` 当前 29 单元、U30/U31 未注册；`ci/governance_manifest.py --check` = 29 units / 0 errors / 2 warnings。若把「到达」实现成「registry 单元是否都有输出」，就会把 U30 未注册误读成「缺票」，还会把 U31 自己算进 30 个。
- **解决思路**：到达范围必须是 **Owner M-00 的声明性口径**，而不是系统注册状态。
- **解决办法**：`DECLARED_TICKET_PREFIXES = tuple(f"u{i:02d}" for i in range(1, 31))`，配 `declaration_basis=owner_m00_u01_u30_scope`、`registry_based=False`、`authoritative_unit_roster=False`；静态守卫断言前缀恰 30 个、首 `u01`、末 `u30`、无 `u31`。
- **防复发**：`ticket_arrival` 同时输出 `published_output_units`、`published_ticket_units`、`undeclared_loaded_units`、`units_excluded`，把「已发布输出」「已发布票」「声明范围外」「私有排除」分开，任何一层都不冒充注册清单。

### 困难 4｜「已发布推荐票」定义含糊会导致凑数
- **现场**：24 个单元有 `latest.json`，但很多只发布非票箱字段（`hot`、`top_boards`、`global_news`、`source_sections`、`active` 等）。若把「有 latest.json」就算接到票，会把 24 单元虚报成 24/30，直接违反 M-00「不凑数」。
- **解决思路**：票必须同时满足「已发布」「`data_date` 与调用方核实日期一致」「至少一行带 symbol 的 `PICK_BOXES` 行」。
- **解决办法**：`ticket_definition` 显式写该口径；`_ticket_arrival()` 用 `any(str(row.get("symbol") or "").strip() for _box, row in _items(doc["payload"], PICK_BOXES))` 过滤；实测 24 输出 → 11 票（`11/30`），与 24 单元并列证据矩阵并不矛盾。
- **防复发**：新增 `test_empty_ticket_box_is_not_padded_into_arrival`，构造 `u30_probe` 空 `recommend` 输出，断言进入 `published_output_units` 但不进入 `published_ticket_units`、`u30` 仍在 `missing_declared_prefixes`。

### 困难 5｜「票到齐」被误读成评分开关
- **现场**：M-00 授权「票出齐之后做综合评分/二次审核」，若 `review_eligible=True` 触发任何评分/排名/投票，就会同时违反 #519 Review 与 §7「先只读原型、架构审查后再决定是否形成独立单元实现」。
- **解决思路**：到达标记只描述输入事实，能力准入是另一条链（架构审查 + M-03 四步 + Owner 单独批准）。
- **解决办法**：`GOVERNANCE` 增 `review_eligible_is_score_trigger=False`；构造 30 前缀全到齐的隔离夹具，断言 `state=all_declared_tickets_received`、`review_eligible=True`，但 `composite_score/weighted_sum/ranking/vote/registry_entry_created/scheduled/deployed` 仍 `False`、`items` 仍无 `score/rank/top/weight` 字段、`resonance_candidate_symbols` 仍是字典序并列枚举。
- **防复发**：契约 §六重启条件②明确「段 116 只落地到达层只读证据与负向守卫，不等于准入核销或综合评分实现」；段 116 续节写「双负向」。

### 困难 6｜`missing_declared_prefixes` 容易被读成催办清单或故障单
- **现场**：实测缺 19 个前缀（含 U30 未注册、U08 私有排除、U12/U17/U24/U25 等）。若写成「待补票单元」，就与「不等待、不催办、不阻塞、不凑数」冲突，也可能让人误判上游故障。
- **解决思路**：差集只作 UNKNOWN 观察，不推断上游状态、不改 bounded 状态、不阻断矩阵。
- **解决办法**：字段 `note` 明写「missing 只是 UNKNOWN 观察差集，不是失败或待办」；`no_wait/no_chase/no_padding/no_blocking=True`；`test_missing_prefixes_are_unknown_observations_only` 断言无 `error/blocked/failed/wait/chase/todo/gate` 等键、收/缺互斥且合计 30。
- **防复发**：报告 §四与契约 §四都写「11/30 只说明该只读快照中这些前缀无票箱行，不推断上游单元是否出票、是否故障、是否被阻塞」。

### 困难 7｜新增字段若改变矩阵输出，就不再是「只增可核验性」
- **现场**：`ticket_arrival` 插入 `build_matrix()` 后，`items` 生成逻辑虽未改，但仍需证明没有隐式副作用（例如 `_ticket_arrival` 用到 `documents`/`meta` 时误改内容）。
- **解决思路**：用同快照前后逐字段对比，把「输出不变」当成本轮验收硬指标。
- **解决办法**：保存 `/tmp/u31_before.json` 基线，改造后复跑同命令，断言 `items` 完全一致、`status=matrix_ready`、7 项 `summary` 计数全部相同；`test_arrival_is_read_only_over_upstream_outputs` 再证上游文件字节不变。
- **防复发**：契约 §四补「矩阵与 `items` 与段 113 基线逐字节一致」；任何后续到达层扩展都必须先跑这组对比。

### 困难 8｜静态守卫用「子串匹配」会误判或被绕过
- **现场**：既有守卫把 `tokenize` 后的可执行 token 拼成字符串再 `assertNotIn`；若直接加 `"time.sleep"`，实际 token 序列是 `time . sleep`，永远匹配不到，守卫会假通过。
- **解决思路**：等待/催办/派发类禁用词应检查 **NAME token 集合**，而不是拼接子串。
- **解决办法**：新增 `NAMES = {tok.string for tok in generate_tokens(...) if tok.type == tokenize.NAME}`，`test_m00_no_wait_chase_poll_or_upstream_control_tokens` 用精确 NAME 集合断言；保留原 `CODE` 子串守卫用于 `requests.get`/`subprocess` 等。
- **防复发**：静态守卫一律说明检查对象是「可执行 token」，并复用既有 `_code_only()` 剥离 COMMENT/STRING，避免 docstring 触发禁用词。

### 困难 9｜口径一致化漏网与守卫数陈旧
- **现场**：`docs/blueprint.md` 段 115 续节仍写「已发布推荐票**全部完成之后**」，易被读成「必须等齐 30 票」；契约/单元蓝图/deployment/段 113 续节/审计稿均登记 18 项守卫、2990 tests。
- **解决思路**：按 M-12 五处口径一致化与 M-13 溯源，把措辞改回 Owner 第 5 轮纠正的原话，并区分「历史回执数值」与「当前守卫数」。
- **解决办法**：段 115 改为「**接到前 30 个小单元（U01–U30）已发布推荐票之后**」并加一致化补记；当前文档统一 27 项 / 2999 tests；段 113 续节写「18 项守卫（段 116 扩充至 27 项）」保留历史；#532 精确 HEAD 的 2990 tests / 3 failures 属历史回执，在契约 §七以「本地验收补记」并列，不改写。
- **防复发**：每轮把「守卫数、全量测试数、PR 精确 HEAD 回执数」分成「当前本地值」与「历史 CI 值」两栏登记，不互相冒充。

### 困难 10｜大蓝图优化标记与工作分支分离，容易只改一边
- **现场**：大蓝图本体在 PR #525 的 `docs/blueprint-evolution/` 四份候选稿（head `684f621e`），本轮代码在 #532 分支；若只在 #532 写 M-14，演进稿 §9 索引就缺项。
- **解决思路**：区分「记录与标记」（#525 四份文档）与「实施与验收」（#532 分支），两处都登记但互不替代。
- **解决办法**：#532 分支的段 116 续节、PROGRESS、契约、报告写实施与实测；#525 分支演进稿 §9 只加 M-14 索引行（记录与标记，不改红线本体），并回读新 head。
- **防复发**：报告 §五列「一览表、记录、接口与合并状态同步」表，逐项标注落点；状态分层里明确「M-14 标记 ≠ 到达层代码 ≠ 准入核销」。

### 困难 11｜并发 main 前移让刚提交的 PR 立刻 freshness 失败
- **现场**：开工回读 main `83003004`；推送 #525 head `207fdaf5` 后，`Compare PR base and head with current main`（Run `53061872071`）报 `pull_request_head_is_behind_or_diverged_from_target_base`、`head_behind_base=3`、`event_base_sha_stale=true`，原因是 main 并发前移 3 个 `reports: 自动运行产出` 到 `e7a562fd`。
- **解决思路**：先下载精确 HEAD 的 Actions 日志读 `reasons`，再读 `ci/repository_freshness.py` 判定条件，而不是盲目 rebase 或 force push。
- **解决办法**：`head_is_based_on_target = _is_ancestor(root, base_sha, head_sha)`、`event_base_sha_stale` 仅诊断；三个新提交只改 `reports/notifications/outbox/.worker.lock`，与本轮文件无冲突，故两分支各以 `ort` merge 同步 main，behind 回 0（#525 `c6366839`、#532 `222774c8`），不重写历史、不改 PR base。
- **防复发**：每段推进末尾都做一次 main / PR head 实时回读；把「开工基线」与「当前主线」分两栏登记，前移时只补记不改写历史；优先 merge 同步而非 force push，避免制造 `pull_request_head_advanced_since_workflow_event`。

## 三、状态分层

只读核查 / 优化报告 / M-14 标记 / 一览表与接口同步 / 到达层代码 / 27 项守卫 / 本地验收（preflight pass、manifest 29/0/2）/ 云仓摘要 / **精确 HEAD CI** / 已合并 / 四方接线 / 架构审查 / M-03 准入核销 / 综合评分实现 / 注册 / 调度 / 部署 / 自然运行 / 真实行情验收 / 生产验收互不冒充。
