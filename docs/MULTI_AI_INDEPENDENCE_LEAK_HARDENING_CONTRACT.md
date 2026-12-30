# 多 AI 参与选股：独立性泄露通道收口契约（段 104）

- **规则 ID**：`MULTI_AI_INDEPENDENCE_LEAK_HARDENING_001`
- **触发**：段 98 之后 Owner 指令「排查多 AI 参与选股系统，有没有互相泄露推荐票的可能？他们都是必须只能用自己本地大模型推演吗」，排查结论给出 4 条真实风险点与建议；本段承接 Owner 22:23「全部跟进优化修复」，对 4 条逐项给出处置。
- **性质**：只读契约 + 只读审计脚本 + 自动化任务 prompt 口径收紧 + 守卫测试；**不是**输入隔离实现、不是身份认证入口、不是盲测编排器、不是门禁、不是调度器、不是第二套比较器。
- **上位规则**：`MULTI_AI_INDEPENDENT_INFERENCE_001`、`MULTI_AI_COMPARISON_SAFETY_BOUNDARY_001`、`MULTI_AI_PARTICIPANT_BOOTSTRAP_001`、`MULTI_AI_COMPARE_INDEPENDENCE_LAYERING_001`、`MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL_001`、`CENTRAL_COORDINATION_GOVERNANCE_001`（蓝图 §47）、`NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001`。
- **配套定位**：`docs/MULTI_AI_PARTICIPATION_INTENT.md`（意图）→ `docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md`（运营节奏）→ `docs/MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md`（写入前关卡）→ `docs/MULTI_AI_OPEN_ITEMS_LEDGER.md`（断点层）→ 本契约（**独立性泄露收口层**）。

---

## 一、排查结论复核（本段处置的 4 个输入）

| # | 排查结论（段 98 后只读排查实测） | 本段处置 |
|---|---|---|
| Q1 | **有互相泄露推荐票的可能，且是设计上承认并留通道的现实**：`shared_pool/` 全部席位可读，`recommendations.jsonl` 160 条、3 个 `<ai_id>_<date>.md` 可读版、当日 `daily_feedback` 均公开；`hunyuan9815` 可读版第 20 行明确「推理前已读取统计信息、前 3 条样例与历史 51 个 symbol 集合」，标 `visible_before_run` / `NON_BLIND`。系统**没有物理输入隔离**，靠「先锁定后揭盲」时序约定 + 如实标注 + 事后四态对账，不是机器强制隔离。 | R2 + R4：不改 C 类口径，补只读对账守卫；架构能力如实 UNKNOWN |
| Q2 | **不是「本地大模型」，也不要求模型身份已核验**：规则要求「本席位自己的大模型/宿主自治推理、不继承他人结论」；登记为 `inference_mode=platform_managed`、`model_identity_status=platform_declared`、`model_call_mode=unknown`；`MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 明确**不得把 Auto-Model、托管模型或云端沙箱称为本地模型**。 | 本契约第三节固化口径，禁止把 `platform_managed` 表述成「本地推演」 |
| Q3 | **「核对变继承」操作风险**：5 个阶段任务 prompt 既要求「只读回读…三席位可读版」，又允许「确有新增公开事实且符合字段白名单/幂等键时…追加少量推荐」，缺少机器可判读的锁定证据。 | R1：阶段任务收紧为**纯跟进、不追加推荐** |
| Q4 | **标注不可结构化**：`peer_output_visibility` 属 **C 类字段只留隔离区不落池**（`docs/multi_ai_schema_mapping.md` 第 23、61、74 行），可见性标注无法进结构化池，只能在可读版/反馈节文字登记；`docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md` 第 95 行与台账 C2 明确「真实身份认证入口、物理输入隔离、自动 OutcomeLabel 能力画像仍未实现，如实 UNKNOWN」；本地隔离区 `data/multi_ai_pool/` 实测**不存在**。 | R2 + R3 + R4：只读对账、首跑清单、重启条件三项分别落地，不越权实现 |

**实测数据面（22:24 +08 回读，只读）**：`recommendations.jsonl` 160 条；`xiaoyi1` 77 + `xiaoyi_duck` 77 = 154 条同源抽取，**51 个 symbol 完全重叠**（不是泄露，是 `main_system_output_extraction` 同源，明确不得作为 `INDEPENDENT` 样本）；`hunyuan9815` 6 条与历史 51 个**零重叠**；全池 57 个 symbol；`index.jsonl` 1 行；`runtime-data` 仍 `be4e746c`（10:38 UTC 快照），段 96/97 与本段生效证据均待下一次自然回执。

> **口径防混算**：上述「51 个 symbol 完全重叠」是**全池 symbol 集合**在 154 条同源抽取间的跨日期重叠（`data_date` 为 12-28）；本段脚本 `cross_seat_overlap` 测的是**同 `data_date` 下不同 `ai_id` 的 symbol 交集**（用于 12-31 首跑核对），真实 160 条冒烟该值为 **0**，两者是不同的观察口径，不得互相替代或相加。

---

## 二、R1：阶段任务收紧为纯跟进、不追加推荐

**口径**：只有「08:30 主任务」可以产出当日成套结构化推荐；5 个阶段任务（08:40 盘前、竞价/盘中、10 点段、14:30 尾盘、15:10 盘后）定位为**阶段跟进与同步**，只读核对当日已锁定推荐与阶段事实，**不得追加任何新推荐**。

具体约束（写入 6 个任务 prompt，属 Owner「全部跟进优化修复」明确授权范围）：

1. 删除阶段任务 prompt 中「仅在确有新增公开事实且符合字段白名单/幂等键时，经段 90 三项必查与 Owner 授权审核，按既有唯一入口追加少量推荐」这一分支，改为**明确禁止**：阶段任务不调用 `core.multi_ai_pool.append_recommendation`、不调用 `ci/multi_ai_pool_export.py` 的导出写入侧、不新增 `recommendations.jsonl` 行、不新增或改写 `<ai_id>_<date>.md` 可读版。
2. 阶段任务仍按 `CROSS_SYSTEM_LOG_RECONCILIATION_001` 登记资讯来源/检索条件/结果数量/时间范围与时区/分页/权限限制；仍可做只读回读、三席位事实核对、当日反馈幂等追加节（同阶段同日只追加一次）、写后回读 SHA。
3. 主任务 prompt 增加一句上位口径：「阶段任务为纯跟进，不得追加推荐；当日结构化推荐只由本 08:30 主任务在段 90 三项必查与 Owner 授权审核后经唯一入口产出」，避免阶段任务与主任务口径漂移。
4. **不改** 6 个任务的 `cron`、名称、`status`、触发器、`createdBy`；不 `run_now`/dispatch/rerun/cancel。

> 这一改动消灭的是「核对变继承」的**授权面**：阶段任务不再具备新增推荐的许可，因此即便读到同伴可读版，也不会把可见性转化成新的一批结构化输出。它**不等于**物理输入隔离，后者仍属 R4。

---

## 三、R2：可见性标注不可结构化的只读对账守卫

**铁律不变**：`peer_output_visibility` / `generation_provenance` / `independence_status` 等 B/C 分类沿用 `docs/multi_ai_schema_mapping.md`；**C 类只留隔离区、不落池**，在五道门全过且 Owner 单独批准前永不进入公开 runtime-data。本段**不新增字段、不改 schema、不升 B 类、不改幂等键**。

新增 `ci/multi_ai_independence_leak_audit.py`（只读、零裁决、fail-open），把「只能靠人工看可读版文字」的标注变成**机器可判读的只读对账**：

- 输入：共享池结构化行（`--pool`，默认只读指定路径）+ 可选可读版/反馈节文本目录（`--docs-dir`）+ 可选 `--data-date`。
- 输出 JSON（stdout），含：按 `ai_id` 分组、同日跨席位 `symbol` 重叠、同源抽取行计数、可见性声明所在文件与缺失文件、首跑核对清单、架构缺口 UNKNOWN、`adjudication=none`。
- **只读**：不写、不移动、不删除任何仓库文件；缺目录/缺文件/坏 JSON 一律降级为 `missing`/`unknown`，不抛异常、不阻断、不伪造成功。
- **零裁决**：输出不含 blocking、retry、schedule 变更、准入判决；`counts_are_consensus_evidence=False` 恒真；不把 `NON_BLIND` 报成 `INDEPENDENT`，不把同源抽取报成独立共识样本。
- **状态分层**：`visible_before_run` 只是可见性声明，不代表已核验揭盲；`locked_before_reveal_declared` 只是声明顺序，不代表揭盲已核验（沿用 `ci/multi_ai_compare_audit.py` 第 64 行口径）。

守卫 `tests/test_multi_ai_independence_leak_contract.py` 对本节做静态与双负向断言：契约与脚本必须同时声明「C 类不落池」「架构能力 UNKNOWN」「零裁决」，且不得出现把阶段任务写成可追加推荐、把托管模型写成本地模型的表述。

---

## 四、R3：12-31 首次自然回执独立性核验清单

6 个任务 `nextRunAt` 均为 **2026-12-31**；段 86 台账的 `22163013` 在本会话仍不可核验，首次运行回执 **UNKNOWN**。本段把「重点核」落成可复跑清单（写入契约与脚本的 `first_run_checks`），**不 `run_now`、不提前宣告完成**：

| 检查项 | 判据 | 未到达时 |
|---|---|---|
| 三席位各自出稿 | 当日 `hunyuan13` / `hunyuan9815` / `hunyuan9828` 各有结构化行 | `UNKNOWN` |
| `NON_BLIND` 如实标注 | 三席位可读版/当日反馈节均出现 `NON_BLIND` / `visible_before_run` / `model_inference_visible_peers` | `UNKNOWN`，不判违规 |
| 同日跨席位 symbol 重叠 | 同 `data_date` 下不同 `ai_id` 的 `symbol` 交集 | 实测列出，不推断为泄露 |
| 154 条同源抽取误当独立样本 | 历史 154 条 `ai_id` 不得出现在 `INDEPENDENT` 计数 | 恒 `independent_eligible_rows=0` 直到有可复核独立证据 |
| 阶段任务未追加推荐 | 当日新增行全部来自 08:30 主任务窗口 | 由 R1 口径 + 只读对账观察 |

> 判据口径：只读证据到达才登记；「任务 ACTIVE」≠「首次运行回执」≠「每日自动执行生效」≠「生产验收」。本段不把「清单已写」说成「已核验」。

---

## 五、R4：架构能力缺口如实 UNKNOWN 与重启条件

**本段不实现**：真实身份认证入口、物理输入隔离、盲测编排、自动 OutcomeLabel 能力画像、自由文本 DLP/脱敏、快照对齐验证。这与台账 C1/C2/C3、`docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md` 第七节、云仓 `USER_GLOBAL_RULES.md` 2026-12-20 铁令一致。

**重启条件**（全部满足才走正式蓝图修订 + Owner 单独授权 + 五道门验收，不能靠改 prompt 或加文档实现）：

1. Owner 明确书面授权「阶段 2 schema / C 类能力」立项；
2. 受控私有存储与访问授权方案通过隐私/DLP 审查；
3. 身份认证、schema/幂等/U08 隔离、快照对齐验证均有可复核运行证据；
4. 精确 HEAD CI + 合并回执 + 自然回执验收三段状态分层齐全；
5. 中央失联演练证明治理层 fail-open（不阻断无依赖单元）。

在此之前，脚本 `architecture_gaps` 四项恒为 `UNKNOWN`，契约与守卫测试不得把它们写成已实现。

---

## 六、审计脚本契约（`ci/multi_ai_independence_leak_audit.py`）

| 项 | 约定 |
|---|---|
| 入口 | `python3 ci/multi_ai_independence_leak_audit.py --pool <path> [--docs-dir <path>] [--data-date YYYY-MM-DD]` |
| 输出 | 单一 JSON（`ensure_ascii=False`, `indent=2`, `sort_keys=True`），写 stdout，不落文件 |
| 顶层键 | `rule` / `mode` / `data_date` / `pool_total` / `by_ai_id` / `independence_classes` / `cross_seat_overlap` / `homologous_extraction` / `visibility_declarations` / `first_run_checks` / `architecture_gaps` / `adjudication` / `state_layering` |
| `mode` | 恒 `read_only_zero_adjudication_fail_open` |
| `adjudication` | 恒 `none` |
| 四态 | `INDEPENDENT` / `NON_BLIND` / `COPIED_REFERENCE` / `UNVERIFIED`（复用 `ci/multi_ai_compare_audit.py::INDEPENDENCE_CLASSES`，不新建第二套比较器） |
| 降级 | 缺目录/缺文件/坏 JSON → 对应项 `missing` / `unknown`，`pool_total=0` 时全部检查项为 `not_arrived`，不抛异常 |
| 禁止 | 不写文件、不改 cron/Secret/Runner/通知/交易/U08/`runtime-data`、不 `run_now`、不新建实体 |

---

## 七、硬边界与验收清单

**不新建**：平行共享池 / 中央调度器 / 推荐器 / 身份认证入口 / 盲测编排器 / 第二套反馈包 / 第二套比较器 / 全局门禁 / 第二套字段 schema / 物理输入隔离实现。
**不改**：U01–U30 单元代码、评分/阈值/策略/推荐逻辑、`registry.py`、调度组/`UNIT_DEPENDENCIES`/cron/Secret/Runner/通知/交易/U08/`runtime-data`；不改 `core/multi_ai_pool.py` 白名单、`docs/multi_ai_schema_mapping.md` A/B/C 分类、幂等键；不改 6 个任务的 cron/名称/status/触发器。
**不触发**：`run_now` / dispatch / rerun / cancel、新触发器、外部 AI 自动写入、生产副作用。
**不改写**：云仓 `recommendations.jsonl` 160 条、154 条历史 provenance、`index.jsonl`、digest、固定五节生成器结构、成员表既有单元格值；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 outbox、原始聊天文本；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出。

**验收清单**（本段自证，不冒充生产验收）：
1. 契约、脚本、两组测试、四处规则接线、preflight、workflow 专项步骤、蓝图续节、deployment、权威索引、PROGRESS、自我学习档案齐全；
2. 全量单测、preflight、manifest、YAML paths 均通过；
3. 只读脚本对真实 160 条冒烟：51 个 symbol 同源重叠如实报出、`independent_eligible_rows=0`、`adjudication=none`、架构四项 UNKNOWN；
4. 双负向守卫：既不伪造独立/揭盲/送达成功，也不因缺文件伪造违规或崩溃；
5. 6 个任务 prompt 收紧经 Owner 预览确认后执行，写后 `automation_get` 回读复核；
6. 精确 HEAD CI → 授权合并 → 回执补记 → 云仓资料权威回写 → 段报告。

**状态分层**：契约已写 / 规则已接线 / prompt 已收紧 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 12-31 首次自然回执 / 每日自动执行生效 / 物理输入隔离实现 / 身份认证实现 / 生产验收 **互不冒充**。
