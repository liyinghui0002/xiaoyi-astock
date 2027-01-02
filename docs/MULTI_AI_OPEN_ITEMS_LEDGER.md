# 多 AI 参与选股：未完成项与下一检查点台账（接手先读，第九十一段）

- **规则 ID**：`MULTI_AI_OPEN_ITEMS_LEDGER_001`
- **定位**：Owner 2026-12-30「还有多少未完成的？继续推进」的直接答复，也是**接手 AI 回答同一问题的唯一权威只读入口**。
- **性质**：只读台账 / 状态分层登记，**不是**新代码入口、不是门禁、不是平台自动 Hook、不是调度器、不是待办派发器。
- **配套**：`docs/MULTI_AI_PARTICIPATION_INTENT.md`（意图层，段 87）→ `docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md`（运营节奏层，段 89）→ `docs/MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md`（写入前关卡层，段 90）→ 本台账（**收口与断点层**，段 91）。

## 一、一句话目的

> **状态说明（2027-01-02）**：本文件原§1–9是2026-12-30历史快照；其中旧PR数量、旧分支HEAD和“禁止跨单元改代码/禁止新推荐器”等表述已被Owner后续决策修订。当前权威状态见§10–11；旧快照保留用于审计，不可当作当前执行清单。

把分散在 `PROGRESS.md` 断点续传段、云仓优化计划、休眠规则审计、任务板、开放 PR/Issue、双仓回执里的「未完成」**集中成一张可回读的分层清单**，并写清：哪些已经收口（附唯一承载文件）、哪些属于外部平台或需 Owner 单独授权、哪些只能等自然证据到达、什么证据到达才算完成、下一检查点顺序。

> **口径铁律**：先对账再答未完成；没有证据写`UNKNOWN`；不`run_now`、不擅自触发生产副作用。合并仅在授权范围内按精确HEAD、CI、回读和协作边界执行。「未完成」不是「待开发功能」的同义词。

## 二、实时核查快照（2026-12-30 14:5x +08，只读回读）

| 核查对象 | 实测结果 | 结论 |
|---|---|---|
| 主仓 main | `ed16e72`（段 90 合并回执补记） | 段 87–90 四段已合并 |
| 云仓 main | `2e54dd73`（段 90 合并回执） | 资料权威回写已到 |
| 开放 PR | **13 个，全部 Draft**（#410、#146、#145、#38、#34、#25、#18、#15、#14、#13、#12、#11、#10） | 历史研究候选 + 并发窗口候选，均不整支合并 |
| 开放 Issue | **8 个**（#189/#188/#170/#141/#74/#72/#68/#61） | 历史任务卡与自然观察入口 |
| 优化计划 10 项 | **8 项已收口，2 项边界外** | 见第三节 |
| `runtime-data` 分支 HEAD | **可读** `3a1b053070a0b568b0cfcd713eb22e562e77bff1`（811 条树项） | 历史 404 UNKNOWN **已解除**（仅指可读性与下列实测，不推断运行成效） |
| `data/multi_ai_pool` 与 U26 比较账本 | 分支树中**不存在**；`data/units/u26_learning` 只有 `cases.jsonl` / `state.sqlite` | 多 AI 比较账本仍未证明有数据 |
| U26 真实运行 | `data/shared_pool/outputs/u26_learning/latest.json` `run_id=u26_learning-20261230062755`、`library_total=71` | 案例学习已运行，不等于多 AI 比较账本已运行 |
| 最新 intraday 回执 | `data/logs/ci_intraday_20261229_172433_756552_52490623668.json`（12-29）；**12-30 无 `ci_intraday` 日志** | 下一交易日自然回执仍未到达 |
| 云仓每日反馈 index | `daily_automation_effective=false`、`records_today=0`、`status=no_pool_data` | `22163013` 首跑未验证 |
| 自动任务上下文 | `automation_list` = 0 | `22163013` 不可访问，不 `run_now` |
| 云仓 `governance/operational-activity.json` | **不存在**（同目录只有 `task-index-operational-activity.mjs` 与 `TASK_INDEX_OPERATIONAL_INVENTORY.md`） | 未生成 |
| 共享池 | `recommendations.jsonl` 160 条、`index.jsonl` 1 行、154 条历史 provenance | 逐字不变，不追溯改写 |

## 三、A 类｜云仓优化计划 10 项收口对账

权威来源：云仓 `docs/multi_ai_collab_selection_optimization_plan_20261229.md` 第一节。

| # | 缺口 | 状态 | 唯一承载 / 边界 |
|---|---|---|---|
| P0-1 | 中央 PR #190 无 CI 回执 | **边界外** | 需平台 Runner 恢复或 Owner 授权公共镜像复验精确 HEAD；本会话不 rerun/dispatch |
| P0-2 | 设计字段 vs 生产 schema 无映射表 | **已收口** | 主仓段 51 `docs/multi_ai_schema_mapping.md` + 段 65 B 类字段 |
| P0-3 | 成员表无状态/授权列 | **已收口** | `status`/`provenance`（段 51/65）+ `authorization_ref` 列（段 90 云仓 README） |
| P1-1 | 154 条历史记录无 provenance 标注 | **已收口** | 云仓 `shared_pool/README.md`「状态与来源（阶段 0 文档项）」 |
| P1-2 | 揭盲/比较/T+N 无流程与 owner、`consumer_refs` 未定义 | **已收口** | 段 76 `ci/multi_ai_compare_audit.py` 分组统计 + 段 89 `docs/MULTI_AI_LONG_TERM_COMPARISON_PROTOCOL.md` |
| P1-3 | 任务板 T4 状态滞后 | **已收口** | 云仓 `TASK_SYSTEM_PROGRESS_BOARD.md` T4（12-29 更新 + 段 90 回执） |
| P1-4 | PR #187 与 #190 共享文件重叠未去重 | **边界外** | 中央仓历史 PR 治理、单写者整合；不编辑其他窗口 PR |
| P2-1 | 缺每日协同节奏最小约定 | **已收口** | 段 89 协议第三节（沿用既有时间阶段，不建中央调度器） |
| P2-2 | 8 阶段未 checklist 化 | **已收口** | 段 89 协议第四节（阶段/验收物/谁验/存证位置） |
| P2-3 | 写入审核无 checklist、无 `authorization_ref` | **已收口** | 段 90 `docs/MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL.md` + 云仓 README「写入流程」三项必查关卡 |

**小计：10 项中 8 项已收口，2 项（P0-1 / P1-4）属外部平台 CI 与历史 PR 治理，本会话只回读状态、不越权认领。**

另：优化方案「阶段 2（schema 落地）」需把 `contribution_type` / `independence_status` / `generation_provenance` / `peer_output_visibility` 等 B/C 类字段扩展进 `core/multi_ai_pool.py` 白名单。段 51 映射表已把 C 类明确登记为「只留隔离区不落池」，段 76–85 多段反复声明**须 Owner 单独批准 + schema PR + DLP 审查，本会话不提前落地**；这是**1 项需明确授权的独立工程**，不是本段可自行推进的缺口。

## 四、B 类｜等待自然证据到达（UNKNOWN，共 5 项）

每项写清「什么证据到达才算完成」，在此之前一律 `UNKNOWN`，不补造、不 `run_now`。

| # | 等待项 | 完成判据（证据到达） | 当前 |
|---|---|---|---|
| B1 | `22163013` 08:30 每日反馈自动任务首次运行回执 | 08:30 +08 之后的 run history + 当日反馈文件 + `index.jsonl` 追加行/回执 + 云仓提交 SHA 四者齐全 | `automation_list`=0，index `daily_automation_effective=false` → UNKNOWN |
| B2 | 云仓 `governance/operational-activity.json` | 文件实际生成且可作 `--governance-summary` 真实对账 | 文件不存在 → UNKNOWN |
| B3 | 设备端送达证据 | 可读的设备送达/收件回执，按 `NOTIFICATION_RECEIPT_DELIVERY_LAYERING_001` 与 provider accepted 分层 | 无新证据 → UNKNOWN |
| B4 | U19 / `intraday` 下一交易日自然回执 | 新交易日 `data/logs/ci_intraday_*.json` 与同 `(group, trade_date, mode)` 幂等回执 | 最新仍为 12-29，12-30 无 → UNKNOWN |
| B5 | 多 AI 比较账本真实数据 | 经授权独立席位输入 + `multi_ai_selection_pool.jsonl` / `multi_ai_comparisons.jsonl` + 运行回执 + runtime-data 回读 SHA | 分支树无该目录/文件 → UNKNOWN |

**已解除的历史 UNKNOWN**：`runtime-data` 仓 HEAD（段 87 记历史 404）——本轮实测分支可读 `3a1b053`，811 条树项完整回读；**仅解除「可读性」这一项**，不推断上述 B5 或每日自动化已生效。

## 五、C 类｜明确未实现的能力（共 3 项，需独立授权与工程）

| # | 能力 | 现状 | 前置条件 |
|---|---|---|---|
| C1 | 真实身份认证入口 | `authenticated_ai_id` 只是可信适配器输入，不是远端认证；成员表新席位默认 `UNREGISTERED / READ_ONLY` | Owner 授权 + 独立认证方案 + 隐私/DLP 审查 |
| C2 | 独立推演 / 盲测编排与物理输入隔离 | 160 条历史多为 `main_system_output_extraction`；不得作为 `INDEPENDENT` 样本 | 授权席位 + 隔离区 + 锁定/揭盲流程 + 可复核运行证据 |
| C3 | 自动 OutcomeLabel 能力画像 | 无自动画像能力；U26 案例账本与多 AI 比较账本分层 | 阶段 2 schema + 后续表现回填 + U26 只读取消费 |

## 六、D 类｜开放仓库对象（21 项，非缺陷，只回读）

- **13 个 Draft PR**：#410 `feat(pit)` 为并发窗口新增候选；其余 12 个为历史研究候选（PIT/U14/U06/调度语义/来源适配器等），相对 main 均 diverged、behind 数大，**不得整支合并、不得批量关闭**，只逐文件提取独有价值。
- **8 个 Open Issue**：#189 架构演进规划、#188 U29 正向生命周期、#170/#141/#74/#72 P0/P1 复查任务卡、#68 轻量中央协调、#61 U13/U14/U26 落地计划；按云仓 `TASK_SYSTEM_PROGRESS_BOARD.md` 同步纪律，Issue 保持 Open 作自然观察入口，**不代表实现工作未完成**。

## 七、计数口径（回答「还有多少未完成」）

| 类别 | 数量 | 能否在本会话继续主动推进 |
|---|---:|---|
| 优化计划已收口 | 8 项 | 已完成，不重复开发 |
| 优化计划边界外（P0-1 / P1-4） | 2 项 | 否（外部 CI / 其他窗口 PR） |
| 需 Owner 单独授权的阶段 2 schema | 1 项 | 否（须明确批准 + DLP 审查） |
| 等待自然证据 UNKNOWN | 5 项 | 否（不 `run_now`，证据到达才登记） |
| 明确未实现能力 | 3 项 | 否（独立工程 + 授权） |
| 开放 PR / Issue | 21 项 | 否（只回读，不擅自合并/关闭） |

> **直白结论**：**边界内可主动推进的文档/规则/接口缺口已收口**；剩下 **11 项实质未完成**（2 外部平台 + 1 需授权 + 5 等回执 + 3 未实现能力），另有 21 个开放仓库对象是治理存量而非缺陷。本段不把「等待」包装成「做完」，也不把「已合并」说成「每日自动执行已生效」。

## 八、下一检查点顺序（接手清单）

1. 先读 `PROGRESS.md` 顶部第九十一段、`docs/blueprint.md` §45.37、本台账、段 87 意图页、段 89 运营契约、段 90 写入审核契约。
2. 按 `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 第 0 项复述 Owner 四句话；按 `MULTI_AI_POOL_WRITE_REVIEW_PROTOCOL_001` 三项必查处理任何共享池写入。
3. **每次「继续」先重跑本台账第二节的实时核查**（双仓 HEAD、开放 PR/Issue、runtime-data 树、当日反馈 index、governance 文件、Actions runs），有证据到达才把对应项从 UNKNOWN 改为已完成并登记 SHA/Run/Job；数字随并发窗口变化，以本轮实测为准，历史段不追溯改写。
4. 若 Owner 明确授权阶段 2 或 C 类能力，再单独立项、单走 PR + 精确 HEAD CI + 授权合并；本台账不预先承诺实现。
5. 困难、解决思路、解决办法同步写入双仓自我学习箱。

## 九、硬边界与状态分层

- **不新建无Owner的系统级控制面**：中央调度器、消息总线、自动Hook、权限系统或重复schema/反馈包/比较器。U31是Owner批准的独立下游业务单元，不是中央控制器或上游门禁。
- **不得越权改写**：任何AI/单元不得控制、覆盖或写回其他单元的研究逻辑、评分/阈值、候选池、正式票、输出或运行。允许多AI/多平台/多窗口并行协作，按明确接口、单元Owner/协作约定、共享文件单一写入责任人协同优化相关单元，增加单元自有声明元数据、适配器、测试和证据；不得把共享文件冲突扩大成任务级单AI限制。
- **保护项**：未经授权不得改生产调度/cron/Secret/Runner/真实通知/交易策略/U08私有数据/`runtime-data`；不得执行破坏性Git ref操作。
- **不触发**：`run_now` / dispatch / rerun / cancel、新触发器、外部 AI 自动写入、生产副作用。
- **不改写**：`recommendations.jsonl` 160 条、154 条历史 provenance、`index.jsonl`、digest、固定五节生成器结构、成员表既有单元格值；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 outbox、原始聊天文本；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出。
- **状态分层**：台账已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 云仓资料权威回写 / 证据已到达 / 每日自动执行生效 / 身份认证实现 / 真实行情核验 / 生产验收**互不冒充**。并发窗口共享文档按「保留双方」解决。

## 附：段 93 证据到达补记（2026-12-30，只追加不改历史表）

- **B4（U19 / `intraday` 下一交易日自然回执）已到达**：`runtime-data` 分支 `087667a` 的 `data/logs/ci_intraday_20261230_162619_161154_52711605912.json` —— `group=intraday`、`mode=normal`、`started_at=2026-12-30 16:26:19`、`trade_day=true`、`status=done`、`workflow_run_id=52711605912`、幂等键 `intraday|2026-12-30|normal`，receipts 含 `u19_double_check`（`status=success`）与 `u13_fund_flow`（`status=partial`）。**仅解除 B4 这一项 UNKNOWN**；B1/B2/B3/B5 与 A/C/D 类结论不变，历史第二节快照与第七节计数口径不追溯改写。
- **同轮回执同时暴露的新缺口**：该 U19 回执 `sector_flow_available=false`、`sector_flow_failure_category=snapshot_pagination`、`sector_alignment_annotated=0` —— 已由段 93（`SECTOR_FLOW_SNAPSHOT_AVAILABILITY_001`、蓝图 §45.39）处理为「稳定排序单次重试 + 原始失败码 + 排序口径」，**不是**把回执到达说成板块联动已生效。


## 十、当前主线与开放PR快照（2027-01-02）

### 已合并并回读
- #568：U30跨板块成员/龙头连续性/缺失区间/资金价格证据与公共池白名单。
- #570：PIT前向结果标签（outcome-only，代理成交不证明真实成交，不回流策略）。
- #571：U31基础共振、动态角色manifest、只读矩阵/推荐入口、公开票行schema/box-stance校验、理由元数据/精确文本去重、事实快照SHA-256和权威registry/schedule只读观察。
- #572：13条archive refs与expected SHA精确匹配的manifest/测试/学习记录；11条eligible无quarantined_at，2条原quarantined时间戳不变。
- #562/#564：U13/U14数据可信基础与U26短周期学习候选已合并。代码验证基线（PR #572合并后、PR #573文档同步前）`af5a66e7380e4d67f7df36d4f0203fae3738808b`，Core 3,323 tests / OK，manifest 29/0/2。

### 当前开放12个PR及处置分类
- **权利/来源资格阻塞**：#146（BaoStock安全/复权API）、#145（Qlib全量档案/标的资格）。不得因手动only workflow或历史探测成功推断provider许可。
- **研究视图/历史研究，需拆分验证**：#38（PIT七股票回放研究栈；固定小样本不等于样本外验证）、#34（U06叙事/资金闭环研究，当前分支不应整支并入）。
- **尚未接入业务消费者的辅助能力**：#18（数据源健康度事件留痕）、#10（CNInfo公告适配器）、#11（Eastmoney资金流历史源）、#12（NBS RSS）、#13（CSRC新闻）、#15（MIIT新闻）、#14（LLM模型目录探测）；#575已把CNINFO/NBS/CSRC/MIIT适配器选择性重建为当前main候选，但仍Draft、未接入单元，来源许可/频控/稳定性未核验。这些PR的独立文件不等于已被U10/U11/U13等业务单元消费；合并前需明确Owner、字段契约、来源许可/速率/保留策略及真实调用入口。

### 已关闭/已替代的候选
- #519：旧旁路集中筛选视图及view-level加权排序与Owner最新U31架构冲突，关闭；不迁移独立排序器。
- #528：唯一学习记录已被main现有U14权利审计覆盖；其余改动为已合并blob、旧U13/U26代码或运行态worker.lock，关闭。
- #573：旧base状态同步PR已由#576替代并关闭；#576已合入main。
- U31重复分支#532–#551、#557/#567/#569已由#571统一接替；原分支与提交保留，不整支覆盖。
- U30旧分支#527/#503/#483、schedule guard旧分支#502、历史审计#420/#450等已按实际吸收/过期状态关闭；生成报告和worker/enqueue锁未迁入。
- U14在线probe旧PR #426因离线coverage能力已在main、provider rights仍UNKNOWN而关闭；将来取得书面许可需另开窄范围PR。

## 十一、跨单元协作与验收口径（2027-01-02）

- 每个业务单元保留独立职责、研究方法、评分、出票、风险和结论；任何集成层只能读取合格公开输出，不得改写上游。
- 跨单元接口、单元自有元数据、适配器和测试可以协作优化；共享文件单一协调写入责任人，其他任务并行不受限制。
- 代码合并、测试通过、注册、调度、部署、自然运行、生产验收是不同状态，必须分别举证。
- U30/U31虽已合入main，仍未注册/调度/部署/生产运行；不得把代码合并夸大成投产。
- 动态WHAT评分、语义互补/冲突、可信reviewer/证据正文认证、raw-source真实性、历史回放/样本外、跨仓自动同步均保持未完成/UNKNOWN；独立工作线可并行推进，不得互相阻塞无关任务。


### 当前主线同步与迁移PR
- #574已合入main：PIT forward_outcomes当前契约的隔离测试；3,327 tests / OK。
- #575：官方公告/政策元数据适配器候选；3,343 tests / OK，但仍Draft，来源权利/频控/生产稳定性未验证。
- #576：当前main状态同步重建候选；旧#573分支仅保留历史，不再作为最新入口。


### PR #576合入状态
- PR #576已合入main；U30/U31状态、系统架构地图、权威文档索引和多AI待办清单完成同步。精确HEAD 3,328 tests / OK，U27/Freshness成功，manifest 29/0/2。
- 当前开放PR 12个；来源资格阻塞和未接入辅助能力仍按上文分类，不因文档同步合入而改变。
