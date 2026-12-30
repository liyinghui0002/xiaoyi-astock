# 多 AI 共享池写入授权审核契约：三项必查 → authorization_ref → 写后回读（接手必读）

> 规则 ID：`MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL_001`（段 90）。
> 2026-12-30 段 90。上位规则：`MULTI_AI_SHARED_POOL_CLOUD_001` / `MULTI_AI_POOL_CONTRACT_001` / `MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001` / `MULTI_AI_DAILY_FEEDBACK_001` / `MULTI_AI_SCHEMA_MAPPING_001` / `MULTI_AI_B_FIELDS_SCHEMA_001` / `MULTI_AI_INDEPENDENT_INFERENCE_001`、`MULTI_AI_OWNER_INTENT_ONBOARDING_001`（意图一页纸 `docs/MULTI_AI_PARTICIPATION_INTENT.md`）、`MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001`（运营契约 `docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md`）。
> **本文件是「写入前的审核关卡」约定与接手说明，不是身份认证入口、不是自动审核器、不是第二套共享池或第二套字段 schema。文档已写 ≠ 每次写入已自动审核 ≠ 身份认证已实现 ≠ 每日自动执行已生效 ≠ 生产验收。**

## 一、一句话目的（Owner 的话）

很多不同 AI（不同账号也算）每天把结果反馈到云仓共享池，系统长期对比「什么样的思维、为什么选这个票」，选最优、自我学习，让整个小艺选股大系统跟着升级。

段 87 写了**我们想干什么**，段 89 写了**每天怎么跟进、先锁定后揭盲再比较、引用怎么留**；**本文件补最后一环：一条记录被写进共享池之前，谁按什么顺序查哪三件事、把授权依据留在哪里、写完怎么证明没写错**。没有这一环，「人工/授权审核」只是一句话，无法复核；有了这一环，154 条历史同源抽取与后续每一批授权审核写入才有可追溯边界。

## 二、先对账再动手（已有能力不重造）

按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 V2 防重复开发核查，工程侧**已全部存在**：

| 已有能力 | 唯一入口 / 证据 |
|---|---|
| 共享池硬边界六条（不产生买卖建议、不写 U08/U27、最小必要字段、写入需人工/授权审核、身份认证未实现） | 云仓 `shared_pool/README.md`「硬边界」「每日反馈」小节 |
| 写入流程 4 步（本地 append → 只读导出 → 人工审核后追加 → 只读对比） | 云仓 `shared_pool/README.md`「写入流程」节 |
| 扁平白名单字段（11 顶层 + extra `reason`/`risk_note`/`consensus_units` + B 类 10 字段）、正则与 BOXES 单一语义源 | `core/multi_ai_pool.py`；导出 `ci/multi_ai_pool_export.py`；快照 `MULTI_AI_SNAPSHOT_FIELDS` |
| 契约第六节 25 个设计字段的 A/B/C 三分类映射表（**P0-2 已落地**） | `docs/multi_ai_schema_mapping.md`（`MULTI_AI_SCHEMA_MAPPING_001`，段 51） |
| B 类 10 字段字段级校验落地、导出/中转复用 `validate_b_field` | `MULTI_AI_B_FIELDS_SCHEMA_001`（段 65）、`core/multi_ai_pool.py`、`tests/test_multi_ai_b_fields_schema.py` |
| 成员表 `status` / `provenance` 两列、154 条 `main_system_output_extraction` 同源标注（**P1-1 已落地**） | 云仓 `shared_pool/README.md`「成员」「状态与来源（阶段 0 文档项）」 |
| 每日反馈固定五节、`index.jsonl` 幂等键与 digest、`auto_write_to_cloud=False` | `MULTI_AI_DAILY_FEEDBACK_001` / `ci/multi_ai_daily_feedback.py`、云仓 `shared_pool/daily_feedback/` |
| Owner 授权审核写入先例（段 86 `hunyuan9815` 首批 6 条） | 云仓 `shared_pool/README.md`「席位模型推理推荐与每日固定时刻同步」节、双仓自我学习摘要 |
| 揭盲时序铁律、8 阶段 checklist、`consumer_refs` 六字段、U26 唯一只读消费方 | `MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001`（段 89） |

**真实剩余缺口**（本段只补这三处，不重造上表任何一项）：云仓优化计划 `docs/multi_ai_collab_selection_optimization_plan_20261229.md` 的 **P2-3**——「共享池写入『人工/授权审核』无 checklist，3 项必查：①身份与授权引用 ②字段白名单 ③非买卖建议/非 U08/非 Secret；审核记录留 `authorization_ref`」；以及 **P0-3 残余**——成员表已补 `status` / `provenance`，仍缺 `authorization_ref` 列。全仓核查 `authorization_ref` 此前仅出现于该优化计划一处，无落地。

## 三、三项必查 checklist（P2-3 核心）

**适用时点**：云仓 `shared_pool/README.md`「写入流程」第 3 步「人工审核后追加到本目录 `recommendations.jsonl`，并写当日可读版」**之前**。审核是人工/授权动作，不是定时触发、不是平台自动 Hook；三项**全部通过才可写入，任一项未通过即不写入并在当日反馈中如实登记，不跳过、不事后补造**。

| # | 必查项 | 查什么（依据） | 未通过时 |
|---|---|---|---|
| ① | **身份与授权引用** | 写入席位的 `ai_id` 是否在云仓成员表已登记；`status` 是否允许本次写入（`REGISTERED / READ_ONLY` 且经 Owner 授权审核，或 `UNREGISTERED / READ_ONLY` 明确不得写入）；是否留有可复核的 `authorization_ref`（见第四节）；是否沿用既有「人工/授权审核」先例而不声称自动化外部写入 | 无登记 / 无授权引用 / 声称自动写入 → `review_rejected_no_authorization`，不写入 |
| ② | **字段白名单** | 每条记录是否只含 `core/multi_ai_pool.py` 白名单字段（11 顶层 + extra 3 项 + B 类 10 字段）；是否经 `ci/multi_ai_pool_export.py` 只读导出；是否符合 `docs/multi_ai_schema_mapping.md` 的 A/B/C 分类（**C 类只留隔离区不落池**）；幂等键 `ai_id+unit_id+data_date+symbol+box` 不冲突；`reason` ≤200 字单行；B 类枚举由 `validate_b_field` 单一语义源校验 | 未知字段 / 嵌套对象 / C 类字段 / 幂等冲突 → `review_rejected_field_whitelist`，不写入 |
| ③ | **非买卖建议 / 非 U08 / 非 Secret** | 是否不构成买卖建议、不下单、不投票、不覆盖主系统单元输出；是否不含 U08 私有数据/持仓/成本/凭证/token/secret/password 及 `FORBIDDEN_SUBSTRINGS`；是否不写 U27 通知 outbox、不推消息、不放原始聊天文本或自由观点长文；是否符合云仓 README 硬边界六条 | 命中任一禁止项 → `review_rejected_hard_boundary`，不写入 |

**谁验**：Owner 授权下的人工/授权审核流程（沿用段 86 先例）；**不是**自动审核器、不是身份认证入口、不是新席位自助通过。
**存证位置**：审核结论与 `authorization_ref` 留在当日 `shared_pool/daily_feedback/<日期>.md` 的当日节与云仓 `shared_pool/README.md` 成员表 `authorization_ref` 列；**不新增 `index.jsonl` 行、不改其 digest、不改固定五节生成器结构、不追溯改写 `recommendations.jsonl` 历史 160 条与 154 条 provenance**。

## 四、`authorization_ref` 最小引用契约

**只作可复核的只读引用，不变成第二套接口、不自动拉取、不携带任何凭据或 token。** 六字段最小充分集：

| 字段 | 语义 | 约束 |
|---|---|---|
| `ref_kind` | 授权依据类型 | `owner_instruction` / `task_card` / `progress_segment` / `unknown` 之一；不得臆造为已核验的身份认证 |
| `ref_text` | 依据的简短白话描述 | ≤80 字，不含凭据、token、secret、原始聊天文本 |
| `ref_location` | 依据所在的可读位置 | 仓内文档路径 / 段号 / 工单号之一；不可核验写 `UNKNOWN` |
| `ref_ai_id` | 被授权写入的席位 | 必须等于云仓成员表已登记的 `ai_id`；未登记写 `UNREGISTERED` |
| `ref_scope` | 授权范围 | `owner_authorized_review_only`（默认）；**不得**写 `automatic_external_write` / `identity_verified` |
| `ref_verified` | 是否回读核验 | `true` 仅当依据位置已真实回读；否则 `false` / `UNKNOWN`，不猜 |

- 成员表 `authorization_ref` 列只填 `ref_kind` 与 `ref_location` 的可读摘要（或 `UNKNOWN（未留存引用）`），**不填凭据、不追溯臆造历史授权**；`xiaoyi1` / `xiaoyi_duck` 首批登记未留存独立工单引用，如实写 UNKNOWN。
- `authorization_ref` 与段 89 `consumer_refs` 互不替代：前者管**写入前授权依据**，后者管**比较时只读引用**；两者都不自动拉取、都不携带凭证。

## 五、写入流程四步中的审核关卡与写后回读

沿用云仓 README「写入流程」既有 4 步，**只在第 3 步前插入审核关卡，不新增步骤、不改唯一入口**：

1. 小艺仓本地 `core.multi_ai_pool.append_recommendation(...)` → `data/multi_ai_pool/recommendations.jsonl`
2. 只读导出 `python3 ci/multi_ai_pool_export.py --ai-id <ai_id> --format jsonl`
3. **【审核关卡】** 按第三节三项必查逐项核验 → 留 `authorization_ref`（第四节）→ 经 Owner 授权审核后追加到云仓 `recommendations.jsonl`，并写当日可读版
4. 对比：小艺仓 `ci/multi_ai_compare_audit.py`（只读，不裁决优劣）

**写后回读**：追加完成后回读文件 SHA 与内容（沿用既有 `CROSS_SYSTEM_LOG_RECONCILIATION_001` 与 `EVIDENCE_DRIVEN_PROGRESS_001` 纪律），确认只增本批记录、历史 160 条/154 条 provenance 逐字不变、`index.jsonl` 行数与 digest 不变；回读结果与审核结论同留当日反馈节。**写后回读通过 ≠ 每日自动执行已生效 ≠ 身份认证已实现 ≠ 生产验收。**

## 六、与「选最优 / 自我学习」的关系

本契约**只管写入前的授权与合规关卡**，不参与、不改变段 89 的揭盲时序、8 阶段 checklist、`consumer_refs` 与「选最优」语义：选最优仍是长期可复核、经 Owner 审查的**候选改进**进 U26 自我学习与双仓自我学习箱，**不投票、不自动改策略/权重/阈值/推荐、不覆盖单元输出**。三项必查不是评分、不是席位加权、不是按账号数裁决。

## 七、硬边界与状态分层

- **不新建**：平行共享池 / 中央审核器 / 自动审核器 / 身份认证入口 / 第二套字段 schema / 第二套反馈包 / 第二套比较器 / 中央揭盲器 / 新触发器。
- **不改**：单元代码、评分、阈值、调度组、cron、Secret、Runner、通知、交易、U08、runtime-data、`22163013` prompt、云仓 `recommendations.jsonl` 历史 160 条与 154 条 provenance、`index.jsonl` 与 digest、固定五节生成器结构、成员表既有单元格值（只加 `authorization_ref` 列）。
- **不执行**：`run_now` / dispatch / rerun / cancel；不开放外部 AI 自动写入；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 outbox、原始聊天文本。
- **不构成**：买卖建议、下单、投票、覆盖主系统单元输出；`authorization_ref` 不是数字签名、不是身份核验结论。
- **状态分层互不冒充**：契约已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 每次写入已自动审核 / 每日自动执行已生效 / 真实行情核验 / 生产验收。真实身份认证入口、独立推演、盲测、自动 OutcomeLabel 能力画像仍未实现，如实 UNKNOWN。

## 八、接手清单（下一个 AI 最快最直白）

1. 先读段 87 意图一页纸 `docs/MULTI_AI_PARTICIPATION_INTENT.md` 并复述四句话，再读段 89 运营契约 `docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md`。
2. **写入任何记录到云仓共享池之前**，按第三节三项必查逐项核验，任一项未通过就不写入、在当日反馈如实登记。
3. 按第四节留 `authorization_ref`（六字段最小充分集），核对成员表 `authorization_ref` 列；不可核验写 `UNKNOWN`，不臆造。
4. 写完回读 SHA，确认历史记录与 `index.jsonl` 逐字不变；困难、解决思路、解决办法写入双仓自我学习箱，问题查云仓 `ERROR_BOX.md`、办法查 `SUCCESS_CASES.md`。
5. 回读 `PROGRESS.md` 顶部最新段、大蓝图 §14 一览表与 §45.36、云仓 `shared_pool/README.md`，从尚未完成处续接。
