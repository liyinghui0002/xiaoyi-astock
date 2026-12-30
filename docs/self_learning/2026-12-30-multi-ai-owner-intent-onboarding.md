# 段 87｜多 AI 参与选股：Owner 意图可读性与长期学习闭环（自我学习箱）

> 规则 ID：`MULTI_AI_OWNER_INTENT_ONBOARDING_001`
> 触发：Owner「继续」（断点续传）＋「用 GitHub 仓库做中转，我需要部署任务」＋「授权你拥有 Owner 决策」＋「让每一个下一个接收的 AI 能最快最直白地了解我这种思维」
> 部署任务卡：Issue #398；核查决策卡：`/workspace/小艺选股-段87-现状缺口核查与下步迭代建议报告.md`
> 基线：开工 `2026-12-30T12:42:31+08:00`；主仓 main `71799a8bfdfc1555ddcd921f95bdcbccd851b4e5`；云仓 main `bab78d0e4c3b5a950735069d80baf1c8b4312f9e`；开放 PR 12 个全 Draft；近 12 个 Actions run 显示并发窗口活跃。

## 一、这一轮到底要解决什么

Owner 用口语反复讲的核心思维：**很多不同 AI（不同账号也算）因被驯化后的性格、当时调用的模型不同，同一时点选出的股票不一样；要求按原有运行实践实时跟进、每日反馈到云仓共享池；长期对比「什么样的思维、为什么选这个票」，选出最优，自我学习、自我迭代升级，让整个小艺选股大系统跟着升级。**

Owner 特别问：「这个小单元，多些参与选股……有没有这种概念去介绍、去完成？如果没有详细的介绍、脱离了我这种思维，看一下……让每一个下一个接收的 AI 能最快最直白地了解我这种思维。」

按 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 先对账：**能力侧几乎全部已存在**（段 69–86 十三段连续迭代）。真实缺口是**意图的可读性**，不是功能缺失。

## 二、断点续传实时回读（先读当前真实进度，不用旧快照）

| 核查依据 | 结果 |
|---|---|
| `PROGRESS.md` | 顶部第八十六段（混元9815 模型推理推荐与全时间阶段同步）；进度一览表第 1516 行起含 GPT 缺口核查与阶段 5 状态（第 6 项「池内仅 xiaoyi1 1 个 AI」为 12-29 旧快照，现已 4 席位 160 条） |
| `docs/blueprint.md` | 395 KB；§14 一览表 U01–U27；§39 多账号扩展设计；§45.16–45.33 段 69–86 续节；§12.4 / §16.7 / §24.6 系统内部学习 |
| `ERRORS.md` / 云仓 `ERROR_BOX.md`、`FAILURE_INDEX.md` | 问题箱与失败索引在云仓；本轮困难按 Owner 要求写入本档案与云仓 `*-summary.md` |
| 单元注册表／案例库 | `registry.py` 29 units；`units/u26_learning.py` 51.9 KB；主仓 `docs/self_learning/` 100+ 篇；云仓 `SUCCESS_CASES.md` / `GPT_SELF_LEARNING_INDEX.md` |
| workflows 调度链路 | 19 个 workflow；`test-pre-layout.yml` paths 实测 195（段 86 记 187，之后并发窗口 #383 增 8 条，按实测更正）；`ci/schedule_registry.py` 27 slots；U27 三类报告窗口 |
| 快照 | `reports/daily_brief_2026-12-21…30.md`；`ci/snapshot.py` 走 `runtime-data` 分支中转 |
| 分支／PR | 76 个远程分支；12 个开放 PR 全 Draft；段 86 的 #386 已合并 |
| 云仓共享池 | `recommendations.jsonl` 160 条（154 历史 + 段 86 授权审核 6 条）、4 席位成员表、`daily_feedback/2026-12-30.md` 与 `index.jsonl` |
| 工程基线 | 开工前实测：registry 29 units、preflight pass（files 27/27、标记 183/183）、workflow paths 195（段 86 记 2286 tests / paths 191 / 标记 148/148 为旧快照，之后并发窗口 #383/#391/#396 推进）；汇合并发窗口后全量 2342 tests OK、files 28/28、标记 187/187、paths 200、manifest 29 units |

## 三、遇到的困难、解决思路、解决办法（Owner 要求重点汇总）

| # | 困难 | 解决思路 | 解决办法 |
|---|---|---|---|
| D1 | 用户口述含大量语音转写噪声（「多悲哀，惨遇炫酷」「爱我，这种概念」「多呀还参与写通公想吃吧」等），关键词无法直接当需求 | 不猜词、不追问打断主线；用「现状 vs Owner 目标」反推，回到权威资料里找对应概念 | 回读蓝图 §39 / §45.16–45.34、U26 单元蓝图、云仓 `shared_pool/README.md`、段 69–86 回执，定位为**多 AI 参与选股单元的意图可读性缺口**，而非新建功能 |
| D2 | 仓库体量巨大（blueprint 395 KB、PROGRESS 657 KB、ERRORS 134 KB、AGENTS 124 KB），全量通读会淹没主线 | 按 `BPO-001` 分层：蓝图（稳定设计依据）／一览表（动态执行视图）／单元蓝图／接手说明／规则入口，各取权威源定向核查 | 结构化检索定位精确行号（`docs/blueprint.md:929`、`AGENTS.md:276` 等），形成可回读的五处缺口表 G1–G5 |
| D3 | 多 AI 参与系统已有 13 段迭代、十余个唯一入口，极易重复造轮子或另建平行体系 | 先跑 `HISTORICAL_CAPABILITY_FALSE_NEGATIVE_001` 与 V2 防重复开发对账 | 列「已存在能力对账表」；本段**零新代码入口、零新推荐、零新自动化任务**，只补文档与规则接线 |
| D4 | §39 写「不预设账号具有固定人格」，与 Owner「被驯化后的性格」表面冲突；直接改写会破坏既有工程分层，不写又像否定 Owner | 区分**意图层**与**验证层**：Owner 说差异的来源，工程说差异怎么记成可复核事实 | 不改写 §39 任何结论，只在 §39 开头加「意图导读」明确两层不矛盾；在意图页、单元蓝图、接手说明用同一口径解释 |
| D5 | 规则若只写文档，违反 `RULE_TO_CALLSITE_CLOSURE_001` / `SUMMARY_TO_RULE_TO_ACTION_001`（总结必须转规则、规则必须有调用口） | 新规则要有唯一 ID、触发、动作、边界、验收、调用入口，并接入真实调用链 | 新增 `MULTI_AI_OWNER_INTENT_ONBOARDING_001`，四处一致接线（AGENTS 正文／启动自检正文／preflight 两元组）＋ REQUIRED_FILES ＋ `tests/test_multi_ai_owner_intent_onboarding.py` 静态与**负向守卫**＋ workflow 精确 paths 与专项步骤 |
| D6 | 「让下一个 AI 最快最直白了解」与仓库文档高度工程化、术语密集相冲突 | 单独写一页纸白话文档，并在所有最可能被首读的入口放指针 | `docs/MULTI_AI_PARTICIPATION_INTENT.md` 九节、四句话复述自检、闭环图、接手清单；`MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 首读清单加「第 0 项」 |
| D7 | 多 AI 多平台多线并行，共享文件（`AGENTS.md` / `PROGRESS.md` / workflow / deployment）易冲突 | 开工／合并前实时回读双仓 HEAD、开放 PR、Actions run、远程分支；并发窗口自行决策 | 冲突按「保留双方」解决，不覆盖协作者成果、不擅自合并或编辑其他窗口 PR；Issue #398 作部署任务卡中转 |
| D8 | 数字口径易漂移：段 86 记 paths 187 / 标记 148/148 / 2286 tests，本轮开工实测已是 paths 195 / 标记 183/183 / files 27/27（并发窗口 #383/#391/#396 推进） | 每项数字以**本轮实测回读**为准，旧段落保持历史快照不追溯改写；写文档时先用脚本数真实 paths 与 preflight 返回值，不照抄上一段数字 | 段 87 文档统一按实测登记：paths 195 → 201（修复并发窗口字面量换行后）、标记 183/183 → 187/187、files 27 → 28/28、全量 2342 tests OK（汇合并发窗口后）；首次写错的 149/149、196 已按实测逐处更正；若并发窗口再推进，按实测更正并在回执里注明 |

| D9 | 首次精确 HEAD `7e35652` 的 `test-pre-layout.yml` Run `52682906343` 瞬间 `completed failure`、`jobs.total_count=0`、`created_at=updated_at`，本地全量测试却全绿 | 先区分「测试失败」与「workflow 启动失败」：job 数为 0 且瞬败，典型是 YAML 解析失败；用 PyYAML 本地解析并把行号定位到 `line 83, column 39`，再回看合并进来的并发窗口 commit `2677bae` | 并发窗口把 `- "tests/test_replay_finding_event_time.py"` 用字面 `\n` 接在上一行末尾（`- "tests/test_replay_context.py"\n      - ...`），合并后 YAML 失效。按并发纪律「保留双方」做**最小修复**：把字面 `\n` 改成真换行 + 缩进，保留该 path，不删并发窗口成果、不 rerun/cancel 既有 Run；修复后 `yaml.safe_load` OK、paths 195 → **201**。按 `CROSS_SYSTEM_LOG_RECONCILIATION_001` 绑定实际 checkout SHA 单独如实登记，不与本段自身改动混淆根因 |

## 四、做了什么（逐段同步回执）

1. **意图页**：`docs/MULTI_AI_PARTICIPATION_INTENT.md`（九节、四句话复述、闭环图、硬边界、接手清单、落点索引）。
2. **大蓝图**：§14 一览表 U26 行补「多 AI 参与选股研究对比与自我学习闭环」并指向意图页；§39 开头加「意图导读（意图层 vs 验证层）」；新增 §45.34 续节（不新增章号、不新增规则体系）。
3. **小单元介绍**：`docs/unit_blueprints/U26-multi-ai-feedback-learning.md` 新增「〇、Owner 意图与长期闭环（直白版，接手先读这一节）」。
4. **AI 接手说明**：`docs/XIAOYI_PROJECT_VISION_AND_HANDOVER.md` 第五节加第 8 条、新增「五·补｜多 AI 参与选股：Owner 最直白的思维」、第六节资料入口加意图页。
5. **规则与调用口**：`AGENTS.md` 新规则段 + BOOTSTRAP 第 0 项；启动自检新段与第 0 项；`ci/xiaoyi_full_mode_preflight.py` 的 REQUIRED_FILES 加意图页、两个 REQUIRED_MARKERS 加规则 ID 与中文标记；`tests/test_multi_ai_owner_intent_onboarding.py` 静态与负向守卫；`.github/workflows/test-pre-layout.yml` 加精确 paths 与「Run multi-AI owner intent onboarding guards」步骤。
6. **接口／权威／进度**：`docs/deployment.md` 第十四节「接手意图入口」行；`docs/DOCUMENT_AUTHORITY_INDEX.md` 段 87 条目；`PROGRESS.md` 顶部第八十七段。
7. **仓库中转**：Issue #398 部署任务卡 → 最小增量分支 → PR → 精确 HEAD CI → Owner 授权合并（回执见 PROGRESS 第八十七段）。
8. **资料权威回写**：本档案 + 云仓 `docs/self_learning/2026-12-30-segment87-owner-intent-onboarding-summary.md` + `shared_pool/daily_feedback/2026-12-30.md` 追加节（不新增 `index.jsonl` 行、不改 digest 与固定五节生成器结构）。

## 五、验证与证据纪律

- 本地：`python ci/xiaoyi_full_mode_preflight.py --root .`（文件与规则标记）、`python -m unittest tests.test_multi_ai_owner_intent_onboarding -v`（含负向守卫）、`python -m unittest discover -s tests -v`（全量）。
- 远端：精确 HEAD 的 `unit-tests` / `Compare PR base and head with current main` check-runs 与 `Pull request branch freshness` / `U28 pre-layout research tests` workflow runs；合并前 `behind=0`、`mergeStateStatus=CLEAN`；合并后复验 tests / preflight / paths / manifest / 依赖审计。
- 写后逐文件回读；云仓回写后回读 SHA；**状态分层互不冒充**：意图文档已写 / 规则已接线 / 精确 HEAD CI / 已合并 / 私仓资料权威回写 / 首次自然 schedule 回执 / 每日自动执行生效 / 生产验收。
- 如实 UNKNOWN：`22163013` 首次运行回执在本会话不可核验；云仓 `governance/operational-activity.json` 未生成；设备端送达证据、U19 `intraday` 自然回执、`runtime-data` 仓 HEAD 仍未到达。

## 六、边界（沿用段 69–86，逐字不放松）

不新建平行共享池／中央调度器／推荐器／身份认证入口／第二套反馈包；不改 U01–U30 单元代码/评分/阈值/策略/调度组/cron/Secret/Runner/通知/交易/U08/runtime-data；不改 `22163013` 的 prompt；不 `run_now`/dispatch/rerun/cancel、不启用新触发器、不合并 #305、不关闭或编辑其他窗口 PR；不追溯改写 154 条历史记录及其 provenance；不构成买卖建议、不下单、不投票、不覆盖主系统单元输出；不写 U08 私有数据/持仓/成本/凭证/token/secret、U27 outbox、原始聊天文本；Owner 授权不扩张到部署或生产副作用。本档案是意图与接线纪律，不是平台自动 Hook；仓库文件不能自行唤醒休眠 AI。

## 七、下轮「继续」检查点

先读 `PROGRESS.md` 顶部最新段、`docs/blueprint.md` §45.34、本档案、云仓 `shared_pool/README.md` 文末小节与段 87 报告决策卡；再按 `MULTI_AI_PARTICIPANT_BOOTSTRAP_001` 第 0 项读意图页。仍未到达项如实标 UNKNOWN，不 `run_now`；并发窗口共享文件冲突「保留双方」。
