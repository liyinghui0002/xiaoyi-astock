# 多 AI 长期对比运营契约：每日节奏 → 锁定揭盲 → 选最优 → 自我学习（接手必读）

> 规则 ID：`MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL_001`（段 89）。
> 2026-12-30 段 89。上位规则：`MULTI_AI_OWNER_INTENT_ONBOARDING_001`（意图一页纸 `docs/MULTI_AI_PARTICIPATION_INTENT.md`）、`MULTI_AI_SHARED_POOL_CLOUD_001` / `MULTI_AI_POOL_CONTRACT_001` / `MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001` / `MULTI_AI_DAILY_FEEDBACK_001`、`MULTI_AI_INDEPENDENT_INFERENCE_001`、`MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001`、`CROSS_SYSTEM_LOG_RECONCILIATION_001`。
> **本文件是运营约定与接手说明，不是中央调度器、不是平台自动 Hook、不是身份认证入口，也不新建任何代码/推荐/自动化任务。文档已写 ≠ 每日自动执行已生效 ≠ 生产验收。**

## 一、一句话目的（Owner 的话）

很多不同 AI（不同账号也算）因被驯化后的性格、当时调用的模型不同，同一时点选出的股票不一样；让他们按原有的运行实践**每天跟进、反馈到云仓共享池**；系统**长期对比「什么样的思维、为什么选这个票」**，**选出最优**，喂给 U26 自我学习、自我迭代升级，让**整个小艺选股大系统跟着升级**。

段 87 已把这层意图写成一页纸；**本文件补的是「怎么把这套意图变成可复核的运营约定」**：谁在什么时点做什么、按什么顺序、留什么证据、谁有权下结论。

## 二、先对账再动手（已有能力不重造）

按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 V2 防重复开发核查，工程侧**已全部存在**：

| 已有能力 | 唯一入口 |
|---|---|
| 每日反馈包（固定五节、幂等键、digest、只读生成） | `ci/multi_ai_daily_feedback.py`，云仓 `shared_pool/daily_feedback/` 与 `index.jsonl` |
| 席位身份卡与准入对账 | `MULTI_AI_DAILY_FEEDBACK_SEAT_BRIDGE_001` / `..._SEAT_ADMISSION_PARITY_001` |
| 独立性四态与「先锁定后揭盲」标注 | `ci/multi_ai_compare_audit.py` 的 `comparison_layering_attribution`（段 76），云仓契约第 13 节 |
| 按 `independence_status` 分组统计、不混算 | 同上 `by_independence`；`agreements` / `ai_only` 不合并、不求和 |
| T+1/T+3/T+5/T+10 后续表现状态分层 | 同上 `OUTCOME_HORIZONS` / `REVEAL_STATES` / `OUTCOME_STATES`；段 77–85 每日反馈桥接与字段自洽 |
| 云仓共享池 160 条、4 席位、154 条历史 provenance | 云仓 `shared_pool/README.md` 与 `recommendations.jsonl` |
| 自我学习与案例知识沉淀 | `units/u26_learning.py`（append-only、不自动改写策略）、`core/ai_feedback.py` |

**真实缺口在运营契约层**（云仓 `docs/multi_ai_collab_selection_optimization_plan_20261229.md` P1-2 / P2-1 / P2-2）：① 揭盲/比较/后续表现**没有 owner 与 `consumer_refs` 格式**；② 缺「每日协同节奏」最小约定；③ 8 阶段（HOST_STARTED → WRITEBACK_AUTHORIZED）未 checklist 化。三者都**不需要新建系统**，只需要把既有入口按 Owner 意图串成一条可复核的约定链。

## 三、每日最小节奏约定（P2-1，沿用既有时间阶段，不新建 cron）

| 环节 | 约定 | 依据／边界 |
|---|---|---|
| 输入快照 | 同一 `snapshot_id`／同一公共事实与规则版本下各席位独立出稿；输入只含公共事实、数据快照、来源/时间/质量标记与 U01–U29 规则包 | 云仓 `shared_pool/README.md`「写入流程」、`MULTI_AI_INDEPENDENT_INFERENCE_001`；不复制其他席位输出 |
| 出稿时点 | 按**原有运行实践**的实时跟进与时间阶段（见 `docs/deployment.md` 第二节调度表、`ci/schedule_registry.py` 的 `ACTIVE_SCHEDULE_MAP`、`core/clock.py` 窗口、云仓 README「全时间阶段同步任务表」）；盘后 15:30 之后为当日完整出稿的合理窗口 | 段 86 全时间阶段同步任务表；**不新建 cron、不改调度组、不 `run_now`** |
| 锁定 | 各席位**先锁定本席位输出**（锁定时间、快照锚点、摘要），再允许看到其他席位输出 | 云仓契约第 13 节「先锁定后揭盲」；`locked_before_reveal_declared` 只是声明顺序，不等于揭盲已核验 |
| 每日反馈 | 每天一次，按反馈日期 `<YYYY-MM-DD>`；当天无新增也要反馈 `feedback_no_new_records` / `no_pool_data`，不跳过、不补造 | `MULTI_AI_DAILY_FEEDBACK_001` 固定五节、`index.jsonl` 幂等键一行一天 |
| 揭盲 | 锁定之后才揭盲；建议不早于 16:30（StockApi 盘后 16:30 更新的既有观测），但**揭盲是人工/授权审核动作，不是定时触发** | 云仓 `AI_SELF_GOVERNANCE.md` 16:30/16:45 探针口径；不启用新触发器 |
| 审核与回写 | Owner 授权审核后由人工/授权流程追加；写后回读文件 SHA 与内容 | `auto_write_to_cloud=False`、`writeback_state=owner_authorized_review_only` |

> 这张表是**运行约定**，不是中央调度器、不是自动化任务清单；契约明确「不预建中央调度器」。owner 是「各席位自己的宿主 + Owner 授权审核」，不是新角色或新门禁。

## 四、8 阶段 checklist（P2-2，本段归纳，每阶段「未验证 = UNKNOWN」）

> 首尾沿用优化计划给出的 `HOST_STARTED → WRITEBACK_AUTHORIZED`；中间 6 个阶段名是**按既有运行链路归纳的运营标签**，不是历史既有阶段常量、不是代码状态机、不冒充平台自动 Hook。任何阶段无证据一律写 `UNKNOWN`，不得跳级、不得倒推。

| # | 阶段 | 验收物 | 谁验 | 存证位置 |
|---|---|---|---|---|
| 1 | `HOST_STARTED` | 席位宿主已启动并接入项目入口 | 席位宿主／接手 AI | 席位侧隔离区；公共仓不存私有会话 |
| 2 | `ENTRY_LOADED` | 已读 `AGENTS.md`、意图一页纸、启动自检、preflight；复述四句话 | 接手 AI | `PROGRESS.md` 顶部最新段、当日推进事实 |
| 3 | `SNAPSHOT_LOCKED` | 同快照/同规则版本的输入锚点（`snapshot_id`／`as_of`／规则版本） | 席位宿主 | 席位侧结构化记录；公共仓仅最小化字段 |
| 4 | `INDEPENDENT_DRAFT` | 本席位独立候选 + 「为什么选这个票」的结构化理由 | 席位宿主 | 云仓 `shared_pool/recommendations.jsonl`（经授权审核） |
| 5 | `OUTPUT_LOCKED` | 锁定时间、摘要锚点、`locked_before_reveal_declared` 声明 | 席位宿主 + Owner 授权审核 | `ci/multi_ai_compare_audit.py` 的 layering manifest（显式提供，零 IO） |
| 6 | `AUTHORIZED_WRITEBACK` | 每日反馈包 + 授权审核回写 + 写后 SHA 回读 | Owner 授权审核 | 云仓 `daily_feedback/<日期>.md` + `index.jsonl`；双仓自我学习箱 |
| 7 | `REVEALED_AND_COMPARED` | 揭盲时序证据、按独立性四态分组的对比、不混算 | U26 只读消费方 | `ci/multi_ai_compare_audit.py` 的 `independence_layering` 注解、云仓评审资料 |
| 8 | `WRITEBACK_AUTHORIZED` | 长期对比结论/候选改进经审核回写，喂给自我学习 | Owner 授权审核 | 双仓 `docs/self_learning/`、U26 案例与学习基础 |

## 五、揭盲时序、owner 与 `consumer_refs`（P1-2）

**时序铁律：先锁定 → 后揭盲 → 再比较。** 未锁定就看到其他席位输出，按 `MULTI_AI_INDEPENDENT_INFERENCE_001` 标 `peer_output_visibility=visible_before_run` / `independence_status=NON_BLIND` / `generation_provenance=model_inference_visible_peers`，**不冒称 `INDEPENDENT`、盲测、同快照比较或模型身份已核验**。

**owner 归属**：

| 事项 | 负责方 | 说明 |
|---|---|---|
| 揭盲动作与揭盲时序声明 | 各席位宿主 + Owner 授权审核 | 不设中央揭盲器、不设门禁 |
| 记录对比 | `ci/multi_ai_compare_audit.py`（唯一对比入口） | 纯内容判定、零 IO/零网络/无时钟、显式提供 manifest |
| 按 `independence_status` 分组统计 | 同上 `by_independence` | 四态（`INDEPENDENT`/`NON_BLIND`/`COPIED_REFERENCE`/`UNVERIFIED`）不混算，未标注 ai_id 单列 `undeclared_ai_ids` |
| 后续表现声明 | 同上 `OUTCOME_HORIZONS` = T+1/T+3/T+5/T+10 | 只接受布尔窗口标记，**不计算收益、不臆造行情**；未成熟/缺失/不可比保持 pending/unknown |
| 长期对比只读消费方 | **U26** | `units/u26_learning.py` append-only、不自动改写策略；结论是候选改进，不自动改评分/权重/阈值/推荐 |

**`consumer_refs` 格式契约**（本段定义，供审核材料与自我学习箱引用，是**只读引用数组**，不是外键、不是自动拉取、不是新入口）：

| 字段 | 类型／约束 |
|---|---|
| `ref_type` | 有限集：`daily_feedback` / `independence_layering` / `compare_report` / `outcome_horizon` / `self_learning` |
| `ref_path` | 仓库相对路径或云仓资料路径；禁 URL／绝对路径／路径穿越 |
| `ref_digest` | SHA256 字符串或字面量 `UNKNOWN`（不臆造） |
| `as_of` | ISO 时间字符串或 `UNKNOWN` |
| `consumer_unit` | 固定 `u26_learning`（只读消费方） |
| `verified` | 布尔，缺省 `false`；`true` 必须有可回读证据，否则一律 `false` |

> 引用只用于**审核材料与回执可追溯**；不触发读取、不写共享池、不覆盖单元结论、不携带凭证/token/secret、U08 私有数据或原始聊天文本。

## 六、「选最优」的正确语义（防误读）

**选出最优是长期积累、可复核、经人工/Owner 审查后的结论**，不是单次命中就给账号贴标签，更不是按席位数量加权投票。

- 长期比的是**思维与理由质量**：发现提前量、误报漏报、风险回撤、证据质量、样本外表现分层；按模型、账号、任务配置分层，不混算同源抽取。
- 结论形态是**候选改进**，进入 U26 案例与学习基础 + 双仓自我学习箱；**不投票、不自动改策略/权重/阈值/推荐、不覆盖主系统单元输出**。
- 154 条历史记录均为 `main_system_output_extraction`（同源抽取），**不得作为 `INDEPENDENT` 独立性样本**；`counts_are_consensus_evidence=False` 恒真。
- 状态分层：对比计数 / 独立性分组 / 揭盲时序 / 后续表现声明 / 精确 HEAD CI / 已合并 / 每日自动执行生效 / 真实行情核验 / 生产验收**互不冒充**；`coherence_verified`、`reveal_state` 等只是字段对账，不代表独立推演、揭盲或收益已核验。

## 七、硬边界

不新建平行共享池／中央调度器／推荐器／身份认证入口／第二套反馈包／第二套比较器／中央揭盲器；不改 `registry.py`、U01–U30 单元代码、评分/阈值/策略/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data；不改 `22163013` 的 prompt；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不开放外部 AI 自动写入；不追溯改写云仓 160 条 `recommendations.jsonl`、154 条历史 provenance、`index.jsonl` 与 digest；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 outbox、原始聊天文本或自由观点长文；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出。真实身份认证入口、物理输入隔离、自动 OutcomeLabel 能力画像仍未实现，如实 UNKNOWN。

## 八、接手清单（下轮「继续」先读）

1. 先读 `docs/MULTI_AI_PARTICIPATION_INTENT.md`（意图）、本文件（运营约定）、`PROGRESS.md` 顶部最新段、`docs/blueprint.md` §14 一览表与 §45.35、云仓 `shared_pool/README.md`。
2. 按 `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 与启动自检识别席位与进度，用四句话复述意图。
3. 任何「长期对比/选最优/揭盲」动作先对账第三节～第六节的既有入口与 owner，不重造系统；每阶段无证据写 `UNKNOWN`。
4. 写后回读 SHA，把困难、解决思路、解决办法写入双仓自我学习箱；问题查云仓 `ERROR_BOX.md`、办法查 `SUCCESS_CASES.md`。
