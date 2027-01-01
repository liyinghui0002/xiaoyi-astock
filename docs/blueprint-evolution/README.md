# 31单元目标架构演进｜AI接手入口

> 本目录内容属于PR #525候选文档，不是main已采纳的权威规则。读取本入口后，仍必须遵循main中的权威入口和安全边界。

## 0. 接手前必读（权威顺序）

1. 仓库根目录 `AGENTS.md`。
2. `docs/self_learning/xiaoyi-full-mode-startup-selfcheck.md`。
3. 在有本地checkout与Python的环境中执行 `python ci/xiaoyi_full_mode_preflight.py --root .`。本次对话没有本地仓库checkout，因此**未执行本地CLI**；GitHub文件回读不能替代该步骤。
4. `PROGRESS.md` 顶部最新快照，并核对其 `as_of` / `source_main_sha`。
5. `ERRORS.md`。
6. `docs/blueprint.md`（业务方向权威母版）。
7. `docs/DOCUMENT_AUTHORITY_INDEX.md`、`docs/cross-repository-architecture.md`、`docs/deployment.md`。
8. 全局架构讨论再读 `docs/XIAOYI_PROJECT_VISION_AND_HANDOVER.md`、`docs/architecture-convergence-plan.md`。
9. 最后读本目录两份演进稿和 `docs/audit/2027-01-01-full-system-evolution-audit-candidate.md`。

根目录 `README.md` 明确指定的接手入口是 `AGENTS.md` + 上述全模式启动自检；仓库根目录不存在 `GPT_START_HERE.md`，不要假定存在或以它替代真实入口。

> **【混元英钊｜M-11｜署名与授权来源登记】** 本 AI 以后统一署名「混元英钊」（Owner 2027-01-01 07:45 +08 授权 Owner 权限）。按 §5 认领记录要求，后续任务登记增加 `authorization_source`（Owner 指令/既有授权/无）与 `signed_by=混元英钊` 两字段；Owner 最新指令优先于候选稿旧句，但不改写 main 权威母版、不擅自合并 PR。

> **【2027-01-01 当前统一口径｜优先于本入口历史阶段记录】** U31的只读仅针对上游已发布公开输入；U31最终负责全系统跨单元综合审核与特别推荐，在保留上游原始评分/票型基础上形成自己的四周期综合评分、排序和特别推荐。输入动态发现全部已注册且发布合格公开输出的独立业务单元，未来U32+自动纳入，不要求所有单元输出齐全。U31不控制/覆盖/写回/门禁/阻塞/回流上游。当前代码仍为只读矩阵原型，评分/特别推荐/动态发现未实现；PR #519旧中央加权排序不复活。

## 1. 本PR候选资料

- [31单元目标架构演进蓝图补充稿](31-unit-system-evolution-blueprint-proposal-2027-01-01.md)
- [逐单元改造一览表与系统任务台账](31-unit-system-evolution-matrix-2027-01-01.md)
- [全系统现状审计候选稿](../audit/2027-01-01-full-system-evolution-audit-candidate.md)

三份资料互相配套：审计稿记录证据边界；蓝图稿记录目标与架构原则；矩阵记录单元差异、依赖和改造顺序。它们目前均为候选稿，不覆盖main上的权威母版。

## 2. 当前远端基线与本PR状态

- 最新main基线：`83003004076ce72e877394e88519aa2b8c2ac612`。
- 本分支：`docs/31-unit-system-evolution-audit-20270101-r2`，从该main SHA新建，目的是安全替代落后1个提交的旧文档候选分支。
- 前一PR #521 / `docs/31-unit-system-evolution-audit-20270101`仍为Draft/Open，旧分支HEAD `34b249ac1d375a452ea1a66e4194d4a7f09e80f9`，相对当前main 23 ahead / 1 behind。Freshness Run `53038658742` / Job `164232422765`失败原因为事件base SHA陈旧、分支落后main；不是文档测试失败。
- 本分支只重建四份文档候选，不重写旧分支历史、不移植业务代码、不修改生产配置。新PR创建后应把链接与精确HEAD写回本入口。
- 本地仓库checkout与preflight尚未执行；GitHub远端文件回读与Freshness不等于本地CLI或业务测试。

## 3. 同期关键候选与去重状态

| PR | 本轮已知状态 | 接手动作 / 禁区 |
|---|---|---|
| [#525 全系统演进文档](https://github.com/liyinghui0002/xiaoyi-astock/pull/525) | Draft/Open；HEAD `04ae532119a6017c6589edbfdf2056b0701f76b0`；14 ahead / 0 behind；Freshness Run `53043358594` SUCCESS（本次README/矩阵更新前的已验收HEAD；更新后必须按PR实时metadata重新验收） | 文档候选，不替代main权威蓝图/进度/启动入口；等待独立Review。 |
| [#527 U30整合](https://github.com/liyinghui0002/xiaoyi-astock/pull/527) | Draft/Open；HEAD `c2df9a02b1b0ce3174a23b265abb2c3a6d464906`；19 ahead / 0 behind；Freshness、Core/receipt、U28、U27均SUCCESS，3014 tests / OK，U30专项108 tests / OK | 复用现有整合，不重复开发；数据来源权利/PIT/Owner准入仍独立阻塞，未合并/注册/调度/生产运行。旧#522为历史候选。 |
| [#526 U26短周期学习](https://github.com/liyinghui0002/xiaoyi-astock/pull/526) | Draft/Open；HEAD `834dcf4da1f293fc4739d5eeb4a26bbe3e8f9702`；5 ahead / 0 behind；Freshness和U28 unit-tests均SUCCESS，2973 tests / OK，U26专项26 tests / OK，3个历史fixture失败均通过 | 保留旧60日成熟语义；3/5/10/20日候选仅review-only，不自动改策略。旧#523为历史候选。 |
| [#530 U13行业资金状态公开](https://github.com/liyinghui0002/xiaoyi-astock/pull/530) | Draft/Open；HEAD `6d2c5c49fa53bdc148fe69ed29bd4923c8fe45f7`；5 ahead / 0 behind；Freshness与U28均SUCCESS，2972 tests / job success | 仅公开已有coverage白名单标量；不新增provider请求；真实状态待自然U13运行。 |
| [#531 U14 provider rights gate](https://github.com/liyinghui0002/xiaoyi-astock/pull/531) | Draft/Open；HEAD `4461ec1f56fe8cf0c76527d6394c22afc8f98c20`；13 ahead / 0 behind；Freshness/U28/U27均SUCCESS，2979 tests / OK；U14 gate 7 tests / OK | 所有外部探针只允许手动且confirm_provider_access=true；该开关不替代书面授权。 |
| [#529 分支隔离归档恢复](https://github.com/liyinghui0002/xiaoyi-astock/pull/529) | Draft/Open；HEAD `ec9ea1fbc9f3631775afc1347376e93376a83677`；6 ahead / 0 behind；Freshness SUCCESS；U28 2974 tests / OK；隔离负向测试通过 | 仅只读审计与manifest记录；不执行apply、删除或50日保留期启动。 |
| [#528 U14指数基准来源权利阻塞](https://github.com/liyinghui0002/xiaoyi-astock/pull/528) | Draft/Open；HEAD `b806064b6ffd738401965ffc9a2f256fbce5a2f9`；1 ahead / 0 behind；Freshness SUCCESS；仅新增阻塞记录 | 不执行provider请求、probe或workflow dispatch；未经来源权利审查及Owner明确授权，指数基准事实保持UNKNOWN。复用已有 `core/index_kline_normalize.py`。旧#524为历史候选。 |

上述状态是本轮精确HEAD/CI回读快照，不替代下一位AI的实时回读。文档主线见[#525](https://github.com/liyinghui0002/xiaoyi-astock/pull/525)；旧#521–524均已在PR说明标记为历史候选，由#525–528承接。其他开放PR、Issue、分支和协作者任务也必须按AGENTS启动自检逐项复核。

## 4. 目标架构事实边界

- main的 `registry.py` 当前注册U01–U29，共29个实现单元。
- U30有整合候选PR #527（由旧PR #522安全重建），仍未合并、未注册、未调度、未生产运行。
- U31当前未注册、未实现；属于目标架构研究候选。
- “31单元”是演进目标，不是当前上线数量。
- U08私有持仓与做T数据不得进入公共池、跨单元视图或U31。
- U31保留只读真值矩阵，最终负责综合审核、四周期评分、自己的推荐排序与特别推荐；“只读”是上游输入边界，不是禁止U31自己评分。
  - 输入动态发现全部合格独立业务单元，未来U32+自动纳入；不要求票齐。观察票与正式推荐票分开，U08私有数据绝不读取，UNKNOWN不补零/不虚增。
  - 当前矩阵原型仍无总分/排名；最终评分实现须经架构审查、历史回放和样本外验证。U31不得控制/覆盖/写回/门禁/阻塞/回流上游。
- 复用既有 `core.facts`、`core.pool`、U23–U26学习链、多AI共享池和已有事实采集器；先证明缺口再增量扩展。
- 业务原则：资金行为/市场认可优先，多维共振为基础，政策为催化，新闻信息为辅助；不得把供应商估算伪装为真实账户资金。

## 5. 任务状态定义与认领

所有任务必须标记为以下一种或多种状态，不能跨级宣称：

- `NOT_STARTED`：未开始。
- `IN_PROGRESS`：已有明确owner、分支和实际工作证据。
- `WAITING`：仅等待直接依赖，须注明下一复查条件。
- `BLOCKED`：存在权限、来源权利、Owner审批或不可绕过的外部前置条件。
- `CODE_READY`：代码已写入候选分支。
- `TESTED`：精确HEAD对应测试通过。
- `MERGED`：main已包含合并提交。
- `NATURAL_RUN_VERIFIED`：生产自然运行有可核验Run/Job/receipt。
- `PRODUCTION_ACCEPTED`：真实业务环境验收证据完整。

认领新任务前：查Issue/PR/branch/claim ledger与changed files，先去重；每个共享文件只能有一个写入owner。认领记录至少写明 `task_id`、owner、repo、branch、base_sha、head_sha、paths、依赖、验收命令、Run/Job、回滚点、下一复查条件。未收到协作者实际accepted/started回执，不得声称其已接单。

## 6. 下一步顺序（不构成全局门禁）

1. 更新本PR候选文档的实时状态字段；本矩阵中旧PR快照必须随本轮实际回读纠正。
2. 审查PR #522的精确HEAD、源代码、测试与共享池白名单；不重复其已有实现，不因CI通过推断来源权利。
3. 复核PR #523的短周期候选兼容性及精确HEAD测试，保留60日旧逻辑。
4. 复核U13/U14最新runtime-data事实；不得以代码具备替代真实源时间、单位、覆盖和PIT证据。
5. 复用现有多AI审计结构，补齐盲测、身份核验和T+1/T+3/T+5/T+10结果追踪，不把NON_BLIND样本算独立共识。
6. 先做U31只读离线原型与负向测试，证明增量价值后再讨论注册。
7. 与其他PR协调后，才将候选条款同步到main的 `docs/blueprint.md`、`PROGRESS.md`、AGENTS或启动入口；不得覆盖其他分支已认领的共享文件。

## 7. 变更与验收红线

不得擅自合并PR；不得改生产workflow/cron、Runner权限、Secret、通知收件人、交易策略/阈值或runtime-data；不得做未经授权的供应商网络请求；不得读取或传播凭据；不得触碰U08私有数据。测试使用隔离模式。每次改动后回读文件、Blob、branch HEAD、compare、CI checkout SHA与Job日志。

本入口本身只是候选文档，不是平台自动Hook。没有本地checkout时，人工启动仍需按第0节操作；GitHub Freshness CI不代表ChatGPT自动加载此入口。


## 8. 本轮补充的跨仓阻塞事实

- U30候选的成员查询默认关闭；只有 `enable_member_lookup=true` 且 `membership_data_use_authorized=true` 两个参数同时为真才调用 `sina_sector_board_members`。这两个配置值不是供应商授权/Owner许可的外部证明；未执行任何probe，请继续保持默认关闭。
- PR #519 的Review已明确反对 `resonance_score` 加权总分和排序；其代码与用户已明确的“不合并总分、不排名”方向冲突。不得因PR自称Owner request而忽略已记录的原始约束。
  - **【混元英钊｜M-10｜2027-01-01 07:47 +08 限定性补记】** 该原始约束记录**不删除**；但按云仓 `USER_GLOBAL_RULES.md`「协作授权以用户最新指令为准」，Owner 已明确 U31 可在读取全部合格独立业务单元已发布公开输出后做综合评分（不要求所有单元输出齐全，未来U32+动态纳入）（见 M-00 与蓝图补充稿 §9 / 本入口 §11）。因此 #519 被否决的是**中央加权排序覆盖上游选票**的语义，不等于 Owner 禁止一切事后综合评分；也不得把 M-00 反向解读为 #519 已解禁或已获合并授权。#519 处置仍为独立 Owner 决策项。
- 云仓 `daily_feedback/2026-12-31.md`已有9条授权审核推荐，但 `daily_feedback/index.jsonl`仍只有12-30一行。日反馈生成器的digest是对结构化反馈报告输入计算的SHA256；12-31日档只留16位摘要前缀，不能从当前云仓recommendations文件的SHA替代。未取得完整报告digest前不追加index行、不改历史记录。
- 云仓active-task-index快照时间仍为2026-12-27，inventory_complete=false；文件记录active=6、READY=0、外部队列UNKNOWN。它不是当前完整任务库存，也不能证明云端Agent在线/接单。


## 9. 2027-01-01 从最新main重建

本分支基于main `83003004076ce72e877394e88519aa2b8c2ac612`创建，承载审计稿、蓝图补充稿、改造矩阵与本接手入口四份文档。新PR为[#525](https://github.com/liyinghui0002/xiaoyi-astock/pull/525)，Draft/Open；当前HEAD为`3c7d82e0e66f0306392f7a27f2b06db35e45d9d7`；Freshness Run `53041361838` / Job `164241387641` SUCCESS，日志明确PR 525、head_sha精确匹配、reasons=[]。旧PR #521因base漂移保留作历史候选；不得把旧PR的CI结果用于新PR验收。


## 10. 2027-01-01 多线重建后的精确验收快照

- #525 文档候选：HEAD `14fd892b3efd922592a0372f47e7615ea7774b86`，6 ahead / 0 behind；Freshness Run `53040343688` / Job `164237991207` SUCCESS，日志明确PR 525、head_sha精确匹配、reasons=[]。仅文档Freshness，不是业务测试。
- #526 U26：HEAD `834dcf4da1f293fc4739d5eeb4a26bbe3e8f9702`，5 ahead / 0 behind；Freshness `53040670351` SUCCESS；U28 unit-tests `53040670382` SUCCESS，2973 tests / OK。U26专项26项通过；`test_override_force_closed`、`test_outputs_emit_keeps_reason_in_extra`、`test_outputs_plan_strong_boxes_with_reason`三项历史fixture回归均PASS。两个测试夹具修复复用自#522，不改生产逻辑。
- #527 U30：HEAD `c2df9a02b1b0ce3174a23b265abb2c3a6d464906`，19 ahead / 0 behind；Freshness `53040903079`、Core/receipt `53040903080`、U28 `53040903149`、U27 safety `53040903173`均SUCCESS；Core/receipt与U28/U27各3014 tests / OK，U30专项108 tests / OK，真实合成UnitBase→pool.publish→safe_public_payload→read_output回读测试PASS。仍仅CI/沙箱证据，不是自然运行或生产准入。
- #528 U14阻塞记录：HEAD `b806064b6ffd738401965ffc9a2f256fbce5a2f9`，1 ahead / 0 behind；Freshness `53040931220` SUCCESS；文档-only，无provider活动。
- #525/#526/#527/#528均以main `83003004076ce72e877394e88519aa2b8c2ac612`为基线，当前compare均0 behind。后续main前进时仍需重新检查。
- 旧#521/#522/#523/#524不关闭，已在各自PR body注明被新候选承接；后续以#525/#526/#527/#528为主入口，避免强推和历史改写。


### 分支隔离恢复补充
- #529 从最新main重建，HEAD `ec9ea1fbc9f3631775afc1347376e93376a83677`，6 ahead / 0 behind；Freshness Run `53041928568` SUCCESS；U28 Run `53041928565` / Job `164243194003` SUCCESS，2974 tests / OK。新增的双缺失fail-closed、exact archive只读ready和已有archive被PR依赖时阻止隔离测试均通过。
- #529未携带旧#514的PROGRESS、生成报告和outbox锁文件；共享PROGRESS写入仍待#519协调。11条恢复记录仍eligible，未启动50天时钟，不执行apply/delete。


### U13 / U14 新增候选
- #530 U13行业资金状态公开：HEAD `6d2c5c49fa53bdc148fe69ed29bd4923c8fe45f7`，5 ahead / 0 behind；Freshness `53043146246` SUCCESS；U28 `53043146241` / Job `164247229093` SUCCESS，2972 tests / job success；U13公开coverage和safe_public_payload测试通过。该PR尚未合并，runtime-data仍是旧输出，真实行业抓取状态未验证。
- #531 U14 provider rights gate：HEAD `4461ec1f56fe8cf0c76527d6394c22afc8f98c20`，13 ahead / 0 behind；Freshness `53043035286`、U28 `53043035308`、U27 `53043035270`均SUCCESS；U28/U27各2979 tests / job success，U14 gate 7 tests / OK。无provider请求或dispatch；书面来源权利仍待确认。


---

## 11. Owner 授权、唯一红线与署名登记（2027-01-01，署名：混元英钊）

- **授权**：Owner 于 2027-01-01 07:45 +08 明确「授权你Owner权限」；本轮据此在 31 单元演进大蓝图（本目录蓝图补充稿、改造矩阵、审计候选稿与本接手入口）内做**优化建议记录与标记**，不改写既有结论、不替代 main `docs/blueprint.md`、不擅自合并 PR、不注册/调度/部署。
- **唯一红线（M-00，最高优先级，07:47 +08 补记）**：
  > U31读取全部合格独立业务单元已发布公开输出后，独立进行综合评分/二次审核；未来U32+动态纳入，不要求票齐；U31 **不能控制、也不能参与其他独立单元的自我选票机制**。
  - 时序边界：输入只能是已发布的合格公开输出，输出必须在其后；不得反向牵引、提前干预或阻塞任何单元出票。
  - 权力边界：综合评分只作用于 U31 自己下游的审核输出；不写回上游、不改单元评分/候选/推荐状态/策略参数/阈值/调度、不投票覆盖、不建立跨单元强制门禁、输出不得回流为上游输入。
  - 判断标准唯一化：判断「是否违规」只看是否控制或参与了其他独立单元的自我选票机制。
- **M-13｜GPT 设置原始要求溯源（U31 自动按这个）**：原大蓝图与 GPT 设置时已明确「每个单元独立、互相协同、互不干扰」——云仓 `TASK_SYSTEM_PROGRESS_BOARD.md` 2026-12-21「先独立运行、观察真实结果，再做跨模块综合；综合层只消费各单元已产出的结果，不反向成为各单元的前置门槛」「统一汇总器独立读取并形成一份推荐报告，保留子策略原始评分并另算综合参考分；汇总器未完成不影响单元启动和观察记录」，`AI_WORK_METHOD.md` §14.3「互不干扰与协同接口」，main `docs/blueprint.md` §十五「公共信息可以共享，研究成果可以互相参考，业务决定各自独立。让所有单元互相借力，而不是互相制约」与 §46 章首「协同不是……建立中央调度/治理/评分/投票中心」。**U31 自动遵循该原始要求，无需额外授权**；M-00 是其在 U31 语境下的具体化，不是新造红线。完整原文与结论见蓝图补充稿 §9.0。历史措辞曾将输入范围固定为U01–U30；当前统一为动态发现全部合格独立业务单元（未来U32+自动纳入），缺失输出只标记UNKNOWN，不等待、不催办、不阻塞、不凑数。
- **与既有条款的关系**：Owner 最新指令优先；§8 的 #519 Review 原始约束记录保留并加限定说明（M-10）；§4、矩阵 A 表 U31 行/SYS-12/D §6、蓝图补充稿 §2.5/§7 均做一致化标记（M-01/M-02/M-03/M-12），明确「禁止总分/排序/投票/写回」只适用于**当前只读原型阶段**；最终目标允许U31自身评分/排序，须经架构审查、历史回放和样本外验证后实现。
- **待 Owner 单独决策项（标 UNKNOWN，不擅自推进）**：① 推荐后 3–4 小时审核真实时点与 cron 组（M-06）；② main权威母版同步已在PR #533候选，仍待评审合并；③ #519 加权版本处置；④ U31 从原型进入独立单元实现/注册/调度/部署；⑤ 59-B 呼应升格（须 `checkpoint_ready` 且 59-C 上界 >0）；⑥ 权威 PIT K 线与个股权威成分映射（M-08）、板块资金快照恢复（M-09）。
- **M-14｜M-00 从文档标记到可核验运行时证据（段 116，署名：混元英钊）**：Owner 08:06 +08「继续优化推进」后，在唯一入口 `ci/u31_resonance_evidence_matrix.py` 新增只读 `ticket_arrival` 到达层（`u01..u30` 声明性前缀、`registry_based=False`、严格票定义、四态、`review_eligible` 但恒非门禁/非评分触发、`no_wait/no_chase/no_padding/no_blocking=True`、`upstream_vote_mechanism_participation=False`）与 9 项 M-03 负向守卫（18→27 项）；实测 `11/30`、`items` 与段 113 基线逐字节一致。**只是可核验证据，不等于架构审查、准入核销或综合评分实现**；完整记录见主仓 `docs/audit/2027-01-01-u31-m00-ticket-arrival-redline-optimization.md`。
- **M-15｜M-00 到达差集逐单元可核验化与票箱口径敏感性对照（段 118，署名：混元英钊）**：Owner 08:34 +08「继续优化推进」后，在唯一入口新增 `ticket_box_scope`（复用 `PICK_BOXES`、与 `items` 同源、含观察类 box、`strong_box_only=False`）、`per_unit_observations`（24 条逐已发布输出：`observed_pick_box_rows`、`symbol_bearing_pick_box_rows`、`arrival_observation` 二态、`upstream_ticket_state_inferred=False`）与 `strong_box_*` 对照（10/30，差额来自 `u29_early_risk` 全为 `pending`）；`GOVERNANCE` +2 恒值，守卫 27→33 项。实测 11 条有票箱行 / 13 条已发布输出无带 symbol 票箱行，`received_declared_prefixes`、`review_eligible`、`items`、`summary` 与段 116 基线逐字节一致。**只是可回溯性证据与口径对照，不等于口径修订、架构审查、准入核销或综合评分实现**；完整记录见 `docs/audit/2027-01-01-u31-m00-arrival-observability-optimization.md`。
- **M-16｜全权决定范围内的验收阻塞清除与可核销清单固化（段 120，署名：混元英钊）**：Owner 08:51 +08 授权「框架进度需要、经过验收、不触碰红线可全权决定」；复用 #518/#526/#527 三方字节一致的 3 行测试夹具确定性修复 → 3005 tests OK / 0 failures；对四方接线做只读显式对账（#519 已登记 `UNIFIED_RESONANCE_SCREEN_001` 1/3/2/1、main 与 #532 无 U31 登记），按 #519 Review 第二条**决定不接线**、只固化契约 §五 4 项可核销清单。见 `docs/audit/2027-01-01-u31-four-way-wiring-reconciliation-and-ci-green.md`。
- **M-17｜按 U13 既有设定全盘融合、完善 U31 所需资金验证（段 121，署名：混元英钊）**：Owner 08:57 +08 授权扩展到其他单元。核查确认 U13 已发布 `active` 仅 10 行而 `fund_flow_daily/2026-12-31` 已有 10202 条事实与 `core.fund_attitude.build_symbol_attitudes` 单一语义源，属**融合缺口**而非实现缺口；新增 `ci/u13_fund_attitude_fusion_view.py`（87 行并列资金证据、`fund_backed` 22、87 行 `sector_flow_unknown`）与 U31 可选 `--fund-fusion`（55/127 行获并列证据、`attitude` 主判定 0 变化）。`not_a_u31_prerequisite=True`、`fund_fusion_is_gate=False`、不改 `units/u13_fund_flow*.py` / `core/fund_attitude.py` / registry / 调度 / cron。**不等于 U13 单元实现、U31 评分启用或 M-03 准入核销**；详见 `docs/U13_FUND_ATTITUDE_FUSION_VIEW_CONTRACT.md` 与 `docs/audit/2027-01-01-u13-fund-attitude-fusion-view-check-and-plan.md`。
- **M-18｜「比喻」泛化到任意小单元、通用融合视图契约与 U31 通用可选消费（段 123，署名：混元英钊）**：Owner 09:34 +08 澄清「我只是一个比喻，他可以扩展到任何一个小单元！只要U31需要，不改变原小单元红线总框架红线。同步优化升级式升级」——段 121 的「资金小单元」只是举例，当前原型适用 U01–U30 任意单元；最终目标动态适用全部合格独立业务单元、未来U32+，触发＝「只要 U31 需要」，三条红线（M-00 / M-13 / 各原小单元与总框架红线）不变。新增 `docs/CROSS_UNIT_FUSION_VIEW_GENERAL_CONTRACT.md`（统一信封、`governance` 恒值、六步同步优化升级纪律、实例索引）与泛化首例 `ci/u11_theme_heat_fusion_view.py`（15 题材 / 221 板块名称 / 127 symbol 行、25 行精确同名匹配、`unit_level_only=True`、`does_not_claim_component_mapping=True`、不重造热度公式或成分映射）；U31 新增通用可选 `--fusion-view <uXX>=<路径>` 与顶层 `fusion_views` 只读层、`_view_redline_ok` 信封恒值校验、白名单 `fusion_evidence`。缺省关闭逐字节一致；实测 127 行并列条目、`matched_item_rows=25`、其它字段 0 变化、`summary`/`ticket_arrival` 逐字节一致，守卫 38→46 项、全量 3050 tests OK。`fusion_views_are_gate=False`、`not_a_u31_prerequisite=True`、不改任何单元选票机制；**不等于 U31 评分启用、M-03 准入核销或自然运行默认启用**。详见 `docs/U11_THEME_HEAT_FUSION_VIEW_CONTRACT.md` 与 `docs/audit/2027-01-01-u31-general-fusion-view-scope-check-and-plan.md`。
- **M-19｜刚连接的 API / MCP 连接器同步到云仓（段 125，署名：混元英钊）**：Owner 10:07 +08 指令；核验「MPC」＝MCP 连接器与 10 个 09:45–10:07 +08 安装且 `connected` 的金融数据插件，按 M-18 六步纪律做叠加式资料同步。云仓 `API_MCP_CONNECTOR_SYNC_20270101.md` + 摘要登记身份/版本/双时间/能力域/工具族示例（非全集）/仅能力映射/内建 3 个 MCP server 区分/既有文档关系/红线与双负向，**不落地任何凭据或内部代理地址**；主仓 U31 契约 §六⑧固化「连接状态不构成授权」。纯文档段，不新增代码/接口/守卫、不改 `GOVERNANCE` 恒值、唯一入口输出与段 123 基线逐字节一致；`connected` 不等于已实测调用或已接线，能力映射不等于权威数据已具备或评分已启用。
- **M-20｜连接器开关核验与云仓数据接口层同步（段 127，署名：混元英钊）**：Owner 10:17 +08 追问「之前没点开启开关是不是没同步」并要求继续同步到云仓数据接口。四层核对＝开关 10/10 `enabled=true`、账号 10/10 `connected`（`disabled_or_unconnected=0`）、段 125 资料清单层已同步、**缺机器可读数据接口层**；按六步纪律补齐云仓 `data_interfaces/`（契约、`API_MCP_DATA_INTERFACE_REGISTRY_001` 注册表 10 条 `interfaces`、`governance` 恒值、8 项守卫 8/0）与权威件/摘要。主仓纯文档段，U31 契约 §六⑨固化「接口登记不构成接线或核查授权」，不新增主仓接口/守卫、不改恒值、不落地凭据；`gpt-task-agent.yaml` 与 `MCP_COMPATIBILITY.md` 结论不变，接口守卫当前未纳入云仓既有 workflow、未调度。
- **M-21｜通用信封适配与多实例并列消费（段 130，署名：混元英钊）**：修复通用契约 §五 声明与段 121 实例缺 `view_kind`/`unit_prefix` 的不一致；叠加只读 `U13_FUSION_VIEW_ENVELOPE_ADAPTER_001`（业务字段逐字段不变、12 项守卫）后 U13 前序实例可走 `--fusion-view u13=...`；双通用通道 u11+u13 两条 `observed`、`matched_item_rows=65`、`items` 其它字段 0 行变化；三通道并用差异精确定位 `fund_support.fusion` 127 行（段 121 自有效果），两通道互不干扰由声明变为可核事实。不改 U13 脚本/契约/U31 入口/恒值/选票，不启用评分。
- **M-22｜首次真实只读核查、PIT 准入口径与全权授权核销（段 130，署名：混元英钊）**：Owner 10:32 +08 全权授权后执行 `neodata.trade_calendar` 单次真实只读调用（`CONNECTOR_READONLY_PROBE_001`，12-31 开市/01-01~03 元旦休市，查询时间戳非 PIT 时间戳）；云仓 `PIT_INGESTION_GATE.md` 确立准入六条、本次结果判定**不入池**；接口守卫纳入 `data-interface-guards-ci.yml`（本地 16/16、`cloud_run_observed=false`）；12 项 Owner 决策逐项核销（①②③④ 已核销，其余给理由不核销）。核查成功不等于可入池、权威 PIT 数据具备或综合评分启用；不落地凭据、不做第二次真实 API 调用。
- **M-23｜U31 独立选票可核验证与注册准入证据链（段 132，署名：混元英钊）**：Owner 10:48 +08「继续完成 U31，尽量让他验证通过注册并能进行独立选票」+「有31改U31」。按 §48.6 决议分层落地：独立选票 12/12 可核验通过、注册准入 14 gates 证据链闭合（`registration_verdict=not_adjudicated`、`registry_entry_created=False`）；主仓新增只读验证脚本/唯一契约/16 项守卫，云仓新增注册准备件/权威件/10 项守卫；并发正式推荐票口径（`STRONG_BOXES`）使到达 `10/30`。**不注册 U31、不启用综合评分、不干预任何上游选票机制**。
- **完整索引**：蓝图补充稿 §9（含 §9.0 溯源）（M-00–M-23 与已核销优化 O1–O56）、矩阵 §G、审计候选稿 §8。
- **署名规范**：本 AI 以后统一署名「混元英钊」；后续交付的认领记录同时写明 `authorization_source` 与 `signed_by=混元英钊`。

> **署名：混元英钊**｜Owner 授权 2027-01-01 07:45 +08｜唯一红线 07:47 +08｜本入口本身仍为 PR #525 候选文档，不是平台自动 Hook。


## U31 Owner 最新口径同步（2027-01-01）

U31的基础特别推荐入口统一为：同一股票至少两个不同、合格、独立业务职责单元正式触发，且无重大风险/关键反证否决，即输出基础特别推荐。妖股雷达+市场生态等异构理由可以成立，不要求两周期或四周期完整，也不要求底层事实来源不同。观察票不计，同一单元多理由/多票箱只计一个单元。单元身份/职责独立性与事实来源独立性分轴记录；同源事实必须标记共享，不虚增事实置信度。四周期各25分是并行解释/评分支线；3+单元强化须理由互补、市场接受度和事实质量支持，最高层须资金、技术、风险与历史回放/样本外验证。U31仅形成自身综合判断，不写回/覆盖/门禁/阻塞/回流上游。当前策略/计数纠偏处于PR #532候选，接线、动态发现、融合引擎和生产验收未完成。唯一权威目标见主仓 docs/blueprint.md §48.7；本候选蓝图/矩阵见§10/H。


## U31风险核验显式状态（2027-01-01）

两个合格单元正式触发是基础特别推荐的正向充分入口；最终special仍须风险核验已完成且无重大风险/关键反证。风险状态UNKNOWN时保留两个单元共振事实，输出special_pending_risk_review；风险确认通过才输出special；重大风险/关键反证由U31自身降级/否决。此为负向保护，不额外要求周期齐全、额外正向信号或全单元票齐。单元共振纯函数已增加risk_review_verified参数及测试，测试项由11增至12；尚未完成真实矩阵决策编排。


## 注册清单驱动的矩阵决策适配层（候选实现，2027-01-01）

新增 core/u31_matrix_decision_adapter.py 与 tests/test_u31_matrix_decision_adapter.py（14项测试）。适配层接收现有只读治理清单（由调用方提供）和U31矩阵快照，按注册unit_id、非私有状态、日期合格已加载输出及STRONG_BOXES正式票契约生成逐标的单元触发；watch/pending/early_watch不计正式触发；未注册输出拒绝；U08排除；清单中未来U32+自动识别。它只生成候选层结果，不修改原矩阵/上游、不生成综合分/排名、不注册/调度。

边界必须明确：
- raw-source lineage仍为UNKNOWN；matrix source_refs不能冒充raw-source lineage，独立事实来源不虚增。
- 未提供逐标的风险回执时，两个正式单元触发保留为special_pending_risk_review；风险回执必须有review_id、reviewer_id、匹配data_date和非空evidence_refs才通过结构检查。
- 当前回执仅做schema/date/evidence-reference结构检查，**不等于验证reviewer身份或实际读取核验引用证据**；生产级风险事实核验/来源认证仍未完成。
- 适配层尚未接入U31正式CLI/工作流/生产输出；治理清单由调用方传入，不触发registry、调度、运行时写入。


## 2027-01-01 最新U31准入实现补充（以PR #532候选为准）

- PR [#532](https://github.com/liyinghui0002/xiaoyi-astock/pull/532) 当前候选HEAD：`eea702a6f4322c4a3d47b08e7f9ef5a2badedc57`；代码/测试HEAD：`d675a357dc417edb995e3d887bdb12b28cd3baf7`；仍为Draft/Open，未合并、未注册、未调度、未部署。
- 当前注册U01–U29已逐单元声明职责资格：U01/U02/U03/U04/U06/U07/U09为`independent_business`，U28为`independent_research`；U05市场级环境、U13资金证据、U08私有排除，其余单元按上下文/证据/风险/数据/支持/观察/复核职责分类。治理manifest动态发现全部注册单元，默认UNKNOWN，未来U32+必须显式声明，不能靠静态ID白名单。
- 公开票行结构契约`U31_PUBLIC_UNIT_TICKET_ROW_001`：正式正向票与负向doubted行均须有合法symbol和非空reason；观察票可无reason但仍须合法symbol。它只校验结构，不认证事实真实性或raw-source lineage。
- 矩阵的`formal_unit_count`只是结构合格强票箱数量，尚未应用角色资格；U31适配器才按治理manifest、角色、日期、私有状态和票箱契约计算最终正式单元数。
- CI证据：精确代码/测试HEAD `d675a357dc417edb995e3d887bdb12b28cd3baf7` 的Core Run `53089963118`、U28 Run `53089963094`、U27 Run `53089963154`全部SUCCESS，各3162 tests / OK；随后PR #532 HEAD `eea702a6f4322c4a3d47b08e7f9ef5a2badedc57`只追加PROGRESS、自学习、契约与单元蓝图文档，无代码变化。治理manifest artifact `18381481575`回读确认29单元、8个正式资格候选、0个UNKNOWN。Freshness Run `53089963137`失败：main相对PR事件base推进5个自动报告提交，唯一变化文件均为`reports/notifications/outbox/.worker.lock`；未覆盖运行锁、未force-push。PR #535四文件严格bool/四周期分层补丁已复用到#532提交`d675a357...`，#535仍开放但不得重复合并。
- 详细契约：主候选分支`docs/U31_RESONANCE_EVIDENCE_MATRIX_CONTRACT.md` §14、`core/u31_unit_eligibility.py`、`core/u31_public_output_schema.py`、`core/u31_matrix_decision_adapter.py`。本README及本目录仍是候选文档，不替代main权威入口。


## U31只读CLI接线推进（2027-01-01）

PR #532候选代码/测试HEAD：`82e2d51b893d189b37226639936a6c98d16af851`。现有矩阵CLI新增显式参数`--evaluate-convergence`；启用后直接调用`ci.governance_manifest.build_manifest()`读取实时注册表/职责资格，再由`core.u31_matrix_decision_adapter.evaluate_u31_matrix_candidates()`生成只读逐标的评估，并写入输出`u31_convergence`字段。无需人工传入静态单元名单或手工manifest；不启动任何业务单元、不触发调度、不写runtime-data、不修改上游。

精确HEAD的Core、U27、U28三组CI均SUCCESS，完整回归各`3164 tests OK`；治理manifest回读`units=29 errors=0 warnings=2`。CLI接线测试使用隔离矩阵夹具，验证两个合格单元输出`special_pending_risk_review`、不生成评分/排名且不修改上游。当前仍为PR #532候选，不代表生产启用。

暂时越过项：风险审核者身份认证、证据引用实际解析、可信raw-source lineage、历史回放/样本外验证均保留UNKNOWN/pending及独立任务，不阻塞矩阵/CLI主链。Freshness仍失败是分支落后main的运行锁快照提交：截至main `b34bb613fac4b11a43eaa8021d99052fdbae1029`，相对PR事件base有11个提交，但比较文件仅`reports/notifications/outbox/.worker.lock`；未覆盖锁、未强推、未合并。


## 2027-01-01 U31后续实现链校正（以PR #545–#547候选为准）

- PR #545提供唯一只读推荐入口`ci/u31_recommendation_entry.py`：矩阵构建后由适配器内部调用权威`governance_manifest.build_manifest()`，不再以PR #532临时`--evaluate-convergence`作为最终入口。#545继承PR #532代码基础并继续加强公开输出契约、动态公开单元融合视图和风险回执fail-closed。
- PR #545精确HEAD `44aca2f26120f07e45d6932a4149776a5fbebe35`：U28 Run `53096239316` / Job `164418773739` SUCCESS，3186 tests OK；Freshness当时SUCCESS。当前main相对其base新增3个提交，比较文件仅`reports/notifications/outbox/.worker.lock`。
- PR #546在#545之后恢复严格字面bool校验、隐私状态UNKNOWN拒绝、同单元重复票/理由/lineage冲突披露；精确HEAD `7df13d0daaf346b86a00deaf8ea5f7b4bf2a2c9b` 的U28 Run `53102234651` / Job `164437568869` SUCCESS，3190 tests OK。Freshness因base落后main 3个运行锁快照提交失败，与测试结果分开。
- PR #547继续补理由融合第一步：仅按Unicode NFKC、空白折叠、casefold识别完全相同文本；保留原始理由；不把不同措辞推断为语义互补，不推断语义冲突或来源独立。精确HEAD `99233175880aa04713150f919f663f4716f4efa4` 的CI正在运行，结果待回读。
- 三个PR均为Draft/Open、未合并；U31仍未注册、未调度、未部署、未生产启用。风险身份认证、真实来源lineage、理由语义类型/互补模型、历史回放/样本外仍是独立后续任务，不阻塞唯一入口和精确文本融合主链。


### PR #547理由融合验收回执（最终代码/测试HEAD）

PR #547最终代码/测试HEAD为`710503548af7a86f5da32974a75412d7ae353e0b`，U28 Run`53103061710`/Job`164440125032` SUCCESS，**3198 tests OK**；治理manifest 29 units、0 errors、2 warnings。后续仅提交文档记录，代码/测试未变。Freshness Run`53103061680`因PR base落后main 3个运行锁快照提交失败，head与事件base一致；未修改运行锁。

## 本次融合主干更新（2027-01-01）

当前候选统一入口为`integration/u31-unified-self-learning-20270101`。本目录蓝图/一览表仍保留其候选来源属性；现行U31口径以主干候选`docs/blueprint.md §48.7–§48.8`和U31唯一契约为准。旧阶段文字只作历史，不得覆盖最新动态维度与自我学习系统边界。
